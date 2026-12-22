"""The event service (PL-M8 sub-task 10; PT's service, ported and changed).

The turn writes every event's template words itself (`plaza.sim.events_month`), so a month is
complete without this service. After the turn commits, the service runs in a second
transaction (`saves.update_state`):

- **events**: with an adapter other than the template one, and the month's budget left, each
  of the new month's events gets a draft from the adapter, checked by sim-core's
  `validate_draft` with Plaza's text rules (`plaza.events.validator`); a rejected draft is asked
  for once more with the reason, then the template's words stay. A passing draft changes only
  the **words**: title, body and choice labels (the choices' keys must be the template's). Every
  choice keeps the template's effects, so the game's numbers never depend on the adapter
  (Decisions made);
- **texts**: each text the month asked for (`EventNotes.texts`) is written into `event_text`:
  the adapter's words if they pass the text rules, else the offline template's.

Every adapter call is logged in `llm_call` with its outcome and rule, and its cost is added to
the Settings meter (`simcore_llm.settings.add_spend`). The template adapter makes no calls and
costs nothing. Tests use `MockLLMAdapter` only.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Final

from simcore.events.director import eligible_targets
from simcore.events.models import EventChoice, EventsState, GameEvent, with_event
from simcore.events.validate import Rejection, ValidatedEvent, validate_draft
from simcore.kernel.log import LogItem
from simcore.state import CoreState
from simcore_llm.base import CallRecord, Completion, LLMAdapter
from simcore_llm.settings import LLMSettings, add_spend, month_spend
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from plaza.db.models import EventTextRow, LedgerEntryRow, LedgerLineRow, LlmCallRow, TurnLogRow
from plaza.events.context import Ledger, event_prompt, text_prompt
from plaza.events.validator import allowed_words, draft_rules, text_problem
from plaza.sim.corridors import live_data
from plaza.sim.data_models import GameData
from plaza.sim.events_catalog import SCHEME
from plaza.sim.events_month import director
from plaza.sim.events_month import draft_rules as engine_draft_rules
from plaza.sim.events_state import EventNotes, TextNote
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.structure import player_person

TEMPLATE: Final = "template"


@dataclass
class Written:
    """What one run of the service did."""

    events: int = 0  # events whose words the adapter wrote
    texts: int = 0  # texts written (adapter or template)
    calls: int = 0
    rejected: int = 0  # drafts rejected twice (template kept)
    cents: float = 0.0
    records: list[CallRecord] = field(default_factory=list)


@dataclass
class Meter:
    """The month's budget: spend so far against the monthly cap (None: no cap applied)."""

    settings: LLMSettings
    save_dir: Path | None = None

    def allows(self) -> bool:
        if self.save_dir is None:
            return True
        return month_spend(self.save_dir).cents < self.settings.monthly_budget_cents

    def add(self, record: CallRecord, *, event: bool, rejected: bool) -> None:
        if self.save_dir is None:
            return
        add_spend(
            self.save_dir,
            record.cost_cents,
            calls=1,
            claude_events=1 if event and record.outcome == "ok" else 0,
            rejected=1 if rejected else 0,
            event_cents=record.cost_cents if event else 0.0,
        )


def _hash(system: str, user: str) -> str:
    return hashlib.sha256(f"{system}\n{user}".encode()).hexdigest()


def _record(
    meter: Meter, purpose: str, system: str, user: str, done: Completion, outcome: str
) -> CallRecord:
    usage = done.usage
    model = usage.model if usage else TEMPLATE
    tokens_in = usage.input_tokens if usage else 0
    tokens_out = usage.output_tokens if usage else 0
    return CallRecord(
        purpose=purpose,
        model=model,
        prompt_hash=_hash(system, user),
        input_tokens=tokens_in,
        output_tokens=tokens_out,
        cost_cents=meter.settings.cost_cents(model, tokens_in, tokens_out) if usage else 0.0,
        latency_ms=done.latency_ms,
        outcome=outcome,
    )


# --- events -----------------------------------------------------------------------------------


def _merge(event: GameEvent, out: ValidatedEvent) -> GameEvent | None:
    """The draft's words on the template's choices, or None if its choices differ."""
    labels = {c.key: c.label for c in out.choices}
    if set(labels) != {c.key for c in event.choices}:
        return None
    choices = tuple(
        EventChoice(c.key, labels[c.key], c.effects, c.do_nothing) for c in event.choices
    )
    return replace(event, title=out.title, body=out.body, choices=choices)


def write_event(
    state: CoreState,
    data: GameData,
    event: GameEvent,
    adapter: LLMAdapter,
    meter: Meter,
    written: Written,
) -> GameEvent:
    template = director(data).template(event.template_id)
    head = player_person(state)
    note: str | None = None
    for _attempt in range(2):
        built = event_prompt(state, data, event, note)
        done = adapter.generate_event(built.prompt)
        content = draft_rules(data, built.names).bind(state)
        result: ValidatedEvent | Rejection
        if done.content is None or done.error:
            result = Rejection(f"adapter-error: {done.error or 'no content'}")
        else:
            result = validate_draft(
                done.content,
                template=template,
                severity=event.severity,
                targets=eligible_targets(event, SCHEME, head),
                cash_base_cents=event.cash_base_cents,
                rules=engine_draft_rules(data),
                content=content,
            )
        merged = _merge(event, result) if isinstance(result, ValidatedEvent) else None
        reason = (
            result.reason
            if isinstance(result, Rejection)
            else ("choices: the draft's choice keys differ" if merged is None else "")
        )
        record = _record(
            meter, "event", built.prompt.system, built.prompt.user, done,
            "ok" if merged is not None else "rejected",
        )  # fmt: skip
        record = replace(record, extra={"reason": reason, "event_id": event.id})
        written.records.append(record)
        written.calls += 1
        written.cents += record.cost_cents
        final = merged is None and note is not None
        meter.add(record, event=True, rejected=final)
        if merged is not None:
            written.events += 1
            return replace(merged, source=adapter.name)
        note = f"The last draft was rejected: {reason}. Write it again within the rules."
    written.rejected += 1
    return event


# --- texts ------------------------------------------------------------------------------------


def write_text(
    note: TextNote,
    state: CoreState,
    data: GameData,
    logs: tuple[LogItem, ...],
    ledger: Ledger,
    adapter: LLMAdapter,
    meter: Meter,
    written: Written,
    use_adapter: bool,
) -> tuple[str, str, str]:
    """(title, body, source) for one text."""
    built = text_prompt(note, state, data, logs, ledger)
    body, source = built.prompt.fallback, TEMPLATE
    if use_adapter:
        done = adapter.generate_text(built.prompt)
        words = done.content if isinstance(done.content, str) else None
        problem = (
            f"adapter-error: {done.error or 'no text'}"
            if words is None
            else text_problem((words,), allowed_words(data, built.names))
        )
        record = _record(
            meter, note.kind, built.prompt.system, built.prompt.user, done,
            "ok" if problem is None else "rejected",
        )  # fmt: skip
        record = replace(record, extra={"reason": problem or "", "text_id": note.id})
        written.records.append(record)
        written.calls += 1
        written.cents += record.cost_cents
        meter.add(record, event=False, rejected=problem is not None)
        if problem is None and words is not None:
            body, source = words, adapter.name
    written.texts += 1
    return built.title, body, source


# --- the month ---------------------------------------------------------------------------------


def month_logs(session: Session, turn: int) -> tuple[LogItem, ...]:
    rows = session.scalars(
        select(TurnLogRow).where(TurnLogRow.turn == turn).order_by(TurnLogRow.id)
    )
    return tuple(
        LogItem(
            turn=r.turn,
            entity_id=r.entity_id,
            kind=r.kind,
            message=r.message,
            template=r.template,
            params=tuple((str(k), v) for k, v in json.loads(r.params_json)),
            link_kind=r.link_kind,
            link_id=r.link_id,
            in_digest=r.in_digest,
        )
        for r in rows
    )


def session_ledger(session: Session) -> Ledger:
    def totals(account: str, first: int, last: int) -> int:
        stmt = (
            select(func.coalesce(func.sum(LedgerLineRow.amount_cents), 0))
            .join(LedgerEntryRow, LedgerLineRow.entry_id == LedgerEntryRow.id)
            .where(
                LedgerEntryRow.entity_id == PLAYER_ORG_ID,
                LedgerLineRow.account == account,
                LedgerEntryRow.turn >= first,
                LedgerEntryRow.turn <= last,
            )
        )
        return -int(session.scalar(stmt) or 0)

    stmt = (
        select(LedgerLineRow.account, func.sum(LedgerLineRow.amount_cents))
        .join(LedgerEntryRow, LedgerLineRow.entry_id == LedgerEntryRow.id)
        .where(LedgerEntryRow.entity_id == PLAYER_ORG_ID)
        .group_by(LedgerLineRow.account)
    )
    balances = {str(a): int(v or 0) for a, v in session.execute(stmt)}
    return Ledger(totals, balances)


def write_words(
    session: Session,
    state: CoreState,
    data: GameData,
    adapter: LLMAdapter,
    meter: Meter,
) -> tuple[CoreState, Written]:
    """The new month's words and texts, in the open session; returns the state to keep."""
    written = Written()
    data = live_data(state, data)  # PL-M14: the regions entered
    live = adapter.name != TEMPLATE
    es = state.sub(EventsState)
    for event in es.events:
        if event.turn != state.turn or event.status != "open" or event.source != TEMPLATE:
            continue
        if live and meter.allows():
            es = with_event(es, write_event(state, data, event, adapter, meter, written))
    state = state.with_sub(es)
    notes = state.sub(EventNotes)
    pending = [n for n in notes.texts if n.turn == state.turn]
    if pending:
        done = set(
            session.scalars(
                select(EventTextRow.id).where(EventTextRow.id.in_([n.id for n in pending]))
            )
        )
        logs = month_logs(session, state.turn - 1)
        ledger = session_ledger(session)
        for note in pending:
            if note.id in done:
                continue
            title, body, source = write_text(
                note, state, data, logs, ledger, adapter, meter, written, live and meter.allows()
            )
            session.add(
                EventTextRow(
                    id=note.id, kind=note.kind, turn=note.turn, title=title, body=body,
                    source=source,
                )
            )  # fmt: skip
    for record in written.records:
        session.add(
            LlmCallRow(
                turn=state.turn,
                purpose=record.purpose,
                model=record.model,
                prompt_hash=record.prompt_hash,
                input_tokens=record.input_tokens,
                output_tokens=record.output_tokens,
                cost_cents=record.cost_cents,
                latency_ms=record.latency_ms,
                outcome=record.outcome,
                reason=str(record.extra.get("reason", "")),
            )
        )
    return state, written


def write_month(
    path: Path,
    data: GameData,
    adapter: LLMAdapter,
    meter: Meter,
) -> Written:
    """Run the service on a save after its turn committed (one transaction)."""
    from plaza.db.saves import update_state

    out: list[Written] = []

    def change(session: Session, state: CoreState) -> CoreState:
        new, written = write_words(session, state, data, adapter, meter)
        out.append(written)
        return new

    update_state(path, change)
    return out[0]


__all__: Final = ["Meter", "Written", "write_month", "write_words"]

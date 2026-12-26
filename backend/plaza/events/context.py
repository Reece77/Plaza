"""The context builder (PL-M8 sub-task 7; ADR-0023; SC-0008): every prompt's facts.

Facts are built from shown values only, through `simcore_llm.prompts.PublicFacts`: names,
months, bands (heat, press, morale, the council's mood, rivals' size), ranges (suspicion
readings), counts, and amounts already posted. No `Person`, rival record or case is passed: a
member is read through `member_facts` over the organisation's own summary view, and every other
fact is a plain value derived from a registered view or a band. The hidden-values test re-draws
every hidden field and checks the prompts are unchanged.

Each builder returns the prompt and the names its facts carried, which the validator's name
rule allows.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Final

import yaml
from simcore.events.director import eligible_targets
from simcore.events.formulas import effect_cap
from simcore.events.models import EventsState, GameEvent
from simcore.events.validate import allowed_effects, template_draft
from simcore.kernel.calendar import format_turn, turn_to_ym
from simcore.kernel.log import LogItem
from simcore.state import CoreState
from simcore_llm.base import EventPrompt, TextPrompt
from simcore_llm.prompts import PublicFacts

from plaza.llm.facts import member_facts
from plaza.llm.kinds import STORY_TEXT_KINDS, text_kinds
from plaza.sim.agency_state import Enforcement
from plaza.sim.agency_views import SUSPICION_LABELS
from plaza.sim.conflict_state import Conflict
from plaza.sim.council import mean_confidence, name_of
from plaza.sim.council_state import Council
from plaza.sim.data_models import GameData
from plaza.sim.events_catalog import CATALOG, SCHEME
from plaza.sim.events_month import director, draft_rules, world_subject
from plaza.sim.events_state import TextNote
from plaza.sim.events_texts import war_lines
from plaza.sim.events_world import PlazaWorld, money_text
from plaza.sim.heat import band_name
from plaza.sim.heat_state import PRESS_ID, Heat
from plaza.sim.member_views import summary_view
from plaza.sim.members import Members
from plaza.sim.recruitment import Recruitment
from plaza.sim.rivals_holdings import BANDS, strength_band
from plaza.sim.rivals_state import Rivals
from plaza.sim.state import PLAYER_ORG_ID, Organisation
from plaza.sim.structure import player_person
from plaza.sim.territory_state import Territory

EVENT_PROMPT: Final = Path(__file__).resolve().parents[1] / "llm" / "event_prompt.yaml"
EVENT_MODEL_KIND: Final = "events"
STORY_MODEL_KIND: Final = "story"
FIELD_KINDS: Final = ("shipment_result", "site_raided")


@lru_cache(maxsize=1)
def _event_system() -> str:
    return str(yaml.safe_load(EVENT_PROMPT.read_text(encoding="utf-8"))["system"])


class Ledger:
    """The posted totals a text may quote: `total(account, first, last)` is the net credit
    to an account over months `first..last`, and `balance(account)` its closing balance."""

    def __init__(
        self,
        totals: Callable[[str, int, int], int],
        balances: Mapping[str, int],
    ) -> None:
        self._totals = totals
        self._balances = balances

    def total(self, account: str, first: int, last: int) -> int:
        return self._totals(account, first, last)

    def balance(self, account: str) -> int:
        return self._balances.get(account, 0)


NO_LEDGER: Final = Ledger(lambda _a, _f, _l: 0, {})


def month_label(state: CoreState, turn: int) -> str:
    return format_turn(turn, state.meta.start_ym)


def org_name(state: CoreState) -> str:
    return state.sub(Organisation).name or "the organisation"


# --- events ---------------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Built[P]:
    prompt: P
    names: tuple[str, ...]  # the names the facts carried
    title: str = ""


def _cap(kind: str, event: GameEvent, bal: object) -> float:
    return float(effect_cap(CATALOG, kind, event.severity, bal, event.cash_base_cents, gain=False))  # type: ignore[arg-type]


def event_prompt(
    state: CoreState, data: GameData, event: GameEvent, retry_note: str | None = None
) -> Built[EventPrompt]:
    """One event's prompt: the template's draft and the facts it may use."""
    bal = data.balance.events
    world = PlazaWorld(state, data)
    template = director(data).template(event.template_id)
    names = world.names(world_subject(event))
    head = world.head_id
    rules = draft_rules(data)
    draft = template_draft(
        event, template, names, rules=rules, head_id=head,
        amount_text=lambda cents: money_text(round(cents)),
    )  # fmt: skip
    targets = eligible_targets(event, SCHEME, head)
    caps = [
        f"{kind}: at most {_cap(kind, event, bal):g}"
        for kind in allowed_effects(template, event.severity, targets, CATALOG, SCHEME)
        if not CATALOG.is_valueless(kind)
    ]
    facts = (
        PublicFacts()
        .add("organisation", org_name(state))
        .add("month", month_label(state, event.turn))
        .add("severity", event.severity)
        .add("tone", event.tone)
        .add("draft", json.dumps(draft, sort_keys=True))
        .add("targets", list(targets))
        .add("effect_caps", caps)
        .add("subject", [f"{k}: {v}" for k, v in sorted(names.items())])
    )
    if event.person_ids and event.person_ids[0] in state.sub(Members).active_ids(PLAYER_ORG_ID):
        view = summary_view(
            state.sub(Members), PLAYER_ORG_ID, event.person_ids[0], state.turn, data,
            state.sub(Recruitment),
        )  # fmt: skip
        if event.person_ids[0] != head:
            facts = member_facts(view, facts).add("member_morale", view.morale_band or "unknown")
    es = state.sub(EventsState)
    recent = [e.title for e in es.events if e.id != event.id and e.title][-bal.recent_summaries :]
    stories = [s.summary for s in es.storylines if s.status == "active"]
    facts = facts.add("recent_events", recent).add("storylines", stories)
    system = _event_system().format(body_words=bal.body_words, summary_words=bal.summary_words)
    kind = STORY_MODEL_KIND if event.storyline_id is not None else EVENT_MODEL_KIND
    prompt = EventPrompt(event.id, kind, system, facts.render(), draft, retry_note)
    return Built(prompt, (*names.values(), *recent, *stories, org_name(state)))


# --- texts ----------------------------------------------------------------------------------------


def _band(value: float | None, edges: tuple[float, float]) -> str:
    if value is None:
        return "unsettled"
    return "low" if value < edges[0] else "high" if value >= edges[1] else "steady"


def _heat(state: CoreState, data: GameData) -> tuple[str, str]:
    heat, terms = state.sub(Heat), data.balance.heat
    return band_name(terms, heat.org_bp), band_name(terms, heat.value("press", PRESS_ID))


def _param(item: LogItem, key: str) -> object:
    return dict(item.params).get(key)


def _count(words: Iterable[str]) -> str:
    counts: dict[str, int] = {}
    for w in words:
        counts[w] = counts.get(w, 0) + 1
    return ", ".join(f"{n} {w}" for w, n in sorted(counts.items())) or "none"


def text_facts(
    note: TextNote,
    state: CoreState,
    data: GameData,
    logs: tuple[LogItem, ...],
    ledger: Ledger,
) -> tuple[dict[str, str], list[str]]:
    """The facts of one text, as plain strings by placeholder, and the names they carry.
    `logs` are the report items of the month the text is about (the month before it lands)."""
    month = note.turn - 1
    heat_band, press_band = _heat(state, data)
    facts: dict[str, str] = {
        "organisation": org_name(state),
        "month": month_label(state, month),
        "heat_band": heat_band,
        "press_band": press_band,
        "dirty_cash": money_text(ledger.balance("D1000_cash")),
    }
    names = [facts["organisation"]]
    council = state.sub(Council)
    cb = data.balance.council
    edges = data.balance.events.texts.confidence_bands
    mood = _band(mean_confidence(council, state.turn, cb, player_person(state)), edges)
    if note.kind == "field_report":
        facts["shipments"] = _count(
            str(_param(i, "outcome")).replace("_", " ") for i in logs if i.kind == "shipment_result"
        )
        facts["raids"] = str(sum(1 for i in logs if i.kind == "site_raided"))
        facts["cases"] = str(len(state.sub(Enforcement).open_cases()))
        wars = war_lines(state, data, logs)  # PL-M8b
        if wars:
            facts["wars"] = "; ".join(wars)
            conflict, all_rivals = state.sub(Conflict), state.sub(Rivals)
            for item in logs:
                war = conflict.war(item.link_id or 0) if item.kind == "war_report" else None
                rival = None if war is None else all_rivals.rival(war.other(PLAYER_ORG_ID))
                if rival is not None and war is not None and war.side_of(PLAYER_ORG_ID):
                    names.append(rival.name)
    elif note.kind == "council_minutes":
        holders = [name_of(state, h.person_id) for h in council.holders if h.seated]
        names += holders
        facts["holders"] = ", ".join(holders) or "none"
        motions = [
            f"The {m.kind} motion {m.status}."
            for m in council.motions
            if m.status != "open" and m.resolved_turn == month
        ]
        facts["motions"] = " ".join(motions) or "No motion was decided."
        facts["confidence_band"] = mood
    elif note.kind == "informant_tip":
        if note.ref_id is not None:
            subject = name_of(state, note.ref_id)
            reading = state.sub(Enforcement).suspicion(note.ref_id)
            facts["reading"] = (
                "unknown"
                if reading is None
                else f"{SUSPICION_LABELS[reading.low]} to {SUSPICION_LABELS[reading.high]}"
            )
        else:
            subject = (
                PlazaWorld(state, data).item_name(note.ref) if note.ref else "the organisation"
            )
            facts["reading"] = "a new case"
        facts["subject"] = subject
        names.append(subject)
    elif note.kind == "monthly_digest":  # PL-M17: shown values and counts only
        facts.update(digest_facts(state, data, month))
        names += digest_names(state, month)
    elif note.kind == "sitdown_report":  # PL-M15: how it ended, as the Sit-downs screen says
        facts.update(sitdown_facts(state, note.ref_id))
        names.append(facts["counterpart"])
    elif note.kind == "year_end_report":
        year = note.ref_id if note.ref_id is not None else turn_to_ym(month, state.meta.start_ym)[0]
        first = month - 11
        facts["year"] = str(year)
        facts["revenue"] = money_text(ledger.total("D4000_sales", first, month))
        facts["plaza_tax"] = money_text(ledger.total("D4100_plaza_tax", first, month))
        facts["plazas_held"] = str(len(state.sub(Territory).held_ids()))
        facts["clean_cash"] = money_text(ledger.balance("C1000_cash"))
        members = state.sub(Members)
        mine = [e for e in members.employments if e.entity_id == PLAYER_ORG_ID]
        facts["members"] = str(len(members.active_ids(PLAYER_ORG_ID)))
        facts["joined"] = str(sum(1 for e in mine if first <= e.start_turn <= month))
        facts["lost"] = str(
            sum(1 for e in mine if e.end_turn is not None and first <= e.end_turn <= month)
        )
        facts["council"] = f"{len(council.seated())} seated holders, mood {mood}"
        critical = [
            e.title
            for e in state.sub(EventsState).events
            if e.severity == "critical" and first < e.turn <= month + 1 and e.title
        ]
        facts["criticals"] = "; ".join(critical) or "none"
        rivals = [
            f"{r.name} ({BANDS[strength_band(data.balance.rivals, r)]})"
            for r in state.sub(Rivals).active()
        ]
        names += [r.name for r in state.sub(Rivals).active()]
        facts["rivals"] = ", ".join(rivals) or "none"
    return facts, names


def sitdown_facts(state: CoreState, result_id: int | None) -> dict[str, str]:
    """A sit-down's facts: who, over what, in how many rounds and how it ended. Never a chance,
    a mood or how near an ask came."""
    from plaza.sim.sitdowns.state import AGREED, COUNCIL, PRODUCER, TRUCE, Sitdowns
    from plaza.sim.sitdowns.views import ABOUT_LABELS, result_text, subject_text

    r = next((x for x in state.sub(Sitdowns).results if x.id == result_id), None)
    if r is None:
        return {"counterpart": "a counterpart"}
    label = ABOUT_LABELS[r.about]
    facts = {
        "counterpart": r.name,
        "about": subject_text(state, r.about, r.subject_id) or label[:1].lower() + label[1:],
        "rounds": str(r.rounds),
        "outcome": result_text(r),
    }
    if r.end == AGREED and r.about not in (COUNCIL, TRUCE):
        facts["runs"] = (
            "It runs for a year of offers, from the next one."
            if r.about == PRODUCER
            else "It runs for a year."
        )
    return facts


def digest_facts(state: CoreState, data: GameData, month: int) -> dict[str, str]:
    """The digest's facts: who ran which area, counts of decisions, events answered and
    proposals waiting, and areas with no time. Never a quality, score or mistake."""
    from plaza.sim.automation.state import Automation

    auto = state.sub(Automation)
    months = auto.months_of(month)
    areas = [
        f"{data.automation.area(m.area).label.lower()} ({name_of(state, m.owner_id)})"
        for m in months
    ]
    waiting = [p for p in auto.waiting() if p.turn <= month]
    facts = {
        "areas": ", ".join(areas) or "no area",
        "decisions": str(sum(m.decisions for m in months)),
        "events": str(sum(len(m.events_answered) for m in months)),
        "proposals": f"{len(waiting)} proposal(s)" if waiting else "nothing",
    }
    short = [data.automation.area(m.area).label.lower() for m in months if m.no_time]
    if short:
        facts["no_time"] = ", ".join(short)
    return facts


def digest_names(state: CoreState, month: int) -> list[str]:
    from plaza.sim.automation.state import Automation

    return [name_of(state, m.owner_id) for m in state.sub(Automation).months_of(month)]


def render_text(kind: str, facts: Mapping[str, str], data: GameData) -> tuple[str, str]:
    """The offline title and body: each line rendered, a line naming a missing fact left out."""
    template = data.texts.of(kind)

    def fill(line: str) -> str | None:
        try:
            return line.format_map(dict(facts))
        except KeyError:
            return None

    title = fill(template.title) or data.texts.of(kind).title
    body = " ".join(line for line in (fill(x) for x in template.lines) if line)
    return title, body


def text_prompt(
    note: TextNote,
    state: CoreState,
    data: GameData,
    logs: tuple[LogItem, ...],
    ledger: Ledger,
) -> Built[TextPrompt]:
    facts, names = text_facts(note, state, data, logs, ledger)
    title, body = render_text(note.kind, facts, data)
    public = PublicFacts()
    for key, value in sorted(facts.items()):
        public.add(key, value)
    kind = text_kinds()[note.kind]
    prompt = TextPrompt(note.kind, kind.system, public.render(), body)
    return Built(prompt, tuple(names), title)


__all__: Final = [
    "NO_LEDGER",
    "STORY_TEXT_KINDS",
    "Built",
    "Ledger",
    "event_prompt",
    "render_text",
    "text_facts",
    "text_prompt",
]

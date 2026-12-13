"""The events phases (PL-M8 sub-task 5; TST formulas.md 16; TST ADR-0006).

- `answers` (slot `decisions`, after `world_and_policy_shocks`): last month's events still open
  resolve to their first choice (the cautious one, Reece's addition 2), critical ones too: the
  API refuses Continue while a critical event waits (`check_continue`), so a critical event
  reaches this phase unanswered only in a headless run (a script, the CLI, the reference
  players), which answers it with its first choice like TST's scripts. Effects apply through
  `plaza.sim.events_effects`; money posts to the dirty book.
- `events` (slot `report`): each storyline's due ending is queued (`plaza.sim.events_story`),
  the director picks next month's events from Plaza's triggers (`plaza.sim.events_world`; stream
  `events`, key (turn,)), running storylines are re-armed, and every new event gets its
  template's words and choices at once (`template_draft`, checked by `validate_draft`), so its
  status is `open` and a run needs no service. The event service may rewrite the words after
  the turn commits (sub-task 10); the choices' effects never change.

With `events.enabled: false` both phases do nothing (the equivalence check with `main`).
"""

from __future__ import annotations

from dataclasses import replace
from typing import Final

from simcore.events.catalog import parse_target
from simcore.events.config import SlotCooldowns
from simcore.events.content import BoundContent, ContentRules
from simcore.events.director import Director, Subject, eligible_targets
from simcore.events.effects import Resolver, check_continue
from simcore.events.formulas import cash_base_cents
from simcore.events.models import EventsState, GameEvent, with_event
from simcore.events.validate import DraftRules, ValidatedEvent, template_draft, validate_draft
from simcore.kernel.ledger import LedgerEntry
from simcore.kernel.log import LogItem
from simcore.state import CoreState
from simcore.turn import TurnContext

from plaza.sim.books_month import dirty_cash_of
from plaza.sim.data_models import GameData
from plaza.sim.events_catalog import CATALOG, MEMBER_LEAVES, SCHEME, STREAM
from plaza.sim.events_effects import EventEffects
from plaza.sim.events_state import EventNotes
from plaza.sim.events_story import after_director, make_room, queue_endings, update_notes
from plaza.sim.events_texts import queue_texts
from plaza.sim.events_world import PlazaWorld, money_text, rival_bands
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.structure import player_person, staff

__all__: Final = [
    "answers_phase",
    "check_continue",
    "director",
    "events_phase",
    "resolver",
]


class Host:
    """sim-core's `EventsHost` over Plaza's state."""

    def events_of(self, state: CoreState) -> EventsState:
        return state.sub(EventsState)

    def with_events(self, state: CoreState, events: EventsState) -> CoreState:
        return state.with_sub(events)


def director(data: GameData) -> Director:
    bal = data.balance.events
    return Director(
        CATALOG,
        SCHEME,
        data.events.templates,
        bal,
        SlotCooldowns(party=bal.rival_cooldown_turns, project=bal.plaza_cooldown_turns),
    )


def content_rules() -> ContentRules[CoreState]:
    """Plaza's engine-side content rules: no one is real (PL-0008 section 3), so no subject
    rule; the player is never sent away by an event. The words' rules are the LLM
    validator's (`plaza.llm.validator`), and every template passes the guard at load."""
    rules = ContentRules[CoreState]()

    @rules.effect_rule
    def _not_the_player(state: CoreState, effect_type: str, target: str) -> str | None:
        kind, ids = parse_target(target)
        if effect_type == MEMBER_LEAVES and kind == "person" and ids == (player_person(state),):
            return "an event may not send the player away"
        return None

    return rules


CONTENT: Final = content_rules()


def draft_rules(data: GameData) -> DraftRules:
    bal = data.balance.events
    return DraftRules(CATALOG, SCHEME, bal, bal.body_words, bal.summary_words)


def resolver(data: GameData, effects: EventEffects) -> Resolver[CoreState, LedgerEntry, LogItem]:
    return Resolver(
        Host(), effects.handlers(), CATALOG, SCHEME, data.balance.events, director(data).template
    )


def month_income(ctx: TurnContext, data: GameData) -> int:
    """The month's dirty income so far (the cash cap's revenue term)."""
    income = {a.code for a in data.accounts.accounts if a.book == "dirty" and a.type == "income"}
    return sum(
        -line.amount
        for e in ctx.entries
        if e.entity_id == PLAYER_ORG_ID
        for line in e.lines
        if line.account in income
    )


def write_words(
    es: EventsState,
    state: CoreState,
    data: GameData,
    world: PlazaWorld,
    first_new_id: int,
    content: BoundContent,
) -> EventsState:
    """Every new pending event gets its template's own words and choices (16.4)."""
    d = director(data)
    rules = draft_rules(data)
    head = world.head_id
    for event in es.events:
        if event.id < first_new_id or event.status != "pending":
            continue
        template = d.template(event.template_id)
        draft = template_draft(
            event,
            template,
            world.names(world_subject(event)),
            rules=rules,
            head_id=head,
            content=content,
            amount_text=lambda cents: money_text(round(cents)),
        )
        out = validate_draft(
            draft,
            template=template,
            severity=event.severity,
            targets=eligible_targets(event, SCHEME, head),
            cash_base_cents=event.cash_base_cents,
            rules=rules,
            content=content,
        )
        if not isinstance(out, ValidatedEvent):  # a template that fails its own check
            raise AssertionError(f"template {template.id} fails its own draft check: {out.reason}")
        es = with_event(
            es,
            replace(
                event,
                status="open",
                title=out.title,
                body=out.body,
                choices=out.choices,
                source="template",
            ),
        )
    return es


def world_subject(event: GameEvent) -> Subject:
    return Subject(
        event.person_ids,
        event.unit_id,
        event.party_id,
        event.project_id,
        event.area,
        event.months,
        event.amount_cents,
    )


def answers_phase(ctx: TurnContext) -> TurnContext:
    """1b. Last month's open events resolve to their first choice (sub-task 5)."""
    data = ctx.data
    assert isinstance(data, GameData)
    if not data.balance.events.enabled:
        return ctx
    if not ctx.state.sub(EventsState).open_events(PLAYER_ORG_ID):
        return ctx
    effects = EventEffects(data, ctx.rng, dirty_cash_of(ctx.balances))
    state, entries, logs = resolver(data, effects).auto_resolve(
        ctx.state, PLAYER_ORG_ID, ctx.turn, critical=True, content=CONTENT.bind(ctx.state)
    )
    return ctx.with_state(state).post(*entries).log(*logs)


def events_phase(ctx: TurnContext) -> TurnContext:
    """11. The event director (sub-tasks 3-6)."""
    data = ctx.data
    assert isinstance(data, GameData)
    if not data.balance.events.enabled:
        return ctx
    state = ctx.state
    notes = state.sub(EventNotes)
    world = PlazaWorld(state, data, ctx.log_items, ctx.start)
    endings = queue_endings(state.sub(EventsState), state, data, notes, ctx.log_items)
    first = endings.es.next_event_id
    bal = data.balance.events
    base = cash_base_cents(
        dirty_cash_of(ctx.balances), month_income(ctx, data), bal.cash_revenue_months
    )
    content = CONTENT.bind(state)
    es, _requests = director(data).direct(
        endings.es,
        entity_id=PLAYER_ORG_ID,
        turn=ctx.turn,
        staff_ids=frozenset(staff(state)),
        world=world,
        rng=ctx.rng,
        stream=STREAM,
        cash_base=base,
        content=content,
    )
    es = after_director(es, first, endings.ended, ctx.turn, bal.progress_months)
    es = make_room(es, ctx.turn, data)
    es = write_words(es, state, data, world, first, content)
    notes = update_notes(notes, es, state, data, rival_bands(state, data))
    notes = queue_texts(notes, state, data, ctx.log_items, ctx.start)
    return ctx.with_state(state.with_sub(es).with_sub(notes))

"""Colleague relationships (PL-M10c sub-task 9; PL-M8 question 9; ADR PL-0020 section 6).

sim-core's `colleagues_month` runs once a month, at the end of the people phase, over the pairs
that work together: each member and the leader of their unit, and each seated plaza holder and
the leader. A pair forms at its start value from the two temperaments; Plaza has no behaviour
tags, so each pair drifts back toward its start; it is dropped when either person leaves.
Nothing draws.

A pair's value is a true value: only its label (hostile, strained, neutral, good, close) is
shown, in the Person screen, the council's Explain and event texts.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from simcore.events.colleagues import (
    clamp_relationship,
    colleagues_month,
    pair_key,
    relationship_label,
    relationship_start,
    with_pair_value,
)
from simcore.events.config import ColleaguesBalance
from simcore.events.models import ColleaguePair, EventsState, with_pairs
from simcore.state import CoreState

from plaza.sim.council_state import Council
from plaza.sim.data_models import GameData
from plaza.sim.members import Members

TEMPERAMENT: Final = "temperament"
NEUTRAL: Final = "neutral"  # the label of a pair not yet formed
NO_PUSH: Final = 0.0  # Plaza has no behaviour tags
UNIT_LEADER: Final = "unit leader"
THE_LEADER: Final = "the leader"


def working_pairs(state: CoreState) -> tuple[tuple[int, int], ...]:
    """The pairs that work together this month, each (a, b) with a < b, sorted: each member
    and the leader of their unit (a member of the root, the leader), each seated holder and
    the leader."""
    from plaza.sim.structure import org_view, player_person

    view = org_view(state)
    pairs: set[tuple[int, int]] = set()
    for pid, unit_id in view.unit_of.items():
        leader = view.leader_of(unit_id)  # the root's leader is the root leader
        if leader is not None and leader != pid:
            pairs.add(pair_key(pid, leader))
    head = player_person(state)
    for holder in state.sub(Council).seated():
        if holder.person_id != head:
            pairs.add(pair_key(holder.person_id, head))
    return tuple(sorted(pairs))


def _temperament(state: CoreState, person_id: int) -> float:
    person = state.sub(Members).person(person_id)
    return 10.0 if person is None else person.personality[TEMPERAMENT]


def colleagues_step(state: CoreState, data: GameData) -> CoreState:
    """The month's step for every working pair (sim-core's `colleagues_month`)."""
    from plaza.sim.structure import staff

    if not data.balance.events.enabled:  # events off keeps the events sub-state empty;
        return state  # with no tags, only events move a pair off its (neutral) start
    cfg = data.balance.events.colleagues
    es = colleagues_month(
        state.sub(EventsState),
        working_pairs(state),
        frozenset(staff(state)),
        state.turn,
        cfg,
        temperament=lambda pid: _temperament(state, pid),
        push=lambda _pid: NO_PUSH,
    )
    return state.with_sub(es)


def label_of(state: CoreState, cfg: ColleaguesBalance, a: int, b: int) -> str:
    """The pair's label; `neutral` for a pair not yet formed."""
    pair = state.sub(EventsState).pair(a, b)
    return NEUTRAL if pair is None else relationship_label(pair.value, cfg)


def label_midpoint(label: str, cfg: ColleaguesBalance) -> float:
    """The middle of a label's band on the relationship range."""
    hostile, strained, good, close = cfg.label_bounds
    bands = {
        "hostile": (cfg.range.lo, hostile),
        "strained": (hostile, strained),
        "neutral": (strained, good),
        "good": (good, close),
        "close": (close, cfg.range.hi),
    }
    lo, hi = bands[label]
    return (lo + hi) / 2


def nudge_pair(state: CoreState, data: GameData, a: int, b: int, points: float) -> CoreState:
    """An event's change to a pair's value, clamped to the range. A pair not yet formed forms
    at its start value first (`rising_star`'s "learn from the leader")."""
    cfg = data.balance.events.colleagues
    if a == b:
        return state
    es = state.sub(EventsState)
    x, y = pair_key(a, b)
    pair = es.pair(x, y)
    if pair is None:
        start = relationship_start(_temperament(state, x), _temperament(state, y), cfg)
        pair = ColleaguePair(x, y, start, start, state.turn)
        es = with_pairs(es, (*es.colleagues, pair))
    value = clamp_relationship(pair.value + points, cfg)
    return state.with_sub(with_pair_value(es, x, y, value))


# --- the Person screen (labels only) ----------------------------------------------------------


@dataclass(frozen=True, slots=True)
class RelationshipView:
    """A member's relationship with someone they work with, as a label (never its value)."""

    role: str  # "unit leader" or "the leader"
    person_id: int
    name: str
    label: str


def relationships_of(
    state: CoreState, data: GameData, person_id: int
) -> tuple[RelationshipView, ...]:
    """The member's relationship with the leader of their unit and with the leader."""
    from plaza.sim.member_views import full_name
    from plaza.sim.structure import org_view, player_person

    def name(pid: int) -> str:
        person = state.sub(Members).person(pid)
        return str(pid) if person is None else full_name(person)

    cfg = data.balance.events.colleagues
    view = org_view(state)
    head = player_person(state)
    out = []
    leader = view.leader_of(view.unit_of.get(person_id)) if person_id in view.unit_of else None
    if leader is not None and leader not in (person_id, head):
        label = label_of(state, cfg, person_id, leader)
        out.append(RelationshipView(UNIT_LEADER, leader, name(leader), label))
    if person_id != head:
        label = label_of(state, cfg, person_id, head)
        out.append(RelationshipView(THE_LEADER, head, name(head), label))
    return tuple(out)

"""PL-M10c sub-task 9 (PL-M8 question 9; ADR PL-0020 section 6): colleague relationships.
Pairs that work together form, step and drop; the council's relationship term reads the
holder-leader pair's label; two minor events; labels only, never values, leave the engine."""

from __future__ import annotations

from dataclasses import fields, replace

import pytest
from hypothesis import given
from hypothesis import strategies as st
from simcore.events.colleagues import relationship_label, relationship_start
from simcore.events.models import ColleaguePair, EventsState, with_pairs
from simcore.state import CoreState

from plaza.sim.colleagues import (
    NEUTRAL,
    THE_LEADER,
    UNIT_LEADER,
    colleagues_step,
    label_midpoint,
    label_of,
    nudge_pair,
    relationships_of,
    working_pairs,
)
from plaza.sim.council import relationship_label_term
from plaza.sim.council_state import Council
from plaza.sim.council_views import target_lines
from plaza.sim.data_models import GameData
from plaza.sim.events_effects import EventEffects
from plaza.sim.events_world import PlazaWorld
from plaza.sim.members import Members
from plaza.sim.org_actions import CreateUnit, MoveMember, SetUnitLeader
from plaza.sim.org_actions import apply_action as org_action
from plaza.sim.streams import rng_factory
from plaza.sim.structure import org_view, player_person, staff
from tests.support import Game, started
from tests.unit.test_council import council_game

LABELS = ("hostile", "strained", "neutral", "good", "close")


def _cfg(data: GameData):  # type: ignore[no-untyped-def]
    return data.balance.events.colleagues


def test_pairs_form_at_their_start_from_temperaments(data: GameData) -> None:
    state = colleagues_step(started(data), data)
    pairs = state.sub(EventsState).colleagues
    assert pairs and tuple(p.key for p in pairs) == working_pairs(state)
    members = state.sub(Members)
    for p in pairs:
        a, b = members.person(p.a), members.person(p.b)
        assert a is not None and b is not None
        start = relationship_start(
            a.personality["temperament"], b.personality["temperament"], _cfg(data)
        )
        assert p.start == start
        # one month's step from the start with no push drifts nowhere
        assert p.value == start and p.since_turn == state.turn


def test_each_member_pairs_with_their_unit_leader(data: GameData) -> None:
    state = started(data)
    view = org_view(state)
    pairs = set(working_pairs(state))
    for pid, unit_id in view.unit_of.items():
        leader = view.units[unit_id].leader_id if unit_id in view.units else None
        if leader is not None and leader != pid:
            assert (min(pid, leader), max(pid, leader)) in pairs


def test_a_pair_drifts_back_to_its_start_and_drops_when_someone_leaves(data: GameData) -> None:
    state = colleagues_step(started(data), data)
    pair = state.sub(EventsState).colleagues[0]
    pushed = nudge_pair(state, data, pair.a, pair.b, 30.0)
    moved = pushed.sub(EventsState).pair(pair.a, pair.b)
    assert moved is not None and moved.value == pair.value + 30.0
    stepped = colleagues_step(pushed, data).sub(EventsState).pair(pair.a, pair.b)
    assert stepped is not None
    expected = moved.value + _cfg(data).drift * (moved.start - moved.value)
    assert stepped.value == pytest.approx(expected)
    # someone leaves: the pair goes
    members = state.sub(Members)
    gone = pair.a if pair.a != player_person(state) else pair.b
    ended = tuple(
        replace(e, status="ended", end_turn=state.turn) if e.person_id == gone else e
        for e in members.employments
    )
    left = state.with_sub(replace(members, employments=ended))
    assert colleagues_step(left, data).sub(EventsState).pair(pair.a, pair.b) is None


@given(value=st.floats(-100, 100), push=st.floats(-60, 60))
def test_a_nudge_stays_in_range(data: GameData, value: float, push: float) -> None:
    state = colleagues_step(started(data), data)
    p = state.sub(EventsState).colleagues[0]
    es = with_pairs(state.sub(EventsState), (replace(p, value=value),))
    out = nudge_pair(state.with_sub(es), data, p.a, p.b, push).sub(EventsState).pair(p.a, p.b)
    assert out is not None and -100.0 <= out.value <= 100.0


def test_labels_and_their_midpoints(data: GameData) -> None:
    cfg = _cfg(data)
    assert [relationship_label(v, cfg) for v in (-60, -30, 0, 30, 70)] == list(LABELS)
    mids = [label_midpoint(label, cfg) for label in LABELS]
    assert mids == sorted(mids) and label_midpoint(NEUTRAL, cfg) == 0.0
    assert label_of(started(data), cfg, 1, 999) == NEUTRAL  # no pair yet reads neutral


def test_the_council_term_reads_the_label(data: GameData) -> None:
    cb, cfg = data.balance.council, _cfg(data)
    span = cb.confidence.relationship_span
    terms = [relationship_label_term(label, cb, cfg) for label in LABELS]
    assert terms == sorted(terms)
    assert relationship_label_term("neutral", cb, cfg) == 0.0
    assert relationship_label_term("close", cb, cfg) == pytest.approx(span * 80 / 100)
    assert relationship_label_term("hostile", cb, cfg) == pytest.approx(-span * 75 / 100)


def test_a_holders_step_names_the_label_and_sums(data: GameData) -> None:
    game, people = council_game(data, holders=2)
    holder = people[0]
    head = player_person(game.state)
    game.state = nudge_pair(game.state, data, holder, head, 70.0)
    game.advance()
    h = next(x for x in game.state.sub(Council).holders if x.person_id == holder)
    label = label_of(game.state, _cfg(data), holder, head)
    assert h.relationship_label in LABELS
    assert h.t_relationship == pytest.approx(
        relationship_label_term(h.relationship_label, data.balance.council, _cfg(data))
    )
    assert label in ("good", "close")
    lines = target_lines(h)
    assert any(f"Relationship with the leader: {h.relationship_label}" in x.label for x in lines)
    assert lines[-1].label == "Target"
    assert sum(x.value for x in lines[:-1]) == pytest.approx(h.last_target, abs=0.05)


def test_the_colleagues_effect_moves_the_pair(data: GameData) -> None:
    state = colleagues_step(started(data), data)
    head = player_person(state)
    member = next(p for p in staff(state) if p != head)
    fx = EventEffects(data, rng_factory(1), 0)
    out = fx.colleagues(state, None, None, "pair", (member,), 12.0).state  # type: ignore[arg-type]
    before = state.sub(EventsState).pair(min(member, head), max(member, head))
    after = out.sub(EventsState).pair(min(member, head), max(member, head))
    assert after is not None
    base = before.value if before else after.start
    assert after.value == pytest.approx(base + 12.0)


@pytest.mark.parametrize(
    ("value", "trigger"), [(-30.0, "colleague_clash"), (30.0, "colleague_bond")]
)
def test_pair_events_trigger_on_the_label(data: GameData, value: float, trigger: str) -> None:
    state = _crew(data)
    head = player_person(state)
    pair = next(p for p in state.sub(EventsState).colleagues if head not in p.key)
    pairs = state.sub(EventsState).colleagues
    es = with_pairs(
        state.sub(EventsState),
        tuple(replace(p, value=value) if p.key == pair.key else p for p in pairs),
    )
    world = PlazaWorld(state.with_sub(es), data)
    hits = [h for h in world.trigger_hits() if h.trigger == trigger]
    assert [h.person_ids for h in hits] == [pair.key]
    names = world.names(_subject(pair.key))
    assert names["relationship"] == relationship_label(value, _cfg(data))
    # a neutral pair names no event
    calm = PlazaWorld(state, data)
    assert not [h for h in calm.trigger_hits() if h.trigger.startswith("colleague_")]


def _crew(data: GameData) -> CoreState:
    """A crew of members 3 and 4 led by member 3, one month's pairs formed."""
    state = org_action(started(data), CreateUnit("crew", "Lab"), data)
    for pid in (3, 4):
        state = org_action(state, MoveMember(pid, 1), data)
    state = org_action(state, SetUnitLeader(1, 3), data)
    return colleagues_step(state, data)


def _subject(ids: tuple[int, int]):  # type: ignore[no-untyped-def]
    from simcore.events.director import Subject

    return Subject(person_ids=ids)


def test_the_person_view_shows_labels_only(data: GameData) -> None:
    state = colleagues_step(started(data), data)
    head = player_person(state)
    member = next(p for p in staff(state) if p != head)
    rels = relationships_of(state, data, member)
    assert rels and rels[-1].role == THE_LEADER
    assert all(r.role in (UNIT_LEADER, THE_LEADER) and r.label in LABELS for r in rels)
    # no field carries a number for the relationship itself
    assert {f.name for f in fields(rels[0])} == {"role", "person_id", "name", "label"}
    assert relationships_of(state, data, head) == ()


def test_a_played_year_keeps_pairs_to_staff(data: GameData) -> None:
    game = Game(data)
    for _ in range(12):
        game.advance()
        es = game.state.sub(EventsState)
        active = set(staff(game.state))
        assert all(p.a < p.b and {p.a, p.b} <= active for p in es.colleagues)
        assert all(-100 <= p.value <= 100 for p in es.colleagues)


def test_rising_star_c_raises_the_pair(data: GameData) -> None:
    template = next(t for t in data.events.templates if t.id == "rising_star")
    choice = next(c for c in template.choices if c.key == "C")
    assert any(e.type == "colleagues" and e.target == "pair" for e in choice.effects)


def test_colleague_pairs_round_trip(data: GameData) -> None:
    from plaza.db.events_io import pair_row

    p = ColleaguePair(2, 5, -13.4, -13.0, 3)
    assert ColleaguePair(**pair_row(p)) == p

"""PL-M8 sub-tasks 3-6: the director on Plaza's triggers, the effects, the storylines.

- every template's first choice is the cautious one (Reece's addition 2);
- a seeded run gives the same events, and every event gets its template's words at once;
- triggers read shown values only: changing hidden values leaves the month's hits alone;
- effects keep their ranges, never spend more dirty cash than there is, and never send the
  player away;
- each storyline ends in its offline template when the state says so.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from simcore.events.models import Effect, EventsState, GameEvent, Storyline, with_storyline
from simcore.kernel.ledger import apply_entries
from simcore.kernel.rng import RngFactory

from plaza.loader import load_game_data
from plaza.sim.books import DIRTY_CASH, chart
from plaza.sim.council_state import Council
from plaza.sim.data_models import GameData
from plaza.sim.events_catalog import (
    CASH,
    CATALOG,
    DECLINE_TRUCE,
    ESCALATE_WAR,
    HEAT,
    MEMBER_LEAVES,
    PRESS,
    RELATION,
)
from plaza.sim.events_effects import EventEffects
from plaza.sim.events_state import EventNotes
from plaza.sim.events_story import ENDING_KEY, PROGRESS, queue_endings
from plaza.sim.events_world import PlazaWorld
from plaza.sim.members import Members
from plaza.sim.rivals_state import Rivals
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.streams import rng_factory
from plaza.sim.structure import player_person, staff
from tests.support import Game

DATA_DIR = Path(__file__).resolve().parents[2] / "plaza" / "data"


@pytest.fixture(scope="module")
def data() -> GameData:
    return load_game_data(DATA_DIR)


@pytest.fixture(scope="module")
def played(data: GameData) -> Game:
    game = Game(data, seed=3)
    game.advance(48)
    return game


# --- Reece's addition 2: the first choice is the cautious one ----------------------------------


def _cautious(effect_type: str, share: float) -> bool:
    """No spending, no escalation, no new exposure."""
    if effect_type in (CASH, RELATION) and share < 0:
        return False
    if effect_type in (HEAT, PRESS) and share > 0:
        return False
    if effect_type in (ESCALATE_WAR, DECLINE_TRUCE):  # PL-M8b: escalation
        return False
    return effect_type != MEMBER_LEAVES


def test_every_templates_first_choice_is_the_cautious_one(data: GameData) -> None:
    for template in data.events.templates:
        first = template.choices[0]
        assert all(_cautious(e.type, e.share) for e in first.effects), template.id
        for other in template.choices[1:]:  # and no later choice is cheaper
            cost = sum(-e.share for e in other.effects if e.type == CASH and e.share < 0)
            first_cost = sum(-e.share for e in first.effects if e.type == CASH and e.share < 0)
            assert first_cost <= cost, template.id


def test_every_catalog_storyline_has_its_progress_and_endings(data: GameData) -> None:
    ids = {t.id for t in data.events.templates}
    assert set(PROGRESS.values()) <= ids
    assert set(ENDING_KEY) <= ids
    assert set(ENDING_KEY.values()) == set(PROGRESS)
    for template_id in ENDING_KEY:
        assert data.events.template(template_id).trigger in CATALOG.engine_queued


# --- the director ---------------------------------------------------------------------------------


def test_a_seeded_run_repeats_and_every_event_is_written(data: GameData, played: Game) -> None:
    again = Game(data, seed=3)
    again.advance(48)
    es = played.state.sub(EventsState)
    assert es == again.state.sub(EventsState)
    assert es.events, "four years bring events"
    for event in es.events:
        assert event.title and event.body and event.choices and event.source == "template"
        assert event.status in ("open", "auto", "answered")
        assert "{" not in event.title + event.body


def test_unanswered_events_take_their_first_choice(played: Game) -> None:
    for event in played.state.sub(EventsState).events:
        if event.status == "auto":
            assert event.chosen == event.choices[0].key


def test_events_off_leaves_the_sub_states_empty(data: GameData) -> None:
    from simcore.data import DataSet

    events = data.balance.events.model_copy(update={"enabled": False})
    sections = dict(data._set._sections)
    sections["balance"] = data.balance.model_copy(update={"events": events})
    off = GameData(DataSet(sections))  # type: ignore[arg-type]
    game = Game(off, seed=3)
    game.advance(24)
    assert game.state.sub(EventsState) == EventsState()
    assert game.state.sub(EventNotes) == EventNotes()


def test_triggers_read_shown_values_only(data: GameData, played: Game) -> None:
    """Hidden values (informant risk, true potential) changed: the month's hits are the same."""
    state = played.state
    members = state.sub(Members)
    people = tuple(
        replace(
            p,
            hidden=type(p.hidden)(tuple((k, 21.0 - v) for k, v in p.hidden.items)),
            potential_ability=210.0 - p.potential_ability,
        )
        for p in members.people
    )
    changed = state.with_sub(replace(members, people=people))
    before = PlazaWorld(state, data).trigger_hits()
    after = PlazaWorld(changed, data).trigger_hits()
    assert before == after


# --- effects -------------------------------------------------------------------------------


def _event(**kw: object) -> GameEvent:
    base = {
        "id": 1,
        "entity_id": PLAYER_ORG_ID,
        "turn": 1,
        "template_id": "quiet_month",
        "category": "operations",
        "severity": "minor",
        "trigger": "quiet_month",
        "strength": 0.2,
    }
    return GameEvent(**{**base, **kw})  # type: ignore[arg-type]


def test_cash_never_spends_more_than_the_dirty_cash(data: GameData, played: Game) -> None:
    fx = EventEffects(data, rng_factory(1), dirty_cash=5_000)
    out = fx.cash(
        played.state, _event(), Effect(CASH, "organisation:1", -9_000), "organisation", (1,), -9_000
    )
    (entry,) = out.entries
    assert sum(line.amount for line in entry.lines) == 0
    assert (
        dict(apply_entries({}, out.entries, chart(data)))[(PLAYER_ORG_ID, DIRTY_CASH, "USD")]
        == -5_000
    )
    assert fx.dirty_cash == 0
    assert (
        fx.cash(
            played.state, _event(), Effect(CASH, "organisation:1", -1), "organisation", (1,), -1
        ).entries
        == ()
    )


def test_member_leaves_never_sends_the_player_away(data: GameData, played: Game) -> None:
    fx = EventEffects(data, rng_factory(1), dirty_cash=0)
    me = player_person(played.state)
    out = fx.member_leaves(
        played.state, _event(), Effect(MEMBER_LEAVES, f"person:{me}", 0), "person", (me,), 0
    )
    assert out.state is played.state
    other = next(p for p in staff(played.state) if p != me)
    gone = fx.member_leaves(
        played.state, _event(), Effect(MEMBER_LEAVES, f"person:{other}", 0), "person", (other,), 0
    )
    assert other not in staff(gone.state)


@settings(max_examples=40, deadline=None)
@given(st.floats(-200, 200), st.floats(-500, 500))
def test_confidence_and_relation_keep_their_ranges(
    data: GameData, played: Game, conf: float, rel: float
) -> None:
    fx = EventEffects(data, rng_factory(1), dirty_cash=0)
    s = fx.confidence(
        played.state,
        _event(),
        Effect("confidence", "organisation:1", conf),
        "organisation",
        (1,),
        conf,
    ).state
    assert all(0 <= h.confidence <= 100 for h in s.sub(Council).holders)
    rival = s.sub(Rivals).active()[0]
    s = fx.relation(
        s, _event(), Effect(RELATION, f"rival:{rival.id}", rel), "rival", (rival.id,), rel
    ).state
    assert -100 <= s.sub(Rivals).rival(rival.id).relation(PLAYER_ORG_ID) <= 100  # type: ignore[union-attr]


# --- storylines ---------------------------------------------------------------------------


def _story(key: str, **kw: object) -> Storyline:
    return Storyline(
        id=1, entity_id=PLAYER_ORG_ID, key=key, title="t", step=2, started_turn=1, summary="s",
        next_template=PROGRESS[key], next_turn=99, **kw,  # type: ignore[arg-type]
    )  # fmt: skip


def test_an_informant_who_leaves_ends_in_its_template(data: GameData, played: Game) -> None:
    state = played.state
    gone = max(p.id for p in state.sub(Members).people) + 1  # no longer on the books
    es = with_storyline(EventsState(), _story("informant", person_ids=(gone,)))
    out = queue_endings(es, state, data, EventNotes(), ())
    assert out.ended == ((1, "informant_gone"),)
    (q,) = out.es.queued
    assert q.template_id == "informant_gone" and q.due_turn == state.turn + 1
    assert out.es.storylines[0].next_template is None


def test_a_collapsed_rival_and_a_peaked_rise_end(data: GameData, played: Game) -> None:
    state = played.state
    rival = state.sub(Rivals).active()[0]
    es = with_storyline(EventsState(), _story("rival_rise", party_id=rival.id))
    peak = data.balance.events.rival_peak_months
    quiet = EventNotes(rival_rises=((rival.id, state.turn - peak),))
    assert queue_endings(es, state, data, quiet, ()).ended == ((1, "rival_peaked"),)
    rising = EventNotes(rival_rises=((rival.id, state.turn),))
    assert queue_endings(es, state, data, rising, ()).ended == ()
    rivals = state.sub(Rivals)
    collapsed = state.with_sub(rivals.put(replace(rival, status="collapsed")))
    assert queue_endings(es, collapsed, data, rising, ()).ended == ((1, "rival_collapsed"),)


def test_the_run_rng_is_plazas() -> None:
    assert isinstance(rng_factory(1), RngFactory)

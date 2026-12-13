"""PL-M8b part A: war and alliance events (brief sub-tasks 1-5).

- the triggers fire from PL-M7b's report lines and the conflict sub-state, for the
  organisation's own wars only; a war on a held plaza is the fourth crisis;
- the war effects call PL-M7b's own actions and change nothing once a war has ended;
- the director writes the crisis as an open critical event, which blocks Continue, and an
  unanswered one takes its cautious first choice;
- the rival_rise storyline reaches its war ending;
- field reports carry the month's war lines, losses as bands.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest
from simcore.events.effects import check_continue
from simcore.events.models import Effect, EventsState, GameEvent, Storyline, with_storyline
from simcore.kernel.errors import CriticalEventOpenError
from simcore.state import CoreState
from simcore.turn import TurnContext

from plaza.loader import load_game_data
from plaza.sim.books import chart
from plaza.sim.conflict import break_alliance, form_alliance, log_item, open_war
from plaza.sim.conflict_state import TRUCE, Conflict, PendingTruce, War
from plaza.sim.data_models import GameData
from plaza.sim.events_catalog import (
    ACCEPT_TRUCE,
    CALM_WAR,
    CRISES,
    DECLINE_TRUCE,
    ESCALATE_WAR,
    ORGANISATION,
)
from plaza.sim.events_effects import EventEffects
from plaza.sim.events_month import CONTENT, events_phase, resolver
from plaza.sim.events_state import EventNotes
from plaza.sim.events_story import make_room, queue_endings
from plaza.sim.events_texts import loss_band, queue_texts, war_lines
from plaza.sim.events_world import PlazaWorld
from plaza.sim.rivals_state import Rivals
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.streams import rng_factory
from plaza.sim.territory import neighbour_ids
from plaza.sim.territory_state import Territory
from tests.support import opening_balances, started

DATA_DIR = Path(__file__).resolve().parents[2] / "plaza" / "data"
CASH = 10**9  # tunable-exempt: enough dirty cash for any test


@pytest.fixture(scope="module")
def data() -> GameData:
    return load_game_data(DATA_DIR)


def _rival_id(state: CoreState, n: int = 0) -> int:
    return state.sub(Rivals).active()[n].id


def _home(state: CoreState) -> int:
    return state.sub(Territory).home_plaza_id


def _on_home(data: GameData) -> tuple[CoreState, CoreState, War, tuple]:  # type: ignore[type-arg]
    """(before, after, war, logs): the first rival opens a war on the home plaza."""
    before = started(data)
    after, war, item = open_war(before, data, _rival_id(before), PLAYER_ORG_ID, _home(before))
    return before, after, war, (item,)


def _names(hits: list) -> list[str]:  # type: ignore[type-arg]
    return [h.trigger for h in hits]


# --- the triggers -------------------------------------------------------------------------------


def test_a_war_on_a_held_plaza_is_the_fourth_crisis(data: GameData) -> None:
    before, after, war, logs = _on_home(data)
    world = PlazaWorld(after, data, logs, before)
    crises = world.crisis_hits()
    assert "war_on_held_plaza" in CRISES
    assert _names(crises) == ["war_on_held_plaza"]
    hit = crises[0]
    assert hit.critical_ok and hit.party_id == war.attacker and hit.project_id == _home(after)
    assert hit.area == f"war:{war.id}"
    assert "war_opened" not in _names(world.trigger_hits())
    # a rival's war opens in its December council with no report line: still the crisis
    assert _names(PlazaWorld(after, data, (), before).crisis_hits()) == ["war_on_held_plaza"]
    assert PlazaWorld(after, data, (), after).crisis_hits() == []  # and not again next month
    assert world.item_name(hit.area) == f"the war with {after.sub(Rivals).rival(war.attacker).name}"  # type: ignore[union-attr]


def test_a_war_on_a_claim_is_a_major_event_not_a_crisis(data: GameData) -> None:
    before = started(data)
    terr = before.sub(Territory)
    home = terr.hold(_home(before))
    assert home is not None
    claim = sorted(neighbour_ids(data, home.plaza_id))[0]
    before = before.with_sub(terr.put(replace(home, plaza_id=claim, claim=True)))
    after, war, item = open_war(before, data, _rival_id(before), PLAYER_ORG_ID, claim)
    world = PlazaWorld(after, data, (item,), before)
    assert world.crisis_hits() == []
    hits = [h for h in world.trigger_hits() if h.trigger == "war_opened"]
    assert len(hits) == 1 and hits[0].project_id == claim and hits[0].party_id == war.attacker


def test_wars_between_rivals_are_not_the_organisations_news(data: GameData) -> None:
    before = started(data)
    r1, r2 = _rival_id(before, 0), _rival_id(before, 1)
    plaza = before.sub(Rivals).rival(r2).holdings[0].plaza_id  # type: ignore[union-attr]
    after, _war, item = open_war(before, data, r1, r2, plaza)
    world = PlazaWorld(after, data, (item,), before)
    assert world.crisis_hits() == []
    assert not {"war_opened", "war_exhaustion"} & set(_names(world.trigger_hits()))


@pytest.mark.parametrize("player_takes", [False, True])
def test_a_plaza_changing_hands_is_won_or_lost(data: GameData, player_takes: bool) -> None:
    _b, start, war, _logs = _on_home(data)
    taker = PLAYER_ORG_ID if player_takes else war.attacker
    plaza = _home(start)
    after = start.with_sub(start.sub(Conflict).put_war(replace(war, taken=((plaza, taker),))))
    item = log_item(start.turn, "war_plaza_taken", war.id, plaza="x", taker="a", loser="b")
    hits = PlazaWorld(after, data, (item,), start).trigger_hits()
    want = "war_plaza_won" if player_takes else "war_plaza_lost"
    found = [h for h in hits if h.trigger in ("war_plaza_won", "war_plaza_lost")]
    assert [h.trigger for h in found] == [want]
    assert found[0].project_id == plaza and found[0].party_id == war.attacker


def test_a_truce_offer_and_exhaustion_fire(data: GameData) -> None:
    _b, start, war, _logs = _on_home(data)
    conflict = start.sub(Conflict)
    side = war.side_of(PLAYER_ORG_ID)
    assert side is not None
    tired = war.with_totals(side, replace(war.totals(side), exhausted_months=1))
    after = start.with_sub(
        replace(conflict.put_war(tired), offers=(PendingTruce(war.id, start.turn),))
    )
    item = log_item(start.turn, "war_truce_offered", war.id, rival="r")
    names = _names(PlazaWorld(after, data, (item,), start).trigger_hits())
    assert "truce_offered" in names and "war_exhaustion" in names
    # a second month under the line is not news again
    again = PlazaWorld(after, data, (), after).trigger_hits()
    assert "war_exhaustion" not in _names(again)


def test_losses_past_the_line_are_exhaustion(data: GameData) -> None:
    _b, start, war, _logs = _on_home(data)
    side = war.side_of(PLAYER_ORG_ID)
    assert side is not None
    totals = replace(war.totals(side), starting_members=10, members_lost=0)
    start = start.with_sub(start.sub(Conflict).put_war(war.with_totals(side, totals)))
    line = data.balance.events.trigger["war_exhaustion"].at_least or 0
    lost = -(-line * 10 // 10_000)  # the first count at or past the line
    w = start.sub(Conflict).war(war.id)
    assert w is not None
    after = start.with_sub(
        start.sub(Conflict).put_war(w.with_totals(side, replace(totals, members_lost=lost)))
    )
    assert "war_exhaustion" in _names(PlazaWorld(after, data, (), start).trigger_hits())


def test_an_alliance_and_a_betrayal_fire(data: GameData) -> None:
    state = started(data)
    rid = _rival_id(state)
    state, alliance, _item = form_alliance(state, data, PLAYER_ORG_ID, rid)
    assert "alliance_formed" in _names(PlazaWorld(state, data).trigger_hits())
    state, _item = break_alliance(state, data, alliance.id, rid)
    hits = [h for h in PlazaWorld(state, data).trigger_hits() if h.trigger == "alliance_betrayed"]
    assert len(hits) == 1 and hits[0].party_id == rid
    # the organisation breaking it is no betrayal of the organisation
    state2, alliance2, _ = form_alliance(started(data), data, PLAYER_ORG_ID, rid)
    state2, _ = break_alliance(state2, data, alliance2.id, PLAYER_ORG_ID)
    assert "alliance_betrayed" not in _names(PlazaWorld(state2, data).trigger_hits())


# --- the effects --------------------------------------------------------------------------------


def _war_event(war: War, template: str = "truce_offered") -> GameEvent:
    return GameEvent(
        id=1, entity_id=PLAYER_ORG_ID, turn=0, template_id=template, category="conflict",
        severity="major", trigger=template, strength=0.6, area=f"war:{war.id}",
    )  # fmt: skip


def _apply(data: GameData, state: CoreState, war: War, effect: str) -> CoreState:
    effects = EventEffects(data, rng_factory(7), CASH)
    out = effects.war(state, _war_event(war), Effect(effect, ORGANISATION), ORGANISATION, (), 0.0)
    return out.state


def test_the_truce_effects_answer_the_offer(data: GameData) -> None:
    _b, start, war, _logs = _on_home(data)
    offered = start.with_sub(replace(start.sub(Conflict), offers=(PendingTruce(war.id, 0),)))
    accepted = _apply(data, offered, war, ACCEPT_TRUCE).sub(Conflict).war(war.id)
    assert accepted is not None and not accepted.active and accepted.end_reason == TRUCE
    declined = _apply(data, offered, war, DECLINE_TRUCE).sub(Conflict)
    assert declined.offers == () and declined.war(war.id).active  # type: ignore[union-attr]
    # no offer pending, or the war over: nothing changes
    assert _apply(data, start, war, ACCEPT_TRUCE) == start


def test_escalate_and_calm_set_the_organisations_side(data: GameData) -> None:
    _b, start, war, _logs = _on_home(data)
    side = war.side_of(PLAYER_ORG_ID)
    assert side is not None and war.intensity(side) == "pressure"
    up = _apply(data, start, war, ESCALATE_WAR)
    w = up.sub(Conflict).war(war.id)
    assert w is not None and w.intensity(side) == "open_conflict"
    spending = up.with_sub(up.sub(Conflict).put_war(w.with_spending(side, 500_000)))
    calm = _apply(data, spending, w, CALM_WAR).sub(Conflict).war(war.id)
    assert calm is not None and calm.intensity(side) == "pressure" and calm.spending(side) == 0
    top = start.with_sub(start.sub(Conflict).put_war(war.with_intensity(side, "all_out")))
    assert _apply(data, top, war, ESCALATE_WAR) == top


# --- the crisis in the director, and Continue ---------------------------------------------------


def _phase(data: GameData, before: CoreState, after: CoreState, logs: tuple) -> CoreState:  # type: ignore[type-arg]
    balances = dict(opening_balances(data))
    ctx = TurnContext(
        state=after, decisions=None, rng=rng_factory(7), balance=data.balance, data=data,
        chart=chart(data), opening_balances=balances, balances=balances, log_items=logs,
        start=before,
    )  # fmt: skip
    return events_phase(ctx).state


def test_the_crisis_is_written_open_blocks_continue_and_resolves_cautiously(
    data: GameData,
) -> None:
    before, after, war, logs = _on_home(data)
    state = _phase(data, before, after, logs)
    es = state.sub(EventsState)
    crisis = [e for e in es.events if e.template_id == "war_on_held_plaza"]
    assert len(crisis) == 1 and crisis[0].severity == "critical" and crisis[0].status == "open"
    assert "{" not in crisis[0].title + crisis[0].body
    with pytest.raises(CriticalEventOpenError) as caught:
        check_continue(es, PLAYER_ORG_ID)
    assert caught.value.event_id == crisis[0].id
    # escalated meanwhile: the unanswered crisis takes choice A, back to pressure
    side = war.side_of(PLAYER_ORG_ID)
    assert side is not None
    hot = state.with_sub(state.sub(Conflict).put_war(war.with_intensity(side, "all_out")))
    effects = EventEffects(data, rng_factory(7), CASH)
    hot = replace(hot, turn=crisis[0].turn)
    out, _entries, _logs = resolver(data, effects).auto_resolve(
        hot, PLAYER_ORG_ID, hot.turn, critical=True, content=CONTENT.bind(hot)
    )
    done = next(e for e in out.sub(EventsState).events if e.id == crisis[0].id)
    assert done.chosen == "A"
    w = out.sub(Conflict).war(war.id)
    assert w is not None and w.intensity(side) == "pressure"


# --- the storyline and the texts ----------------------------------------------------------------


def test_a_rising_rival_that_goes_to_war_ends_its_storyline(data: GameData) -> None:
    _b, after, war, logs = _on_home(data)
    story = Storyline(
        id=1, entity_id=PLAYER_ORG_ID, key="rival_rise", title="t", step=2,
        started_turn=after.turn, summary="s", party_id=war.attacker,
    )  # fmt: skip
    es = with_storyline(EventsState(), story)
    endings = queue_endings(es, after, data, EventNotes(), logs)
    assert endings.ended == ((1, "rival_war"),)
    other = Storyline(
        id=1, entity_id=PLAYER_ORG_ID, key="rival_rise", title="t", step=2,
        started_turn=after.turn, summary="s", party_id=_rival_id(after, 1),
    )  # fmt: skip
    quiet = queue_endings(with_storyline(EventsState(), other), after, data, EventNotes(), logs)
    assert quiet.ended == ()


def test_a_crisis_past_the_cap_ends_the_oldest_rivals_rise(data: GameData) -> None:
    """PL-M10 phase 4 (Reece's decision): the leader's capture opens succession past
    `max_storylines`; the oldest running rival's rise ends that month and its ending is queued."""
    state = started(data)
    turn = state.turn
    assert data.balance.events.max_storylines == 2

    def story(sid: int, key: str, started_turn: int, **kw: object) -> Storyline:
        return Storyline(
            id=sid, entity_id=PLAYER_ORG_ID, key=key, title="t", step=2,
            started_turn=started_turn, summary="s", next_template="x", next_turn=turn + 4,
            **kw,  # type: ignore[arg-type]
        )  # fmt: skip

    es = EventsState()
    for s in (
        story(1, "rival_rise", turn - 9, party_id=_rival_id(state)),
        story(2, "investigation", turn - 2, area="case:1"),
        story(3, "rival_rise", turn - 5, party_id=_rival_id(state, 1)),
        story(4, "succession", turn, person_ids=(1,)),
    ):
        es = with_storyline(es, s)
    out = make_room(es, turn, data)
    running = [s.id for s in out.storylines if s.status == "active"]
    assert running == [2, 4]  # both rises end, oldest first, until the cap holds
    first = out.storyline(1)
    assert first is not None and first.ended_turn == turn and first.next_template is None
    assert [(q.template_id, q.due_turn, q.party_id) for q in out.queued] == [
        ("rival_peaked", turn + 1, _rival_id(state)),
        ("rival_peaked", turn + 1, _rival_id(state, 1)),
    ]
    within = with_storyline(EventsState(), story(1, "rival_rise", turn - 9))
    assert make_room(within, turn, data) == within  # at or under the cap: nothing ends
    # nothing that can end quietly: the cap is left to the reading (T-M8-1)
    crowded = EventsState()
    for s in (story(1, "investigation", turn - 2), story(2, "informant", turn - 1),
              story(3, "succession", turn)):  # fmt: skip
        crowded = with_storyline(crowded, s)
    assert make_room(crowded, turn, data) == crowded


def test_field_reports_carry_the_war_lines(data: GameData) -> None:
    _b, after, war, _logs = _on_home(data)
    report = log_item(
        after.turn, "war_report", war.id, attacker="a", defender="d", moved=1, held=0,
        changed=0, attacker_lost=0, defender_lost=0, heat_bp=0, press_bp=0,
    )  # fmt: skip
    lines = war_lines(after, data, (report,))
    assert len(lines) == 1 and "1 fronts moved" in lines[0] and lines[0].endswith("losses none")
    notes = queue_texts(EventNotes(), after, data, (report,), None)
    assert any(t.kind == "field_report" for t in notes.texts)
    bands = data.balance.events.texts.war_loss_bands
    assert [loss_band(n, 100, bands) for n in (0, 5, 15, 40)] == [
        "none",
        "light",
        "heavy",
        "severe",
    ]

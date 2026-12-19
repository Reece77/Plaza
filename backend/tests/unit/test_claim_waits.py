"""PL-M10c (PL-M8b follow-up 4; ADR PL-0010 amended): a claim meeting a rival's claim waits for
the war. PL-M7a's invariant stands: no two organisations claim one plaza."""

from __future__ import annotations

from dataclasses import replace

from simcore.state import CoreState

from plaza.sim.conflict_state import Conflict
from plaza.sim.data_models import GameData
from plaza.sim.rivals_state import Rivals
from plaza.sim.territory import settle_waiting
from plaza.sim.territory_actions import AssignUnit
from plaza.sim.territory_state import Territory
from tests.unit.test_conflict import _put, act, front_line


def _rival_claim(data: GameData) -> tuple[CoreState, int, int]:
    """`front_line`'s plaza next to home, made a rival's claim, not a holding."""
    state, plaza, rid = front_line(data)
    r = state.sub(Rivals).rival(rid)
    assert r is not None
    h = r.holding(plaza)
    assert h is not None
    return _put(state, r.put_holding(replace(h, claim=True))), plaza, rid


def _end_wars(state: CoreState) -> CoreState:
    conflict = state.sub(Conflict)
    for w in conflict.wars:
        conflict = conflict.put_war(replace(w, status="ended", end_reason="truce"))
    return state.with_sub(conflict)


def _claims(state: CoreState, plaza: int) -> list[int]:
    """Every organisation claiming the plaza (the player as 0)."""
    out = [0] if (h := state.sub(Territory).hold(plaza)) is not None and h.claim else []
    out += [r.id for r in state.sub(Rivals).active() if (x := r.holding(plaza)) and x.claim]
    return out


def test_a_unit_sent_to_a_rivals_claim_opens_a_war_and_lays_no_claim(data: GameData) -> None:
    state, plaza, rid = _rival_claim(data)
    after = act(state, data, AssignUnit(1, plaza))
    assert after.sub(Conflict).war_over(plaza) is not None
    assert after.sub(Territory).hold(plaza) is None
    assert _claims(after, plaza) == [rid]
    assert after.sub(Territory).plaza_of_unit(1) == plaza  # the unit works it, for the war


def test_while_the_war_runs_the_unit_waits(data: GameData) -> None:
    state, plaza, _ = _rival_claim(data)
    state = act(state, data, AssignUnit(1, plaza))
    after, log = settle_waiting(state, data)
    assert after == state and log == ()


def test_the_rivals_claim_still_standing_withdraws_the_unit(data: GameData) -> None:
    state, plaza, rid = _rival_claim(data)
    state = _end_wars(act(state, data, AssignUnit(1, plaza)))
    after, log = settle_waiting(state, data)
    assert after.sub(Territory).plaza_of_unit(1) is None
    assert after.sub(Territory).hold(plaza) is None
    assert _claims(after, plaza) == [rid]
    assert [i.template for i in log] == ["claim_blocked"]


def test_a_rival_holding_still_standing_withdraws_the_unit(data: GameData) -> None:
    state, plaza, _ = front_line(data)  # the rival holds it
    state = _end_wars(act(state, data, AssignUnit(1, plaza)))
    after, log = settle_waiting(state, data)
    assert after.sub(Territory).plaza_of_unit(1) is None
    assert [i.template for i in log] == ["claim_blocked"]


def test_the_rivals_claim_gone_starts_the_players(data: GameData) -> None:
    state, plaza, rid = _rival_claim(data)
    state = _end_wars(act(state, data, AssignUnit(1, plaza)))
    r = state.sub(Rivals).rival(rid)
    assert r is not None
    state = _put(state, r.drop_holding(plaza))  # the rival's claim lapsed in the war
    after, log = settle_waiting(state, data)
    hold = after.sub(Territory).hold(plaza)
    assert hold is not None and hold.claim
    assert after.sub(Territory).plaza_of_unit(1) == plaza
    assert _claims(after, plaza) == [0]
    assert [i.template for i in log] == ["claim_started"]


def test_a_plaza_taken_in_the_war_keeps_its_units(data: GameData) -> None:
    state, plaza, rid = _rival_claim(data)
    state = _end_wars(act(state, data, AssignUnit(1, plaza)))
    r = state.sub(Rivals).rival(rid)
    assert r is not None
    state = _put(state, r.drop_holding(plaza))
    terr = state.sub(Territory)
    home = terr.hold(terr.home_plaza_id)
    assert home is not None
    taken = replace(home, plaza_id=plaza)  # held, as a capture leaves it
    state = state.with_sub(state.sub(Territory).put(taken))
    after, log = settle_waiting(state, data)
    assert after == state and log == ()

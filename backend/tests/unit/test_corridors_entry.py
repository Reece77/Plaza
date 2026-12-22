"""PL-M14a's acceptance criteria: each region entered by a claim and by a war, with the save
read again on both sides of the entry; a flow's fixed draw count; a war across two regions
from its opening to its end."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest
from simcore.org.models import OrgState
from simcore.state import CoreState, sub_digests

from plaza.db import saves
from plaza.sim import corridors as corridors_module
from plaza.sim.conflict_state import Conflict
from plaza.sim.corridors import ENTERED, UNENTERED, enter_region, flow_month, region_status
from plaza.sim.corridors_state import Corridors, Flow
from plaza.sim.data_models import GameData
from plaza.sim.members import LEADER_ID, Members
from plaza.sim.org_actions import CreateUnit, MoveMember
from plaza.sim.rivals_state import Rivals
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.streams import rng_factory
from plaza.sim.territory_actions import AssignUnit
from plaza.sim.territory_state import Territory
from tests.support import make_save, started
from tests.unit.test_corridors import (
    ANDEAN,
    CARIBBEAN,
    PACIFIC,
    _pid,
    at_the_coast,
    holding,
)

# region, the plaza held at its edge, the plaza the crew is sent to, regions entered before it
WAYS = [
    (PACIFIC, "mazatlan", "manzanillo", ()),
    (CARIBBEAN, "durango", "veracruz", ()),
    (ANDEAN, "colon", "cartagena", (CARIBBEAN,)),
]


def _flows(state: CoreState, change: object) -> CoreState:
    c = state.sub(Corridors)
    return state.with_sub(replace(c, flows=tuple(change(f) for f in c.flows)))  # type: ignore[operator]


@pytest.mark.parametrize("by_war", [False, True], ids=["claim", "war"])
@pytest.mark.parametrize(("region", "edge", "target", "first"), WAYS, ids=["pac", "car", "and"])
def test_each_region_is_entered_and_kept(
    data: GameData,
    save_dir: Path,
    region: int,
    edge: str,
    target: str,
    first: tuple[int, ...],
    by_war: bool,
) -> None:
    path = make_save(save_dir, data)

    def at_the_edge(_session: object, state: CoreState) -> CoreState:
        for r in first:
            state, _entries, _log = enter_region(state, rng_factory(1), data, r)
        if not by_war:  # an empty region: no organisation holds the plaza claimed
            state = _flows(state, lambda f: replace(f, holders=()) if f.region_id == region else f)
        return holding(state, data, edge)

    saves.update_state(path, at_the_edge)
    saves.run_action(path, data, CreateUnit("crew", "Edge crew"))
    state, _ = saves.read_state(path)
    unit = max(u.id for u in state.sub(OrgState).entity_units(PLAYER_ORG_ID))
    crew = [p for p in state.sub(Members).active_ids(PLAYER_ORG_ID) if p != LEADER_ID]
    before = saves.run_action(path, data, MoveMember(crew[-1], unit)).state
    again, _ = saves.read_state(path)
    assert sub_digests(again) == sub_digests(before)
    assert region_status(again, data, region) == UNENTERED

    pid = _pid(data, target)
    after = saves.run_action(path, data, AssignUnit(unit, pid)).state
    again, _ = saves.read_state(path)
    assert sub_digests(again) == sub_digests(after)
    assert region_status(again, data, region) == ENTERED
    assert again.sub(Corridors).flow(region) is None
    war = again.sub(Conflict).war_over(pid)
    if by_war:
        assert war is not None and war.attacker == PLAYER_ORG_ID
        assert again.sub(Rivals).holder_of(pid) == war.defender
    else:
        assert war is None and again.sub(Rivals).holder_of(pid) is None
        hold = again.sub(Territory).hold(pid)
        assert hold is not None and hold.claim
    saves.run_turn(path, data)


class _Counted:
    """A generator that counts its draws."""

    def __init__(self, gen: object, tally: list[int]) -> None:
        self.gen, self.tally = gen, tally

    def random(self) -> float:
        self.tally[-1] += 1
        return float(self.gen.random())  # type: ignore[attr-defined]


def test_a_flow_draws_the_same_number_every_month(
    data: GameData, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Whatever its figures, and whichever other region has been entered."""
    tally: list[int] = []
    keyed: list[int] = []
    real = corridors_module.corridor_gen

    def counted(rng: object, turn: int, region_id: int) -> _Counted:
        tally.append(0)
        keyed.append(region_id)
        return _Counted(real(rng, turn, region_id), tally)  # type: ignore[arg-type]

    state, rng = started(data), rng_factory(7)
    entered, _e, _l = enter_region(state, rng, data, CARIBBEAN)

    def odd(f: Flow) -> Flow:
        return replace(f, traffic_bp=1, holders=tuple(replace(h, share_bp=1) for h in f.holders))

    monkeypatch.setattr(corridors_module, "corridor_gen", counted)
    for start in (state, entered, _flows(state, odd)):
        for turn in range(1, 25):
            start = flow_month(replace(start, turn=turn), rng, data)
    per = {r: {n for k, n in zip(keyed, tally, strict=True) if k == r} for r in set(keyed)}
    assert per == {
        ANDEAN: {5},
        PACIFIC: {3},
        CARIBBEAN: {3},
        5: {2},
        6: {3},
        7: {3},
    }  # one, and one a holder


def test_a_war_across_two_regions_opens_moves_and_ends(data: GameData) -> None:
    game, unit = at_the_coast(data)
    pid = _pid(data, "manzanillo")
    game.act(AssignUnit(unit, pid))
    war = game.state.sub(Conflict).war_over(pid)
    assert war is not None and war.active
    rival = game.state.sub(Rivals).rival(war.defender)
    assert rival is not None
    first = {rival.holding(pid).control_bp}  # type: ignore[union-attr]
    for _ in range(120):
        game.advance(1)
        now = next(w for w in game.state.sub(Conflict).wars if w.id == war.id)
        holder = game.state.sub(Rivals).rival(war.defender)
        hold = None if holder is None else holder.holding(pid)
        first.add(0 if hold is None else hold.control_bp)
        if not now.active:
            break
    assert not now.active and now.end_reason and now.months >= 1
    assert len(first) > 1  # control moved

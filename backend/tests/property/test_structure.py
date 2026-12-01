"""PL-M2 invariants (CLAUDE.md section 8): after any sequence of the player's actions every
active member sits in at most one active unit, the unit tree is acyclic and every unit's
parent is a kind it may sit under; exposure stays in 0-10,000 bp and never rises for a cell's
members when the cell is tightened; overhead stays within 0 and its cap."""

from __future__ import annotations

import contextlib

from hypothesis import given, settings
from hypothesis import strategies as st
from simcore.kernel.errors import SimError
from simcore.org.models import OrgState
from simcore.state import CoreState

from plaza.loader import load_game_data
from plaza.sim.data_models import GameData
from plaza.sim.org_actions import (
    AppointSeat,
    CreateUnit,
    DissolveUnit,
    MoveMember,
    OrgAction,
    SetCompartment,
    SetUnitLeader,
    apply_action,
)
from plaza.sim.state import CellLevels
from plaza.sim.structure import cell_of, exposure_bp, org_view, overhead_bp
from tests.conftest import DATA_DIR
from tests.support import started, with_extra_members

DATA: GameData = load_game_data(DATA_DIR)
BASE: CoreState = with_extra_members(started(DATA), 14, rank="cell_leader")
PEOPLE = st.integers(min_value=1, max_value=23)
UNITS = st.integers(min_value=1, max_value=8)
ZONES = st.sampled_from(["producing_region", "transit_corridor", "consumer_market"])
LEVELS = st.sampled_from(["open", "standard", "tight"])
NAMES = st.sampled_from(["A", "B", "C", "D", "E", "F"])

ACTIONS = st.one_of(
    st.builds(CreateUnit, st.just("crew"), NAMES, st.one_of(st.none(), UNITS)),
    st.builds(CreateUnit, st.just("cell"), NAMES, st.one_of(st.none(), UNITS)),
    st.builds(CreateUnit, st.just("region"), NAMES, st.none(), ZONES),
    st.builds(MoveMember, PEOPLE, st.one_of(st.none(), UNITS)),
    st.builds(SetUnitLeader, UNITS, st.one_of(st.none(), PEOPLE)),
    st.builds(DissolveUnit, UNITS),
    st.builds(SetCompartment, UNITS, LEVELS),
    st.builds(AppointSeat, st.sampled_from(["second_in_command", "head_of_security"]), PEOPLE),
)


def apply_all(actions: list[OrgAction]) -> CoreState:
    state = BASE
    for a in actions:
        with contextlib.suppress(SimError):
            state = apply_action(state, a, DATA)
    return state


def check_structure(state: CoreState) -> None:
    org = state.sub(OrgState)
    units = {u.id: u for u in org.entity_units(1)}
    placed = [m.person_id for m in org.members if m.unit_id in units]
    assert len(placed) == len(set(placed))
    for u in units.values():
        seen = {u.id}
        parent = u.parent_id
        while parent is not None:
            assert parent in units and parent not in seen
            seen.add(parent)
            parent = units[parent].parent_id
        where = "root" if u.parent_id is None else units[u.parent_id].kind
        assert where in DATA.org.kind(u.kind).parents
        if u.leader_id is not None:
            assert org.unit_of(u.leader_id) == u.id
    view = org_view(state)
    assert view.unit_of[1] is None  # the leader is never in a unit
    for e in exposure_bp(state, DATA, view).values():
        assert 0 <= e <= 10_000
    cap = DATA.balance.org.max_overhead_bp
    assert all(0 <= v <= cap for v in overhead_bp(state, DATA, view).values())


@settings(max_examples=60, deadline=None)
@given(st.lists(ACTIONS, max_size=25))
def test_structure_invariants(actions: list[OrgAction]) -> None:
    check_structure(apply_all(actions))


@settings(max_examples=40, deadline=None)
@given(st.lists(ACTIONS, max_size=25))
def test_tightening_never_raises_exposure(actions: list[OrgAction]) -> None:
    state = apply_all(actions)
    view = org_view(state)
    levels = state.sub(CellLevels)
    for cell, unit in view.units.items():
        if unit.kind != "cell":
            continue
        before = exposure_bp(state, DATA, view)
        tight = state.with_sub(levels.put(cell, "tight"))
        after = exposure_bp(tight, DATA, view)
        for p in view.unit_of:
            if cell_of(view, p) == cell:
                assert after[p] <= before[p]
            else:
                assert after[p] == before[p]

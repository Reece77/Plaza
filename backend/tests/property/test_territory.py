"""PL-M3a's Hypothesis properties: after any sequence of territory actions and months, control
and loyalty stay within 0-10,000; every territory entry balances in the dirty book; a held
plaza is never lost; a claim with no unit never survives a month; a claim never pays tax; a
released plaza has no assignments; attributes and familiarity stay 1-20."""

from __future__ import annotations

import contextlib

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from simcore.kernel.errors import SimError
from simcore.kernel.scale import ATTR_MAX, ATTR_MIN
from simcore.state import CoreState

from plaza.loader import load_game_data
from plaza.sim.books import DIRTY
from plaza.sim.data_models import GameData
from plaza.sim.members import Members
from plaza.sim.org_actions import CreateUnit, MoveMember
from plaza.sim.org_actions import apply_action as org_action
from plaza.sim.streams import rng_factory
from plaza.sim.structure import org_view
from plaza.sim.territory import territory_month
from plaza.sim.territory_actions import (
    AssignUnit,
    ReleasePlaza,
    SetHomePlaza,
    SetPlazaSpending,
    SetTaxLevel,
    TerritoryAction,
    apply_action,
)
from plaza.sim.territory_data import BP
from plaza.sim.territory_state import Territory
from tests.conftest import DATA_DIR
from tests.support import started

DATA: GameData = load_game_data(DATA_DIR)
PLAZAS = tuple(p.id for p in DATA.plazas.plazas)

actions = st.one_of(
    st.builds(AssignUnit, st.sampled_from((1, 2)), st.none() | st.sampled_from(PLAZAS)),
    st.builds(ReleasePlaza, st.sampled_from(PLAZAS)),
    st.builds(
        SetPlazaSpending,
        st.sampled_from(PLAZAS),
        st.integers(0, 2_000_000),
        st.integers(0, 2_000_000),
    ),
    st.builds(
        SetTaxLevel, st.sampled_from(PLAZAS), st.sampled_from(("light", "standard", "heavy"))
    ),
    st.builds(SetHomePlaza, st.sampled_from(PLAZAS)),
)
steps = st.lists(st.one_of(actions, st.just("month")), min_size=1, max_size=30)


def _start(seed: int) -> CoreState:
    state = started(DATA, seed)
    for a in (CreateUnit("crew", "North"), CreateUnit("crew", "South")):
        state = org_action(state, a, DATA)
    for pid, unit in ((8, 1), (9, 1), (3, 2), (5, 2)):
        state = org_action(state, MoveMember(pid, unit), DATA)
    return state


def _check(state: CoreState) -> None:
    terr = state.sub(Territory)
    ids = [h.plaza_id for h in terr.holds]
    assert ids == sorted(set(ids))
    assert terr.home_plaza_id in terr.held_ids()
    for h in terr.holds:
        assert 0 <= h.control_bp <= BP and 0 <= h.loyalty_bp <= BP
        assert h.holder == 1
        if h.claim:
            assert h.contested and h.yield_cents == 0
    for _, plaza in terr.assignments:
        assert terr.hold(plaza) is not None  # a released plaza keeps no assignment
    for p in state.sub(Members).people:
        for attrs in (p.skills, p.familiarity, p.familiarity_peak):
            assert all(ATTR_MIN <= v <= ATTR_MAX for _, v in attrs.items)


@settings(max_examples=40, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(seed=st.integers(0, 2**32), plan=steps)
def test_territory_invariants(seed: int, plan: list[TerritoryAction | str]) -> None:
    state = _start(seed)
    rng = rng_factory(seed)
    for step in plan:
        if step == "month":
            held_before = set(state.sub(Territory).held_ids())
            out = territory_month(state, rng, DATA, org_view(state))
            state = out.state.with_turn(out.state.turn + 1)
            terr = state.sub(Territory)
            assert held_before <= set(terr.held_ids())  # never lost before PL-M7
            for h in terr.holds:
                if h.claim:
                    assert terr.units_at(h.plaza_id)  # a claim nobody works has lapsed
            for e in out.entries:
                assert e.book == DIRTY and sum(ln.amount for ln in e.lines) == 0
        else:
            assert not isinstance(step, str)
            with contextlib.suppress(SimError):
                state, _ = apply_action(state, step, DATA)
        _check(state)

"""PL-M7b's Hypothesis properties: from a war the player opens on a rival's plaza next to home,
fought at any intensities and spending, over ten years every plaza keeps at most one holder
and one claimant; a front's control stays in 0-10,000; no plaza is fought over in two active
wars at once; every entry balances in its own book and currency, and only laundering pairs
cross books; every heat record (members, the leader and the press) stays in 0-10,000; a
rival's heat stays in 0-10,000; a side's totals never fall; and a plaza the player holds
changes hands only through a war's shift (the player releases none)."""

from __future__ import annotations

import contextlib

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from simcore.kernel.errors import SimError

from plaza.loader import load_game_data
from plaza.sim.actions import apply_action
from plaza.sim.conflict_actions import SetWarIntensity, SetWarSpending
from plaza.sim.conflict_state import Conflict
from plaza.sim.data_models import GameData
from plaza.sim.heat_data import BP
from plaza.sim.heat_state import Heat
from plaza.sim.rivals_state import Rivals
from plaza.sim.streams import rng_factory
from plaza.sim.territory_actions import AssignUnit
from plaza.sim.territory_state import Territory
from plaza.sim.turn import Decisions, advance_turn
from tests.conftest import DATA_DIR
from tests.property.test_rivals import _check_entries, _check_state
from tests.support import opening_balances
from tests.unit.test_conflict import front_line

DATA: GameData = load_game_data(DATA_DIR)
LEVELS = ("pressure", "open_conflict", "all_out")
MONTHS = 120  # tunable-exempt: ten years


def _check_conflict(state, before) -> None:  # type: ignore[no-untyped-def]
    c = state.sub(Conflict)
    seen: set[int] = set()
    for w in c.wars:
        for f in w.fronts:
            assert 0 <= f.control_bp <= BP
        if w.active:
            assert not seen & set(w.plazas)
            seen |= set(w.plazas)
        old = before.war(w.id) if before is not None else None
        if old is not None:
            for side in ("attacker", "defender"):
                a, b = getattr(old, f"{side}_totals"), getattr(w, f"{side}_totals")
                assert b.cost_cents >= a.cost_cents and b.members_lost >= a.members_lost
                assert b.heat_bp >= a.heat_bp and b.press_bp >= a.press_bp
    for r in state.sub(Heat).records:
        assert 0 <= r.value() <= BP, r.key
    for r in state.sub(Rivals).rivals:
        assert 0 <= r.heat_bp <= BP


@settings(
    max_examples=3,
    deadline=None,
    suppress_health_check=[HealthCheck.too_slow, HealthCheck.data_too_large],
)
@given(
    seed=st.integers(1, 2**31),
    yearly=st.lists(
        st.tuples(st.sampled_from(LEVELS), st.integers(0, 2_000_000)), min_size=10, max_size=10
    ),
)
def test_wars_keep_the_invariants(seed: int, yearly: list[tuple[str, int]]) -> None:
    state, plaza, _rid = front_line(DATA, seed)
    rng = rng_factory(seed)
    balances = opening_balances(DATA)
    cash = 10**12  # tunable-exempt: the actions' own cash check is not under test
    state = apply_action(state, AssignUnit(1, plaza), DATA, rng, 1, cash, {}).state
    war_id = state.sub(Conflict).wars[0].id
    for month in range(MONTHS):
        if state.meta.status != "active":
            break
        if month % 12 == 0:
            level, spending = yearly[month // 12]
            for action in (SetWarIntensity(war_id, level), SetWarSpending(war_id, spending)):
                with contextlib.suppress(SimError):  # an ended war refuses; nothing changes
                    state = apply_action(state, action, DATA, rng, 2, cash, {}).state
        before = state.sub(Conflict)
        held = set(state.sub(Territory).held_ids())
        result = advance_turn(state, Decisions(), rng, DATA, balances)
        state, balances = result.new_state, dict(result.balances)
        lost = held - set(state.sub(Territory).held_ids())  # the player releases nothing here
        taken = {p for w in state.sub(Conflict).wars for p, _org in w.taken}
        assert lost <= taken, (lost, taken)  # a held plaza changes hands only through a war
        _check_state(state)
        _check_conflict(state, before)
        _check_entries(result.ledger_entries, {r.id for r in state.sub(Rivals).rivals})

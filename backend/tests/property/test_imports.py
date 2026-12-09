"""PL-M7c's Hypothesis properties: a player buying any producer's offer to any lane and
plaza, month after month for five years, keeps every lot accounted for (each producer's lots
bought are its lots delivered, lost and in transit; a resolved import's arrived lots are 0
to its lots); money owed is positive, for lots that arrived, and due a set time after they arrived; import stock is
positive; a producer's late step, late run and record are never negative; every agency
priority level stays in 0-10,000; and every entry balances in its own book and currency, with
only laundering pairs crossing books."""

from __future__ import annotations

import contextlib

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from simcore.kernel.errors import SimError

from plaza.loader import load_game_data
from plaza.sim.actions import apply_action
from plaza.sim.agency_state import AgencyState
from plaza.sim.data_models import GameData
from plaza.sim.imports_actions import BuyImport
from plaza.sim.imports_state import Imports
from plaza.sim.rivals_state import Rivals
from plaza.sim.streams import rng_factory
from plaza.sim.turn import Decisions, advance_turn
from tests.conftest import DATA_DIR
from tests.property.test_rivals import _check_entries
from tests.support import opening_balances, started

DATA: GameData = load_game_data(DATA_DIR)
BP = 10_000  # tunable-exempt: basis points
MONTHS = 60  # tunable-exempt: five years
CHOICES = tuple((lane.key, key) for lane in DATA.routes.import_lanes for key in lane.plazas)


def _check_imports(imp: Imports) -> None:
    for p in imp.producers:
        moving = sum(c.lots for c in imp.in_transit if c.producer_id == p.id)
        assert p.lots_bought == p.lots_delivered + p.lots_lost + moving, p.id
        assert min(p.late_bp, p.late_run, p.months_on_time, p.months_late) >= 0
    for r in imp.results:
        assert 0 <= r.arrived_lots <= r.lots
    resolved = {r.id: r for r in imp.results}
    due = DATA.balance.imports.payment.due_months
    for x in imp.payables:  # owed for arrived lots, due a set time after they arrived
        r = resolved[x.consignment_id]
        assert x.cents > 0 and r.arrived_lots > 0
        assert x.due_turn == r.resolved_turn + due
    for s in imp.stock:
        assert s.lots > 0


@settings(
    max_examples=3,
    deadline=None,
    suppress_health_check=[HealthCheck.too_slow, HealthCheck.data_too_large],
)
@given(
    seed=st.integers(1, 2**31),
    picks=st.lists(st.integers(0, 10**6), min_size=MONTHS, max_size=MONTHS),
)
def test_imports_keep_the_invariants(seed: int, picks: list[int]) -> None:
    state = started(DATA, seed)
    rng = rng_factory(seed)
    balances = opening_balances(DATA)
    cash = 10**12  # tunable-exempt: the purchase's own cash check is not under test
    for month, pick in enumerate(picks):
        if state.meta.status != "active":
            break
        offers = [o for o in state.sub(Imports).offers if o.turn == state.turn]
        if offers:
            offer = offers[pick % len(offers)]
            lane, key = CHOICES[pick % len(CHOICES)]
            plaza = DATA.plazas.plaza(key)
            assert plaza is not None
            with contextlib.suppress(SimError):  # in transit, refused: nothing changes
                buy = BuyImport(offer.producer_id, lane, plaza.id)
                state = apply_action(state, buy, DATA, rng, month + 1, cash, {}).state
        result = advance_turn(state, Decisions(), rng, DATA, balances)
        state, balances = result.new_state, dict(result.balances)
        _check_imports(state.sub(Imports))
        for _product, level in state.sub(AgencyState).priorities:
            assert 0 <= level <= BP
        _check_entries(result.ledger_entries, {r.id for r in state.sub(Rivals).rivals})

"""PL-M3c's Hypothesis properties: after any sequence of route actions and months, every
logistics entry balances in the dirty book; stocks and consignments never go negative; lots
are conserved (home stock + in transit + at market + lost = what was there); cash is conserved
(away + in transit + home + lost); a route never carries more than its capacity; stored risk
stays within 0 and 10,000; and refused actions change nothing."""

from __future__ import annotations

from dataclasses import replace

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from simcore.kernel.errors import SimError
from simcore.kernel.ledger import LedgerEntry, LedgerLine, account_balance, apply_entries
from simcore.state import CoreState, state_digest

from plaza.loader import load_game_data
from plaza.sim.books import DIRTY, DIRTY_CASH, chart
from plaza.sim.data_models import GameData
from plaza.sim.logistics import CASH_AWAY, LOSSES, logistics_month, route_terms
from plaza.sim.logistics_actions import (
    AssignRouteCrew,
    CloseRoute,
    LogisticsAction,
    OpenRouteAction,
    SetRouteCash,
    SetRouteLoad,
    apply_action,
)
from plaza.sim.logistics_state import Logistics
from plaza.sim.org_actions import CreateUnit, MoveMember
from plaza.sim.org_actions import apply_action as org_action
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.streams import rng_factory
from plaza.sim.structure import org_view
from plaza.sim.supply_data import BP
from plaza.sim.supply_state import ROOT_CREW, Supply
from tests.conftest import DATA_DIR
from tests.support import started, with_extra_members

DATA: GameData = load_game_data(DATA_DIR)
PRODUCTS = ("cannabis", "methamphetamine")
AWAY = 5_000_000


def _base() -> CoreState:
    state = org_action(with_extra_members(started(DATA), 20), CreateUnit("crew", "Drivers"), DATA)
    for pid in (5, 9):
        state = org_action(state, MoveMember(pid, 1), DATA)
    supply = state.sub(Supply)
    for product in PRODUCTS:
        supply = supply.put_stock(replace(supply.stock_of(product), lots=400, quality_bp=5000))
    return state.with_sub(supply)


BASE = _base()

actions = st.one_of(
    st.builds(OpenRouteAction, st.integers(1, 10)),
    st.builds(CloseRoute, st.integers(1, 10)),
    st.builds(AssignRouteCrew, st.integers(1, 9), st.sampled_from((None, ROOT_CREW, 1, 7))),
    st.builds(
        SetRouteLoad,
        st.integers(1, 9),
        st.sampled_from((*PRODUCTS, "gold")),
        st.one_of(st.none(), st.integers(-5, 300)),
    ),
    st.builds(SetRouteCash, st.integers(1, 9), st.booleans()),
)


def _lots(state: CoreState) -> int:
    lg, supply = state.sub(Logistics), state.sub(Supply)
    return (
        sum(s.lots for s in supply.stock)
        + sum(c.lots for c in lg.in_transit)
        + sum(s.lots for s in lg.market_stock)
    )


@settings(max_examples=40, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(st.lists(st.tuples(st.lists(actions, max_size=4), st.integers(0, 3)), max_size=6))
def test_logistics_invariants(
    script: list[tuple[list[LogisticsAction], int]],
) -> None:
    state = BASE
    book = chart(DATA.balance)
    seed = (
        LedgerEntry(
            0,
            PLAYER_ORG_ID,
            "seed",
            (LedgerLine(CASH_AWAY, AWAY), LedgerLine(DIRTY_CASH, -AWAY)),
            book=DIRTY,
        ),
    )
    balances = apply_entries({}, seed, book)
    start_lots, lost_lots, home = _lots(state), 0, 0
    for moves, seed_no in script:
        for action in moves:
            before = state_digest(state)
            try:
                state = apply_action(state, action, DATA)[0]
            except SimError:
                assert state_digest(state) == before
        out = logistics_month(state, rng_factory(seed_no), DATA, org_view(state), balances)
        for e in out.entries:
            assert e.book == DIRTY and sum(x.amount for x in e.lines) == 0
        balances = apply_entries(balances, out.entries, book)
        state = replace(out.state, turn=out.state.turn + 1)
        lg = state.sub(Logistics)
        lost_lots += lg.month.lots_lost
        assert all(s.lots >= 0 for s in state.sub(Supply).stock)
        assert all(s.lots > 0 for s in lg.market_stock)
        assert all(c.lots >= 0 and c.cents >= 0 for c in lg.in_transit)
        assert _lots(state) + lost_lots == start_lots
        for route in lg.routes:
            assert 0 <= route.last_lots <= route.last_capacity_lots
            assert 0 <= route.last_cash_cents <= route.last_cash_capacity_cents
            assert 0 <= route.last_risk_bp <= BP
            assert 0 <= route_terms(state, DATA, route.route_id).risk_bp <= BP
        away = account_balance(balances, PLAYER_ORG_ID, CASH_AWAY)
        assert away >= lg.cash_in_transit() >= 0
        home += lg.month.cash_home_cents
        lost = account_balance(balances, PLAYER_ORG_ID, LOSSES)
        assert away + lost + home == AWAY  # cash is conserved

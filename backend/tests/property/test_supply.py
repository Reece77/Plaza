"""PL-M3b's Hypothesis properties: after any sequence of supply actions and months, every
supply entry balances in the dirty book; output stays within 0 and the tier's capacity and
quality within 0 and the site's ceiling; stock never goes negative; a supplier never delivers
more than it was ordered; lots sold never exceed demand, stock or the sell cap; a price is
never negative and falls as the player's share rises; and refused actions change nothing."""

from __future__ import annotations

from dataclasses import replace

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from simcore.kernel.errors import SimError
from simcore.state import CoreState, state_digest

from plaza.loader import load_game_data
from plaza.sim.books import DIRTY
from plaza.sim.data_models import GameData
from plaza.sim.org_actions import CreateUnit, MoveMember
from plaza.sim.org_actions import apply_action as org_action
from plaza.sim.streams import rng_factory
from plaza.sim.structure import org_view
from plaza.sim.supply import (
    price_terms,
    production_month,
    quality_ceiling_bp,
    sales_month,
    tier_of,
)
from plaza.sim.supply_actions import (
    AssignSiteCrew,
    CloseSite,
    OpenSite,
    SetSellCap,
    SetSitePlan,
    SupplyAction,
    UpgradeSite,
    apply_action,
)
from plaza.sim.supply_data import BP
from plaza.sim.supply_state import ROOT_CREW, Supply
from tests.conftest import DATA_DIR
from tests.support import started

DATA: GameData = load_game_data(DATA_DIR)
HOME = 4
OPEN = (
    OpenSite(HOME, "small_lab", "small_lab", "methamphetamine", "ephedrine_era"),
    OpenSite(HOME, "field", "makeshift", "cannabis", "greenhouse_cultivation"),
    OpenSite(HOME, "industrial_lab", "industrial", "methamphetamine", "ephedrine_era"),
    OpenSite(1, "field", "makeshift", "cannabis", "field_cultivation"),  # not held: refused
)
TIERS = tuple(t.key for t in DATA.equipment_tiers.tiers)


def _base() -> CoreState:
    state = org_action(started(DATA), CreateUnit("crew", "Lab"), DATA)
    for pid in (3, 4, 9):
        state = org_action(state, MoveMember(pid, 1), DATA)
    return state


BASE = _base()

actions = st.one_of(
    st.sampled_from(OPEN),
    st.builds(UpgradeSite, st.integers(1, 4), st.sampled_from(TIERS)),
    st.builds(CloseSite, st.integers(1, 4)),
    st.builds(AssignSiteCrew, st.integers(1, 4), st.sampled_from((None, ROOT_CREW, 1))),
    st.builds(SetSitePlan, st.integers(1, 4), st.integers(-5, 105)),
    st.builds(
        SetSellCap,
        st.sampled_from(("cannabis", "methamphetamine")),
        st.one_of(st.none(), st.integers(-5, 400)),
    ),
)


def _check_month(state: CoreState, entries: tuple[object, ...]) -> None:
    supply = state.sub(Supply)
    for e in entries:
        assert e.book == DIRTY  # type: ignore[attr-defined]
        assert sum(x.amount for x in e.lines) == 0  # type: ignore[attr-defined]
        assert all(x.amount != 0 for x in e.lines)  # type: ignore[attr-defined]
    for site in supply.sites:
        if site.last_turn == state.turn:
            tier = tier_of(DATA, site.tier)
            assert 0 <= site.last_output_lots <= tier.capacity_lots
            assert 0 <= site.last_quality_bp <= quality_ceiling_bp(DATA, site)
            assert 0 <= site.last_supplied_bp <= BP
            assert site.last_wanted_lots <= tier.capacity_lots
    for stock in supply.stock:
        assert stock.lots >= 0 and 0 <= stock.quality_bp <= BP
    for s in supply.suppliers:
        assert 0 <= s.units_delivered <= s.units_ordered
        assert 0 <= s.last_delivered <= s.last_ordered


@settings(max_examples=40, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(
    steps=st.lists(st.tuples(actions, st.booleans()), min_size=1, max_size=12),
    cash=st.integers(0, 10**9),
    seed=st.integers(0, 2**32),
)
def test_supply_invariants(steps: list[tuple[SupplyAction, bool]], cash: int, seed: int) -> None:
    state, rng = BASE, rng_factory(seed)
    for action, month in steps:
        before = state_digest(state)
        try:
            state, entries, _ = apply_action(state, action, DATA, cash)
        except SimError:
            assert state_digest(state) == before
        else:
            for e in entries:
                assert e.book == DIRTY and sum(x.amount for x in e.lines) == 0
        if month:
            made = production_month(state, rng, DATA, org_view(state))
            _check_month(made.state, made.entries)
            stock = {s.product: s.lots for s in made.state.sub(Supply).stock}
            sold = sales_month(made.state, rng, DATA)
            _check_month(sold.state, sold.entries)
            after = sold.state.sub(Supply)
            for m in after.markets:
                if m.turn == state.turn:
                    cap = after.sell_cap(m.product)
                    assert 0 <= m.sold_lots <= min(m.demand_lots, stock.get(m.product, 0))
                    assert cap is None or m.sold_lots <= cap
                    assert m.price_cents >= 0
            state = replace(sold.state, turn=state.turn + 1)


@given(
    quality=st.integers(0, BP),
    demand=st.integers(1, 10**6),
    a=st.integers(0, 10**6),
    b=st.integers(0, 10**6),
    year=st.integers(2006, 2035),
)
def test_price_falls_as_the_share_rises(
    quality: int, demand: int, a: int, b: int, year: int
) -> None:
    market = DATA.markets.markets[0]
    for product in DATA.products.products:
        lo, hi = sorted((min(a, demand), min(b, demand)))
        p_lo = price_terms(DATA, product, market, quality, lo, demand, year=year).price_cents
        p_hi = price_terms(DATA, product, market, quality, hi, demand, year=year).price_cents
        assert 0 <= p_hi <= p_lo

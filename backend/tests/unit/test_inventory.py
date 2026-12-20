"""PL-M10c sub-task 6 (PL-M3b question 4; ADR PL-0020 section 4): product inventory valued in
the books at each product's lot-weighted mean cost, revalued at the month's end against the
dirty reserve, so no cost or cash line moves."""

from __future__ import annotations

from dataclasses import replace

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from simcore.kernel.ledger import account_balance, apply_entries

from plaza.sim.books import DIRTY, chart, totals_by_type
from plaza.sim.books_month import dirty_cash_of, dirty_costs_of
from plaza.sim.books_views import explain_inventory
from plaza.sim.data_models import GameData
from plaza.sim.imports_state import Imports, ImportStock
from plaza.sim.inventory import (
    INVENTORY,
    RESERVE,
    add_cost,
    holdings,
    inventory_value,
    mean_cost,
    owned_lots,
    revalue,
)
from plaza.sim.logistics_state import Logistics, MarketStock
from plaza.sim.seizure import seize
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.supply_state import Stock, Supply
from tests.support import Game, started


def test_mean_cost_is_lot_weighted_and_floored() -> None:
    assert mean_cost(0, 0, 10, 1_005) == 100
    assert mean_cost(10, 100, 10, 3_000) == 200
    assert mean_cost(3, 100, 0, 0) == 100
    assert mean_cost(0, 77, 0, 0) == 77  # nothing owned: the last mean is kept


def test_add_cost_counts_every_lot_owned_wherever_it_is(data: GameData) -> None:
    state = started(data)
    product = data.products.products[0].key
    supply = state.sub(Supply).put_stock(Stock(product, lots=4, cost_cents=100))
    logistics = state.sub(Logistics).put_stock(MarketStock(1, product, lots=3))
    imports = state.sub(Imports).put_stock(ImportStock(9, product, lots=3))
    assert owned_lots(supply, logistics, imports, product) == 10
    # 10 lots at 100 and 10 new lots costing 3,000 in all: 200 a lot.
    supply = add_cost(supply, logistics, imports, product, 10, 3_000)
    assert supply.stock_of(product).cost_cents == 200
    assert supply.stock_of(product).lots == 4  # the caller adds the lots
    assert add_cost(supply, logistics, imports, product, 0, 9_999) is supply


def test_revaluation_moves_only_inventory_and_reserve(data: GameData) -> None:
    state = started(data)
    product = data.products.products[0].key
    state = state.with_sub(state.sub(Supply).put_stock(Stock(product, lots=7, cost_cents=300)))
    entries = revalue(state, {})
    assert len(entries) == 1 and entries[0].book == DIRTY
    lines = {ln.account: ln.amount for ln in entries[0].lines}
    assert lines == {INVENTORY: 2_100, RESERVE: -2_100}
    balances = apply_entries({}, entries, chart(data))
    assert revalue(state, balances) == ()  # already at value
    assert inventory_value(state) == 2_100


def _bal(game: Game, code: str) -> int:
    return account_balance(game.balances, PLAYER_ORG_ID, code)


def test_a_played_year_holds_inventory_at_mean_cost(data: GameData) -> None:
    game = Game(data)
    costs: list[int] = []
    cash: list[int] = []
    control = Game(data)
    for _ in range(12):
        game.advance(1)
        control.advance(1)
        assert _bal(game, INVENTORY) == inventory_value(game.state)
        assert _bal(game, RESERVE) == -_bal(game, INVENTORY)
        costs.append(dirty_costs_of(game.balances, data))
        cash.append(dirty_cash_of(game.balances))
    assert _bal(game, INVENTORY) > 0
    assert all(h.cost_cents > 0 for h in holdings(game.state))
    # The revaluation is the only line on either account, and every other line is the
    # control's: no cost, no cash.
    assert costs[-1] == dirty_costs_of(control.balances, data)
    assert cash[-1] == dirty_cash_of(control.balances)
    view = explain_inventory(game.state, data)
    assert view.total == _bal(game, INVENTORY) == sum(x.value for x in view.lines)


def test_a_seizure_of_product_names_its_value_at_cost(data: GameData) -> None:
    state = started(data)
    product = data.products.products[0]
    stock = Stock(product.key, lots=5, cost_cents=300)
    state = state.with_sub(state.sub(Supply).put_stock(stock))
    out = seize(state, {}, "product", product.id, 2, data)
    assert out.entries == ()  # product moves no money; the reserve falls at the month's end
    params = dict(out.log[0].params)
    assert params["value_cents"] == 600 and params["value"] == "$6"
    assert params["lots"] == 2
    assert inventory_value(out.state) == 900


@settings(max_examples=6, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(seed=st.integers(0, 2**31), months=st.integers(1, 18))
def test_inventory_property(seed: int, months: int) -> None:
    from plaza.loader import load_game_data
    from tests.conftest import DATA_DIR

    data = load_game_data(DATA_DIR)
    game = Game(data, seed=seed)
    for _ in range(months):
        game.advance(1)
        expected = sum(h.lots * h.cost_cents for h in holdings(game.state))
        assert _bal(game, INVENTORY) == expected >= 0
        for book in ("dirty", "clean"):
            assert (
                sum(totals_by_type(game.balances, PLAYER_ORG_ID, data.accounts, book).values()) == 0
            )
        if game.state.meta.status != "active":
            break


def test_a_save_without_mean_costs_values_its_lots_at_zero(data: GameData) -> None:
    state = started(data)
    product = data.products.products[0].key
    state = state.with_sub(
        replace(state.sub(Supply), stock=(Stock(product, lots=5, quality_bp=4_000),))
    )
    assert inventory_value(state) == 0 and revalue(state, {}) == ()


def test_loss_lines_render_with_and_without_their_value() -> None:
    """PL-M10c: a product-loss line names its value at cost when it carries one, and a line
    without it (no loss, or a save from before v1.0.1) still renders."""
    from plaza.api.recruitment_api import render

    landed = render("shipment_result", {"shipment": 4, "route": "Sonora", "outcome": "landed"})
    assert landed is not None and "lost" not in landed
    lost = render(
        "shipment_result",
        {"shipment": 4, "route": "Sonora", "outcome": "partial", "lost": 3, "value": "$1,200"},
    )
    assert lost is not None and "3 lots lost, worth $1,200 at cost" in lost
    for template in ("product_seized", "route_interdicted"):
        params = {"lots": 5, "route": "Sonora", "product": "cocaine"}
        bare = render(template, params)
        worth = render(template, {**params, "value": "$9"})
        assert bare is not None and "worth" not in bare
        assert worth is not None and "worth $9 at cost" in worth

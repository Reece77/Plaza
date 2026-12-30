"""PL-M14b: the markets beyond the US Southwest, every market's price after 2025, and Europe's
agency (ADR PL-0015; the brief's sub-tasks 14-20)."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from simcore.kernel.errors import InvalidActionError
from simcore.kernel.ledger import account_balance, apply_entries
from simcore.kernel.rng import RngFactory
from simcore.state import CoreState, sub_digests

from plaza.db import saves
from plaza.loader import game_data
from plaza.sim import abroad as abroad_module
from plaza.sim.abroad import (
    BACKGROUND,
    agency_for,
    agency_on_path,
    home_cash_cents,
    market_price_bp,
    open_market,
    targets_abroad,
    walk_prices,
)
from plaza.sim.abroad_data import HOME_MARKET
from plaza.sim.abroad_state import Abroad
from plaza.sim.agency import candidates
from plaza.sim.agency_state import AgencyState, Enforcement
from plaza.sim.books import chart
from plaza.sim.corridors import enter_region, live_data
from plaza.sim.corridors_state import Corridors
from plaza.sim.data_models import GameData
from plaza.sim.heat_state import Heat, HeatPart, HeatRecord
from plaza.sim.logistics import CASH_AWAY
from plaza.sim.logistics_actions import CloseRoute, OpenRouteAction, SetRouteCash
from plaza.sim.logistics_state import Logistics, MarketStock
from plaza.sim.quality_state import MarketQuality
from plaza.sim.rivals_state import Rivals
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.streams import rng_factory
from plaza.sim.supply_actions import SetSellCap
from plaza.sim.supply_state import Supply
from plaza.sim.supply_views import explain_margin, markets_view
from tests.support import Game, make_save, started

MIDWEST, EAST, EUROPE = 2, 3, 4
TO_CHICAGO, TO_ANTWERP, CASH_FROM_ANTWERP = 12, 15, 19
ALL = (HOME_MARKET, MIDWEST, EAST, EUROPE)


def stocked(state: CoreState, lots: dict[int, int], product: str = "cocaine") -> CoreState:
    logistics = state.sub(Logistics)
    for market, n in lots.items():
        logistics = logistics.put_stock(MarketStock(market, product, n, 5000))
    return state.with_sub(logistics)


def everywhere(state: CoreState) -> CoreState:
    for m in ALL:
        state = open_market(state, m)
    return state


def away(game: Game) -> int:
    total = account_balance(game.balances, PLAYER_ORG_ID, CASH_AWAY)
    return total - game.state.sub(Logistics).cash_in_transit()


# --- opening ------------------------------------------------------------------------------------


def test_a_market_opens_with_its_first_route_and_stays(data: GameData) -> None:
    game = Game(data)
    assert live_data(game.state, data) is data
    assert [m.id for m in markets_view(game.state, data)] == [HOME_MARKET]
    game.act(OpenRouteAction(TO_CHICAGO))
    assert game.state.sub(Abroad).opened == ((MIDWEST, 0),)
    live = live_data(game.state, data)
    assert [m.id for m in markets_view(game.state, live)] == [HOME_MARKET, MIDWEST]
    game.act(CloseRoute(TO_CHICAGO))
    assert game.state.sub(Abroad).opened_ids() == {MIDWEST}


def test_entering_a_market_region_opens_its_market(data: GameData) -> None:
    state = started(data)
    entered, _e, _l = enter_region(state, rng_factory(7), data, 6)
    assert entered.sub(Abroad).opened_ids() == {EAST}
    assert entered.sub(Corridors).entered_ids() == {6}
    corridor, _e, _l = enter_region(state, rng_factory(7), data, 3)
    assert corridor.sub(Abroad).opened == ()


# --- selling ------------------------------------------------------------------------------------


def test_four_markets_in_one_month(data: GameData) -> None:
    game = Game(data)
    game.state = stocked(everywhere(game.state), dict.fromkeys(ALL, 30))
    live = live_data(game.state, data)
    game.act(SetSellCap("cocaine", 10, "europe"))
    game.act(SetSellCap("cocaine", 20))
    game.advance(1)
    months = {m: game.state.sub(Supply).market(m, "cocaine") for m in ALL}
    assert {m: x.sold_lots for m, x in months.items() if x} == {1: 20, 2: 30, 3: 30, 4: 10}
    left = {m: game.state.sub(Logistics).stock_at(m, "cocaine").lots for m in ALL}
    assert left == {1: 10, 2: 0, 3: 0, 4: 20}
    assert len({x.price_cents for x in months.values() if x}) == 4
    ab = game.state.sub(Abroad)
    for m in (MIDWEST, EAST, EUROPE):
        assert ab.cash_in(m) == months[m].revenue_cents  # type: ignore[union-attr]
    assert home_cash_cents(game.state, away(game)) >= 0
    for m in ALL:
        ex = explain_margin(game.state, live, live.markets.markets[m - 1].key, "cocaine")
        assert ex.lines[0].value == months[m].price_cents  # type: ignore[union-attr]


def test_a_cap_abroad_needs_an_open_market(data: GameData) -> None:
    game = Game(data)
    with pytest.raises(InvalidActionError):
        game.act(SetSellCap("cocaine", 10, "europe"))
    game.act(OpenRouteAction(TO_ANTWERP))
    game.act(SetSellCap("cocaine", 10, "europe"))
    assert game.state.sub(Abroad).sell_cap(EUROPE, "cocaine") == 10
    assert game.state.sub(Supply).sell_cap("cocaine") is None
    game.act(SetSellCap("cocaine", None, "europe"))
    assert game.state.sub(Abroad).sell_caps == ()


def test_the_regions_holders_compete_and_are_credited_nothing(data: GameData) -> None:
    game = Game(data)
    game.state = stocked(everywhere(game.state), {EUROPE: 30})
    game.advance(1)
    sale = game.state.sub(MarketQuality).sale(EUROPE, "cocaine")
    assert sale is not None and [r.rival_id for r in sale.rivals] == [BACKGROUND]
    assert 0 < sale.rivals[0].sold_lots < sale.demand_lots
    assert all(b.owner_id != BACKGROUND for b in game.state.sub(MarketQuality).brands)
    alone = Game(data)
    alone.advance(1)  # the same month with no market abroad: rivals' own books are the same
    assert [r.last_sold for r in game.state.sub(Rivals).rivals] == [
        r.last_sold for r in alone.state.sub(Rivals).rivals
    ]


def test_cash_comes_home_from_its_own_market(data: GameData) -> None:
    game = Game(data)
    game.act(OpenRouteAction(TO_ANTWERP))
    game.act(OpenRouteAction(CASH_FROM_ANTWERP))
    game.act(SetRouteCash(CASH_FROM_ANTWERP, True))
    game.state = stocked(game.state, {EUROPE: 5})
    game.advance(1)
    waiting = game.state.sub(Abroad).cash_in(EUROPE)
    assert waiting > 0
    home = home_cash_cents(game.state, away(game))
    game.advance(1)
    route = game.state.sub(Logistics).route(CASH_FROM_ANTWERP)
    assert route is not None and 0 < route.last_cash_cents <= waiting
    assert game.state.sub(Abroad).cash_in(EUROPE) == waiting - route.last_cash_cents
    assert home_cash_cents(game.state, away(game)) >= 0 and home >= 0


@settings(max_examples=15, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(
    lots=st.tuples(*[st.integers(0, 400)] * 4),
    products=st.lists(
        st.sampled_from(["cannabis", "cocaine", "heroin"]), min_size=1, max_size=3, unique=True
    ),
    seed=st.integers(1, 50),
)
def test_one_organisation_sells_in_four_markets_and_the_books_balance(
    lots: tuple[int, int, int, int], products: list[str], seed: int
) -> None:
    data = game_data()
    game = Game(data, seed)
    game.state = everywhere(game.state)
    for p in products:
        game.state = stocked(game.state, dict(zip(ALL, lots, strict=True)), p)
    for route in (TO_CHICAGO, CASH_FROM_ANTWERP):
        game.act(OpenRouteAction(route))
    for _ in range(3):
        before = {
            (m, p): game.state.sub(Logistics).stock_at(m, p).lots for m in ALL for p in products
        }
        game.advance(1)
        for (m, p), n in before.items():
            month = game.state.sub(Supply).market(m, p)
            assert month is not None and 0 <= month.sold_lots <= month.demand_lots
            assert game.state.sub(Logistics).stock_at(m, p).lots >= 0
            if m != HOME_MARKET:
                assert game.state.sub(Logistics).stock_at(m, p).lots + month.sold_lots >= n
        assert all(c >= 0 for _m, c in game.state.sub(Abroad).cash)
        assert home_cash_cents(game.state, away(game)) >= 0
        books: dict[str, int] = {}
        for (_entity, account, _ccy), v in game.balances.items():
            books[account[0]] = books.get(account[0], 0) + v
        assert set(books.values()) == {0}


# --- the price walk -----------------------------------------------------------------------------


def test_nothing_is_drawn_for_prices_before_2026(
    data: GameData, monkeypatch: pytest.MonkeyPatch
) -> None:
    def refuse(*_a: object) -> None:
        raise AssertionError("a price was drawn")

    monkeypatch.setattr(abroad_module, "price_gen", refuse)
    state = started(data)
    for turn in (0, 239):
        at = replace(state, turn=turn)
        assert walk_prices(at, rng_factory(1), data) is at
    with pytest.raises(AssertionError):
        walk_prices(replace(state, turn=240), rng_factory(1), data)


def test_prices_walk_in_bounds_for_every_market_and_repeat(data: GameData) -> None:
    def walk(seed: int, opened: bool) -> list[tuple[tuple[int, str, int], ...]]:
        state, rng = started(data), rng_factory(seed)
        state = everywhere(state) if opened else state
        out = []
        for turn in range(240, 360):
            state = walk_prices(replace(state, turn=turn), rng, data)
            out.append(state.sub(Abroad).prices)
        return out

    a = walk(1, False)
    assert a == walk(1, True) and a != walk(2, False)  # opening a market moves no draw
    pairs = {(m.id, s.product) for m in data.all_markets.markets for s in m.demand}
    assert all({(m, p) for m, p, _f in month} == pairs for month in a)
    low, high = data.balance.abroad.price_walk.range_bp
    factors = [f for month in a for _m, _p, f in month]
    assert low <= min(factors) < 10_000 < max(factors) <= high


def test_a_markets_price_is_its_level_times_the_walk(data: GameData) -> None:
    europe = data.all_markets.market("europe")
    assert europe is not None
    state = started(data)
    assert market_price_bp(state, data.markets.markets[0], "cocaine") == 10_000
    level = europe.price_bp["cocaine"]
    assert market_price_bp(state, europe, "cocaine") == level
    state = state.with_sub(replace(state.sub(Abroad), prices=((EUROPE, "cocaine", 8000),)))
    assert market_price_bp(state, europe, "cocaine") == level * 8000 // 10_000


# --- Europe's agency ----------------------------------------------------------------------------


def test_the_office_starts_with_europe_and_draws_nothing_before(
    data: GameData, monkeypatch: pytest.MonkeyPatch
) -> None:
    from plaza.sim import agency as agency_module

    seen: list[int] = []
    real = agency_module.agency_gen

    def watched(rng: RngFactory, turn: int, agency_id: int, year: int) -> object:
        seen.append(agency_id)
        return real(rng, turn, agency_id, year)

    monkeypatch.setattr(agency_module, "agency_gen", watched)
    game = Game(data)
    game.act(OpenRouteAction(TO_CHICAGO))
    game.advance(12)
    assert seen == [1] and game.state.sub(Abroad).agency is None
    game.act(OpenRouteAction(TO_ANTWERP))
    game.advance(12)
    assert seen == [1, 1, 2]
    office = game.state.sub(Abroad).agency
    assert office is not None and office.started and office.agency_id == 2
    fnd = game.state.sub(AgencyState)
    assert fnd.agency_id == 1
    assert ("route", TO_ANTWERP) in targets_abroad(game.state, data)
    assert {(t.kind, t.target_id) for t in office.targets} == targets_abroad(game.state, data)
    assert ("route", TO_ANTWERP) not in {(t.kind, t.target_id) for t in fnd.targets}


def test_the_office_opens_cases_in_europe_only(data: GameData) -> None:
    """Thirteen years with Europe entered and its two routes kept hot each December."""
    game = Game(data, 1)  # PL-M20: seed 7's campaign ends in 2018 since conflict.k_bp rose
    game.act(OpenRouteAction(TO_ANTWERP))
    game.act(OpenRouteAction(CASH_FROM_ANTWERP))
    for region in (4, 7):  # Europe is reached from the Caribbean
        game.state, entries, _l = enter_region(game.state, game.rng, data, region)
        game.balances = apply_entries(game.balances, entries, chart(data))
    opened: set[tuple[str, int]] = set()
    for _ in range(13):
        game.advance(11)
        heat = game.state.sub(Heat)
        for r in (TO_ANTWERP, CASH_FROM_ANTWERP):
            heat = heat.put(HeatRecord("route", r, (HeatPart("test", 10_000),)))
        game.state = game.state.with_sub(replace(heat, org_bp=9000))
        game.advance(1)
        office = game.state.sub(Abroad).agency
        assert office is not None and office.targets_year == 2005 + game.state.turn // 12
        there = targets_abroad(game.state, data)
        assert {(t.kind, t.target_id) for t in office.targets} <= there
        fnd = game.state.sub(AgencyState)
        assert not {(t.kind, t.target_id) for t in fnd.targets} & there
        for t in office.targets:
            if t.case_id is not None:
                opened.add((t.kind, t.target_id))
                case = game.state.sub(Enforcement).case(t.case_id)
                assert case is not None and (case.kind, case.target_id) == (t.kind, t.target_id)
    assert {k for k, _i in opened} >= {"route"}
    assert "organisation" not in {k for k, _i in opened}


def test_each_agency_scores_its_own_and_its_level_counts(data: GameData) -> None:
    game = Game(data)
    game.act(OpenRouteAction(TO_ANTWERP))
    game.advance(1)
    state = game.state
    ab = state.sub(Abroad)
    assert ab.agency is not None
    marked = replace(ab.agency, era="marked")
    state = state.with_sub(replace(ab, agency=marked))
    assert agency_for(state, data, "route", TO_ANTWERP) == marked
    assert agency_for(state, data, "organisation", PLAYER_ORG_ID) == state.sub(AgencyState)
    antwerp = next(p.id for p in data.world.plazas if p.key == "antwerp")
    assert agency_on_path(state, data, (1, antwerp)) == marked
    assert agency_on_path(state, data, (1, 2)) == state.sub(AgencyState)
    home = {(c.kind, c.target_id) for c in candidates(state, data)}
    there = {(c.kind, c.target_id) for c in candidates(state, data.abroad)}
    assert not home & there and ("route", TO_ANTWERP) in there
    assert ("organisation", PLAYER_ORG_ID) in home


# --- saves --------------------------------------------------------------------------------------


def test_a_save_keeps_its_markets(data: GameData, save_dir: Path) -> None:
    path = make_save(save_dir, data)
    saves.run_action(path, data, OpenRouteAction(TO_ANTWERP))
    saves.run_action(path, data, SetSellCap("cocaine", 3, "europe"))
    saves.update_state(path, lambda _s, state: stocked(state, {EUROPE: 9}))
    for _ in range(2):
        out = saves.run_turn(path, data)
    back, _ = saves.read_state(path)
    assert sub_digests(back) == sub_digests(out.new_state)
    ab = back.sub(Abroad)
    assert ab.opened == ((EUROPE, 0),) and ab.cash_in(EUROPE) > 0 and ab.agency is not None
    assert back.sub(Logistics).stock_at(EUROPE, "cocaine").lots == 3
    assert back.sub(Enforcement).next_case_id >= 1

"""The markets beyond the US Southwest, every market's price after 2025, and Europe's agency
(PL-M14b; ADR PL-0015 section 5).

- **Opening** (`open_market`): the player's first route into an export market opens it, and so
  does entering its region. One-way. Until then nothing of the market is drawn or computed.
- **Competition abroad** (`background_offer`): the holders of the market's region meet a share
  of its demand, `supplied_bp` at the whole of its ground. They are one background seller of
  neutral reputation, credited to nobody: a rival abroad lives on its traffic.
- **The price walk** (`walk_prices`, stream row 35 `price`, key (market id, product id)): from
  January 2026 one draw a month for each product of every market, open or not, so no action
  moves the draws. It is a factor on the reference price, for every seller there.
- **Europe's agency** (`agency_abroad_month`): the Continental Narcotics Office, an
  `AgencyState` of its own from the month Europe opens, run by the same rules as the FND on its
  own row of stream 25. It pursues only what stands in Europe (`targets_abroad`), and the FND
  leaves that alone. `as_abroad` swaps it in for a call.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Final

import numpy as np
from simcore.kernel.calendar import turn_to_ym
from simcore.kernel.log import LogItem
from simcore.kernel.rng import RngFactory
from simcore.state import CoreState

from plaza.sim.abroad_data import HOME_MARKET
from plaza.sim.abroad_state import Abroad
from plaza.sim.agency_state import AgencyState, TargetRow
from plaza.sim.books_state import Books
from plaza.sim.corridors import is_live
from plaza.sim.corridors_state import Corridors
from plaza.sim.data_models import GameData
from plaza.sim.logistics_state import Logistics
from plaza.sim.rivals_state import Rivals
from plaza.sim.supply_state import Supply
from plaza.sim.territory_state import Territory
from plaza.sim.world_data import Market

BP: Final = 10_000  # tunable-exempt: basis points of a whole
BACKGROUND: Final = 0  # tunable-exempt: the background seller's id (organisations start at 1)
EUROPE: Final = "europe"

# --- opening ------------------------------------------------------------------------------------


def open_market(state: CoreState, market_id: int) -> CoreState:
    ab = state.sub(Abroad)
    if market_id == HOME_MARKET or market_id in ab.opened_ids():
        return state
    return state.with_sub(replace(ab, opened=(*ab.opened, (market_id, state.turn))))


def open_region_market(state: CoreState, data: GameData, region_key: str) -> CoreState:
    """A market region just entered opens its market."""
    for m in data.export_markets.markets:
        if m.region == region_key:
            state = open_market(state, m.id)
    return state


def sell_cap(state: CoreState, market_id: int, product: str) -> int | None:
    if market_id == HOME_MARKET:
        return state.sub(Supply).sell_cap(product)
    return state.sub(Abroad).sell_cap(market_id, product)


def home_cash_cents(state: CoreState, away_cents: int) -> int:
    """The cash waiting in the home market: `away_cents` is what waits in every market."""
    return away_cents - sum(c for _m, c in state.sub(Abroad).cash)


def kpi_suffix(data: GameData, market_id: int) -> str:
    """What a KPI by product ends in: nothing for the home market, whose keys are v1's."""
    if market_id == HOME_MARKET:
        return ""
    return "." + next(m.key for m in data.all_markets.markets if m.id == market_id)


# --- competition --------------------------------------------------------------------------------


def background_offer(state: CoreState, data: GameData, market: Market, demand: int) -> int:
    """The lots the region's holders offer an export market this month (module docstring):
    before entry by the flow's shares, after it by the plazas rivals hold there."""
    key = data.export_markets.region_key(market.id)
    region = next((r for r in data.corridors.regions if r.key == key), None)
    if region is None:
        return 0
    if is_live(state, region.id):
        rivals = state.sub(Rivals)
        held = sum(1 for p in region.plazas if rivals.holder_of(p.id) is not None)
        ground = BP * held // len(region.plazas)
    else:
        flow = state.sub(Corridors).flow(region.id)
        ground = 0 if flow is None else min(BP, sum(h.share_bp for h in flow.holders))
    return demand * market.supplied_bp // BP * ground // BP


# --- prices -------------------------------------------------------------------------------------


def price_gen(rng: RngFactory, turn: int, market_id: int, product_id: int) -> np.random.Generator:
    """The one call site of row 35 `price` (PL-0009: key `(market, product)`)."""
    return rng.stream(turn, "price", market_id, product_id)


def walk_bp(state: CoreState, market_id: int, product: str) -> int:
    found = (f for m, p, f in state.sub(Abroad).prices if (m, p) == (market_id, product))
    return next(found, BP)


def market_price_bp(state: CoreState, market: Market, product: str) -> int:
    """The product's price in the market against its reference: the market's level x the walk."""
    return market.price_bp.get(product, BP) * walk_bp(state, market.id, product) // BP


def walk_prices(state: CoreState, rng: RngFactory, data: GameData) -> CoreState:
    """The month's step of every market's prices; before `from_year` nothing is drawn."""
    t = data.balance.abroad.price_walk
    if turn_to_ym(state.turn, state.meta.start_ym)[0] < t.from_year:
        return state
    products = {p.key: p.id for p in data.products.products}
    out = []
    for market in data.all_markets.markets:
        for series in market.demand:
            u = float(price_gen(rng, state.turn, market.id, products[series.product]).random())
            old = walk_bp(state, market.id, series.product)
            new = old + (BP - old) * t.pull_bp // BP + round((2 * u - 1) * t.noise_bp)
            low, high = t.range_bp
            out.append((market.id, series.product, min(high, max(low, new))))
    return state.with_sub(replace(state.sub(Abroad), prices=tuple(sorted(out))))


# --- Europe's agency ----------------------------------------------------------------------------


def europe_plazas(data: GameData) -> frozenset[int]:
    region = next((r for r in data.corridors.regions if r.key == EUROPE), None)
    return frozenset() if region is None else frozenset(p.id for p in region.plazas)


def targets_abroad(state: CoreState, data: GameData) -> frozenset[tuple[str, int]]:
    """Every (kind, id) that stands in Europe: sites, fronts and rivals there, routes that
    touch it, and the members who work there or on such a route. Empty until the agency is."""
    if state.sub(Abroad).agency is None:
        return frozenset()
    from plaza.sim.agency import member_jobs
    from plaza.sim.structure import org_view
    from plaza.sim.territory import plaza_of_members

    there = europe_plazas(data)
    keys = {p.key for p in data.world.plazas if p.id in there}
    out = {("site", s.id) for s in state.sub(Supply).sites if s.plaza_id in there}
    out |= {("front", f.id) for f in state.sub(Books).fronts if f.plaza_id in there}
    out |= {("rival", r.id) for r in state.sub(Rivals).rivals if r.home_plaza_id in there}
    for r in state.sub(Logistics).routes:
        route = data.catalogue.route(r.route_id)
        if route is not None and keys.intersection(route.path):
            out.add(("route", r.route_id))
    site_of, route_of = member_jobs(state)
    posted = plaza_of_members(state.sub(Territory), org_view(state))
    out |= {("person", p) for p, plaza in posted.items() if plaza in there}
    out |= {("person", p) for p, s in site_of.items() if ("site", s) in out}
    out |= {("person", p) for p, r_id in route_of.items() if ("route", r_id) in out}
    return frozenset(out)


def agency_for(state: CoreState, data: GameData, kind: str, target_id: int) -> AgencyState:
    """The agency whose target this is."""
    office = state.sub(Abroad).agency
    if office is not None and (kind, target_id) in targets_abroad(state, data):
        return office
    return state.sub(AgencyState)


def on_ground(state: CoreState, data: GameData, plaza_id: int) -> tuple[AgencyState, GameData]:
    """PL-M20: the agency whose ground a plaza is, and the data that agency's rules read."""
    office = state.sub(Abroad).agency
    if office is not None and plaza_id in europe_plazas(data):
        return office, data.abroad
    return state.sub(AgencyState), data


def target_rows(state: CoreState) -> tuple[TargetRow, ...]:
    """The year's target rows of both agencies, the FND's first."""
    office = state.sub(Abroad).agency
    home = state.sub(AgencyState).targets
    return home if office is None else (*home, *office.targets)


def agency_on_path(state: CoreState, data: GameData, plaza_ids: tuple[int, ...]) -> AgencyState:
    """The agency that watches a path: Europe's when the path touches Europe."""
    office = state.sub(Abroad).agency
    if office is not None and europe_plazas(data).intersection(plaza_ids):
        return office
    return state.sub(AgencyState)


def as_abroad(state: CoreState) -> CoreState:
    """The state as Europe's agency's rules read it: its record in the agency's place."""
    office = state.sub(Abroad).agency
    assert office is not None
    return state.with_sub(office)


def _back(state: CoreState, home: AgencyState) -> CoreState:
    office = state.sub(AgencyState)
    return state.with_sub(replace(state.sub(Abroad), agency=office)).with_sub(home)


def agency_abroad_month(
    state: CoreState, rng: RngFactory, data: GameData
) -> tuple[CoreState, tuple[LogItem, ...]]:
    """The office's month, after the FND's and the cases': shocks, pressure, and in December
    its budget, its research and its targets, which open cases."""
    from plaza.sim.agency import agency_month
    from plaza.sim.cases import open_cases

    europe = next((m.id for m in data.export_markets.markets if m.region == EUROPE), None)
    ab = state.sub(Abroad)
    if ab.agency is None:
        if europe not in ab.opened_ids():
            return state, ()
        state = state.with_sub(replace(ab, agency=AgencyState()))
    home = state.sub(AgencyState)
    out = agency_month(as_abroad(state), rng, data.abroad)
    state = _back(out.state, home)
    if out.opened:
        state = _back(open_cases(as_abroad(state), rng, data.abroad, out.opened), home)
    return state, out.log

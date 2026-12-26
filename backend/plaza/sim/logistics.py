"""Logistics (PL-M3c; spec 8; ADR PL-0002 sections 2-3, PL-0004 section 2, PL-0008).

**Routes.** A route is a catalogue path (routes.yaml) along plaza edges from the producing
region to a market plaza, using one method category whose five ratings stand for the whole
route (Reece's decisions 1 and 2). Its **hops** are the plazas after its head (1 for a direct
air route). From the map each month:

- **capacity** = the method's lots x the crew term x coordination (ADR PL-0013), whole lots;
  the crew term is `uncrewed + (1 - uncrewed) x crew factor`, the crew factor the role
  weights of the members working the route over the method's `crew_needed` (Reece's
  decision 3; by role, not skill, so Explain reveals nothing hidden);
- **haul** a lot = the sum over hops of the method's cost a hop, less `held_cost_bp` for a hop
  into a held, uncontested plaza, x the product's bulk factor (and the Smuggler's cut on the
  start route);
- **toll** = `toll_bp` of the cargo's value (lots x reference price) or of the cash, for each
  unaligned plaza on the path, the head included; a claim or a contested held plaza takes no
  toll and gives no cut (Reece's decision 9);
- **transit months** = the method's months, plus the long-route term;
- **stored risk** = the method's risk + a hop term, less a cut per held, uncontested plaza (and
  the Smuggler's), clamped to 0-10,000. Stored for PL-M5; no draw reads it (decision 4).

**The logistics phase** (slot `revenue`, after production): first the cargo departures, route
by route in id order and product by product in id order, each one consignment of
`min(load, home stock, capacity left)`; then each cash route's run home from the dirty cash
away from home that is not already in transit; then every consignment due this month
arrives, so a transit of 0 months reaches this month's market.

A consignment worth at least its stage's threshold is **named** (Reece's decision 5): it draws
its outcome on row 22 `shipment`, key `(shipment_id,)`, when it leaves (always two uniforms:
the outcome, then the share a partial seizure takes), and resolves when due as arrived,
delayed, partly seized, seized or stolen, at flat rates until PL-M5, with theft and delay
lowered by the crew. Every other consignment is **flow**: it loses the flat seizure share of
its lots or cash at once (whole lots or cents, rounded down, no draw) and the rest arrives.

Money: haul, tolls and the cash run's cost post debit `D5200_logistics`, credit `D1000_cash`;
cash lost posts debit `D5500_losses`, credit `D1050_cash_away`; cash home posts debit
`D1000_cash`, credit `D1050_cash_away`. Product is counted in lots only (PL-M4 values it).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace
from typing import Final

from simcore.interfaces import KpiValue
from simcore.kernel.ledger import LedgerBalances, LedgerEntry, LedgerLine, account_balance
from simcore.kernel.log import LogItem
from simcore.kernel.rng import RngFactory
from simcore.org.rules import OrgView
from simcore.state import CoreState

from plaza.sim.abroad import home_cash_cents
from plaza.sim.abroad_data import HOME_MARKET
from plaza.sim.abroad_state import Abroad
from plaza.sim.books import DIRTY, DIRTY_CASH
from plaza.sim.books_state import Unpaid
from plaza.sim.corridors import ally_toll_bp, flow_toll_bp, region_of
from plaza.sim.corridors_data import BASE_REGION
from plaza.sim.custody import leader_share
from plaza.sim.data_models import GameData
from plaza.sim.imports_state import Imports
from plaza.sim.inventory import money_text
from plaza.sim.logistics_data import BP, LogisticsBalance
from plaza.sim.logistics_state import (
    NO_CREW,
    Consignment,
    Logistics,
    LogisticsMonth,
    MarketStock,
    OpenRoute,
    Outcome,
    ShipmentResult,
)
from plaza.sim.members import Members
from plaza.sim.research.modifiers import player_factor_bp, scale
from plaza.sim.research.state import Research
from plaza.sim.rivals_market import credit_tolls
from plaza.sim.rivals_state import Rivals
from plaza.sim.seizure_odds import seizure_rates
from plaza.sim.sitdowns.effects import cut, toll_term
from plaza.sim.state import PLAYER_ORG_ID, Organisation
from plaza.sim.structure import active_units
from plaza.sim.supply import log_item, org_coordination_bp
from plaza.sim.supply_state import ROOT_CREW, Supply
from plaza.sim.territory_state import Territory
from plaza.sim.unpaid import record_unpaid
from plaza.sim.world_data import Product, RouteDef, RouteMethod

CASH_AWAY: Final = "D1050_cash_away"
LOGISTICS: Final = "D5200_logistics"
LOSSES: Final = "D5500_losses"
ROUTE_DIM: Final = "route"
PRODUCT_DIM: Final = "product"
KIND_DIM: Final = "kind"
SHIPMENT_DIM: Final = "shipment"
CREW_HUNDREDTHS: Final = 100  # tunable-exempt: crew weight is stored in hundredths
SMUGGLER: Final = "smuggler"  # the background whose start route is cheaper and safer (spec 2.1)

# The three kinds of plaza on a path (Reece's decision 9).
HELD: Final = "held"  # held and uncontested: cuts cost and risk
NEUTRAL: Final = "neutral"  # a claim, or a contested held plaza: neither
UNALIGNED: Final = "unaligned"  # takes a toll
FLOW: Final = "flow"  # PL-M14: in a region not entered; tolled by the region's own factor
RIVAL: Final = "rival"  # PL-M7a: held by a rival, which takes its own toll (Reece, question 8)


# --- lookups ------------------------------------------------------------------------------


def route_def(data: GameData, route_id: int) -> RouteDef:
    route = data.catalogue.route(route_id)
    assert route is not None, route_id
    return route


def method_of(data: GameData, route: RouteDef) -> RouteMethod:
    method = data.routes.method(route.method)
    assert method is not None, route.method
    return method


def carries_cargo(data: GameData, route: RouteDef) -> bool:
    return "product" in method_of(data, route).carries


def hops(route: RouteDef) -> int:
    return 1 if route.direct else len(route.path) - 1


def market_of(data: GameData, route: RouteDef) -> int:
    """The id of the market whose plazas the route ends in."""
    end = route.path[-1]
    return next(m.id for m in data.all_markets.markets if end in m.plazas)


def plaza_status(state: CoreState, data: GameData, key: str) -> str:
    plaza = data.world.plaza(key)
    assert plaza is not None, key
    hold = state.sub(Territory).hold(plaza.id)
    if flow_toll_bp(state, data, plaza.id) is not None:
        return FLOW
    if hold is None:
        return RIVAL if state.sub(Rivals).holder_of(plaza.id) is not None else UNALIGNED
    return HELD if hold.held and not hold.contested else NEUTRAL


def loads_home_stock(data: GameData, route: RouteDef) -> bool:
    """PL-M14: home stock lies in the northern producing region, so only a route from there
    carries it; any other route carries the import stock waiting on its path."""
    head = data.world.plaza(route.path[0])
    assert head is not None, route.path[0]
    return head.zone == "producing_region" and region_of(data, head.id) == BASE_REGION


def is_smuggler_start(state: CoreState, data: GameData, route_id: int) -> bool:
    return (
        state.sub(Organisation).background == SMUGGLER
        and route_id == data.balance.logistics.start_route
    )


def _rating(values: tuple[int, int, int, int, int], rating: int) -> int:
    return values[rating - 1]


# --- a route's terms ------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Hop:
    """One hop into `plaza`: its cost a lot at bulk 4 before and after the held cut."""

    plaza: str
    status: str
    base_cents: int
    cents: int


@dataclass(frozen=True, slots=True)
class RouteTerms:
    """A route's month, before the crew: its hops, the plazas that toll it and those that cut
    its risk, transit months and the stored risk with its parts."""

    route_id: int
    hops: tuple[Hop, ...]
    statuses: tuple[tuple[str, str], ...]  # (plaza key, status) along the whole path
    smuggler: bool
    smuggler_cost_bp: int
    base_months: int
    extra_months: int
    base_risk_bp: int
    hop_risk_bp: int
    held_risk_cut_bp: int
    smuggler_risk_bp: int
    # PL-M7a: (plaza key, rival id, toll factor bp) for each rival-held plaza on the path
    rival_tolls: tuple[tuple[str, int, int], ...] = ()

    @property
    def toll_plazas(self) -> tuple[str, ...]:
        return tuple(k for k, s in self.statuses if s == UNALIGNED)

    @property
    def held_plazas(self) -> tuple[str, ...]:
        return tuple(k for k, s in self.statuses if s == HELD)

    @property
    def transit_months(self) -> int:
        return self.base_months + self.extra_months

    @property
    def risk_bp(self) -> int:
        raw = self.base_risk_bp + self.hop_risk_bp - self.held_risk_cut_bp - self.smuggler_risk_bp
        return min(BP, max(0, raw))

    @property
    def hop_cents(self) -> int:
        """The haul a lot at bulk 4 (10,000 bp), after held cuts and before the Smuggler's."""
        return sum(h.cents for h in self.hops)


def route_terms(state: CoreState, data: GameData, route_id: int, start: int = 0) -> RouteTerms:
    """`start` (PL-M7c): the terms from the plaza at that index of the path on, for import
    stock loaded where it waits: only the plazas after it toll, cut or add hops, and the
    Smuggler's cut belongs to the head alone."""
    lb = data.balance.logistics
    route = route_def(data, route_id)
    method = method_of(data, route)
    walked = route.path if start == 0 else route.path[start + 1 :]
    statuses = tuple((k, plaza_status(state, data, k)) for k in walked)
    by_key = dict(statuses)
    per_hop = scale(
        _rating(lb.cost_cents_per_lot_hop, method.cost),
        player_factor_bp(state, data, "route.haul_cost"),
    )
    entered = walked if start else (route.path[-1],) if route.direct else route.path[1:]
    hop_list = tuple(
        Hop(
            plaza=k,
            status=by_key[k],
            base_cents=per_hop,
            cents=per_hop * (BP - lb.held_cost_bp) // BP if by_key[k] == HELD else per_hop,
        )
        for k in entered
    )
    # PL-M14: import stock at the head of a route from elsewhere paid there when it landed
    tolled = statuses if start or loads_home_stock(data, route) else statuses[1:]
    n = len(entered) if start else hops(route)
    smuggler = start == 0 and is_smuggler_start(state, data, route_id)
    held = sum(1 for _k, s in statuses if s == HELD)
    return RouteTerms(
        route_id=route_id,
        hops=hop_list,
        statuses=statuses,
        smuggler=smuggler,
        smuggler_cost_bp=lb.smuggler_cost_bp if smuggler else 0,
        base_months=_rating(lb.transit_months, method.transit_time),
        extra_months=lb.long_route_extra_months if n > lb.long_route_hops else 0,
        base_risk_bp=_rating(lb.risk_bp, method.seizure_risk),
        hop_risk_bp=lb.risk_per_hop_bp * n,
        held_risk_cut_bp=lb.held_risk_bp * held,
        smuggler_risk_bp=lb.smuggler_risk_bp if smuggler else 0,
        rival_tolls=_rival_tolls(state, data, tolled),
    )


def _rival_tolls(
    state: CoreState, data: GameData, statuses: tuple[tuple[str, str], ...]
) -> tuple[tuple[str, int, int], ...]:
    """PL-M7a: each rival-held plaza on the path, its holder and its personality's toll
    factor (brief question 8)."""
    rivals = state.sub(Rivals)
    out = []
    for key, status in statuses:
        if status not in (RIVAL, FLOW):
            continue
        plaza = data.world.plaza(key)
        assert plaza is not None
        if status == FLOW:  # PL-M14: taken by the region's holders, on no one's books
            out.append((key, 0, flow_toll_bp(state, data, plaza.id) or 0))
            continue
        rid = rivals.holder_of(plaza.id)
        rival = None if rid is None else rivals.rival(rid)
        if rival is not None:
            factor = data.rivals.personality(rival.personality).toll_factor_bp
            factor = ally_toll_bp(state, data, rival.id, factor)  # PL-M14
            factor = cut(factor, toll_term(state, rival.id))  # PL-M15
            out.append((key, rival.id, factor))
    return tuple(out)


def haul_per_lot_cents(data: GameData, terms: RouteTerms, bulk: int) -> int:
    lb = data.balance.logistics
    bulk_bp = _rating(lb.bulk_bp, bulk)
    return terms.hop_cents * bulk_bp * (BP - terms.smuggler_cost_bp) // (BP * BP)


def toll_cents(data: GameData, terms: RouteTerms, value_cents: int) -> int:
    """Unaligned plazas' tolls (PL-M3c) and, from PL-M7a, each rival holder's own."""
    unaligned = value_cents * data.balance.logistics.toll_bp * len(terms.toll_plazas) // BP
    return unaligned + sum(cents for _, cents in rival_toll_parts(data, terms, value_cents))


def rival_toll_parts(
    data: GameData, terms: RouteTerms, value_cents: int
) -> tuple[tuple[int, int], ...]:
    """(rival id, cents) of the toll each rival holder on the path takes: `toll_bp` x its
    toll factor of the value (PL-M7a; brief question 8)."""
    toll_bp = data.balance.logistics.toll_bp
    return tuple(
        (rid, value_cents * toll_bp * factor // (BP * BP))
        for _key, rid, factor in terms.rival_tolls
    )


def cash_cost_cents(data: GameData, cents: int) -> int:
    return cents * data.balance.logistics.cash_cost_bp // BP


# --- crews ----------------------------------------------------------------------------------


def route_of_members(state: CoreState, view: OrgView) -> dict[int, int]:
    """Each active member's route, for members who work one. The first unit up a member's
    chain that is assigned to a plaza or crews a route decides: if it crews a route, the
    member works that route. A member whose chain has no such unit works the root's route, if
    the root crews one (PL-M3b's rule for sites, carried over)."""
    logistics = state.sub(Logistics)
    assigned = dict(state.sub(Territory).assignments)
    by_unit = {r.crew_unit_id: r.route_id for r in logistics.routes if r.crew_unit_id is not None}
    root_route = by_unit.get(ROOT_CREW)
    out: dict[int, int] = {}
    for pid, unit_id in sorted(view.unit_of.items()):
        first = next((u for u in view.unit_chain(unit_id) if u in assigned or u in by_unit), None)
        route = root_route if first is None else by_unit.get(first)
        if route is not None:
            out[pid] = route
    return out


def crew_by_route(state: CoreState, data: GameData, view: OrgView) -> dict[int, tuple[float, int]]:
    """(weighted crew, headcount) working each route."""
    members = state.sub(Members)
    rw = data.balance.logistics.role_weight
    leader, share = leader_share(state, data)  # PL-M10c
    researching = state.sub(Research).researchers()  # PL-M11: researchers crew nothing
    out: dict[int, tuple[float, int]] = {}
    for pid, route_id in route_of_members(state, view).items():
        person = members.person(pid)
        if person is None or pid in researching:
            continue
        weight, count = out.get(route_id, (0.0, 0))
        own = rw.of(person.role) * (share if pid == leader else 1.0)  # PL-M10c: custody
        out[route_id] = (weight + own, count + 1)
    return out


def crew_factor_bp(data: GameData, route: RouteDef, weight: float) -> int:
    needed = data.balance.logistics.crew_needed[route.method]
    return min(BP, int(weight * BP / needed))


def crew_term_bp(lb: LogisticsBalance, crew_bp: int) -> int:
    return lb.uncrewed_bp + (BP - lb.uncrewed_bp) * crew_bp // BP


def capacity_lots(
    data: GameData, route: RouteDef, crew_bp: int, coord_bp: int, research_bp: int = BP
) -> int:
    """`research_bp`: the player's `route.capacity` factor (PL-M11), untouched at 10,000."""
    lb = data.balance.logistics
    base = _rating(lb.capacity_lots, method_of(data, route).capacity)
    return scale(base * crew_term_bp(lb, crew_bp) * coord_bp // (BP * BP), research_bp)


def cash_capacity_cents(data: GameData, route: RouteDef, crew_bp: int, coord_bp: int) -> int:
    lb = data.balance.logistics
    base = _rating(lb.cash_capacity_cents, method_of(data, route).capacity)
    if market_of(data, route) != HOME_MARKET:  # PL-M14b
        base = base * data.balance.abroad.cash_capacity_bp // BP
    return base * crew_term_bp(lb, crew_bp) * coord_bp // (BP * BP)


def tidy_routes(state: CoreState) -> CoreState:
    """Clear a crew that can no longer work its route: a unit no longer active, a unit that
    now crews a site, or the root when it crews a site. Nothing draws."""
    logistics = state.sub(Logistics)
    supply = state.sub(Supply)
    active = {u.id for u in active_units(state)}
    changed = logistics
    for route in logistics.routes:
        crew = route.crew_unit_id
        if crew is None:
            continue
        ok = (crew == ROOT_CREW or crew in active) and supply.site_of_unit(crew) is None
        if not ok:
            changed = changed.put_route(replace(route, crew_unit_id=None))
    return state if changed is logistics else state.with_sub(changed)


def new_route(data: GameData, route_id: int, turn: int) -> OpenRoute:
    return OpenRoute(
        route_id=route_id,
        crew_unit_id=None,
        loads=(),
        cash=route_def(data, route_id).cash,
        opened_turn=turn,
    )


def start_logistics(data: GameData, turn: int) -> Logistics:
    """A New game's logistics: the start route, uncrewed, carrying all it can and cash home
    (Reece's decision 7)."""
    return Logistics(
        routes=(new_route(data, data.balance.logistics.start_route, turn),), started=True
    )


def ensure_logistics(state: CoreState, data: GameData) -> CoreState:
    """A save from before PL-M3c opens the start route in its first month (no draw)."""
    logistics = state.sub(Logistics)
    if logistics.started:
        return state
    start = data.balance.logistics.start_route
    if logistics.route(start) is None:
        logistics = logistics.put_route(new_route(data, start, state.turn))
    return state.with_sub(replace(logistics, started=True))


# --- named shipments ------------------------------------------------------------------------


def stage(state: CoreState, data: GameData) -> int:
    members = len(state.sub(Members).active_ids(PLAYER_ORG_ID))
    return data.balance.logistics.stage_of(members)


def threshold_cents(data: GameData, stage_no: int, kind: str) -> int | None:
    named = data.balance.logistics.named_threshold
    values = named.cargo_cents if kind == "cargo" else named.cash_cents
    return values[stage_no - 1]


def outcome_bands(
    lb: LogisticsBalance,
    crew_bp: int,
    rates: tuple[int, int] | None = None,
    research: tuple[int, int] = (BP, BP),
) -> tuple[tuple[Outcome, int], ...]:
    """The cumulative upper bounds (bp) of each outcome, in draw order; arrived is the rest.
    `rates` are the month's (seized, partly seized) rates from PL-M5b's seizure odds; PL-M3c's
    flat rates without them. `research` (PL-M11): the player's `route.theft` and `route.delay`
    factors, untouched at 10,000."""
    o = lb.outcomes
    cut = BP - o.crew_cut_bp * crew_bp // BP
    seized, partial = (o.seizure_bp, o.partial_bp) if rates is None else rates
    out: list[tuple[Outcome, int]] = []
    edge = 0
    for name, rate in (
        ("seized", seized),
        ("partly_seized", partial),
        ("stolen", scale(o.stolen_bp * cut // BP, research[0])),
        ("delayed", scale(o.delayed_bp * cut // BP, research[1])),
    ):
        edge += rate
        out.append((name, edge))  # type: ignore[arg-type]
    return tuple(out)


def draw_outcome(
    rng: RngFactory,
    lb: LogisticsBalance,
    turn: int,
    shipment_id: int,
    crew_bp: int,
    rates: tuple[int, int] | None = None,
    research: tuple[int, int] = (BP, BP),
) -> tuple[Outcome, int]:
    """A named shipment's outcome and, if partly seized, the share lost. Always two draws."""
    gen = rng.stream(turn, "shipment", shipment_id)
    u = int(float(gen.random()) * BP)
    s = float(gen.random())
    lo, hi = lb.outcomes.partial_share_bp
    share = lo + round(s * (hi - lo))
    for name, edge in outcome_bands(lb, crew_bp, rates, research):
        if u < edge:
            return name, share if name == "partly_seized" else 0
    return "arrived", 0


def lost_share_bp(c: Consignment) -> int:
    if not c.named:
        return 0
    if c.outcome in ("seized", "stolen"):
        return BP
    if c.outcome == "partly_seized":
        return c.loss_share_bp
    return 0


# --- the logistics month --------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class LogisticsMonthOut:
    state: CoreState
    entries: tuple[LedgerEntry, ...]
    log: tuple[LogItem, ...]


def _dims(route_id: int, **more: str) -> tuple[tuple[str, str], ...]:
    return tuple(sorted({ROUTE_DIM: str(route_id), **more}.items()))


def _entry(
    turn: int, memo: str, debit: str, credit: str, amount: int, dims: tuple[tuple[str, str], ...]
) -> LedgerEntry:
    return LedgerEntry(
        turn,
        PLAYER_ORG_ID,
        memo,
        (LedgerLine(debit, amount, dims=dims), LedgerLine(credit, -amount, dims=dims)),
        book=DIRTY,
    )


class _Month:
    """The month's running figures while the phase works through the routes."""

    def __init__(self, turn: int, stage_no: int) -> None:
        self.entries: list[LedgerEntry] = []
        self.logs: list[LogItem] = []
        self.totals = LogisticsMonth(turn=turn, stage=stage_no)
        self.products: dict[str, tuple[int, int]] = {}

    def ship(self, product: str, lots: int, cents: int) -> None:
        had = self.products.get(product, (0, 0))
        self.products[product] = (had[0] + lots, had[1] + cents)

    def add(self, **more: int) -> None:
        t = self.totals
        self.totals = replace(t, **{k: getattr(t, k) + v for k, v in more.items()})

    def post(
        self, memo: str, debit: str, credit: str, amount: int, dims: tuple[tuple[str, str], ...]
    ) -> None:
        if amount > 0:
            self.entries.append(_entry(self.totals.turn, memo, debit, credit, amount, dims))


def _arrive_cargo(
    logistics: Logistics, market_id: int, product: str, lots: int, quality: int
) -> Logistics:
    if lots <= 0:
        return logistics
    stock = logistics.stock_at(market_id, product)
    total = stock.lots + lots
    mean = (stock.lots * stock.quality_bp + lots * quality) // total
    return logistics.put_stock(MarketStock(market_id, product, total, mean))


def logistics_month(
    state: CoreState,
    rng: RngFactory,
    data: GameData,
    view: OrgView,
    balances: LedgerBalances,
    dirty_cash: int | None = None,
) -> LogisticsMonthOut:
    """The logistics phase's body (module docstring). PL-M10c (ADR PL-0003 amended): with
    `dirty_cash`, cargo leaves only as far as dirty cash pays its haul and tolls, route by
    route in id order; cargo not paid for stays where it is. Cash runs are paid from the cash
    they carry and are not gated (`plaza.sim.unpaid`)."""
    lb = data.balance.logistics
    state = tidy_routes(ensure_logistics(state, data))
    turn = state.turn
    stage_no = stage(state, data)
    m = _Month(turn, stage_no)
    logistics = state.sub(Logistics)
    supply = state.sub(Supply)
    crews = crew_by_route(state, data, view)
    coord = org_coordination_bp(state, data, view)
    away = account_balance(balances, PLAYER_ORG_ID, CASH_AWAY) - logistics.cash_in_transit()
    abroad = state.sub(Abroad)  # PL-M14b: what waits in each export market
    waiting_in = dict(abroad.cash)
    waiting_in[HOME_MARKET] = home_cash_cents(state, away)
    next_id = logistics.next_shipment_id
    pending: list[Consignment] = list(logistics.in_transit)
    tolls_to: dict[int, int] = {}  # PL-M7a: tolls paid to each rival holder this month
    imports = state.sub(Imports)  # PL-M7c: import stock waiting at crossings
    waiting = bool(imports.stock)
    plaza_ids = {p.key: p.id for p in data.world.plazas}
    cash = dirty_cash
    unpaid: dict[int, int] = {}  # route id -> cargo cost not paid
    r_cap = player_factor_bp(state, data, "route.capacity")  # PL-M11
    r_outcome = (
        player_factor_bp(state, data, "route.theft"),
        player_factor_bp(state, data, "route.delay"),
    )

    def afford(product: Product, lots: int, terms: RouteTerms, route_id: int) -> int:
        """PL-M10c: the most of `lots` whose haul and toll dirty cash covers (all, ungated)."""
        if cash is None or lots <= 0:
            return lots

        def cost(k: int) -> int:
            per = haul_per_lot_cents(data, terms, product.bulk)
            return k * per + toll_cents(data, terms, k * product.ref_price_cents)

        if cost(lots) <= cash:
            return lots
        lo, hi = 0, lots
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if cost(mid) <= cash:
                lo = mid
            else:
                hi = mid - 1
        unpaid[route_id] = unpaid.get(route_id, 0) + cost(lots) - cost(lo)
        return lo

    for route in logistics.routes:
        rdef = route_def(data, route.route_id)
        terms = route_terms(state, data, route.route_id)
        weight, _count = crews.get(route.route_id, (0.0, 0))
        crew_bp = crew_factor_bp(data, rdef, weight)
        crew_c = round(weight * CREW_HUNDREDTHS)
        crew_unit = NO_CREW if route.crew_unit_id is None else route.crew_unit_id
        cap = capacity_lots(data, rdef, crew_bp, coord, r_cap) if carries_cargo(data, rdef) else 0
        cash_cap = cash_capacity_cents(data, rdef, crew_bp, coord) if route.cash else 0
        months = terms.transit_months
        market_id = market_of(data, rdef)
        left = cap
        from_home = loads_home_stock(data, rdef)  # PL-M14
        moved = lost_lots = haul_total = toll_total = cash_moved = cash_cost = 0
        full_with_stock = False
        # --- cargo
        limit = threshold_cents(data, stage_no, "cargo")

        def depart(
            product: Product,
            lots: int,
            quality: int,
            terms: RouteTerms,
            *,
            route: OpenRoute = route,
            limit: int | None = limit,
            crew_bp: int = crew_bp,
            crew_unit: int = crew_unit,
            crew_c: int = crew_c,
            market_id: int = market_id,
        ) -> None:
            """One consignment of `lots` leaves on the route under `terms` (the loop's values
            bound as defaults)."""
            nonlocal next_id, logistics, moved, lost_lots, haul_total, toll_total, cash
            value = lots * product.ref_price_cents
            haul = lots * haul_per_lot_cents(data, terms, product.bulk)
            toll = toll_cents(data, terms, value)
            if cash is not None:
                cash -= haul + toll
            for rid, cents in rival_toll_parts(data, terms, value):  # PL-M7a
                tolls_to[rid] = tolls_to.get(rid, 0) + cents
            m.post(
                "Haul",
                LOGISTICS,
                DIRTY_CASH,
                haul,
                _dims(route.route_id, **{PRODUCT_DIM: product.key, KIND_DIM: "haul"}),
            )
            m.post(
                "Toll",
                LOGISTICS,
                DIRTY_CASH,
                toll,
                _dims(route.route_id, **{PRODUCT_DIM: product.key, KIND_DIM: "toll"}),
            )
            haul_total += haul
            toll_total += toll
            m.ship(product.key, lots, haul + toll)
            moved += lots
            named = limit is not None and value >= limit
            rates = seizure_rates(state, data, route.route_id, terms.risk_bp, product.key)
            if named:
                outcome, share = draw_outcome(rng, lb, turn, next_id, crew_bp, rates, r_outcome)
                pending.append(
                    Consignment(
                        id=next_id,
                        route_id=route.route_id,
                        kind="cargo",
                        product=product.key,
                        lots=lots,
                        quality_bp=quality,
                        cents=0,
                        departed_turn=turn,
                        due_turn=turn + terms.transit_months,
                        named=True,
                        crew_unit_id=crew_unit,
                        crew_weight_c=crew_c,
                        crew_bp=crew_bp,
                        value_cents=value,
                        outcome=outcome,
                        loss_share_bp=share,
                    )
                )
                next_id += 1
                m.add(named=1)
                return
            lost = lots * rates[0] // BP
            lost_lots += lost
            if terms.transit_months == 0:
                logistics = _arrive_cargo(logistics, market_id, product.key, lots - lost, quality)
            elif lots - lost > 0:
                pending.append(
                    Consignment(
                        id=next_id,
                        route_id=route.route_id,
                        kind="cargo",
                        product=product.key,
                        lots=lots - lost,
                        quality_bp=quality,
                        cents=0,
                        departed_turn=turn,
                        due_turn=turn + terms.transit_months,
                        named=False,
                        crew_unit_id=crew_unit,
                        crew_weight_c=crew_c,
                        crew_bp=crew_bp,
                        value_cents=(lots - lost) * product.ref_price_cents,
                    )
                )
                next_id += 1

        for product in sorted(data.products.products, key=lambda p: p.id):
            if left <= 0:
                if from_home and supply.stock_of(product.key).lots > 0:
                    full_with_stock = True
                continue
            load = route.load_of(product.key)
            budget = left if load is None else min(left, load)
            # PL-M7c: import stock waiting at a plaza on the path goes first, in path order
            if waiting and not rdef.direct:
                first = 1 if from_home else 0  # PL-M14: a port's stock waits at the head
                for idx, key in enumerate(rdef.path[first:], start=first):
                    held = imports.stock_at(plaza_ids[key], product.key)
                    at = route_terms(state, data, route.route_id, idx)
                    take = afford(product, min(held.lots, budget), at, route.route_id)
                    if take <= 0:
                        continue
                    imports = imports.put_stock(replace(held, lots=held.lots - take))
                    budget -= take
                    left -= take
                    depart(product, take, held.quality_bp, at)
            if not from_home:
                continue
            home = supply.stock_of(product.key)
            lots = afford(product, min(home.lots, budget), terms, route.route_id)
            if lots <= 0:
                continue
            left -= lots
            if home.lots > lots and (load is None or load > lots):
                full_with_stock = True
            supply = supply.put_stock(replace(home, lots=home.lots - lots))
            depart(product, lots, home.quality_bp, terms)
        # --- cash home
        away = waiting_in.get(market_id, 0)
        if route.cash and away > 0 and cash_cap > 0:
            cents = min(away, cash_cap)
            waiting_in[market_id] = away - cents
            if market_id != HOME_MARKET:
                abroad = abroad.with_cash(market_id, away - cents)
            cash_moved = cents
            cash_cost = cash_cost_cents(data, cents) + toll_cents(data, terms, cents)
            if cash is not None:  # not gated: paid from what it carries (plaza.sim.unpaid)
                cash -= cash_cost
            for rid, part in rival_toll_parts(data, terms, cents):  # PL-M7a
                tolls_to[rid] = tolls_to.get(rid, 0) + part
            m.post(
                "Cash run",
                LOGISTICS,
                DIRTY_CASH,
                cash_cost,
                _dims(route.route_id, **{KIND_DIM: "cash_run"}),
            )
            limit = threshold_cents(data, stage_no, "cash")
            cash_rates = seizure_rates(state, data, route.route_id, terms.risk_bp, None)
            if limit is not None and cents >= limit:
                outcome, share = draw_outcome(
                    rng, lb, turn, next_id, crew_bp, cash_rates, r_outcome
                )
                pending.append(
                    Consignment(
                        id=next_id,
                        route_id=route.route_id,
                        kind="cash",
                        product="",
                        lots=0,
                        quality_bp=0,
                        cents=cents,
                        departed_turn=turn,
                        due_turn=turn + months,
                        named=True,
                        crew_unit_id=crew_unit,
                        crew_weight_c=crew_c,
                        crew_bp=crew_bp,
                        value_cents=cents,
                        outcome=outcome,
                        loss_share_bp=share,
                    )
                )
                next_id += 1
                m.add(named=1)
            else:
                lost = cents * cash_rates[0] // BP
                m.post(
                    "Cash seized in flow",
                    LOSSES,
                    CASH_AWAY,
                    lost,
                    _dims(route.route_id, **{KIND_DIM: "cash"}),
                )
                m.add(cash_lost_cents=lost)
                pending.append(
                    Consignment(
                        id=next_id,
                        route_id=route.route_id,
                        kind="cash",
                        product="",
                        lots=0,
                        quality_bp=0,
                        cents=cents - lost,
                        departed_turn=turn,
                        due_turn=turn + months,
                        named=False,
                        crew_unit_id=crew_unit,
                        crew_weight_c=crew_c,
                        crew_bp=crew_bp,
                        value_cents=cents - lost,
                    )
                )
                next_id += 1
        half = BP // 2
        if crew_bp < half <= route.last_crew_bp:
            m.logs.append(
                log_item(turn, "route_undermanned", "route", route.route_id, route=rdef.name)
            )
        was_full = 0 < route.last_capacity_lots <= route.last_lots
        if full_with_stock and not was_full:
            m.logs.append(log_item(turn, "route_full", "route", route.route_id, route=rdef.name))
        m.add(
            lots_shipped=moved, lots_lost=lost_lots, cost_cents=haul_total + toll_total + cash_cost
        )
        logistics = logistics.put_route(
            replace(
                route,
                last_turn=turn,
                last_crew_weight_c=crew_c,
                last_crew_bp=crew_bp,
                last_coordination_bp=coord,
                last_capacity_lots=cap,
                last_cash_capacity_cents=cash_cap,
                last_lots=moved,
                last_lost_lots=lost_lots,
                last_cash_cents=cash_moved,
                last_haul_cents=haul_total,
                last_toll_cents=toll_total,
                last_cash_cost_cents=cash_cost,
                last_transit_months=months,
                last_risk_bp=terms.risk_bp,
            )
        )
    # --- arrivals: every consignment due this month, in id order
    staying: list[Consignment] = []
    results = list(logistics.results)
    first_cash = False
    for c in sorted(pending, key=lambda x: x.id):
        if c.due_turn > turn:
            staying.append(c)
            continue
        if c.named and c.outcome == "delayed" and not c.delayed:
            staying.append(replace(c, due_turn=c.due_turn + lb.outcomes.delay_months, delayed=True))
            m.logs.append(log_item(turn, "shipment_delayed", "shipment", c.id, shipment=c.id))
            continue
        share = lost_share_bp(c)
        rdef = route_def(data, c.route_id)
        if c.kind == "cargo":
            lost = c.lots * share // BP
            logistics = _arrive_cargo(
                logistics, market_of(data, rdef), c.product, c.lots - lost, c.quality_bp
            )
            m.add(lots_lost=lost)
            lost_cents = 0
            lost_cost = lost * supply.stock_of(c.product).cost_cents  # PL-M10c: at cost
        else:
            lost_cents = c.cents * share // BP
            landed = c.cents - lost_cents
            dims = _dims(c.route_id, **{KIND_DIM: "cash", SHIPMENT_DIM: str(c.id)})
            m.post("Cash lost", LOSSES, CASH_AWAY, lost_cents, dims)
            m.post("Cash home", DIRTY_CASH, CASH_AWAY, landed, dims)
            m.add(cash_lost_cents=lost_cents, cash_home_cents=landed)
            if landed > 0 and not logistics.ever_cash_home and not first_cash:
                first_cash = True
                m.logs.append(log_item(turn, "first_cash_home", "route", c.route_id, cents=landed))
            lost = 0
            lost_cost = 0
        if c.named:
            loss: dict[str, int | str] = (
                {"lost": lost, "value": money_text(lost_cost)} if lost_cost else {}
            )
            results.append(
                ShipmentResult(
                    id=c.id,
                    route_id=c.route_id,
                    kind=c.kind,
                    product=c.product,
                    lots=c.lots,
                    cents=c.cents,
                    departed_turn=c.departed_turn,
                    resolved_turn=turn,
                    outcome=c.outcome,
                    lost_lots=lost,
                    lost_cents=lost_cents,
                    crew_unit_id=c.crew_unit_id,
                    value_cents=c.value_cents,
                )
            )
            m.logs.append(
                log_item(
                    turn,
                    "shipment_result",
                    "shipment",
                    c.id,
                    shipment=c.id,
                    route=rdef.name,
                    outcome=c.outcome,
                    **loss,
                )
            )
    logistics = replace(
        logistics,
        in_transit=tuple(staying),
        # sorted by id, as every tuple of state (and as a save reads them back; PL-M5c): a
        # consignment that leaves and lands within a month can resolve before an older one
        results=tuple(sorted(results, key=lambda r: r.id)),
        month=replace(
            m.totals, by_product=tuple((p, n, c) for p, (n, c) in sorted(m.products.items()))
        ),
        next_shipment_id=next_id,
        ever_cash_home=logistics.ever_cash_home or first_cash,
    )
    state = state.with_sub(supply).with_sub(logistics).with_sub(abroad)
    if waiting:
        state = state.with_sub(imports)  # PL-M7c
    state = credit_tolls(state, tolls_to)  # PL-M7a: into each rival's month
    logs = tuple(m.logs)
    if dirty_cash is not None:  # PL-M10c
        records = tuple(Unpaid("cargo", rid, turn, c) for rid, c in sorted(unpaid.items()))
        state, line = record_unpaid(state, ("cargo",), records)
        logs += line
    return LogisticsMonthOut(state, tuple(m.entries), logs)


# --- KPIs -----------------------------------------------------------------------------------

LOTS_SHIPPED_KPI = "lots_shipped"
LOTS_LOST_KPI = "lots_lost"
NAMED_KPI = "named_shipments"
CASH_HOME_KPI = "cash_home_cents"
CASH_LOST_KPI = "cash_lost_cents"
CASH_AWAY_KPI = "cash_away_cents"
LOGISTICS_KPI = "logistics_cents"


class LogisticsKpis:
    """A `KpiProvider`: the month's lots shipped and lost, named shipments, cash home and lost,
    and logistics costs (spec 10.3: seizure losses)."""

    key = "logistics"

    def kpis(self, state: CoreState, entity_id: int) -> Mapping[str, KpiValue]:
        del entity_id
        month = state.sub(Logistics).month
        fresh = month.turn == state.turn
        return {
            LOTS_SHIPPED_KPI: month.lots_shipped if fresh else 0,
            LOTS_LOST_KPI: month.lots_lost if fresh else 0,
            NAMED_KPI: month.named if fresh else 0,
            CASH_HOME_KPI: month.cash_home_cents if fresh else 0,
            CASH_LOST_KPI: month.cash_lost_cents if fresh else 0,
            LOGISTICS_KPI: month.cost_cents if fresh else 0,
        }


class CashAwayKpi:
    """A `LedgerKpiProvider`: dirty cash away from home at the month's close."""

    key = "cash_away"

    def ledger_kpis(
        self, state: CoreState, entity_id: int, balances: LedgerBalances
    ) -> Mapping[str, KpiValue]:
        del state
        return {CASH_AWAY_KPI: account_balance(balances, entity_id, CASH_AWAY)}

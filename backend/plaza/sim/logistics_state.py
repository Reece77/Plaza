"""The logistics sub-state (PL-M3c; spec 8; ADR PL-0002 section 3): the player's open routes,
consignments in transit, the named results, the stock that has reached the market and the
month's totals. Rules live in `plaza.sim.logistics`; this module only holds the records, so
`plaza.sim.state` can register it without importing the rules. Every tuple is sorted by its id
or key.

PL-M3b's product stock (`plaza.sim.supply_state.Stock`) is the **home** stock, in the
producing region; the market stock here holds the lots that have arrived (Reece's decision 8).
Nothing here is hidden: a named shipment's drawn outcome is held until it is due and never
served before then (`plaza.sim.logistics_views` shows a consignment in transit without it).
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Final, Literal

type ConsignmentKind = Literal["cargo", "cash"]
type Outcome = Literal["arrived", "delayed", "partly_seized", "seized", "stolen"]

OUTCOMES: Final[tuple[Outcome, ...]] = ("arrived", "delayed", "partly_seized", "seized", "stolen")
NO_CREW: Final = -1  # tunable-exempt: a consignment that left with no crew (unit ids are >= 0)


@dataclass(frozen=True, slots=True)
class OpenRoute:
    """A catalogue route the player runs. `crew_unit_id` is a unit, the root (0) or None.
    `loads` holds the products with a set monthly load in lots ((product, lots), sorted); a
    product not listed goes "all the route can carry". The `last_*` fields are the last
    month's figures for display and Explain (money in cents, the crew in hundredths)."""

    route_id: int
    crew_unit_id: int | None
    loads: tuple[tuple[str, int], ...]
    cash: bool
    opened_turn: int
    last_turn: int = -1
    last_crew_weight_c: int = 0
    last_crew_bp: int = 0
    last_coordination_bp: int = 0
    last_capacity_lots: int = 0
    last_cash_capacity_cents: int = 0
    last_lots: int = 0
    last_lost_lots: int = 0
    last_cash_cents: int = 0
    last_haul_cents: int = 0
    last_toll_cents: int = 0
    last_cash_cost_cents: int = 0
    last_transit_months: int = 0
    last_risk_bp: int = 0

    def load_of(self, product: str) -> int | None:
        return next((n for p, n in self.loads if p == product), None)


@dataclass(frozen=True, slots=True)
class Consignment:
    """A consignment in transit: cargo (`product`, `lots` at `quality_bp`) or cash (`cents`).
    A named one carries its outcome, drawn when it left (stream `shipment`), and the share it
    loses when partly seized; it is reported when due. `delayed` marks one already held back.
    The crew is the route's at departure: unit (`NO_CREW` for none), weight in hundredths and
    crew factor."""

    id: int
    route_id: int
    kind: ConsignmentKind
    product: str
    lots: int
    quality_bp: int
    cents: int
    departed_turn: int
    due_turn: int
    named: bool
    crew_unit_id: int
    crew_weight_c: int
    crew_bp: int
    value_cents: int
    outcome: Outcome = "arrived"
    loss_share_bp: int = 0
    delayed: bool = False


@dataclass(frozen=True, slots=True)
class ShipmentResult:
    """A named shipment once resolved: the season's fixture list, kept whole."""

    id: int
    route_id: int
    kind: ConsignmentKind
    product: str
    lots: int
    cents: int
    departed_turn: int
    resolved_turn: int
    outcome: Outcome
    lost_lots: int
    lost_cents: int
    crew_unit_id: int
    value_cents: int


@dataclass(frozen=True, slots=True)
class MarketStock:
    """Lots that have reached a market, at the lot-weighted mean quality."""

    market_id: int
    product: str
    lots: int = 0
    quality_bp: int = 0


@dataclass(frozen=True, slots=True)
class LogisticsMonth:
    """The month's totals for the KPIs (`plaza.sim.logistics.LogisticsKpis`)."""

    turn: int = -1
    lots_shipped: int = 0
    lots_lost: int = 0
    named: int = 0
    cash_home_cents: int = 0
    cash_lost_cents: int = 0
    cost_cents: int = 0
    stage: int = 1
    by_product: tuple[tuple[str, int, int], ...] = ()  # (product, lots shipped, haul + tolls)

    def shipped(self, product: str) -> tuple[int, int]:
        """(lots shipped, haul and tolls) of one product this month."""
        return next(((lots, c) for p, lots, c in self.by_product if p == product), (0, 0))


@dataclass(frozen=True, slots=True)
class Logistics:
    """`started`: the start route has been opened (a save from before PL-M3c opens it in its
    first month). `ever_cash_home`: cash has come home once (the inbox's first item)."""

    routes: tuple[OpenRoute, ...] = ()
    in_transit: tuple[Consignment, ...] = ()
    results: tuple[ShipmentResult, ...] = ()
    market_stock: tuple[MarketStock, ...] = ()
    month: LogisticsMonth = LogisticsMonth()
    next_shipment_id: int = 1
    started: bool = False
    ever_cash_home: bool = False

    def route(self, route_id: int) -> OpenRoute | None:
        return next((r for r in self.routes if r.route_id == route_id), None)

    def route_of_unit(self, unit_id: int) -> OpenRoute | None:
        return next((r for r in self.routes if r.crew_unit_id == unit_id), None)

    def put_route(self, route: OpenRoute) -> Logistics:
        rest = [r for r in self.routes if r.route_id != route.route_id]
        rest.append(route)
        return replace(self, routes=tuple(sorted(rest, key=lambda r: r.route_id)))

    def drop_route(self, route_id: int) -> Logistics:
        return replace(self, routes=tuple(r for r in self.routes if r.route_id != route_id))

    def stock_at(self, market_id: int, product: str) -> MarketStock:
        return next(
            (s for s in self.market_stock if (s.market_id, s.product) == (market_id, product)),
            MarketStock(market_id, product),
        )

    def put_stock(self, stock: MarketStock) -> Logistics:
        key = (stock.market_id, stock.product)
        rest = [s for s in self.market_stock if (s.market_id, s.product) != key]
        if stock.lots > 0:
            rest.append(stock)
        return replace(
            self, market_stock=tuple(sorted(rest, key=lambda s: (s.market_id, s.product)))
        )

    def cash_in_transit(self) -> int:
        return sum(c.cents for c in self.in_transit if c.kind == "cash")

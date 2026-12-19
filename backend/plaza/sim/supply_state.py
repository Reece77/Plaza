"""The supply sub-state (PL-M3b; spec 6-7): sites, generated suppliers, each product's
inventory, each market-product's last month and the player's sell caps. Rules live in
`plaza.sim.supply`; this module only holds the records, so `plaza.sim.state` can register it
without importing the rules. Every tuple is sorted by its id or key.

A supplier's `reliability_bp` is a hidden true value (SC-0008): the player learns it only
from the supplier's delivery record, never from a view, a response or Explain.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Final, Literal

from simcore.kernel.hidden import hidden_field

ROOT_CREW: Final = 0  # a site worked by the root: the members with no assigned unit
PRECURSOR_SLOT: Final = "precursor"  # the input slot a family's accepted precursor fills

type NodeKind = Literal["precursor", "category"]


@dataclass(frozen=True, slots=True)
class Site:
    """A site in a held plaza. `crew_unit_id` is a unit, `ROOT_CREW`, or None (no crew).
    `suppliers` maps each input slot (`precursor`, or a reagent category key) to the chosen
    supplier, sorted by slot. The `last_*` fields record the last month for display and
    Explain; `crew_weight_c` is the crew's weight in hundredths."""

    id: int
    plaza_id: int
    kind: str
    tier: str
    product: str
    family: str
    crew_unit_id: int | None
    plan_pct: int
    suppliers: tuple[tuple[str, int], ...]
    opened_turn: int
    book_value_cents: int
    last_turn: int = -1
    last_crew_weight_c: int = 0
    last_crew_bp: int = 0
    last_coordination_bp: int = 0
    last_wanted_lots: int = 0
    last_supplied_bp: int = 0
    last_output_lots: int = 0
    last_output_noise_bp: int = 0
    last_quality_bp: int = 0
    last_quality_noise_bp: int = 0
    last_supply_cents: int = 0
    last_running_cents: int = 0

    def supplier_for(self, slot: str) -> int | None:
        return next((s for k, s in self.suppliers if k == slot), None)


@dataclass(frozen=True, slots=True)
class Supplier:
    """A generated counterparty for one supply node, with its memory of the player's orders
    (`months_ordered`, `units_ordered`, `units_delivered`; the last month's in `last_*`)."""

    id: int
    name: str
    node_kind: NodeKind
    node: str
    source_region: str
    price_bp: int
    reliability_bp: int = hidden_field()
    available_turn: int = 0
    months_ordered: int = 0
    units_ordered: int = 0
    units_delivered: int = 0
    last_ordered: int = 0
    last_delivered: int = 0


@dataclass(frozen=True, slots=True)
class Stock:
    """A product's inventory in lots, at the lot-weighted mean quality. `ever_sold` marks a
    product that has sold at least once (the inbox's first-sale item). `cost_cents` is the
    mean cost a lot of every lot of it owned, wherever it is (PL-M10c; `plaza.sim.inventory`)."""

    product: str
    lots: int = 0
    quality_bp: int = 0
    ever_sold: bool = False
    cost_cents: int = 0


@dataclass(frozen=True, slots=True)
class MarketMonth:
    """One market-product's last month (market id, product key)."""

    market_id: int
    product: str
    turn: int
    index: int
    demand_lots: int
    demand_noise_bp: int
    sold_lots: int
    quality_bp: int
    price_cents: int
    revenue_cents: int
    transit_cents: int


@dataclass(frozen=True, slots=True)
class Supply:
    sites: tuple[Site, ...] = ()
    suppliers: tuple[Supplier, ...] = ()
    stock: tuple[Stock, ...] = ()
    markets: tuple[MarketMonth, ...] = ()
    sell_caps: tuple[tuple[str, int], ...] = ()
    next_site_id: int = 1

    def site(self, site_id: int) -> Site | None:
        return next((s for s in self.sites if s.id == site_id), None)

    def supplier(self, supplier_id: int) -> Supplier | None:
        return next((s for s in self.suppliers if s.id == supplier_id), None)

    def stock_of(self, product: str) -> Stock:
        return next((s for s in self.stock if s.product == product), Stock(product))

    def market(self, market_id: int, product: str) -> MarketMonth | None:
        return next(
            (m for m in self.markets if m.market_id == market_id and m.product == product), None
        )

    def sell_cap(self, product: str) -> int | None:
        return next((lots for p, lots in self.sell_caps if p == product), None)

    def sites_at(self, plaza_id: int) -> tuple[Site, ...]:
        return tuple(s for s in self.sites if s.plaza_id == plaza_id)

    def site_of_unit(self, unit_id: int) -> Site | None:
        return next((s for s in self.sites if s.crew_unit_id == unit_id), None)

    def put_site(self, site: Site) -> Supply:
        rest = [s for s in self.sites if s.id != site.id]
        rest.append(site)
        return replace(self, sites=tuple(sorted(rest, key=lambda s: s.id)))

    def drop_site(self, site_id: int) -> Supply:
        return replace(self, sites=tuple(s for s in self.sites if s.id != site_id))

    def put_supplier(self, supplier: Supplier) -> Supply:
        rest = [s for s in self.suppliers if s.id != supplier.id]
        rest.append(supplier)
        return replace(self, suppliers=tuple(sorted(rest, key=lambda s: s.id)))

    def put_stock(self, stock: Stock) -> Supply:
        rest = [s for s in self.stock if s.product != stock.product]
        rest.append(stock)
        return replace(self, stock=tuple(sorted(rest, key=lambda s: s.product)))

    def put_market(self, month: MarketMonth) -> Supply:
        rest = [
            m for m in self.markets if (m.market_id, m.product) != (month.market_id, month.product)
        ]
        rest.append(month)
        return replace(self, markets=tuple(sorted(rest, key=lambda m: (m.market_id, m.product))))

    def with_sell_cap(self, product: str, lots: int | None) -> Supply:
        rest = [(p, n) for p, n in self.sell_caps if p != product]
        if lots is not None:
            rest.append((product, lots))
        return replace(self, sell_caps=tuple(sorted(rest)))

"""Schemas for the v1 world's seed data (PL-M0b; TST ADR-0008, SC-0006's DataRegistry).

Six files in `backend/plaza/data/`: the map (`plazas.yaml`, ADR PL-0004), the products, the
consumer market's demand indexes, the route method categories, the fictional agency (ADR
PL-0006) and the dated policy timeline. Each is one registered section; `check_world` holds
the checks that span files. Every value in the files is tagged S, D or A in a comment (the v1
dossier's tags), and every number is data, not a rule: no system reads these yet.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Sequence
from typing import Final, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

type Zone = Literal["producing_region", "transit_corridor", "consumer_market"]
type PlazaKind = Literal["district", "crossing", "port", "corridor"]
# PL-M14: the countries of the corridors beside Mexico and the US, by ISO 3166 code.
type Country = Literal[
    "MX", "US", "CO", "PE", "BO", "EC", "CR", "GT", "PA", "HN", "JM", "DO", "ES", "BE", "NL", "DE"
]
type ProductKind = Literal["plant_based", "synthetic", "emerging_synthetic"]
type SupplyKind = Literal["produced", "imported"]  # PL-M7c: imported products have no sites
type Carries = Literal["product", "cash"]
type Precision = Literal["day", "month", "year"]
type ShockKind = Literal["policy", "enforcement", "market", "violence", "health"]

MONTHS: Final = 12  # tunable-exempt: the calendar
RATING_MIN: Final = 1  # tunable-exempt: abstract ratings run 1 (lowest) to 5 (highest)
RATING_MAX: Final = 5  # tunable-exempt: see RATING_MIN
INDEX_BASE: Final = 100  # tunable-exempt: an index is 100 in its base year


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


def _unique(label: str, values: Sequence[str | int]) -> None:
    seen: set[str | int] = set()
    for value in values:
        if value in seen:
            raise ValueError(f"duplicate {label} {value!r}")
        seen.add(value)


class Source(_Strict):
    key: str
    title: str
    url: str


# --- plazas.yaml (ADR PL-0004) -----------------------------------------------------------


class ZoneInfo(_Strict):
    id: Zone
    name: str


class Plaza(_Strict):
    id: int = Field(gt=0)
    key: str
    name: str
    state: str  # the Mexican or US state, for display
    country: Country
    zone: Zone
    kind: PlazaKind
    lat: float = Field(ge=-90, le=90)  # drawing position only, city level (PL-0004 section 5)
    lon: float = Field(ge=-180, le=180)
    trade_bp: int = Field(gt=0)  # PL-M3a: local trade against the kind's norm (10,000)


class Edge(_Strict):
    a: str
    b: str


class PlazaMap(_Strict):
    zones: tuple[ZoneInfo, ...]
    plazas: tuple[Plaza, ...]
    edges: tuple[Edge, ...]

    @model_validator(mode="after")
    def _graph(self) -> Self:
        _unique("zone", [z.id for z in self.zones])
        _unique("plaza id", [p.id for p in self.plazas])
        _unique("plaza key", [p.key for p in self.plazas])
        if [p.id for p in self.plazas] != sorted(p.id for p in self.plazas):
            raise ValueError("plazas must be listed in id order")
        zones = {z.id for z in self.zones}
        by_key = {p.key: p for p in self.plazas}
        pairs: set[frozenset[str]] = set()
        for edge in self.edges:
            for end in (edge.a, edge.b):
                if end not in by_key:
                    raise ValueError(f"edge {edge.a}-{edge.b}: unknown plaza {end!r}")
            if edge.a == edge.b:
                raise ValueError(f"edge {edge.a}-{edge.b} joins a plaza to itself")
            pair = frozenset((edge.a, edge.b))
            if pair in pairs:
                raise ValueError(f"duplicate edge {edge.a}-{edge.b}")
            pairs.add(pair)
        for plaza in self.plazas:
            if plaza.zone not in zones:
                raise ValueError(f"plaza {plaza.key}: zone {plaza.zone!r} is not declared")
        neighbours = self.neighbours()
        for plaza in self.plazas:
            if plaza.kind == "crossing":
                countries = {by_key[n].country for n in neighbours[plaza.key]}
                if len(countries) < 2:  # tunable-exempt: a border has two sides
                    raise ValueError(f"crossing {plaza.key} must join plazas of two countries")
        if self.plazas and len(_reachable(self.plazas[0].key, neighbours)) != len(self.plazas):
            raise ValueError("the map is not connected")
        return self

    def neighbours(self) -> dict[str, tuple[str, ...]]:
        """Each plaza's neighbours by key, sorted."""
        found: dict[str, set[str]] = {p.key: set() for p in self.plazas}
        for edge in self.edges:
            found[edge.a].add(edge.b)
            found[edge.b].add(edge.a)
        return {key: tuple(sorted(keys)) for key, keys in found.items()}

    def plaza(self, key: str) -> Plaza | None:
        return next((p for p in self.plazas if p.key == key), None)


def _reachable(start: str, neighbours: dict[str, tuple[str, ...]]) -> set[str]:
    seen = {start}
    queue = deque([start])
    while queue:
        for nxt in neighbours[queue.popleft()]:
            if nxt not in seen:
                seen.add(nxt)
                queue.append(nxt)
    return seen


# --- products.yaml -------------------------------------------------------------------------


class Product(_Strict):
    id: int = Field(gt=0)
    key: str
    name: str
    kind: ProductKind
    unlock_ym: tuple[int, int]  # the first month the product can be traded
    role: str  # spec section 6.1, shown to the player
    # PL-M3b: trade terms, balance-tuned fictions (ADR PL-0008 section 2).
    margin_band: Literal["low", "medium", "high"]  # shown only
    bulk: int = Field(ge=RATING_MIN, le=RATING_MAX)  # scales the placeholder transit cost
    heat: int = Field(ge=RATING_MIN, le=RATING_MAX)  # stored for PL-M5
    requires: tuple[str, ...]  # reagent category keys (reagent_categories.yaml)
    ref_price_cents: int = Field(gt=0)  # a lot's price at the standard quality tier
    quality_preference_bp: dict[str, int]  # by market key: how far quality moves the price
    # PL-M7c: an imported product is bought from off-map producers, never made on the map;
    # `site_kinds` and `zones`, when set, narrow where the product's sites may stand.
    supply: SupplyKind = "produced"
    site_kinds: tuple[str, ...] = ()
    zones: tuple[Zone, ...] = ()
    opioid: bool = False  # PL-M7d: heavy cuts raise the market's harm index from harm.from_ym

    @model_validator(mode="after")
    def _month(self) -> Self:
        if not 1 <= self.unlock_ym[1] <= MONTHS:
            raise ValueError(f"product {self.key}: unlock month must be 1..12")
        if self.supply == "imported" and (self.requires or self.site_kinds or self.zones):
            raise ValueError(f"product {self.key}: an imported product has no supply graph")
        return self

    @property
    def imported(self) -> bool:
        return self.supply == "imported"


class Products(_Strict):
    products: tuple[Product, ...]

    @model_validator(mode="after")
    def _ids(self) -> Self:
        _unique("product id", [p.id for p in self.products])
        _unique("product key", [p.key for p in self.products])
        return self

    def product(self, key: str) -> Product | None:
        return next((p for p in self.products if p.key == key), None)


# --- markets.yaml --------------------------------------------------------------------------


class DemandPoint(_Strict):
    year: int
    index: int = Field(ge=0)  # the market's demand index, base year = 100
    # The national index the market's index departs from, where it differs (imported cannabis).
    national: int | None = Field(default=None, ge=0)
    # RAND's national retail spending, billions of 2018 dollars, where the dossier gives it.
    spend_bn: int | None = Field(default=None, ge=0)


class LaterSaturation(_Strict):
    """PL-M20: a line's saturation from January of `from_year`."""

    from_year: int
    saturation_bp: int = Field(ge=0, le=10_000)


class DemandSeries(_Strict):
    product: str
    base_year: int
    base_lots: int = Field(gt=0)  # PL-M3b: a month's demand in lots at index 100
    saturation_bp: int = Field(ge=0, le=10_000)  # PL-M3b: price fall at the whole of demand
    later_saturation: LaterSaturation | None = None  # PL-M20: replaces it from a year on
    points: tuple[DemandPoint, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def _years(self) -> Self:
        years = [p.year for p in self.points]
        if years != list(range(years[0], years[0] + len(years))):
            raise ValueError(f"demand for {self.product}: years must run without gaps")
        base = next((p for p in self.points if p.year == self.base_year), None)
        if base is None or base.index != INDEX_BASE:
            raise ValueError(f"demand for {self.product}: the base year's index must be 100")
        return self

    def saturation(self, year: int) -> int:
        later = self.later_saturation
        return (
            self.saturation_bp if later is None or year < later.from_year else later.saturation_bp
        )

    def index(self, year: int) -> int | None:
        return next((p.index for p in self.points if p.year == year), None)

    def index_held(self, year: int) -> int | None:
        """The year's index; after the last year, the last year's (PL-M3b, Reece's decision 5:
        held until PL-M13 extends the history); None before the first."""
        if year > self.points[-1].year:
            return self.points[-1].index
        return self.index(year)


class LegalisationWave(_Strict):
    shock: str  # the policy_shocks.yaml entry
    decline_from_year: int  # the first year the imported market feels it
    annual_decline_bp: int = Field(ge=0, le=10_000)  # basis points a year, compounding


class Market(_Strict):
    id: int = Field(gt=0)
    key: str
    name: str
    zone: Zone
    plazas: tuple[str, ...]  # the plazas where the market's demand is met
    national_share_bp: int = Field(gt=0, le=10_000)  # the market's share of national demand
    demand: tuple[DemandSeries, ...]
    legalisation_waves: tuple[LegalisationWave, ...] = ()
    # PL-M14b, set for an export market only (`plaza.sim.abroad_data`): its price for a product
    # against the reference, its quality preferences, and the demand its region's holders meet.
    price_bp: dict[str, int] = Field(default_factory=dict)
    quality_preference_bp: dict[str, int] = Field(default_factory=dict)
    supplied_bp: int = Field(default=0, ge=0, le=10_000)

    @model_validator(mode="after")
    def _series(self) -> Self:
        _unique(f"demand series in {self.key}", [s.product for s in self.demand])
        return self

    def series(self, product: str) -> DemandSeries | None:
        return next((s for s in self.demand if s.product == product), None)


class Markets(_Strict):
    first_year: int
    last_year: int
    markets: tuple[Market, ...]
    sources: tuple[Source, ...]

    @model_validator(mode="after")
    def _span(self) -> Self:
        _unique("market id", [m.id for m in self.markets])
        _unique("market key", [m.key for m in self.markets])
        for market in self.markets:
            for series in market.demand:
                last = series.points[-1].year
                if series.points[0].year < self.first_year or last != self.last_year:
                    raise ValueError(
                        f"demand for {series.product} in {market.key} must end in "
                        f"{self.last_year} and start no earlier than {self.first_year}"
                    )
        return self

    def market(self, key: str) -> Market | None:
        return next((m for m in self.markets if m.key == key), None)


# --- routes.yaml ---------------------------------------------------------------------------

type Rating = int


class RouteMethod(_Strict):
    id: int = Field(gt=0)
    key: str
    name: str
    carries: tuple[Carries, ...] = Field(min_length=1)
    # Abstract ratings, 1 (lowest) to 5 (highest): balance-tuned fictions (PL-0008 section 2).
    capacity: Rating = Field(ge=RATING_MIN, le=RATING_MAX)
    cost: Rating = Field(ge=RATING_MIN, le=RATING_MAX)
    transit_time: Rating = Field(ge=RATING_MIN, le=RATING_MAX)
    heat: Rating = Field(ge=RATING_MIN, le=RATING_MAX)
    seizure_risk: Rating = Field(ge=RATING_MIN, le=RATING_MAX)


class RouteDef(_Strict):
    """A catalogue route (PL-M3c): a path of plaza keys from its head in the producing region
    to a market plaza, along edges (checked across files by `check_consistency`)."""

    id: int = Field(gt=0)
    key: str
    name: str
    method: str
    path: tuple[str, ...] = Field(min_length=2)
    cash: bool = False  # brings dirty cash home along the path reversed
    direct: bool = False  # only the two end plazas count (air)

    @model_validator(mode="after")
    def _shape(self) -> Self:
        _unique(f"plaza on route {self.key}", list(self.path))
        if self.direct and len(self.path) != 2:  # tunable-exempt: a direct route's two ends
            raise ValueError(f"route {self.key}: a direct route lists only its two ends")
        return self


class ImportLane(_Strict):
    """PL-M7c: how an imported product reaches the map. A lane is a method category and the
    port or crossing plazas it delivers to; its ratings are its method's, as a route's are."""

    id: int = Field(gt=0)
    key: str
    name: str
    method: str
    plazas: tuple[str, ...] = Field(min_length=1)


class Routes(_Strict):
    methods: tuple[RouteMethod, ...]
    routes: tuple[RouteDef, ...] = ()  # PL-M3c: the catalogue
    import_lanes: tuple[ImportLane, ...] = ()  # PL-M7c

    @model_validator(mode="after")
    def _ids(self) -> Self:
        _unique("route method id", [m.id for m in self.methods])
        _unique("route method key", [m.key for m in self.methods])
        _unique("route id", [r.id for r in self.routes])
        _unique("route key", [r.key for r in self.routes])
        if [r.id for r in self.routes] != sorted(r.id for r in self.routes):
            raise ValueError("routes must be listed in id order")
        keys = {m.key for m in self.methods}
        for route in self.routes:
            if route.method not in keys:
                raise ValueError(f"route {route.key}: unknown method {route.method!r}")
            method = self.method(route.method)
            assert method is not None
            if route.cash and "cash" not in method.carries:
                raise ValueError(f"route {route.key}: {method.name} does not carry cash")
            if "product" not in method.carries and not route.cash:
                raise ValueError(f"route {route.key}: {method.name} carries only cash")
            if route.direct != (route.method == "air"):
                raise ValueError(f"route {route.key}: only an air route is direct")
        _unique("import lane id", [lane.id for lane in self.import_lanes])
        _unique("import lane key", [lane.key for lane in self.import_lanes])
        route_ids = {r.id for r in self.routes}
        for lane in self.import_lanes:
            if lane.id in route_ids:  # a lane's id names it in seizure odds and dimensions
                raise ValueError(f"import lane {lane.key}: id {lane.id} is a route's")
            method = self.method(lane.method)
            if method is None or "product" not in method.carries:
                raise ValueError(f"import lane {lane.key}: method must carry product")
            _unique(f"plaza in import lane {lane.key}", list(lane.plazas))
        return self

    def lane(self, key: str) -> ImportLane | None:
        return next((lane for lane in self.import_lanes if lane.key == key), None)

    def lane_by_id(self, lane_id: int) -> ImportLane | None:
        return next((lane for lane in self.import_lanes if lane.id == lane_id), None)

    def method(self, key: str) -> RouteMethod | None:
        return next((m for m in self.methods if m.key == key), None)

    def route(self, route_id: int) -> RouteDef | None:
        return next((r for r in self.routes if r.id == route_id), None)


# --- agencies.yaml (ADR PL-0006) -----------------------------------------------------------


class Priority(_Strict):
    """The agency's priority level on one product, 0-10,000 bp. PL-M7c (Reece, 2026-12-09):
    levels are independent per product, not shares of a whole."""

    product: str
    level_bp: int = Field(ge=0, le=10_000)


CAPABILITY_KEYS: Final = (
    "surveillance",
    "informant_programmes",
    "financial_intelligence",
    "interdiction",
)  # PL-M5b (Reece, question 2)
CAPABILITY_MAX: Final = 5  # tunable-exempt: capability levels run 0-5 (question 2)


class Capability(_Strict):
    key: str
    start_level: int = Field(ge=0, le=CAPABILITY_MAX)
    weight_bp: int = Field(ge=0, le=10_000)  # share of the year's research points


class PoliticalCycle(_Strict):
    years: int = Field(gt=0)
    anchor_year: int
    last_year_pressure_bp: int = Field(ge=0, le=10_000)
    first_year_budget_bp: int = Field(ge=0)


class LevelChange(_Strict):
    """A dated change to one product's priority level (PL-M7c): nothing is reallocated."""

    product: str
    by_bp: int = Field(ge=-10_000, le=10_000)

    @model_validator(mode="after")
    def _nonzero(self) -> Self:
        if self.by_bp == 0:
            raise ValueError(f"level change for {self.product}: by_bp must not be 0")
        return self


class ShockResponse(_Strict):
    """The agency's response to one dated shock (PL-M5b sub-task 3)."""

    shock: str
    budget_bp: int = 0  # the budget index moves by this share
    pressure_bp: int = Field(default=0, ge=0, le=10_000)  # pressure added
    points: dict[str, int] = Field(default_factory=dict)  # research points added by capability
    levels: tuple[LevelChange, ...] = ()
    era: Literal["extradition", "designation"] | None = None  # PL-M13: designation


class Agency(_Strict):
    id: int = Field(gt=0)
    key: str
    name: str
    short_name: str
    jurisdiction: str
    country: Country
    fictional: Literal[True]  # PL-0006 section 6: agencies are generated, never real
    budget_index: int = Field(gt=0)  # 2006 = 100
    priorities: tuple[Priority, ...] = Field(min_length=1)
    capabilities: tuple[Capability, ...]
    cycle: PoliticalCycle
    responses: tuple[ShockResponse, ...] = ()

    @model_validator(mode="after")
    def _weights(self) -> Self:
        _unique(f"priority in {self.key}", [p.product for p in self.priorities])
        if tuple(c.key for c in self.capabilities) != CAPABILITY_KEYS:
            raise ValueError(f"agency {self.key}: capabilities must be {list(CAPABILITY_KEYS)}")
        if sum(c.weight_bp for c in self.capabilities) != 10_000:  # tunable-exempt: a whole
            raise ValueError(f"agency {self.key}: capability weights must sum to 10,000 bp")
        _unique(f"response in {self.key}", [r.shock for r in self.responses])
        for r in self.responses:
            for cap in r.points:
                if cap not in CAPABILITY_KEYS:
                    raise ValueError(f"agency {self.key}: unknown capability {cap!r}")
        return self

    def capability(self, key: str) -> Capability:
        return next(c for c in self.capabilities if c.key == key)

    def response(self, shock_id: str) -> ShockResponse | None:
        return next((r for r in self.responses if r.shock == shock_id), None)


class Agencies(_Strict):
    agencies: tuple[Agency, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def _ids(self) -> Self:
        _unique("agency id", [a.id for a in self.agencies])
        _unique("agency key", [a.key for a in self.agencies])
        return self


# --- policy_shocks.yaml --------------------------------------------------------------------


class Verification(_Strict):
    checked: str  # ISO date of the check
    # PL-M13: `dossier_checked`, a source this session could not re-open; the dossier's check stands
    result: Literal["confirmed", "partly", "not_in_source", "dossier_checked"]
    note: str


class PolicyShock(_Strict):
    id: str
    ym: tuple[int, int]  # the month the game dates it to
    precision: Precision  # how exact the source is; "year" means the month is assumed
    kind: ShockKind
    title: str
    effect: str  # the dossier's game effect, as text; no system reads it yet
    source: str
    verification: Verification
    figures: dict[int, int] | None = None  # a yearly series the entry reports
    dossier: str | None = None  # PL-M13: the dossier v2 section the entry comes from
    in_force_ym: tuple[int, int] | None = None  # PL-M13: a later date in force, where given

    @model_validator(mode="after")
    def _month(self) -> Self:
        if not 1 <= self.ym[1] <= MONTHS:
            raise ValueError(f"shock {self.id}: month must be 1..12")
        if self.in_force_ym is not None and (
            not 1 <= self.in_force_ym[1] <= MONTHS or self.in_force_ym < self.ym
        ):
            raise ValueError(f"shock {self.id}: in_force_ym must be a month on or after ym")
        return self


class PolicyShocks(_Strict):
    shocks: tuple[PolicyShock, ...]
    sources: tuple[Source, ...]

    @model_validator(mode="after")
    def _refs(self) -> Self:
        _unique("shock id", [s.id for s in self.shocks])
        _unique("source key", [s.key for s in self.sources])
        keys = {s.key for s in self.sources}
        for shock in self.shocks:
            if shock.source not in keys:
                raise ValueError(f"shock {shock.id}: source {shock.source!r} is not declared")
        if [s.ym for s in self.shocks] != sorted(s.ym for s in self.shocks):
            raise ValueError("shocks must be listed in date order")
        return self

    def shock(self, shock_id: str) -> PolicyShock | None:
        return next((s for s in self.shocks if s.id == shock_id), None)


WORLD_SECTIONS: Final = (
    ("plazas", PlazaMap),
    ("products", Products),
    ("markets", Markets),
    ("routes", Routes),
    ("agencies", Agencies),
    ("policy_shocks", PolicyShocks),
)


def check_world(
    plazas: PlazaMap,
    products: Products,
    markets: Markets,
    agencies: Agencies,
    shocks: PolicyShocks,
) -> None:
    """The checks that span files; raises ValueError on the first failure."""
    for market in markets.markets:
        for key in market.plazas:
            plaza = plazas.plaza(key)
            if plaza is None:
                raise ValueError(f"market {market.key}: unknown plaza {key!r}")
            if plaza.zone != market.zone:
                raise ValueError(f"market {market.key}: plaza {key} is not in {market.zone}")
        for series in market.demand:
            product = products.product(series.product)
            if product is None:
                raise ValueError(f"market {market.key}: unknown product {series.product!r}")
            if series.points[0].year > product.unlock_ym[0]:
                raise ValueError(f"demand for {product.key} starts after the product unlocks")
        for wave in market.legalisation_waves:
            if shocks.shock(wave.shock) is None:
                raise ValueError(f"market {market.key}: unknown shock {wave.shock!r}")
    for agency in agencies.agencies:
        for priority in agency.priorities:
            if products.product(priority.product) is None:
                raise ValueError(f"agency {agency.key}: unknown product {priority.product!r}")
        for response in agency.responses:
            if shocks.shock(response.shock) is None:
                raise ValueError(f"agency {agency.key}: unknown shock {response.shock!r}")
            for change in response.levels:
                if products.product(change.product) is None:
                    raise ValueError(f"agency {agency.key}: unknown product {change.product!r}")

"""The supply API (PL-M3b sub-task 9): the supply chain (the requires-graph), sites, markets,
Explain for a site's output and quality and a product's margin, the supply actions' request
bodies, and the inbox lines supply writes.

Responses are built only from `plaza.sim.supply_views` (SC-0008): a supplier's reliability is
hidden and appears in no response.
"""

from __future__ import annotations

from typing import Any, Final, Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field
from simcore.kernel.calendar import format_turn

from plaza import loader
from plaza.config import get_settings
from plaza.db import saves
from plaza.sim import supply_actions as acts
from plaza.sim.abroad import kpi_suffix
from plaza.sim.precursors.explain import explain_era
from plaza.sim.precursors.views import NodeEra, RaceView
from plaza.sim.supply_views import (
    FamilyNode,
    SiteView,
    SupplierView,
    SupplyExplain,
    explain_margin,
    explain_output,
    explain_quality,
    markets_view,
    one_site,
    sites_view,
    supply_chain_view,
)

HISTORY_MONTHS: Final = 12  # tunable-exempt: the Markets screen's history window, in months

# The inbox lines supply writes, in Plaza's words.
TEMPLATES: Final[dict[str, str]] = {
    "site_opened": "Site {site} is open ({tier}).",
    "site_upgraded": "Site {site} now runs at {tier}.",
    "site_closed": "Site {site} is closed and written off.",
    "supplier_short": "{supplier} delivered {delivered} of the {ordered} units ordered.",
    "site_undermanned": "Site {site} has under half the crew it needs.",
    "control_landed": "A control on {node} is in force: it costs more, arrives less surely and is easier to trace.",  # noqa: E501  PL-M12
    "supplier_left": "{supplier} no longer supplies {node}.",
    "site_supplier_moved": "Site {site} now buys its precursor from {supplier}.",
    "first_through": 'Your organisation is first through to "{family}".',
    "first_sale": "The first {product} has been sold.",
}

type Unit = Literal["bp", "cents", "lots", "count"]


# --- the supply chain ----------------------------------------------------------------------


class SupplierOut(BaseModel):
    id: int
    name: str
    node_kind: str
    node: str
    source_region: str
    price_bp: int
    trading: bool
    months_ordered: int
    units_ordered: int
    units_delivered: int
    delivered_bp: int | None
    last_ordered: int
    last_delivered: int
    left: bool  # PL-M12: stopped trading when a control landed


class ControlOut(BaseModel):
    """PL-M12: one announced control on a precursor and what it adds."""

    title: str
    kind: Literal["shown", "listing", "tightening"]
    announced_label: str
    lands_label: str
    in_force: bool
    generated: bool
    cost_bp: int
    risk_bp: int
    tracking: int


class NodeEraOut(BaseModel):
    era: Literal["unlisted", "listed", "tightened"]
    named: bool
    base_cost_cents: int
    base_risk_bp: int
    base_tracking: int
    controls: list[ControlOut]


class FirstOut(BaseModel):
    name: str
    you: bool
    date_label: str


class RaceRowOut(BaseModel):
    family: str
    name: str
    node: str | None
    state: Literal["open", "researching", "can_start", "not_yet"]
    reason: str
    opens_label: str
    first: FirstOut | None
    lead_months: int


class RaceOut(BaseModel):
    product: str
    name: str
    rows: list[RaceRowOut]


class ProductNodeOut(BaseModel):
    key: str
    name: str
    kind: str
    traded: bool
    unlock_label: str
    margin_band: str
    bulk: int
    heat: int
    requires: list[str]
    supply: str  # PL-M7c: produced, or imported (its producers: GET .../imports)


class FamilyNodeOut(BaseModel):
    key: str
    name: str
    product: str
    era: str
    open: bool
    available_label: str
    accepts: list[str]
    cost_bp: int
    quality_ceiling_bp: int
    heat: int


class SupplyNodeOut(BaseModel):
    key: str
    name: str
    node_kind: Literal["precursor", "category", "plant_input"]  # PL-M7c: plant inputs
    control_list: str | None
    source_region: str
    cost_cents: int
    scheduling_risk_bp: int
    tracking: int
    substitutes: list[str]
    available_label: str
    suppliers: list[SupplierOut]
    era: NodeEraOut | None  # PL-M12: a precursor's era


class GraphEdgeOut(BaseModel):
    source: str
    target: str
    kind: Literal["requires", "accepts"]


class SupplyChainOut(BaseModel):
    products: list[ProductNodeOut]
    families: list[FamilyNodeOut]
    nodes: list[SupplyNodeOut]
    edges: list[GraphEdgeOut]
    race: list[RaceOut]  # PL-M12: the substitution race, by product


# --- sites -----------------------------------------------------------------------------------


class SiteInputOut(BaseModel):
    slot: str
    label: str
    accepts: list[str]
    supplier_id: int | None
    supplier_name: str | None
    unit_cost_cents: int | None
    agreed_bp: int = 0  # PL-M15: the cut agreed at a sit-down, already in the cost


class SiteOut(BaseModel):
    id: int
    plaza_id: int
    plaza_name: str
    kind: str
    tier: str
    tier_name: str
    product: str
    product_name: str
    family: str
    family_name: str
    crew_unit_id: int | None  # a unit, 0 for the root, or None
    crew_label: str | None
    crew_members: int
    crew_weight: float
    crew_needed: float
    plan_pct: int
    capacity_lots: int
    quality_ceiling_bp: int
    footprint: int
    detectability: int
    running_cents: int
    book_value_cents: int
    opened_label: str
    inputs: list[SiteInputOut]
    next_tier: str | None
    next_tier_cost_cents: int | None
    families: list[str]
    produced: bool
    wanted_lots: int
    supplied_bp: int
    output_lots: int
    quality_bp: int
    quality_tier: str
    supply_cents: int


class SiteKindOut(BaseModel):
    key: str
    products: list[str]
    tiers: list[str]


class TierOut(BaseModel):
    key: str
    name: str
    capacity_lots: int
    quality_ceiling_bp: int
    setup_cents: int
    running_cents: int
    crew_needed: float


class SitesOut(BaseModel):
    sites: list[SiteOut]
    kinds: list[SiteKindOut]
    tiers: list[TierOut]
    families: list[FamilyNodeOut]
    held_plaza_ids: list[int]
    home_plaza_id: int


# --- markets ---------------------------------------------------------------------------------


class MarketMonthOut(BaseModel):
    turn: int
    date_label: str
    lots_sold: int
    sales_cents: int
    price_cents: int


class MarketProductOut(BaseModel):
    product: str
    product_name: str
    traded: bool
    index: int | None
    demand_lots: int
    sold_lots: int
    share_bp: int
    price_cents: int
    revenue_cents: int
    transit_cents: int
    quality_bp: int
    quality_tier: str
    quality_preference_bp: int
    stock_lots: int
    stock_quality_bp: int
    sell_cap: int | None
    history: list[MarketMonthOut]  # the last months, oldest first
    rivals_share_bp: int = 0  # PL-M7a: rivals' share of lots sold, in 5% steps


class MarketOut(BaseModel):
    id: int
    key: str
    name: str
    products: list[MarketProductOut]


class SupplyExplainLineOut(BaseModel):
    label: str
    value: int
    unit: Unit


class SupplyExplainOut(BaseModel):
    subject: str
    kind: Literal["output", "quality", "margin", "cost", "risk", "tracking", "lead"]
    total: int
    unit: Unit
    how: Literal["multiply", "add", "subtract"]
    lines: list[SupplyExplainLineOut]
    notes: list[SupplyExplainLineOut]


# --- actions (one body per kind) -----------------------------------------------------------


class OpenSiteIn(BaseModel):
    kind: Literal["open_site"]
    plaza_id: int
    site_kind: str
    tier: str
    product: str
    family: str


class UpgradeSiteIn(BaseModel):
    kind: Literal["upgrade_site"]
    site_id: int
    tier: str


class CloseSiteIn(BaseModel):
    kind: Literal["close_site"]
    site_id: int


class AssignSiteCrewIn(BaseModel):
    kind: Literal["assign_site_crew"]
    site_id: int
    unit_id: int | None  # a unit, 0 for the root, or None to leave the site unworked


class SiteSupplierIn(BaseModel):
    slot: str
    supplier_id: int


class SetSitePlanIn(BaseModel):
    kind: Literal["set_site_plan"]
    site_id: int
    plan_pct: int
    family: str | None = None
    suppliers: list[SiteSupplierIn] = Field(default_factory=list)


class SetSellCapIn(BaseModel):
    kind: Literal["set_sell_cap"]
    product: str
    lots: int | None
    market: str | None = None  # PL-M14b: an export market's key; none is the home market


class SetCutIn(BaseModel):  # PL-M7d
    kind: Literal["set_cut"]
    market: str
    product: str
    level: Literal["none", "light", "standard", "heavy"]


SUPPLY_BODIES: Final = (
    OpenSiteIn,
    UpgradeSiteIn,
    CloseSiteIn,
    AssignSiteCrewIn,
    SetSitePlanIn,
    SetSellCapIn,
    SetCutIn,  # PL-M7d
)


def to_action(body: Any) -> acts.SupplyAction:
    if isinstance(body, SetSitePlanIn):
        return acts.SetSitePlan(
            site_id=body.site_id,
            plan_pct=body.plan_pct,
            family=body.family,
            suppliers=tuple((s.slot, s.supplier_id) for s in body.suppliers),
        )
    fields = body.model_dump(exclude={"kind"})
    match body.kind:
        case "open_site":
            return acts.OpenSite(**fields)
        case "upgrade_site":
            return acts.UpgradeSite(**fields)
        case "close_site":
            return acts.CloseSite(**fields)
        case "assign_site_crew":
            return acts.AssignSiteCrew(**fields)
        case "set_cut":  # PL-M7d
            return acts.SetCut(**fields)
        case _:
            return acts.SetSellCap(**fields)


# --- converters ------------------------------------------------------------------------------


def _supplier(v: SupplierView) -> SupplierOut:
    return SupplierOut(
        id=v.id,
        name=v.name,
        node_kind=v.node_kind,
        node=v.node,
        source_region=v.source_region,
        price_bp=v.price_bp,
        trading=v.trading,
        months_ordered=v.months_ordered,
        units_ordered=v.units_ordered,
        units_delivered=v.units_delivered,
        delivered_bp=v.delivered_bp,
        last_ordered=v.last_ordered,
        last_delivered=v.last_delivered,
        left=v.left,
    )


def _era(v: NodeEra) -> NodeEraOut:
    return NodeEraOut(
        era=v.era,
        named=v.named,
        base_cost_cents=v.base_cost_cents,
        base_risk_bp=v.base_risk_bp,
        base_tracking=v.base_tracking,
        controls=[
            ControlOut(
                title=c.title,
                kind=c.kind,
                announced_label=c.announced_label,
                lands_label=c.lands_label,
                in_force=c.in_force,
                generated=c.generated,
                cost_bp=c.cost_bp,
                risk_bp=c.risk_bp,
                tracking=c.tracking,
            )
            for c in v.controls
        ],
    )


def _race(v: RaceView) -> RaceOut:
    return RaceOut(
        product=v.product,
        name=v.name,
        rows=[
            RaceRowOut(
                family=r.family,
                name=r.name,
                node=r.node,
                state=r.state,
                reason=r.reason,
                opens_label=r.opens_label,
                first=(
                    None
                    if r.first is None
                    else FirstOut(name=r.first.name, you=r.first.you, date_label=r.first.date_label)
                ),
                lead_months=r.lead_months,
            )
            for r in v.rows
        ],
    )


def _family(f: FamilyNode) -> FamilyNodeOut:
    return FamilyNodeOut(
        key=f.key,
        name=f.name,
        product=f.product,
        era=f.era,
        open=f.open,
        available_label=f.available_label,
        accepts=list(f.accepts),
        cost_bp=f.cost_bp,
        quality_ceiling_bp=f.quality_ceiling_bp,
        heat=f.heat,
    )


def _site(v: SiteView) -> SiteOut:
    return SiteOut(
        id=v.id,
        plaza_id=v.plaza_id,
        plaza_name=v.plaza_name,
        kind=v.kind,
        tier=v.tier,
        tier_name=v.tier_name,
        product=v.product,
        product_name=v.product_name,
        family=v.family,
        family_name=v.family_name,
        crew_unit_id=v.crew_unit_id,
        crew_label=v.crew_label,
        crew_members=v.crew_members,
        crew_weight=v.crew_weight,
        crew_needed=v.crew_needed,
        plan_pct=v.plan_pct,
        capacity_lots=v.capacity_lots,
        quality_ceiling_bp=v.quality_ceiling_bp,
        footprint=v.footprint,
        detectability=v.detectability,
        running_cents=v.running_cents,
        book_value_cents=v.book_value_cents,
        opened_label=v.opened_label,
        inputs=[
            SiteInputOut(
                slot=i.slot,
                label=i.label,
                accepts=list(i.accepts),
                supplier_id=i.supplier_id,
                supplier_name=i.supplier_name,
                unit_cost_cents=i.unit_cost_cents,
                agreed_bp=i.agreed_bp,
            )
            for i in v.inputs
        ],
        next_tier=v.next_tier,
        next_tier_cost_cents=v.next_tier_cost_cents,
        families=list(v.families),
        produced=v.produced,
        wanted_lots=v.wanted_lots,
        supplied_bp=v.supplied_bp,
        output_lots=v.output_lots,
        quality_bp=v.quality_bp,
        quality_tier=v.quality_tier,
        supply_cents=v.supply_cents,
    )


def _explain(v: SupplyExplain) -> SupplyExplainOut:
    return SupplyExplainOut(
        subject=v.subject,
        kind=v.kind,
        total=v.total,
        unit=v.unit,
        how=v.how,
        lines=[SupplyExplainLineOut(label=x.label, value=x.value, unit=x.unit) for x in v.lines],
        notes=[SupplyExplainLineOut(label=x.label, value=x.value, unit=x.unit) for x in v.notes],
    )


def _int(value: object) -> int:
    return value if isinstance(value, int) else 0


def register(errors: dict[int | str, dict[str, Any]]) -> APIRouter:
    router = APIRouter()

    def _read(slug: str) -> Any:
        path = saves.open_save(get_settings().resolved_save_dir(), slug)
        state, _ = saves.read_state(path)
        return path, state, loader.data_for(state)

    @router.get(
        "/api/saves/{slug}/supply-chain",
        response_model=SupplyChainOut,
        responses=errors,
        operation_id="getSupplyChain",
    )
    def get_supply_chain(slug: str) -> SupplyChainOut:
        """The supply chain as data: products, process families, precursors and reagent
        categories, linked by `requires` and `accepts`, with each node's suppliers."""
        _, state, data = _read(slug)
        v = supply_chain_view(state, data)
        return SupplyChainOut(
            products=[
                ProductNodeOut(
                    key=p.key,
                    name=p.name,
                    kind=p.kind,
                    traded=p.traded,
                    unlock_label=p.unlock_label,
                    margin_band=p.margin_band,
                    bulk=p.bulk,
                    heat=p.heat,
                    requires=list(p.requires),
                    supply=p.supply,
                )
                for p in v.products
            ],
            families=[_family(f) for f in v.families],
            nodes=[
                SupplyNodeOut(
                    key=n.key,
                    name=n.name,
                    node_kind=n.node_kind,
                    control_list=n.control_list,
                    source_region=n.source_region,
                    cost_cents=n.cost_cents,
                    scheduling_risk_bp=n.scheduling_risk_bp,
                    tracking=n.tracking,
                    substitutes=list(n.substitutes),
                    available_label=n.available_label,
                    suppliers=[_supplier(s) for s in n.suppliers],
                    era=None if n.era is None else _era(n.era),
                )
                for n in v.nodes
            ],
            edges=[GraphEdgeOut(source=e.source, target=e.target, kind=e.kind) for e in v.edges],
            race=[_race(r) for r in v.race],
        )

    @router.get(
        "/api/saves/{slug}/supply-chain/{node}/explain",
        response_model=list[SupplyExplainOut],
        responses=errors,
        operation_id="explainPrecursor",
    )
    def explain_precursor(slug: str, node: str) -> list[SupplyExplainOut]:
        """PL-M12: explain a precursor's cost, scheduling risk and tracking (the base, each
        control in force, the cap), or a substitution family's lead."""
        _, state, data = _read(slug)
        return [_explain(x) for x in explain_era(state, data, node)]

    @router.get(
        "/api/saves/{slug}/sites",
        response_model=SitesOut,
        responses=errors,
        operation_id="getSites",
    )
    def get_sites(slug: str) -> SitesOut:
        """The organisation's sites, and what may be opened."""
        _, state, data = _read(slug)
        v = sites_view(state, data)
        return SitesOut(
            sites=[_site(s) for s in v.sites],
            kinds=[
                SiteKindOut(key=k.key, products=list(k.products), tiers=list(k.tiers))
                for k in v.kinds
            ],
            tiers=[
                TierOut(
                    key=t.key,
                    name=t.name,
                    capacity_lots=t.capacity_lots,
                    quality_ceiling_bp=t.quality_ceiling_bp,
                    setup_cents=t.setup_cents,
                    running_cents=t.running_cents,
                    crew_needed=t.crew_needed,
                )
                for t in v.tiers
            ],
            families=[_family(f) for f in v.families],
            held_plaza_ids=list(v.held_plaza_ids),
            home_plaza_id=v.home_plaza_id,
        )

    @router.get(
        "/api/saves/{slug}/sites/{site_id}",
        response_model=SiteOut,
        responses=errors,
        operation_id="getSite",
    )
    def get_site(slug: str, site_id: int) -> SiteOut:
        """One site."""
        _, state, data = _read(slug)
        return _site(one_site(state, data, site_id))

    @router.get(
        "/api/saves/{slug}/sites/{site_id}/explain/{what}",
        response_model=SupplyExplainOut,
        responses=errors,
        operation_id="explainSite",
    )
    def explain_site(
        slug: str, site_id: int, what: Literal["output", "quality"]
    ) -> SupplyExplainOut:
        """Explain a site's last month: its output or its quality."""
        _, state, data = _read(slug)
        fn = explain_output if what == "output" else explain_quality
        return _explain(fn(state, data, site_id))

    @router.get(
        "/api/saves/{slug}/markets",
        response_model=list[MarketOut],
        responses=errors,
        operation_id="getMarkets",
    )
    def get_markets(slug: str) -> list[MarketOut]:
        """Each market's products: last month's demand, sales, price and quality, the stock
        on hand, the sell cap, and the last twelve months' sales."""
        path, state, data = _read(slug)
        history = saves.snapshots(path)[-HISTORY_MONTHS:]
        start = state.meta.start_ym
        out = []
        for m in markets_view(state, data):
            tag = kpi_suffix(data, m.id)  # PL-M14b
            products = []
            for p in m.products:
                months = [
                    MarketMonthOut(
                        turn=turn,
                        date_label=format_turn(turn, start),
                        lots_sold=_int(k.get(f"lots_sold.{p.product}{tag}")),
                        sales_cents=_int(k.get(f"sales_cents.{p.product}{tag}")),
                        price_cents=_int(k.get(f"price_cents.{p.product}{tag}")),
                    )
                    for turn, k in history
                    if f"price_cents.{p.product}{tag}" in k
                ]
                products.append(
                    MarketProductOut(
                        product=p.product,
                        product_name=p.product_name,
                        traded=p.traded,
                        index=p.index,
                        demand_lots=p.demand_lots,
                        sold_lots=p.sold_lots,
                        share_bp=p.share_bp,
                        price_cents=p.price_cents,
                        revenue_cents=p.revenue_cents,
                        transit_cents=p.transit_cents,
                        quality_bp=p.quality_bp,
                        quality_tier=p.quality_tier,
                        quality_preference_bp=p.quality_preference_bp,
                        stock_lots=p.stock_lots,
                        stock_quality_bp=p.stock_quality_bp,
                        sell_cap=p.sell_cap,
                        history=months,
                        rivals_share_bp=p.rivals_share_bp,
                    )
                )
            out.append(MarketOut(id=m.id, key=m.key, name=m.name, products=products))
        return out

    @router.get(
        "/api/saves/{slug}/markets/{market}/products/{product}/explain/margin",
        response_model=SupplyExplainOut,
        responses=errors,
        operation_id="explainMargin",
    )
    def explain_product_margin(slug: str, market: str, product: str) -> SupplyExplainOut:
        """Explain last month's margin a lot for a product in a market."""
        _, state, data = _read(slug)
        return _explain(explain_margin(state, data, market, product))

    return router

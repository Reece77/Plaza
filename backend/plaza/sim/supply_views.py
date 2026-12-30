"""What the player sees of products and supply (PL-M3b; spec 6-7, 17; SC-0008).

Sites, stock and markets are the player's own and are shown exactly. A supplier is shown by
its name, node, region, price factor and its delivery record; its reliability is a hidden
value and no view carries it (each supplier view is declared with `@view(source=Supplier)`).

Explain is built from the numbers the production and sales phases record, and every term is a
displayed value (capacity, plan, the crew's role weights, the coordination factor as shown,
lots delivered, quality, prices), so it reveals nothing hidden. Values are basis points,
cents or lots.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Final, Literal

from simcore.kernel.calendar import format_turn
from simcore.kernel.hidden import view
from simcore.state import CoreState

from plaza.sim.abroad import market_price_bp, sell_cap, walk_bp
from plaza.sim.abroad_data import HOME_MARKET
from plaza.sim.books_state import Books, UnpaidKind
from plaza.sim.custody import LEADER_IN_CUSTODY, custody_note_bp
from plaza.sim.data_models import GameData
from plaza.sim.errors import SiteNotFoundError, SupplyRuleError
from plaza.sim.logistics_state import Logistics
from plaza.sim.precursors.month import has_left
from plaza.sim.precursors.race import lead_bp
from plaza.sim.precursors.timeline import era_now, shown_name
from plaza.sim.precursors.views import NodeEra, RaceView, month_label, node_era, race_view
from plaza.sim.quality_state import MarketQuality, SaleMonth
from plaza.sim.research.modifiers import player_factor_bp, research_parts, scale
from plaza.sim.research.projects import family_open
from plaza.sim.rivals_market import rivals_sold, shown_share_bp
from plaza.sim.sitdowns.effects import supplier_term
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.structure import active_units, org_view
from plaza.sim.supply import (
    CREW_HUNDREDTHS,
    PCT,
    available,
    crew_by_site,
    demand_series,
    family_of,
    input_slots,
    order_units,
    price_terms,
    product_of,
    quality_ceiling_bp,
    quality_preference,
    tier_of,
    unit_cost_cents,
    unlocked,
    ym,
)
from plaza.sim.supply_crews import site_of_members
from plaza.sim.supply_data import BP, product_site_kinds
from plaza.sim.supply_state import PRECURSOR_SLOT, ROOT_CREW, Site, Supplier, Supply
from plaza.sim.territory import plaza_by_id
from plaza.sim.territory_state import Territory
from plaza.sim.world_data import Market

type Unit = Literal["bp", "cents", "lots", "count"]
ROOT_LABEL: Final = "The root (members in no unit)"


# --- the supply chain ----------------------------------------------------------------------


@view(source=Supplier)
@dataclass(frozen=True, slots=True)
class SupplierView:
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
    delivered_bp: int | None  # share of everything ordered that arrived; None before any order
    last_ordered: int
    last_delivered: int
    left: bool  # PL-M12: stopped trading when a control landed


@dataclass(frozen=True, slots=True)
class ProductNode:
    key: str
    name: str
    kind: str
    traded: bool
    unlock_label: str
    margin_band: str
    bulk: int
    heat: int
    requires: tuple[str, ...]
    supply: str = "produced"  # PL-M7c: produced, or imported (bought from producers)


@dataclass(frozen=True, slots=True)
class FamilyNode:
    key: str
    name: str
    product: str
    era: str
    open: bool
    available_label: str
    accepts: tuple[str, ...]
    cost_bp: int
    quality_ceiling_bp: int
    heat: int


@dataclass(frozen=True, slots=True)
class SupplyNode:
    """A precursor (named as its control list names it) or a reagent category."""

    key: str
    name: str
    node_kind: Literal["precursor", "category", "plant_input"]  # PL-M7c: plant inputs
    control_list: str | None
    source_region: str
    cost_cents: int
    scheduling_risk_bp: int
    tracking: int
    substitutes: tuple[str, ...]
    available_label: str
    suppliers: tuple[SupplierView, ...]
    era: NodeEra | None = None  # PL-M12: a precursor's era; None for the rest


@dataclass(frozen=True, slots=True)
class GraphEdge:
    """`requires` (product to reagent category, family to product) or `accepts` (family to
    precursor). Never "how"."""

    source: str
    target: str
    kind: Literal["requires", "accepts"]


@dataclass(frozen=True, slots=True)
class SupplyChainView:
    products: tuple[ProductNode, ...]
    families: tuple[FamilyNode, ...]
    nodes: tuple[SupplyNode, ...]
    edges: tuple[GraphEdge, ...]
    race: tuple[RaceView, ...] = ()  # PL-M12


def _label(year_month: tuple[int, int]) -> str:
    months = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
    return f"{months[year_month[1] - 1]} {year_month[0]}"


def supplier_view(s: Supplier, turn: int) -> SupplierView:
    return SupplierView(
        id=s.id,
        name=s.name,
        node_kind=s.node_kind,
        node=s.node,
        source_region=s.source_region,
        price_bp=s.price_bp,
        trading=available(s, turn),
        months_ordered=s.months_ordered,
        units_ordered=s.units_ordered,
        units_delivered=s.units_delivered,
        delivered_bp=(s.units_delivered * BP // s.units_ordered) if s.units_ordered else None,
        last_ordered=s.last_ordered,
        last_delivered=s.last_delivered,
        left=has_left(s),
    )


def supply_chain_view(state: CoreState, data: GameData) -> SupplyChainView:
    """The graph. PL-M12: a substitution family and its precursors appear once a control has
    prompted the family, under the names `shown_name` allows."""
    now = ym(state)
    eras = era_now(state, data)

    def opens_label(family: str, dated: tuple[int, int] | None) -> str:
        window = eras.line.windows.get(family)
        opens = dated if window is None else window.opens
        assert opens is not None, family
        return month_label(opens)

    def from_label(node: str, dated: tuple[int, int] | None) -> str:
        window = eras.line.window_of.get(node)
        start = dated if window is None else window.research_from
        assert start is not None, node
        return month_label(start)

    supply = state.sub(Supply)

    def suppliers_of(key: str) -> tuple[SupplierView, ...]:
        return tuple(supplier_view(s, state.turn) for s in supply.suppliers if s.node == key)

    products = tuple(
        ProductNode(
            key=p.key,
            name=p.name,
            kind=p.kind,
            traded=unlocked(p, now),
            unlock_label=_label(p.unlock_ym),
            margin_band=p.margin_band,
            bulk=p.bulk,
            heat=p.heat,
            requires=p.requires,
            supply=p.supply,
        )
        for p in sorted(data.products.products, key=lambda p: p.id)
    )
    families = tuple(
        FamilyNode(
            key=f.key,
            name=f.name,
            product=f.product,
            era=f.era,
            open=family_open(state, data, f.key),  # PL-M11
            available_label=opens_label(f.key, f.available_from),
            accepts=f.accepts,
            cost_bp=f.cost_bp,
            quality_ceiling_bp=f.quality_ceiling_bp,
            heat=f.heat,
        )
        for f in sorted(data.process_families.families, key=lambda f: f.id)
        if eras.line.announced(f.key, now)
    )
    nodes = [
        SupplyNode(
            key=p.key,
            name=shown_name(data, eras.line, p.key, now),
            node_kind=p.kind,
            control_list=p.control_list if (era := node_era(eras, p.key)).named else None,
            source_region=p.source_region,
            cost_cents=(terms := eras.terms(p.key)).cost_cents,
            scheduling_risk_bp=terms.risk_bp,
            tracking=terms.tracking,
            substitutes=p.substitutes,
            available_label=from_label(p.key, p.available_from),
            suppliers=suppliers_of(p.key),
            era=era if p.kind == "precursor" else None,
        )
        for p in sorted(data.precursors.precursors, key=lambda p: p.id)
        if eras.line.in_trade(p.key, now)
    ]
    nodes += [
        SupplyNode(
            key=c.key,
            name=c.name,
            node_kind="category",
            control_list=None,
            source_region=c.source_region,
            cost_cents=c.cost_cents,
            scheduling_risk_bp=0,
            tracking=c.tracking,
            substitutes=(),
            available_label=_label(state.meta.start_ym),
            suppliers=suppliers_of(c.key),
        )
        for c in sorted(data.reagent_categories.categories, key=lambda c: c.id)
    ]
    edges = [GraphEdge(p.key, r, "requires") for p in products for r in p.requires]
    edges += [GraphEdge(f.key, f.product, "requires") for f in families]
    edges += [GraphEdge(f.key, a, "accepts") for f in families for a in f.accepts]
    return SupplyChainView(
        products, families, tuple(nodes), tuple(edges), race_view(state, data, eras)
    )


# --- sites -----------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class SiteInputView:
    slot: str
    label: str
    accepts: tuple[str, ...]  # node keys the slot takes
    supplier_id: int | None
    supplier_name: str | None
    unit_cost_cents: int | None
    agreed_bp: int = 0  # PL-M15: the cut agreed at a sit-down, already in the cost


@dataclass(frozen=True, slots=True)
class SiteView:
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
    crew_unit_id: int | None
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
    inputs: tuple[SiteInputView, ...]
    next_tier: str | None
    next_tier_cost_cents: int | None
    families: tuple[str, ...]  # the product's open families
    produced: bool  # a month has been recorded
    wanted_lots: int
    supplied_bp: int
    output_lots: int
    quality_bp: int
    quality_tier: str
    supply_cents: int


@dataclass(frozen=True, slots=True)
class SiteKindOption:
    key: str
    products: tuple[str, ...]  # product keys it can make now
    tiers: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class TierOption:
    key: str
    name: str
    capacity_lots: int
    quality_ceiling_bp: int
    setup_cents: int
    running_cents: int
    crew_needed: float


@dataclass(frozen=True, slots=True)
class SitesView:
    sites: tuple[SiteView, ...]
    kinds: tuple[SiteKindOption, ...]
    tiers: tuple[TierOption, ...]
    families: tuple[FamilyNode, ...]  # open now
    held_plaza_ids: tuple[int, ...]
    home_plaza_id: int


def _unit_names(state: CoreState) -> dict[int, str]:
    return {u.id: u.name for u in active_units(state)}


def site_view(state: CoreState, data: GameData, site: Site) -> SiteView:
    supply = state.sub(Supply)
    tier = tier_of(data, site.tier)
    family = family_of(data, site.family)
    product = product_of(data, site.product)
    plaza = plaza_by_id(data, site.plaza_id)
    crews = crew_by_site(state, data, org_view(state))
    weight, members = crews.get(site.id, (0.0, 0))
    names = _unit_names(state)
    crew_label = (
        None
        if site.crew_unit_id is None
        else ROOT_LABEL
        if site.crew_unit_id == ROOT_CREW
        else names.get(site.crew_unit_id, f"Unit {site.crew_unit_id}")
    )
    inputs = []
    for slot in input_slots(data, site.product, site.family):
        accepts = family.accepts if slot == PRECURSOR_SLOT else (slot,)
        sid = site.supplier_for(slot)
        supplier = None if sid is None else supply.supplier(sid)
        term = None if supplier is None else supplier_term(state, supplier.id)  # PL-M15
        cat = data.reagent_categories.by_key(slot)
        inputs.append(
            SiteInputView(
                slot=slot,
                label="Precursor" if slot == PRECURSOR_SLOT else (cat.name if cat else slot),
                accepts=accepts,
                supplier_id=sid,
                supplier_name=None if supplier is None else supplier.name,
                unit_cost_cents=(
                    None
                    if supplier is None
                    else unit_cost_cents(
                        data, supplier, site.family, now=era_now(state, data), agreed=term
                    )
                ),
                agreed_bp=0 if term is None else term.value,
            )
        )
    tiers = data.balance.supply.site_kinds[site.kind].tiers  # type: ignore[index]
    here = tiers.index(site.tier)
    nxt = tiers[here + 1] if here + 1 < len(tiers) else None
    return SiteView(
        id=site.id,
        plaza_id=site.plaza_id,
        plaza_name=plaza.name if plaza else str(site.plaza_id),
        kind=site.kind,
        tier=site.tier,
        tier_name=tier.name,
        product=site.product,
        product_name=product.name,
        family=site.family,
        family_name=family.name,
        crew_unit_id=site.crew_unit_id,
        crew_label=crew_label,
        crew_members=members,
        crew_weight=round(weight, 2),
        crew_needed=tier.crew_needed,
        plan_pct=site.plan_pct,
        capacity_lots=tier.capacity_lots,
        quality_ceiling_bp=quality_ceiling_bp(data, site),
        footprint=tier.footprint,
        detectability=tier.detectability,
        running_cents=tier.running_cents,
        book_value_cents=site.book_value_cents,
        opened_label=format_turn(site.opened_turn, state.meta.start_ym),
        inputs=tuple(inputs),
        next_tier=nxt,
        next_tier_cost_cents=(
            None if nxt is None else tier_of(data, nxt).setup_cents - tier.setup_cents
        ),
        families=tuple(
            f.key
            for f in data.process_families.of_product(site.product)
            if family_open(state, data, f.key)  # PL-M11
        ),
        produced=site.last_turn >= 0,
        wanted_lots=site.last_wanted_lots,
        supplied_bp=site.last_supplied_bp,
        output_lots=site.last_output_lots,
        quality_bp=site.last_quality_bp,
        quality_tier=data.balance.supply.tier_of(site.last_quality_bp).label,
        supply_cents=site.last_supply_cents,
    )


def sites_view(state: CoreState, data: GameData) -> SitesView:
    sb = data.balance.supply
    now = ym(state)
    terr = state.sub(Territory)
    kinds = tuple(
        SiteKindOption(
            key=key,
            products=tuple(
                p.key
                for p in sorted(data.products.products, key=lambda p: p.id)
                # PL-M7c: by the product's own site kinds (none for an imported product)
                if key in product_site_kinds(p, sb.site_kinds) and unlocked(p, now)
            ),
            tiers=kind.tiers,
        )
        for key, kind in sb.site_kinds.items()
    )
    tiers = tuple(
        TierOption(
            key=t.key,
            name=t.name,
            capacity_lots=t.capacity_lots,
            quality_ceiling_bp=t.quality_ceiling_bp,
            setup_cents=t.setup_cents,
            running_cents=t.running_cents,
            crew_needed=t.crew_needed,
        )
        for t in data.equipment_tiers.tiers
    )
    chain = supply_chain_view(state, data)
    return SitesView(
        sites=tuple(site_view(state, data, s) for s in state.sub(Supply).sites),
        kinds=kinds,
        tiers=tiers,
        families=tuple(f for f in chain.families if f.open),
        held_plaza_ids=terr.held_ids(),
        home_plaza_id=terr.home_plaza_id,
    )


def one_site(state: CoreState, data: GameData, site_id: int) -> SiteView:
    site = state.sub(Supply).site(site_id)
    if site is None:
        raise SiteNotFoundError(f"no site {site_id}")
    return site_view(state, data, site)


# --- markets ---------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class MarketProductView:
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
    rivals_share_bp: int = 0  # PL-M7a: rivals' share of lots sold, in 5% steps


@dataclass(frozen=True, slots=True)
class MarketView:
    id: int
    key: str
    name: str
    products: tuple[MarketProductView, ...]


def markets_view(state: CoreState, data: GameData) -> tuple[MarketView, ...]:
    supply = state.sub(Supply)
    now = ym(state)
    out = []
    for market in sorted(data.markets.markets, key=lambda m: m.id):
        rows = []
        for product in sorted(data.products.products, key=lambda p: p.id):
            if demand_series(market, product.key) is None:
                continue
            month = supply.market(market.id, product.key)
            stock = state.sub(Logistics).stock_at(market.id, product.key)  # PL-M3c: arrived
            sold = month.sold_lots if month else 0
            demand = month.demand_lots if month else 0
            quality = month.quality_bp if month else 0
            rows.append(
                MarketProductView(
                    product=product.key,
                    product_name=product.name,
                    traded=unlocked(product, now),
                    index=month.index if month else None,
                    demand_lots=demand,
                    sold_lots=sold,
                    share_bp=sold * BP // demand if demand else 0,
                    price_cents=month.price_cents if month else 0,
                    revenue_cents=month.revenue_cents if month else 0,
                    transit_cents=month.transit_cents if month else 0,
                    quality_bp=quality,
                    quality_tier=data.balance.supply.tier_of(quality).label,
                    quality_preference_bp=quality_preference(product, market),
                    stock_lots=stock.lots,
                    stock_quality_bp=stock.quality_bp,
                    sell_cap=sell_cap(state, market.id, product.key),
                    rivals_share_bp=shown_share_bp(
                        theirs := rivals_sold(state, data, market.id, product.key) if month else 0,
                        sold + theirs,
                    ),
                )
            )
        out.append(MarketView(market.id, market.key, market.name, tuple(rows)))
    return tuple(out)


# --- Explain ---------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class SupplyExplainLine:
    label: str
    value: int
    unit: Unit


@dataclass(frozen=True, slots=True)
class SupplyExplain:
    """`how` says how `lines` give `total`: `multiply` (output: the first four lines' product
    is what the site set out to make, in whole lots; each later factor then applies in turn,
    rounding down, and the result is held within capacity), `add` (they sum to it) or
    `subtract` (the first line less the others). `notes` are shown beside them."""

    subject: str
    kind: Literal["output", "quality", "margin", "cost", "risk", "tracking", "lead"]
    total: int
    unit: Unit
    how: Literal["multiply", "add", "subtract"]
    lines: tuple[SupplyExplainLine, ...]
    notes: tuple[SupplyExplainLine, ...]


def _site(state: CoreState, site_id: int) -> Site:
    site = state.sub(Supply).site(site_id)
    if site is None:
        raise SiteNotFoundError(f"no site {site_id}")
    if site.last_turn < 0:
        raise SupplyRuleError("the site has not worked a month yet: nothing to explain")
    return site


def _unpaid_notes(state: CoreState, site: Site) -> tuple[SupplyExplainLine, ...]:
    """PL-M10c: what the site could not pay last month (not owed)."""
    books = state.sub(Books)
    out = []
    kinds: tuple[tuple[UnpaidKind, str], ...] = (
        ("site_running", "Running cost not paid: dirty cash ran out, the site stood idle"),
        ("site_supply", "Supply not bought: dirty cash ran out"),
    )
    for kind, label in kinds:
        short = books.unpaid_of(kind, site.id, site.last_turn)
        if short:
            out.append(SupplyExplainLine(label, short, "cents"))
    return tuple(out)


def _custody_notes(state: CoreState, data: GameData, site: Site) -> tuple[SupplyExplainLine, ...]:
    """PL-M10c: the leader in custody works this site at custody's share."""
    bp = custody_note_bp(state, data, site_of_members(state, org_view(state)), site.id)
    return (SupplyExplainLine(f"Crew includes {LEADER_IN_CUSTODY}, counted at", bp, "bp"),) * (
        bp > 0
    )


def explain_output(state: CoreState, data: GameData, site_id: int) -> SupplyExplain:
    """Last month's output: capacity x plan x crew x coordination (what the site set out to
    make), x the share of its inputs delivered, x local conditions; held within capacity."""
    site = _site(state, site_id)
    tier = tier_of(data, site.tier)
    made_in = replace(state, turn=max(site.last_turn, 0))  # the month the lots were made
    lead = lead_bp(made_in, data, PLAYER_ORG_ID, site.family)  # PL-M12
    lines = (
        SupplyExplainLine("Capacity", tier.capacity_lots, "lots"),
        SupplyExplainLine("Plan", site.plan_pct * BP // PCT, "bp"),
        SupplyExplainLine(
            f"Crew: weight {site.last_crew_weight_c / CREW_HUNDREDTHS:.2f} of "
            f"{tier.crew_needed:.2f} needed",
            site.last_crew_bp,
            "bp",
        ),
        SupplyExplainLine("Coordination", site.last_coordination_bp, "bp"),
        SupplyExplainLine("Inputs delivered (the scarcest)", site.last_supplied_bp, "bp"),
        SupplyExplainLine("Local conditions", BP + site.last_output_noise_bp, "bp"),
        *(  # PL-M11: research's output factor, shown only once it counts
            (SupplyExplainLine("Research", r_output, "bp"),)
            if (r_output := player_factor_bp(state, data, "site.output")) != BP
            else ()
        ),
        *(  # PL-M12: first through the site's substitution family
            (SupplyExplainLine("First through", lead, "bp"),) if lead != BP else ()
        ),
    )
    supply = state.sub(Supply)
    ordered = order_units(tier, site.last_wanted_lots)
    inputs = []
    for slot in input_slots(data, site.product, site.family):
        sid = site.supplier_for(slot)
        supplier = None if sid is None else supply.supplier(sid)
        cat = data.reagent_categories.by_key(slot)
        label = "Precursor" if slot == PRECURSOR_SLOT else (cat.name if cat else slot)
        if supplier is None:
            inputs.append(SupplyExplainLine(f"{label}: no supplier", 0, "count"))
        else:
            inputs.append(
                SupplyExplainLine(
                    f"{label} from {supplier.name}: units delivered of {supplier.last_ordered}"
                    " ordered (all its sites)",
                    supplier.last_delivered,
                    "count",
                )
            )
            if (term := supplier_term(state, supplier.id)) is not None:  # PL-M15
                inputs.append(
                    SupplyExplainLine(
                        f"Agreed with {supplier.name}: off the price (in it)", term.value, "bp"
                    )
                )
    notes = (
        SupplyExplainLine("Set out to make", site.last_wanted_lots, "lots"),
        SupplyExplainLine("Units of each input ordered", ordered, "count"),
        *inputs,
        SupplyExplainLine("Held within capacity", scale(tier.capacity_lots, lead), "lots"),
        SupplyExplainLine("Supply bought", site.last_supply_cents, "cents"),
        SupplyExplainLine("Running cost", site.last_running_cents, "cents"),
        *_unpaid_notes(state, site),  # PL-M10c
        *_custody_notes(state, data, site),  # PL-M10c
        *(  # PL-M11
            SupplyExplainLine(label, bp, "bp")
            for label, bp in research_parts(state, data, "site.output")
        ),
    )
    return SupplyExplain(
        f"site {site.id}", "output", site.last_output_lots, "lots", "multiply", lines, notes
    )


def explain_quality(state: CoreState, data: GameData, site_id: int) -> SupplyExplain:
    """Last month's quality: the lower ceiling x (the base share + the crew's share x the
    crew), plus local conditions; held within 0 and the ceiling."""
    site = _site(state, site_id)
    sb = data.balance.supply
    tier = tier_of(data, site.tier)
    family = family_of(data, site.family)
    ceiling = quality_ceiling_bp(data, site, player_factor_bp(state, data, "site.quality_ceiling"))
    reach = sb.quality_base_bp + sb.quality_crew_bp * site.last_crew_bp // BP
    target = ceiling * reach // BP
    raw = target + site.last_quality_noise_bp
    lines = [
        SupplyExplainLine(f"Ceiling x reach ({reach * 100 // BP}%)", target, "bp"),
        SupplyExplainLine("Local conditions", site.last_quality_noise_bp, "bp"),
    ]
    if raw != site.last_quality_bp:
        lines.append(SupplyExplainLine("Held within the ceiling", site.last_quality_bp - raw, "bp"))
    notes = (
        SupplyExplainLine(f"Equipment ceiling ({tier.name})", tier.quality_ceiling_bp, "bp"),
        SupplyExplainLine(f"Family ceiling ({family.name})", family.quality_ceiling_bp, "bp"),
        *(  # PL-M11: research raises the lower ceiling (never above 100%)
            SupplyExplainLine(label, bp, "bp")
            for label, bp in research_parts(state, data, "site.quality_ceiling")
        ),
        SupplyExplainLine("Reach with no crew", sb.quality_base_bp, "bp"),
        SupplyExplainLine("Reach added by a full crew", sb.quality_crew_bp, "bp"),
        SupplyExplainLine("Crew", site.last_crew_bp, "bp"),
        SupplyExplainLine(
            f"Quality tier: {sb.tier_of(site.last_quality_bp).label}",
            sb.tier_index(site.last_quality_bp),
            "count",
        ),
    )
    return SupplyExplain(
        f"site {site.id}", "quality", site.last_quality_bp, "bp", "add", tuple(lines), notes
    )


def explain_margin(
    state: CoreState, data: GameData, market_key: str, product_key: str
) -> SupplyExplain:
    """Last month's margin a lot: the price a lot (reference x quality factor x what the
    player's share leaves) less supply, running cost and the month's haul and tolls a lot
    shipped (PL-M3c). Supply and running cost a lot are the month's at every site making the
    product over the lots they made."""
    market = data.markets.market(market_key)
    product = data.products.product(product_key)
    if market is None or product is None:
        raise SupplyRuleError("no such market or product")
    month = state.sub(Supply).market(market.id, product.key)
    if month is None:
        raise SupplyRuleError(f"{product.name} has not been traded here yet")
    theirs = rivals_sold(state, data, market.id, product.key)  # PL-M7a: saturation reads all
    total = month.sold_lots + theirs
    level = market_price_bp(state, market, product.key)  # PL-M14b
    terms = price_terms(
        data,
        product,
        market,
        month.quality_bp,
        total,
        month.demand_lots,
        level,
        year=ym(state, month.turn)[0],
    )
    sites = [
        s for s in state.sub(Supply).sites if s.product == product.key and s.last_turn == month.turn
    ]
    made = sum(s.last_output_lots for s in sites)
    supply_per = sum(s.last_supply_cents for s in sites) // made if made else 0
    running_per = sum(s.last_running_cents for s in sites) // made if made else 0
    shipped, carried = state.sub(Logistics).month.shipped(product.key)
    transit_per = carried // shipped if shipped else 0  # PL-M3c: this month's haul and tolls
    sale = state.sub(MarketQuality).sale(market.id, product.key)  # PL-M7d: cut, reputation
    factor = sale.price_factor_bp if sale is not None and sale.turn == month.turn else BP
    price = terms.price_cents * factor // BP
    margin = price - supply_per - running_per - transit_per
    lines = (
        SupplyExplainLine("Price a lot", price, "cents"),
        SupplyExplainLine("Supply a lot", supply_per, "cents"),
        SupplyExplainLine("Running cost a lot", running_per, "cents"),
        SupplyExplainLine("Haul and tolls a lot shipped", transit_per, "cents"),
    )
    notes = (
        SupplyExplainLine("Reference price", product.ref_price_cents, "cents"),
        *_level_notes(state, data, market, product.key),  # PL-M14b
        SupplyExplainLine(f"Quality factor ({terms.tier_key})", terms.quality_factor_bp, "bp"),
        SupplyExplainLine("Left after the market's supply", terms.saturation_bp, "bp"),
        SupplyExplainLine("Reputation price factor", factor, "bp"),  # PL-M7d
        *_cut_notes(sale if sale is not None and sale.turn == month.turn else None),  # PL-M7d
        SupplyExplainLine("Lots sold", month.sold_lots, "lots"),
        SupplyExplainLine(  # PL-M7a: rivals' lots stay hidden; their share in 5% steps
            "Rivals' supply (share of lots sold)", shown_share_bp(theirs, total), "bp"
        ),
        SupplyExplainLine("Demand", month.demand_lots, "lots"),
        SupplyExplainLine("Lots made", made, "lots"),
    )
    return SupplyExplain(
        f"{product.name} in {market.name}", "margin", margin, "cents", "subtract", lines, notes
    )


def _level_notes(
    state: CoreState, data: GameData, market: Market, product: str
) -> tuple[SupplyExplainLine, ...]:
    """PL-M14b: an export market's price level, and every market's price walk from 2026."""
    out = []
    if market.id != HOME_MARKET:
        level = market.price_bp.get(product, BP)
        out.append(SupplyExplainLine("Price level in this market", level, "bp"))
    if ym(state)[0] >= data.balance.abroad.price_walk.from_year:
        walk = walk_bp(state, market.id, product)
        out.append(SupplyExplainLine("Market price this month (against the norm)", walk, "bp"))
    return tuple(out)


def _cut_notes(sale: SaleMonth | None) -> tuple[SupplyExplainLine, ...]:
    """PL-M7d: the cut's outcomes in the month (lots from stock, extra lots sold, the quality
    delivered against the quality sold). No mixture is described: these are game numbers."""
    if sale is None:
        return ()
    return (
        SupplyExplainLine("Lots taken from stock", sale.stock_used_lots, "lots"),
        SupplyExplainLine(
            "Extra lots sold from the cut", sale.sold_lots - sale.stock_used_lots, "lots"
        ),
        SupplyExplainLine("Quality delivered", sale.quality_in_bp, "bp"),
        SupplyExplainLine("Quality sold", sale.quality_sold_bp, "bp"),
    )

"""Products and supply (PL-M3b; spec 6-7; ADR PL-0008): sites, suppliers, production and sales.

**Sites.** A site sits in a held plaza and has a kind, an equipment tier, a product, a process
family, a crew (a unit, the root, or none), a planned share of capacity and a supplier for each
input. Its inputs are the family's accepted precursor (when it accepts any) and each reagent
category the product requires; nothing ties an input to an amount of output (ADR PL-0008).

**Who works a site.** A member works the site of the first unit in their unit chain that is
assigned to a plaza, if that unit crews a site; a member with no assigned unit above them works
the root's site, if the root crews one (Reece's decision 3). A unit crewing a site is assigned
to the site's plaza, so the same members count for presence there (PL-M3a).

**The production phase** (slot `operations`): each site in id order weighs its crew by role
(Reece's decision 2), orders each input from its supplier in proportion to what it plans to
make, takes what the suppliers deliver, and makes lots at a quality. Every available supplier
draws its month's delivery on row 31 `supplier`, key (supplier_id,), whether or not anything
was ordered, so the draws never depend on play; each site draws its output and quality noise
on row 21 `production`, key (site_id,). The organisation's coordination factor (ADR PL-0013,
the `coordination_bp` KPI as shown) multiplies onto what a site plans to make.

**The markets and sales phase** (slot `costs`): each market's demand for each unlocked product
draws its noise on row 20 `market`, key (market_id, product_id), every month from the product's
unlock; the lots that have reached the market (PL-M3c's market stock) sell up to demand and
the sell cap, at a price that falls with the player's share and rises with quality. Sales post
to the dirty cash away from home (PL-M3c), supply and running costs to the dirty book.

Suppliers are generated at New game (Reece's decision 7) on the same row 31 call site, at the
turn before the first month, so their draws never meet a month's delivery draws.

Every Explain term is built from displayed values: role weights, headcount, money, lots and
quality as shown. A supplier's reliability is hidden (SC-0008) and appears nowhere.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace
from typing import Final

import numpy as np
from simcore.interfaces import KpiValue
from simcore.kernel.calendar import turn_to_ym, ym_to_turn
from simcore.kernel.ledger import LedgerEntry, LedgerLine
from simcore.kernel.log import LogItem
from simcore.kernel.rng import RngFactory
from simcore.org.rules import OrgView
from simcore.state import CoreState

from plaza.sim import quality as mq
from plaza.sim import world
from plaza.sim.abroad import (
    BACKGROUND,
    background_offer,
    kpi_suffix,
    market_price_bp,
    sell_cap,
    walk_prices,
)
from plaza.sim.abroad_data import HOME_MARKET
from plaza.sim.abroad_state import Abroad
from plaza.sim.agency_state import Enforcement
from plaza.sim.books import DIRTY, DIRTY_CASH
from plaza.sim.books_state import Unpaid
from plaza.sim.custody import leader_share
from plaza.sim.data_models import GameData
from plaza.sim.imports_state import Imports
from plaza.sim.inventory import add_cost
from plaza.sim.logistics_state import Logistics
from plaza.sim.members import Members
from plaza.sim.org_views import shown_bp
from plaza.sim.precursors.month import joining, land_controls
from plaza.sim.precursors.race import lead_bp
from plaza.sim.precursors.timeline import EraNow, era_now
from plaza.sim.research.modifiers import player_factor_bp, scale
from plaza.sim.research.state import Research
from plaza.sim.rivals_market import first_market, offers, record_sales
from plaza.sim.sitdowns.effects import cut, supplier_term
from plaza.sim.sitdowns.state import Term
from plaza.sim.state import PLAYER_ORG_ID, Organisation
from plaza.sim.structure import active_units, coordination_bp, overhead_bp
from plaza.sim.supply_crews import site_of_members
from plaza.sim.supply_data import BP, EquipmentTier, ProcessFamily
from plaza.sim.supply_state import (
    PRECURSOR_SLOT,
    ROOT_CREW,
    MarketMonth,
    Site,
    Supplier,
    Supply,
)
from plaza.sim.territory_state import Territory
from plaza.sim.unpaid import record_unpaid
from plaza.sim.world_data import DemandSeries, Market, Product

SALES: Final = "D4000_sales"
SUPPLY_COST: Final = "D5100_supply"
CASH_AWAY: Final = "D1050_cash_away"  # PL-M3c: sales are paid in the market
SITES: Final = "D1200_sites"
SITE_RUNNING: Final = "D5800_site_running"
SITE_WRITEOFFS: Final = "D5850_site_writeoffs"
SITE_DIM: Final = "site"
PRODUCT_DIM: Final = "product"
MARKET_DIM: Final = "market"
NODE_DIM: Final = "node"
PCT: Final = 100  # tunable-exempt: a plan is a whole percent
INDEX_BASE: Final = 100  # tunable-exempt: an index is 100 in its base year
CREW_HUNDREDTHS: Final = 100  # tunable-exempt: crew weight is stored in hundredths
ROSTER_KEY: Final = 0  # tunable-exempt: the supplier key whose draws set the roster's counts


# --- lookups ------------------------------------------------------------------------------


def ym(state: CoreState, turn: int | None = None) -> tuple[int, int]:
    return turn_to_ym(state.turn if turn is None else turn, state.meta.start_ym)


def product_of(data: GameData, key: str) -> Product:
    product = data.products.product(key)
    assert product is not None, key
    return product


def family_of(data: GameData, key: str) -> ProcessFamily:
    family = data.process_families.by_key(key)
    assert family is not None, key
    return family


def tier_of(data: GameData, key: str) -> EquipmentTier:
    tier = data.equipment_tiers.by_key(key)
    assert tier is not None, key
    return tier


def unlocked(product: Product, month: tuple[int, int]) -> bool:
    return month >= product.unlock_ym


def demand_series(market: Market, product: str) -> DemandSeries | None:
    return market.series(product)


def input_slots(data: GameData, product: str, family: str) -> tuple[str, ...]:
    """A site's input slots: the family's precursor (when it accepts any), then each reagent
    category the product requires, in the product's order."""
    fam = family_of(data, family)
    head = (PRECURSOR_SLOT,) if fam.accepts else ()
    return (*head, *product_of(data, product).requires)


def slot_accepts(data: GameData, family: str, slot: str) -> tuple[str, ...]:
    """The supply nodes a slot accepts: the family's precursors, or the category itself."""
    return family_of(data, family).accepts if slot == PRECURSOR_SLOT else (slot,)


def node_cost_cents(data: GameData, supplier: Supplier, now: EraNow | None = None) -> int:
    """The node's cost: from PL-M12 a precursor's in the month `now` (None: its constant)."""
    if supplier.node_kind == "precursor":
        if now is not None:
            return now.terms(supplier.node).cost_cents
        node = data.precursors.by_key(supplier.node)
        assert node is not None
        return node.cost_cents
    cat = data.reagent_categories.by_key(supplier.node)
    assert cat is not None
    return cat.cost_cents


def unit_cost_cents(
    data: GameData,
    supplier: Supplier,
    family: str,
    research_bp: int = BP,
    now: EraNow | None = None,
    agreed: Term | None = None,
) -> int:
    """One supply unit's price: the node's cost (PL-M12: in the month `now`) x the supplier's
    factor x the family's; from PL-M11 x research's `supply.cost` factor (untouched at
    10,000); from PL-M15 less the cut a sit-down agreed (`agreed`)."""
    price = (
        node_cost_cents(data, supplier, now) * supplier.price_bp * family_of(data, family).cost_bp
    ) // (BP * BP)
    return cut(scale(price, research_bp), agreed)


def scheduling_risk_bp(data: GameData, supplier: Supplier, now: EraNow | None = None) -> int:
    if supplier.node_kind != "precursor":
        return 0
    if now is not None:  # PL-M12
        return now.terms(supplier.node).risk_bp
    node = data.precursors.by_key(supplier.node)
    assert node is not None
    return node.scheduling_risk_bp


def available(supplier: Supplier, turn: int) -> bool:
    return supplier.available_turn <= turn


# --- suppliers ----------------------------------------------------------------------------


def _supplier_draws(rng: RngFactory, turn: int, supplier_id: int) -> np.random.Generator:
    """Row 31 `supplier`, key (supplier_id,): the one call site for generation and delivery."""
    return rng.stream(turn, "supplier", supplier_id)


def _uniform_int(gen: np.random.Generator, lo: int, hi: int) -> int:
    return lo + int(gen.integers(0, hi - lo + 1))


def generate_suppliers(
    rng: RngFactory, data: GameData, start: tuple[int, int], eras: bool = False
) -> tuple[Supplier, ...]:
    """The suppliers of every supply node (Reece's decision 7), drawn at the turn before the
    first month: the roster (key 0) draws each node's count, in node order (precursors by id,
    then reagent categories by id); each supplier (key its id) draws its price factor, its
    hidden reliability and its name. `eras` adds the substitution families' precursors
    (PL-M12), whose month is set as they join."""
    terms = data.balance.supply.suppliers
    gen_turn = -1  # the month before turn 0: the breakaway's contacts
    roster = _supplier_draws(rng, gen_turn, ROSTER_KEY)
    by_id = sorted(data.precursors.precursors, key=lambda p: p.id)
    era = {n.node for n in data.precursor_eras.nodes}  # PL-M12
    nodes: list[tuple[str, str, str, tuple[int, int] | None, tuple[int, int]]] = [
        ("precursor", p.key, p.source_region, p.available_from, terms.per_precursor)
        for p in by_id
        if p.kind == "precursor" and p.key not in era
    ]
    nodes += [
        ("category", c.key, c.source_region, start, terms.per_category)
        for c in sorted(data.reagent_categories.categories, key=lambda c: c.id)
    ]
    # PL-M7c: plant inputs come after every earlier node, so no earlier supplier's id or draws
    # move (their suppliers are precursor-kind nodes to the rest of the engine)
    nodes += [
        ("precursor", p.key, p.source_region, p.available_from, terms.per_precursor)
        for p in by_id
        if p.kind == "plant_input"
    ]
    # PL-M12: the substitution families' precursors come last, for the same reason; they join
    # a game when their family can first be researched (`ensure_suppliers`), so New game leaves
    # them out
    if eras:
        nodes += [
            ("precursor", p.key, p.source_region, None, terms.per_precursor)
            for p in by_id
            if p.key in era
        ]
    out: list[Supplier] = []
    names: set[str] = set()
    for node_kind, key, region, ym_from, count_range in nodes:
        count = _uniform_int(roster, *count_range)
        for _ in range(count):
            sid = len(out) + 1
            gen = _supplier_draws(rng, gen_turn, sid)
            price = _uniform_int(gen, *terms.price_bp)
            reliability = _uniform_int(gen, *terms.reliability_bp)
            first = terms.name_first[int(gen.integers(0, len(terms.name_first)))]
            second = terms.name_second[int(gen.integers(0, len(terms.name_second)))]
            name = f"{first} {second}"
            n = 2
            while name in names:
                name = f"{first} {second} {n}"
                n += 1
            names.add(name)
            out.append(
                Supplier(
                    id=sid,
                    name=name,
                    node_kind="precursor" if node_kind == "precursor" else "category",
                    node=key,
                    source_region=region,
                    price_bp=price,
                    reliability_bp=reliability,
                    available_turn=(
                        0 if ym_from is None else max(0, ym_to_turn(ym_from[0], ym_from[1], start))
                    ),
                )
            )
    return tuple(out)


def default_suppliers(
    data: GameData, supply: Supply, product: str, family: str, turn: int
) -> tuple[tuple[str, int], ...]:
    """The lowest-id available supplier for each input slot (no draw)."""
    out: list[tuple[str, int]] = []
    for slot in input_slots(data, product, family):
        nodes = slot_accepts(data, family, slot)
        found = next(
            (s for s in supply.suppliers if s.node in nodes and available(s, turn)),
            None,
        )
        if found is not None:
            out.append((slot, found.id))
    return tuple(sorted(out))


def ensure_suppliers(state: CoreState, rng: RngFactory, data: GameData) -> CoreState:
    """A save brought forward by migration 0006 has a site and no suppliers: generate them as
    New game does (the same draws, at the turn before the first month) and give each site
    with none its default suppliers. Nothing changes once suppliers exist."""
    supply = state.sub(Supply)
    if supply.suppliers:
        # PL-M7c: a save from before a node was added gains that node's suppliers, which New
        # game's generation lists after every earlier one (the same ids and draws). PL-M12: a
        # substitution family's precursors gain theirs the month it can first be researched
        have = {s.node for s in supply.suppliers}
        missing = joining(state, data, have)
        if not missing:
            return state
        taken = {s.id for s in supply.suppliers}
        extra = [
            s if missing[s.node] is None else replace(s, available_turn=state.turn)
            for s in generate_suppliers(rng, data, state.meta.start_ym, eras=True)
            if s.node in missing and s.id not in taken
        ]
        everyone = sorted((*supply.suppliers, *extra), key=lambda s: s.id)
        return state.with_sub(replace(supply, suppliers=tuple(everyone)))
    supply = replace(supply, suppliers=generate_suppliers(rng, data, state.meta.start_ym))
    for site in supply.sites:
        if not site.suppliers:
            chosen = default_suppliers(data, supply, site.product, site.family, state.turn)
            supply = supply.put_site(replace(site, suppliers=chosen))
    return state.with_sub(supply)


# --- New game -----------------------------------------------------------------------------


def start_supply(state: CoreState, rng: RngFactory, data: GameData) -> Supply:
    """The suppliers, and the starting site in the home plaza worked by the root (Reece's
    decision 3), at the background's tier when it has one. The site costs nothing: it is part
    of the breakaway."""
    sb = data.balance.supply
    start = sb.start_site
    suppliers = generate_suppliers(rng, data, state.meta.start_ym)
    supply = Supply(suppliers=suppliers)
    background = state.sub(Organisation).background
    tier = start.background_tier.get(background, start.tier)
    site = Site(
        id=1,
        plaza_id=state.sub(Territory).home_plaza_id,
        kind=start.kind,
        tier=tier,
        product=start.product,
        family=start.family,
        crew_unit_id=ROOT_CREW,
        plan_pct=PCT,
        suppliers=default_suppliers(data, supply, start.product, start.family, state.turn),
        opened_turn=state.turn,
        book_value_cents=0,
    )
    return replace(supply, sites=(site,), next_site_id=2)


# --- who works where ----------------------------------------------------------------------


def crew_by_site(state: CoreState, data: GameData, view: OrgView) -> dict[int, tuple[float, int]]:
    """(weighted crew, headcount) working each site."""
    members = state.sub(Members)
    rw = data.balance.supply.role_weight
    leader, share = leader_share(state, data)  # PL-M10c
    researching = state.sub(Research).researchers()  # PL-M11: researchers crew nothing
    out: dict[int, tuple[float, int]] = {}
    for pid, site_id in site_of_members(state, view).items():
        person = members.person(pid)
        if person is None or pid in researching:
            continue
        weight, count = out.get(site_id, (0.0, 0))
        own = rw.of(person.role) * (share if pid == leader else 1.0)  # PL-M10c: custody
        out[site_id] = (weight + own, count + 1)
    return out


def tidy_sites(state: CoreState) -> CoreState:
    """Clear a crew that can no longer work its site: a unit no longer active or assigned
    elsewhere, or the root when the site is not in the home plaza. Nothing draws."""
    supply = state.sub(Supply)
    terr = state.sub(Territory)
    active = {u.id for u in active_units(state)}
    changed = supply
    for site in supply.sites:
        crew = site.crew_unit_id
        if crew is None:
            continue
        if crew == ROOT_CREW:
            ok = site.plaza_id == terr.home_plaza_id
        else:
            ok = crew in active and terr.plaza_of_unit(crew) == site.plaza_id
        if not ok:
            changed = changed.put_site(replace(site, crew_unit_id=None))
    return state if changed is supply else state.with_sub(changed)


# --- the production month -----------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Delivery:
    """A supplier's month: whether it delivers in full, else the share it delivers."""

    full: bool
    share_bp: int


@dataclass(frozen=True, slots=True)
class SupplyMonth:
    state: CoreState
    entries: tuple[LedgerEntry, ...]
    log: tuple[LogItem, ...]


def delivery_chance_bp(data: GameData, supplier: Supplier, now: EraNow | None = None) -> int:
    """Hidden (it carries the reliability): the chance an order is delivered in full."""
    cut = scheduling_risk_bp(data, supplier, now) * data.balance.supply.scheduling_weight_bp // BP
    return supplier.reliability_bp * (BP - cut) // BP


def supplier_month(
    rng: RngFactory, data: GameData, supply: Supply, turn: int, now: EraNow | None = None
) -> dict[int, Delivery]:
    """Every available supplier's month, in id order: a uniform against its full-delivery
    chance, then a uniform for the share delivered otherwise (both drawn always)."""
    lo, hi = data.balance.supply.suppliers.partial_bp
    out: dict[int, Delivery] = {}
    for supplier in supply.suppliers:
        if not available(supplier, turn):
            continue
        gen = _supplier_draws(rng, turn, supplier.id)
        u = float(gen.random())
        share = lo + round(float(gen.random()) * (hi - lo))
        out[supplier.id] = Delivery(u * BP < delivery_chance_bp(data, supplier, now), share)
    return out


def chosen_suppliers(
    data: GameData, supply: Supply, site: Site, deliveries: Mapping[int, Delivery]
) -> tuple[Supplier, ...] | None:
    """The site's supplier for each input slot, in slot order; None when any slot has no
    supplier, one that does not supply what the slot accepts, or one not yet trading: then
    the site orders nothing and makes nothing."""
    out: list[Supplier] = []
    for slot in input_slots(data, site.product, site.family):
        sid = site.supplier_for(slot)
        supplier = None if sid is None else supply.supplier(sid)
        if (
            supplier is None
            or supplier.node not in slot_accepts(data, site.family, slot)
            or supplier.id not in deliveries
        ):
            return None
        out.append(supplier)
    return tuple(out)


def crew_factor_bp(weight: float, tier: EquipmentTier) -> int:
    return min(BP, int(weight * BP / tier.crew_needed))


def wanted_lots(tier: EquipmentTier, plan_pct: int, crew_bp: int, coord_bp: int) -> int:
    """What the site sets out to make: capacity x plan x crew x coordination, whole lots."""
    return tier.capacity_lots * plan_pct * crew_bp * coord_bp // (PCT * BP * BP)


def order_units(tier: EquipmentTier, wanted: int) -> int:
    """Supply units of each input ordered: the tier's count scaled by the share of capacity
    the site sets out to make (rounded up)."""
    return -(-tier.supply_count * wanted // tier.capacity_lots)


def quality_target_bp(data: GameData, site: Site, crew_bp: int, research_bp: int = BP) -> int:
    sb = data.balance.supply
    ceiling = quality_ceiling_bp(data, site, research_bp)
    return ceiling * (sb.quality_base_bp + sb.quality_crew_bp * crew_bp // BP) // BP


def quality_ceiling_bp(data: GameData, site: Site, research_bp: int = BP) -> int:
    """The lower of the tier's and the family's ceilings; from PL-M11 x research's
    `site.quality_ceiling` factor, never above 10,000 (untouched at 10,000)."""
    ceiling = min(
        tier_of(data, site.tier).quality_ceiling_bp,
        family_of(data, site.family).quality_ceiling_bp,
    )
    return ceiling if research_bp == BP else min(BP, scale(ceiling, research_bp))


def _dims(site: Site, **more: str) -> tuple[tuple[str, str], ...]:
    return tuple(sorted({SITE_DIM: str(site.id), PRODUCT_DIM: site.product, **more}.items()))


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


def log_item(
    turn: int, template: str, link_kind: str, link_id: int, **params: int | str
) -> LogItem:
    ordered = tuple(sorted(params.items()))
    return LogItem(
        turn=turn,
        entity_id=PLAYER_ORG_ID,
        kind=template,
        message=", ".join(f"{k}={v}" for k, v in ordered),
        template=template,
        params=ordered,
        link_kind=link_kind,
        link_id=link_id,
    )


def org_coordination_bp(state: CoreState, data: GameData, view: OrgView) -> int:
    """The coordination factor as the KPI shows it (whole percent; ADR PL-0013)."""
    return shown_bp(coordination_bp(overhead_bp(state, data, view), view.root_leader_id))


def affordable_lots(tier: EquipmentTier, wanted: int, unit_cents: int, cash: int) -> int:
    """PL-M10c: the most lots, up to `wanted`, whose supply order (`order_units` of each input,
    at `unit_cents` for one unit of every input) dirty cash covers."""
    if unit_cents <= 0 or order_units(tier, wanted) * unit_cents <= cash:
        return wanted
    lo, hi = 0, wanted  # order_units rises with the lots wanted
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if order_units(tier, mid) * unit_cents <= cash:
            lo = mid
        else:
            hi = mid - 1
    return lo


def production_month(
    state: CoreState,
    rng: RngFactory,
    data: GameData,
    view: OrgView,
    dirty_cash: int | None = None,
) -> SupplyMonth:
    """The production phase's body (module docstring). PL-M10c (ADR PL-0003 amended): with
    `dirty_cash`, sites spend only what it covers, in site id order: a site that cannot pay its
    running cost stands idle (no supply bought, nothing made); one that can buys the supply cash
    still covers and makes what it bought. What went unpaid is recorded, not owed."""
    sb = data.balance.supply
    state = tidy_sites(ensure_suppliers(state, rng, data))
    now = era_now(state, data)  # PL-M12: each precursor's terms this month
    state, landed = land_controls(state, rng, data, now)
    supply = state.sub(Supply)
    logistics_now, imports_now = state.sub(Logistics), state.sub(Imports)  # PL-M10c
    turn = state.turn
    deliveries = supplier_month(rng, data, supply, turn, now)
    crews = crew_by_site(state, data, view)
    coord = org_coordination_bp(state, data, view)
    held = set(state.sub(Territory).held_ids())
    enforcement = state.sub(Enforcement)
    entries: list[LedgerEntry] = []
    logs: list[LogItem] = list(landed)
    memory: dict[int, tuple[int, int]] = {}  # supplier id -> (ordered, delivered) this month
    cash = dirty_cash
    unpaid: list[Unpaid] = []
    r_cost = player_factor_bp(state, data, "supply.cost")  # PL-M11: research's factors
    r_output = player_factor_bp(state, data, "site.output")
    r_ceiling = player_factor_bp(state, data, "site.quality_ceiling")
    for site in supply.sites:
        tier = tier_of(data, site.tier)
        weight, _count = crews.get(site.id, (0.0, 0))
        crew_bp = crew_factor_bp(weight, tier)
        plan = site.plan_pct if site.plaza_id in held else 0
        if enforcement.paused(site.id, turn):  # PL-M5b: a raided site makes nothing
            plan = 0
        wanted = wanted_lots(tier, plan, crew_bp, coord)
        gen = rng.stream(turn, "production", site.id)
        out_noise = round(float(gen.normal(0.0, sb.output_noise_sd_bp)))
        q_noise = round(float(gen.normal(0.0, sb.quality_noise_sd_bp)))
        supply_cents = 0
        chosen = chosen_suppliers(data, supply, site, deliveries)
        running = tier.running_cents
        if cash is not None:  # PL-M10c: running first, then the supply cash still covers
            if running > cash:
                unpaid.append(Unpaid("site_running", site.id, turn, running))
                running, wanted = 0, 0
            cash -= running
            unit = sum(
                unit_cost_cents(data, x, site.family, r_cost, now, supplier_term(state, x.id))
                for x in chosen or ()
            )
            paid = affordable_lots(tier, wanted, unit, cash)
            if paid < wanted:
                short = (order_units(tier, wanted) - order_units(tier, paid)) * unit
                unpaid.append(Unpaid("site_supply", site.id, turn, short))
                wanted = paid
        order = order_units(tier, wanted)
        supplied_bp = BP if chosen is not None else 0
        if order > 0 and chosen is not None:
            for supplier in chosen:
                d = deliveries[supplier.id]
                got = order if d.full else order * d.share_bp // BP
                before = memory.get(supplier.id, (0, 0))
                memory[supplier.id] = (before[0] + order, before[1] + got)
                supplied_bp = min(supplied_bp, got * BP // order)
                term = supplier_term(state, supplier.id)  # PL-M15
                cost = got * unit_cost_cents(data, supplier, site.family, r_cost, now, term)
                if cost > 0:
                    supply_cents += cost
                    if cash is not None:
                        cash -= cost
                    dims = _dims(site, **{NODE_DIM: supplier.node})
                    entries.append(_entry(turn, "Supply", SUPPLY_COST, DIRTY_CASH, cost, dims))
                if got < order:
                    logs.append(
                        log_item(
                            turn,
                            "supplier_short",
                            "supplier",
                            supplier.id,
                            supplier=supplier.name,
                            ordered=order,
                            delivered=got,
                        )
                    )
        lead = lead_bp(state, data, PLAYER_ORG_ID, site.family)  # PL-M12: first through
        made = scale(wanted * supplied_bp // BP, r_output)  # PL-M11: `site.output`
        made = scale(made, lead)
        cap = scale(scale(tier.capacity_lots, r_output), lead)
        output = min(cap, max(0, made * (BP + out_noise) // BP)) if made else 0
        ceiling = quality_ceiling_bp(data, site, r_ceiling)
        target = quality_target_bp(data, site, crew_bp, r_ceiling)
        quality = min(ceiling, max(0, target + q_noise))
        if running > 0:
            entries.append(
                _entry(turn, "Site running", SITE_RUNNING, DIRTY_CASH, running, _dims(site))
            )
        half = BP // 2
        if plan > 0 and crew_bp < half <= site.last_crew_bp:
            logs.append(log_item(turn, "site_undermanned", "site", site.id, site=site.id))
        if output > 0:
            # PL-M10c: the site's month (supply and running) joins the product's mean cost
            cost = supply_cents + running
            supply = add_cost(supply, logistics_now, imports_now, site.product, output, cost)
            stock = supply.stock_of(site.product)
            lots = stock.lots + output
            mean = (stock.lots * stock.quality_bp + output * quality) // lots
            supply = supply.put_stock(replace(stock, lots=lots, quality_bp=mean))
        supply = supply.put_site(
            replace(
                site,
                last_turn=turn,
                last_crew_weight_c=round(weight * CREW_HUNDREDTHS),
                last_crew_bp=crew_bp,
                last_coordination_bp=coord,
                last_wanted_lots=wanted,
                last_supplied_bp=supplied_bp,
                last_output_lots=output,
                last_output_noise_bp=out_noise,
                last_quality_bp=quality,
                last_quality_noise_bp=q_noise,
                last_supply_cents=supply_cents,
                last_running_cents=running,
            )
        )
    for sid, (ordered, delivered) in sorted(memory.items()):
        s = supply.supplier(sid)
        assert s is not None
        supply = supply.put_supplier(
            replace(
                s,
                months_ordered=s.months_ordered + 1,
                units_ordered=s.units_ordered + ordered,
                units_delivered=s.units_delivered + delivered,
                last_ordered=ordered,
                last_delivered=delivered,
            )
        )
    for s in supply.suppliers:  # a supplier not ordered from this month shows nothing last
        if s.id not in memory and (s.last_ordered or s.last_delivered):
            supply = supply.put_supplier(replace(s, last_ordered=0, last_delivered=0))
    state = state.with_sub(supply)
    if dirty_cash is not None:  # PL-M10c
        state, line = record_unpaid(state, ("site_running", "site_supply"), tuple(unpaid))
        logs += line
    return SupplyMonth(state, tuple(entries), tuple(logs))


# --- the market month ---------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class PriceTerms:
    """A lot's price: reference x quality factor x saturation, each in basis points."""

    ref_cents: int
    quality_bp: int
    tier_key: str
    quality_factor_bp: int
    saturation_bp: int  # the share of the reference the player's share leaves (10,000: none)

    @property
    def price_cents(self) -> int:
        return self.ref_cents * self.quality_factor_bp * self.saturation_bp // (BP * BP)


def quality_preference(product: Product, market: Market) -> int:
    """How far quality moves the product's price in the market (an export market's own)."""
    own = market.quality_preference_bp.get(product.key)
    return product.quality_preference_bp.get(market.key, 0) if own is None else own


def quality_factor_bp(data: GameData, product: Product, market: Market, quality_bp: int) -> int:
    """The quality tier's price factor, scaled by the market's preference for the product:
    10,000 + (tier factor - 10,000) x preference."""
    tier = data.balance.supply.tier_of(quality_bp)
    pref = quality_preference(product, market)
    return BP + (tier.price_bp - BP) * pref // BP


def price_terms(
    data: GameData,
    product: Product,
    market: Market,
    quality_bp: int,
    sold: int,
    demand: int,
    level_bp: int = BP,
    *,
    year: int,
) -> PriceTerms:
    """`level_bp` (PL-M14b): the market's price against the reference (`market_price_bp`).
    `year` (PL-M20): the year of the sale, for a line whose saturation changes."""
    series = demand_series(market, product.key)
    sat = 0 if series is None else series.saturation(year)
    left = BP - (sat * sold // demand if demand > 0 else 0)
    return PriceTerms(
        ref_cents=product.ref_price_cents * level_bp // BP,
        quality_bp=quality_bp,
        tier_key=data.balance.supply.tier_of(quality_bp).key,
        quality_factor_bp=quality_factor_bp(data, product, market, quality_bp),
        saturation_bp=left,
    )


def demand_lots(series: DemandSeries, index: int, noise_bp: int) -> int:
    return max(0, series.base_lots * index * (BP + noise_bp) // (INDEX_BASE * BP))


def sales_month(state: CoreState, rng: RngFactory, data: GameData) -> SupplyMonth:
    """The markets and sales phase's body (module docstring)."""
    sb = data.balance.supply
    state = walk_prices(state, rng, data)  # PL-M14b
    supply = state.sub(Supply)
    logistics = state.sub(Logistics)
    turn = state.turn
    year, month = ym(state)
    entries: list[LedgerEntry] = []
    logs: list[LogItem] = []
    steps: tuple[world.WorldEntry, ...] = ()
    if year > data.world_cycles.first_year:  # a step bites from the January after its debate
        steps = world.calendar(rng, data, state.meta.start_ym)
    for market in sorted(data.markets.markets, key=lambda m: m.id):
        for product in sorted(data.products.products, key=lambda p: p.id):
            series = demand_series(market, product.key)
            if series is None or not unlocked(product, (year, month)):
                continue
            index = series.index_held(year)
            if index is None:
                continue
            if steps:  # PL-M13: the generated legalisation steps after 2025 (plaza.sim.world)
                index = index * world.demand_factor_bp(steps, product.key, year) // BP
            gen = rng.stream(turn, "market", market.id, product.id)
            noise = round(float(gen.normal(0.0, sb.demand_noise_sd_bp)))
            demand = demand_lots(series, index, noise)
            stock = logistics.stock_at(market.id, product.key)  # PL-M3c: what has arrived
            home = supply.stock_of(product.key)
            cap = sell_cap(state, market.id, product.key)
            offer = min(stock.lots, stock.lots if cap is None else cap)
            # PL-M7a: demand is shared with rivals' lots, and saturation reads the total sold
            rival_offers = offers(state, product.key) if market.id == first_market(data) else ()
            if market.id != HOME_MARKET:  # PL-M14b: the region's holders, as one seller
                away = background_offer(state, data, market, demand)
                rival_offers = ((BACKGROUND, away),) if away > 0 else ()
            level = market_price_bp(state, market, product.key)
            # PL-M7d: each seller's cut and reputation (plaza.sim.quality); at none and
            # neutral this is PL-M7a's share and PL-M3b's price exactly
            sale = mq.share(
                state, data, market, product, offer, stock.quality_bp, rival_offers, demand
            )
            sold, rival_sold = sale.sold, sale.rival_sold
            total = sold + sum(rival_sold.values())
            terms = price_terms(
                data, product, market, sale.quality_bp, total, demand, level, year=year
            )
            own = mq.brand_value(state, data, PLAYER_ORG_ID, market.id, product.key)
            factor = mq.price_factor_bp(data, own)
            price = terms.price_cents * factor // BP
            revenue = sold * price
            rq = data.balance.rivals.flows.quality_bp
            for rid, lots in sorted(rival_sold.items()):
                rcut = mq.terms_of(data).cut(sale.rival_levels[rid])
                rp = price_terms(
                    data,
                    product,
                    market,
                    mq.quality_sold(rq, rcut),
                    total,
                    demand,
                    level,
                    year=year,
                ).price_cents
                rp = rp * sale.rival_factors[rid][0] // BP
                state = record_sales(state, product.key, {rid: lots}, rp)
            state = mq.record_sale(
                state,
                data,
                market,
                product,
                sale,
                stock.quality_bp,
                terms.price_cents,
                factor,
                demand,
                rq,
            )
            dims = tuple(sorted({MARKET_DIM: market.key, PRODUCT_DIM: product.key}.items()))
            if revenue > 0:  # paid in the market: cash away from home until it travels (PL-M3c)
                entries.append(_entry(turn, "Sales", CASH_AWAY, SALES, revenue, dims))
                if market.id != HOME_MARKET:  # PL-M14b
                    ab = state.sub(Abroad)
                    cash = ab.cash_in(market.id) + revenue
                    state = state.with_sub(ab.with_cash(market.id, cash))
            if sold > 0 and not home.ever_sold:
                logs.append(
                    log_item(turn, "first_sale", "product", product.id, product=product.name)
                )
                supply = supply.put_stock(replace(home, ever_sold=True))
            if sold > 0:
                logistics = logistics.put_stock(replace(stock, lots=stock.lots - sale.used))
            supply = supply.put_market(
                MarketMonth(
                    market_id=market.id,
                    product=product.key,
                    turn=turn,
                    index=index,
                    demand_lots=demand,
                    demand_noise_bp=noise,
                    sold_lots=sold,
                    quality_bp=sale.quality_bp if sold else 0,
                    price_cents=price,
                    revenue_cents=revenue,
                    transit_cents=0,  # PL-M3c: transit is the routes' haul and tolls
                )
            )
    return SupplyMonth(state.with_sub(supply).with_sub(logistics), tuple(entries), tuple(logs))


# --- KPIs -----------------------------------------------------------------------------------

OUTPUT_KPI = "output_lots"
SOLD_KPI = "lots_sold"
SALES_KPI = "sales_cents"
SUPPLY_KPI = "supply_cents"
SITES_KPI = "sites"


class ProductionKpis:
    """A `KpiProvider` (sim-core interfaces): the month's output, lots sold, sales, supply
    bought and sites, with lots sold, sales and price by product (`<kpi>.<product>`), for the
    Markets screen's 12 months."""

    key = "production"

    def __init__(self, data: GameData) -> None:
        self._data = data

    def kpis(self, state: CoreState, entity_id: int) -> Mapping[str, KpiValue]:
        del entity_id
        supply = state.sub(Supply)
        turn = state.turn
        this = [m for m in supply.markets if m.turn == turn]
        sites = [s for s in supply.sites if s.last_turn == turn]
        out: dict[str, KpiValue] = {
            OUTPUT_KPI: sum(s.last_output_lots for s in sites),
            SOLD_KPI: sum(m.sold_lots for m in this),
            SALES_KPI: sum(m.revenue_cents for m in this),
            SUPPLY_KPI: sum(s.last_supply_cents for s in sites),
            SITES_KPI: len(supply.sites),
        }
        for m in this:
            tag = f"{m.product}{kpi_suffix(self._data, m.market_id)}"  # PL-M14b
            out[f"{SOLD_KPI}.{tag}"] = m.sold_lots
            out[f"{SALES_KPI}.{tag}"] = m.revenue_cents
            out[f"price_cents.{tag}"] = m.price_cents
        return out

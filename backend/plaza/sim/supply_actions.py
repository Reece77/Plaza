"""The player's site and sales actions (PL-M3b brief, sub-task 3; TST ADR-0014: immediate
actions).

Each is a frozen dataclass with a `kind`, applied at once through sim-core's `ActionRegistry`,
logged in PL-M1b's action log and posted through `POST /actions`. Every rule an action could
break raises a `SimError` and changes nothing. Nothing here draws. Opening and upgrading a site
pay its setup from dirty cash, so the dispatcher passes the dirty cash balance in.

A unit crewing a site is assigned to the site's plaza (PL-M3a's assignment), so its members
count for presence there; reassigning the unit to another plaza clears its site
(`plaza.sim.supply.tidy_sites`).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Final, Literal

from simcore.actions import ActionRegistry
from simcore.kernel.errors import InvalidActionError
from simcore.kernel.ledger import LedgerEntry, LedgerLine
from simcore.kernel.log import LogItem
from simcore.org.actions import find_active_unit
from simcore.org.models import OrgState
from simcore.state import CoreState

from plaza.sim.abroad_data import HOME_MARKET
from plaza.sim.abroad_state import Abroad
from plaza.sim.books import DIRTY, DIRTY_CASH
from plaza.sim.corridors import region_of
from plaza.sim.corridors_data import BASE_REGION
from plaza.sim.data_models import GameData
from plaza.sim.errors import SiteNotFoundError, SupplyRuleError
from plaza.sim.logistics_state import Logistics
from plaza.sim.precursors.month import has_left
from plaza.sim.quality_data import CUT_LEVELS, CutLevel
from plaza.sim.quality_state import MarketQuality
from plaza.sim.research.projects import family_open
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.supply import (
    PCT,
    SITE_DIM,
    SITE_WRITEOFFS,
    SITES,
    available,
    default_suppliers,
    input_slots,
    log_item,
    slot_accepts,
    tidy_sites,
    tier_of,
    unlocked,
    ym,
)
from plaza.sim.supply_data import product_site_kinds
from plaza.sim.supply_state import ROOT_CREW, Site, Supply
from plaza.sim.territory_actions import AssignUnit, assign_unit
from plaza.sim.territory_state import Territory


@dataclass(frozen=True, slots=True)
class OpenSite:
    plaza_id: int
    site_kind: str  # field, small_lab or industrial_lab (balance supply.site_kinds)
    tier: str
    product: str
    family: str
    kind: Literal["open_site"] = "open_site"


@dataclass(frozen=True, slots=True)
class UpgradeSite:
    site_id: int
    tier: str
    kind: Literal["upgrade_site"] = "upgrade_site"


@dataclass(frozen=True, slots=True)
class CloseSite:
    site_id: int
    kind: Literal["close_site"] = "close_site"


@dataclass(frozen=True, slots=True)
class AssignSiteCrew:
    """A crew or cell works the site (0: the root, home-plaza sites only; None: no crew)."""

    site_id: int
    unit_id: int | None
    kind: Literal["assign_site_crew"] = "assign_site_crew"


@dataclass(frozen=True, slots=True)
class SetSitePlan:
    """The share of capacity to run, and optionally the family and a supplier per input slot
    (`precursor` or a reagent category key). A new family resets the suppliers to the
    defaults for its slots before `suppliers` applies."""

    site_id: int
    plan_pct: int
    family: str | None = None
    suppliers: tuple[tuple[str, int], ...] = ()
    kind: Literal["set_site_plan"] = "set_site_plan"


@dataclass(frozen=True, slots=True)
class SetSellCap:
    """Hold lots back: sell at most `lots` of the product a month (None: sell everything)."""

    product: str
    lots: int | None
    market: str | None = None  # PL-M14b: an export market's key; None is the home market
    kind: Literal["set_sell_cap"] = "set_sell_cap"


@dataclass(frozen=True, slots=True)
class SetCut:
    """PL-M7d: the cut level for a product in a market, from this month's sales."""

    market: str  # a market key
    product: str
    level: CutLevel
    kind: Literal["set_cut"] = "set_cut"


type SupplyAction = (
    OpenSite | UpgradeSite | CloseSite | AssignSiteCrew | SetSitePlan | SetSellCap | SetCut
)
type Outcome = tuple[CoreState, tuple[LedgerEntry, ...], tuple[LogItem, ...]]
type Handler = Callable[[CoreState, SupplyAction, GameData, int], Outcome]


def _entry(
    state: CoreState, memo: str, debit: str, credit: str, amount: int, site_id: int
) -> LedgerEntry:
    dims = ((SITE_DIM, str(site_id)),)
    return LedgerEntry(
        state.turn,
        PLAYER_ORG_ID,
        memo,
        (LedgerLine(debit, amount, dims=dims), LedgerLine(credit, -amount, dims=dims)),
        book=DIRTY,
    )


def _site(state: CoreState, site_id: int) -> Site:
    site = state.sub(Supply).site(site_id)
    if site is None:
        raise SiteNotFoundError(f"no site {site_id}")
    return site


def _check_family(state: CoreState, data: GameData, product: str, family: str) -> None:
    fam = data.process_families.by_key(family)
    if fam is None or fam.product != product:
        raise SupplyRuleError(f"{family!r} is not a process family of {product}")
    if not family_open(state, data, family):  # PL-M11: its date, or researched early
        raise SupplyRuleError(f"the {fam.name} is not open yet")


def open_site(state: CoreState, action: OpenSite, data: GameData, cash: int) -> Outcome:
    sb = data.balance.supply
    terr = state.sub(Territory)
    hold = terr.hold(action.plaza_id)
    if hold is None or hold.claim:
        raise SupplyRuleError("a site can only open in a plaza you hold")
    kind = sb.site_kinds.get(action.site_kind)  # type: ignore[call-overload]
    if kind is None:
        raise InvalidActionError(f"no site kind {action.site_kind!r}")
    product = data.products.product(action.product)
    if product is None:
        raise InvalidActionError(f"no product {action.product!r}")
    if not unlocked(product, ym(state)):
        raise SupplyRuleError(f"{product.name} is not traded yet")
    if action.site_kind not in product_site_kinds(product, sb.site_kinds):
        raise SupplyRuleError(f"a {action.site_kind.replace('_', ' ')} cannot make {product.name}")
    if action.tier not in kind.tiers:
        raise SupplyRuleError(f"a {action.site_kind.replace('_', ' ')} has no {action.tier} tier")
    plaza = next((p for p in data.plazas.plazas if p.id == action.plaza_id), None)
    if product.zones and (plaza is None or plaza.zone not in product.zones):  # PL-M7c
        raise SupplyRuleError(f"{product.name} is made only in the producing region")
    if region_of(data, action.plaza_id) != BASE_REGION:  # PL-M14
        raise SupplyRuleError("sites are run only in the northern corridor")
    _check_family(state, data, product.key, action.family)
    tier = tier_of(data, action.tier)
    if cash < tier.setup_cents:
        raise SupplyRuleError("not enough dirty cash to open the site")
    supply = state.sub(Supply)
    site = Site(
        id=supply.next_site_id,
        plaza_id=action.plaza_id,
        kind=action.site_kind,
        tier=action.tier,
        product=product.key,
        family=action.family,
        crew_unit_id=None,
        plan_pct=PCT,
        suppliers=default_suppliers(data, supply, product.key, action.family, state.turn),
        opened_turn=state.turn,
        book_value_cents=tier.setup_cents,
    )
    supply = replace(supply.put_site(site), next_site_id=site.id + 1)
    entry = _entry(state, "Site opened", SITES, DIRTY_CASH, tier.setup_cents, site.id)
    item = log_item(state.turn, "site_opened", "site", site.id, site=site.id, tier=tier.name)
    return state.with_sub(supply), (entry,), (item,)


def upgrade_site(state: CoreState, action: UpgradeSite, data: GameData, cash: int) -> Outcome:
    site = _site(state, action.site_id)
    tiers = data.balance.supply.site_kinds[site.kind].tiers  # type: ignore[index]
    here = tiers.index(site.tier)
    if here + 1 >= len(tiers) or tiers[here + 1] != action.tier:
        raise SupplyRuleError("a site moves up one tier at a time, within its kind")
    cost = tier_of(data, action.tier).setup_cents - tier_of(data, site.tier).setup_cents
    if cash < cost:
        raise SupplyRuleError("not enough dirty cash to upgrade the site")
    new = replace(site, tier=action.tier, book_value_cents=site.book_value_cents + cost)
    entry = _entry(state, "Site upgraded", SITES, DIRTY_CASH, cost, site.id)
    name = tier_of(data, action.tier).name
    item = log_item(state.turn, "site_upgraded", "site", site.id, site=site.id, tier=name)
    return state.with_sub(state.sub(Supply).put_site(new)), (entry,), (item,)


def close_site(state: CoreState, action: CloseSite, data: GameData, cash: int) -> Outcome:
    del data, cash
    site = _site(state, action.site_id)
    entries: tuple[LedgerEntry, ...] = ()
    if site.book_value_cents > 0:
        entries = (
            _entry(
                state, "Site written off", SITE_WRITEOFFS, SITES, site.book_value_cents, site.id
            ),
        )
    item = log_item(state.turn, "site_closed", "site", site.id, site=site.id)
    return state.with_sub(state.sub(Supply).drop_site(site.id)), entries, (item,)


def assign_site_crew(
    state: CoreState, action: AssignSiteCrew, data: GameData, cash: int
) -> Outcome:
    del cash
    site = _site(state, action.site_id)
    supply = state.sub(Supply)
    unit = action.unit_id
    if unit is None:
        return state.with_sub(supply.put_site(replace(site, crew_unit_id=None))), (), ()
    if state.sub(Logistics).route_of_unit(unit) is not None:  # PL-M3c: one site or one route
        raise SupplyRuleError("that crew works a route; a crew works one site or one route")
    if unit == ROOT_CREW:
        if site.plaza_id != state.sub(Territory).home_plaza_id:
            raise SupplyRuleError("the root can only work a site in the home plaza")
        other = supply.site_of_unit(ROOT_CREW)  # the root works one site, as a unit does
        if other is not None and other.id != site.id:
            supply = supply.put_site(replace(other, crew_unit_id=None))
        state = state.with_sub(supply.put_site(replace(site, crew_unit_id=ROOT_CREW)))
        return tidy_sites(state), (), ()
    org_unit = find_active_unit(state.sub(OrgState), PLAYER_ORG_ID, unit)
    if data.org.kind(org_unit.kind).zone:
        raise SupplyRuleError("a region covers its zone and crews no one site")
    # The unit works the site's plaza: PL-M3a's assignment, with its zone rule and its
    # lapse of a claim the unit leaves unworked.
    state, logs = assign_unit(state, AssignUnit(unit, site.plaza_id), data)
    supply = state.sub(Supply)
    other = supply.site_of_unit(unit)
    if other is not None and other.id != site.id:
        supply = supply.put_site(replace(other, crew_unit_id=None))
    site = _site(state, site.id)
    state = state.with_sub(supply.put_site(replace(site, crew_unit_id=unit)))
    return tidy_sites(state), (), logs


def set_site_plan(state: CoreState, action: SetSitePlan, data: GameData, cash: int) -> Outcome:
    del cash
    site = _site(state, action.site_id)
    if not 0 <= action.plan_pct <= PCT:
        raise InvalidActionError("the plan is a share of capacity, 0 to 100")
    supply = state.sub(Supply)
    family = site.family
    suppliers = dict(site.suppliers)
    if action.family is not None and action.family != site.family:
        _check_family(state, data, site.product, action.family)
        family = action.family
        suppliers = dict(default_suppliers(data, supply, site.product, family, state.turn))
    slots = input_slots(data, site.product, family)
    for slot, sid in action.suppliers:
        if slot not in slots:
            raise SupplyRuleError(f"the site has no {slot.replace('_', ' ')} input")
        supplier = supply.supplier(sid)
        if supplier is None or supplier.node not in slot_accepts(data, family, slot):
            raise SupplyRuleError(f"supplier {sid} does not supply that input")
        if not available(supplier, state.turn):
            why = "no longer supplies it" if has_left(supplier) else "is not trading yet"  # PL-M12
            raise SupplyRuleError(f"{supplier.name} {why}")
        suppliers[slot] = sid
    new = replace(
        site, plan_pct=action.plan_pct, family=family, suppliers=tuple(sorted(suppliers.items()))
    )
    return state.with_sub(supply.put_site(new)), (), ()


def set_sell_cap(state: CoreState, action: SetSellCap, data: GameData, cash: int) -> Outcome:
    del cash
    if data.products.product(action.product) is None:
        raise InvalidActionError(f"no product {action.product!r}")
    limit = data.balance.supply.max_sell_cap_lots
    if action.lots is not None and not 0 <= action.lots <= limit:
        raise InvalidActionError(f"a sell cap is 0 to {limit} lots")
    if action.market is not None:  # PL-M14b
        market = data.markets.market(action.market)
        if market is None:
            raise InvalidActionError(f"no open market {action.market!r}")
        if market.id != HOME_MARKET:
            ab = state.sub(Abroad).with_sell_cap(market.id, action.product, action.lots)
            return state.with_sub(ab), (), ()
    supply = state.sub(Supply).with_sell_cap(action.product, action.lots)
    return state.with_sub(supply), (), ()


def set_cut(state: CoreState, action: SetCut, data: GameData, cash: int) -> Outcome:
    del cash
    product = data.products.product(action.product)
    if product is None:
        raise InvalidActionError(f"no product {action.product!r}")
    market = next((m for m in data.markets.markets if m.key == action.market), None)
    if market is None:
        raise InvalidActionError(f"no market {action.market!r}")
    if action.level not in CUT_LEVELS:
        raise InvalidActionError(f"a cut level is one of {', '.join(CUT_LEVELS)}")
    if not unlocked(product, ym(state)):
        raise SupplyRuleError(f"{product.name} is not traded yet")
    mq = state.sub(MarketQuality)
    if mq.cut_of(market.id, product.key) == action.level:
        return state, (), ()
    log = log_item(
        state.turn, "cut_set", "product", product.id, product=product.name, level=action.level
    )
    return state.with_sub(mq.with_cut(market.id, product.key, action.level)), (), (log,)


# --- the registry --------------------------------------------------------------------------

_KINDS: Final[tuple[tuple[str, type[SupplyAction], Callable[..., Outcome]], ...]] = (
    ("open_site", OpenSite, open_site),
    ("upgrade_site", UpgradeSite, upgrade_site),
    ("close_site", CloseSite, close_site),
    ("assign_site_crew", AssignSiteCrew, assign_site_crew),
    ("set_site_plan", SetSitePlan, set_site_plan),
    ("set_sell_cap", SetSellCap, set_sell_cap),
    ("set_cut", SetCut, set_cut),  # PL-M7d
)


def _registry() -> ActionRegistry[Handler]:
    reg: ActionRegistry[Handler] = ActionRegistry()
    for kind, cls, fn in _KINDS:
        reg.register({kind: cls}, fn)
    return reg


REGISTRY: Final = _registry()
SUPPLY_ACTION_TYPES: Final = tuple(cls for _, cls, _ in _KINDS)


def apply_action(state: CoreState, action: SupplyAction, data: GameData, cash: int) -> Outcome:
    """Apply one action at once, or raise a `SimError` and change nothing."""
    return REGISTRY.handler(action)(state, action, data, cash)

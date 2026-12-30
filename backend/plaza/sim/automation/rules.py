"""What each area's owner does in a month (PL-M17; ADR PL-0017 sections 2, 4 and 5; TST
formulas.md 40.4, PATTERN from TST `backend/tst/sim/automation/rules.py` at `47e366d9`).

Each rule reads only what the screens show (shown margins, stock and sales, suppliers'
records, routes' ratings and cash, fronts' plausible amounts, cells' exposure, suspicion
ranges, revealed attribute ranges) and returns the moves it wants, in order. A move is one of
the player's own actions. `right` is the owner's month from sim-core's `run_areas`: on a right
month the rule makes the sound move; on a wrong month it makes the area's mistake, which is
never labelled and shows only in results (the brief's question 2):

- production: a site's plan stepped the wrong way, and no supplier review;
- logistics: a cash run turned off instead of on;
- laundering: a front set above its plausible amount; no repayment;
- security: the least exposed cell tightened instead of the most; a suspect missed;
- recruitment: the weakest member made a unit's leader; a plan opened for the wrong role.

The rules decide; `plaza.sim.automation.run` applies each move through the dispatcher, under
the owner's limit, and turns one-offs into proposals.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Final

from simcore.kernel.ledger import LedgerBalances, account_balance
from simcore.kernel.scale import ATTR_NEUTRAL
from simcore.org.models import OrgState
from simcore.org.seat_models import LeadershipState
from simcore.org.seats import shown_score
from simcore.state import CoreState

from plaza.sim.agency_views import SUSPICION_LABELS, suspicion_view
from plaza.sim.automation.state import CAUTIOUS, AreaSetting, Automation
from plaza.sim.books import cash
from plaza.sim.books_actions import Borrow, BuyFront, Repay, SetLaundering
from plaza.sim.books_state import Books
from plaza.sim.books_views import front_type_views
from plaza.sim.council import name_of
from plaza.sim.data_models import GameData
from plaza.sim.delegation import may_own_plan
from plaza.sim.fronts import plausible_cents
from plaza.sim.heat import band_of
from plaza.sim.heat_state import Heat
from plaza.sim.imports import refuses
from plaza.sim.imports_actions import BuyImport
from plaza.sim.imports_state import Imports
from plaza.sim.legitimacy.state import Legitimacy
from plaza.sim.logistics import CASH_AWAY, method_of, route_def
from plaza.sim.logistics_actions import CloseRoute, SetRouteCash
from plaza.sim.logistics_state import Logistics
from plaza.sim.members import Members
from plaza.sim.org_actions import AppointSeat, OpenPlan, SetCompartment, SetUnitLeader
from plaza.sim.recruitment import recruit_rank_mix
from plaza.sim.research.projects import family_open
from plaza.sim.state import PLAYER_ORG_ID, CellLevels
from plaza.sim.structure import (
    CELL,
    active_units,
    cell_exposure_bp,
    exposure_bp,
    org_view,
    root_leader,
    staff,
)
from plaza.sim.supply import available, slot_accepts, tier_of
from plaza.sim.supply_actions import AssignSiteCrew, OpenSite, SetSitePlan, UpgradeSite
from plaza.sim.supply_crews import site_of_members
from plaza.sim.supply_data import product_site_kinds
from plaza.sim.supply_state import ROOT_CREW, Supplier, Supply
from plaza.sim.supply_views import explain_margin
from plaza.sim.territory_state import Territory

BP: Final = 10_000  # tunable-exempt: basis points in one
RUNNING_LINE: Final = "Running cost a lot"  # the Markets screen's Explain line
CREW: Final = "crew"  # tunable-exempt: the unit kind that works a site
LEADS: Final = ("crew", "cell")  # unit kinds a leader is named for
LEADERSHIP: Final = {"leadership": 1.0}  # tunable-exempt: the shown attribute a leader is picked by
SITE_ROLE: Final = "producer"  # tunable-exempt: the role a site crew's plan hires
ROUTE_ROLE: Final = "courier"  # tunable-exempt: the role a route crew's plan hires
WRONG_ROLES: Final = ("lookout", "enforcer")  # tunable-exempt: a weak owner's wrong hire


@dataclass(frozen=True, slots=True)
class Look:
    """What an owner sees this month: the state as it stands, and their settings."""

    state: CoreState
    data: GameData
    balances: LedgerBalances
    setting: AreaSetting
    owner_id: int
    right: bool

    def rail(self, key: str) -> int:
        area = self.data.automation.area(self.setting.key)
        return self.setting.rail(key, area.rail(key).default)


@dataclass(frozen=True, slots=True)
class Move:
    """One move an owner wants, with the digest's line for it."""

    action: Any
    text: str


type Rule = Callable[[Look], list[Move]]


# --- production ---------------------------------------------------------------------------------


def margins(state: CoreState, data: GameData) -> dict[str, int]:
    """Each product's margin a lot last month before running costs (the Markets screen's
    Explain), from the first market that sold it."""
    out: dict[str, int] = {}
    for m in state.sub(Supply).markets:
        if m.product in out or m.turn != state.turn - 1 or m.sold_lots == 0:
            continue
        market = next(x for x in data.markets.markets if x.id == m.market_id)
        ex = explain_margin(state, data, market.key, m.product)
        running = next((ln.value for ln in ex.lines if ln.label == RUNNING_LINE), 0)
        out[m.product] = ex.total + running
    return out


def piling_up(state: CoreState, months: int) -> set[str]:
    """Products whose stock at home is over `months` of last month's sales."""
    supply = state.sub(Supply)
    sold: dict[str, int] = {}
    for row in supply.markets:
        if row.turn == state.turn - 1:
            sold[row.product] = sold.get(row.product, 0) + row.sold_lots
    return {k.product for k in supply.stock if k.lots > months * sold.get(k.product, 0)}


def stranded(state: CoreState, balances: LedgerBalances) -> bool:
    """Cash away from home over two months of what the cash runs carried home last month."""
    carried = sum(r.last_cash_capacity_cents for r in state.sub(Logistics).routes if r.cash)
    return account_balance(balances, PLAYER_ORG_ID, CASH_AWAY) > 2 * carried


def _record_bp(look: Look, sup: Supplier) -> int:
    bal = look.data.balance.automation
    if sup.months_ordered < bal.trial_months or not sup.units_ordered:
        return bal.good_record_bp
    return sup.units_delivered * BP // sup.units_ordered


def _supplier_changes(look: Look, site_id: int) -> tuple[tuple[str, int], ...]:
    """A slot whose supplier's shown record is poor moves to the trading supplier with the
    best record (untried ones taken as fair, the cheaper first on a tie)."""
    supply = look.state.sub(Supply)
    site = next(s for s in supply.sites if s.id == site_id)
    good = look.data.balance.automation.good_record_bp
    changes: list[tuple[str, int]] = []
    for slot, current_id in site.suppliers:
        current = next((x for x in supply.suppliers if x.id == current_id), None)
        if current is None or _record_bp(look, current) >= good:
            continue
        nodes = slot_accepts(look.data, site.family, slot)
        others = [
            x
            for x in supply.suppliers
            if x.node in nodes and available(x, look.state.turn) and x.id != current_id
        ]
        best = max(others, key=lambda x: (_record_bp(look, x), -x.price_bp, -x.id), default=None)
        if best is not None and _record_bp(look, best) > _record_bp(look, current):
            changes.append((slot, best.id))
    return tuple(changes)


def cautious(look: Look) -> bool:
    """PL-M18 (ADR PL-0017 amendment): the owner is cautious and the organisation's shown heat
    band is at `automation.temper.cautious_from_band` or above."""
    if look.state.sub(Automation).temper_of(look.owner_id) != CAUTIOUS:
        return False
    heat = look.state.sub(Heat)
    band = band_of(look.data.balance.heat, heat.org_bp) if heat.started else 0
    return band >= look.data.balance.automation.temper.cautious_from_band


def production(look: Look) -> list[Move]:
    """Each site's plan a step toward what its product earns (lower on a loss, on stock piling
    up or on cash stranded away; higher on a profit), suppliers with a poor record replaced,
    the last import repeated with the cheapest offer, and, when the player has turned upgrades
    on, one proposed for a site at full plan that earns. PL-M20b: a site with no crew is given
    an idle one, and a crew whose site was lost is proposed a new one.

    PL-M18: a cautious owner at raised heat or worse steps every plan down and never up,
    repeats no import and proposes no upgrade; their mistake is to hold every plan."""
    if cautious(look):
        return _held_back(look)
    state, data = look.state, look.data
    bal = data.balance.automation
    step = bal.plan_step_pct
    earned = margins(state, data)
    piling = piling_up(state, bal.stock_months)
    away = stranded(state, look.balances)
    grow = look.rail("propose_upgrades") > 0  # PL-M20b: off unless the player turns it on
    out: list[Move] = []
    for site in sorted(state.sub(Supply).sites, key=lambda s: s.id):
        plan = site.plan_pct
        margin = earned.get(site.product)
        if margin is not None:
            lower = margin < 0 or away or site.product in piling
            if not look.right:
                lower = not lower  # the mistake: the step goes the wrong way
            if lower:
                plan = max(step, site.plan_pct - step)
            elif margin > 0 or not look.right:
                plan = min(100, site.plan_pct + step)
        changes = _supplier_changes(look, site.id) if look.right else ()
        if plan != site.plan_pct or changes:
            text = f"Site {site.id}: plan {site.plan_pct}% to {plan}%"
            if changes:
                text += f", {len(changes)} supplier(s) replaced"
            out.append(Move(SetSitePlan(site.id, plan, None, changes), text))
        if grow and margin is not None and margin > 0 and site.plan_pct == 100 and not away:
            tiers = data.balance.supply.site_kinds[site.kind].tiers  # type: ignore[index]
            here = tiers.index(site.tier)
            if here + 1 < len(tiers):
                nxt = tier_of(data, tiers[here + 1])
                text = f"Upgrade site {site.id} to {nxt.name}: it runs at full plan and earns"
                out.append(Move(UpgradeSite(site.id, nxt.key), text))
    if look.right:
        out += _crews(look) or _reopen(look)
    out += _imports(look)
    return out


def _idle_crews(state: CoreState) -> list[tuple[int, int]]:
    """(unit id, plaza id) of each crew that could work a site and works none: the root in the
    home plaza while it is held, then each crew of members assigned to a held plaza with no
    site and no route, in id order."""
    supply, terr = state.sub(Supply), state.sub(Territory)
    held = terr.held_ids()
    out: list[tuple[int, int]] = []
    if terr.home_plaza_id in held and supply.site_of_unit(ROOT_CREW) is None:
        out.append((ROOT_CREW, terr.home_plaza_id))
    for unit in active_units(state):
        plaza = terr.plaza_of_unit(unit.id)
        if (
            unit.kind == CREW
            and plaza in held
            and supply.site_of_unit(unit.id) is None
            and state.sub(Logistics).route_of_unit(unit.id) is None
            and _members_of(state, unit.id)
        ):
            assert plaza is not None
            out.append((unit.id, plaza))
    return out


def _crews(look: Look) -> list[Move]:
    """PL-M20b: each site without a crew worked by an idle one of its plaza."""
    state = look.state
    idle = _idle_crews(state)
    out: list[Move] = []
    for site in sorted(state.sub(Supply).sites, key=lambda s: s.id):
        if site.crew_unit_id is not None:
            continue
        crew = next((c for c in idle if c[1] == site.plaza_id), None)
        if crew is None:
            continue
        idle.remove(crew)
        unit = state.sub(OrgState).unit(crew[0])
        name = "The leader's own crew" if unit is None else unit.name
        out.append(Move(AssignSiteCrew(site.id, crew[0]), f"{name} works site {site.id}"))
    return out


def _reopen(look: Look) -> list[Move]:
    """PL-M20b: a crew left without a site (a raid closed it) is proposed a new one in its own
    plaza: the product last sold, at the lowest tier, by the first open process no site of the
    plaza runs. One a month; the site is crewed the month after it opens."""
    state, data = look.state, look.data
    supply = state.sub(Supply)
    if any(s.crew_unit_id is None for s in supply.sites):
        return []
    sold = {m.product: m.turn for m in supply.markets if m.sold_lots > 0}
    for _unit, plaza in _idle_crews(state):
        for key in sorted(sold, key=lambda k: (-sold[k], k)):
            product = data.products.product(key)
            assert product is not None
            kinds = product_site_kinds(product, data.balance.supply.site_kinds)
            families = [f.key for f in data.process_families.families if f.product == key]
            running = {s.family for s in supply.sites if s.plaza_id == plaza}
            ready = [f for f in families if family_open(state, data, f)]
            if not kinds or not ready:
                continue
            family = next((f for f in ready if f not in running), ready[0])
            tier = data.balance.supply.site_kinds[kinds[0]].tiers[0]  # type: ignore[index]
            name = tier_of(data, tier).name.lower()
            text = f"Open a {name} {product.name} site: a crew has none to work"
            return [Move(OpenSite(plaza, kinds[0], tier, key, family), text)]
    return []


def _held_back(look: Look) -> list[Move]:
    """A cautious owner's month at raised heat (PL-M18): each site's plan a step down (the
    mistake: every plan held), suppliers still reviewed; no import, no upgrade."""
    if not look.right:
        return []
    state = look.state
    step = look.data.balance.automation.plan_step_pct
    out: list[Move] = []
    for site in sorted(state.sub(Supply).sites, key=lambda s: s.id):
        plan = max(step, site.plan_pct - step)
        changes = _supplier_changes(look, site.id)
        if plan != site.plan_pct or changes:
            text = f"Site {site.id}: plan {site.plan_pct}% to {plan}% (held back: heat)"
            if changes:
                text += f", {len(changes)} supplier(s) replaced"
            out.append(Move(SetSitePlan(site.id, plan, None, changes), text))
    return out


def _imports(look: Look) -> list[Move]:
    """The last import's lane and plaza again, from the cheapest offer of a producer that
    deals and has nothing on its way (the weak owner's mistake: the dearest). Only once the
    player has bought an import: an owner does not start the trade."""
    state, data = look.state, look.data
    if not data.balance.imports.enabled:
        return []
    imp = state.sub(Imports)
    if not imp.results and not imp.in_transit:
        return []
    bought = [(r.departed_turn, r.id, r.lane_id, r.plaza_id) for r in imp.results]
    bought += [(c.departed_turn, c.id, c.lane_id, c.plaza_id) for c in imp.in_transit]
    _turn, _id, lane_id, plaza_id = max(bought)
    lane = next((ln for ln in data.catalogue.import_lanes if ln.id == lane_id), None)
    if lane is None:
        return []
    offers = [
        o
        for o in imp.offers
        if o.turn == state.turn
        and imp.in_transit_from(o.producer_id) is None
        and (p := imp.producer(o.producer_id)) is not None
        and not refuses(data, p)
    ]
    if not offers:
        return []
    pick = min if look.right else max
    offer = pick(offers, key=lambda o: (o.price_cents, o.producer_id))
    text = f"Import of {offer.lots} lots bought on the {lane.name} lane"
    return [Move(BuyImport(offer.producer_id, lane.key, plaza_id), text)]


# --- logistics ----------------------------------------------------------------------------------


def logistics(look: Look) -> list[Move]:
    """Cash runs on every open route that can carry cash (the weak owner's mistake: one
    turned off), and the closing of a route above the seizure-rating guardrail proposed."""
    state, data = look.state, look.data
    out: list[Move] = []
    worst = look.rail("max_seizure_rating")
    for route in sorted(state.sub(Logistics).routes, key=lambda r: r.route_id):
        rdef = route_def(data, route.route_id)
        if "cash" in method_of(data, rdef).carries:
            if look.right and not route.cash:
                out.append(Move(SetRouteCash(route.route_id, True), f"Cash runs on {rdef.name}"))
            elif not look.right and route.cash:
                text = f"Cash runs stopped on {rdef.name}"
                out.append(Move(SetRouteCash(route.route_id, False), text))
                break  # one mistake a month
        if method_of(data, rdef).seizure_risk > worst:
            text = f"Close {rdef.name}: its seizure rating is above the limit you set"
            out.append(Move(CloseRoute(route.route_id), text))
    return out


# --- laundering ---------------------------------------------------------------------------------


def laundering(look: Look) -> list[Move]:
    """Each front laundering its plausible amount at standard revenue times the guardrail's
    share (the weak owner's mistake: one front a step above plausible); an open loan repaid
    once cash covers it with a year's costs to spare; a loan proposed when cash is short of a
    month's costs; a first front proposed when there is none and cash covers it with a year's
    costs to spare."""
    state, data = look.state, look.data
    bal = data.balance.automation
    books = state.sub(Books)
    group = state.sub(Legitimacy)  # PL-M19: its businesses launder nothing
    out: list[Move] = []
    wrong = not look.right  # the mistake: one front, the first, a step above plausible
    for front in sorted(books.fronts, key=lambda f: f.id):
        ftype = data.front_types.by_key(front.type)
        if ftype is None or front.frozen_until > state.turn or group.business(front.id):
            continue
        share = bal.over_plausible_bp if wrong else look.rail("plausible_share_bp")
        wrong = False
        amount = plausible_cents(ftype, ftype.revenue_cents) * share // BP
        if amount != front.planned_cents:
            text = f"Front {front.id} launders ${amount // 100:,} a month"
            out.append(Move(SetLaundering(front.id, amount), text))
    dirty, clean = cash(look.balances, PLAYER_ORG_ID)
    costs = max(1, books.last_month_costs_cents)
    spare = bal.repay_buffer_months * costs
    open_loans = [ln for ln in books.loans if ln.status == "open"]
    if look.right:
        for loan in sorted(open_loans, key=lambda ln: ln.id):
            if dirty >= loan.outstanding_cents + spare:
                text = f"Loan {loan.id} repaid (${loan.outstanding_cents // 100:,})"
                out.append(Move(Repay(loan.id, loan.outstanding_cents), text))
                dirty -= loan.outstanding_cents
    if not open_loans and dirty < costs:
        out += _borrow(look, costs - dirty)
    if not books.fronts:
        out += _first_front(look, dirty, clean, spare)
    return out


def _borrow(look: Look, short: int) -> list[Move]:
    books = look.state.sub(Books)
    step = look.data.balance.automation.limit_round_cents
    need = -(-short // step) * step  # whole thousands of dollars, rounded up
    for f in sorted(books.financiers, key=lambda x: (x.rate_bp, x.id)):
        if f.limit_cents >= need:
            text = f"Borrow ${need // 100:,} from {f.name}: cash is short of a month's costs"
            return [Move(Borrow(f.id, need), text)]
    return []


def _first_front(look: Look, dirty: int, clean: int, spare: int) -> list[Move]:
    views = front_type_views(look.state, look.data)
    for v in sorted(views, key=lambda v: (v.price_cents, v.key)):
        if not v.plaza_ids or dirty + clean < v.price_cents + spare:
            continue
        text = f"Buy a {v.name.lower()} front: cash covers it with a year's costs to spare"
        return [Move(BuyFront(v.key, min(v.plaza_ids)), text)]
    return []


# --- security -----------------------------------------------------------------------------------


def security(look: Look) -> list[Move]:
    """The head of security's rule, when the owner is not the seat holder acting under its
    authority (then the seat rule does it, in the people phase): the most exposed cells above
    the exposure guardrail tightened a level, up to the changes guardrail (the weak owner's
    mistake: the least exposed cell instead). Then the most suspected member, whose shown
    suspicion reaches `automation.suspect_high`, moved into the tightest cell (or, with no such
    cell, proposed for cutting out); the weak owner's mistake: the second most suspected."""
    out = [] if seat_acts(look) else _cells(look)
    return out + _suspects(look)


def seat_acts(look: Look) -> bool:
    """The owner holds the area's seat and the seat acts under its authority."""
    from plaza.sim.automation.owners import seat_acts as acts

    return acts(look.state, look.data, look.data.automation.area(look.setting.key), look.owner_id)


def _cells(look: Look) -> list[Move]:
    state, data = look.state, look.data
    out: list[Move] = []
    view = org_view(state)
    exposure = cell_exposure_bp(view, exposure_bp(state, data, view))
    levels: list[str] = [lv.key for lv in data.org.compartment_levels]
    cells = state.sub(CellLevels)
    loose = [
        (bp, cid)
        for cid, bp in exposure.items()
        if levels.index(cells.of(cid, data.org.default_level)) + 1 < len(levels)
    ]
    limit = look.rail("exposure_limit_bp")
    if look.right:
        chosen = sorted((c for c in loose if c[0] > limit), key=lambda c: (-c[0], c[1]))
    else:
        chosen = sorted(loose)[:1] if any(bp > limit for bp, _ in loose) else []
    for bp, cid in chosen[: look.rail("changes_per_month")]:
        level = levels[levels.index(cells.of(cid, data.org.default_level)) + 1]
        text = f"Cell {cid} made {level} (exposure {bp // 100}%)"
        out.append(Move(SetCompartment(cid, level), text))
    return out


def _suspects(look: Look) -> list[Move]:
    floor = SUSPICION_LABELS.index(look.data.balance.automation.suspect_high)
    worst: list[tuple[int, int, int]] = []
    for pid in staff(look.state):
        if pid == root_leader(look.state):
            continue
        sv = suspicion_view(look.state, pid)
        if sv is None or sv.cut_out or not sv.high:
            continue
        high = SUSPICION_LABELS.index(sv.high)
        if high >= floor:
            worst.append((-high, -SUSPICION_LABELS.index(sv.low), pid))
    worst.sort()
    if not look.right:
        worst = worst[1:]  # the mistake: the second most suspected
    if not worst:
        return []
    _h, _l, pid = worst[0]
    sv = suspicion_view(look.state, pid)
    assert sv is not None
    name = _name(look.state, pid)
    reading = f"suspicion reads {sv.low} to {sv.high}"
    cell = _tightest_cell(look, pid)
    if cell is not None:
        return [Move(ReassignSuspect(pid, cell), f"{name} moved to a tight cell: {reading}")]
    return [Move(CutOut(pid), f"Cut out {name}: {reading}")]


def _tightest_cell(look: Look, pid: int) -> int | None:
    """The tight cell (the last compartment level) the member is not in, lowest id first."""
    data = look.data
    tight = data.org.compartment_levels[-1].key
    cells = look.state.sub(CellLevels)
    mine = look.state.sub(OrgState).unit_of(pid)
    for unit in active_units(look.state):
        if unit.kind != CELL or unit.id == mine:
            continue
        if cells.of(unit.id, data.org.default_level) == tight:
            return unit.id
    return None


# --- recruitment --------------------------------------------------------------------------------


def _shown(look: Look, pid: int, weights: dict[str, float]) -> float:
    members = look.state.sub(Members)
    person = members.person(pid)
    assert person is not None
    reveal = members.reveal(PLAYER_ORG_ID, pid)
    return shown_score(person, reveal, weights, float(ATTR_NEUTRAL))


def _name(state: CoreState, pid: int) -> str:
    return name_of(state, pid) or "a member"


def recruitment(look: Look) -> list[Move]:
    """The second-in-command's rule, when the owner is not the seat holder acting under its
    authority: a leader named for each crew or cell without one, the best shown leadership
    first (the weak owner's mistake: the weakest), up to the appointments guardrail; then a
    plan opened for each site or route crew short of its need, up to the plans guardrail (the
    weak owner's mistake: the wrong role); an empty seat's filling proposed."""
    out = [] if seat_acts(look) else _leaders(look)
    out += _plans(look)
    if look.right:
        out += _seats(look)
    return out


def _members_of(state: CoreState, unit_id: int) -> list[int]:
    return [m.person_id for m in state.sub(OrgState).members if m.unit_id == unit_id]


def _leaders(look: Look) -> list[Move]:
    out: list[Move] = []
    for unit in active_units(look.state):
        if len(out) >= look.rail("appointments_per_month"):
            break
        if unit.kind not in LEADS or unit.leader_id is not None:
            continue
        crew = _members_of(look.state, unit.id)
        if not crew:
            continue
        ranked = sorted(crew, key=lambda p: (-_shown(look, p, LEADERSHIP), p))
        pid = ranked[0] if look.right else ranked[-1]
        text = f"{_name(look.state, pid)} leads {unit.name}"
        out.append(Move(SetUnitLeader(unit.id, pid), text))
    return out


def _shortfalls(state: CoreState, data: GameData) -> list[tuple[int, str, int]]:
    """(unit id, role, members short) for each site and route crew below its need."""
    out: list[tuple[int, str, int]] = []
    for site in sorted(state.sub(Supply).sites, key=lambda s: s.id):
        if site.crew_unit_id is None:
            continue
        need = math.ceil(tier_of(data, site.tier).crew_needed)
        if site.crew_unit_id == ROOT_CREW:  # PL-M20b: no unit; the members outside every crew
            worked = site_of_members(state, org_view(state))
            short = need - sum(1 for site_id in worked.values() if site_id == site.id)
        else:
            short = need - len(_members_of(state, site.crew_unit_id))
        if short > 0:
            out.append((site.crew_unit_id, SITE_ROLE, short))
    crew_needed = data.balance.logistics.crew_needed
    for route in sorted(state.sub(Logistics).routes, key=lambda r: r.route_id):
        if route.crew_unit_id is None:
            continue
        need = math.ceil(crew_needed[route_def(data, route.route_id).method])
        short = need - len(_members_of(state, route.crew_unit_id))
        if short > 0:
            out.append((route.crew_unit_id, ROUTE_ROLE, short))
    return out


def _plans(look: Look) -> list[Move]:
    state, data = look.state, look.data
    org = state.sub(OrgState)
    busy = {
        ROOT_CREW if p.unit_id is None else p.unit_id for p in org.plans if p.status == "active"
    }
    target_max = data.balance.org.plan_target_max
    wrong = next((r for r in WRONG_ROLES if recruit_rank_mix(data, r)), None)
    out: list[Move] = []
    for unit_id, role, short in _shortfalls(state, data):
        if len(out) >= look.rail("plans_per_month"):
            break
        if unit_id in busy:
            continue
        unit = org.unit(unit_id)
        lead = None if unit is None else unit.leader_id
        owner = lead if lead is not None and may_own_plan(state, lead) else look.owner_id
        if not may_own_plan(state, owner):
            continue
        root = unit_id == ROOT_CREW
        if root and org.led_unit(owner) is not None:
            continue  # their hires would join the unit they lead, not the leader's own crew
        if not look.right and wrong is not None:
            role = wrong
        target = min(short, target_max)
        name = "the leader's own crew" if unit is None else unit.name
        text = f"A plan to hire {target} {role}(s) for {name}"
        joins = None if root else unit_id
        out.append(Move(OpenPlan(owner, role, target, unit_id=joins), text))
    return out


def _seats(look: Look) -> list[Move]:
    """An empty seat's filling, with the member whose shown fit for it is best and who holds
    no seat (the appointment's own rules are checked when it is tried)."""
    state, data = look.state, look.data
    lead = state.sub(LeadershipState)
    held = {h.person_id for h in lead.holders if h.entity_id == PLAYER_ORG_ID}
    free = [p for p in staff(state) if p != root_leader(state) and p not in held]
    for seat in data.seats.seats:
        if lead.holder(PLAYER_ORG_ID, seat.key) is not None or not free:
            continue
        weights = dict(seat.weights)
        pid = min(free, key=lambda p: (-_shown(look, p, weights), p))
        text = f"Appoint {_name(state, pid)} as {seat.label.lower()}"
        return [Move(AppointSeat(seat.key, pid), text)]
    return []


RULES: Final[dict[str, Rule]] = {
    "production": production,
    "logistics": logistics,
    "laundering": laundering,
    "security": security,
    "recruitment": recruitment,
}

# imported last: the enforcement actions import the dispatcher's neighbours
from plaza.sim.enforcement_actions import CutOut, ReassignSuspect  # noqa: E402

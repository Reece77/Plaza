"""Heat (PL-M5a; ADR PL-0005; spec 13.1 and 14): the heat phase, the organisation's roll-up,
a plaza's derived heat, and what reads heat (the council's term, control pressure and the
hidden informant drift).

Heat is held at person, site and route level, and in the press attention index, in basis
points 0-10,000, each record split by source (`plaza.sim.heat_state`). Each month the phase
decays every record, then turns each stored value of the month into an `add_heat` effect
applied through Plaza's effect registry (`plaza.sim.effects`): sites, routes, the crews who
work them, the plazas held or claimed and the members working them, conspicuous spending, the
leader's personal attention and the press. Named seizures also cost control and loyalty in
the held plazas on their path, as `plaza_control` and `plaza_loyalty` effects. Nothing draws
(question 11): every term is deterministic, so Explain is exact.

The organisation's heat is computed from the records, PL-M4's front exposure, the dirty cash
held and the press (question 3); the phase keeps the month's figure for the trend and for
the council's term, which reads its band. A plaza's heat is derived from what is in it
(question 4); control pressure reads its band. No view, Explain, log line or KPI carries an
exact value: only bands and shares in 5% steps leave the engine (question 2).
"""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from typing import Final, Protocol

from simcore.interfaces import Effect, KpiValue
from simcore.kernel.ledger import LedgerBalances, LedgerEntry
from simcore.kernel.log import LogItem
from simcore.org.rules import OrgView
from simcore.state import CoreState

from plaza.sim.books_month import dirty_cash_of
from plaza.sim.books_state import Books
from plaza.sim.council_state import Council, PlazaHolder
from plaza.sim.data_models import INFORMANT_RISK, GameData
from plaza.sim.effects import (
    PLAZA_CONTROL,
    PLAZA_LOYALTY,
    heat_effect,
    heat_effects,
)
from plaza.sim.fronts import LEADER_ACCOUNT, balance_of
from plaza.sim.heat_data import BP, HeatBalance
from plaza.sim.heat_state import (
    PRESS_ID,
    RELIEF_SOURCES,
    Heat,
    HeatRecord,
    Level,
)
from plaza.sim.influence_relief import CORRUPTION, CorruptionRelief  # PL-M16
from plaza.sim.logistics import route_def, route_of_members
from plaza.sim.logistics_state import Logistics, OpenRoute, ShipmentResult
from plaza.sim.members import Members
from plaza.sim.precursors.timeline import EraNow, era_now
from plaza.sim.quality import harm_press_bp, harm_site_heat
from plaza.sim.recruitment import market_pay_cents
from plaza.sim.research.modifiers import player_factor_bp, scale
from plaza.sim.sitdowns.state import Sitdowns
from plaza.sim.state import PLAYER_ORG_ID, Organisation
from plaza.sim.supply import family_of, input_slots, log_item, product_of, tier_of
from plaza.sim.supply_crews import site_of_members
from plaza.sim.supply_state import Supply
from plaza.sim.territory import plaza_by_id, plaza_of_members
from plaza.sim.territory_state import Territory

BAND_NAMES: Final = ("low", "raised", "high", "severe", "extreme")  # Reece, question 1
RATING_MID: Final = 3  # tunable-exempt: the middle of a 1-5 rating, a source's reference
PERCENT: Final = 100  # tunable-exempt: per cent in one
CENTS_10K: Final = 1_000_000  # tunable-exempt: $10,000 in cents, a spending source's unit
CENTS_100K: Final = 10_000_000  # tunable-exempt: $100,000 in cents, the dirty-cash unit
SEIZED: Final = ("seized", "partly_seized")
HIGH_BAND: Final = 2  # tunable-exempt: the index of "high", where the KPIs count records


# --- bands, decay ---------------------------------------------------------------------------


def band_of(terms: HeatBalance, value_bp: int) -> int:
    """The band index 0-4 (low, raised, high, severe, extreme) of a value."""
    return bisect_right(terms.bands, value_bp)


def band_name(terms: HeatBalance, value_bp: int) -> str:
    return BAND_NAMES[band_of(terms, value_bp)]


def decay_share_bp(terms: HeatBalance, value_bp: int) -> int:
    """The month's decay share: `decay_max` at heat 0 falling in a line to `decay_min` at 100."""
    span = terms.decay_max_bp - terms.decay_min_bp
    return terms.decay_max_bp - span * min(BP, max(0, value_bp)) // BP


def decayed(record: HeatRecord, share_bp: int) -> HeatRecord:
    """The record after a month's decay at `share_bp`: the loss rounds up (so a record reaches
    0), every part falls in proportion, and last month's additions are cleared."""
    from plaza.sim.effects import scale_parts

    value = record.value()
    loss = -(-value * share_bp // BP)
    parts = tuple(replace(p, added_bp=0) for p in record.parts)
    return replace(record, parts=scale_parts(parts, value - loss))


# --- the hooks for later milestones (question 13) -------------------------------------------


class HeatRelief(Protocol):
    """A record's monthly relief in points (>= 0): concealment research (PL-M11) and
    corruption reach (PL-M16). Applied as a negative `add_heat` under its own source key."""

    @property
    def source(self) -> str: ...

    def relief(self, state: CoreState, data: GameData, record: HeatRecord) -> int: ...


@dataclass(frozen=True, slots=True)
class NoRelief:
    """A relief provider before its milestone: none."""

    source: str

    def relief(self, state: CoreState, data: GameData, record: HeatRecord) -> int:
        return 0


RELIEF: Final[tuple[HeatRelief, ...]] = tuple(
    CorruptionRelief() if s == CORRUPTION else NoRelief(s)  # PL-M16: police reach
    for s in RELIEF_SOURCES
)


# --- who works what -------------------------------------------------------------------------


def _split(total: int, weights: list[tuple[int, float]]) -> list[tuple[int, int]]:
    """`total` points split by weight (hundredths), largest remainder, ties to the lower id."""
    if total <= 0 or not weights:
        return []
    cw = [(pid, max(0, round(w * PERCENT))) for pid, w in sorted(weights)]
    whole = sum(w for _p, w in cw)
    if whole <= 0:
        cw = [(pid, 1) for pid, _w in cw]
        whole = len(cw)
    floors = [total * w // whole for _p, w in cw]
    order = sorted(range(len(cw)), key=lambda i: (-(total * cw[i][1] % whole), cw[i][0]))
    for i in order[: total - sum(floors)]:
        floors[i] += 1
    return [(cw[i][0], floors[i]) for i in range(len(cw)) if floors[i] > 0]


def _workers(
    where: Mapping[int, int], members: Members, weight_of: object
) -> dict[int, list[tuple[int, float]]]:
    """Each subject's workers with their role weights."""
    out: dict[int, list[tuple[int, float]]] = {}
    for pid, subject in sorted(where.items()):
        person = members.person(pid)
        if person is None:
            continue
        out.setdefault(subject, []).append((pid, weight_of.of(person.role)))  # type: ignore[attr-defined]
    return out


def leader_of(view: OrgView) -> int | None:
    return view.root_leader_id


# --- the records' subjects ------------------------------------------------------------------


def _subjects(state: CoreState) -> set[tuple[str, int]]:
    members = state.sub(Members)
    out: set[tuple[str, int]] = {("person", pid) for pid in members.active_ids(PLAYER_ORG_ID)}
    out |= {("site", s.id) for s in state.sub(Supply).sites}
    out |= {("route", r.route_id) for r in state.sub(Logistics).routes}
    out.add(("press", PRESS_ID))
    return out


def sync_records(heat: Heat, state: CoreState) -> Heat:
    """A record for every active member, site and open route, and the press; a record whose
    subject is gone is removed with it."""
    want = _subjects(state)
    kept = [r for r in heat.records if r.key in want]
    have = {r.key for r in kept}
    kept += [HeatRecord(level, tid) for level, tid in want - have]  # type: ignore[arg-type]
    return replace(heat, records=tuple(sorted(kept, key=lambda r: r.key)))


# --- the month's sources --------------------------------------------------------------------


class _Adds:
    """The month's additions in phase order, one per (level, id, source)."""

    def __init__(self) -> None:
        self.items: dict[tuple[Level, int, str], int] = {}

    def add(self, level: Level, target: int, source: str, points: int) -> None:
        if points <= 0:
            return
        key = (level, target, source)
        self.items[key] = self.items.get(key, 0) + points

    def total(self, level: Level, target: int) -> int:
        return sum(v for (lv, t, _s), v in self.items.items() if lv == level and t == target)


def site_sources(state: CoreState, data: GameData, adds: _Adds) -> dict[int, int]:
    """Each site's standing, volume and supply terms; returns each site's month."""
    terms = data.balance.heat.site
    supply = state.sub(Supply)
    month: dict[int, int] = {}
    now = era_now(state, data)  # PL-M12
    r_heat = player_factor_bp(state, data, "site.heat")  # PL-M11, untouched at 10,000
    for site in supply.sites:
        tier = tier_of(data, site.tier)
        before = sum(
            adds.items.get(("site", site.id, s), 0) for s in ("standing", "volume", "supply")
        )
        adds.add("site", site.id, "standing", scale(tier.footprint * terms.standing_bp, r_heat))
        if site.last_turn == state.turn and tier.capacity_lots > 0:
            out = min(site.last_output_lots, tier.capacity_lots)
            heat = product_of(data, site.product).heat * family_of(data, site.family).heat
            volume = terms.volume_bp * out * heat * tier.detectability
            adds.add(
                "site",
                site.id,
                "volume",
                scale(volume // (tier.capacity_lots * RATING_MID**3), r_heat),
            )
            slots = input_slots(data, site.product, site.family)
            tracking = [_tracking(data, supply, site.supplier_for(s), now) for s in slots]
            if tracking:
                supplied = terms.supply_bp * sum(tracking) * site.last_supplied_bp
                adds.add("site", site.id, "supply", scale(supplied // (len(tracking) * BP), r_heat))
        after = sum(
            adds.items.get(("site", site.id, s), 0) for s in ("standing", "volume", "supply")
        )
        month[site.id] = after - before
    return month


def _tracking(data: GameData, supply: Supply, supplier_id: int | None, now: EraNow) -> int:
    supplier = None if supplier_id is None else supply.supplier(supplier_id)
    if supplier is None:
        return 0
    if supplier.node_kind == "precursor":
        return now.terms(supplier.node).tracking  # PL-M12: the month's, after its controls
    cat = data.reagent_categories.by_key(supplier.node)
    return 0 if cat is None else cat.tracking


def named_this_month(logistics: Logistics, turn: int) -> list[ShipmentResult]:
    """The named results resolved this month, by id. PL-M5c: results are kept sorted by id,
    not in the order they resolve, so every one is read (this month's need not be last)."""
    return [res for res in logistics.results if res.resolved_turn == turn]


def lost_share_bp(res: ShipmentResult) -> int:
    """The share of a named shipment lost: all of a seizure, the lost share of a partial."""
    if res.outcome == "seized":
        return BP
    if res.outcome != "partly_seized":
        return 0
    if res.kind == "cash":
        return BP * res.lost_cents // res.cents if res.cents > 0 else 0
    return BP * res.lost_lots // res.lots if res.lots > 0 else 0


def lost_value_cents(res: ShipmentResult) -> int:
    """The value a named shipment lost (cash lost, or the cargo's value times its share)."""
    if res.kind == "cash":
        return res.lost_cents if res.outcome == "partly_seized" else res.cents
    return res.value_cents * lost_share_bp(res) // BP


def _used_share_bp(route: OpenRoute) -> int:
    """The share of a route's capacity used this month: the larger of its lots' and its
    cash's share (a ratio, in basis points)."""
    lots = 0
    if route.last_capacity_lots > 0:
        lots = BP * min(route.last_lots, route.last_capacity_lots) // route.last_capacity_lots
    carried = 0
    if route.last_cash_capacity_cents > 0:
        carried = (
            BP
            * min(route.last_cash_cents, route.last_cash_capacity_cents)
            // route.last_cash_capacity_cents
        )
    return max(lots, carried)


def route_sources(
    state: CoreState, data: GameData, adds: _Adds, named: list[ShipmentResult]
) -> dict[int, int]:
    """Each open route's standing, volume, flow-loss and named-shipment terms; returns each
    route's month."""
    terms = data.balance.heat.route
    logistics = state.sub(Logistics)
    month: dict[int, int] = {}
    for route in logistics.routes:
        rid = route.route_id
        before = adds.total("route", rid)
        rdef = route_def(data, rid)
        method = data.routes.method(rdef.method)
        assert method is not None
        adds.add("route", rid, "standing", method.heat * terms.standing_bp)
        if route.last_turn == state.turn:
            share = _used_share_bp(route)
            risk = BP + round(terms.risk_weight * route.last_risk_bp)
            volume = terms.volume_bp * share * method.heat * risk
            adds.add("route", rid, "volume", volume // (BP * RATING_MID * BP))
            if route.last_lots > 0:
                lost = terms.flow_loss_bp * PERCENT * route.last_lost_lots // route.last_lots
                adds.add("route", rid, "flow_losses", lost)
        for res in named:
            if res.route_id != rid:
                continue
            if res.outcome == "seized":
                adds.add("route", rid, "seizures", terms.seized_bp)
            elif res.outcome == "partly_seized":
                adds.add("route", rid, "seizures", terms.partial_bp * lost_share_bp(res) // BP)
            elif res.outcome == "delayed":
                adds.add("route", rid, "delays", terms.delayed_bp)
        month[rid] = adds.total("route", rid) - before
    return month


def crew_sources(
    state: CoreState,
    data: GameData,
    view: OrgView,
    adds: _Adds,
    site_month: Mapping[int, int],
    route_month: Mapping[int, int],
) -> None:
    """Each site's and route's month, times `crew_share_bp`, split among the members who work
    it by role weight (the leader's root crew included)."""
    share = data.balance.heat.crew_share_bp
    members = state.sub(Members)
    sites = _workers(site_of_members(state, view), members, data.balance.supply.role_weight)
    for site_id, workers in sorted(sites.items()):
        for pid, pts in _split(site_month.get(site_id, 0) * share // BP, workers):
            adds.add("person", pid, "site_work", pts)
    routes = _workers(route_of_members(state, view), members, data.balance.logistics.role_weight)
    for route_id, workers in sorted(routes.items()):
        for pid, pts in _split(route_month.get(route_id, 0) * share // BP, workers):
            adds.add("person", pid, "route_work", pts)


def plaza_sources(state: CoreState, data: GameData, view: OrgView, adds: _Adds) -> None:
    """Each held or claimed plaza, in id order, on the members working it, split by role
    weight; its holder carries `holder_extra_bp` more (Reece's decision 1)."""
    terms = data.balance.heat.plaza
    terr = state.sub(Territory)
    members = state.sub(Members)
    council = state.sub(Council)
    workers = _workers(plaza_of_members(terr, view), members, data.balance.territory.role_weight)
    active = set(members.active_ids(PLAYER_ORG_ID))
    for hold in terr.holds:
        plaza = plaza_by_id(data, hold.plaza_id)
        assert plaza is not None
        here = workers.get(hold.plaza_id, [])
        parts: list[tuple[str, int]] = [
            ("plaza", terms.claim_bp if hold.claim else terms.held_bp[plaza.kind]),
            ("contested", terms.contested_bp if hold.contested else 0),
            ("heavy_tax", terms.heavy_tax_bp if hold.tax_level == terms.heavy_tax_level else 0),
        ]
        below = max(0, terms.low_loyalty_line_bp - hold.loyalty_bp) // PERCENT
        parts.append(("low_loyalty", below * terms.low_loyalty_per_point_bp))
        for source, total in parts:
            for pid, pts in _split(total, here):
                adds.add("person", pid, source, pts)
        holder: PlazaHolder | None = council.holder_at(hold.plaza_id)
        if holder is not None and holder.person_id in active:
            adds.add("person", holder.person_id, "holder", terms.holder_extra_bp)


def spending_sources(
    state: CoreState,
    data: GameData,
    view: OrgView,
    adds: _Adds,
    balances: LedgerBalances,
) -> int:
    """Pay above the market rate, the leader's account's rise above the free line and dirty
    cash bridged this month to buy a front, then the month's lobbying sit-downs; returns the
    leader's account for the mark."""
    terms = data.balance.heat
    members = state.sub(Members)
    for e in members.employments:
        if e.entity_id != PLAYER_ORG_ID or not e.counts_as_staff:
            continue
        person = members.person(e.person_id)
        if person is None or person.founding_member:
            continue
        market = market_pay_cents(data.balance, person)
        if market <= 0 or e.salary_cents <= market:
            continue
        lead = terms.spending.pay_lead_bp * PERCENT * (e.salary_cents - market)
        adds.add("person", person.id, "pay", lead // (market * 10))  # per 10 points above
    account = balance_of(balances, LEADER_ACCOUNT)
    leader = leader_of(view)
    if leader is None:
        return account
    heat = state.sub(Heat)
    over = account - heat.leader_mark_cents - terms.spending.leader_free_cents
    if heat.started and over > 0:
        adds.add("person", leader, "spending", terms.spending.leader_bp * over // CENTS_10K)
    bridged = sum(
        f.dirty_paid_cents for f in state.sub(Books).fronts if f.opened_turn == state.turn
    )
    adds.add("person", leader, "purchases", terms.spending.mixed_purchase_bp * bridged // CENTS_10K)
    used = state.sub(Council).sitdowns_used
    if heat.started and used > heat.sitdowns_seen:
        adds.add(
            "person", leader, "sitdowns", (used - heat.sitdowns_seen) * terms.leader.sitdown_bp
        )
    held = state.sub(Sitdowns).opened_in(state.turn)  # PL-M15: with anyone outside the council
    if held:
        adds.add("person", leader, "sitdowns", held * terms.leader.sitdown_bp)
    return account


def press_sources(
    state: CoreState, data: GameData, adds: _Adds, named: list[ShipmentResult]
) -> tuple[int, ...]:
    """The month's named seizures (by value lost), front audits, plazas newly contested and
    crews that split away; returns the plazas now contested, for the mark."""
    terms = data.balance.heat.press
    heat = state.sub(Heat)
    lost = sum(lost_value_cents(r) for r in named if r.outcome in SEIZED)
    adds.add("press", PRESS_ID, "seizures", terms.seized_bp * lost // CENTS_10K)
    audits = sum(1 for f in state.sub(Books).fronts if f.last_turn == state.turn and f.last_audited)
    adds.add("press", PRESS_ID, "audits", audits * terms.audit_bp)
    contested = tuple(h.plaza_id for h in state.sub(Territory).holds if h.contested)
    if heat.started:
        new = len(set(contested) - set(heat.contested_seen))
        adds.add("press", PRESS_ID, "contested", new * terms.contested_bp)
    splits = sum(1 for s in state.sub(Council).splinters if s.split_turn == state.turn - 1)
    adds.add("press", PRESS_ID, "splits", splits * terms.split_bp)
    return contested


def harm_sources(state: CoreState, data: GameData, adds: _Adds) -> None:
    """PL-M7d: the markets' harm adds press attention, and site heat on the player's sites
    making a heavy-cut opioid by the player's share (`plaza.sim.quality`)."""
    adds.add("press", PRESS_ID, "harm", harm_press_bp(state, data))
    for site_id, points in sorted(harm_site_heat(state, data).items()):
        adds.add("site", site_id, "harm", points)


def seizure_effects(
    state: CoreState, data: GameData, named: list[ShipmentResult]
) -> tuple[list[Effect], list[LogItem]]:
    """Each named seizure costs control and loyalty in every held plaza on its route's path,
    times the share lost (question 6)."""
    terms = data.balance.heat.effects
    terr = state.sub(Territory)
    effects: list[Effect] = []
    logs: list[LogItem] = []
    for res in named:
        share = lost_share_bp(res)
        if share <= 0:
            continue
        rdef = route_def(data, res.route_id)
        for key in rdef.path:
            plaza = data.world.plaza(key)
            hold = None if plaza is None else terr.hold(plaza.id)
            if plaza is None or hold is None or not hold.held:
                continue
            control = terms.seizure_control_bp * share // BP
            loyalty = terms.seizure_loyalty_bp * share // BP
            effects.append(Effect.of(PLAZA_CONTROL, plaza.id, delta_bp=-control))
            effects.append(Effect.of(PLAZA_LOYALTY, plaza.id, delta_bp=-loyalty))
            logs.append(
                log_item(
                    state.turn,
                    "seizure_cost_control",
                    "plaza",
                    plaza.id,
                    route=rdef.name,
                    plaza=plaza.name,
                )
            )
    return effects, logs


# --- the organisation (question 3) ----------------------------------------------------------


@dataclass(frozen=True, slots=True)
class OrganisationTerms:
    """The roll-up's terms in basis points; `value` is their sum within 0-10,000."""

    leader: int
    people: int
    sites: int
    routes: int
    fronts: int
    cash: int
    press: int

    @property
    def raw(self) -> int:
        return (
            self.leader + self.people + self.sites + self.routes + self.fronts + self.cash
            + self.press
        )  # fmt: skip

    @property
    def value(self) -> int:
        return min(BP, max(0, self.raw))

    def items(self) -> tuple[tuple[str, int], ...]:
        return (
            ("leader", self.leader),
            ("people", self.people),
            ("sites", self.sites),
            ("routes", self.routes),
            ("fronts", self.fronts),
            ("cash", self.cash),
            ("press", self.press),
        )


def _peak_and_mean(values: list[int]) -> int:
    if not values:
        return 0
    return (max(values) + sum(values) // len(values)) // 2


def front_exposure_bp(books: Books) -> int:
    """The fronts' exposure weighted by what each laundered last month; the plain mean when
    none laundered."""
    fronts = books.fronts
    if not fronts:
        return 0
    taken = sum(f.last_taken_cents for f in fronts)
    if taken > 0:
        return sum(f.exposure_bp * f.last_taken_cents for f in fronts) // taken
    return sum(f.exposure_bp for f in fronts) // len(fronts)


def organisation_terms(
    state: CoreState, data: GameData, dirty_cash_cents: int, view: OrgView | None = None
) -> OrganisationTerms:
    terms = data.balance.heat.organisation
    heat = state.sub(Heat)
    view = view if view is not None else _org_view(state)
    leader = leader_of(view)
    people = sorted(
        (r.value() for r in heat.of_level("person") if r.target_id != leader), reverse=True
    )[: terms.top_people]
    people_mean = sum(people) // len(people) if people else 0
    sites = [r.value() for r in heat.of_level("site")]
    routes = [r.value() for r in heat.of_level("route")]
    over = max(0, dirty_cash_cents - terms.cash_floor_cents)
    return OrganisationTerms(
        leader=terms.leader_bp * (0 if leader is None else heat.value("person", leader)) // BP,
        people=terms.people_bp * people_mean // BP,
        sites=terms.sites_bp * _peak_and_mean(sites) // BP,
        routes=terms.routes_bp * _peak_and_mean(routes) // BP,
        fronts=terms.front_max_bp * front_exposure_bp(state.sub(Books)) // BP,
        cash=min(terms.cash_max_bp, terms.cash_bp_per_100k * over // CENTS_100K),
        press=terms.press_max_bp * heat.value("press", PRESS_ID) // BP,
    )


def _org_view(state: CoreState) -> OrgView:
    from plaza.sim.structure import org_view

    return org_view(state)


def organisation_heat(state: CoreState, data: GameData, balances: LedgerBalances) -> int:
    """The organisation's heat now, exact (kept inside the engine for PL-M5b)."""
    return organisation_terms(state, data, dirty_cash_of(balances)).value


# --- plazas (question 4) --------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class PlazaHeatTerms:
    site: int  # the hottest site in the plaza
    people: int  # the mean of the members working it
    route: int  # the hottest open route through it

    def value(self, terms: HeatBalance) -> int:
        w = terms.plaza_heat
        total = w.site_bp * self.site + w.people_bp * self.people + w.route_bp * self.route
        return min(BP, total // BP)

    def parts(self, terms: HeatBalance) -> tuple[tuple[str, int], ...]:
        w = terms.plaza_heat
        return (
            ("sites", w.site_bp * self.site // BP),
            ("people", w.people_bp * self.people // BP),
            ("routes", w.route_bp * self.route // BP),
        )


def plaza_heat_terms(
    state: CoreState, data: GameData, view: OrgView | None = None
) -> dict[int, PlazaHeatTerms]:
    """Each held or claimed plaza's heat terms."""
    heat = state.sub(Heat)
    terr = state.sub(Territory)
    view = view if view is not None else _org_view(state)
    ids = {h.plaza_id for h in terr.holds}
    site_max: dict[int, int] = {}
    for site in state.sub(Supply).sites:
        v = heat.value("site", site.id)
        site_max[site.plaza_id] = max(site_max.get(site.plaza_id, 0), v)
    people: dict[int, list[int]] = {}
    for pid, plaza_id in plaza_of_members(terr, view).items():
        people.setdefault(plaza_id, []).append(heat.value("person", pid))
    route_max: dict[int, int] = {}
    for route in state.sub(Logistics).routes:
        v = heat.value("route", route.route_id)
        for key in route_def(data, route.route_id).path:
            plaza = data.world.plaza(key)
            if plaza is not None:
                route_max[plaza.id] = max(route_max.get(plaza.id, 0), v)
    out: dict[int, PlazaHeatTerms] = {}
    for pid in sorted(ids):
        here = people.get(pid, [])
        out[pid] = PlazaHeatTerms(
            site=site_max.get(pid, 0),
            people=sum(here) // len(here) if here else 0,
            route=route_max.get(pid, 0),
        )
    return out


def heat_pressure_bp(state: CoreState, data: GameData, view: OrgView) -> dict[int, int]:
    """The control pressure heat adds in each held or claimed plaza: `pressure_bp` by its
    band (question 2: the band, so control's Explain stays exact)."""
    terms = data.balance.heat
    return {
        pid: terms.feeds.pressure_bp[band_of(terms, t.value(terms))]
        for pid, t in plaza_heat_terms(state, data, view).items()
    }


# --- the council's term (PL-M6's hook) ------------------------------------------------------


@dataclass(frozen=True, slots=True)
class BandHeat:
    """`CouncilHeat`: the points of the organisation's band, as the month's heat phase
    computed it."""

    def points(self, state: CoreState, data: GameData, holder: PlazaHolder) -> float:
        terms = data.balance.heat
        points = float(terms.feeds.council_points[band_of(terms, state.sub(Heat).org_bp)])
        return points + custody_points(state, data)


def custody_points(state: CoreState, data: GameData) -> float:
    """PL-M5b sub-task 10: every holder's confidence target moves by `custody.confidence_points`
    while the leader is in custody (0 otherwise)."""
    from plaza.sim.agency_state import Enforcement

    if not state.sub(Enforcement).in_custody:
        return 0.0
    return data.balance.agency.custody.confidence_points


BAND_HEAT: Final = BandHeat()


def council_heat_band(state: CoreState, data: GameData) -> str:
    return band_name(data.balance.heat, state.sub(Heat).org_bp)


# --- informant risk (PL-M1b's hidden value) -------------------------------------------------


def heat_informant_drift(state: CoreState, data: GameData) -> CoreState:
    """A member whose heat is above `informant_line_bp` gains `informant_drift x (H - line) /
    (10,000 - line)` informant risk (0.2 a month at heat 100), clamped to 1-20. No draw; it
    never falls here; nothing shows it."""
    feeds = data.balance.heat.feeds
    heat = state.sub(Heat)
    members = state.sub(Members)
    moved = []
    for record in heat.of_level("person"):
        over = record.value() - feeds.informant_line_bp
        person = members.person(record.target_id)
        if over <= 0 or person is None:
            continue
        risk = person.hidden[INFORMANT_RISK] + feeds.informant_drift * over / (
            BP - feeds.informant_line_bp
        )
        moved.append(replace(person, hidden=person.hidden.updated({INFORMANT_RISK: risk})))
    if not moved:
        return state
    by_id = {p.id: p for p in members.people} | {p.id: p for p in moved}
    people = tuple(by_id[k] for k in sorted(by_id))
    return state.with_sub(replace(members, people=people))


# --- the phase ------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class HeatOutcome:
    state: CoreState
    entries: tuple[LedgerEntry, ...]
    log: tuple[LogItem, ...]


def subject_name(state: CoreState, data: GameData, record: HeatRecord) -> str:
    if record.level == "person":
        person = state.sub(Members).person(record.target_id)
        return "" if person is None else f"{person.first_name} {person.last_name}".strip()
    if record.level == "site":
        site = state.sub(Supply).site(record.target_id)
        if site is None:
            return ""
        plaza = plaza_by_id(data, site.plaza_id)
        where = "" if plaza is None else f" in {plaza.name}"
        return f"{product_of(data, site.product).name} site{where}"
    if record.level == "route":
        return route_def(data, record.target_id).name
    return "the press"


def _band_logs(
    state: CoreState, data: GameData, before: Mapping[tuple[str, int], int], heat: Heat
) -> list[LogItem]:
    terms = data.balance.heat
    logs: list[LogItem] = []
    for record in heat.records:
        old = band_of(terms, before.get(record.key, 0))
        new = band_of(terms, record.value())
        if old == new:
            continue
        logs.append(
            log_item(
                state.turn,
                "heat_band_up" if new > old else "heat_band_down",
                record.level,
                record.target_id,
                subject=subject_name(state, data, record),
                band=BAND_NAMES[new],
            )
        )
    return logs


def _trend_mean(mean_bp: int, value_bp: int, months: int) -> int:
    return (
        mean_bp + (value_bp - mean_bp) // months
        if value_bp >= mean_bp
        else (mean_bp - (mean_bp - value_bp) // months)
    )


def heat_month(
    state: CoreState,
    data: GameData,
    view: OrgView,
    balances: LedgerBalances,
    relief: Iterable[HeatRelief] = RELIEF,
) -> HeatOutcome:
    """The heat phase's body (sub-tasks 4 and 5): decay, then the month's sources as effects
    in order, then the seizures' control and loyalty effects, then the organisation's figure
    and the month's log lines. Nothing draws."""
    terms = data.balance.heat
    registry = heat_effects(terms)
    heat = sync_records(state.sub(Heat), state)
    before = {r.key: r.value() for r in heat.records}
    records = []
    for r in heat.records:
        share = terms.press.decay_bp if r.level == "press" else decay_share_bp(terms, r.value())
        records.append(replace(decayed(r, share), prev_bp=r.value(), last_turn=state.turn))
    heat = replace(heat, records=tuple(records))
    state = state.with_sub(heat)
    adds = _Adds()
    named = named_this_month(state.sub(Logistics), state.turn)
    site_month = site_sources(state, data, adds)
    route_month = route_sources(state, data, adds, named)
    crew_sources(state, data, view, adds, site_month, route_month)
    plaza_sources(state, data, view, adds)
    account = spending_sources(state, data, view, adds, balances)
    contested = press_sources(state, data, adds, named)
    harm_sources(state, data, adds)  # PL-M7d
    leader = leader_of(view)
    gained = state.sub(Organisation).background == terms.leader.gain_background
    effects: list[Effect] = []
    for (level, target, source), points in adds.items.items():
        if gained and level == "person" and target == leader:
            points = points * terms.leader.enforcer_gain_bp // BP
        effects.append(heat_effect(level, target, source, points))
    for provider in relief:
        for record in state.sub(Heat).records:
            if record.level == "press":
                continue
            amount = provider.relief(state, data, record)
            if amount > 0:
                effects.append(
                    heat_effect(record.level, record.target_id, provider.source, -amount)
                )
    plaza_fx, logs = seizure_effects(state, data, named)
    state = registry.apply(state, (*effects, *plaza_fx))
    heat = state.sub(Heat)
    heat = replace(
        heat,
        records=tuple(
            replace(r, mean_bp=_trend_mean(r.mean_bp, r.value(), terms.trend_months))
            if heat.started
            else replace(r, mean_bp=r.value())
            for r in heat.records
        ),
    )
    state = state.with_sub(heat)
    org = organisation_terms(state, data, dirty_cash_of(balances), view).value
    org_logs: list[LogItem] = []
    if heat.started and band_of(terms, org) != band_of(terms, heat.org_bp):
        org_logs.append(
            log_item(
                state.turn,
                "heat_org_band",
                "heat",
                PLAYER_ORG_ID,
                band=band_name(terms, org),
                direction="up" if org > heat.org_bp else "down",
            )
        )
    heat = replace(
        heat,
        org_prev_bp=heat.org_bp,
        org_bp=org,
        org_mean_bp=_trend_mean(heat.org_mean_bp, org, terms.trend_months) if heat.started else org,
        leader_mark_cents=account,
        contested_seen=contested,
        last_turn=state.turn,
        started=True,
    )
    state = state.with_sub(heat)
    logs = [*_band_logs(state, data, before, heat), *org_logs, *logs]
    return HeatOutcome(state, (), tuple(logs))


def mark_sitdowns(state: CoreState) -> CoreState:
    """After the council's phase: the sit-downs counted so far, so the next heat phase adds
    only the ones used since (the council resets its count each year)."""
    heat = state.sub(Heat)
    used = state.sub(Council).sitdowns_used
    return (
        state if heat.sitdowns_seen == used else state.with_sub(replace(heat, sitdowns_seen=used))
    )


# --- KPIs -----------------------------------------------------------------------------------

ORG_HEAT_BAND_KPI: Final = "org_heat_band"
PRESS_BAND_KPI: Final = "press_band"
HOT_PEOPLE_KPI: Final = "hot_people"
HOT_SITES_KPI: Final = "hot_sites"
HOT_ROUTES_KPI: Final = "hot_routes"


class HeatKpis:
    """A `KpiProvider`: bands only (0 low to 4 extreme) and counts at high or above."""

    key = "heat"

    def __init__(self, data: GameData) -> None:
        self._data = data

    def kpis(self, state: CoreState, entity_id: int) -> Mapping[str, KpiValue]:
        terms = self._data.balance.heat
        heat = state.sub(Heat)

        def hot(level: str) -> int:
            return sum(1 for r in heat.of_level(level) if band_of(terms, r.value()) >= HIGH_BAND)

        return {
            ORG_HEAT_BAND_KPI: band_of(terms, heat.org_bp),
            PRESS_BAND_KPI: band_of(terms, heat.value("press", PRESS_ID)),
            HOT_PEOPLE_KPI: hot("person"),
            HOT_SITES_KPI: hot("site"),
            HOT_ROUTES_KPI: hot("route"),
        }

"""The agency (PL-M5b sub-tasks 2-4; ADR PL-0006; spec 13.2): its budget, pressure, priorities
and capability levels, the dated shocks that move them, the political cycle, and the
December target table that opens cases.

Each month the shocks dated up to this month that the agency answers apply once (their
responses live in `agencies.yaml`); stored pressure decays and rises with press attention.
Each December the budget moves (growth, pressure, the cycle and one noise draw), research
points accrue by budget and weight, levels rise at their thresholds, and the target table
scores every candidate and opens cases up to the year's capacity. The December draws are on
row 25 `agency`, key `(agency_id, year)`, in a fixed order: the budget's noise, then one
noise per candidate in the table's order. Nothing else here draws.

Hidden values (budget, pressure, points, utilities) never leave the engine: views read
bands, levels, shares and attention only (`plaza.sim.agency_views`).
"""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Mapping
from dataclasses import dataclass, replace
from typing import Final

import numpy as np
from simcore.kernel.calendar import turn_to_ym
from simcore.kernel.log import LogItem
from simcore.kernel.rng import RngFactory
from simcore.state import CoreState

from plaza.sim import world
from plaza.sim.abroad import targets_abroad
from plaza.sim.agency_data import BP
from plaza.sim.agency_state import (
    NONE,
    TARGETED,
    WATCHED,
    AgencyState,
    AppliedShock,
    CapabilityState,
    Enforcement,
    TargetRow,
)
from plaza.sim.books_state import Books
from plaza.sim.council_state import Council
from plaza.sim.data_models import GameData
from plaza.sim.heat_state import PRESS_ID, Heat
from plaza.sim.logistics import route_def
from plaza.sim.logistics_state import Logistics
from plaza.sim.members import Members
from plaza.sim.rivals_state import Rivals
from plaza.sim.state import PLAYER_ORG_ID, SaveInfo
from plaza.sim.supply import log_item, tier_of
from plaza.sim.supply_state import Supply
from plaza.sim.world_data import Agency

HUNDREDTHS: Final = 100  # tunable-exempt: the budget is kept in hundredths of the index
DECEMBER: Final = 12  # tunable-exempt: the agency's year closes in December (PL-0006 section 2)
KIND_ORDER: Final = ("organisation", "person", "site", "route", "front", "rival")  # PL-M7a
TERMS: Final = ("own_heat", "org_heat", "press", "size", "priority", "political", "intel", "war")
# PL-M7b: `war` is utility points (bp) directly, weight `BP`: `conflict.agency`'s
# `war_utility_bp` while the organisation is at war, plus `all_out_utility_bp` while any of
# its wars is all-out on either side.


def agency_def(data: GameData) -> Agency:
    """The v1 agency (PL-0011 question 3: one)."""
    return data.agencies.agencies[0]


def _who(data: GameData) -> dict[str, str]:
    """PL-M14b: Europe's agency names itself in its lines; the FND's lines stay v1's."""
    return {"agency": agency_def(data).name} if data.is_abroad else {}


def ym_of(state: CoreState, turn: int | None = None) -> tuple[int, int]:
    return turn_to_ym(state.turn if turn is None else turn, state.meta.start_ym)


def difficulty_terms(state: CoreState, data: GameData) -> tuple[int, int]:
    """(budget_bp, approach_bp) for the save's difficulty; the boss's when it is unknown."""
    terms = data.balance.agency.difficulty
    d = terms.get(state.sub(SaveInfo).difficulty) or terms.get(data.scenarios.default_difficulty)
    return (BP, BP) if d is None else (d.budget_bp, d.approach_bp)


def level_of(data: GameData, points: int) -> int:
    """The capability level 0-5 whose threshold `points` has reached."""
    return bisect_right(data.balance.agency.research.thresholds, points) - 1


def effective_budget_c(state: CoreState, data: GameData) -> int:
    """The budget the agency acts on: the stored budget times the difficulty (question 12)."""
    budget_bp, _ = difficulty_terms(state, data)
    return state.sub(AgencyState).budget_c * budget_bp // BP


def cycle_year(data: GameData, year: int) -> int:
    cycle = agency_def(data).cycle
    return (year - cycle.anchor_year) % cycle.years


def effective_pressure_bp(state: CoreState, data: GameData) -> int:
    """Stored pressure plus the political cycle's last-year term, within 0-10,000."""
    ag = state.sub(AgencyState)
    cycle = agency_def(data).cycle
    extra = (
        cycle.last_year_pressure_bp if cycle_year(data, ym_of(state)[0]) == cycle.years - 1 else 0
    )
    return min(BP, ag.pressure_bp + extra)


# --- the start ------------------------------------------------------------------------------


def ensure_agency(state: CoreState, data: GameData) -> CoreState:
    """The agency at its data's start (a new game, or a save from before PL-M5b)."""
    ag = state.sub(AgencyState)
    if ag.started:
        return state
    a = agency_def(data)
    thresholds = data.balance.agency.research.thresholds
    caps = tuple(
        CapabilityState(c.key, c.start_level, thresholds[c.start_level]) for c in a.capabilities
    )
    ag = replace(
        ag,
        agency_id=a.id,
        budget_c=a.budget_index * HUNDREDTHS,
        budget_prev_c=a.budget_index * HUNDREDTHS,
        priorities=tuple((p.product, p.level_bp) for p in a.priorities),
        capabilities=caps,
        started=True,
    )
    state = state.with_sub(ag)
    enf = state.sub(Enforcement)
    if not enf.started:
        state = state.with_sub(replace(enf, started=True))
    return state


# --- shocks (sub-task 3) --------------------------------------------------------------------


def apply_shocks(
    state: CoreState, data: GameData, rng: RngFactory | None = None
) -> tuple[CoreState, list[LogItem]]:
    """Each shock the agency answers, dated up to this month and not yet applied, in the
    responses' order; then, in the generated years (PL-M13), each generated entry due and not
    yet applied, in date order (`plaza.sim.world`). Without `rng` only dated shocks apply."""
    a = agency_def(data)
    ag = state.sub(AgencyState)
    now = ym_of(state)
    logs: list[LogItem] = []
    for response in a.responses:
        shock = data.policy_shocks.shock(response.shock)
        if shock is None or ag.applied(shock.id) or tuple(shock.ym) > now:
            continue
        ag = _answer(
            ag,
            data,
            state.turn,
            shock.id,
            Answer(
                response.budget_bp,
                response.pressure_bp,
                tuple(response.points.items()),
                tuple((c.product, c.by_bp) for c in response.levels),
                response.era,
            ),
        )
        logs.append(
            log_item(
                state.turn, "agency_shock", "agency", ag.agency_id, shock=shock.id, **_who(data)
            )
        )
    if rng is not None:
        for e in world.entries_due(rng, data, state.meta.start_ym, now):
            if ag.applied(e.id) or not (e.budget_bp or e.pressure_bp or e.points or e.levels):
                continue
            answer = Answer(e.budget_bp, e.pressure_bp, e.points, e.levels, None)
            ag = _answer(ag, data, state.turn, e.id, answer)
            logs.append(
                log_item(
                    state.turn, "agency_shock", "agency", ag.agency_id, shock=e.id, title=e.title
                )
            )
    return state.with_sub(ag), logs


@dataclass(frozen=True, slots=True)
class Answer:
    """What one dated shock or generated entry does to the agency (PL-M5b sub-task 3)."""

    budget_bp: int
    pressure_bp: int
    points: tuple[tuple[str, int], ...]
    levels: tuple[tuple[str, int], ...]  # (product, by_bp)
    era: str | None


def _answer(ag: AgencyState, data: GameData, turn: int, shock_id: str, a: Answer) -> AgencyState:
    budget = ag.budget_c + ag.budget_c * a.budget_bp // BP
    points = dict(a.points)
    caps = []
    for c in ag.capabilities:
        pts = c.points + points.get(c.key, 0)
        caps.append(replace(c, points=pts, level=max(c.level, level_of(data, pts))))
    prios = dict(ag.priorities)
    for product, by_bp in a.levels:  # PL-M7c: each level on its own, clamped to 0-10,000
        prios[product] = max(0, min(BP, prios.get(product, 0) + by_bp))
    return replace(
        ag,
        budget_c=budget,
        pressure_bp=min(BP, ag.pressure_bp + a.pressure_bp),
        capabilities=tuple(caps),
        priorities=tuple(sorted(prios.items(), key=lambda kv: _product_order(data, kv[0]))),
        era=a.era or ag.era,
        shocks=(*ag.shocks, AppliedShock(shock_id, turn)),
    )


def _product_order(data: GameData, key: str) -> int:
    product = data.products.product(key)
    return 0 if product is None else product.id


# --- pressure -------------------------------------------------------------------------------


def pressure_month(state: CoreState, data: GameData) -> CoreState:
    """Stored pressure decays and rises with the press index (spec 14)."""
    terms = data.balance.agency.pressure
    ag = state.sub(AgencyState)
    press = state.sub(Heat).value("press", PRESS_ID)
    p = ag.pressure_bp - ag.pressure_bp * terms.decay_bp // BP + terms.press_bp * press // BP
    return state.with_sub(replace(ag, pressure_prev_bp=ag.pressure_bp, pressure_bp=min(BP, p)))


# --- December: budget and research ----------------------------------------------------------


def agency_gen(rng: RngFactory, turn: int, agency_id: int, year: int) -> np.random.Generator:
    """The one call site of row 25 `agency` (PL-0009: key `(agency_id, year)`)."""
    return rng.stream(turn, "agency", agency_id, year)


def _uniform_bp(gen: np.random.Generator, width_bp: int) -> int:
    """A uniform within +/- `width_bp` (one draw)."""
    u = float(gen.random())
    return round((2 * u - 1) * width_bp)


def budget_growth_bp(state: CoreState, data: GameData, noise_bp: int) -> int:
    """The year's budget growth: growth, pressure, the cycle's first year and the noise."""
    terms = data.balance.agency.budget
    cycle = agency_def(data).cycle
    first = cycle.first_year_budget_bp if cycle_year(data, ym_of(state)[0]) == 0 else 0
    return (
        terms.growth_bp
        + terms.pressure_bp * effective_pressure_bp(state, data) // BP
        + first
        + noise_bp
    )


def december_budget(
    state: CoreState, data: GameData, gen: np.random.Generator
) -> tuple[CoreState, list[LogItem]]:
    """The budget moves; research points accrue by budget and weight; levels rise."""
    terms = data.balance.agency
    ag = state.sub(AgencyState)
    growth = budget_growth_bp(state, data, _uniform_bp(gen, terms.budget.noise_bp))
    budget = max(terms.budget.floor * HUNDREDTHS, ag.budget_c + ag.budget_c * growth // BP)
    ag = replace(ag, budget_prev_c=ag.budget_c, budget_c=budget)
    state = state.with_sub(ag)
    index = effective_budget_c(state, data) // HUNDREDTHS
    logs: list[LogItem] = []
    caps = []
    a = agency_def(data)
    for c in ag.capabilities:
        pts = c.points + index * a.capability(c.key).weight_bp // BP
        level = max(c.level, level_of(data, pts))
        if level > c.level:
            logs.append(
                log_item(
                    state.turn,
                    "agency_capability",
                    "agency",
                    ag.agency_id,
                    capability=c.key,
                    level=level,
                    **_who(data),
                )
            )
        caps.append(replace(c, points=pts, level=level))
    return state.with_sub(replace(ag, capabilities=tuple(caps))), logs


# --- December: the target table (sub-task 4) ------------------------------------------------


@dataclass(frozen=True, slots=True)
class Candidate:
    kind: str
    target_id: int
    terms: tuple[tuple[str, int], ...]  # each 0-10,000, in TERMS order
    open_case: bool


def _site_products(state: CoreState) -> dict[int, str]:
    return {s.id: s.product for s in state.sub(Supply).sites}


def _route_products(state: CoreState, data: GameData) -> dict[int, tuple[str, ...]]:
    """Each open route's products: every product whose load is not set to none."""
    every = tuple(p.key for p in data.products.products)
    out: dict[int, tuple[str, ...]] = {}
    for r in state.sub(Logistics).routes:  # a product with no load set: all it can carry
        out[r.route_id] = tuple(k for k in every if r.load_of(k) != 0)
    return out


def member_jobs(state: CoreState) -> tuple[dict[int, int], dict[int, int]]:
    """Each active member's site and route, by the units that crew them."""
    from plaza.sim.logistics import route_of_members
    from plaza.sim.structure import org_view
    from plaza.sim.supply_crews import site_of_members

    view = org_view(state)
    return dict(site_of_members(state, view)), dict(route_of_members(state, view))


def prominence_bp(state: CoreState, data: GameData, kind: str, target_id: int) -> int:
    p = data.balance.agency.targets.prominence
    if kind == "organisation":
        return p.organisation_bp
    if kind == "person":
        from plaza.sim.structure import root_leader

        if target_id == root_leader(state):
            return p.leader_bp
        return p.holder_bp if state.sub(Council).holder(target_id) is not None else p.member_bp
    if kind == "site":
        site = state.sub(Supply).site(target_id)
        footprint = 0 if site is None else tier_of(data, site.tier).footprint
        return min(BP, footprint * p.site_per_footprint_bp)
    if kind == "route":
        method = data.routes.method(route_def(data, target_id).method)
        return min(BP, (0 if method is None else method.heat) * p.route_per_heat_bp)
    if kind == "rival":  # PL-M7a: a rival organisation is as prominent as the player's
        return p.organisation_bp
    return p.front_bp


def own_heat_bp(state: CoreState, kind: str, target_id: int) -> int:
    """A target's own heat: the organisation's figure, a record's value, a front's exposure."""
    heat = state.sub(Heat)
    if kind == "organisation":
        return heat.org_bp
    if kind in ("person", "site", "route"):
        return heat.value(kind, target_id)
    if kind == "rival":  # PL-M7a: the rival's own figure
        rival = state.sub(Rivals).rival(target_id)
        return 0 if rival is None else rival.heat_bp
    front = state.sub(Books).front(target_id)
    return 0 if front is None else front.exposure_bp


def candidates(state: CoreState, data: GameData) -> list[Candidate]:
    """Every candidate in the table's order: the organisation, each active member, each site,
    each open route, each front."""
    terms = data.balance.agency.targets
    ag = state.sub(AgencyState)
    enf = state.sub(Enforcement)
    heat = state.sub(Heat)
    members = state.sub(Members).active_ids(PLAYER_ORG_ID)
    size = min(BP, len(members) * BP // terms.size_ref_members)
    press = heat.value("press", PRESS_ID)
    pressure = effective_pressure_bp(state, data)
    sites = _site_products(state)
    routes = _route_products(state, data)
    site_of, route_of = member_jobs(state)
    intel_max = data.balance.agency.informants.intel_max_bp

    def best(products: tuple[str, ...]) -> int:
        return max((ag.priority(p) for p in products), default=0)

    rows: list[tuple[str, int, int]] = [
        ("organisation", PLAYER_ORG_ID, best(tuple(sites.values())))
    ]
    for pid in members:
        prods: tuple[str, ...] = ()
        if pid in site_of and site_of[pid] in sites:
            prods += (sites[site_of[pid]],)
        if pid in route_of:
            prods += routes.get(route_of[pid], ())
        rows.append(("person", pid, best(prods)))
    rows += [("site", sid, ag.priority(prod)) for sid, prod in sorted(sites.items())]
    rows += [("route", rid, best(prods)) for rid, prods in sorted(routes.items())]
    rows += [("front", f.id, 0) for f in state.sub(Books).fronts]
    rival_size: dict[int, int] = {}
    for r in state.sub(Rivals).active():  # PL-M7a: each active rival, appended
        rows.append(("rival", r.id, best(tuple(p for p, _ in r.capacity))))
        rival_size[r.id] = min(BP, r.members * BP // terms.rival_size_ref_members)  # PL-M10
    abroad = targets_abroad(state, data)  # PL-M14b: what stands in Europe is its office's
    rows = [r for r in rows if ((r[0], r[1]) in abroad) == data.is_abroad]
    out = []
    for kind, tid, priority in rows:
        intel = enf.intel_on(kind, tid)
        own = own_heat_bp(state, kind, tid)
        values = (
            own,
            own if kind == "rival" else heat.org_bp,
            press,
            rival_size[tid] if kind == "rival" else size,
            priority,
            pressure * prominence_bp(state, data, kind, tid) // BP,
            0 if intel_max <= 0 else min(BP, intel * BP // intel_max),
            war_term_bp(state, data, kind, tid),  # PL-M7b
        )
        out.append(
            Candidate(
                kind,
                tid,
                tuple(zip(TERMS, values, strict=True)),
                enf.open_on(kind, tid) is not None,
            )
        )
    return out


def war_term_bp(state: CoreState, data: GameData, kind: str, target_id: int) -> int:
    """PL-M7b sub-task 22: the organisation's or a rival's war term (TERMS' note)."""
    from plaza.sim.conflict_state import Conflict

    if kind not in ("organisation", "rival") or not data.balance.conflict.enabled:
        return 0
    terms = data.balance.conflict.agency
    wars = state.sub(Conflict).wars_of(target_id)
    if not wars:
        return 0
    hot = any("all_out" in (w.attacker_intensity, w.defender_intensity) for w in wars)
    return terms.war_utility_bp + (terms.all_out_utility_bp if hot else 0)


def weights(data: GameData) -> Mapping[str, int]:
    t = data.balance.agency.targets
    return {
        "war": BP,  # PL-M7b: utility points directly
        "own_heat": t.own_heat_bp,
        "org_heat": t.org_heat_bp,
        "press": t.press_bp,
        "size": t.size_bp,
        "priority": t.priority_bp,
        "political": t.political_bp,
        "intel": t.intel_bp,
    }


def utility_bp(data: GameData, cand: Candidate, noise_bp: int) -> int:
    w = weights(data)
    base = sum(w[name] * value for name, value in cand.terms) // BP
    penalty = data.balance.agency.targets.open_case_bp if cand.open_case else 0
    return base + noise_bp - penalty


def case_capacity(state: CoreState, data: GameData) -> int:
    """The open cases the year's budget carries, less those already open."""
    per = data.balance.agency.targets.cases_per_100_budget
    carried = effective_budget_c(state, data) * per // (HUNDREDTHS * HUNDREDTHS)
    abroad = targets_abroad(state, data)  # PL-M14b: each agency carries its own cases
    mine = [
        c
        for c in state.sub(Enforcement).open_cases()
        if ((c.kind, c.target_id) in abroad) == data.is_abroad
    ]
    return max(0, carried - len(mine))


def target_table(
    state: CoreState, data: GameData, gen: np.random.Generator
) -> tuple[TargetRow, ...]:
    """The year's table: every candidate's utility (one noise draw each, in order) and
    attention; `case_id` is filled when a case opens."""
    terms = data.balance.agency.targets
    rows = []
    for cand in candidates(state, data):
        u = utility_bp(data, cand, _uniform_bp(gen, terms.noise_bp))
        attention = (
            TARGETED if u >= terms.open_line_bp else WATCHED if u >= terms.warn_line_bp else NONE
        )
        rows.append(TargetRow(cand.kind, cand.target_id, attention, None, u, cand.terms))
    return tuple(rows)


def chosen(state: CoreState, data: GameData, rows: tuple[TargetRow, ...]) -> list[TargetRow]:
    """The rows that open a case: at or above the open line with no case open on them, best
    first (ties by kind order, then id), up to capacity."""
    line = data.balance.agency.targets.open_line_bp
    enf = state.sub(Enforcement)
    eligible = [
        r for r in rows if r.utility_bp >= line and enf.open_on(r.kind, r.target_id) is None
    ]
    eligible.sort(key=lambda r: (-r.utility_bp, KIND_ORDER.index(r.kind), r.target_id))
    return eligible[: case_capacity(state, data)]


def target_name(state: CoreState, data: GameData, kind: str, target_id: int) -> str:
    """A target's display name (outcomes and warnings name what, never how)."""
    if kind == "organisation":
        from plaza.sim.state import Organisation

        return state.sub(Organisation).name or "the organisation"
    if kind == "person":
        person = state.sub(Members).person(target_id)
        return "" if person is None else f"{person.first_name} {person.last_name}".strip()
    if kind == "site":
        site = state.sub(Supply).site(target_id)
        if site is None:
            return f"site {target_id}"
        plaza = next((p for p in data.plazas.plazas if p.id == site.plaza_id), None)
        product = data.products.product(site.product)
        where = "" if plaza is None else f" in {plaza.name}"
        return f"{'' if product is None else product.name} site{where}".strip()
    if kind == "route":
        return route_def(data, target_id).name
    if kind == "rival":  # PL-M7a
        rival = state.sub(Rivals).rival(target_id)
        return f"rival {target_id}" if rival is None else rival.name
    front = state.sub(Books).front(target_id)
    return f"front {target_id}" if front is None else f"front {front.id}"


# --- the phase's agency part ----------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class AgencyMonth:
    state: CoreState
    log: tuple[LogItem, ...]
    opened: tuple[TargetRow, ...]  # December's choices, for the cases to open


def agency_month(state: CoreState, rng: RngFactory, data: GameData) -> AgencyMonth:
    """Shocks, pressure, and in December the budget, research and target table."""
    state = ensure_agency(state, data)
    # PL-M14b: the generated entries after 2025 are the FND's; Europe's office has no share
    state, logs = apply_shocks(state, data, None if data.is_abroad else rng)
    state = pressure_month(state, data)
    opened: tuple[TargetRow, ...] = ()
    year, month = ym_of(state)
    if month == DECEMBER:
        ag = state.sub(AgencyState)
        gen = agency_gen(rng, state.turn, ag.agency_id, year)
        state, more = december_budget(state, data, gen)
        logs += more
        rows = target_table(state, data, gen)
        opened = tuple(chosen(state, data, rows))
        for r in rows:
            if r.attention >= WATCHED and r.kind != "rival":  # PL-M7a: rivals' is World news
                logs.append(
                    log_item(
                        state.turn,
                        "agency_attention",
                        r.kind,
                        r.target_id,
                        subject=target_name(state, data, r.kind, r.target_id),
                        **_who(data),
                    )
                )
        state = state.with_sub(replace(state.sub(AgencyState), targets=rows, targets_year=year))
    ag = state.sub(AgencyState)
    return AgencyMonth(state.with_sub(replace(ag, last_turn=state.turn)), tuple(logs), opened)

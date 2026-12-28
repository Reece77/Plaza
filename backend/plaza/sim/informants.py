"""Informants, suspicions and heat's feeds into people (PL-M5b sub-tasks 8, 9 and 11; ADR
PL-0006 section 4; spec 13.4; questions 9, 10 and 13).

**Approach and flip.** Each month, in the people phase after PL-M5a's drift, every active member
except the leader draws on row 27 `informant`, key `(person_id,)`, always in the same order: the
approach uniform, the flip uniform and, in a suspicion month with a head of security seated, the
suspicion uniform. The approach chance is the informant programmes level (of Europe's agency for a
member posted there, PL-M20) times the sum of four terms (personal heat above the line, loyalty
below the line, pay below the market rate, an open case on the member, their site or route, or the
organisation), divided by `level_divisor`, times the difficulty's approach multiplier, capped.
Approached, a member flips when the second uniform is below `informant risk / 20 x flip_scale`. A
flipped member is a hidden fact: `Enforcement.informants` is a `hidden_field()`.

**Intel.** Each month a flipped member who is active and not cut out adds `intel_bp x
exposure` to every target they can name that has an open case or is in the year's target
table (members by PL-0013's `known_by`; sites, routes and fronts in the plazas they can name,
or crewed by members they can name; the organisation always), up to `intel_max_bp` a target,
the cap every intel source keeps (an informing rival's too). Before the month's intel, each
target's intel loses `intel_decay_bp` of itself, rounded up, so stale intel fades to nothing
(PL-M10). Each case on a target they fed records them (hidden) as a witness.

**Suspicion.** With a head of security seated, in each suspicion month every active member
but the leader gets a reading: a range of steps on a five-step scale, never one step wide, its
centre the member's true state (a flipped member's `informant_centre`; a clean member's
`clean_centre`, one higher above `risk_step_line` informant risk) and its position moved by
the third uniform (one step down, none or one up), clamped to the scale. The width narrows
with the seat's effect. No seat, no readings (old readings stay).

**People feeds.** A member's personal heat band above raised scales their strain and costs
morale each month; a discovered open case on the member, their site or their route costs more.

Nothing here posts an entry; the log names outcomes only (PL-0008 section 4).
"""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Mapping
from dataclasses import dataclass, replace
from typing import Final

import numpy as np
from simcore.kernel.log import LogItem
from simcore.kernel.rng import RngFactory
from simcore.state import CoreState

from plaza.sim.abroad import target_rows, targets_abroad
from plaza.sim.abroad_state import Abroad
from plaza.sim.agency import difficulty_terms, member_jobs
from plaza.sim.agency_data import BP, SUSPICION_STEPS
from plaza.sim.agency_state import AgencyState, Enforcement, Informant, PlazaCase, Suspicion
from plaza.sim.books_state import Books
from plaza.sim.data_models import INFORMANT_RISK, GameData
from plaza.sim.heat_state import Heat
from plaza.sim.members import Members
from plaza.sim.research.modifiers import player_factor_bp, scale, scale_float
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.supply_state import Supply

RISK_SCALE: Final = 20.0  # tunable-exempt: informant risk's attribute scale (1-20)
LOYALTY: Final = "loyalty"


def informant_gen(rng: RngFactory, turn: int, person_id: int) -> np.random.Generator:
    """The ONE call site of row 27 `informant` (CLAUDE.md rule 2)."""
    return rng.stream(turn, "informant", person_id)


# --- terms ----------------------------------------------------------------------------------


def band_above_raised(data: GameData, value_bp: int) -> int:
    """Bands above raised: 0 at low or raised, 1 at high, 2 at severe, 3 at extreme."""
    return max(0, bisect_right(data.balance.heat.bands, value_bp) - 1)


def pay_shortfall_bp(state: CoreState, data: GameData, person_id: int) -> int:
    """How far the member's pay is below their market rate, in basis points of it."""
    from plaza.sim.recruitment import market_pay_cents

    members = state.sub(Members)
    e = next(
        (
            x
            for x in members.employments
            if x.person_id == person_id and x.entity_id == PLAYER_ORG_ID and x.counts_as_staff
        ),
        None,
    )
    person = members.person(person_id)
    if e is None or person is None:
        return 0
    market = market_pay_cents(data.balance, person)
    if market <= 0:
        return 0
    return max(0, BP - e.salary_cents * BP // market)


def under_pressure(
    state: CoreState, person_id: int, jobs: tuple[dict[int, int], dict[int, int]]
) -> bool:
    """An open case (discovered or not) on the member, their site, their route or the
    organisation."""
    enf = state.sub(Enforcement)
    sites, routes = jobs
    for pc in enf.open_cases():
        if pc.kind == "organisation":
            return True
        if pc.kind == "person" and pc.target_id == person_id:
            return True
        if pc.kind == "site" and sites.get(person_id) == pc.target_id:
            return True
        if pc.kind == "route" and routes.get(person_id) == pc.target_id:
            return True
    return False


@dataclass(frozen=True, slots=True)
class ApproachTerms:
    """A member's approach chance by term, in basis points before the level (hidden)."""

    heat: int
    loyalty: int
    pay: int
    pressure: int

    @property
    def total(self) -> int:
        return self.heat + self.loyalty + self.pay + self.pressure


def approach_terms(
    state: CoreState,
    data: GameData,
    person_id: int,
    jobs: tuple[dict[int, int], dict[int, int]],
) -> ApproachTerms:
    t = data.balance.agency.informants
    person = state.sub(Members).person(person_id)
    heat = state.sub(Heat).value("person", person_id)
    loyalty = t.loyalty_line if person is None else person.personality[LOYALTY]
    return ApproachTerms(
        heat=int(max(0, heat - t.approach_line_bp) * t.heat_rate),
        loyalty=int(max(0.0, t.loyalty_line - loyalty) * t.loyalty_bp),
        pay=int(pay_shortfall_bp(state, data, person_id) * t.pay_rate),
        pressure=t.pressure_bp if under_pressure(state, person_id, jobs) else 0,
    )


def approach_bp(state: CoreState, data: GameData, terms: ApproachTerms, agency: AgencyState) -> int:
    """`agency` is the one whose ground the member stands on (PL-M20)."""
    t = data.balance.agency.informants
    level = agency.level("informant_programmes")
    _budget, approach = difficulty_terms(state, data)
    chance = level * terms.total // t.level_divisor * approach // BP
    chance = scale(chance, player_factor_bp(state, data, "informant.recruit"))  # PL-M11
    return min(t.approach_max_bp, max(0, chance))


def flip_line(data: GameData, risk: float) -> float:
    return risk / RISK_SCALE * data.balance.agency.informants.flip_scale


# --- what a member can name -----------------------------------------------------------------


def nameable(state: CoreState, data: GameData) -> dict[int, frozenset[tuple[str, int]]]:
    """Each active member's nameable targets (kind, id), from PL-0013's exposure."""
    from plaza.sim.logistics import route_def
    from plaza.sim.logistics_state import Logistics
    from plaza.sim.state import CellLevels
    from plaza.sim.structure import known_by, org_view
    from plaza.sim.territory import plaza_of_members
    from plaza.sim.territory_state import Territory

    view = org_view(state)
    known = known_by(view, state.sub(CellLevels), data.org.default_level)
    where = plaza_of_members(state.sub(Territory), view)
    sites, routes = member_jobs(state)
    supply = state.sub(Supply)
    books = state.sub(Books)

    route_plazas: dict[int, set[int]] = {}
    for r in state.sub(Logistics).routes:
        ids = set()
        for key in route_def(data, r.route_id).path:
            plaza = data.world.plaza(key)
            if plaza is not None:
                ids.add(plaza.id)
        route_plazas[r.route_id] = ids
    out: dict[int, frozenset[tuple[str, int]]] = {}
    for pid in sorted(view.unit_of):
        circle = {pid} | set(known.get(pid, frozenset()))
        plazas = {where[q] for q in circle if q in where}
        named: set[tuple[str, int]] = {("organisation", PLAYER_ORG_ID)}
        named |= {("person", q) for q in circle if q != pid}
        named |= {("site", s.id) for s in supply.sites if s.plaza_id in plazas}
        named |= {("site", sites[q]) for q in circle if q in sites}
        named |= {("route", rid) for rid, ps in route_plazas.items() if ps & plazas}
        named |= {("route", routes[q]) for q in circle if q in routes}
        named |= {("front", f.id) for f in books.fronts if f.plaza_id in plazas}
        out[pid] = frozenset(named)
    return out


# --- the month ------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class InformantMonth:
    state: CoreState
    log: tuple[LogItem, ...]


def _suspicion_month(state: CoreState, data: GameData) -> bool:
    from plaza.sim.agency import ym_of
    from plaza.sim.structure import HEAD_OF_SECURITY, seat_score

    _year, month = ym_of(state)
    if month not in data.balance.agency.suspicion.months:
        return False
    return seat_score(state, data, HEAD_OF_SECURITY) is not None


def suspicion_width(state: CoreState, data: GameData) -> int:
    from plaza.sim.structure import HEAD_OF_SECURITY, seat_effect

    t = data.balance.agency.suspicion
    effect = seat_effect(state, data, HEAD_OF_SECURITY)
    # PL-M11: the player's `suspicion.line` factor lowers the effect narrow readings need
    line = scale_float(t.good_effect, player_factor_bp(state, data, "suspicion.line"))
    return t.width_good if effect >= line else t.width_poor


def suspicion_centre(state: CoreState, data: GameData, person_id: int) -> int:
    t = data.balance.agency.suspicion
    if state.sub(Enforcement).flipped(person_id):
        return t.informant_centre
    person = state.sub(Members).person(person_id)
    risk = 0.0 if person is None else person.hidden[INFORMANT_RISK]
    return min(SUSPICION_STEPS - 1, t.clean_centre + (1 if risk > t.risk_step_line else 0))


def reading(centre: int, width: int, u: float) -> tuple[int, int]:
    """A range `width` steps wide around `centre`, moved one step down (u < 1/3), none or one
    up (u >= 2/3), clamped to the scale. Never one step wide: never a certainty."""
    shift = -1 if u < 1 / 3 else (1 if u >= 2 / 3 else 0)
    low = centre - (width - 1) // 2 + shift
    low = min(max(low, 0), SUSPICION_STEPS - width)
    return low, low + width - 1


def _add_intel(
    enf: Enforcement,
    data: GameData,
    informant: int,
    targets: frozenset[tuple[str, int]],
    exposure: int,
    wanted: set[tuple[str, int]],
) -> Enforcement:
    t = data.balance.agency.informants
    gain = t.intel_bp * exposure // BP
    if gain <= 0:
        return enf
    for kind, target_id in sorted(targets & wanted):
        now = enf.intel_on(kind, target_id)
        if now < t.intel_max_bp:
            enf = enf.put_intel(kind, target_id, min(t.intel_max_bp, now + gain))
        for pc in enf.cases:
            if (
                pc.open
                and pc.kind == kind
                and pc.target_id == target_id
                and informant not in pc.fed_by
            ):
                enf = enf.put_case(replace(pc, fed_by=tuple(sorted((*pc.fed_by, informant)))))
    return enf


def decay_intel(enf: Enforcement, data: GameData) -> Enforcement:
    """Each target's intel loses `intel_decay_bp` of itself, rounded up; spent intel goes."""
    rate = data.balance.agency.informants.intel_decay_bp
    if rate <= 0 or not enf.intel:
        return enf
    kept = tuple(replace(i, bp=i.bp - (-(-i.bp * rate // BP))) for i in enf.intel)
    return replace(enf, intel=tuple(i for i in kept if i.bp > 0))


def informants_month(state: CoreState, rng: RngFactory, data: GameData) -> InformantMonth:
    """Approaches, flips, intel and suspicion readings (the module docstring's order)."""
    from plaza.sim.structure import exposure_bp, org_view, root_leader

    if not data.balance.agency.enabled:
        return InformantMonth(state, ())
    enf = decay_intel(state.sub(Enforcement), data)
    members = state.sub(Members)
    leader = root_leader(state)
    active = [pid for pid in members.active_ids(PLAYER_ORG_ID) if pid != leader]
    jobs = member_jobs(state)
    home, office = state.sub(AgencyState), state.sub(Abroad).agency
    there = frozenset() if office is None else targets_abroad(state, data)
    readings = _suspicion_month(state, data)
    width = suspicion_width(state, data) if readings else 0
    flipped: list[int] = []
    suspicions = {s.person_id: s for s in enf.suspicions}
    for pid in sorted(active):
        gen = informant_gen(rng, state.turn, pid)
        u_approach = float(gen.random())
        u_flip = float(gen.random())
        if not enf.flipped(pid):
            agency = office if office is not None and ("person", pid) in there else home
            chance = approach_bp(state, data, approach_terms(state, data, pid, jobs), agency)
            if u_approach * BP < chance:
                person = members.person(pid)
                risk = 1.0 if person is None else person.hidden[INFORMANT_RISK]
                if u_flip < flip_line(data, risk):
                    flipped.append(pid)
        if readings:
            u = float(gen.random())
            centre = (
                data.balance.agency.suspicion.informant_centre
                if pid in flipped
                else suspicion_centre(state, data, pid)
            )
            low, high = reading(centre, width, u)
            suspicions[pid] = Suspicion(pid, state.turn, low, high)
    if flipped:
        added = [Informant(pid, state.turn) for pid in flipped]
        enf = replace(
            enf, informants=tuple(sorted((*enf.informants, *added), key=lambda i: i.person_id))
        )
    on_books = set(members.active_ids(PLAYER_ORG_ID))
    enf = replace(enf, suspicions=tuple(suspicions[k] for k in sorted(suspicions) if k in on_books))
    # intel: on open cases' targets and the year's table rows
    live = [
        i.person_id
        for i in enf.informants
        if i.person_id in set(active) and i.person_id not in enf.cut_out
    ]
    if live:
        wanted = {(pc.kind, pc.target_id) for pc in enf.open_cases()}
        wanted |= {(t.kind, t.target_id) for t in target_rows(state)}
        if wanted:
            view = org_view(state)
            exposure = exposure_bp(state, data, view)
            names = nameable(state, data)
            for pid in live:
                enf = _add_intel(
                    enf, data, pid, names.get(pid, frozenset()), exposure.get(pid, 0), wanted
                )
    return InformantMonth(state.with_sub(enf), ())


# --- heat's feeds into people (sub-task 11) ---------------------------------------------------


def _discovered_on(cases: tuple[PlazaCase, ...], kind: str, target_id: int | None) -> bool:
    return target_id is not None and any(
        pc.open and pc.discovered and pc.kind == kind and pc.target_id == target_id for pc in cases
    )


def people_feeds(state: CoreState, data: GameData) -> tuple[dict[int, float], dict[int, float]]:
    """(morale points a month, strain factor) by active member; empty with the agency
    disabled. Members not listed read 0 and 1."""
    if not data.balance.agency.enabled:
        return {}, {}
    t = data.balance.agency.people
    heat = state.sub(Heat)
    cases = state.sub(Enforcement).cases
    sites, routes = member_jobs(state) if cases else ({}, {})
    morale: dict[int, float] = {}
    strain: dict[int, float] = {}
    for pid in state.sub(Members).active_ids(PLAYER_ORG_ID):
        bands = band_above_raised(data, heat.value("person", pid))
        points = -t.morale_band_points * bands
        if cases and (
            _discovered_on(cases, "person", pid)
            or _discovered_on(cases, "site", sites.get(pid))
            or _discovered_on(cases, "route", routes.get(pid))
        ):
            points -= t.case_morale_points
        if points:
            morale[pid] = points
        if bands:
            strain[pid] = 1.0 + t.strain_band_bp * bands / BP
    return morale, strain


def cut_out_overhead(state: CoreState, data: GameData) -> Mapping[int, int]:
    """Coordination overhead (bp) each cut-out member adds to their month."""
    if not data.balance.agency.enabled:
        return {}
    bp = data.balance.agency.informants.cut_out_overhead_bp
    return {pid: bp for pid in state.sub(Enforcement).cut_out}

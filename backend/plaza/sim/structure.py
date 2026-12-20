"""The organisation's structure (PL-M2; spec 3, 11.2; ADR PL-0013): crews, cells and regions
on sim-core's `simcore.org`, each leader's span and quality, seats and their effects,
compartmentalisation (exposure) against coordination (overhead).

Three sub-states: sim-core's `OrgState` (units, memberships, plans, morale nudges) and
`LeadershipState` (seat holders, authority, decisions), and Plaza's `CellLevels` (each cell's
compartment level). The leader is the root leader: never in a unit, never a seat holder.

Everything here is derived from the state and draws nothing. Values read from TRUE skills
(span, quality, a seat's score and effect) stay in the engine; views show displayed
ranges, labels and fit bands only (SC-0008).
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import replace
from typing import Final

from simcore.org.formulas import span_limit
from simcore.org.models import OrgState, OrgUnit
from simcore.org.rules import ManagerTerms, OrgView, build_org_view, supervisor_terms
from simcore.org.seat_models import LeadershipState
from simcore.org.seats import score_effect, weighted_score
from simcore.state import CoreState

from plaza.sim.data_models import GameData
from plaza.sim.members import LEADER_ID, Members
from plaza.sim.org_data import OrgBalance
from plaza.sim.research.modifiers import player_factor_bp, scale_float
from plaza.sim.state import PLAYER_ORG_ID, CellLevels

BP: Final = 10_000  # tunable-exempt: basis points in one
CELL: Final = "cell"
SECOND_IN_COMMAND: Final = "second_in_command"
HEAD_OF_SECURITY: Final = "head_of_security"


# --- who is on the books -------------------------------------------------------------------


def staff(state: CoreState, entity_id: int = PLAYER_ORG_ID) -> tuple[int, ...]:
    """Active members, the leader included, ascending."""
    return state.sub(Members).active_ids(entity_id)


def root_leader(state: CoreState, entity_id: int = PLAYER_ORG_ID) -> int | None:
    members = state.sub(Members)
    on_books = set(members.active_ids(entity_id))
    return next((p.id for p in members.people if p.is_founder and p.id in on_books), None)


def player_person(state: CoreState) -> int:
    """The person the player plays (PL-M5c): the chart's root, who after a capture and
    succession is the successor (PL-M5b's `repoint_root`), else the founding leader's id for a
    game whose root has left. Read this, never `LEADER_ID`, wherever "the player" is meant."""
    root = root_leader(state)
    return LEADER_ID if root is None else root


def org_view(state: CoreState, entity_id: int = PLAYER_ORG_ID) -> OrgView:
    return build_org_view(
        state.sub(OrgState), entity_id, staff(state, entity_id), root_leader(state, entity_id)
    )


def cells_unlocked(state: CoreState, data: GameData) -> bool:
    """Cells and regions unlock at `org.cells_unlock_members` active members (spec 3)."""
    return len(staff(state)) >= data.balance.org.cells_unlock_members


# --- seats -------------------------------------------------------------------------------


def seat_score(state: CoreState, data: GameData, seat_key: str) -> float | None:
    """The holder's TRUE seat score s (engine-only), or None for a vacant seat."""
    holder = state.sub(LeadershipState).holder(PLAYER_ORG_ID, seat_key)
    if holder is None:
        return None
    person = state.sub(Members).person(holder.person_id)
    if person is None:
        return None
    return weighted_score(person, data.seats.seat(seat_key).weights)


def seat_effect(state: CoreState, data: GameData, seat_key: str) -> float:
    """e = clamp((s - mid) / span, lo, hi); a vacant seat's e is `seats.vacant_effect`."""
    terms = data.balance.seats
    s = seat_score(state, data, seat_key)
    return terms.vacant_effect if s is None else score_effect(s, terms)


def leader_span_bonus(state: CoreState, data: GameData) -> int:
    """Reports the second-in-command adds to the leader's span limit: floor(k x e)."""
    e = seat_effect(state, data, SECOND_IN_COMMAND)
    return math.floor(data.balance.seats.effects.second_span * e)


def _leader_terms(org: OrgBalance, bonus: int) -> OrgBalance:
    return org.model_copy(update={"span_base": max(1, org.span_base + bonus)})


# --- span and manager quality --------------------------------------------------------------


def manager_terms(
    state: CoreState, data: GameData, view: OrgView | None = None
) -> dict[int, ManagerTerms]:
    """Each active member's supervisor terms (TST 13.2-13.5) from the supervisor's TRUE
    skills, with Plaza's skills for leadership, communication and mentoring (Reece's
    decision 4). The leader's span limit includes the second-in-command's effect. The leader
    has no supervisor and is left out."""
    view = org_view(state) if view is None else view
    members = state.sub(Members)
    base = data.balance.org
    leader_terms = _leader_terms(base, leader_span_bonus(state, data))
    keys = base.manager_keys

    def skills(pid: int) -> Mapping[str, float]:
        person = members.person(pid)
        assert person is not None
        return {k: person.skills[k] for k in keys}

    out: dict[int, ManagerTerms] = {}
    for pid in sorted(view.manager_of):
        manager = view.manager_of[pid]
        if manager is None:
            continue
        terms = leader_terms if manager == view.root_leader_id else base
        out[pid] = supervisor_terms(view, pid, skills, lambda _p: False, terms, keys)
    return out


def span_of(state: CoreState, data: GameData, view: OrgView, leader_id: int) -> tuple[int, int]:
    """(direct reports, span limit) of one leader."""
    person = state.sub(Members).person(leader_id)
    assert person is not None
    org = data.balance.org
    if leader_id == view.root_leader_id:
        org = _leader_terms(org, leader_span_bonus(state, data))
    lead = person.skills[org.manager_keys[0]]
    return len(view.reports.get(leader_id, ())), span_limit(lead, org)


def mentoring_map(terms: Mapping[int, ManagerTerms]) -> dict[int, float]:
    """M_growth by member, for sim-core's `people_month`."""
    return {pid: t.growth for pid, t in terms.items()}


# --- compartmentalisation: exposure --------------------------------------------------------


def _kind(view: OrgView, unit_id: int) -> str:
    return view.units[unit_id].kind


def cell_of(view: OrgView, person_id: int) -> int | None:
    """The innermost cell the member sits in (directly or through a crew), or None."""
    for unit_id in view.unit_chain(view.unit_of.get(person_id)):
        if _kind(view, unit_id) == CELL:
            return unit_id
    return None


def _in_unit(view: OrgView, unit_id: int) -> tuple[int, ...]:
    """Members inside the unit, directly or below it, ascending."""
    return tuple(p for p in view.unit_of if unit_id in view.unit_chain(view.unit_of[p]))


def _chain_leaders(view: OrgView, unit_id: int) -> set[int]:
    out = {view.units[u].leader_id for u in view.unit_chain(unit_id)}
    out.add(view.root_leader_id)
    return {p for p in out if p is not None and p in view.unit_of}


def known_by(view: OrgView, levels: CellLevels, default: str) -> dict[int, frozenset[int]]:
    """Whom each active member can name (ADR PL-0013), themselves left out.

    - The leader knows everyone.
    - A member outside every cell (the open core: the root, crews at the root, regions)
      knows the open core and every unit's leader.
    - A cell member knows their cell (crews in it included), the chain of leaders above it
      and, by the cell's level: open, every member of the cells beside it (same parent);
      standard, those cells' leaders; tight, nothing more.
    """
    people = tuple(view.unit_of)
    cells = {u: c for u, c in view.units.items() if c.kind == CELL}
    inside = {c: _in_unit(view, c) for c in cells}
    cell_by_person = {p: cell_of(view, p) for p in people}
    core = {p for p in people if cell_by_person[p] is None}
    leaders = {
        u.leader_id
        for u in view.units.values()
        if u.leader_id is not None and u.leader_id in view.unit_of
    }
    out: dict[int, frozenset[int]] = {}
    for p in people:
        if p == view.root_leader_id:
            known: set[int] = set(people)
        elif (c := cell_by_person[p]) is None:
            known = core | leaders
            if view.root_leader_id is not None:
                known.add(view.root_leader_id)
        else:
            known = set(inside[c]) | _chain_leaders(view, c)
            level = levels.of(c, default)
            siblings = [s for s, u in cells.items() if s != c and u.parent_id == cells[c].parent_id]
            for s in siblings:
                if level == "open":
                    known |= set(inside[s])
                elif level == "standard":
                    lead = cells[s].leader_id
                    if lead is not None and lead in view.unit_of:
                        known.add(lead)
        known.discard(p)
        out[p] = frozenset(known)
    return out


def exposure_bp(state: CoreState, data: GameData, view: OrgView | None = None) -> dict[int, int]:
    """Each member's exposure: the share of the other active members they can name, in
    basis points (0-10,000). PL-M5's informant reads it."""
    view = org_view(state) if view is None else view
    known = known_by(view, state.sub(CellLevels), data.org.default_level)
    others = len(view.unit_of) - 1
    if others <= 0:
        return {p: 0 for p in known}
    return {p: BP * len(k) // others for p, k in known.items()}


def cell_exposure_bp(view: OrgView, exposure: Mapping[int, int]) -> dict[int, int]:
    """Each cell's exposure: its most exposed member's (0 for an empty cell)."""
    out: dict[int, int] = {}
    for u, unit in view.units.items():
        if unit.kind == CELL:
            out[u] = max((exposure[p] for p in _in_unit(view, u)), default=0)
    return out


# --- coordination: overhead ----------------------------------------------------------------


def overhead_bp(
    state: CoreState,
    data: GameData,
    view: OrgView | None = None,
    terms: Mapping[int, ManagerTerms] | None = None,
) -> dict[int, int]:
    """Each member's coordination overhead (ADR PL-0013): the share of their month lost to
    secrecy and depth, in basis points. A cell's level (cut by the head of security's
    effect), plus each layer of command between the member and the leader, plus each report
    their supervisor carries above the span limit; capped. The leader's is 0."""
    view = org_view(state) if view is None else view
    terms = manager_terms(state, data, view) if terms is None else terms
    org = data.balance.org
    levels = state.sub(CellLevels)
    security = 1 - data.balance.seats.effects.security_overhead * seat_effect(
        state, data, HEAD_OF_SECURITY
    )
    r_coord = player_factor_bp(state, data, "org.coordination")  # PL-M11
    out: dict[int, int] = {}
    for p, unit_id in view.unit_of.items():
        if p == view.root_leader_id:
            out[p] = 0
            continue
        total = 0.0
        cell = cell_of(view, p)
        if cell is not None:
            level = levels.of(cell, data.org.default_level)
            total += data.balance.compartments.of(level).overhead_bp * security
        chain = view.unit_chain(unit_id)
        leads_own = unit_id is not None and view.units[unit_id].leader_id == p
        total += org.layer_overhead_bp * max(0, len(chain) - (1 if leads_own else 0))
        t = terms.get(p)
        if t is not None and t.reports > t.span_limit:
            total += org.overspan_overhead_bp * (t.reports - t.span_limit)
        out[p] = min(org.max_overhead_bp, max(0, round(scale_float(total, r_coord))))
    return out


def coordination_bp(overhead: Mapping[int, int], leader_id: int | None) -> int:
    """The organisation's coordination factor: the mean of (1 - overhead) over its members
    besides the leader, in basis points (10,000 with no one else)."""
    values = [BP - v for p, v in overhead.items() if p != leader_id]
    return sum(values) // len(values) if values else BP


# --- tidying: members who left ------------------------------------------------------------


def tidy(state: CoreState) -> CoreState:
    """Drop memberships, unit leaderships and seats of anyone no longer on the books (from
    PL-M1b members can leave). Nothing changes while everyone stays."""
    on_books = set(staff(state))
    org = state.sub(OrgState)
    members = tuple(m for m in org.members if m.person_id in on_books)
    units = tuple(
        replace(u, leader_id=None) if u.leader_id is not None and u.leader_id not in on_books else u
        for u in org.units
    )
    if members != org.members or units != org.units:
        state = state.with_sub(replace(org, members=members, units=units))
    ls = state.sub(LeadershipState)
    holders = tuple(h for h in ls.holders if h.person_id in on_books)
    if holders != ls.holders:
        state = state.with_sub(replace(ls, holders=holders))
    return state


def active_units(state: CoreState) -> tuple[OrgUnit, ...]:
    return state.sub(OrgState).entity_units(PLAYER_ORG_ID)

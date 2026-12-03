"""What the Organisation screen may show (PL-M2 sub-tasks 11-12; SC-0008).

Structure is the player's own design, so units, placements and exposure are shown exactly.
Anything read from TRUE attributes is shown only through the organisation's displayed ranges
or as an outcome band:

- a leader's span limit is worked out from the displayed leadership midpoint, and the
  manager label (strong, fine, stretched) is a coarse band, as TST 13.4 shows it;
- a seat shows a fit band from the displayed score, never the true score `s` or its effect
  `e`; a decision taken under authority shows what was done, never its mistake flag;
- coordination overhead (which the head of security's true effect moves) is shown rounded
  to whole percent (`org_views.OVERHEAD_STEP_BP`).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Final

from simcore.kernel.scale import ATTR_NEUTRAL
from simcore.org.delegates import activity_text
from simcore.org.formulas import manager_label
from simcore.org.models import HiringPlan, OrgState
from simcore.org.seat_models import LeadershipState
from simcore.org.seats import FitBand, fit_band_of, shown_midpoint, shown_score
from simcore.state import CoreState

from plaza.sim.data_models import GameData
from plaza.sim.delegation import may_own_plan
from plaza.sim.members import Members
from plaza.sim.org_data import PlazaSeat
from plaza.sim.recruitment import recruit_rank_mix
from plaza.sim.state import PLAYER_ORG_ID, CellLevels
from plaza.sim.structure import (
    cell_exposure_bp,
    cells_unlocked,
    coordination_bp,
    exposure_bp,
    leader_span_bonus,
    manager_terms,
    org_view,
    overhead_bp,
    staff,
)
from plaza.sim.supply_crews import site_exposure_bp, site_of_members
from plaza.sim.territory import plaza_exposure_bp, plaza_of_members
from plaza.sim.territory_state import Territory

OVERHEAD_STEP_BP: Final = 100  # tunable-exempt: display rounding (one percent)


def shown_bp(value: int) -> int:
    """Basis points rounded to whole percent for display."""
    return OVERHEAD_STEP_BP * round(value / OVERHEAD_STEP_BP)


@dataclass(frozen=True, slots=True)
class UnitView:
    id: int
    kind: str
    kind_label: str
    name: str
    parent_id: int | None
    leader_id: int | None
    zone: str | None
    level: str | None  # a cell's compartment level
    member_ids: tuple[int, ...]  # direct members, ascending (the leader among them)
    exposure_bp: int | None  # a cell's: its most exposed member's
    overhead_bp: int  # its direct members' mean coordination overhead, shown rounded
    plaza_id: int | None = None  # PL-M3a: the plaza a crew or cell works


@dataclass(frozen=True, slots=True)
class PlacementView:
    person_id: int
    name: str
    role_label: str
    rank: str
    rank_label: str
    unit_id: int | None
    supervisor_id: int | None
    exposure_bp: int
    overhead_bp: int  # shown rounded
    plaza_id: int | None = None  # PL-M3a: the plaza the member works
    plaza_exposure_bp: int = 0  # PL-M3a: the share of the organisation's plazas they can name
    site_id: int | None = None  # PL-M3b: the site they work
    site_exposure_bp: int = 0  # PL-M3b: the share of the organisation's sites they can name


@dataclass(frozen=True, slots=True)
class LeaderView:
    person_id: int
    reports: int
    span_limit: int  # from the displayed leadership midpoint
    over_span: bool
    manager_label: str | None  # strong, fine or stretched; None without reports


@dataclass(frozen=True, slots=True)
class KindView:
    key: str
    label: str
    summary: str
    parents: tuple[str, ...]
    leader_min_rank: str
    open: bool  # may be created now


@dataclass(frozen=True, slots=True)
class PlanView:
    """A recruitment plan and its delegate's last month (sub-task 9)."""

    id: int
    owner_id: int
    owner_name: str
    unit_id: int | None
    role: str
    role_label: str
    target: int
    hired: int
    status: str
    channel: str
    ratio_bp: int
    focus: str
    last_activity: str | None  # "opened a new search and made 2 offers"; None before any


@dataclass(frozen=True, slots=True)
class OrganisationView:
    leader_id: int | None
    members: int
    cells_unlocked: bool
    cells_unlock_members: int
    coordination_bp: int  # shown rounded
    kinds: tuple[KindView, ...]
    levels: tuple[tuple[str, str, str], ...]  # (key, label, summary), loosest first
    zones: tuple[tuple[str, str], ...]  # (id, name)
    units: tuple[UnitView, ...]
    people: tuple[PlacementView, ...]
    leaders: tuple[LeaderView, ...]
    plans: tuple[PlanView, ...]  # not closed, by id
    plan_owners: tuple[int, ...]  # members who may run a plan now
    plan_roles: tuple[tuple[str, str], ...]  # (key, label): roles a plan may recruit
    channels: tuple[str, ...]


def _name(state: CoreState, pid: int) -> str:
    p = state.sub(Members).person(pid)
    assert p is not None
    return f"{p.first_name} {p.last_name}".strip()


def _shown_lead(state: CoreState, data: GameData, pid: int) -> float:
    members = state.sub(Members)
    person = members.person(pid)
    assert person is not None
    reveal = members.reveal(PLAYER_ORG_ID, pid)
    return shown_midpoint(person, reveal, data.balance.org.manager_keys[0])


def organisation_view(state: CoreState, data: GameData) -> OrganisationView:
    view = org_view(state)
    terms = manager_terms(state, data, view)
    exposure = exposure_bp(state, data, view)
    overhead = overhead_bp(state, data, view, terms)
    cells = cell_exposure_bp(view, exposure)
    terr = state.sub(Territory)
    plaza_exposure = plaza_exposure_bp(state, data, view)
    site_exposure = site_exposure_bp(state, data, view)
    site_of = site_of_members(state, view)
    works = plaza_of_members(terr, view)
    levels = state.sub(CellLevels)
    members = state.sub(Members)
    roles = data.roles
    unlocked = cells_unlocked(state, data)
    org = data.balance.org

    units = []
    for uid, u in sorted(view.units.items()):
        direct = view.members.get(uid, ())
        mean = sum(overhead[p] for p in direct) // len(direct) if direct else 0
        kind = data.org.kind(u.kind)
        units.append(
            UnitView(
                id=uid,
                kind=u.kind,
                kind_label=kind.label,
                name=u.name,
                parent_id=u.parent_id,
                leader_id=u.leader_id,
                zone=u.area,
                level=levels.of(uid, data.org.default_level) if kind.compartmented else None,
                member_ids=tuple(direct),
                exposure_bp=cells.get(uid),
                overhead_bp=shown_bp(mean),
                plaza_id=terr.plaza_of_unit(uid),
            )
        )

    rank_labels = {r.key: r.label for r in roles.ranks}
    people = []
    for pid in staff(state):
        person = members.person(pid)
        assert person is not None
        people.append(
            PlacementView(
                person_id=pid,
                name=_name(state, pid),
                role_label=roles.role(person.role).label,
                rank=person.level,
                rank_label=rank_labels[person.level],
                unit_id=view.unit_of.get(pid),
                supervisor_id=view.manager_of.get(pid),
                exposure_bp=exposure[pid],
                overhead_bp=shown_bp(overhead[pid]),
                plaza_id=works.get(pid),
                plaza_exposure_bp=plaza_exposure.get(pid, 0),
                site_id=site_of.get(pid),
                site_exposure_bp=site_exposure.get(pid, 0),
            )
        )

    bonus = leader_span_bonus(state, data)
    leaders = []
    for lead_id in sorted(view.reports):
        reports = len(view.reports[lead_id])
        extra = bonus if lead_id == view.root_leader_id else 0
        limit = max(
            1,
            org.span_base
            + extra
            + math.floor(_shown_lead(state, data, lead_id) / org.span_per_leadership),
        )
        any_report = view.reports[lead_id][0]
        label = manager_label(terms[any_report].morale, org) if any_report in terms else None
        leaders.append(LeaderView(lead_id, reports, limit, reports > limit, label))

    count = len(view.unit_of)
    return OrganisationView(
        leader_id=view.root_leader_id,
        members=count,
        cells_unlocked=unlocked,
        cells_unlock_members=org.cells_unlock_members,
        coordination_bp=shown_bp(coordination_bp(overhead, view.root_leader_id)),
        kinds=tuple(
            KindView(
                key=k.key,
                label=k.label,
                summary=k.summary,
                parents=k.parents,
                leader_min_rank=k.leader_min_rank,
                open=k.unlock == "start" or unlocked,
            )
            for k in data.org.unit_kinds
        ),
        levels=tuple((lv.key, lv.label, lv.summary) for lv in data.org.compartment_levels),
        zones=tuple((z.id, z.name) for z in data.plazas.zones),
        units=tuple(units),
        people=tuple(people),
        leaders=tuple(leaders),
        plans=tuple(_plan(state, data, p) for p in state.sub(OrgState).entity_plans(PLAYER_ORG_ID)),
        plan_owners=tuple(p for p in staff(state) if may_own_plan(state, p)),
        plan_roles=tuple(
            (r.key, r.label) for r in data.roles.roles if recruit_rank_mix(data, r.key)
        ),
        channels=tuple(data.balance.channels),
    )


def _plan(state: CoreState, data: GameData, plan: HiringPlan) -> PlanView:
    role = data.roles.role(plan.role)
    activity = plan.last_activity
    return PlanView(
        id=plan.id,
        owner_id=plan.owner_id,
        owner_name=_name(state, plan.owner_id),
        unit_id=plan.unit_id,
        role=plan.role,
        role_label=role.label,
        target=plan.target,
        hired=plan.hired,
        status=plan.status,
        channel=plan.channel,
        ratio_bp=plan.ratio_bp,
        focus=plan.focus,
        last_activity=(
            None
            if activity is None or not activity.acted
            else activity_text(activity, role.label.lower(), plan.focus)
        ),
    )


# --- seats ---------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class FitView:
    person_id: int
    name: str
    rank_label: str
    fit: FitBand


@dataclass(frozen=True, slots=True)
class GuardrailView:
    key: str
    label: str
    value: int
    default: int
    min: int
    max: int


@dataclass(frozen=True, slots=True)
class DecisionView:
    turn: int
    person_id: int
    text: str  # what was done; never whether it was a mistake


@dataclass(frozen=True, slots=True)
class SeatView:
    key: str
    label: str
    short: str
    effect: str
    milestone: str  # "" when the seat has its effect now
    does: str  # what the holder does under authority ("" when it has none yet)
    holder: FitView | None
    enabled: bool
    guardrails: tuple[GuardrailView, ...]
    decisions: tuple[DecisionView, ...]  # most recent first
    candidates: tuple[FitView, ...]  # eligible members by displayed fit, for a vacant seat


def _fit(state: CoreState, data: GameData, seat: PlazaSeat, pid: int) -> FitView:
    members = state.sub(Members)
    person = members.person(pid)
    assert person is not None
    reveal = members.reveal(PLAYER_ORG_ID, pid)
    score = shown_score(person, reveal, seat.weights, float(ATTR_NEUTRAL))
    rank = next(r.label for r in data.roles.ranks if r.key == person.level)
    return FitView(pid, _name(state, pid), rank, fit_band_of(score, data.balance.seats.fit_bands))


def _candidates(state: CoreState, data: GameData, seat: PlazaSeat) -> tuple[FitView, ...]:
    ls = state.sub(LeadershipState)
    members = state.sub(Members)
    roles = data.roles
    floor = roles.rank_index(seat.min_rank)
    leader = org_view(state).root_leader_id
    out = []
    for pid in staff(state):
        person = members.person(pid)
        assert person is not None
        if pid == leader or ls.seats_of(pid) or roles.rank_index(person.level) < floor:
            continue
        reveal = members.reveal(PLAYER_ORG_ID, pid)
        score = shown_score(person, reveal, seat.weights, float(ATTR_NEUTRAL))
        out.append((-score, pid))
    out.sort()
    shown = data.balance.seats.candidates_shown
    return tuple(_fit(state, data, seat, pid) for _, pid in out[:shown])


def seats_view(state: CoreState, data: GameData) -> tuple[SeatView, ...]:
    ls = state.sub(LeadershipState)
    out = []
    for seat in data.seats.seats:
        holder = ls.holder(PLAYER_ORG_ID, seat.key)
        grant = ls.authority(PLAYER_ORG_ID, seat.key)
        out.append(
            SeatView(
                key=seat.key,
                label=seat.label,
                short=seat.short,
                effect=seat.effect,
                milestone=seat.milestone,
                does=seat.authority.does,
                holder=None if holder is None else _fit(state, data, seat, holder.person_id),
                enabled=grant is not None and grant.enabled,
                guardrails=tuple(
                    GuardrailView(
                        g.key,
                        g.label,
                        g.default if grant is None else grant.value(g.key, g.default),
                        g.default,
                        g.min,
                        g.max,
                    )
                    for g in seat.authority.guardrails
                ),
                decisions=tuple(
                    DecisionView(d.turn, d.person_id, d.text)
                    for d in reversed(ls.decisions)
                    if d.seat == seat.key
                ),
                candidates=() if holder is not None else _candidates(state, data, seat),
            )
        )
    return tuple(out)

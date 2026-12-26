"""The Organisation screen's API (PL-M2 sub-task 11): the structure and the seats, and the
request bodies of their actions (sent to PL-M1b's `POST /api/saves/{slug}/actions`, which
takes every immediate action). Responses are built only from `plaza.sim.org_views` (SC-0008): no
seat score, seat effect, mistake flag or hidden person field reaches them.
"""

from __future__ import annotations

from typing import Any, Final, Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field
from simcore.kernel.calendar import format_turn

from plaza import loader
from plaza.config import get_settings
from plaza.db import saves
from plaza.sim import org_actions as acts
from plaza.sim.org_views import organisation_view, seats_view


class UnitOut(BaseModel):
    id: int
    kind: str
    kind_label: str
    name: str
    parent_id: int | None
    leader_id: int | None
    zone: str | None
    level: str | None
    member_ids: list[int]
    exposure_bp: int | None
    overhead_bp: int
    plaza_id: int | None


class PlacementOut(BaseModel):
    person_id: int
    name: str
    role_label: str
    rank: str
    rank_label: str
    unit_id: int | None
    supervisor_id: int | None
    exposure_bp: int
    overhead_bp: int
    plaza_id: int | None
    plaza_exposure_bp: int
    site_id: int | None
    site_exposure_bp: int


class LeaderOut(BaseModel):
    person_id: int
    reports: int
    span_limit: int
    over_span: bool
    manager_label: str | None


class UnitKindOut(BaseModel):
    key: str
    label: str
    summary: str
    parents: list[str]
    leader_min_rank: str
    open: bool


class OptionOut(BaseModel):
    key: str
    label: str
    summary: str = ""


class PlanOut(BaseModel):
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
    last_activity: str | None


class OrganisationOut(BaseModel):
    leader_id: int | None
    members: int
    cells_unlocked: bool
    cells_unlock_members: int
    coordination_bp: int
    kinds: list[UnitKindOut]
    levels: list[OptionOut]
    zones: list[OptionOut]
    units: list[UnitOut]
    people: list[PlacementOut]
    leaders: list[LeaderOut]
    plans: list[PlanOut]
    plan_owners: list[int]
    plan_roles: list[OptionOut]
    channels: list[str]


class FitOut(BaseModel):
    person_id: int
    name: str
    rank_label: str
    fit: Literal["weak", "fair", "good", "strong", "unknown"]


class GuardrailOut(BaseModel):
    key: str
    label: str
    value: int
    default: int
    min: int
    max: int


class SeatDecisionOut(BaseModel):
    turn: int
    date_label: str
    person_id: int
    text: str


class SeatOut(BaseModel):
    key: str
    label: str
    short: str
    effect: str
    milestone: str
    does: str
    holder: FitOut | None
    enabled: bool
    guardrails: list[GuardrailOut]
    decisions: list[SeatDecisionOut]
    candidates: list[FitOut]


# --- actions (one body per kind) -----------------------------------------------------------


class CreateUnitIn(BaseModel):
    kind: Literal["create_unit"]
    unit_kind: str
    name: str = Field(max_length=200)
    parent_id: int | None = None
    zone: str | None = None


class RenameUnitIn(BaseModel):
    kind: Literal["rename_unit"]
    unit_id: int
    name: str = Field(max_length=200)


class DissolveUnitIn(BaseModel):
    kind: Literal["dissolve_unit"]
    unit_id: int


class SetUnitLeaderIn(BaseModel):
    kind: Literal["set_unit_leader"]
    unit_id: int
    person_id: int | None


class MoveMemberIn(BaseModel):
    kind: Literal["move_member"]
    person_id: int
    unit_id: int | None


class SetCompartmentIn(BaseModel):
    kind: Literal["set_compartment"]
    unit_id: int
    level: str


class AppointSeatIn(BaseModel):
    kind: Literal["appoint_seat"]
    seat: str
    person_id: int


class VacateSeatIn(BaseModel):
    kind: Literal["vacate_seat"]
    seat: str


class GuardrailIn(BaseModel):
    key: str
    value: int


class SetAuthorityIn(BaseModel):
    kind: Literal["set_authority"]
    seat: str
    enabled: bool
    guardrails: list[GuardrailIn] = []


class OpenPlanIn(BaseModel):
    kind: Literal["open_plan"]
    owner_id: int
    role: str
    target: int
    channel: str = "vouched"
    ratio_bp: int = 10_000  # tunable-exempt: offers at the ask
    unit_id: int | None = None
    focus: Literal["current", "potential"] = "current"


class ClosePlanIn(BaseModel):
    kind: Literal["close_plan"]
    plan_id: int


ORG_BODIES: Final = (
    CreateUnitIn,
    RenameUnitIn,
    DissolveUnitIn,
    SetUnitLeaderIn,
    MoveMemberIn,
    SetCompartmentIn,
    AppointSeatIn,
    VacateSeatIn,
    SetAuthorityIn,
    OpenPlanIn,
    ClosePlanIn,
)


def to_action(body: Any) -> acts.OrgAction:
    """The engine's action from a request body (its fields, guardrails as pairs)."""
    fields = body.model_dump()
    if isinstance(body, SetAuthorityIn):
        fields["guardrails"] = tuple((g.key, g.value) for g in body.guardrails)
    cls = acts.REGISTRY.kinds[fields["kind"]]
    return cls(**fields)


def _org_out(slug: str) -> OrganisationOut:
    path = saves.open_save(get_settings().resolved_save_dir(), slug)
    state, _ = saves.read_state(path)
    v = organisation_view(state, loader.data_for(state))
    return OrganisationOut(
        leader_id=v.leader_id,
        members=v.members,
        cells_unlocked=v.cells_unlocked,
        cells_unlock_members=v.cells_unlock_members,
        coordination_bp=v.coordination_bp,
        kinds=[
            UnitKindOut(
                key=k.key,
                label=k.label,
                summary=k.summary,
                parents=list(k.parents),
                leader_min_rank=k.leader_min_rank,
                open=k.open,
            )
            for k in v.kinds
        ],
        levels=[OptionOut(key=k, label=lb, summary=s) for k, lb, s in v.levels],
        zones=[OptionOut(key=k, label=lb) for k, lb in v.zones],
        units=[
            UnitOut(
                id=u.id,
                kind=u.kind,
                kind_label=u.kind_label,
                name=u.name,
                parent_id=u.parent_id,
                leader_id=u.leader_id,
                zone=u.zone,
                level=u.level,
                member_ids=list(u.member_ids),
                exposure_bp=u.exposure_bp,
                overhead_bp=u.overhead_bp,
                plaza_id=u.plaza_id,
            )
            for u in v.units
        ],
        people=[
            PlacementOut(
                person_id=p.person_id,
                name=p.name,
                role_label=p.role_label,
                rank=p.rank,
                rank_label=p.rank_label,
                unit_id=p.unit_id,
                supervisor_id=p.supervisor_id,
                exposure_bp=p.exposure_bp,
                overhead_bp=p.overhead_bp,
                plaza_id=p.plaza_id,
                plaza_exposure_bp=p.plaza_exposure_bp,
                site_id=p.site_id,
                site_exposure_bp=p.site_exposure_bp,
            )
            for p in v.people
        ],
        leaders=[
            LeaderOut(
                person_id=lead.person_id,
                reports=lead.reports,
                span_limit=lead.span_limit,
                over_span=lead.over_span,
                manager_label=lead.manager_label,
            )
            for lead in v.leaders
        ],
        plans=[
            PlanOut(
                id=p.id,
                owner_id=p.owner_id,
                owner_name=p.owner_name,
                unit_id=p.unit_id,
                role=p.role,
                role_label=p.role_label,
                target=p.target,
                hired=p.hired,
                status=p.status,
                channel=p.channel,
                ratio_bp=p.ratio_bp,
                focus=p.focus,
                last_activity=p.last_activity,
            )
            for p in v.plans
        ],
        plan_owners=list(v.plan_owners),
        plan_roles=[OptionOut(key=k, label=lb) for k, lb in v.plan_roles],
        channels=list(v.channels),
    )


def _seats_out(slug: str) -> list[SeatOut]:
    path = saves.open_save(get_settings().resolved_save_dir(), slug)
    state, _ = saves.read_state(path)
    start = state.meta.start_ym

    def fit(f: Any) -> FitOut | None:
        if f is None:
            return None
        return FitOut(person_id=f.person_id, name=f.name, rank_label=f.rank_label, fit=f.fit)

    return [
        SeatOut(
            key=s.key,
            label=s.label,
            short=s.short,
            effect=s.effect,
            milestone=s.milestone,
            does=s.does,
            holder=fit(s.holder),
            enabled=s.enabled,
            guardrails=[
                GuardrailOut(
                    key=g.key, label=g.label, value=g.value, default=g.default, min=g.min, max=g.max
                )
                for g in s.guardrails
            ],
            decisions=[
                SeatDecisionOut(
                    turn=d.turn,
                    date_label=format_turn(d.turn, start),
                    person_id=d.person_id,
                    text=d.text,
                )
                for d in s.decisions
            ],
            candidates=[c for c in (fit(x) for x in s.candidates) if c is not None],
        )
        for s in seats_view(state, loader.data_for(state))
    ]


def register(router_errors: dict[int | str, dict[str, Any]]) -> APIRouter:
    router = APIRouter()  # one per app: a shared one took the routes again each time (PL-M19c)

    @router.get(
        "/api/saves/{slug}/organisation",
        response_model=OrganisationOut,
        responses=router_errors,
        operation_id="getOrganisation",
    )
    def get_organisation(slug: str) -> OrganisationOut:
        """Units, placements, reporting lines, exposure and coordination (PL-M2)."""
        return _org_out(slug)

    @router.get(
        "/api/saves/{slug}/seats",
        response_model=list[SeatOut],
        responses=router_errors,
        operation_id="getSeats",
    )
    def get_seats(slug: str) -> list[SeatOut]:
        """The four seats: holders' fit bands, authority and guardrails, recent decisions."""
        return _seats_out(slug)

    return router

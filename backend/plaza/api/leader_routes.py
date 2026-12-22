"""The Leader and Family API (PL-M18 sub-task 14; ADR PL-0021): the Leader screen (stress and
its causes, energy, persona, lifestyle, protection, the account, the warning, generations, the
campaign's length), the Family screen (the partner and relationship, adult heirs), the leader's
actions for `POST /actions`, and the inbox lines.

Responses carry shown values only (SC-0008): never a minor, a potential, a hidden trait, a
chance of death or a pressure draw. No family member is ever shown harmed (ADR PL-0008; the
lines below report pressure only as its effect on the leader and the organisation).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Final, Literal

from fastapi import APIRouter
from pydantic import BaseModel
from simcore.kernel.calendar import format_turn
from simcore.state import CoreState
from sqlalchemy import select

from plaza import loader
from plaza.config import get_settings
from plaza.db import saves
from plaza.db.models import TurnLogRow
from plaza.sim.data_models import GameData
from plaza.sim.events_world import money_text
from plaza.sim.family.config import LINE_KINDS
from plaza.sim.leader import actions as acts
from plaza.sim.leader.views import (
    FamilyView,
    LeaderView,
    family_view,
    leader_view,
    succession_view,
)

TEMPLATES: Final[dict[str, str]] = {
    "leader_burnout": "The leader burned out. Rest a month, push on, or hand more to the owners.",
    "leader_warned": (
        "The leader is exposed: personal heat is extreme while the organisation is at war. "
        "Go to ground, raise protection, or carry on."
    ),
    "leader_died": "The leader died. Cause: {cause}.",
    "leader_lifestyle_down": (
        "The leader's account could not meet the lifestyle; it is now {level}."
    ),
    "leader_protection_down": (
        "The leader's account could not meet the protection; it is now {level}."
    ),
    "leader_account_seized": "{amount} of the leader's account was seized by court order.",
    "estate_to_heir": "The late leader's account passed to their heir, who now leads.",
    "dynasty_chosen": "The organisation continues as a dynasty, to December 2065.",
    "heir_promoted_over_others": (
        "The holders saw an heir promoted over better-fitted members; their confidence fell."
    ),
    "family_partner_met": "The leader has a new partner, {partner}.",
    "family_partner_left": "The leader's partner left; part of the leader's account went too.",
    "family_heir_of_age": "{heir}, the leader's heir, is now an adult and may join.",
    "family_heir_joined": "{heir}, the leader's heir, joined the organisation.",
    "family_heir_own_way": "{heir}, the leader's heir, went their own way.",
    "family_rival_pressure": "Rivals pressed the leader through their family: stress rose.",
    "family_agency_trace": (
        "The agency traced accounts held in the family's name; {amount} of the leader's "
        "account was seized."
    ),
}
CAUSES: Final[dict[str, str]] = {"age": "age", "conflict": "conflict", "health": "health"}
MONEY_TEMPLATES: Final = frozenset({"leader_account_seized", "family_agency_trace"})
LINES_SHOWN: Final = 12  # tunable-exempt: the Family screen's latest outcome lines


def render_params(template: str | None, params: dict[str, Any]) -> dict[str, Any]:
    """Amounts in dollars and a death's cause category, as the player reads them."""
    if template in MONEY_TEMPLATES and "amount" in params:
        return {**params, "amount": money_text(int(params["amount"]))}
    if template == "leader_died":
        return {**params, "cause": CAUSES.get(str(params.get("cause", "")), "health")}
    return params


# --- the bodies for POST /actions ---------------------------------------------------------------


class SetLifestyleIn(BaseModel):
    kind: Literal["set_lifestyle"]
    level: Literal["modest", "comfortable", "lavish"]


class SetProtectionIn(BaseModel):
    kind: Literal["set_protection"]
    level: Literal["none", "some", "full"]


class SetFamilyTimeIn(BaseModel):
    kind: Literal["set_family_time"]
    points: int


class BringInHeirIn(BaseModel):
    kind: Literal["bring_in_heir"]
    heir_index: int


class RestIn(BaseModel):
    kind: Literal["rest"]


class PushOnIn(BaseModel):
    kind: Literal["push_on"]


class GoToGroundIn(BaseModel):
    kind: Literal["go_to_ground"]


class ContinueDynastyIn(BaseModel):
    kind: Literal["continue_dynasty"]


class EndCampaignIn(BaseModel):
    kind: Literal["end_campaign"]


LEADER_BODIES: Final = (
    SetLifestyleIn,
    SetProtectionIn,
    SetFamilyTimeIn,
    BringInHeirIn,
    RestIn,
    PushOnIn,
    GoToGroundIn,
    ContinueDynastyIn,
    EndCampaignIn,
)


def to_action(body: Any) -> acts.LeaderAction:
    fields = body.model_dump(exclude={"kind"})
    match body.kind:
        case "set_lifestyle":
            return acts.SetLifestyle(**fields)
        case "set_protection":
            return acts.SetProtection(**fields)
        case "set_family_time":
            return acts.SetFamilyTime(**fields)
        case "bring_in_heir":
            return acts.BringInHeir(**fields)
        case "rest":
            return acts.Rest()
        case "push_on":
            return acts.PushOn()
        case "go_to_ground":
            return acts.GoToGround()
        case "continue_dynasty":
            return acts.ContinueDynasty()
        case _:
            return acts.EndCampaign()


# --- responses ----------------------------------------------------------------------------------


class CauseOut(BaseModel):
    month: str
    source: str
    points: float


class TraitOut(BaseModel):
    key: str
    label: str
    value: int
    explain: str
    causes: list[CauseOut]


class StressPartOut(BaseModel):
    key: str
    label: str
    points: float


class LevelOut(BaseModel):
    key: str
    label: str
    cost_cents: int


class GenerationOut(BaseModel):
    person_id: int
    name: str
    from_label: str
    to_label: str
    how: str
    heir: bool


class LeaderLifeOut(BaseModel):
    person_id: int
    name: str
    age: int
    stress: int
    stress_before: int
    burnt_out: bool
    burnout_open: bool
    stress_parts: list[StressPartOut]
    energy_budget: int
    energy_left: int
    family_time: int
    traits: list[TraitOut]
    known_as: str | None
    lean: str
    lifestyle: str
    lifestyles: list[LevelOut]
    protection: str
    protections: list[LevelOut]
    account_cents: int
    warned: bool
    warning_months: int
    ground_until: str | None
    generations: list[GenerationOut]
    length: Literal["standard", "dynasty"]
    last_month: str
    at_end: bool
    can_choose_dynasty: bool


class PartnerOut(BaseModel):
    name: str
    age: int
    since: str
    relationship: int
    low_months: int


class HeirOut(BaseModel):
    index: int
    name: str
    age: int
    of_age_since: str
    person_id: int | None
    joined: str | None
    leadership_lo: int
    leadership_hi: int
    readiness: str
    readiness_label: str
    own_way_by: str | None


class FamilyLineOut(BaseModel):
    month: str
    text: str


class FamilyOut(BaseModel):
    setting: str
    setting_label: str
    active: bool
    head_name: str
    partner: PartnerOut | None
    former_partners: int
    heirs: list[HeirOut]
    family_time: int
    family_time_max: int
    relationship_trend: float
    lines: list[FamilyLineOut]


def leader_out(view: LeaderView, data: GameData) -> LeaderLifeOut:
    return LeaderLifeOut(
        person_id=view.person_id,
        name=view.name,
        age=view.age,
        stress=view.stress,
        stress_before=view.stress_before,
        burnt_out=view.burnt_out,
        burnout_open=view.burnout_open,
        stress_parts=[
            StressPartOut(key=p.key, label=p.label, points=p.points) for p in view.stress_parts
        ],
        energy_budget=view.energy_budget,
        energy_left=view.energy_left,
        family_time=view.family_time,
        traits=[
            TraitOut(
                key=t.key,
                label=t.label,
                value=t.value,
                explain=t.explain,
                causes=[
                    CauseOut(month=c.month, source=c.source, points=c.points) for c in t.causes
                ],
            )
            for t in view.traits
        ],
        known_as=view.known_as,
        lean=view.lean,
        lifestyle=view.lifestyle,
        lifestyles=[
            LevelOut(key=x.key, label=x.label, cost_cents=x.cost_cents)
            for x in data.leader.lifestyles
        ],
        protection=view.protection,
        protections=[
            LevelOut(key=x.key, label=x.label, cost_cents=x.cost_cents)
            for x in data.leader.protections
        ],
        account_cents=view.account_cents,
        warned=view.warned,
        warning_months=view.warning_months,
        ground_until=view.ground_until,
        generations=[
            GenerationOut(
                person_id=g.person_id,
                name=g.name,
                from_label=g.from_label,
                to_label=g.to_label,
                how=g.how,
                heir=g.heir,
            )
            for g in view.generations
        ],
        length="dynasty" if view.length == "dynasty" else "standard",
        last_month=view.last_month,
        at_end=view.at_end,
        can_choose_dynasty=view.can_choose_dynasty,
    )


def family_out(view: FamilyView, lines: list[FamilyLineOut]) -> FamilyOut:
    return FamilyOut(
        setting=view.setting,
        setting_label=view.setting_label,
        active=view.active,
        head_name=view.head_name,
        partner=None
        if view.partner is None
        else PartnerOut(
            name=view.partner.name,
            age=view.partner.age,
            since=view.partner.since,
            relationship=view.partner.relationship,
            low_months=view.partner.low_months,
        ),
        former_partners=view.former_partners,
        heirs=[
            HeirOut(
                index=h.index,
                name=h.name,
                age=h.age,
                of_age_since=h.of_age_since,
                person_id=h.person_id,
                joined=h.joined,
                leadership_lo=h.leadership_lo,
                leadership_hi=h.leadership_hi,
                readiness=h.readiness,
                readiness_label=h.readiness_label,
                own_way_by=h.own_way_by,
            )
            for h in view.heirs
        ],
        family_time=view.family_time,
        family_time_max=view.family_time_max,
        relationship_trend=view.relationship_trend,
        lines=lines,
    )


def family_lines(path: Path, state: CoreState) -> list[FamilyLineOut]:
    """The family's latest outcome lines (adults only: no line ever concerns a minor)."""
    with saves.session_for(path) as session:
        rows = session.scalars(
            select(TurnLogRow)
            .where(TurnLogRow.template.in_(LINE_KINDS))
            .order_by(TurnLogRow.id.desc())
            .limit(LINES_SHOWN)
        ).all()
        out = []
        for row in rows:
            params = dict(json.loads(row.params_json))
            text = TEMPLATES[str(row.template)].format_map(
                {k: str(v) for k, v in render_params(row.template, params).items()}
            )
            out.append(FamilyLineOut(month=format_turn(row.turn, state.meta.start_ym), text=text))
    return out


class CandidateOut(BaseModel):
    person_id: int
    name: str
    rank: str
    holder: bool
    heir: bool
    rating: float


class SuccessionOut(BaseModel):
    basis: Literal["holders", "rank"]
    candidates: list[CandidateOut]


def register(errors: dict[int | str, dict[str, Any]]) -> APIRouter:
    router = APIRouter()

    def _open(slug: str) -> tuple[Path, CoreState, GameData, Any]:
        path = saves.open_save(get_settings().resolved_save_dir(), slug)
        state, balances = saves.read_state(path)
        return path, state, loader.data_for(state), balances

    @router.get(
        "/api/saves/{slug}/leader",
        response_model=LeaderLifeOut,
        responses=errors,
        operation_id="getLeader",
    )
    def get_leader(slug: str) -> LeaderLifeOut:
        """The leader: stress and its causes, energy, persona, lifestyle, protection, account,
        warning, generations and the campaign's length."""
        _path, state, data, balances = _open(slug)
        return leader_out(leader_view(state, data, balances), data)

    @router.get(
        "/api/saves/{slug}/family",
        response_model=FamilyOut,
        responses=errors,
        operation_id="getFamily",
    )
    def get_family(slug: str) -> FamilyOut:
        """The family: the partner and relationship, adult heirs, the latest outcome lines.
        Never a minor."""
        path, state, data, _balances = _open(slug)
        return family_out(family_view(state, data), family_lines(path, state))

    @router.get(
        "/api/saves/{slug}/succession",
        response_model=SuccessionOut,
        responses=errors,
        operation_id="getSuccession",
    )
    def get_succession(slug: str) -> SuccessionOut:
        """The candidates the council would weigh if the leader were lost now, heirs marked,
        with their shown ratings."""
        _path, state, data, _balances = _open(slug)
        view = succession_view(state, data)
        return SuccessionOut(
            basis="holders" if view.basis == "holders" else "rank",
            candidates=[
                CandidateOut(
                    person_id=c.person_id,
                    name=c.name,
                    rank=c.rank,
                    holder=c.holder,
                    heir=c.heir,
                    rating=c.rating,
                )
                for c in view.candidates
            ],
        )

    return router

"""The Recruitment API (PL-M1b sub-task 15): pools, recruits, offers, the pay policy, the
offer hint and the player's immediate actions.

Responses are built only from `plaza.sim.recruitment_views` (SC-0008): a recruit is never
returned as a `Person`, so informant risk, potential and the other hidden values cannot reach
a response. Every action runs in its own transaction (`saves.run_action`, TST ADR-0014).
"""

from __future__ import annotations

import json
from typing import Annotated, Any, Literal

from fastapi import FastAPI, Query
from pydantic import BaseModel, Field
from simcore.kernel.calendar import format_turn
from simcore.state import CoreState
from sqlalchemy import select

from plaza import loader
from plaza.api import agency_routes as agency
from plaza.api import automation_routes as auto
from plaza.api import books_routes as books
from plaza.api import conflict_routes as war
from plaza.api import council_routes as council
from plaza.api import heat_routes as heat
from plaza.api import imports_routes as imports
from plaza.api import influence_routes as infl  # PL-M16
from plaza.api import leader_routes as life
from plaza.api import legitimacy_routes as legit  # PL-M19
from plaza.api import logistics_routes as lg
from plaza.api import org_routes as org
from plaza.api import quality_routes as quality
from plaza.api import research_routes as research
from plaza.api import sitdowns_routes as sits  # PL-M15
from plaza.api import supply_routes as sup
from plaza.api import territory_routes as terr
from plaza.config import get_settings
from plaza.db import saves
from plaza.db.models import TurnLogRow
from plaza.sim import actions as act
from plaza.sim.member_views import AttrRangeView
from plaza.sim.recruitment_views import (
    RecruitView,
    offer_hint,
    recruit_view,
    recruitment_view,
)

# The inbox lines recruitment writes, in Plaza's words (no Inbox screen until PL-M8/PL-M9).
TEMPLATES: dict[str, str] = {
    "recruits_arrived": "{count} recruit(s) came forward to work as {role} ({channel}).",
    "recruit_joined": "{name} joined as {role}.",
    "recruit_declined": "{name} turned down the offer to work as {role}.",
    "member_deserted": "{name} has walked away from the organisation.",
    "member_left": "{name} has gone ({reason}).",
    "member_lost": "{name} was lost to the organisation ({reason}).",
    "member_promoted": "{name} was promoted to {rank}.",
    "member_role_changed": "{name} now works as {role}.",
}
RECENT = 30  # tunable-exempt: how many recent lines the screen lists


class RangeOut(BaseModel):
    key: str
    label: str
    group: str
    lo: int
    hi: int


class RecruitOut(BaseModel):
    id: int
    first_name: str
    last_name: str
    age: int
    role: str
    role_label: str
    rank: str
    rank_label: str
    region: str
    region_label: str
    search_id: int
    channel: str
    sponsor_id: int
    sponsor_name: str
    ask_monthly_cents: int
    status: str
    expires_turn: int
    expires_label: str
    met: bool
    pending_offer_id: int | None
    rating: float
    skills: list[RangeOut]
    personality: list[RangeOut]
    potential: str


class PoolOut(BaseModel):
    id: int
    role: str
    role_label: str
    region: str
    region_label: str
    channel: str
    sponsor_id: int
    sponsor_name: str
    opened_label: str
    status: str
    open_recruits: int


class OfferOut(BaseModel):
    id: int
    candidate_id: int
    candidate_name: str
    monthly_cents: int
    made_label: str
    status: str


class RegionOut(BaseModel):
    zone: str
    label: str
    pay_index_bp: int
    is_home: bool


class OptionOut2(BaseModel):
    key: str
    label: str
    role: str | None


class EventOut(BaseModel):
    turn: int
    date_label: str
    text: str


class RecruitmentOut(BaseModel):
    regions: list[RegionOut]
    roles: list[OptionOut2]
    member_roles: list[OptionOut2]  # role is the minimum rank here
    channels: list[OptionOut2]
    policy_mode: str
    policy_pct_bp: int
    policy_min_bp: int
    policy_max_bp: int
    pools: list[PoolOut]
    recruits: list[RecruitOut]
    offers: list[OfferOut]
    recent: list[EventOut]


class OfferHintOut(BaseModel):
    hint: Literal["likely", "uncertain", "unlikely"]
    floor_monthly_cents: int
    ask_monthly_cents: int


class OpenSearchIn(BaseModel):
    kind: Literal["open_search"]
    sponsor_id: int
    region: str
    role: str
    channel: str


class CloseSearchIn(BaseModel):
    kind: Literal["close_search"]
    search_id: int


class MeetIn(BaseModel):
    kind: Literal["meet"]
    candidate_id: int


class CheckIn(BaseModel):
    kind: Literal["check"]
    candidate_id: int


class MakeOfferIn(BaseModel):
    kind: Literal["make_offer"]
    candidate_id: int
    monthly_cents: int = Field(gt=0)


class WithdrawOfferIn(BaseModel):
    kind: Literal["withdraw_offer"]
    offer_id: int


class SetPayPolicyIn(BaseModel):
    kind: Literal["set_pay_policy"]
    mode: Literal["match", "lag", "lead"]
    pct_bp: int = 10_000  # tunable-exempt: match pays 100%


class PromoteIn(BaseModel):
    kind: Literal["promote"]
    person_id: int


class ChangeRoleIn(BaseModel):
    kind: Literal["change_role"]
    person_id: int
    role: str


type ActionIn = Annotated[
    OpenSearchIn
    | CloseSearchIn
    | MeetIn
    | CheckIn
    | MakeOfferIn
    | WithdrawOfferIn
    | SetPayPolicyIn
    | PromoteIn
    | ChangeRoleIn
    | org.CreateUnitIn  # PL-M2: the structure and seats
    | org.RenameUnitIn
    | org.DissolveUnitIn
    | org.SetUnitLeaderIn
    | org.MoveMemberIn
    | org.SetCompartmentIn
    | org.AppointSeatIn
    | org.VacateSeatIn
    | org.SetAuthorityIn
    | org.OpenPlanIn
    | org.ClosePlanIn
    | terr.AssignUnitIn  # PL-M3a: territory
    | terr.ReleasePlazaIn
    | terr.SetPlazaSpendingIn
    | terr.SetTaxLevelIn
    | terr.SetHomePlazaIn
    | sup.OpenSiteIn  # PL-M3b: sites and sales
    | sup.UpgradeSiteIn
    | sup.CloseSiteIn
    | sup.AssignSiteCrewIn
    | sup.SetSitePlanIn
    | sup.SetSellCapIn
    | sup.SetCutIn  # PL-M7d
    | books.BuyFrontIn  # PL-M4: the books
    | books.SellFrontIn
    | books.SetLaunderingIn
    | books.PayLeaderIn
    | books.PayBackIn
    | books.BorrowIn
    | books.RepayIn
    | lg.OpenRouteIn  # PL-M3c: routes
    | lg.CloseRouteIn
    | lg.AssignRouteCrewIn
    | lg.SetRouteLoadIn
    | lg.SetRouteCashIn
    | council.AppointHolderIn  # PL-M6: the council
    | council.RemoveHolderIn
    | council.ProposeIn
    | council.LobbyIn
    | council.CastVoteIn
    | agency.RespondCaseIn  # PL-M5b: cases and suspects
    | agency.ReassignSuspectIn
    | agency.CutOutIn
    | agency.ExpelIn
    | war.SetWarIntensityIn  # PL-M7b: wars and alliances
    | war.SetWarSpendingIn
    | war.ProposeTruceIn
    | war.AnswerTruceIn
    | war.ProposeAllianceIn
    | war.BreakAllianceIn
    | war.AnswerAllianceIn  # PL-M14
    | imports.BuyImportIn  # PL-M7c: buying an imported product
    | auto.SetAreaOwnerIn  # PL-M17: the Automation screen
    | auto.AutomateAllIn
    | auto.SetAreaLimitIn
    | auto.SetAreaPriorityIn
    | auto.SetAreaOptionsIn
    | auto.SetGuardrailIn
    | auto.AnswerProposalIn
    | auto.SetOwnerTemperIn  # PL-M18
    | life.SetLifestyleIn  # PL-M18: the leader and the family
    | life.SetProtectionIn
    | life.SetFamilyTimeIn
    | life.BringInHeirIn
    | life.RestIn
    | life.PushOnIn
    | life.GoToGroundIn
    | life.ContinueDynastyIn
    | life.EndCampaignIn
    | infl.SetReachIn  # PL-M16: reach
    | research.StartResearchIn  # PL-M11: research
    | research.StopResearchIn
    | research.AssignResearcherIn
    | legit.FoundGroupIn  # PL-M19: the lawful group and the exit
    | legit.JoinGroupIn
    | legit.LeaveGroupIn
    | legit.ExpandBusinessIn
    | legit.DeclareExitIn
    | legit.WithdrawExitIn
    | sits.OpenSitdownIn  # PL-M15: sit-downs
    | sits.SitdownRoundIn
    | sits.CloseSitdownIn,
    Field(discriminator="kind"),
]


class ActionOut(BaseModel):
    messages: list[str]  # what the action changed, in the inbox's words


def _action(body: Any) -> act.Action:
    if isinstance(body, org.ORG_BODIES):  # PL-M2
        return org.to_action(body)
    if isinstance(body, terr.TERRITORY_BODIES):  # PL-M3a
        return terr.to_action(body)
    if isinstance(body, sup.SUPPLY_BODIES):  # PL-M3b
        return sup.to_action(body)
    if isinstance(body, books.BOOKS_BODIES):  # PL-M4
        return books.to_action(body)
    if isinstance(body, lg.LOGISTICS_BODIES):  # PL-M3c
        return lg.to_action(body)
    if isinstance(body, council.COUNCIL_BODIES):  # PL-M6
        return council.to_action(body)
    if isinstance(body, agency.ENFORCEMENT_BODIES):  # PL-M5b
        return agency.to_action(body)
    if isinstance(body, war.CONFLICT_BODIES):  # PL-M7b
        return war.to_action(body)
    if isinstance(body, imports.IMPORTS_BODIES):  # PL-M7c
        return imports.to_action(body)
    if isinstance(body, auto.AUTOMATION_BODIES):  # PL-M17
        return auto.to_action(body)
    if isinstance(body, infl.INFLUENCE_BODIES):  # PL-M16
        return infl.to_action(body)
    if isinstance(body, life.LEADER_BODIES):  # PL-M18
        return life.to_action(body)
    if isinstance(body, research.RESEARCH_BODIES):  # PL-M11
        return research.to_action(body)
    if isinstance(body, legit.LEGITIMACY_BODIES):  # PL-M19
        return legit.to_action(body)
    if isinstance(body, sits.SITDOWN_BODIES):  # PL-M15
        return sits.to_action(body)
    fields = body.model_dump(exclude={"kind"})
    match body.kind:
        case "open_search":
            return act.OpenSearch(**fields)
        case "close_search":
            return act.CloseSearch(**fields)
        case "meet":
            return act.Meet(**fields)
        case "check":
            return act.Check(**fields)
        case "make_offer":
            return act.MakeOffer(**fields)
        case "withdraw_offer":
            return act.WithdrawOffer(**fields)
        case "set_pay_policy":
            return act.SetPayPolicy(**fields)
        case "promote":
            return act.Promote(**fields)
        case _:
            return act.ChangeRole(**fields)


def render(template: str | None, params: dict[str, Any]) -> str | None:
    every = (
        TEMPLATES
        | terr.TEMPLATES
        | sup.TEMPLATES
        | books.TEMPLATES
        | lg.TEMPLATES
        | council.TEMPLATES
        | heat.TEMPLATES  # PL-M5a
        | agency.TEMPLATES  # PL-M5b
        | war.TEMPLATES  # PL-M7b
        | imports.TEMPLATES  # PL-M7c
        | quality.TEMPLATES  # PL-M7d
        | auto.TEMPLATES  # PL-M17
        | infl.TEMPLATES  # PL-M16
        | life.TEMPLATES  # PL-M18
        | research.TEMPLATES  # PL-M11
        | legit.TEMPLATES  # PL-M19
        | sits.TEMPLATES  # PL-M15
    )
    text = None if template is None else every.get(template)
    if text is None:
        return None
    params = lg.render_params(template, params)  # PL-M3c: an outcome in Plaza's words
    params = agency.render_params(template, params)  # PL-M5b
    params = war.render_params(template, params)  # PL-M7b
    params = auto.render_params(template, params)  # PL-M17
    params = life.render_params(template, params)  # PL-M18
    params = legit.render_params(template, params)  # PL-M19
    params = sits.render_params(template, params)  # PL-M15
    return text.format_map({k: str(v) for k, v in params.items()})


def _ranges(views: tuple[AttrRangeView, ...]) -> list[RangeOut]:
    return [RangeOut(key=r.key, label=r.label, group=r.group, lo=r.lo, hi=r.hi) for r in views]


def _recruit(v: RecruitView, state: CoreState) -> RecruitOut:
    return RecruitOut(
        id=v.id,
        first_name=v.first_name,
        last_name=v.last_name,
        age=v.age,
        role=v.role,
        role_label=v.role_label,
        rank=v.rank,
        rank_label=v.rank_label,
        region=v.region,
        region_label=v.region_label,
        search_id=v.search_id,
        channel=v.channel,
        sponsor_id=v.sponsor_id,
        sponsor_name=v.sponsor_name,
        ask_monthly_cents=v.ask_monthly_cents,
        status=v.status,
        expires_turn=v.expires_turn,
        expires_label=format_turn(v.expires_turn, state.meta.start_ym),
        met=v.met,
        pending_offer_id=v.pending_offer_id,
        rating=v.rating,
        skills=_ranges(v.skills),
        personality=_ranges(v.personality),
        potential=v.potential,
    )


def _recent(slug: str, state: CoreState) -> list[EventOut]:
    path = saves.open_save(get_settings().resolved_save_dir(), slug)
    with saves.session_for(path) as session:
        rows = session.scalars(
            select(TurnLogRow)
            .where(TurnLogRow.template.in_(tuple(TEMPLATES)))
            .order_by(TurnLogRow.id.desc())
            .limit(RECENT)
        )
        out = []
        for r in rows:
            text = render(r.template, dict(json.loads(r.params_json)))
            if text is not None:
                out.append(
                    EventOut(
                        turn=r.turn, date_label=format_turn(r.turn, state.meta.start_ym), text=text
                    )
                )
        return out


def add_recruitment_routes(app: FastAPI, errors: dict[int | str, dict[str, Any]]) -> None:
    def load(slug: str) -> CoreState:
        path = saves.open_save(get_settings().resolved_save_dir(), slug)
        state, _ = saves.read_state(path)
        return state

    @app.get(
        "/api/saves/{slug}/recruitment",
        response_model=RecruitmentOut,
        responses=errors,
        operation_id="getRecruitment",
    )
    def get_recruitment(slug: str) -> RecruitmentOut:
        """Regions and rates, the pay policy, pools, open recruits and offers (views only)."""
        state = load(slug)
        v = recruitment_view(state, loader.data_for(state))
        start = state.meta.start_ym
        return RecruitmentOut(
            regions=[
                RegionOut(
                    zone=r.zone, label=r.label, pay_index_bp=r.pay_index_bp, is_home=r.is_home
                )
                for r in v.regions
            ],
            roles=[OptionOut2(key=o.key, label=o.label, role=o.role) for o in v.roles],
            member_roles=[
                OptionOut2(key=o.key, label=o.label, role=o.role) for o in v.member_roles
            ],
            channels=[OptionOut2(key=o.key, label=o.label, role=o.role) for o in v.channels],
            policy_mode=v.policy_mode,
            policy_pct_bp=v.policy_pct_bp,
            policy_min_bp=v.policy_min_bp,
            policy_max_bp=v.policy_max_bp,
            pools=[
                PoolOut(
                    id=p.id,
                    role=p.role,
                    role_label=p.role_label,
                    region=p.region,
                    region_label=p.region_label,
                    channel=p.channel,
                    sponsor_id=p.sponsor_id,
                    sponsor_name=p.sponsor_name,
                    opened_label=format_turn(p.opened_turn, start),
                    status=p.status,
                    open_recruits=p.open_recruits,
                )
                for p in v.pools
            ],
            recruits=[_recruit(r, state) for r in v.recruits],
            offers=[
                OfferOut(
                    id=o.id,
                    candidate_id=o.candidate_id,
                    candidate_name=o.candidate_name,
                    monthly_cents=o.monthly_cents,
                    made_label=format_turn(o.made_turn, start),
                    status=o.status,
                )
                for o in v.offers
            ],
            recent=_recent(slug, state),
        )

    @app.get(
        "/api/saves/{slug}/recruitment/recruits/{person_id}",
        response_model=RecruitOut,
        responses=errors,
        operation_id="getRecruit",
    )
    def get_recruit(slug: str, person_id: int) -> RecruitOut:
        state = load(slug)
        return _recruit(recruit_view(state, person_id, loader.data_for(state)), state)

    @app.get(
        "/api/saves/{slug}/recruitment/offer-hint",
        response_model=OfferHintOut,
        responses=errors,
        operation_id="getOfferHint",
    )
    def get_offer_hint(
        slug: str,
        candidate_id: int,
        monthly_cents: Annotated[int, Query(gt=0)],
    ) -> OfferHintOut:
        """How an offer is likely to be received, from what the organisation knows."""
        state = load(slug)
        v = offer_hint(state, candidate_id, monthly_cents, loader.data_for(state))
        return OfferHintOut(
            hint=v.hint,
            floor_monthly_cents=v.floor_monthly_cents,
            ask_monthly_cents=v.ask_monthly_cents,
        )

    @app.post(
        "/api/saves/{slug}/actions",
        response_model=ActionOut,
        responses=errors,
        operation_id="act",
    )
    def post_action(slug: str, body: ActionIn) -> ActionOut:
        """One immediate action, in its own transaction (TST ADR-0014)."""
        path = saves.open_save(get_settings().resolved_save_dir(), slug)
        out = saves.run_action(path, loader.game_data(), _action(body))
        messages = [render(i.template, dict(i.params)) for i in out.log]
        return ActionOut(messages=[m for m in messages if m is not None])

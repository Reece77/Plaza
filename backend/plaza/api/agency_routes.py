"""The agency and cases API (PL-M5b sub-task 13): the Agency page (budget and pressure as
bands, priority levels, capability levels, the era, past shocks and the year's warnings
with Explain by band), Investigations (discovered cases with their shown odds range and the
responses open now, and Explain by band), the action bodies, and the inbox lines.

Responses are built only from `plaza.sim.agency_views` (SC-0008): no exact budget, pressure,
utility, odds or intel, and nothing that tells whether a member has flipped.
"""

from __future__ import annotations

from typing import Any, Final, Literal

from fastapi import APIRouter
from pydantic import BaseModel

from plaza import loader
from plaza.config import get_settings
from plaza.db import saves
from plaza.sim import enforcement_actions as acts
from plaza.sim.agency_views import (
    CAPABILITY_LABELS,
    RESPONSE_LABELS,
    AgencyView,
    PlazaCaseView,
    TermBand,
    WarningView,
    agency_abroad_view,
    agency_view,
    cases_summary,
    discovered_cases,
    explain_case,
    explain_warning,
)

TEMPLATES: Final[dict[str, str]] = {
    "agency_shock": "{who} answered a policy change: {shock}.",
    "world_entry": "{generated}World news: {title}.",  # PL-M13: every dated or generated entry
    "world_notice": "{notice}",  # PL-M13: January 2026, the generated years begin
    "agency_capability": "{who}'s {capability} rose to level {level}.",
    "agency_attention": "Warning: {whose} attention is on {subject}.",
    "case_discovered": "A case on {subject} has come to light, at {stage}.",
    "case_stage": "The case on {subject} has moved to {stage}.",
    "case_dropped": "The case on {subject} was dropped.",
    "case_closed": "The case on {subject} has ended: {outcome}.",
    "case_response": "Case response: {response}.",
    "site_raided": "The {site} was raided{closed}.",
    "route_interdicted": "Shipments on {route} were intercepted; {lots} lots in transit were"
    " lost{worth}.",
    "leader_custody": "{name} was arrested and is held in custody.",
    "leader_released": "The leader was released from custody.",
    "informant_revealed": "{name} was revealed as an informant.",
    "suspect_reassigned": "{name} was reassigned.",
    "member_cut_out": "{name} was cut out of the loop.",
}

OUTCOME_LABELS: Final = {
    "convicted": "convicted",
    "acquitted": "acquitted",
    "plea": "a plea",
    "dropped": "dropped",
}
STAGE_LABELS: Final = {
    "surveillance": "surveillance",
    "investigation": "investigation",
    "action": "action",
    "indictment": "indictment",
    "trial": "trial",
}

type Kind = Literal["organisation", "person", "site", "route", "front"]


WORTH_TEMPLATES: Final = frozenset({"route_interdicted", "product_seized"})  # PL-M10c


def render_params(template: str | None, params: dict[str, Any]) -> dict[str, Any]:
    """Keys in Plaza's words."""
    if template in ("agency_shock", "agency_capability", "agency_attention"):
        office = params.get("agency")  # PL-M14b: Europe's agency names itself
        who = "The agency" if office is None else f"The {office}"
        whose = "the agency's" if office is None else f"the {office}'s"
        params = {**params, "who": who, "whose": whose}
    if template in WORTH_TEMPLATES:  # PL-M10c: product lost names its value at cost
        worth = f", worth {params['value']} at cost" if "value" in params else ""
        return {**params, "worth": worth}
    if template == "agency_shock" and "shock" in params:
        shock = loader.game_data().policy_shocks.shock(str(params["shock"]))
        if shock is None and "title" in params:  # PL-M13: a generated entry names itself
            return {**params, "shock": f"{params['title']} [Generated]"}
        return {**params, "shock": params["shock"] if shock is None else shock.title}
    if template == "world_entry":  # PL-M13: generated entries are marked (ADR PL-0019)
        return {
            **params,
            "generated": "[Generated] " if str(params.get("generated")) == "1" else "",
        }
    if template == "agency_capability" and "capability" in params:
        key = str(params["capability"])
        return {**params, "capability": CAPABILITY_LABELS.get(key, key).lower()}
    if template == "case_closed" and "outcome" in params:
        return {**params, "outcome": OUTCOME_LABELS.get(str(params["outcome"]), params["outcome"])}
    if template == "case_response" and "response" in params:
        key = str(params["response"])
        return {**params, "response": RESPONSE_LABELS.get(key, key).lower()}
    if template == "site_raided":
        seized = str(params.get("equipment")) == "1"
        closed = "; its equipment was seized and it closed" if seized else "; it stops for a time"
        return {**params, "closed": closed}
    return params


# --- responses -------------------------------------------------------------------------------


class TermBandOut(BaseModel):
    key: str
    label: str
    band: str


class WarningOut(BaseModel):
    kind: str
    target_id: int
    name: str
    attention: Literal["watched", "targeted"]
    case_opened: bool
    terms: list[TermBandOut]


class PriorityOut(BaseModel):
    product: str
    name: str
    level: int  # 0-100 in 5-point steps (PL-M7c)


class CapabilityOut(BaseModel):
    key: str
    label: str
    level: int


class ShockOut(BaseModel):
    year: int
    month: int
    title: str
    generated: bool = False  # PL-M13: shown as Generated; not a forecast (ADR PL-0019)


class AgencyOut(BaseModel):
    name: str
    budget: str
    budget_trend: Literal["rising", "steady", "falling"]
    pressure: str
    priorities: list[PriorityOut]
    capabilities: list[CapabilityOut]
    era: str
    shocks: list[ShockOut]
    warnings: list[WarningOut]
    warnings_year: int
    custody: bool
    death_note: str
    abroad: AgencyOut | None = None  # PL-M14b: Europe's agency, once Europe is open


class CaseOut(BaseModel):
    id: int
    kind: str
    target_id: int
    subject: str
    stage: str
    stage_ends_soon: bool
    odds_low_pct: int
    odds_high_pct: int
    responses: list[str]
    responses_made: list[str]
    outcome: str | None
    discovered_turn: int
    closed_turn: int | None
    arrested: int
    holds_leader: bool


class CasesSummaryOut(BaseModel):
    open: int
    warned: int
    furthest: str | None
    custody: bool


class CasesOut(BaseModel):
    summary: CasesSummaryOut
    cases: list[CaseOut]


class CaseExplainOut(BaseModel):
    case: CaseOut
    terms: list[TermBandOut]


def _terms(items: tuple[TermBand, ...]) -> list[TermBandOut]:
    return [TermBandOut(key=t.key, label=t.label, band=t.band) for t in items]


def agency_out(v: AgencyView) -> AgencyOut:
    return AgencyOut(
        name=v.name,
        budget=v.budget,
        budget_trend="rising"
        if v.budget_trend == "rising"
        else ("falling" if v.budget_trend == "falling" else "steady"),
        pressure=v.pressure,
        priorities=[
            PriorityOut(product=p.product, name=p.name, level=p.level) for p in v.priorities
        ],
        capabilities=[
            CapabilityOut(key=c.key, label=c.label, level=c.level) for c in v.capabilities
        ],
        era=v.era,
        shocks=[
            ShockOut(year=s.year, month=s.month, title=s.title, generated=s.generated)
            for s in v.shocks
        ],
        warnings=[warning_out(w) for w in v.warnings],
        warnings_year=v.warnings_year,
        custody=v.custody,
        death_note=v.death_note,
    )


def warning_out(v: WarningView) -> WarningOut:
    return WarningOut(
        kind=v.kind,
        target_id=v.target_id,
        name=v.name,
        attention="targeted" if v.attention == "targeted" else "watched",
        case_opened=v.case_opened,
        terms=_terms(v.bands),
    )


def case_out(v: PlazaCaseView) -> CaseOut:
    return CaseOut(
        id=v.id,
        kind=v.kind,
        target_id=v.target_id,
        subject=v.subject,
        stage=v.stage,
        stage_ends_soon=v.stage_ends_soon,
        odds_low_pct=v.odds_low_pct,
        odds_high_pct=v.odds_high_pct,
        responses=list(v.responses),
        responses_made=list(v.responses_made),
        outcome=v.outcome,
        discovered_turn=v.discovered_turn,
        closed_turn=v.closed_turn,
        arrested=v.arrested,
        holds_leader=v.holds_leader,
    )


# --- actions (one body per kind) ---------------------------------------------------------


class RespondCaseIn(BaseModel):
    kind: Literal["respond_case"]
    case_id: int
    response: Literal["retain_counsel", "plead"]


class ReassignSuspectIn(BaseModel):
    kind: Literal["reassign_suspect"]
    person_id: int
    unit_id: int | None  # None: directly under the leader


class CutOutIn(BaseModel):
    kind: Literal["cut_out"]
    person_id: int


class ExpelIn(BaseModel):
    kind: Literal["expel"]
    person_id: int


ENFORCEMENT_BODIES: Final = (RespondCaseIn, ReassignSuspectIn, CutOutIn, ExpelIn)


def to_action(body: Any) -> acts.EnforcementAction:
    fields = body.model_dump(exclude={"kind"})
    match body.kind:
        case "respond_case":
            return acts.RespondCase(**fields)
        case "reassign_suspect":
            return acts.ReassignSuspect(**fields)
        case "cut_out":
            return acts.CutOut(**fields)
        case _:
            return acts.Expel(**fields)


def register(errors: dict[int | str, dict[str, Any]]) -> APIRouter:
    router = APIRouter()

    def _read(slug: str) -> Any:
        path = saves.open_save(get_settings().resolved_save_dir(), slug)
        state, _balances = saves.read_state(path)
        return state, loader.data_for(state)

    @router.get(
        "/api/saves/{slug}/agency",
        response_model=AgencyOut,
        responses=errors,
        operation_id="getAgency",
    )
    def get_agency(slug: str) -> AgencyOut:
        """The agency by band: budget, pressure, priorities, capabilities, shocks, warnings."""
        state, data = _read(slug)
        out = agency_out(agency_view(state, data))
        office = agency_abroad_view(state, data)  # PL-M14b
        return out if office is None else out.model_copy(update={"abroad": agency_out(office)})

    @router.get(
        "/api/saves/{slug}/agency/explain/{kind}/{target_id}",
        response_model=WarningOut,
        responses=errors,
        operation_id="getAgencyExplain",
    )
    def get_agency_explain(slug: str, kind: Kind, target_id: int) -> WarningOut:
        """A warning's terms, each by band."""
        state, data = _read(slug)
        return warning_out(explain_warning(state, data, kind, target_id))

    @router.get(
        "/api/saves/{slug}/cases",
        response_model=CasesOut,
        responses=errors,
        operation_id="getCases",
    )
    def get_cases(slug: str) -> CasesOut:
        """Discovered cases: open ones by stage, then closed ones."""
        state, data = _read(slug)
        s = cases_summary(state, data)
        return CasesOut(
            summary=CasesSummaryOut(
                open=s.open, warned=s.warned, furthest=s.furthest, custody=s.custody
            ),
            cases=[case_out(v) for v in discovered_cases(state, data)],
        )

    @router.get(
        "/api/saves/{slug}/cases/{case_id}/explain",
        response_model=CaseExplainOut,
        responses=errors,
        operation_id="getCaseExplain",
    )
    def get_case_explain(slug: str, case_id: int) -> CaseExplainOut:
        """A discovered case's odds terms, each by band."""
        state, data = _read(slug)
        x = explain_case(state, data, case_id)
        return CaseExplainOut(case=case_out(x.case), terms=_terms(x.terms))

    return router

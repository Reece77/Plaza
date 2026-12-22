"""The legitimacy API (PL-M19 sub-task 7; ADR PL-0018): the lawful group, the exit's conditions
with Explain, the exit's result, the score, the bodies for `POST /actions`, and the inbox's
lines.

Responses are built only from `plaza.sim.legitimacy.views` (SC-0008): an undiscovered case, the
trace's chance and every draw stay in the engine. Every line reports a result (ADR PL-0008).
"""

from __future__ import annotations

from dataclasses import asdict
from typing import Any, Final, Literal

from fastapi import APIRouter
from pydantic import BaseModel

from plaza import loader
from plaza.config import get_settings
from plaza.db import saves
from plaza.sim.legitimacy import actions as acts
from plaza.sim.legitimacy.views import CAUSES, RESETS, exit_result, explain, final_score
from plaza.sim.legitimacy.views import legitimacy_view as build_view

TEMPLATES: Final[dict[str, str]] = {
    "group_founded": "The lawful group is founded.",
    "group_joined": "{business} joined the lawful group and launders nothing more.",
    "group_left": "{business} left the lawful group.",
    "business_expanding": "{business} is building level {level}.",
    "business_lost": "The lawful group lost a business.",
    "clean_clock_reset": "A business's clean record starts again: {cause}.",
    "front_audit_clear": "An audit of a business in the lawful group found nothing.",
    "business_traced": "An asset trace took part of a business: ${amount}.",
    "exit_declared": "The exit is declared. The review has begun.",
    "exit_withdrawn": "The exit was withdrawn.",
    "exit_failed": "The exit failed: {causes}.",
    "exit_complete": "The review is over. The organisation is behind you.",
}

type Unit = Literal["cents", "months", "pct", "count", "label"]


def render_params(template: str | None, params: dict[str, Any]) -> dict[str, Any]:
    """The lines' causes and amounts in the screen's words."""
    if template == "clean_clock_reset":
        return {**params, "cause": RESETS.get(str(params.get("cause")), "")}
    if template == "exit_failed":
        keys = str(params.get("causes", "")).split(",")
        return {**params, "causes": "; ".join(CAUSES.get(k, k).lower() for k in keys)}
    if template == "business_traced":
        return {**params, "amount": f"{int(params.get('amount', 0)) // 100:,}"}
    return params


class ConditionOut(BaseModel):
    key: str
    label: str
    met: bool
    value: int
    needed: int
    unit: Unit
    text: str
    progress_pct: int


class BusinessOut(BaseModel):
    front_id: int
    type_name: str
    plaza: str
    level: int
    max_level: int
    building_until: str | None
    value_cents: int
    seasoned_cents: int
    clean_months: int
    clean_needed: int
    revenue_cents: int
    costs_cents: int
    frozen: bool
    last_reset: str | None
    expand_cost_cents: int | None


class GroupCandidateOut(BaseModel):
    front_id: int
    type_name: str
    plaza: str
    value_cents: int
    planned_cents: int
    frozen: bool


class ExitAttemptOut(BaseModel):
    started: str
    ended: str
    outcome: str
    causes: list[str]


class LegitimacyOut(BaseModel):
    founded: bool
    founded_label: str | None
    can_act: bool
    can_found: bool
    status: Literal["none", "building", "ready", "waiting", "review", "complete"]
    in_review: bool
    review_months_done: int
    review_months: int
    can_declare: bool
    wait_until: str | None
    conditions: list[ConditionOut]
    businesses: list[BusinessOut]
    candidates: list[GroupCandidateOut]
    group_value_cents: int
    clean_cash_cents: int
    leader_account_cents: int
    nearness_pct: int
    scrutiny_band: str
    trace_band: str
    last_trace: str | None
    last_trace_cents: int
    attempts: list[ExitAttemptOut]


class LegitimacyExplainLineOut(BaseModel):
    label: str
    value: int
    unit: Unit
    text: str


class LegitimacyExplainOut(BaseModel):
    subject: str
    title: str
    met: bool | None
    lines: list[LegitimacyExplainLineOut]
    note: str


class ScoreLineOut(BaseModel):
    key: str
    label: str
    value: int
    unit: Unit
    points: int
    cap: int


class ScoreOut(BaseModel):
    total: int
    lines: list[ScoreLineOut]


class ResultLineOut(BaseModel):
    label: str
    value: int
    unit: Unit


class ExitResultOut(BaseModel):
    date_label: str
    founded_label: str
    years_from_founding: int
    businesses: list[BusinessOut]
    attempts: list[ExitAttemptOut]
    wealth_retained_cents: int
    group_value_cents: int
    clean_cash_cents: int
    leader_account_cents: int
    left_behind: list[ResultLineOut]
    score: ScoreOut


class FoundGroupIn(BaseModel):
    kind: Literal["found_group"]


class JoinGroupIn(BaseModel):
    kind: Literal["join_group"]
    front_id: int


class LeaveGroupIn(BaseModel):
    kind: Literal["leave_group"]
    front_id: int


class ExpandBusinessIn(BaseModel):
    kind: Literal["expand_business"]
    front_id: int


class DeclareExitIn(BaseModel):
    kind: Literal["declare_exit"]


class WithdrawExitIn(BaseModel):
    kind: Literal["withdraw_exit"]


LEGITIMACY_BODIES: Final = (
    FoundGroupIn,
    JoinGroupIn,
    LeaveGroupIn,
    ExpandBusinessIn,
    DeclareExitIn,
    WithdrawExitIn,
)


def to_action(body: Any) -> acts.LegitimacyAction:
    fields = body.model_dump(exclude={"kind"})
    match body.kind:
        case "found_group":
            return acts.FoundGroup()
        case "join_group":
            return acts.JoinGroup(**fields)
        case "leave_group":
            return acts.LeaveGroup(**fields)
        case "expand_business":
            return acts.ExpandBusiness(**fields)
        case "declare_exit":
            return acts.DeclareExit()
        case _:
            return acts.WithdrawExit()


def register(errors: dict[int | str, dict[str, Any]]) -> APIRouter:
    router = APIRouter()

    def _read(slug: str) -> Any:
        path = saves.open_save(get_settings().resolved_save_dir(), slug)
        state, balances = saves.read_state(path)
        return state, loader.data_for(state), balances

    @router.get(
        "/api/saves/{slug}/legitimacy",
        response_model=LegitimacyOut,
        responses=errors,
        operation_id="getLegitimacy",
    )
    def get_legitimacy(slug: str) -> LegitimacyOut:
        """The lawful group, the exit's four conditions with progress, the scrutiny and tracing
        bands, the review and past attempts."""
        return LegitimacyOut(**asdict(build_view(*_read(slug))))

    @router.get(
        "/api/saves/{slug}/legitimacy/explain/{subject}",
        response_model=LegitimacyExplainOut,
        responses=errors,
        operation_id="explainLegitimacy",
    )
    def explain_legitimacy(slug: str, subject: str) -> LegitimacyExplainOut:
        """A condition (wealth, clean_years, heat, case), the scrutiny or the trace, by term."""
        state, data, _balances = _read(slug)
        return LegitimacyExplainOut(**asdict(explain(state, data, subject)))

    @router.get(
        "/api/saves/{slug}/exit",
        response_model=ExitResultOut,
        responses=errors,
        operation_id="getExitResult",
    )
    def get_exit_result(slug: str) -> ExitResultOut:
        """The lawful exit's result (409 `no_result_yet` before one)."""
        return ExitResultOut(**asdict(exit_result(*_read(slug))))

    @router.get(
        "/api/saves/{slug}/score",
        response_model=ScoreOut,
        responses=errors,
        operation_id="getScore",
    )
    def get_score(slug: str) -> ScoreOut:
        """The campaign's score by part (409 `no_result_yet` while it runs)."""
        return ScoreOut(**asdict(final_score(*_read(slug))))

    return router

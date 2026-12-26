"""The conflict API (PL-M7b sub-task 24): wars, a war, Explain on strength and the shift, and
alliances; the war and alliance actions' bodies for `POST /actions`; the inbox's war lines.

Responses are built only from `plaza.sim.conflict_views` (SC-0008): the player's own figures,
a rival's strength as an estimate from its band, control on a rival's plaza as a word. No
response carries a rival's true strength, control, cash, heat, morale or intel. Every line
reports an outcome (ADR PL-0008).
"""

from __future__ import annotations

from typing import Any, Final, Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field
from simcore.kernel.calendar import format_turn

from plaza import loader
from plaza.config import get_settings
from plaza.db import saves
from plaza.sim import conflict_actions as acts
from plaza.sim.conflict_views import (
    AllianceView,
    ExplainLine,
    SideView,
    WarExplain,
    WarView,
    alliances_view,
    explain_shift,
    explain_strength,
    war_detail,
    wars_view,
)
from plaza.sim.state import PLAYER_ORG_ID

INTENSITY_LABELS: Final = {
    "pressure": "pressure",
    "open_conflict": "open conflict",
    "all_out": "all-out",
}
END_LABELS: Final = {
    "truce": "a truce",
    "exhaustion": "exhaustion",
    "collapse": "a collapse",
    "agency": "the agency's pressure",
    "taken": "every plaza decided",
    "withdrawn": "withdrawal",
}

TEMPLATES: Final[dict[str, str]] = {
    "war_opened": "{attacker} and {defender} are at war over {plaza}.",
    "war_plaza_taken": "{taker} took {plaza} from {loser}.",
    "war_report": (
        "War between {attacker} and {defender}: control moved in {moved} plaza(s), "
        "{changed} changed hands, {held} held; members lost: {attacker_lost} and "
        "{defender_lost}; heat rose {heat} points, press {press}."
    ),
    "war_ended": "The war between {attacker} and {defender} ended in {reason}.",
    "war_truce_offered": "{rival} offers a truce.",
    "war_truce_refused": "{rival} refused a truce.",
    "war_truce_declined": "The organisation declined the truce.",
    "war_intensity_set": "The war is now fought at {level}.",
    "war_spending_set": "War spending is set to {spending} a month.",
    "alliance_formed": "{a} and {b} are allied.",
    "alliance_broken": "{betrayer} broke its alliance with {betrayed}.",
    "alliance_offered": "{rival} offers an alliance.",
    "alliance_offer_declined": "The organisation declined {rival}'s offer of an alliance.",
    "alliance_offer_lapsed": "{rival}'s offer of an alliance has lapsed.",
    "alliance_break_proposed": "The council will vote on breaking the alliance with {rival}.",
    "council_break_alliance_passed": (
        "The council voted to break the alliance ({yes} for, {no} against)."
    ),
    "council_break_alliance_failed": "The council kept the alliance ({yes} for, {no} against).",
}


def render_params(template: str | None, params: dict[str, Any]) -> dict[str, Any]:
    """Keys in Plaza's words: intensities, ends, points and money."""
    if template == "war_report":
        heat, press = int(params.get("heat_bp", 0)), int(params.get("press_bp", 0))
        return {**params, "heat": heat // 100, "press": press // 100}
    if template == "war_ended" and "reason" in params:
        return {**params, "reason": END_LABELS.get(str(params["reason"]), params["reason"])}
    if template == "war_intensity_set" and "level" in params:
        return {**params, "level": INTENSITY_LABELS.get(str(params["level"]), params["level"])}
    if template == "war_spending_set":
        cents = int(params.get("spending_cents", 0))
        return {**params, "spending": f"${cents // 100:,}"}
    return params


# --- responses -----------------------------------------------------------------------------


class WarFrontOut(BaseModel):
    plaza_id: int
    plaza: str
    holder: str
    control_bp: int | None  # the player's plaza only
    control: str  # firm, steady, shaky or slipping
    shift_bp: int  # last month's change toward the attacker
    changed_hands: bool


class WarSideOut(BaseModel):
    org_id: int
    name: str
    role: Literal["attacker", "defender"]
    intensity: str
    members_lost: int
    spending_cents: int | None
    cost_cents: int | None
    heat_bp: int | None
    press_bp: int | None


class WarTakenOut(BaseModel):
    plaza: str
    taker: str


class WarOut(BaseModel):
    id: int
    status: str
    end_reason: str
    opened_label: str
    ended_label: str | None
    months: int
    player_role: Literal["attacker", "defender", "none"]
    attacker: WarSideOut
    defender: WarSideOut
    fronts: list[WarFrontOut]
    taken: list[WarTakenOut]
    monthly_cost_cents: int | None
    months_of_cash: int | None
    truce_offered: bool
    truce_proposed: bool = False  # PL-M15: by word, this month


class WarsOut(BaseModel):
    wars: list[WarOut]


class WarLineOut(BaseModel):
    label: str
    value: int
    unit: Literal["strength", "bp", "factor", "cents", "count", "months"]


class WarExplainOut(BaseModel):
    war_id: int
    plaza_id: int
    kind: Literal["strength", "shift"]
    org: str
    exact: bool
    base: int
    total: int
    low: int | None
    high: int | None
    unit: Literal["strength", "bp", "factor", "cents", "count", "months"]
    lines: list[WarLineOut]
    notes: list[WarLineOut]


class AllianceOut(BaseModel):
    id: int
    a: str
    b: str
    a_id: int
    b_id: int
    since_label: str
    break_pending: bool


class AlliancesOut(BaseModel):
    alliances: list[AllianceOut]


def _side(v: SideView) -> WarSideOut:
    return WarSideOut(
        org_id=v.org_id,
        name=v.name,
        role=v.role,
        intensity=v.intensity,
        members_lost=v.members_lost,
        spending_cents=v.spending_cents,
        cost_cents=v.cost_cents,
        heat_bp=v.heat_bp,
        press_bp=v.press_bp,
    )


def war_out(v: WarView, start: tuple[int, int]) -> WarOut:
    return WarOut(
        id=v.id,
        status=v.status,
        end_reason=v.end_reason,
        opened_label=format_turn(v.opened_turn, start),
        ended_label=None if v.ended_turn is None else format_turn(v.ended_turn, start),
        months=v.months,
        player_role=v.player_role,
        attacker=_side(v.attacker),
        defender=_side(v.defender),
        fronts=[
            WarFrontOut(
                plaza_id=f.plaza_id,
                plaza=f.plaza,
                holder=f.holder,
                control_bp=f.control_bp,
                control=f.control,
                shift_bp=f.shift_bp,
                changed_hands=f.changed_hands,
            )
            for f in v.fronts
        ],
        taken=[WarTakenOut(plaza=p, taker=o) for p, o in v.taken],
        monthly_cost_cents=v.monthly_cost_cents,
        months_of_cash=v.months_of_cash,
        truce_offered=v.truce_offered,
        truce_proposed=v.truce_proposed,
    )


def _lines(lines: tuple[ExplainLine, ...]) -> list[WarLineOut]:
    return [WarLineOut(label=x.label, value=x.value, unit=x.unit) for x in lines]


def _explain(v: WarExplain) -> WarExplainOut:
    return WarExplainOut(
        war_id=v.war_id,
        plaza_id=v.plaza_id,
        kind=v.kind,
        org=v.org,
        exact=v.exact,
        base=v.base,
        total=v.total,
        low=v.low,
        high=v.high,
        unit=v.unit,
        lines=_lines(v.lines),
        notes=_lines(v.notes),
    )


def _alliance(v: AllianceView, start: tuple[int, int]) -> AllianceOut:
    return AllianceOut(
        id=v.id, a=v.a, b=v.b, a_id=v.a_id, b_id=v.b_id,
        since_label=format_turn(v.since_turn, start), break_pending=v.break_pending,
    )  # fmt: skip


# --- actions (one body per kind) -------------------------------------------------------------


class SetWarIntensityIn(BaseModel):
    kind: Literal["set_war_intensity"]
    war_id: int
    level: Literal["pressure", "open_conflict", "all_out"]


class SetWarSpendingIn(BaseModel):
    kind: Literal["set_war_spending"]
    war_id: int
    monthly_cents: int = Field(ge=0)


class ProposeTruceIn(BaseModel):
    kind: Literal["propose_truce"]
    war_id: int


class AnswerTruceIn(BaseModel):
    kind: Literal["answer_truce"]
    war_id: int
    accept: bool


class ProposeAllianceIn(BaseModel):
    kind: Literal["propose_alliance"]
    rival_id: int


class BreakAllianceIn(BaseModel):
    kind: Literal["break_alliance"]
    alliance_id: int


class AnswerAllianceIn(BaseModel):  # PL-M14
    kind: Literal["answer_alliance"]
    rival_id: int
    accept: bool


CONFLICT_BODIES: Final = (
    SetWarIntensityIn,
    SetWarSpendingIn,
    ProposeTruceIn,
    AnswerTruceIn,
    ProposeAllianceIn,
    BreakAllianceIn,
    AnswerAllianceIn,
)


def to_action(body: Any) -> acts.ConflictAction:
    fields = body.model_dump(exclude={"kind"})
    match body.kind:
        case "set_war_intensity":
            return acts.SetWarIntensity(**fields)
        case "set_war_spending":
            return acts.SetWarSpending(**fields)
        case "propose_truce":
            return acts.ProposeTruce(**fields)
        case "answer_truce":
            return acts.AnswerTruce(**fields)
        case "propose_alliance":
            return acts.ProposeAlliance(**fields)
        case "answer_alliance":
            return acts.AnswerAlliance(**fields)
        case _:
            return acts.BreakAlliance(**fields)


def register(errors: dict[int | str, dict[str, Any]]) -> APIRouter:
    router = APIRouter()

    def _read(slug: str) -> Any:
        path = saves.open_save(get_settings().resolved_save_dir(), slug)
        state, balances = saves.read_state(path)
        return state, balances, loader.data_for(state)

    @router.get(
        "/api/saves/{slug}/wars",
        response_model=WarsOut,
        responses=errors,
        operation_id="getWars",
    )
    def get_wars(slug: str) -> WarsOut:
        """Every war, newest first: the player's with its own costs, and those between rivals."""
        state, balances, data = _read(slug)
        start = state.meta.start_ym
        return WarsOut(wars=[war_out(v, start) for v in wars_view(state, data, balances)])

    @router.get(
        "/api/saves/{slug}/wars/{war_id}",
        response_model=WarOut,
        responses=errors,
        operation_id="getWar",
    )
    def get_war(slug: str, war_id: int) -> WarOut:
        """One war: both sides, the contested plazas, costs and months of cash."""
        state, balances, data = _read(slug)
        return war_out(war_detail(state, data, war_id, balances), state.meta.start_ym)

    @router.get(
        "/api/saves/{slug}/wars/{war_id}/explain/strength/{plaza_id}",
        response_model=WarExplainOut,
        responses=errors,
        operation_id="explainWarStrength",
    )
    def get_strength(
        slug: str, war_id: int, plaza_id: int, org_id: int = PLAYER_ORG_ID
    ) -> WarExplainOut:
        """One side's strength on a plaza: the player's term by term, a rival's estimated."""
        state, _balances, data = _read(slug)
        return _explain(explain_strength(state, data, war_id, plaza_id, org_id))

    @router.get(
        "/api/saves/{slug}/wars/{war_id}/explain/shift/{plaza_id}",
        response_model=WarExplainOut,
        responses=errors,
        operation_id="explainWarShift",
    )
    def get_shift(slug: str, war_id: int, plaza_id: int) -> WarExplainOut:
        """Last month's shift on a plaza and what made it."""
        state, _balances, data = _read(slug)
        return _explain(explain_shift(state, data, war_id, plaza_id))

    @router.get(
        "/api/saves/{slug}/alliances",
        response_model=AlliancesOut,
        responses=errors,
        operation_id="getAlliances",
    )
    def get_alliances(slug: str) -> AlliancesOut:
        """Every alliance, the player's and rivals'."""
        state, _balances, _data = _read(slug)
        start = state.meta.start_ym
        return AlliancesOut(alliances=[_alliance(v, start) for v in alliances_view(state)])

    return router

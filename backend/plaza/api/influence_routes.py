"""The influence API (PL-M16 sub-task 8): reach by plaza and institution type, Explain on a
line, the `set_reach` body for `POST /actions`, and the inbox's reach lines.

Responses are built only from `plaza.sim.influence_views` (SC-0008): levels, targets, costs,
relief in points and two bands. No response carries `turned`, a turn or exposure chance, a
namer count or intel. Every line reports a level, a cost or an outcome (ADR PL-0008): reach is
the organisation's quantity in a plaza, and no institution or official acts.
"""

from __future__ import annotations

from dataclasses import asdict
from typing import Any, Final, Literal

from fastapi import APIRouter
from pydantic import BaseModel

from plaza import loader
from plaza.config import get_settings
from plaza.db import saves
from plaza.sim import influence_actions as acts
from plaza.sim.influence_views import explain_line, influence_view

TEMPLATES: Final[dict[str, str]] = {
    "reach_set": "Reach set: {institution} in {plaza}, level {level}.",
    "reach_exposed": "{institution} reach in {plaza} was exposed and lost.",
    "reach_turned": "It had been feeding the agency.",
    "reach_cycle": (
        "The new political cycle cost the organisation part of its reach: politics in"
        " {politics} plazas, courts in {courts}."
    ),
    "reach_shock": (
        "The enforcement shock cost the organisation part of its reach: police in {police}"
        " plazas, customs in {customs}."
    ),
}

type Unit = Literal["cents", "bp", "count", "months", "level", "label"]


class ReachLineOut(BaseModel):
    institution: str
    label: str
    level: int
    level_label: str
    target: int
    target_label: str
    months_to_target: int
    cost_cents: int
    paid_cents: int
    unpaid_cents: int
    exposure_band: str
    risk_band: str
    cooling: bool
    cooling_until: str | None


class PlazaReachOut(BaseModel):
    plaza_id: int
    name: str
    kind: str
    eligible: bool
    lines: list[ReachLineOut]


class InstitutionOut(BaseModel):
    key: str
    label: str
    summary: str


class ReachExposureOut(BaseModel):
    month: str
    plaza: str
    institution: str
    level: int
    revealed: bool


class InfluenceOut(BaseModel):
    turn: int
    max_level: int
    level_labels: list[str]
    institutions: list[InstitutionOut]
    plazas: list[PlazaReachOut]
    monthly_cost_cents: int
    unpaid_cents: int
    lost_this_year: int
    exposures: list[ReachExposureOut]


class ReachExplainLineOut(BaseModel):
    label: str
    value: int
    unit: Unit
    text: str


class InfluenceExplainOut(BaseModel):
    plaza: str
    institution: str
    level: int
    target: int
    cost: list[ReachExplainLineOut]
    build: list[ReachExplainLineOut]
    resets: list[ReachExplainLineOut]
    relief: list[ReachExplainLineOut]
    exposure: list[ReachExplainLineOut]
    risk: list[ReachExplainLineOut]


class SetReachIn(BaseModel):
    kind: Literal["set_reach"]
    plaza_id: int
    institution: str
    level: int


INFLUENCE_BODIES: Final = (SetReachIn,)


def to_action(body: Any) -> acts.InfluenceAction:
    return acts.SetReach(**body.model_dump(exclude={"kind"}))


def register(errors: dict[int | str, dict[str, Any]]) -> APIRouter:
    router = APIRouter()

    def _read(slug: str) -> Any:
        path = saves.open_save(get_settings().resolved_save_dir(), slug)
        state, _balances = saves.read_state(path)
        return state, loader.data_for(state)

    @router.get(
        "/api/saves/{slug}/influence",
        response_model=InfluenceOut,
        responses=errors,
        operation_id="getInfluence",
    )
    def get_influence(slug: str) -> InfluenceOut:
        """Reach by plaza and institution type: level, target, cost, the exposure band, the
        risk band and any cooldown; the month's totals and past exposures."""
        state, data = _read(slug)
        return InfluenceOut(**asdict(influence_view(state, data)))

    @router.get(
        "/api/saves/{slug}/influence/explain/{plaza_id}/{institution}",
        response_model=InfluenceExplainOut,
        responses=errors,
        operation_id="explainInfluence",
    )
    def explain_influence(slug: str, plaza_id: int, institution: str) -> InfluenceExplainOut:
        """A line by term: its cost, build or decay, the resets, each relief in points, and
        the two bands' terms."""
        state, data = _read(slug)
        return InfluenceExplainOut(**asdict(explain_line(state, data, plaza_id, institution)))

    return router

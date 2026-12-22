"""The territory API (PL-M3a sub-task 11): Explain for a plaza's control and yield, the
territory actions' request bodies, and the inbox lines territory writes. The map itself, with
each plaza's holder and values, is `GET /api/saves/{slug}/map` (`plaza.api.app`).

Responses are built only from `plaza.sim.territory_views` (SC-0008).
"""

from __future__ import annotations

from typing import Any, Final, Literal

from fastapi import APIRouter
from pydantic import BaseModel

from plaza import loader
from plaza.config import get_settings
from plaza.db import saves
from plaza.sim import territory_actions as acts
from plaza.sim.territory_views import PlazaExplain, explain_control, explain_yield

# The inbox lines territory writes, in Plaza's words.
TEMPLATES: Final[dict[str, str]] = {
    "claim_started": "{unit} has started a claim on {plaza}.",
    "claim_won": "{plaza} is ours: control has passed the threshold.",
    "claim_lapsed": "The claim on {plaza} has lapsed: no crew works it.",
    "plaza_contested": "{plaza} is contested: control has fallen below the threshold.",
    "plaza_secure": "{plaza} is secure again.",
    "plaza_released": "{plaza} has been released and is unaligned.",
    "region_entered": "The organisation is now present in the {region}.",
    "claim_blocked": "{unit} has left {plaza}: the war there ended, and no claim could be made.",
}


class ExplainLineOut(BaseModel):
    label: str
    value: int
    unit: Literal["bp", "cents", "count", "months"]


class PlazaExplainOut(BaseModel):
    plaza_id: int
    kind: Literal["control", "yield"]
    total: int
    unit: Literal["bp", "cents", "count", "months"]
    lines: list[ExplainLineOut]
    notes: list[ExplainLineOut]


# --- actions (one body per kind) -----------------------------------------------------------


class AssignUnitIn(BaseModel):
    kind: Literal["assign_unit"]
    unit_id: int
    plaza_id: int | None


class ReleasePlazaIn(BaseModel):
    kind: Literal["release_plaza"]
    plaza_id: int


class SetPlazaSpendingIn(BaseModel):
    kind: Literal["set_plaza_spending"]
    plaza_id: int
    upkeep_cents: int
    patronage_cents: int


class SetTaxLevelIn(BaseModel):
    kind: Literal["set_tax_level"]
    plaza_id: int
    level: str


class SetHomePlazaIn(BaseModel):
    kind: Literal["set_home_plaza"]
    plaza_id: int


TERRITORY_BODIES: Final = (
    AssignUnitIn,
    ReleasePlazaIn,
    SetPlazaSpendingIn,
    SetTaxLevelIn,
    SetHomePlazaIn,
)
_ACTIONS: Final[dict[str, type[acts.TerritoryAction]]] = {
    "assign_unit": acts.AssignUnit,
    "release_plaza": acts.ReleasePlaza,
    "set_plaza_spending": acts.SetPlazaSpending,
    "set_tax_level": acts.SetTaxLevel,
    "set_home_plaza": acts.SetHomePlaza,
}


def to_action(body: Any) -> acts.TerritoryAction:
    return _ACTIONS[body.kind](**body.model_dump(exclude={"kind"}))


def _explain(v: PlazaExplain) -> PlazaExplainOut:
    return PlazaExplainOut(
        plaza_id=v.plaza_id,
        kind=v.kind,
        total=v.total,
        unit=v.unit,
        lines=[ExplainLineOut(label=x.label, value=x.value, unit=x.unit) for x in v.lines],
        notes=[ExplainLineOut(label=x.label, value=x.value, unit=x.unit) for x in v.notes],
    )


def register(errors: dict[int | str, dict[str, Any]]) -> APIRouter:
    router = APIRouter()

    @router.get(
        "/api/saves/{slug}/plazas/{plaza_id}/explain/{what}",
        response_model=PlazaExplainOut,
        responses=errors,
        operation_id="explainPlaza",
    )
    def explain_plaza(
        slug: str, plaza_id: int, what: Literal["control", "yield"]
    ) -> PlazaExplainOut:
        """Explain a held or claimed plaza's control (the target's terms) or its yield."""
        path = saves.open_save(get_settings().resolved_save_dir(), slug)
        state, _ = saves.read_state(path)
        data = loader.data_for(state)
        fn = explain_control if what == "control" else explain_yield
        return _explain(fn(state, data, plaza_id))

    return router

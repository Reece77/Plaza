"""The imports API (PL-M7c sub-task 11): producers and their offers, the lanes, imports in
transit, import stock and Explain on landed cost; the `buy_import` body for `POST /actions`;
the inbox's import lines.

Responses are built only from `plaza.sim.imports_views` (SC-0008): a producer's record and
offer, never its reliability or base price factor; an import in transit without its drawn
outcome; the expected loss on a lane as a range. Every line reports an outcome (ADR PL-0008).
"""

from __future__ import annotations

from dataclasses import asdict
from typing import Any, Final, Literal

from fastapi import APIRouter
from pydantic import BaseModel

from plaza import loader
from plaza.config import get_settings
from plaza.db import saves
from plaza.sim import imports_actions as acts
from plaza.sim.imports_views import explain_landed_cost, imports_view

TEMPLATES: Final[dict[str, str]] = {
    "import_bought": "Bought {lots} lots from {producer}.",
    "import_delayed": "Import {shipment} is delayed.",
    "import_result": "Import {shipment} from {producer}, {plaza}: {arrived} arrived, {lost} lost.",
    "producer_unpaid": "{producer} was not paid this month.",
    "producer_refuses": "{producer} refuses to deal until it is paid.",
    "producer_resumes": "{producer} is paid and deals again.",
}

type Unit = Literal["cents", "bp", "lots", "months", "count"]


class ImportOfferOut(BaseModel):
    lots: int
    quality_bp: int
    price_cents: int


class ProducerOut(BaseModel):
    id: int
    name: str
    region: str
    lots_bought: int
    lots_delivered: int
    lots_lost: int
    months_on_time: int
    months_late: int
    late_run: int
    late_step_bp: int
    refuses: bool
    owed_cents: int
    in_transit: bool
    offer: ImportOfferOut | None


class LanePlazaOut(BaseModel):
    plaza_id: int
    key: str
    name: str
    status: str
    toll_bp: int
    toll_to: str | None


class LaneOut(BaseModel):
    key: str
    name: str
    method: str
    method_name: str
    transit_months: int
    plazas: list[LanePlazaOut]


class ImportOut(BaseModel):
    id: int
    producer: str
    lane: str
    plaza: str
    lots: int
    named: bool
    departed_label: str
    due_label: str
    delayed: bool


class ImportResultOut(BaseModel):
    id: int
    producer: str
    lane: str
    plaza: str
    lots: int
    arrived_lots: int
    outcome: str
    named: bool
    resolved_label: str


class ImportStockOut(BaseModel):
    plaza_id: int
    plaza: str
    product: str
    lots: int
    quality_bp: int


class ImportsOut(BaseModel):
    enabled: bool
    product: str
    product_name: str
    turn: int
    producers: list[ProducerOut]
    lanes: list[LaneOut]
    in_transit: list[ImportOut]
    stock: list[ImportStockOut]
    results: list[ImportResultOut]
    owed_cents: int
    lots_bought: int
    lots_arrived: int
    paid_cents: int


class LandedLineOut(BaseModel):
    label: str
    value: int
    unit: Unit


class LandedCostOut(BaseModel):
    producer: str
    lane: str
    plaza: str
    lots: int
    per_lot_cents: int
    total_cents: int
    loss_low_bp: int
    loss_high_bp: int
    onward_route: str | None
    onward_per_lot_cents: int | None
    lines: list[LandedLineOut]
    notes: list[LandedLineOut]


class BuyImportIn(BaseModel):
    kind: Literal["buy_import"]
    producer_id: int
    lane: str
    plaza_id: int


IMPORTS_BODIES: Final = (BuyImportIn,)


def to_action(body: Any) -> acts.ImportsAction:
    return acts.BuyImport(**body.model_dump(exclude={"kind"}))


def register(errors: dict[int | str, dict[str, Any]]) -> APIRouter:
    router = APIRouter()

    def _read(slug: str) -> Any:
        path = saves.open_save(get_settings().resolved_save_dir(), slug)
        state, _balances = saves.read_state(path)
        return state, loader.data_for(state)

    @router.get(
        "/api/saves/{slug}/imports",
        response_model=ImportsOut,
        responses=errors,
        operation_id="getImports",
    )
    def get_imports(slug: str) -> ImportsOut:
        """The producers with their records and this month's offers, the lanes and their
        plazas, imports in transit, import stock at crossings and recent results."""
        state, data = _read(slug)
        return ImportsOut(**asdict(imports_view(state, data)))

    @router.get(
        "/api/saves/{slug}/imports/offers/{producer_id}/explain/landed-cost",
        response_model=LandedCostOut,
        responses=errors,
        operation_id="explainLandedCost",
    )
    def explain_landed(slug: str, producer_id: int, lane: str, plaza: int) -> LandedCostOut:
        """A lot's landed cost from displayed values: the producer's price, the toll and who
        takes it, the expected loss on the lane as a range, and indicative onward haul."""
        state, data = _read(slug)
        return LandedCostOut(**asdict(explain_landed_cost(state, data, producer_id, lane, plaza)))

    return router

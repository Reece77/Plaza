"""The logistics API (PL-M3c sub-task 8): the route catalogue with each route's terms, the
shipments (consignments in transit, named results, the month's flow and cash), Explain for a
route's cost, transit time, risk and capacity, the route actions' request bodies, and the
inbox lines logistics writes.

Responses are built only from `plaza.sim.logistics_views`: a named shipment's outcome is not
served until it is due.
"""

from __future__ import annotations

from typing import Any, Final, Literal

from fastapi import APIRouter
from pydantic import BaseModel
from simcore.kernel.ledger import account_balance

from plaza import loader
from plaza.config import get_settings
from plaza.db import saves
from plaza.sim import logistics_actions as acts
from plaza.sim.logistics import CASH_AWAY
from plaza.sim.logistics_views import (
    EXPLAINS,
    RouteExplain,
    RouteView,
    one_route,
    routes_view,
    shipments_view,
)
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.supply_state import Supply

# The inbox lines logistics writes, in Plaza's words (outcomes, never scenes: ADR PL-0008).
OUTCOME_WORDS: Final[dict[str, str]] = {
    "arrived": "arrived",
    "delayed": "arrived late",
    "partly_seized": "was partly seized",
    "seized": "was seized",
    "stolen": "was stolen",
}
TEMPLATES: Final[dict[str, str]] = {
    "route_opened": "{route} is open.",
    "route_closed": "{route} is closed.",
    "route_undermanned": "{route} has under half the crew it needs.",
    "route_full": "{route} is running full with stock waiting at home.",
    "shipment_delayed": "Shipment {shipment} is delayed.",
    "shipment_result": "Shipment {shipment} on {route}: {outcome}{loss}.",
    "first_cash_home": "The first cash has come home.",
}

type Unit = Literal["bp", "cents", "lots", "count", "months"]


class RouteStopOut(BaseModel):
    key: str
    name: str
    status: str


class RouteLoadOut(BaseModel):
    product: str
    lots: int | None


class RouteOut(BaseModel):
    id: int
    key: str
    name: str
    method: str
    method_name: str
    ratings: dict[str, int]
    path: list[RouteStopOut]
    direct: bool
    carries_cargo: bool
    carries_cash: bool
    open: bool
    crew_unit_id: int | None
    crew_name: str | None
    crew_weight_c: int
    crew_needed: float
    crew_bp: int
    loads: list[RouteLoadOut]
    cash: bool
    capacity_lots: int
    cash_capacity_cents: int
    haul_cents_per_lot: int
    toll_bp: int
    transit_months: int
    risk_bp: int
    heat: int
    in_transit: int
    last_turn: int
    last_lots: int
    last_lost_lots: int
    last_cash_cents: int
    last_haul_cents: int
    last_toll_cents: int
    last_cash_cost_cents: int


class ConsignmentOut(BaseModel):
    id: int
    route_id: int
    route_name: str
    kind: str
    product: str
    lots: int
    cents: int
    named: bool
    departed_turn: int
    departed_label: str
    due_turn: int
    due_label: str
    delayed: bool
    crew_name: str | None
    value_cents: int


class ResultOut(BaseModel):
    id: int
    route_id: int
    route_name: str
    kind: str
    product: str
    lots: int
    cents: int
    departed_turn: int
    resolved_turn: int
    resolved_label: str
    outcome: str
    lost_lots: int
    lost_cents: int
    crew_name: str | None
    value_cents: int


class FlowRowOut(BaseModel):
    route_id: int
    route_name: str
    lots: int
    lost_lots: int
    cash_cents: int
    cost_cents: int


class HomeStockOut(BaseModel):
    product: str
    lots: int


class MarketCashOut(BaseModel):  # PL-M14b
    market: str
    cents: int


class ShipmentsOut(BaseModel):
    turn: int
    stage: int
    cargo_threshold_cents: int | None
    cash_threshold_cents: int | None
    flat_seizure_bp: int
    cash_away_cents: int
    cash_by_market: list[MarketCashOut]  # PL-M14b: what waits in each open market
    cash_in_transit_cents: int
    home_stock: list[HomeStockOut]
    in_transit: list[ConsignmentOut]
    results: list[ResultOut]
    flow: list[FlowRowOut]
    lots_shipped: int
    lots_lost: int
    named_this_month: int
    cash_home_cents: int
    cash_lost_cents: int
    cost_cents: int


class RouteExplainLineOut(BaseModel):
    label: str
    value: int
    unit: Unit


class RouteExplainOut(BaseModel):
    subject: str
    kind: Literal["cost", "transit", "risk", "capacity"]
    total: int
    unit: Unit
    how: Literal["add", "multiply"]
    lines: list[RouteExplainLineOut]
    notes: list[RouteExplainLineOut]


# --- actions (one body per kind) -----------------------------------------------------------


class OpenRouteIn(BaseModel):
    kind: Literal["open_route"]
    route_id: int


class CloseRouteIn(BaseModel):
    kind: Literal["close_route"]
    route_id: int


class AssignRouteCrewIn(BaseModel):
    kind: Literal["assign_route_crew"]
    route_id: int
    unit_id: int | None  # a unit, 0 for the root, or None to leave the route uncrewed


class SetRouteLoadIn(BaseModel):
    kind: Literal["set_route_load"]
    route_id: int
    product: str
    lots: int | None  # None: all the route can carry


class SetRouteCashIn(BaseModel):
    kind: Literal["set_route_cash"]
    route_id: int
    cash: bool


LOGISTICS_BODIES: Final = (
    OpenRouteIn,
    CloseRouteIn,
    AssignRouteCrewIn,
    SetRouteLoadIn,
    SetRouteCashIn,
)


def to_action(body: Any) -> acts.LogisticsAction:
    fields = body.model_dump(exclude={"kind"})
    match body.kind:
        case "open_route":
            return acts.OpenRouteAction(**fields)
        case "close_route":
            return acts.CloseRoute(**fields)
        case "assign_route_crew":
            return acts.AssignRouteCrew(**fields)
        case "set_route_load":
            return acts.SetRouteLoad(**fields)
        case _:
            return acts.SetRouteCash(**fields)


def render_params(template: str | None, params: dict[str, Any]) -> dict[str, Any]:
    """An outcome key in Plaza's words."""
    if template == "shipment_result" and "outcome" in params:
        # PL-M10c: cargo lost names its value at cost (only a loss carries `lost` and `value`)
        loss = (
            f"; {params['lost']} lots lost, worth {params['value']} at cost"
            if "lost" in params and "value" in params
            else ""
        )
        return {
            **params,
            "outcome": OUTCOME_WORDS.get(str(params["outcome"]), params["outcome"]),
            "loss": loss,
        }
    return params


# --- converters ------------------------------------------------------------------------------


def _route(v: RouteView) -> RouteOut:
    return RouteOut(
        **{
            k: getattr(v, k) for k in RouteOut.model_fields if k not in ("path", "loads", "ratings")
        },
        ratings=dict(v.ratings),
        path=[RouteStopOut(key=s.key, name=s.name, status=s.status) for s in v.path],
        loads=[RouteLoadOut(product=x.product, lots=x.lots) for x in v.loads],
    )


def _explain(v: RouteExplain) -> RouteExplainOut:
    return RouteExplainOut(
        subject=v.subject,
        kind=v.kind,
        total=v.total,
        unit=v.unit,
        how=v.how,
        lines=[RouteExplainLineOut(label=x.label, value=x.value, unit=x.unit) for x in v.lines],
        notes=[RouteExplainLineOut(label=x.label, value=x.value, unit=x.unit) for x in v.notes],
    )


def register(errors: dict[int | str, dict[str, Any]]) -> APIRouter:
    router = APIRouter()

    def _read(slug: str) -> Any:
        path = saves.open_save(get_settings().resolved_save_dir(), slug)
        state, balances = saves.read_state(path)
        return state, balances, loader.data_for(state)

    @router.get(
        "/api/saves/{slug}/routes",
        response_model=list[RouteOut],
        responses=errors,
        operation_id="getRoutes",
    )
    def get_routes(slug: str) -> list[RouteOut]:
        """Every catalogue route with its path (and who holds each plaza), its method's
        ratings, whether it is open, its crew and loads, and its terms on the map as it is."""
        state, _, data = _read(slug)
        return [_route(v) for v in routes_view(state, data)]

    @router.get(
        "/api/saves/{slug}/routes/{route_id}",
        response_model=RouteOut,
        responses=errors,
        operation_id="getRoute",
    )
    def get_route(slug: str, route_id: int) -> RouteOut:
        state, _, data = _read(slug)
        return _route(one_route(state, data, route_id))

    @router.get(
        "/api/saves/{slug}/routes/{route_id}/explain/{what}",
        response_model=RouteExplainOut,
        responses=errors,
        operation_id="explainRoute",
    )
    def explain_route(
        slug: str, route_id: int, what: Literal["cost", "transit", "risk", "capacity"]
    ) -> RouteExplainOut:
        """Explain a route's haul cost a lot, transit time, stored risk or capacity."""
        state, _, data = _read(slug)
        return _explain(EXPLAINS[what](state, data, route_id))

    @router.get(
        "/api/saves/{slug}/shipments",
        response_model=ShipmentsOut,
        responses=errors,
        operation_id="getShipments",
    )
    def get_shipments(slug: str) -> ShipmentsOut:
        """Consignments in transit (fixtures), named results (latest first), the month's flow
        by route, home stock, and cash away from home against cash in transit."""
        state, balances, data = _read(slug)
        away = account_balance(balances, PLAYER_ORG_ID, CASH_AWAY)
        v = shipments_view(state, data, away)
        home = [
            HomeStockOut(product=s.product, lots=s.lots)
            for s in state.sub(Supply).stock
            if s.lots > 0
        ]
        return ShipmentsOut(
            turn=v.turn,
            stage=v.stage,
            cargo_threshold_cents=v.cargo_threshold_cents,
            cash_threshold_cents=v.cash_threshold_cents,
            flat_seizure_bp=v.flat_seizure_bp,
            cash_away_cents=v.cash_away_cents,
            cash_by_market=[MarketCashOut(market=n, cents=c) for n, c in v.cash_by_market],
            cash_in_transit_cents=v.cash_in_transit_cents,
            home_stock=home,
            in_transit=[ConsignmentOut(**vars_of(c)) for c in v.in_transit],
            results=[ResultOut(**vars_of(r)) for r in v.results],
            flow=[FlowRowOut(**vars_of(f)) for f in v.flow],
            lots_shipped=v.lots_shipped,
            lots_lost=v.lots_lost,
            named_this_month=v.named_this_month,
            cash_home_cents=v.cash_home_cents,
            cash_lost_cents=v.cash_lost_cents,
            cost_cents=v.cost_cents,
        )

    return router


def vars_of(obj: object) -> dict[str, Any]:
    return {f: getattr(obj, f) for f in obj.__dataclass_fields__}  # type: ignore[attr-defined]

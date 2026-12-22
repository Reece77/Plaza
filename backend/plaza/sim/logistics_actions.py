"""The player's route actions (PL-M3c brief, sub-task 3; TST ADR-0014: immediate actions).

Each is a frozen dataclass with a `kind`, applied at once through sim-core's `ActionRegistry`,
logged in PL-M1b's action log and posted through `POST /actions`. Every rule an action could
break raises a `SimError` and changes nothing. Nothing here draws or posts.

A unit crewing a route keeps its plaza assignment, so it still counts for presence where it
works (Reece's decision 3); a unit crews one site or one route, not both, and so does the root.
A route may open whoever holds the plazas on its path: tolls are its price (decision 9).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Final, Literal

from simcore.actions import ActionRegistry
from simcore.kernel.errors import InvalidActionError
from simcore.kernel.ledger import LedgerEntry
from simcore.kernel.log import LogItem
from simcore.org.actions import find_active_unit
from simcore.org.models import OrgState
from simcore.state import CoreState

from plaza.sim.abroad import open_market
from plaza.sim.data_models import GameData
from plaza.sim.errors import LogisticsRuleError, RouteNotFoundError
from plaza.sim.logistics import market_of, method_of, new_route, route_def
from plaza.sim.logistics_state import Logistics, OpenRoute
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.supply import log_item
from plaza.sim.supply_state import ROOT_CREW, Supply


@dataclass(frozen=True, slots=True)
class OpenRouteAction:
    route_id: int
    kind: Literal["open_route"] = "open_route"


@dataclass(frozen=True, slots=True)
class CloseRoute:
    route_id: int
    kind: Literal["close_route"] = "close_route"


@dataclass(frozen=True, slots=True)
class AssignRouteCrew:
    """A crew or cell works the route (0: the root; None: no crew)."""

    route_id: int
    unit_id: int | None
    kind: Literal["assign_route_crew"] = "assign_route_crew"


@dataclass(frozen=True, slots=True)
class SetRouteLoad:
    """Carry at most `lots` of the product a month on the route (None: all it can carry)."""

    route_id: int
    product: str
    lots: int | None
    kind: Literal["set_route_load"] = "set_route_load"


@dataclass(frozen=True, slots=True)
class SetRouteCash:
    """Bring dirty cash home on the route, or not."""

    route_id: int
    cash: bool
    kind: Literal["set_route_cash"] = "set_route_cash"


type LogisticsAction = OpenRouteAction | CloseRoute | AssignRouteCrew | SetRouteLoad | SetRouteCash
type Outcome = tuple[CoreState, tuple[LedgerEntry, ...], tuple[LogItem, ...]]
type Handler = Callable[[CoreState, LogisticsAction, GameData], Outcome]


def _open(state: CoreState, route_id: int) -> OpenRoute:
    route = state.sub(Logistics).route(route_id)
    if route is None:
        raise RouteNotFoundError(f"route {route_id} is not open")
    return route


def _put(state: CoreState, route: OpenRoute) -> CoreState:
    return state.with_sub(state.sub(Logistics).put_route(route))


def open_route(state: CoreState, action: OpenRouteAction, data: GameData) -> Outcome:
    rdef = data.catalogue.route(action.route_id)
    if rdef is None:
        raise RouteNotFoundError(f"no route {action.route_id}")
    logistics = state.sub(Logistics)
    if logistics.route(rdef.id) is not None:
        raise LogisticsRuleError(f"{rdef.name} is already open")
    opened = logistics.put_route(new_route(data, rdef.id, state.turn))
    item = log_item(state.turn, "route_opened", "route", rdef.id, route=rdef.name)
    state = open_market(state.with_sub(opened), market_of(data, rdef))  # PL-M14b
    return state, (), (item,)


def close_route(state: CoreState, action: CloseRoute, data: GameData) -> Outcome:
    route = _open(state, action.route_id)
    logistics = state.sub(Logistics)
    name = route_def(data, route.route_id).name
    if any(c.route_id == route.route_id for c in logistics.in_transit):
        raise LogisticsRuleError(f"{name} has a consignment in transit")
    item = log_item(state.turn, "route_closed", "route", route.route_id, route=name)
    return state.with_sub(logistics.drop_route(route.route_id)), (), (item,)


def assign_route_crew(state: CoreState, action: AssignRouteCrew, data: GameData) -> Outcome:
    route = _open(state, action.route_id)
    unit = action.unit_id
    if unit is None:
        return _put(state, replace(route, crew_unit_id=None)), (), ()
    if unit != ROOT_CREW:
        org_unit = find_active_unit(state.sub(OrgState), PLAYER_ORG_ID, unit)
        if data.org.kind(org_unit.kind).zone:
            raise LogisticsRuleError("a region covers its zone and crews no one route")
    if state.sub(Supply).site_of_unit(unit) is not None:
        raise LogisticsRuleError("that crew works a site; a crew works one site or one route")
    logistics = state.sub(Logistics)
    other = logistics.route_of_unit(unit)  # a unit crews one route
    if other is not None and other.route_id != route.route_id:
        logistics = logistics.put_route(replace(other, crew_unit_id=None))
    route = replace(route, crew_unit_id=unit)
    return state.with_sub(logistics.put_route(route)), (), ()


def set_route_load(state: CoreState, action: SetRouteLoad, data: GameData) -> Outcome:
    route = _open(state, action.route_id)
    if data.products.product(action.product) is None:
        raise InvalidActionError(f"no product {action.product!r}")
    rdef = route_def(data, route.route_id)
    if "product" not in method_of(data, rdef).carries:
        raise LogisticsRuleError(f"{rdef.name} carries only cash")
    limit = data.balance.logistics.max_load_lots
    if action.lots is not None and not 0 <= action.lots <= limit:
        raise InvalidActionError(f"a load is 0 to {limit} lots")
    loads = [(p, n) for p, n in route.loads if p != action.product]
    if action.lots is not None:
        loads.append((action.product, action.lots))
    return _put(state, replace(route, loads=tuple(sorted(loads)))), (), ()


def set_route_cash(state: CoreState, action: SetRouteCash, data: GameData) -> Outcome:
    route = _open(state, action.route_id)
    rdef = route_def(data, route.route_id)
    if action.cash and not rdef.cash:
        raise LogisticsRuleError(f"{rdef.name} does not carry cash")
    return _put(state, replace(route, cash=action.cash)), (), ()


# --- the registry --------------------------------------------------------------------------

_KINDS: Final[tuple[tuple[str, type[LogisticsAction], Callable[..., Outcome]], ...]] = (
    ("open_route", OpenRouteAction, open_route),
    ("close_route", CloseRoute, close_route),
    ("assign_route_crew", AssignRouteCrew, assign_route_crew),
    ("set_route_load", SetRouteLoad, set_route_load),
    ("set_route_cash", SetRouteCash, set_route_cash),
)


def _registry() -> ActionRegistry[Handler]:
    reg: ActionRegistry[Handler] = ActionRegistry()
    for kind, cls, fn in _KINDS:
        reg.register({kind: cls}, fn)
    return reg


REGISTRY: Final = _registry()
LOGISTICS_ACTION_TYPES: Final = tuple(cls for _, cls, _ in _KINDS)


def apply_action(state: CoreState, action: LogisticsAction, data: GameData) -> Outcome:
    """Apply one action at once, or raise a `SimError` and change nothing."""
    return REGISTRY.handler(action)(state, action, data)

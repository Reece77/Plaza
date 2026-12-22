"""Named shipments' seizure odds (PL-M5b sub-task 6; question 6; PL-M5a follow-up b).

PL-M3c's flat rates become each route's rates for the month: the base (`seizure_bp`,
`partial_bp`) times four factors, the route's stored risk against the reference, the route's
heat band, the agency's interdiction level and its priority on the cargo's product (a cash
run reads a factor of 1). An interdicted route (a route case's action) adds
`interdiction_case_bp` to the seized rate. The total never passes `cap_bp`. Flow loses the
seized rate. Theft and delay keep PL-M3c's flat rates. With the agency disabled the flat
rates stand. No draw: the shipment's two draws on row 22 are unchanged in number and order.
"""

from __future__ import annotations

from bisect import bisect_right
from dataclasses import dataclass

from simcore.state import CoreState

from plaza.sim.abroad import agency_on_path
from plaza.sim.agency_data import BP
from plaza.sim.agency_state import Enforcement
from plaza.sim.corridors import presence_bp
from plaza.sim.data_models import GameData
from plaza.sim.heat_state import Heat
from plaza.sim.influence_relief import customs_factor_bp, route_plaza_ids  # PL-M16
from plaza.sim.research.modifiers import player_factor_bp, scale


@dataclass(frozen=True, slots=True)
class SeizureFactors:
    """A route's factors this month, each in basis points of 1."""

    risk: int
    heat: int
    interdiction: int
    priority: int
    interdicted: bool
    reach: int = BP  # PL-M16: customs reach on the path or at the arrival plaza
    presence: int = BP  # PL-M14: the agency's presence over the path's regions

    def total(self) -> int:
        return (
            self.risk * self.heat // BP * self.interdiction // BP * self.priority // BP
            * self.reach // BP * self.presence // BP
        )  # fmt: skip


def seizure_factors(
    state: CoreState,
    data: GameData,
    route_id: int,
    risk_bp: int,
    product: str | None,
    heat_bp: int | None = None,
    plaza_ids: tuple[int, ...] | None = None,
) -> SeizureFactors:
    """`heat_bp` (PL-M7c): an import lane has no heat record and no route case; it reads the
    heat given (the organisation's) and is never interdicted. `plaza_ids` (PL-M16): where
    customs reach is read; a route's path when not given, none for a lane without them."""
    terms = data.balance.agency.seizure
    risk = min(terms.risk_max_bp, max(terms.risk_min_bp, risk_bp * BP // terms.ref_risk_bp))
    heat = state.sub(Heat).value("route", route_id) if heat_bp is None else heat_bp
    band = bisect_right(data.balance.heat.bands, heat)
    ag = agency_on_path(state, data, plaza_ids or route_plaza_ids(data, route_id))  # PL-M14b
    level = ag.level("interdiction")
    priority = BP if product is None else terms.priority_floor_bp + ag.priority(product)
    return SeizureFactors(
        risk=risk,
        heat=terms.heat_factor_bp[band],
        interdiction=BP + terms.interdiction_step_bp * max(0, level - 1),
        priority=priority,
        interdicted=heat_bp is None
        and state.sub(Enforcement).interdicted_route(route_id, state.turn),
        reach=customs_factor_bp(state, _reach_plazas(data, route_id, heat_bp, plaza_ids)),
        presence=presence_bp(state, data, plaza_ids or route_plaza_ids(data, route_id)),
    )


def _reach_plazas(
    data: GameData, route_id: int, heat_bp: int | None, plaza_ids: tuple[int, ...] | None
) -> tuple[int, ...]:
    if plaza_ids is not None:
        return plaza_ids
    return route_plaza_ids(data, route_id) if heat_bp is None else ()


def seizure_rates(
    state: CoreState,
    data: GameData,
    route_id: int,
    risk_bp: int,
    product: str | None,
    heat_bp: int | None = None,
    plaza_ids: tuple[int, ...] | None = None,
) -> tuple[int, int]:
    """(seized_bp, partly_seized_bp) for a shipment on the route this month. PL-M11: the
    player's `route.seizure` factor scales both before the cap (untouched at 10,000)."""
    flat = data.balance.logistics.outcomes
    research = player_factor_bp(state, data, "route.seizure")
    if not data.balance.agency.enabled:
        return scale(flat.seizure_bp, research), scale(flat.partial_bp, research)
    terms = data.balance.agency
    f = seizure_factors(state, data, route_id, risk_bp, product, heat_bp, plaza_ids)
    factor = f.total()
    seized = flat.seizure_bp * factor // BP
    if f.interdicted:
        seized += terms.outcomes.interdiction_case_bp
    partial = flat.partial_bp * factor // BP
    seized, partial = scale(seized, research), scale(partial, research)
    cap = terms.seizure.cap_bp
    if seized + partial > cap:
        whole = seized + partial
        seized, partial = seized * cap // whole, partial * cap // whole
    return seized, partial

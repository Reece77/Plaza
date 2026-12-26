"""What the player sees of routes and shipments (PL-M3c; spec 8, 17; SC-0008).

Routes, consignments and results are the player's own and shown exactly, with one exception:
a named shipment's outcome is drawn when it leaves and is not shown until it is due (it is
reported like a result). Explain is built from the map as it stands, the route's ratings and
the crew's role weights, so it reveals nothing hidden. Route terms are computed for every
catalogue route, open or not, so the player can compare before opening one.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from simcore.kernel.calendar import format_turn
from simcore.state import CoreState

from plaza.sim.abroad import home_cash_cents
from plaza.sim.abroad_data import HOME_MARKET
from plaza.sim.abroad_state import Abroad
from plaza.sim.books_state import Books
from plaza.sim.custody import LEADER_IN_CUSTODY, custody_note_bp
from plaza.sim.data_models import GameData
from plaza.sim.errors import RouteNotFoundError
from plaza.sim.influence_relief import customs_factor_bp, route_plaza_ids  # PL-M16
from plaza.sim.logistics import (
    CREW_HUNDREDTHS,
    HELD,
    UNALIGNED,
    capacity_lots,
    carries_cargo,
    cash_capacity_cents,
    crew_by_route,
    crew_factor_bp,
    crew_term_bp,
    hops,
    method_of,
    route_def,
    route_of_members,
    route_terms,
    stage,
    threshold_cents,
)
from plaza.sim.logistics_data import BP
from plaza.sim.logistics_state import NO_CREW, Consignment, Logistics, ShipmentResult
from plaza.sim.research.modifiers import player_factor_bp, research_parts
from plaza.sim.rivals_state import Rivals
from plaza.sim.sitdowns.effects import toll_term
from plaza.sim.structure import active_units, org_view
from plaza.sim.supply import org_coordination_bp
from plaza.sim.supply_state import ROOT_CREW

type Unit = Literal["bp", "cents", "lots", "count", "months"]
ROOT_LABEL = "The root (members in no unit)"


def _crew_name(state: CoreState, unit_id: int | None) -> str | None:
    if unit_id is None or unit_id == NO_CREW:
        return None
    if unit_id == ROOT_CREW:
        return ROOT_LABEL
    names = {u.id: u.name for u in active_units(state)}
    return names.get(unit_id, f"Unit {unit_id}")


def _plaza_name(data: GameData, key: str) -> str:
    plaza = data.world.plaza(key)
    return key if plaza is None else plaza.name


# --- routes --------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class RouteStop:
    key: str
    name: str
    status: str  # held, neutral (a claim or contested) or unaligned (tolls)


@dataclass(frozen=True, slots=True)
class RouteLoad:
    product: str
    lots: int | None  # None: all the route can carry


@dataclass(frozen=True, slots=True)
class RouteView:
    id: int
    key: str
    name: str
    method: str
    method_name: str
    ratings: dict[str, int]  # capacity, cost, transit_time, heat, seizure_risk (1-5)
    path: tuple[RouteStop, ...]
    direct: bool
    carries_cargo: bool
    carries_cash: bool
    open: bool
    crew_unit_id: int | None
    crew_name: str | None
    crew_weight_c: int  # hundredths
    crew_needed: float
    crew_bp: int
    loads: tuple[RouteLoad, ...]
    cash: bool
    capacity_lots: int
    cash_capacity_cents: int
    haul_cents_per_lot: int  # at bulk 4 (10,000 bp)
    toll_bp: int  # of the cargo's value, all tolled plazas together
    transit_months: int
    risk_bp: int  # stored for PL-M5
    heat: int  # the method's rating, stored for PL-M5
    in_transit: int
    last_turn: int
    last_lots: int
    last_lost_lots: int
    last_cash_cents: int
    last_haul_cents: int
    last_toll_cents: int
    last_cash_cost_cents: int


def route_view(state: CoreState, data: GameData, route_id: int) -> RouteView:
    lb = data.balance.logistics
    rdef = route_def(data, route_id)
    method = method_of(data, rdef)
    terms = route_terms(state, data, route_id)
    logistics = state.sub(Logistics)
    route = logistics.route(route_id)
    view = org_view(state)
    weight = crew_by_route(state, data, view).get(route_id, (0.0, 0))[0] if route else 0.0
    crew_bp = crew_factor_bp(data, rdef, weight)
    coord = org_coordination_bp(state, data, view)
    is_cargo = carries_cargo(data, rdef)
    products = sorted(data.products.products, key=lambda p: p.id) if is_cargo else []
    return RouteView(
        id=rdef.id,
        key=rdef.key,
        name=rdef.name,
        method=method.key,
        method_name=method.name,
        ratings={
            "capacity": method.capacity,
            "cost": method.cost,
            "transit_time": method.transit_time,
            "heat": method.heat,
            "seizure_risk": method.seizure_risk,
        },
        path=tuple(RouteStop(k, _plaza_name(data, k), s) for k, s in terms.statuses),
        direct=rdef.direct,
        carries_cargo=is_cargo,
        carries_cash=rdef.cash,
        open=route is not None,
        crew_unit_id=None if route is None else route.crew_unit_id,
        crew_name=None if route is None else _crew_name(state, route.crew_unit_id),
        crew_weight_c=round(weight * CREW_HUNDREDTHS),
        crew_needed=lb.crew_needed[rdef.method],
        crew_bp=crew_bp,
        loads=tuple(
            RouteLoad(p.key, None if route is None else route.load_of(p.key)) for p in products
        ),
        cash=False if route is None else route.cash,
        capacity_lots=capacity_lots(
            data, rdef, crew_bp, coord, player_factor_bp(state, data, "route.capacity")
        )
        if is_cargo
        else 0,
        cash_capacity_cents=cash_capacity_cents(data, rdef, crew_bp, coord) if rdef.cash else 0,
        haul_cents_per_lot=terms.hop_cents * (BP - terms.smuggler_cost_bp) // BP,
        toll_bp=lb.toll_bp * len(terms.toll_plazas)
        + sum(lb.toll_bp * f // BP for _k, _r, f in terms.rival_tolls),  # PL-M7a
        transit_months=terms.transit_months,
        risk_bp=terms.risk_bp,
        heat=method.heat,
        in_transit=sum(1 for c in logistics.in_transit if c.route_id == route_id),
        last_turn=-1 if route is None else route.last_turn,
        last_lots=0 if route is None else route.last_lots,
        last_lost_lots=0 if route is None else route.last_lost_lots,
        last_cash_cents=0 if route is None else route.last_cash_cents,
        last_haul_cents=0 if route is None else route.last_haul_cents,
        last_toll_cents=0 if route is None else route.last_toll_cents,
        last_cash_cost_cents=0 if route is None else route.last_cash_cost_cents,
    )


def routes_view(state: CoreState, data: GameData) -> tuple[RouteView, ...]:
    return tuple(route_view(state, data, r.id) for r in data.catalogue.routes)


def one_route(state: CoreState, data: GameData, route_id: int) -> RouteView:
    if data.catalogue.route(route_id) is None:
        raise RouteNotFoundError(f"no route {route_id}")
    return route_view(state, data, route_id)


# --- shipments -----------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class ConsignmentView:
    """A consignment in transit. A named one's outcome is not shown until it is due."""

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


@dataclass(frozen=True, slots=True)
class ResultView:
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


@dataclass(frozen=True, slots=True)
class FlowRow:
    route_id: int
    route_name: str
    lots: int
    lost_lots: int
    cash_cents: int
    cost_cents: int


@dataclass(frozen=True, slots=True)
class ShipmentsView:
    turn: int
    stage: int
    cargo_threshold_cents: int | None
    cash_threshold_cents: int | None
    flat_seizure_bp: int
    cash_away_cents: int
    cash_by_market: tuple[tuple[str, int], ...]  # PL-M14b: (market, cash waiting there)
    cash_in_transit_cents: int
    in_transit: tuple[ConsignmentView, ...]
    results: tuple[ResultView, ...]
    flow: tuple[FlowRow, ...]
    lots_shipped: int
    lots_lost: int
    named_this_month: int
    cash_home_cents: int
    cash_lost_cents: int
    cost_cents: int


def _label(state: CoreState, turn: int) -> str:
    return format_turn(turn, state.meta.start_ym)


def consignment_view(state: CoreState, data: GameData, c: Consignment) -> ConsignmentView:
    return ConsignmentView(
        id=c.id,
        route_id=c.route_id,
        route_name=route_def(data, c.route_id).name,
        kind=c.kind,
        product=c.product,
        lots=c.lots,
        cents=c.cents,
        named=c.named,
        departed_turn=c.departed_turn,
        departed_label=_label(state, c.departed_turn),
        due_turn=c.due_turn,
        due_label=_label(state, c.due_turn),
        delayed=c.delayed,
        crew_name=_crew_name(state, c.crew_unit_id),
        value_cents=c.value_cents,
    )


def result_view(state: CoreState, data: GameData, r: ShipmentResult) -> ResultView:
    return ResultView(
        id=r.id,
        route_id=r.route_id,
        route_name=route_def(data, r.route_id).name,
        kind=r.kind,
        product=r.product,
        lots=r.lots,
        cents=r.cents,
        departed_turn=r.departed_turn,
        resolved_turn=r.resolved_turn,
        resolved_label=_label(state, r.resolved_turn),
        outcome=r.outcome,
        lost_lots=r.lost_lots,
        lost_cents=r.lost_cents,
        crew_name=_crew_name(state, r.crew_unit_id),
        value_cents=r.value_cents,
    )


def cash_by_market(state: CoreState, data: GameData, waiting: int) -> tuple[tuple[str, int], ...]:
    """PL-M14b: the cash waiting in each open market, `waiting` being all of it."""
    ab = state.sub(Abroad)
    home = home_cash_cents(state, waiting)
    return tuple(
        (m.name, home if m.id == HOME_MARKET else ab.cash_in(m.id)) for m in data.markets.markets
    )


def shipments_view(state: CoreState, data: GameData, cash_away_cents: int) -> ShipmentsView:
    logistics = state.sub(Logistics)
    month = logistics.month
    stage_no = stage(state, data)
    flow = tuple(
        FlowRow(
            route_id=r.route_id,
            route_name=route_def(data, r.route_id).name,
            lots=r.last_lots,
            lost_lots=r.last_lost_lots,
            cash_cents=r.last_cash_cents,
            cost_cents=r.last_haul_cents + r.last_toll_cents + r.last_cash_cost_cents,
        )
        for r in logistics.routes
        if r.last_turn == month.turn
    )
    fresh = month.turn >= 0
    return ShipmentsView(
        turn=state.turn,
        stage=stage_no,
        cargo_threshold_cents=threshold_cents(data, stage_no, "cargo"),
        cash_threshold_cents=threshold_cents(data, stage_no, "cash"),
        flat_seizure_bp=data.balance.logistics.outcomes.seizure_bp,
        cash_away_cents=cash_away_cents,
        cash_by_market=cash_by_market(state, data, cash_away_cents - logistics.cash_in_transit()),
        cash_in_transit_cents=logistics.cash_in_transit(),
        in_transit=tuple(consignment_view(state, data, c) for c in logistics.in_transit),
        results=tuple(
            result_view(state, data, r) for r in sorted(logistics.results, key=lambda x: -x.id)
        ),
        flow=flow,
        lots_shipped=month.lots_shipped if fresh else 0,
        lots_lost=month.lots_lost if fresh else 0,
        named_this_month=month.named if fresh else 0,
        cash_home_cents=month.cash_home_cents if fresh else 0,
        cash_lost_cents=month.cash_lost_cents if fresh else 0,
        cost_cents=month.cost_cents if fresh else 0,
    )


# --- Explain ---------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class RouteExplainLine:
    label: str
    value: int
    unit: Unit


@dataclass(frozen=True, slots=True)
class RouteExplain:
    """`how` says how `lines` give `total`: `add` (they sum to it, a cut being negative) or
    `multiply` (capacity: the method's lots x the crew term x coordination, each in basis
    points, rounding down once). `notes` are shown beside them."""

    subject: str
    kind: Literal["cost", "transit", "risk", "capacity"]
    total: int
    unit: Unit
    how: Literal["add", "multiply"]
    lines: tuple[RouteExplainLine, ...]
    notes: tuple[RouteExplainLine, ...]


def _known(data: GameData, route_id: int) -> None:
    if data.catalogue.route(route_id) is None:
        raise RouteNotFoundError(f"no route {route_id}")


def explain_cost(state: CoreState, data: GameData, route_id: int) -> RouteExplain:
    """A lot's haul at bulk 4: each hop's cost, less the held cut, less the Smuggler's cut;
    the tolls, bulk factors and the cash run's cost as notes."""
    _known(data, route_id)
    lb = data.balance.logistics
    rdef = route_def(data, route_id)
    terms = route_terms(state, data, route_id)
    lines: list[RouteExplainLine] = []
    for hop in terms.hops:
        name = _plaza_name(data, hop.plaza)
        lines.append(RouteExplainLine(f"Hop into {name}", hop.base_cents, "cents"))
        if hop.status == HELD:
            lines.append(RouteExplainLine(f"Held: {name}", hop.cents - hop.base_cents, "cents"))
    total = terms.hop_cents * (BP - terms.smuggler_cost_bp) // BP
    if terms.smuggler:
        lines.append(RouteExplainLine("Smuggler's route", total - terms.hop_cents, "cents"))
    notes: list[RouteExplainLine] = [
        RouteExplainLine(f"Toll at {_plaza_name(data, k)}", lb.toll_bp, "bp")
        for k in terms.toll_plazas
    ]
    rival_bp = 0
    for key, rid, factor in terms.rival_tolls:  # PL-M7a: each rival holder names its toll
        rival = state.sub(Rivals).rival(rid)
        name = "a rival" if rival is None else rival.name
        bp = lb.toll_bp * factor // BP
        rival_bp += bp
        notes.append(RouteExplainLine(f"Toll at {_plaza_name(data, key)} ({name})", bp, "bp"))
    for rid in sorted({rid for _k, rid, _f in terms.rival_tolls}):  # PL-M15
        term, rival = toll_term(state, rid), state.sub(Rivals).rival(rid)
        if term is not None and rival is not None:
            label = f"Agreed with {rival.name}: off its toll (in it)"
            notes.append(RouteExplainLine(label, term.value, "bp"))
    notes.append(
        RouteExplainLine(
            "Tolls, of the cargo's value", lb.toll_bp * len(terms.toll_plazas) + rival_bp, "bp"
        )
    )
    for product in sorted(data.products.products, key=lambda p: p.id):
        notes.append(
            RouteExplainLine(f"Bulk factor: {product.name}", lb.bulk_bp[product.bulk - 1], "bp")
        )
    if rdef.cash:
        notes.append(RouteExplainLine("Cash run, of the cash moved", lb.cash_cost_bp, "bp"))
    notes += [  # PL-M11: research is already in each hop's cost
        RouteExplainLine(f"{label} (in each hop)", bp, "bp")
        for label, bp in research_parts(state, data, "route.haul_cost")
    ]
    return RouteExplain(rdef.name, "cost", total, "cents", "add", tuple(lines), tuple(notes))


def explain_transit(state: CoreState, data: GameData, route_id: int) -> RouteExplain:
    _known(data, route_id)
    lb = data.balance.logistics
    rdef = route_def(data, route_id)
    method = method_of(data, rdef)
    terms = route_terms(state, data, route_id)
    lines = [
        RouteExplainLine(
            f"{method.name} (transit rating {method.transit_time})", terms.base_months, "months"
        ),
        RouteExplainLine(
            f"Long route (over {lb.long_route_hops} hops)", terms.extra_months, "months"
        ),
    ]
    notes = (RouteExplainLine("Hops", hops(rdef), "count"),)
    return RouteExplain(
        rdef.name, "transit", terms.transit_months, "months", "add", tuple(lines), notes
    )


def explain_risk(state: CoreState, data: GameData, route_id: int) -> RouteExplain:
    """The stored seizure risk: the method's base, the hops, the held cuts and the Smuggler's,
    clamped to 0-10,000; noted as not yet read, with the flat rate that applies instead."""
    _known(data, route_id)
    lb = data.balance.logistics
    rdef = route_def(data, route_id)
    method = method_of(data, rdef)
    terms = route_terms(state, data, route_id)
    lines = [
        RouteExplainLine(
            f"{method.name} (seizure rating {method.seizure_risk})", terms.base_risk_bp, "bp"
        ),
        RouteExplainLine(f"Hops ({hops(rdef)})", terms.hop_risk_bp, "bp"),
    ]
    lines += [
        RouteExplainLine(f"Held: {_plaza_name(data, k)}", -lb.held_risk_bp, "bp")
        for k in terms.held_plazas
    ]
    if terms.smuggler:
        lines.append(RouteExplainLine("Smuggler's route", -terms.smuggler_risk_bp, "bp"))
    raw = sum(x.value for x in lines)
    if raw != terms.risk_bp:
        lines.append(RouteExplainLine("Held within 0-100%", terms.risk_bp - raw, "bp"))
    notes: tuple[RouteExplainLine, ...] = (
        RouteExplainLine(
            "Not yet read: seizures use the flat rate until PL-M5b",
            lb.outcomes.seizure_bp,
            "bp",
        ),
        RouteExplainLine(f"Heat rating ({method.name})", method.heat, "count"),
        *(  # PL-M11: research on the seized and partly seized rates
            RouteExplainLine(f"{label}, on the seizure odds", bp, "bp")
            for label, bp in research_parts(state, data, "route.seizure")
        ),
        RouteExplainLine(
            "Unaligned plazas on the path",
            sum(1 for _k, s in terms.statuses if s == UNALIGNED),
            "count",
        ),
    )
    reach = customs_factor_bp(state, route_plaza_ids(data, route_id))  # PL-M16
    if reach < BP:
        notes = (*notes, RouteExplainLine("Customs reach on the path: seizure factor", reach, "bp"))
    return RouteExplain(rdef.name, "risk", terms.risk_bp, "bp", "add", tuple(lines), notes)


def explain_capacity(state: CoreState, data: GameData, route_id: int) -> RouteExplain:
    """Lots a month: the method's lots x the crew term x coordination."""
    _known(data, route_id)
    lb = data.balance.logistics
    rdef = route_def(data, route_id)
    method = method_of(data, rdef)
    view = org_view(state)
    open_route = state.sub(Logistics).route(route_id)
    weight = crew_by_route(state, data, view).get(route_id, (0.0, 0))[0] if open_route else 0.0
    crew_bp = crew_factor_bp(data, rdef, weight)
    coord = org_coordination_bp(state, data, view)
    is_cargo = carries_cargo(data, rdef)
    base = lb.capacity_lots[method.capacity - 1] if is_cargo else 0
    lines = (
        RouteExplainLine(f"{method.name} (capacity rating {method.capacity})", base, "lots"),
        RouteExplainLine("Crew term", crew_term_bp(lb, crew_bp), "bp"),
        RouteExplainLine("Coordination", coord, "bp"),
        *(  # PL-M11
            RouteExplainLine(label, bp, "bp")
            for label, bp in research_parts(state, data, "route.capacity")
        ),
    )
    total = (
        capacity_lots(data, rdef, crew_bp, coord, player_factor_bp(state, data, "route.capacity"))
        if is_cargo
        else 0
    )
    notes: tuple[RouteExplainLine, ...] = (
        RouteExplainLine("Crew (weighted, hundredths)", round(weight * CREW_HUNDREDTHS), "count"),
        RouteExplainLine(
            "Crew needed (hundredths)",
            round(lb.crew_needed[rdef.method] * CREW_HUNDREDTHS),
            "count",
        ),
        *(  # PL-M10c
            (RouteExplainLine(f"Crew includes {LEADER_IN_CUSTODY}, counted at", held, "bp"),)
            if (held := custody_note_bp(state, data, route_of_members(state, view), route_id))
            else ()
        ),
        RouteExplainLine("Kept with no crew", lb.uncrewed_bp, "bp"),
        RouteExplainLine(
            "Cash a month",
            cash_capacity_cents(data, rdef, crew_bp, coord) if rdef.cash else 0,
            "cents",
        ),
    )
    short = state.sub(Books).unpaid_of("cargo", route_id, state.turn - 1)  # PL-M10c
    if short:
        notes += (
            RouteExplainLine(
                "Haul and tolls not paid last month: dirty cash ran out, cargo held back",
                short,
                "cents",
            ),
        )
    return RouteExplain(rdef.name, "capacity", total, "lots", "multiply", lines, notes)


EXPLAINS = {
    "cost": explain_cost,
    "transit": explain_transit,
    "risk": explain_risk,
    "capacity": explain_capacity,
}

"""The imports' views and the landed-cost Explain (PL-M7c sub-tasks 9 and 11; spec 17; SC-0008).

Nothing here carries a hidden value: a producer's reliability and base price factor are never
read, and an offer's price is shown whole (its late-payment step is shown as the step, not as
a share of the price, which would reveal the base). An import in transit is shown without its
drawn outcome. The expected loss on a lane is shown as a range of PL-M5b's band width, as a
case's odds are, because the exact rate would reveal the organisation's heat.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from simcore.kernel.calendar import format_turn
from simcore.kernel.hidden import view
from simcore.state import CoreState

from plaza.sim.data_models import GameData
from plaza.sim.errors import ImportRuleError, ProducerNotFoundError
from plaza.sim.imports import lane_rates, lane_terms, refuses
from plaza.sim.imports_data import BP
from plaza.sim.imports_state import ImportConsignment, ImportResult, Imports, Producer
from plaza.sim.logistics import (
    HELD,
    RIVAL,
    UNALIGNED,
    haul_per_lot_cents,
    route_def,
    route_terms,
    toll_cents,
)
from plaza.sim.logistics_state import Logistics
from plaza.sim.rivals_state import Rivals
from plaza.sim.sitdowns.effects import producer_term, toll_term

type Unit = Literal["cents", "bp", "lots", "months", "count"]

STATUS_WORDS = {HELD: "held", UNALIGNED: "unaligned", RIVAL: "rival-held"}


@dataclass(frozen=True, slots=True)
class OfferView:
    lots: int
    quality_bp: int
    price_cents: int  # a lot


@view(source=Producer)
@dataclass(frozen=True, slots=True)
class ProducerView:
    id: int
    name: str
    region: str
    lots_bought: int
    lots_delivered: int
    lots_lost: int
    months_on_time: int
    months_late: int
    late_run: int
    late_step_bp: int  # the late-payment step on its prices
    refuses: bool
    owed_cents: int
    in_transit: bool
    offer: OfferView | None


@dataclass(frozen=True, slots=True)
class LanePlazaView:
    plaza_id: int
    key: str
    name: str
    status: str  # held, neutral, unaligned, rival-held
    toll_bp: int  # of the lots' value
    toll_to: str | None  # the rival that takes it


@dataclass(frozen=True, slots=True)
class LaneView:
    key: str
    name: str
    method: str
    method_name: str
    transit_months: int
    plazas: tuple[LanePlazaView, ...]


@view(source=ImportConsignment)
@dataclass(frozen=True, slots=True)
class ImportView:
    id: int
    producer: str
    lane: str
    plaza: str
    lots: int
    named: bool
    departed_label: str
    due_label: str
    delayed: bool


@view(source=ImportResult)
@dataclass(frozen=True, slots=True)
class ImportResultView:
    id: int
    producer: str
    lane: str
    plaza: str
    lots: int
    arrived_lots: int
    outcome: str
    named: bool
    resolved_label: str


@dataclass(frozen=True, slots=True)
class ImportStockView:
    plaza_id: int
    plaza: str
    product: str
    lots: int
    quality_bp: int


@dataclass(frozen=True, slots=True)
class ImportsView:
    enabled: bool
    product: str
    product_name: str
    turn: int
    producers: tuple[ProducerView, ...]
    lanes: tuple[LaneView, ...]
    in_transit: tuple[ImportView, ...]
    stock: tuple[ImportStockView, ...]
    results: tuple[ImportResultView, ...]
    owed_cents: int
    lots_bought: int  # this month (the last phase's)
    lots_arrived: int
    paid_cents: int


def _plaza_name(data: GameData, plaza_id: int) -> str:
    return next((p.name for p in data.world.plazas if p.id == plaza_id), str(plaza_id))


def _lane_name(data: GameData, lane_id: int) -> str:
    lane = data.catalogue.lane_by_id(lane_id)
    return str(lane_id) if lane is None else lane.name


def producer_view(state: CoreState, data: GameData, p: Producer) -> ProducerView:
    imp = state.sub(Imports)
    offer = imp.offer(p.id, state.turn)
    return ProducerView(
        id=p.id,
        name=p.name,
        region=p.region,
        lots_bought=p.lots_bought,
        lots_delivered=p.lots_delivered,
        lots_lost=p.lots_lost,
        months_on_time=p.months_on_time,
        months_late=p.months_late,
        late_run=p.late_run,
        late_step_bp=p.late_bp,
        refuses=refuses(data, p),
        owed_cents=imp.owed(p.id),
        in_transit=imp.in_transit_from(p.id) is not None,
        offer=None if offer is None else OfferView(offer.lots, offer.quality_bp, offer.price_cents),
    )


def lanes_view(state: CoreState, data: GameData) -> tuple[LaneView, ...]:
    rivals = state.sub(Rivals)
    out = []
    for lane in data.catalogue.import_lanes:
        method = data.routes.method(lane.method)
        assert method is not None
        plazas = []
        months = 0
        for key in lane.plazas:
            plaza = data.world.plaza(key)
            assert plaza is not None
            terms = lane_terms(state, data, lane, key)
            months = terms.transit_months
            rival = rivals.rival(terms.toll_rival_id) if terms.toll_rival_id else None
            plazas.append(
                LanePlazaView(
                    plaza_id=plaza.id,
                    key=key,
                    name=plaza.name,
                    status=STATUS_WORDS.get(terms.status, "neutral"),
                    toll_bp=terms.toll_bp,
                    toll_to=None if rival is None else rival.name,
                )
            )
        out.append(LaneView(lane.key, lane.name, method.key, method.name, months, tuple(plazas)))
    return tuple(out)


def imports_view(state: CoreState, data: GameData) -> ImportsView:
    ib = data.balance.imports
    product = data.products.product(ib.product)
    imp = state.sub(Imports)
    names = {p.id: p.name for p in imp.producers}

    def label(turn: int) -> str:
        return format_turn(turn, state.meta.start_ym)

    month = imp.month
    fresh = month.turn == state.turn - 1
    return ImportsView(
        enabled=ib.enabled,
        product=ib.product,
        product_name=ib.product if product is None else product.name,
        turn=state.turn,
        producers=tuple(producer_view(state, data, p) for p in imp.producers),
        lanes=lanes_view(state, data),
        in_transit=tuple(
            ImportView(
                id=c.id,
                producer=names.get(c.producer_id, str(c.producer_id)),
                lane=_lane_name(data, c.lane_id),
                plaza=_plaza_name(data, c.plaza_id),
                lots=c.lots,
                named=c.named,
                departed_label=label(c.departed_turn),
                due_label=label(c.due_turn),
                delayed=c.delayed,
            )
            for c in imp.in_transit
        ),
        stock=tuple(
            ImportStockView(
                s.plaza_id, _plaza_name(data, s.plaza_id), s.product, s.lots, s.quality_bp
            )
            for s in imp.stock
        ),
        results=tuple(
            ImportResultView(
                id=r.id,
                producer=names.get(r.producer_id, str(r.producer_id)),
                lane=_lane_name(data, r.lane_id),
                plaza=_plaza_name(data, r.plaza_id),
                lots=r.lots,
                arrived_lots=r.arrived_lots,
                outcome=r.outcome,
                named=r.named,
                resolved_label=label(r.resolved_turn),
            )
            for r in sorted(imp.results, key=lambda x: -x.id)[:24]  # tunable-exempt: a page
        ),
        owed_cents=sum(p.cents for p in imp.payables),
        lots_bought=month.lots_bought if fresh else 0,
        lots_arrived=month.lots_arrived if fresh else 0,
        paid_cents=month.paid_cents if fresh else 0,
    )


# --- Explain: landed cost ----------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class LandedLine:
    label: str
    value: int
    unit: Unit


@dataclass(frozen=True, slots=True)
class LandedCostExplain:
    producer: str
    lane: str
    plaza: str
    lots: int
    per_lot_cents: int  # the producer's price and the toll, a lot
    total_cents: int
    loss_low_bp: int  # the expected share lost on the lane, as a range
    loss_high_bp: int
    onward_route: str | None  # the cheapest open route on from the plaza
    onward_per_lot_cents: int | None  # its haul and tolls a lot, indicative
    lines: tuple[LandedLine, ...]
    notes: tuple[LandedLine, ...]


def _onward(state: CoreState, data: GameData, plaza_key: str, zone: str) -> tuple[str, int] | None:
    """The cheapest open route on from the plaza, indicative: a producing-region plaza joins
    the home stock and pays a route from its head; a crossing pays from itself on."""
    product = data.products.product(data.balance.imports.product)
    assert product is not None
    best: tuple[str, int] | None = None
    for route in state.sub(Logistics).routes:
        rdef = route_def(data, route.route_id)
        if zone == "producing_region":
            start = 0
        elif plaza_key in rdef.path[1:] and not rdef.direct:
            start = rdef.path.index(plaza_key)
        else:
            continue
        terms = route_terms(state, data, route.route_id, start)
        cents = haul_per_lot_cents(data, terms, product.bulk) + toll_cents(
            data, terms, product.ref_price_cents
        )
        if best is None or cents < best[1]:
            best = (rdef.name, cents)
    return best


def explain_landed_cost(
    state: CoreState, data: GameData, producer_id: int, lane_key: str, plaza_id: int
) -> LandedCostExplain:
    """A lot's landed cost from displayed values only: the offer's price, the toll at the
    plaza and who takes it, the expected loss as a range, and indicative onward haul."""
    imp = state.sub(Imports)
    producer = imp.producer(producer_id)
    if producer is None:
        raise ProducerNotFoundError(f"no producer {producer_id}")
    offer = imp.offer(producer_id, state.turn)
    if offer is None:
        raise ImportRuleError(f"{producer.name} has no offer this month")
    lane = data.catalogue.lane(lane_key)
    plaza = next((p for p in data.world.plazas if p.id == plaza_id), None)
    if lane is None or plaza is None or plaza.key not in lane.plazas:
        raise ImportRuleError("that lane does not deliver there")
    product = data.products.product(data.balance.imports.product)
    assert product is not None
    terms = lane_terms(state, data, lane, plaza.key)
    toll = product.ref_price_cents * terms.toll_bp // BP
    rival = state.sub(Rivals).rival(terms.toll_rival_id) if terms.toll_rival_id else None
    taker = (
        f"Toll: {rival.name}"
        if rival is not None
        else ("Toll: unaligned plaza" if terms.toll_bp else "Toll: none (held)")
    )
    seized, partial = lane_rates(state, data, terms)
    outcomes = data.balance.logistics.outcomes
    lo_share, hi_share = outcomes.partial_share_bp
    expected = seized + partial * (lo_share + hi_share) // 2 // BP
    band = data.balance.agency.cases.odds_band_bp
    low = max(0, expected - band // 2)
    high = min(BP, low + band)
    per_lot = offer.price_cents + toll
    onward = _onward(state, data, plaza.key, plaza.zone)
    lines = (
        LandedLine(f"Price a lot: {producer.name}", offer.price_cents, "cents"),
        LandedLine(taker, toll, "cents"),
    )
    notes = [
        LandedLine("Lots offered", offer.lots, "lots"),
        LandedLine("Quality offered", offer.quality_bp, "bp"),
        LandedLine("Late-payment step on the price", producer.late_bp, "bp"),
        LandedLine(f"Transit ({lane.name})", terms.transit_months, "months"),
        LandedLine("Expected loss on the lane, low", low, "bp"),
        LandedLine("Expected loss on the lane, high", high, "bp"),
        LandedLine("Lost lots are not paid for", 0, "count"),
    ]
    price_cut = producer_term(state, producer.id, state.turn)  # PL-M15
    if price_cut is not None:
        label = f"Agreed with {producer.name}: off the price (in it)"
        notes.append(LandedLine(label, price_cut.value, "bp"))
    toll_cut = None if rival is None else toll_term(state, rival.id)
    if rival is not None and toll_cut is not None:
        notes.append(
            LandedLine(f"Agreed with {rival.name}: off its toll (in it)", toll_cut.value, "bp")
        )
    if onward is not None:
        notes.append(LandedLine(f"Onward a lot, indicative: {onward[0]}", onward[1], "cents"))
    return LandedCostExplain(
        producer=producer.name,
        lane=lane.name,
        plaza=plaza.name,
        lots=offer.lots,
        per_lot_cents=per_lot,
        total_cents=per_lot * offer.lots,
        loss_low_bp=low,
        loss_high_bp=high,
        onward_route=None if onward is None else onward[0],
        onward_per_lot_cents=None if onward is None else onward[1],
        lines=lines,
        notes=tuple(notes),
    )

"""Imports (PL-M7c sub-tasks 4-5; brief questions 5-9): an imported product bought from
generated, off-map producers and delivered along an import lane to a port or crossing.

**Producers** are drawn at the turn before the first month on row 41 `producer`, key the
producer's id: its hidden reliability and base price factor, its name, and its first offer. A
save from before PL-M7c draws them, identically, in its first month.

**Offers.** In each month's imports phase every producer draws its offer for the next month on
`producer` (four uniforms, always, whether or not the player buys, so no draw depends on play):
whether it offers at all (its reliability), the lots, their quality and the month's price
noise. A producer that refuses the player makes no offer, but its draws are still taken.

**Buying** (`plaza.sim.imports_actions.BuyImport`) makes a consignment at once, departing this
month along the lane to the chosen plaza, with an id from the logistics counter. A consignment
worth at least the stage's cargo threshold is named and draws its outcome on row 22 `shipment`
(the same two draws as a route's); flow loses the seized rate at once. The seizure rate is
PL-M5b's, from the lane's stored risk (its method's, less the held cut at a held delivery
plaza), the organisation's heat band (a lane has no heat record of its own), interdiction and
the agency's level on the product. The toll is the delivery plaza's: none if held (or claimed,
or contested), `toll_bp` of the value if unaligned, and its personality's toll if a rival holds
it, paid to that rival (question 8). It posts in the imports phase of the month it left.

**The imports phase** (slot `operations`, after production, before logistics): tolls for this
month's departures; arrivals (a named delay holds a consignment back once, as a route's);
settlement; then next month's offers. Lots that arrive at a producing-region plaza join the home
stock, which every route loads from; lots that arrive at a crossing wait there and are loaded
first by routes that pass it (question 9; `plaza.sim.logistics`). Lots lost on the way are the
producer's, paid for by no one (question 7).

**Money.** Arrival: debit `D5100_supply`, credit `D2000_owed_to_suppliers` for each arrived lot
at the offer's price. Settlement: each producer's money owed and due is paid in full from dirty
cash at home if it covers it (debit `D2000`, credit `D1000_cash`), else not at all, and the
month counts as late: the producer's late step rises by `late_price_bp` (decaying by
`late_decay_bp` a month it does not rise), and at `refuse_late_months` late months in a row it
refuses the player until paid. Tolls: debit `D5200_logistics`, credit `D1000_cash`.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Final

import numpy as np
from simcore.kernel.ledger import LedgerBalances, LedgerEntry, LedgerLine
from simcore.kernel.log import LogItem
from simcore.kernel.rng import RngFactory
from simcore.state import CoreState

from plaza.sim.books import DIRTY, DIRTY_CASH
from plaza.sim.books_month import dirty_cash_of
from plaza.sim.corridor_politics import landed_offer
from plaza.sim.corridors import ally_toll_bp, flow_toll_bp, region_of
from plaza.sim.corridors_data import BASE_REGION
from plaza.sim.data_models import GameData
from plaza.sim.heat_state import Heat
from plaza.sim.imports_data import BP
from plaza.sim.imports_state import (
    NEVER,
    ImportConsignment,
    ImportResult,
    Imports,
    ImportsMonth,
    Offer,
    Payable,
    Producer,
)
from plaza.sim.inventory import add_cost
from plaza.sim.logistics import FLOW, HELD, RIVAL, UNALIGNED, plaza_status
from plaza.sim.logistics_state import Logistics
from plaza.sim.rivals_market import credit_tolls
from plaza.sim.rivals_state import Rivals
from plaza.sim.seizure_odds import seizure_rates
from plaza.sim.sitdowns.effects import cut, producer_term, toll_term
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.supply import log_item
from plaza.sim.supply_state import Supply
from plaza.sim.world_data import ImportLane, Plaza

GEN_TURN: Final = -1  # the month before turn 0: the breakaway's contacts abroad
OWED: Final = "D2000_owed_to_suppliers"
SUPPLY_COST: Final = "D5100_supply"


def producer_stream(rng: RngFactory, turn: int, producer_id: int) -> np.random.Generator:
    """Row 41 `producer`, key (producer_id,): the one call site for generation and offers."""
    return rng.stream(turn, "producer", producer_id)


LOGISTICS: Final = "D5200_logistics"
IMPORT_KIND: Final = "import"


# --- producers and offers -----------------------------------------------------------------


def _uniform_int(gen: np.random.Generator, lo: int, hi: int) -> int:
    return lo + int(gen.integers(0, hi - lo + 1))


def refuses(data: GameData, producer: Producer) -> bool:
    """A producer refuses the player while its late months in a row stand at the line."""
    return producer.late_run >= data.balance.imports.payment.refuse_late_months


def price_a_lot_cents(data: GameData, producer: Producer, noise_bp: int) -> int:
    """A lot's price: the reference price x `price_ref_bp` x (base factor + late step) x the
    month's noise."""
    ib = data.balance.imports
    product = data.products.product(ib.product)
    assert product is not None
    base = product.ref_price_cents * ib.price_ref_bp // BP
    return base * (producer.price_bp + producer.late_bp) // BP * noise_bp // BP


def _offer_from(
    gen: np.random.Generator, data: GameData, producer: Producer, turn: int
) -> Offer | None:
    """Four draws, always: offers at all, lots, quality, price noise."""
    terms = data.balance.imports.offers
    u = int(float(gen.random()) * BP)
    lots = _uniform_int(gen, *terms.lots)
    quality = _uniform_int(gen, *terms.quality_bp)
    noise = _uniform_int(gen, *terms.price_noise_bp)
    if refuses(data, producer) or u >= producer.reliability_bp:
        return None
    return Offer(producer.id, turn, lots, quality, price_a_lot_cents(data, producer, noise))


def generate_producers(
    rng: RngFactory, data: GameData, first_turn: int
) -> tuple[tuple[Producer, ...], tuple[Offer, ...]]:
    """The producers, each drawn on its own key at the turn before the first month, and each
    one's offer for `first_turn` from the same generator."""
    terms = data.balance.imports.producers
    producers: list[Producer] = []
    offers: list[Offer] = []
    names: set[str] = set()
    for pid in range(1, terms.count + 1):
        gen = producer_stream(rng, GEN_TURN, pid)
        reliability = _uniform_int(gen, *terms.reliability_bp)
        price = _uniform_int(gen, *terms.price_bp)
        first = terms.name_first[int(gen.integers(0, len(terms.name_first)))]
        second = terms.name_second[int(gen.integers(0, len(terms.name_second)))]
        name = f"{first} {second}"
        n = 2
        while name in names:
            name = f"{first} {second} {n}"
            n += 1
        names.add(name)
        producer = Producer(
            id=pid,
            name=name,
            region=terms.regions[(pid - 1) % len(terms.regions)],
            reliability_bp=reliability,
            price_bp=price,
        )
        producers.append(producer)
        offer = _offer_from(gen, data, producer, first_turn)
        if offer is not None:
            offers.append(offer)
    return tuple(producers), tuple(offers)


def start_imports(rng: RngFactory, data: GameData, first_turn: int) -> Imports:
    if not data.balance.imports.enabled:
        return Imports()
    producers, offers = generate_producers(rng, data, first_turn)
    return Imports(producers=producers, offers=offers, started=True)


def ensure_imports(state: CoreState, rng: RngFactory, data: GameData) -> CoreState:
    """A save from before PL-M7c gains its producers in its first month, with New game's
    draws; the phase then draws next month's offers."""
    if state.sub(Imports).started:
        return state
    return state.with_sub(start_imports(rng, data, state.turn))


def next_offers(state: CoreState, rng: RngFactory, data: GameData) -> tuple[Offer, ...]:
    """Every producer's offer for next month, drawn this month (stream `producer`)."""
    out = []
    for producer in state.sub(Imports).producers:
        offer = _offer_from(
            producer_stream(rng, state.turn, producer.id), data, producer, state.turn + 1
        )
        offer = landed_offer(state, data, producer, offer)  # PL-M14: its territory
        if offer is not None:
            term = producer_term(state, producer.id, offer.turn)  # PL-M15
            if term is not None:
                offer = replace(offer, price_cents=cut(offer.price_cents, term))
            out.append(offer)
    return tuple(out)


# --- lanes ----------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class LaneTerms:
    """A lane's month to one delivery plaza."""

    lane_id: int
    plaza_key: str
    status: str
    transit_months: int
    base_risk_bp: int
    held_risk_cut_bp: int
    toll_bp: int  # of the value: the unaligned toll, or the rival holder's
    toll_rival_id: int  # 0: no rival takes it

    @property
    def risk_bp(self) -> int:
        return min(BP, max(0, self.base_risk_bp - self.held_risk_cut_bp))


def lane_terms(state: CoreState, data: GameData, lane: ImportLane, plaza_key: str) -> LaneTerms:
    lb = data.balance.logistics
    method = data.routes.method(lane.method)
    assert method is not None
    status = plaza_status(state, data, plaza_key)
    toll_bp, rival_id = 0, 0
    if status == UNALIGNED:
        toll_bp = lb.toll_bp
    elif status == FLOW:  # PL-M14: a region not entered
        there = data.world.plaza(plaza_key)
        assert there is not None
        toll_bp = lb.toll_bp * (flow_toll_bp(state, data, there.id) or 0) // BP
    elif status == RIVAL:
        plaza = data.world.plaza(plaza_key)
        assert plaza is not None
        rivals = state.sub(Rivals)
        rid = rivals.holder_of(plaza.id)
        rival = None if rid is None else rivals.rival(rid)
        if rival is not None:
            factor = data.rivals.personality(rival.personality).toll_factor_bp
            factor = ally_toll_bp(state, data, rival.id, factor)  # PL-M14
            factor = cut(factor, toll_term(state, rival.id))  # PL-M15
            toll_bp, rival_id = lb.toll_bp * factor // BP, rival.id
    return LaneTerms(
        lane_id=lane.id,
        plaza_key=plaza_key,
        status=status,
        transit_months=lb.transit_months[method.transit_time - 1],
        base_risk_bp=lb.risk_bp[method.seizure_risk - 1],
        held_risk_cut_bp=lb.held_risk_bp if status == HELD else 0,
        toll_bp=toll_bp,
        toll_rival_id=rival_id,
    )


def lane_rates(state: CoreState, data: GameData, terms: LaneTerms) -> tuple[int, int]:
    """(seized, partly seized) bp for an import on the lane this month: PL-M5b's odds, read on
    the organisation's heat band."""
    product = data.balance.imports.product
    org_heat = state.sub(Heat).org_bp
    plaza = data.world.plaza(terms.plaza_key)  # PL-M16: customs reach at the arrival plaza
    arrival = () if plaza is None else (plaza.id,)
    return seizure_rates(
        state, data, terms.lane_id, terms.risk_bp, product, heat_bp=org_heat, plaza_ids=arrival
    )


# --- the imports phase ------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class ImportsMonthOut:
    state: CoreState
    entries: tuple[LedgerEntry, ...]
    log: tuple[LogItem, ...]


def _entry(
    turn: int, memo: str, debit: str, credit: str, amount: int, dims: dict[str, str]
) -> LedgerEntry:
    d = tuple(sorted(dims.items()))
    return LedgerEntry(
        turn,
        PLAYER_ORG_ID,
        memo,
        (LedgerLine(debit, amount, dims=d), LedgerLine(credit, -amount, dims=d)),
        book=DIRTY,
    )


def joins_home_stock(data: GameData, plaza: Plaza) -> bool:
    """An arrival in the northern producing region joins the home stock; anywhere else it
    waits for a route (PL-M14: an Andean port is a producing region, but far from home)."""
    return plaza.zone == "producing_region" and region_of(data, plaza.id) == BASE_REGION


def lost_share_bp(c: ImportConsignment) -> int:
    if not c.named:
        return 0
    if c.outcome in ("seized", "stolen"):
        return BP
    if c.outcome == "partly_seized":
        return c.loss_share_bp
    return 0


def imports_month(
    state: CoreState, rng: RngFactory, data: GameData, balances: LedgerBalances
) -> ImportsMonthOut:
    """The imports phase's body (module docstring)."""
    ib = data.balance.imports
    if not ib.enabled:
        return ImportsMonthOut(state, (), ())
    state = ensure_imports(state, rng, data)
    turn = state.turn
    imp = state.sub(Imports)
    supply = state.sub(Supply)
    logistics = state.sub(Logistics)  # PL-M10c: cargo owned, for the mean cost
    entries: list[LedgerEntry] = []
    logs: list[LogItem] = []
    totals = ImportsMonth(turn=turn)
    tolls_to: dict[int, int] = {}
    producers = {p.id: p for p in imp.producers}
    # --- this month's departures: their tolls
    for c in imp.in_transit:
        if c.departed_turn != turn:
            continue
        totals = replace(totals, lots_bought=totals.lots_bought + c.lots)
        if c.toll_cents > 0:
            dims = {"kind": "toll", "lane": str(c.lane_id), "product": c.product}
            entries.append(_entry(turn, "Import toll", LOGISTICS, DIRTY_CASH, c.toll_cents, dims))
            totals = replace(totals, toll_cents=totals.toll_cents + c.toll_cents)
            if c.toll_rival_id:
                tolls_to[c.toll_rival_id] = tolls_to.get(c.toll_rival_id, 0) + c.toll_cents
    # --- arrivals: every import due this month, in id order
    staying: list[ImportConsignment] = []
    payables = list(imp.payables)
    results = list(imp.results)
    delay = data.balance.logistics.outcomes.delay_months
    for c in sorted(imp.in_transit, key=lambda x: x.id):
        if c.due_turn > turn:
            staying.append(c)
            continue
        if c.named and c.outcome == "delayed" and not c.delayed:
            staying.append(replace(c, due_turn=c.due_turn + delay, delayed=True))
            logs.append(log_item(turn, "import_delayed", "shipment", c.id, shipment=c.id))
            continue
        left = c.lots - c.lost_at_departure
        lost = left * lost_share_bp(c) // BP
        arrived = left - lost
        plaza = next(p for p in data.world.plazas if p.id == c.plaza_id)
        # PL-M10c: price and toll over the lots that arrived join the product's mean cost
        cost = arrived * c.price_cents + c.toll_cents
        supply = add_cost(supply, logistics, imp, c.product, arrived, cost)
        if arrived > 0 and joins_home_stock(data, plaza):
            home = supply.stock_of(c.product)
            total = home.lots + arrived
            mean = (home.lots * home.quality_bp + arrived * c.quality_bp) // total
            supply = supply.put_stock(replace(home, lots=total, quality_bp=mean))
        else:
            imp = imp.add_stock(c.plaza_id, c.product, arrived, c.quality_bp)
        owed = arrived * c.price_cents
        if owed > 0:
            dims = {"kind": IMPORT_KIND, "product": c.product, "producer": str(c.producer_id)}
            entries.append(_entry(turn, "Import owed", SUPPLY_COST, OWED, owed, dims))
            payables.append(Payable(c.id, c.producer_id, owed, turn + ib.payment.due_months))
        p = producers[c.producer_id]
        producers[p.id] = replace(
            p,
            lots_delivered=p.lots_delivered + arrived,
            lots_lost=p.lots_lost + lost + c.lost_at_departure,
        )
        totals = replace(
            totals,
            lots_arrived=totals.lots_arrived + arrived,
            lots_lost=totals.lots_lost + lost,
            owed_cents=totals.owed_cents + owed,
        )
        results.append(
            ImportResult(
                id=c.id,
                producer_id=c.producer_id,
                lane_id=c.lane_id,
                plaza_id=c.plaza_id,
                lots=c.lots,
                arrived_lots=arrived,
                departed_turn=c.departed_turn,
                resolved_turn=turn,
                outcome=c.outcome if c.named else "arrived",
                named=c.named,
            )
        )
        logs.append(
            log_item(
                turn,
                "import_result",
                "shipment",
                c.id,
                shipment=c.id,
                producer=p.name,
                plaza=plaza.name,
                arrived=arrived,
                lost=lost + c.lost_at_departure,
            )
        )
    # --- settlement: each bill due is paid whole or not at all, oldest first; a producer with
    # a bill left unpaid has a late month
    cash = dirty_cash_of(balances) - totals.toll_cents
    pay = ib.payment
    for pid in sorted(producers):
        p = producers[pid]
        due = sorted(
            (x for x in payables if x.producer_id == pid and x.due_turn <= turn),
            key=lambda x: (x.due_turn, x.consignment_id),
        )
        decayed = p.late_bp * (BP - pay.late_decay_bp) // BP
        if not due:
            producers[pid] = replace(p, late_bp=decayed)
            continue
        paid = []
        for x in due:
            if x.cents <= cash:
                cash -= x.cents
                paid.append(x)
        if paid:
            total = sum(x.cents for x in paid)
            payables = [x for x in payables if x not in paid]
            dims = {"kind": IMPORT_KIND, "producer": str(pid)}
            entries.append(_entry(turn, "Producer paid", OWED, DIRTY_CASH, total, dims))
            totals = replace(totals, paid_cents=totals.paid_cents + total)
        if len(paid) == len(due):
            if refuses(data, p):
                logs.append(log_item(turn, "producer_resumes", "producer", pid, producer=p.name))
            producers[pid] = replace(
                p, late_bp=decayed, late_run=0, months_on_time=p.months_on_time + 1
            )
            continue
        late = replace(
            p,
            late_bp=p.late_bp + pay.late_price_bp,
            late_run=p.late_run + 1,
            months_late=p.months_late + 1,
        )
        if refuses(data, late) and not refuses(data, p):
            late = replace(late, refused_turn=turn)
            logs.append(log_item(turn, "producer_refuses", "producer", pid, producer=p.name))
        else:
            logs.append(log_item(turn, "producer_unpaid", "producer", pid, producer=p.name))
        producers[pid] = late
    imp = replace(
        imp,
        producers=tuple(producers[k] for k in sorted(producers)),
        in_transit=tuple(staying),
        payables=tuple(sorted(payables, key=lambda x: (x.due_turn, x.consignment_id))),
        results=tuple(sorted(results, key=lambda r: r.id)),
        month=totals,
    )
    state = state.with_sub(supply).with_sub(imp)
    state = state.with_sub(replace(imp, offers=next_offers(state, rng, data)))
    state = credit_tolls(state, tolls_to)
    return ImportsMonthOut(state, tuple(entries), tuple(logs))


__all__ = [
    "NEVER",
    "ImportsMonthOut",
    "LaneTerms",
    "ensure_imports",
    "generate_producers",
    "imports_month",
    "lane_rates",
    "lane_terms",
    "start_imports",
]

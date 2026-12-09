"""The imports sub-state (PL-M7c sub-tasks 4-5): the off-map producers with their memory, the
month's offers, imports in transit, the money owed for arrived lots, the import stock waiting at
a crossing, and the month's totals. Rules live in `plaza.sim.imports`; this module only holds
the records. Every tuple is sorted by its id or key.

A producer's reliability and base price factor are hidden (SC-0008): stored to run the game and
rebuild a save, never served. The player sees each producer's record (lots bought and delivered,
months paid on time and late, what is owed now, whether it refuses) and its offers.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Final, Literal

from simcore.kernel.hidden import hidden_field

NEVER: Final = -1_000_000  # tunable-exempt: a turn that never happened

type ImportOutcome = Literal["arrived", "delayed", "partly_seized", "seized", "stolen"]


@dataclass(frozen=True, slots=True)
class Producer:
    """An off-map producer and its memory of the player (TST contracts' pattern).
    `late_bp` is the price step for late payment, shown on its offers; `late_run` the late
    months in a row; it refuses the player while `late_run` is at the refusal line."""

    id: int
    name: str
    region: str
    reliability_bp: int = hidden_field(default=0)
    price_bp: int = hidden_field(default=0)
    late_bp: int = 0
    lots_bought: int = 0
    lots_delivered: int = 0
    lots_lost: int = 0
    months_on_time: int = 0
    months_late: int = 0
    late_run: int = 0
    refused_turn: int = NEVER


@dataclass(frozen=True, slots=True)
class Offer:
    """A producer's offer for the month `turn` (drawn the month before): lots at a quality and
    a price a lot (cents, the late step included)."""

    producer_id: int
    turn: int
    lots: int
    quality_bp: int
    price_cents: int


@dataclass(frozen=True, slots=True)
class ImportConsignment:
    """Lots bought and on their way along a lane to a delivery plaza. A named one carries its
    outcome, drawn when it left (stream `shipment`, the id from the logistics counter), held
    until it is due and never served before then. The toll is posted in its departure month's
    imports phase (`toll_cents`, and the rival holder's part)."""

    id: int
    producer_id: int
    lane_id: int
    plaza_id: int
    product: str
    lots: int
    quality_bp: int
    price_cents: int  # a lot, owed for each lot that arrives
    departed_turn: int
    due_turn: int
    named: bool
    value_cents: int
    toll_cents: int
    toll_rival_id: int = 0  # the rival holding the delivery plaza (0: none)
    lost_at_departure: int = 0  # flow's seized share, taken when it left
    outcome: ImportOutcome = "arrived"
    loss_share_bp: int = 0
    delayed: bool = False


@dataclass(frozen=True, slots=True)
class Payable:
    """Money owed to a producer for lots that arrived (`D2000_owed_to_suppliers`)."""

    consignment_id: int
    producer_id: int
    cents: int
    due_turn: int


@dataclass(frozen=True, slots=True)
class ImportStock:
    """Imported lots waiting at a crossing for a route that passes it."""

    plaza_id: int
    product: str
    lots: int = 0
    quality_bp: int = 0


@dataclass(frozen=True, slots=True)
class ImportResult:
    """An import once it has arrived or been lost: the record the producers panel lists."""

    id: int
    producer_id: int
    lane_id: int
    plaza_id: int
    lots: int
    arrived_lots: int
    departed_turn: int
    resolved_turn: int
    outcome: ImportOutcome
    named: bool


@dataclass(frozen=True, slots=True)
class ImportsMonth:
    turn: int = -1
    lots_bought: int = 0
    lots_arrived: int = 0
    lots_lost: int = 0
    owed_cents: int = 0  # owed for this month's arrivals
    paid_cents: int = 0
    toll_cents: int = 0


@dataclass(frozen=True, slots=True)
class Imports:
    producers: tuple[Producer, ...] = ()
    offers: tuple[Offer, ...] = ()
    in_transit: tuple[ImportConsignment, ...] = ()
    payables: tuple[Payable, ...] = ()
    stock: tuple[ImportStock, ...] = ()
    results: tuple[ImportResult, ...] = ()
    month: ImportsMonth = ImportsMonth()
    started: bool = False

    def producer(self, producer_id: int) -> Producer | None:
        return next((p for p in self.producers if p.id == producer_id), None)

    def offer(self, producer_id: int, turn: int) -> Offer | None:
        return next(
            (o for o in self.offers if o.producer_id == producer_id and o.turn == turn), None
        )

    def owed(self, producer_id: int) -> int:
        return sum(p.cents for p in self.payables if p.producer_id == producer_id)

    def in_transit_from(self, producer_id: int) -> ImportConsignment | None:
        return next((c for c in self.in_transit if c.producer_id == producer_id), None)

    def stock_at(self, plaza_id: int, product: str) -> ImportStock:
        return next(
            (s for s in self.stock if (s.plaza_id, s.product) == (plaza_id, product)),
            ImportStock(plaza_id, product),
        )

    def put_producer(self, producer: Producer) -> Imports:
        rest = [p for p in self.producers if p.id != producer.id]
        rest.append(producer)
        return replace(self, producers=tuple(sorted(rest, key=lambda p: p.id)))

    def put_stock(self, stock: ImportStock) -> Imports:
        key = (stock.plaza_id, stock.product)
        rest = [s for s in self.stock if (s.plaza_id, s.product) != key]
        if stock.lots > 0:
            rest.append(stock)
        return replace(self, stock=tuple(sorted(rest, key=lambda s: (s.plaza_id, s.product))))

    def add_stock(self, plaza_id: int, product: str, lots: int, quality_bp: int) -> Imports:
        if lots <= 0:
            return self
        had = self.stock_at(plaza_id, product)
        total = had.lots + lots
        mean = (had.lots * had.quality_bp + lots * quality_bp) // total
        return self.put_stock(ImportStock(plaza_id, product, total, mean))

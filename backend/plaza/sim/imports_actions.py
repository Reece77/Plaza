"""The player's import action (PL-M7c sub-task 5; TST ADR-0014: immediate actions).

`buy_import(producer_id, lane, plaza_id)` buys a producer's whole offer for this month and
sends it along the lane to the chosen port or crossing. No cash changes hands at purchase: the
toll posts in this month's imports phase and the producer is paid for the lots that arrive
(`plaza.sim.imports`). It is refused, changing nothing, if the producer has no offer this
month or refuses the player, if the lane does not serve the plaza, if an import from that
producer is already in transit, or if the dirty cash at home does not cover the toll.

A named import draws its outcome now, on row 22 `shipment` keyed by its id from the logistics
counter (the same two draws as a route's consignment); flow loses the seized rate now.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Final, Literal

from simcore.actions import ActionRegistry
from simcore.kernel.ledger import LedgerEntry
from simcore.kernel.log import LogItem
from simcore.kernel.rng import RngFactory
from simcore.state import CoreState

from plaza.sim.data_models import GameData
from plaza.sim.errors import ImportRuleError, ProducerNotFoundError
from plaza.sim.imports import lane_rates, lane_terms, refuses
from plaza.sim.imports_data import BP
from plaza.sim.imports_state import ImportConsignment, Imports
from plaza.sim.logistics import draw_outcome, stage, threshold_cents
from plaza.sim.logistics_state import Logistics
from plaza.sim.supply import log_item


@dataclass(frozen=True, slots=True)
class BuyImport:
    producer_id: int
    lane: str  # an import lane's key
    plaza_id: int
    kind: Literal["buy_import"] = "buy_import"


type ImportsAction = BuyImport
type Outcome = tuple[CoreState, tuple[LedgerEntry, ...], tuple[LogItem, ...]]
type Handler = Callable[[CoreState, ImportsAction, GameData, RngFactory, int], Outcome]


@dataclass(frozen=True, slots=True)
class Purchase:
    """What a purchase would be, before it is made (shared with Explain)."""

    consignment: ImportConsignment
    rates: tuple[int, int]


def plan_purchase(state: CoreState, action: BuyImport, data: GameData) -> Purchase:
    """Check every rule and build the consignment, drawing nothing."""
    ib = data.balance.imports
    if not ib.enabled:
        raise ImportRuleError("imports are not enabled")
    imp = state.sub(Imports)
    producer = imp.producer(action.producer_id)
    if producer is None:
        raise ProducerNotFoundError(f"no producer {action.producer_id}")
    if refuses(data, producer):
        raise ImportRuleError(f"{producer.name} refuses to deal until it is paid")
    offer = imp.offer(producer.id, state.turn)
    if offer is None:
        raise ImportRuleError(f"{producer.name} has no offer this month")
    lane = data.catalogue.lane(action.lane)
    if lane is None:
        raise ImportRuleError(f"no import lane {action.lane!r}")
    plaza = next((p for p in data.world.plazas if p.id == action.plaza_id), None)
    if plaza is None or plaza.key not in lane.plazas:
        raise ImportRuleError(f"{lane.name} does not deliver there")
    if imp.in_transit_from(producer.id) is not None:
        raise ImportRuleError(f"an import from {producer.name} is already on its way")
    product = data.products.product(ib.product)
    assert product is not None
    terms = lane_terms(state, data, lane, plaza.key)
    value = offer.lots * product.ref_price_cents
    toll = value * terms.toll_bp // BP
    rates = lane_rates(state, data, terms)
    limit = threshold_cents(data, stage(state, data), "cargo")
    named = limit is not None and value >= limit
    shipment_id = state.sub(Logistics).next_shipment_id
    consignment = ImportConsignment(
        id=shipment_id,
        producer_id=producer.id,
        lane_id=lane.id,
        plaza_id=plaza.id,
        product=product.key,
        lots=offer.lots,
        quality_bp=offer.quality_bp,
        price_cents=offer.price_cents,
        departed_turn=state.turn,
        due_turn=state.turn + terms.transit_months,
        named=named,
        value_cents=value,
        toll_cents=toll,
        toll_rival_id=terms.toll_rival_id if toll > 0 else 0,
        lost_at_departure=0 if named else offer.lots * rates[0] // BP,
    )
    return Purchase(consignment, rates)


def buy_import(
    state: CoreState, action: ImportsAction, data: GameData, rng: RngFactory, cash: int
) -> Outcome:
    plan = plan_purchase(state, action, data)
    c = plan.consignment
    if c.toll_cents > cash:
        raise ImportRuleError("not enough dirty cash at home for the toll")
    if c.named:
        outcome, share = draw_outcome(rng, data.balance.logistics, state.turn, c.id, 0, plan.rates)
        c = replace(c, outcome=outcome, loss_share_bp=share)
    imp = state.sub(Imports)
    producer = imp.producer(c.producer_id)
    assert producer is not None
    imp = imp.put_producer(replace(producer, lots_bought=producer.lots_bought + c.lots))
    imp = replace(
        imp,
        in_transit=tuple(sorted((*imp.in_transit, c), key=lambda x: x.id)),
        offers=tuple(o for o in imp.offers if o.producer_id != c.producer_id),
    )
    logistics = state.sub(Logistics)
    logistics = replace(logistics, next_shipment_id=logistics.next_shipment_id + 1)
    item = log_item(
        state.turn, "import_bought", "shipment", c.id, producer=producer.name, lots=c.lots
    )
    return state.with_sub(imp).with_sub(logistics), (), (item,)


# --- the registry --------------------------------------------------------------------------

_KINDS: Final[tuple[tuple[str, type[ImportsAction], Handler], ...]] = (
    ("buy_import", BuyImport, buy_import),
)


def _registry() -> ActionRegistry[Handler]:
    reg: ActionRegistry[Handler] = ActionRegistry()
    for kind, cls, fn in _KINDS:
        reg.register({kind: cls}, fn)
    return reg


REGISTRY: Final = _registry()
IMPORTS_ACTION_TYPES: Final = tuple(cls for _, cls, _ in _KINDS)


def apply_action(
    state: CoreState, action: ImportsAction, data: GameData, rng: RngFactory, cash: int
) -> Outcome:
    """Apply one action at once, or raise a `SimError` and change nothing."""
    return REGISTRY.handler(action)(state, action, data, rng, cash)

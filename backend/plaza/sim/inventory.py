"""Product inventory valued in the books (PL-M10c sub-task 6; ADR PL-0020 section 4).

Each product carries a mean cost a lot (`Stock.cost_cents`, integer cents, lot-weighted over
every lot of it the organisation owns): a site's month adds its supply and running cost over
the lots it made, and an import adds its price and toll over the lots that arrived. Lots
leave at that mean, so selling, shipping or losing them never moves it.

At the end of the month (the `inventory` phase, after the events), `D1100_product_inventory`
is set to every lot owned at its product's mean cost: home stock, cargo in transit, lots at a
market unsold and imports waiting at a crossing. The change posts against the dirty equity
account `D3200_inventory_reserve`, so no cost line, no cash balance and no planner input
moves: supply and running costs stay costs of the month they are paid.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Final

from simcore.kernel.ledger import LedgerBalances, LedgerEntry, LedgerLine, account_balance
from simcore.state import CoreState
from simcore.turn import TurnContext

from plaza.sim.books import DIRTY
from plaza.sim.imports_state import Imports
from plaza.sim.logistics_state import Logistics
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.supply_state import Supply

INVENTORY: Final = "D1100_product_inventory"
RESERVE: Final = "D3200_inventory_reserve"


def owned_lots(supply: Supply, logistics: Logistics, imports: Imports, product: str) -> int:
    """Every lot of `product` the organisation owns: home stock, cargo in transit, lots at a
    market and imports waiting at a crossing (imports still on their lane are not yet paid
    for, so not yet owned)."""
    return (
        supply.stock_of(product).lots
        + sum(c.lots for c in logistics.in_transit if c.kind == "cargo" and c.product == product)
        + sum(s.lots for s in logistics.market_stock if s.product == product)
        + sum(s.lots for s in imports.stock if s.product == product)
    )


def mean_cost(held: int, held_cost: int, lots: int, cents: int) -> int:
    """The lot-weighted mean cost once `lots` costing `cents` in all join `held` lots at
    `held_cost` each (floored to the cent)."""
    total = held + lots
    if total <= 0:
        return held_cost
    return (held * held_cost + cents) // total


def add_cost(
    supply: Supply, logistics: Logistics, imports: Imports, product: str, lots: int, cents: int
) -> Supply:
    """`product`'s mean cost once `lots` costing `cents` join what is owned. Call it before
    the lots are added to any holding."""
    if lots <= 0:
        return supply
    stock = supply.stock_of(product)
    held = owned_lots(supply, logistics, imports, product)
    cost = mean_cost(held, stock.cost_cents, lots, max(0, cents))
    return supply.put_stock(replace(stock, cost_cents=cost))


@dataclass(frozen=True, slots=True)
class Holding:
    product: str
    lots: int
    cost_cents: int  # a lot

    @property
    def value_cents(self) -> int:
        return self.lots * self.cost_cents


def holdings(state: CoreState) -> tuple[Holding, ...]:
    """Each product owned, by key, with its lots and mean cost."""
    supply, logistics, imports = state.sub(Supply), state.sub(Logistics), state.sub(Imports)
    products = {s.product for s in supply.stock}
    products |= {c.product for c in logistics.in_transit if c.kind == "cargo"}
    products |= {s.product for s in logistics.market_stock}
    products |= {s.product for s in imports.stock}
    out = []
    for product in sorted(products):
        lots = owned_lots(supply, logistics, imports, product)
        if lots > 0:
            out.append(Holding(product, lots, supply.stock_of(product).cost_cents))
    return tuple(out)


def inventory_value(state: CoreState) -> int:
    return sum(h.value_cents for h in holdings(state))


def money_text(cents: int) -> str:
    """Whole dollars with separators, as `plaza.sim.events_world.money_text` writes them (not
    imported: the events module imports the rules that report losses)."""
    sign = "-" if cents < 0 else ""
    return f"{sign}${abs(cents) // 100:,}"


def value_lost(state: CoreState, product: str, lots: int) -> dict[str, int | str]:
    """A loss of `lots` of `product` at cost, for its report line."""
    cents = max(0, lots) * state.sub(Supply).stock_of(product).cost_cents
    return {"value": money_text(cents), "value_cents": cents}


def revalue(state: CoreState, balances: LedgerBalances) -> tuple[LedgerEntry, ...]:
    """The month-end entry setting `D1100_product_inventory` to the inventory's value."""
    change = inventory_value(state) - account_balance(balances, PLAYER_ORG_ID, INVENTORY)
    if change == 0:
        return ()
    return (
        LedgerEntry(
            state.turn,
            PLAYER_ORG_ID,
            "Inventory revalued at mean cost",
            (LedgerLine(INVENTORY, change), LedgerLine(RESERVE, -change)),
            book=DIRTY,
        ),
    )


def inventory_phase(ctx: TurnContext) -> TurnContext:
    """PL-M10c, after the events: the product inventory at mean cost. Nothing draws."""
    return ctx.post(*revalue(ctx.state, ctx.balances))

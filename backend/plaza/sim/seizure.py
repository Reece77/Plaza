"""Asset seizure, as a hook (PL-M4 sub-task 10; ADR PL-0003 section 4).

`seize` removes dirty cash, product, a front, clean cash or (PL-M18) a share of the leader's
account, as an enforcement outcome would.
Nothing calls it until PL-M5 builds the cause (cases, raids and trials). Dirty losses post to
`D5500_losses`; seized clean assets are lost from the clean book to `C5500_losses` with a
court record. Product is held in lots only until PL-M5 values inventory, so its seizure moves
no money. The log line is an outcome, never a scene (ADR PL-0008 section 4). Nothing draws.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Final

from simcore.kernel.ledger import LedgerBalances, LedgerEntry
from simcore.kernel.log import LogItem
from simcore.state import CoreState

from plaza.sim.books import CLEAN, CLEAN_CASH, DIRTY, DIRTY_CASH
from plaza.sim.books_state import Books, CourtRecord, SeizureKind
from plaza.sim.data_models import GameData
from plaza.sim.errors import BooksRuleError, FrontNotFoundError
from plaza.sim.fronts import (
    CLEAN_LOSSES,
    DIRTY_LOSSES,
    FRONT_DIM,
    FRONTS,
    LEADER_ACCOUNT,
    balance_of,
    entry,
)
from plaza.sim.inventory import money_text
from plaza.sim.legitimacy.state import Legitimacy
from plaza.sim.supply import log_item
from plaza.sim.supply_state import Supply

BP: Final = 10_000  # tunable-exempt: basis points in one
BUSINESS_ASSETS: Final = "C1200_legitimate_assets"


@dataclass(frozen=True, slots=True)
class Seizure:
    state: CoreState
    entries: tuple[LedgerEntry, ...]
    log: tuple[LogItem, ...]
    seized: int  # cents, or lots for product


def _record(books: Books, turn: int, kind: SeizureKind, target: int, amount: int) -> Books:
    number = len(books.court_records) + 1
    return books.add_record(CourtRecord(number, turn, kind, target, amount))


def seize(
    state: CoreState,
    balances: LedgerBalances,
    kind: SeizureKind,
    target: int,
    amount: int,
    data: GameData,
) -> Seizure:
    """Seize up to `amount` (cents; lots for product) of `kind`. `target` is the product id
    for product and the front id for a front (whose whole book value goes); 0 for cash."""
    if amount < 0:
        raise BooksRuleError("a seizure cannot be negative")
    turn = state.turn
    books = state.sub(Books)
    if kind == "dirty_cash":
        taken = min(amount, max(0, balance_of(balances, DIRTY_CASH)))
        entries = (
            (entry(turn, "Dirty cash seized", DIRTY_LOSSES, DIRTY_CASH, taken, DIRTY),)
            if taken
            else ()
        )
        item = log_item(turn, "cash_seized", "books", 0, amount=taken)
        return Seizure(state, entries, (item,), taken)
    if kind == "clean_cash":
        taken = min(amount, max(0, balance_of(balances, CLEAN_CASH)))
        entries = (
            (entry(turn, "Clean cash seized", CLEAN_LOSSES, CLEAN_CASH, taken, CLEAN),)
            if taken
            else ()
        )
        books = _record(books, turn, kind, 0, taken)
        item = log_item(turn, "clean_cash_seized", "books", 0, amount=taken)
        return Seizure(state.with_sub(books), entries, (item,), taken)
    if kind == "leader_account":  # PL-M18: the agency traces the family's accounts
        taken = min(amount, max(0, balance_of(balances, LEADER_ACCOUNT)))
        entries = (
            (entry(turn, "Leader's account seized", CLEAN_LOSSES, LEADER_ACCOUNT, taken, CLEAN),)
            if taken
            else ()
        )
        books = _record(books, turn, kind, 0, taken)
        item = log_item(turn, "leader_account_seized", "books", 0, amount=taken)
        return Seizure(state.with_sub(books), entries, (item,), taken)
    if kind == "front":
        front = books.front(target)
        if front is None:
            raise FrontNotFoundError(f"no front {target}")
        value = front.book_value_cents
        dims = ((FRONT_DIM, str(front.id)),)
        entries = (
            (entry(turn, "Front seized", CLEAN_LOSSES, FRONTS, value, CLEAN, dims),)
            if value
            else ()
        )
        books = _record(books.drop_front(front.id), turn, kind, front.id, value)
        item = log_item(turn, "front_seized", "front", front.id, front=front.id)
        return Seizure(state.with_sub(books), entries, (item,), value)
    supply = state.sub(Supply)
    key = next((p.key for p in data.products.products if p.id == target), None)
    product = None if key is None else supply.stock_of(key)
    if product is None or product.lots == 0:
        return Seizure(state, (), (), 0)
    lots = min(amount, product.lots)
    supply = supply.put_stock(replace(product, lots=product.lots - lots))
    cost = lots * product.cost_cents  # PL-M10c: the value lost at cost
    item = log_item(
        turn,
        "product_seized",
        "product",
        target,
        lots=lots,
        value=money_text(cost),
        value_cents=cost,
    )
    return Seizure(state.with_sub(supply), (), (item,), lots)


def seize_business(state: CoreState, front_id: int, share_bp: int) -> Seizure:
    """PL-M19: a trace takes `share_bp` of a group business's book value, from its price
    (`C1100_fronts`) and from each of its levels (`C1200_legitimate_assets`) alike, with a
    court record. The business stays open."""
    books, group = state.sub(Books), state.sub(Legitimacy)
    front, business = books.front(front_id), group.business(front_id)
    if front is None or business is None:
        raise FrontNotFoundError(f"no business {front_id}")
    turn = state.turn
    price = front.book_value_cents * share_bp // BP
    levels = tuple(
        replace(lv, cost_cents=lv.cost_cents - lv.cost_cents * share_bp // BP)
        for lv in business.levels
    )
    built = business.built_cents - sum(lv.cost_cents for lv in levels)
    dims = ((FRONT_DIM, str(front_id)),)
    entries = tuple(
        entry(turn, "Business traced", CLEAN_LOSSES, account, cents, CLEAN, dims)
        for account, cents in ((FRONTS, price), (BUSINESS_ASSETS, built))
        if cents > 0
    )
    taken = price + built
    books = books.put_front(replace(front, book_value_cents=front.book_value_cents - price))
    books = _record(books, turn, "business", front_id, taken)
    item = log_item(turn, "business_traced", "front", front_id, front=front_id, amount=taken)
    changed = state.with_sub(books).with_sub(group.put(replace(business, levels=levels)))
    return Seizure(changed, entries, (item,), taken)

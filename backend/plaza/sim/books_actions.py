"""The player's books actions (PL-M4 brief, sub-tasks 4, 7 and 9; TST ADR-0014: immediate
actions).

Each is a frozen dataclass with a `kind`, applied at once through sim-core's `ActionRegistry`,
logged in PL-M1b's action log and posted through `POST /actions`. Every rule an action could
break raises a `SimError` and changes nothing. Nothing here draws. The dispatcher passes the
ledger balances in, since fronts, loans and the leader's account are paid from them.

- `buy_front`: a front of a type in a held plaza in one of its zones, paid from clean cash.
  With too little clean cash the shortfall comes from dirty cash through the type's bridge,
  at its fee plus `books.cash_purchase_premium_bp` and its leakage, outside any front's
  capacity (Reece's decision 1); what arrives beyond the price stays in clean cash.
- `sell_front`: its book value returns to clean cash (no gain or loss in v1).
- `set_laundering`: the dirty cash it should take a month, 0 up to its standard ceiling.
- `pay_leader`, `pay_back`: clean cash to and from the leader's account, inside the clean
  book (Reece's decision 5).
- `borrow`, `repay`: loans from financiers (`plaza.sim.financiers`).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Final, Literal

from simcore.actions import ActionRegistry
from simcore.kernel.errors import InvalidActionError
from simcore.kernel.ledger import Chart, LedgerBalances, LedgerEntry, account_balance
from simcore.kernel.log import LogItem
from simcore.state import CoreState

from plaza.sim.books import CLEAN, CLEAN_CASH, DIRTY_CASH
from plaza.sim.books_data import BP, FrontType
from plaza.sim.books_state import Books, Front
from plaza.sim.data_models import GameData
from plaza.sim.errors import BooksRuleError, FrontNotFoundError, PlazaNotFoundError
from plaza.sim.financiers import borrow, repay
from plaza.sim.fronts import (
    FRONT_DIM,
    FRONTS,
    LEADER_ACCOUNT,
    ceiling_cents,
    dirty_for_clean,
    entry,
    fee_bp,
    launder,
    plausible_cents,
)
from plaza.sim.legitimacy.state import Legitimacy
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.supply import log_item
from plaza.sim.territory_state import Territory


@dataclass(frozen=True, slots=True)
class BuyFront:
    front_type: str  # front_types.yaml key
    plaza_id: int
    kind: Literal["buy_front"] = "buy_front"


@dataclass(frozen=True, slots=True)
class SellFront:
    front_id: int
    kind: Literal["sell_front"] = "sell_front"


@dataclass(frozen=True, slots=True)
class SetLaundering:
    """The dirty cash the front should take a month (cents)."""

    front_id: int
    amount_cents: int
    kind: Literal["set_laundering"] = "set_laundering"


@dataclass(frozen=True, slots=True)
class PayLeader:
    amount_cents: int
    kind: Literal["pay_leader"] = "pay_leader"


@dataclass(frozen=True, slots=True)
class PayBack:
    amount_cents: int
    kind: Literal["pay_back"] = "pay_back"


@dataclass(frozen=True, slots=True)
class Borrow:
    financier_id: int
    amount_cents: int
    kind: Literal["borrow"] = "borrow"


@dataclass(frozen=True, slots=True)
class Repay:
    loan_id: int
    amount_cents: int
    kind: Literal["repay"] = "repay"


type BooksAction = BuyFront | SellFront | SetLaundering | PayLeader | PayBack | Borrow | Repay
type Outcome = tuple[CoreState, tuple[LedgerEntry, ...], tuple[LogItem, ...]]


@dataclass(frozen=True, slots=True)
class Money:
    """What a books action reads from the ledger, and the chart its transfers check."""

    balances: LedgerBalances
    chart: Chart

    def of(self, code: str) -> int:
        return account_balance(self.balances, PLAYER_ORG_ID, code)


type Handler = Callable[[CoreState, BooksAction, GameData, Money], Outcome]


def _front(books: Books, front_id: int) -> Front:
    front = books.front(front_id)
    if front is None:
        raise FrontNotFoundError(f"no front {front_id}")
    return front


def _type(data: GameData, key: str) -> FrontType:
    found = data.front_types.by_key(key)
    if found is None:
        raise InvalidActionError(f"no front type {key!r}")
    return found


def standard_ceiling_cents(ftype: FrontType) -> int:
    """The ceiling at standard revenue: what `set_laundering` may plan."""
    return ceiling_cents(ftype, plausible_cents(ftype, ftype.revenue_cents))


def buy_front(state: CoreState, action: BuyFront, data: GameData, money: Money) -> Outcome:
    ftype = _type(data, action.front_type)
    plaza = next((p for p in data.plazas.plazas if p.id == action.plaza_id), None)
    if plaza is None:
        raise PlazaNotFoundError(f"no plaza {action.plaza_id}")
    hold = state.sub(Territory).hold(plaza.id)
    if hold is None or hold.claim:
        raise BooksRuleError("a front can only open in a plaza you hold")
    if plaza.zone not in ftype.zones:
        raise BooksRuleError(f"a {ftype.name.lower()} front cannot open in {plaza.name}")
    turn = state.turn
    books = state.sub(Books)
    if any(f.type == ftype.key for f in books.fronts_at(plaza.id)):  # PL-M19 (Reece, question 3)
        raise BooksRuleError(f"{plaza.name} already has a {ftype.name.lower()} front")
    fid = books.next_front_id
    price = ftype.price_cents
    short = price - max(0, money.of(CLEAN_CASH))
    entries: list[LedgerEntry] = []
    dirty = 0
    if short > 0:
        fee = fee_bp(data, state, ftype) + data.balance.books.cash_purchase_premium_bp
        if fee >= BP:
            raise BooksRuleError("the purchase cannot be paid from dirty cash")
        dirty, sent = dirty_for_clean(short, fee, ftype.leakage_bp)
        if dirty > money.of(DIRTY_CASH):
            raise BooksRuleError("not enough clean or dirty cash to buy the front")
        t = launder(
            money.chart, turn, ftype, dirty, dirty - sent, "Front bought", f"buy-{turn}-{fid}", fid
        )
        entries += t.entries
    dims = ((FRONT_DIM, str(fid)),)
    entries.append(entry(turn, "Front bought", FRONTS, CLEAN_CASH, price, CLEAN, dims))
    front = Front(
        id=fid,
        type=ftype.key,
        plaza_id=plaza.id,
        opened_turn=turn,
        book_value_cents=price,
        dirty_paid_cents=dirty,  # PL-M5a: a mixed-cash purchase is a heat source
    )
    books = replace(books.put_front(front), next_front_id=fid + 1)
    item = log_item(turn, "front_bought", "front", fid, front=ftype.name, plaza=plaza.name)
    return state.with_sub(books), tuple(entries), (item,)


def sell_front(state: CoreState, action: SellFront, data: GameData, money: Money) -> Outcome:
    books = state.sub(Books)
    front = _front(books, action.front_id)
    if state.sub(Legitimacy).business(front.id) is not None:  # PL-M19
        raise BooksRuleError("a business in the lawful group must leave it before it is sold")
    entries: tuple[LedgerEntry, ...] = ()
    if front.book_value_cents > 0:
        dims = ((FRONT_DIM, str(front.id)),)
        entries = (
            entry(
                state.turn, "Front sold", CLEAN_CASH, FRONTS, front.book_value_cents, CLEAN, dims
            ),
        )
    item = log_item(state.turn, "front_sold", "front", front.id, front=front.id)
    return state.with_sub(books.drop_front(front.id)), entries, (item,)


def set_laundering(
    state: CoreState, action: SetLaundering, data: GameData, money: Money
) -> Outcome:
    books = state.sub(Books)
    front = _front(books, action.front_id)
    if action.amount_cents and state.sub(Legitimacy).business(front.id) is not None:  # PL-M19
        raise BooksRuleError("a business in the lawful group launders nothing")
    most = standard_ceiling_cents(_type(data, front.type))
    if not 0 <= action.amount_cents <= most:
        raise BooksRuleError(f"a front of this type takes 0 to {most} cents a month")
    changed = books.put_front(replace(front, planned_cents=action.amount_cents))
    return state.with_sub(changed), (), ()


def pay_leader(state: CoreState, action: PayLeader, data: GameData, money: Money) -> Outcome:
    amount = action.amount_cents
    if amount <= 0 or amount > money.of(CLEAN_CASH):
        raise BooksRuleError("pay the leader between one cent and the clean cash held")
    e = entry(state.turn, "Paid to the leader", LEADER_ACCOUNT, CLEAN_CASH, amount, CLEAN)
    return state, (e,), ()


def pay_back(state: CoreState, action: PayBack, data: GameData, money: Money) -> Outcome:
    amount = action.amount_cents
    if amount <= 0 or amount > money.of(LEADER_ACCOUNT):
        raise BooksRuleError("pay back between one cent and the leader's account")
    e = entry(state.turn, "Paid back by the leader", CLEAN_CASH, LEADER_ACCOUNT, amount, CLEAN)
    return state, (e,), ()


def borrow_action(state: CoreState, action: Borrow, data: GameData, money: Money) -> Outcome:
    out = borrow(data, state.sub(Books), state.turn, action.financier_id, action.amount_cents)
    return state.with_sub(out.books), out.entries, out.log


def repay_action(state: CoreState, action: Repay, data: GameData, money: Money) -> Outcome:
    out = repay(
        state.sub(Books), state.turn, action.loan_id, action.amount_cents, money.of(DIRTY_CASH)
    )
    return state.with_sub(out.books), out.entries, out.log


# --- the registry --------------------------------------------------------------------------

_KINDS: Final[tuple[tuple[str, type[BooksAction], Callable[..., Outcome]], ...]] = (
    ("buy_front", BuyFront, buy_front),
    ("sell_front", SellFront, sell_front),
    ("set_laundering", SetLaundering, set_laundering),
    ("pay_leader", PayLeader, pay_leader),
    ("pay_back", PayBack, pay_back),
    ("borrow", Borrow, borrow_action),
    ("repay", Repay, repay_action),
)


def _registry() -> ActionRegistry[Handler]:
    reg: ActionRegistry[Handler] = ActionRegistry()
    for kind, cls, fn in _KINDS:
        reg.register({kind: cls}, fn)
    return reg


REGISTRY: Final = _registry()
BOOKS_ACTION_TYPES: Final = tuple(cls for _, cls, _ in _KINDS)


def apply_action(state: CoreState, action: BooksAction, data: GameData, money: Money) -> Outcome:
    """Apply one action at once, or raise a `SimError` and change nothing."""
    return REGISTRY.handler(action)(state, action, data, money)

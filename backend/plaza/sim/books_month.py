"""The books' month (PL-M4; the `laundering` phase, slot `financing`; ADR PL-0003).

In order: financiers' instalments (`plaza.sim.financiers.loans_month`), so a loan is served
before the fronts take dirty cash; each front's lawful month and laundering
(`plaza.sim.fronts.fronts_month`); then theft of dirty cash held in quantity
(`plaza.sim.fronts.theft_month`). Each step starts from the dirty cash the last one left.
"""

from __future__ import annotations

from dataclasses import replace

from simcore.kernel.ledger import Chart, LedgerBalances, account_balance
from simcore.kernel.rng import RngFactory
from simcore.state import CoreState

from plaza.sim.books import DIRTY_CASH, DIRTY_LAUNDERED_OUT
from plaza.sim.books_state import Books
from plaza.sim.data_models import GameData
from plaza.sim.financiers import generate_financiers, loans_month
from plaza.sim.fronts import BooksMonth, background_front, fronts_month, theft_month
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.territory_state import Territory


def dirty_cash_of(balances: LedgerBalances) -> int:
    return account_balance(balances, PLAYER_ORG_ID, DIRTY_CASH)


def dirty_costs_of(balances: LedgerBalances, data: GameData) -> int:
    """Every dirty-book cost posted so far, the transfer to the clean book excepted (it is a
    movement between books, not a cost of running the organisation)."""
    return sum(
        account_balance(balances, PLAYER_ORG_ID, a.code)
        for a in data.accounts.accounts
        if a.book == "dirty" and a.type == "cost" and a.code != DIRTY_LAUNDERED_OUT
    )


def mark_costs(state: CoreState, costs: int) -> CoreState:
    """The month's dirty costs: what was posted since the last books phase (the months-of-cash
    KPI's denominator)."""
    books = state.sub(Books)
    return state.with_sub(
        replace(books, cost_mark_cents=costs, last_month_costs_cents=costs - books.cost_mark_cents)
    )


def books_month(
    state: CoreState,
    rng: RngFactory,
    data: GameData,
    chart: Chart,
    dirty_cash: int,
    dirty_costs: int,
) -> BooksMonth:
    state = mark_costs(ensure_books(state, rng, data), dirty_costs)
    loans = loans_month(state, data, dirty_cash)
    fronts = fronts_month(loans.state, rng, data, chart, loans.dirty_cash)
    theft = theft_month(fronts.state, rng, data, fronts.dirty_cash)
    return BooksMonth(
        theft.state,
        loans.entries + fronts.entries + theft.entries,
        loans.log + fronts.log + theft.log,
        theft.dirty_cash,
    )


def start_books(state: CoreState, rng: RngFactory, data: GameData) -> Books:
    """New game: the financiers (row 40, at the turn before the first month) and the front a
    background starts with in the home plaza, free (Reece's decision 4)."""
    fronts = background_front(state, data, state.sub(Territory).home_plaza_id)
    return Books(
        fronts=fronts,
        financiers=generate_financiers(rng, data),
        next_front_id=len(fronts) + 1,
    )


def ensure_books(state: CoreState, rng: RngFactory, data: GameData) -> CoreState:
    """A save brought forward by migration 0007 has no financiers: generate them as New game
    does (the same draws). Nothing changes once they exist."""
    books = state.sub(Books)
    if books.financiers:
        return state
    return state.with_sub(replace(books, financiers=generate_financiers(rng, data)))

"""Financiers (PL-M4; spec 10.4): generated lenders who advance dirty cash at a price and
remember defaults.

Financiers are generated at New game on row 40 `financier`, key (financier_id,), at the turn
before the first month (as PL-M3b's suppliers), so no existing draw moves. Nothing else here
draws: a missed instalment and a default follow from the dirty cash held.

**A loan** (`borrow`): up to the financier's limit less what is owed it; dirty cash in, a
liability (`D2100_financier_loans`). **Each month**, before the fronts take anything, every loan
not repaid is due its principal share plus the month's interest at the financier's rate. With the
dirty cash to cover it, it is paid (`D2100` and `D5250_financier_interest` against `D1000_cash`).
Otherwise the instalment is missed: the interest is added to the loan (`D5250` against `D2100`),
and the financier remembers. At `default_after_missed` missed in a row the loan **defaults**: it
stays owed and gains no more interest (PL-M20: it grew for ever), the financier's rate rises by
`rate_step_bp`, and it lends nothing for `memory_months`. A financier whose record of missed
instalments passes its hidden **patience** lends no more (Reece's decision 8); the player learns
that only from the record.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Final

import numpy as np
from simcore.kernel.ledger import LedgerEntry, LedgerLine
from simcore.kernel.log import LogItem
from simcore.kernel.rng import RngFactory
from simcore.state import CoreState

from plaza.sim.books import DIRTY, DIRTY_CASH
from plaza.sim.books_data import BP
from plaza.sim.books_state import NEVER, Books, Financier, Loan
from plaza.sim.data_models import GameData
from plaza.sim.errors import BooksRuleError, FinancierNotFoundError, LoanNotFoundError
from plaza.sim.fronts import BooksMonth
from plaza.sim.research.modifiers import player_factor_bp, scale
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.supply import log_item

LOANS: Final = "D2100_financier_loans"
INTEREST: Final = "D5250_financier_interest"
LOAN_DIM: Final = "loan"
LIMIT_STEP_CENTS: Final = 100_000  # tunable-exempt: limits are whole $1,000s


def _uniform_int(gen: np.random.Generator, lo: int, hi: int) -> int:
    return lo + int(gen.integers(0, hi - lo + 1))


def generate_financiers(rng: RngFactory, data: GameData) -> tuple[Financier, ...]:
    """Each financier draws its rate, limit, term, hidden patience and name on its own key,
    at the turn before the first month."""
    terms = data.balance.books.financiers
    gen_turn = -1  # the month before turn 0: the breakaway's contacts
    out: list[Financier] = []
    names: set[str] = set()
    for fid in range(1, terms.count + 1):
        gen = rng.stream(gen_turn, "financier", fid)
        rate = _uniform_int(gen, *terms.rate_bp)
        lo, hi = (v // LIMIT_STEP_CENTS for v in terms.limit_cents)
        limit = _uniform_int(gen, lo, hi) * LIMIT_STEP_CENTS
        term = _uniform_int(gen, *terms.term_months)
        patience = _uniform_int(gen, *terms.patience)
        first = terms.name_first[int(gen.integers(0, len(terms.name_first)))]
        second = terms.name_second[int(gen.integers(0, len(terms.name_second)))]
        name = f"{first} {second}"
        n = 2
        while name in names:
            name = f"{first} {second} {n}"
            n += 1
        names.add(name)
        out.append(Financier(fid, name, rate, limit, term, patience))
    return tuple(out)


def owed_to(books: Books, financier_id: int) -> int:
    return sum(
        ln.outstanding_cents
        for ln in books.loans
        if ln.financier_id == financier_id and ln.status != "repaid"
    )


def barred(data: GameData, financier: Financier, turn: int) -> bool:
    """A recent default bars new loans for `memory_months`."""
    last = financier.last_default_turn
    return last != NEVER and turn - last < data.balance.books.financiers.memory_months


def refuses(data: GameData, financier: Financier, turn: int) -> bool:
    """Whether it lends no more: a recent default, or a record past its hidden patience. The
    answer is shown; the patience is not."""
    return barred(data, financier, turn) or financier.missed > financier.patience


def _loan_entry(
    turn: int, memo: str, lines: tuple[tuple[str, int], ...], loan_id: int
) -> LedgerEntry:
    dims = ((LOAN_DIM, str(loan_id)),)
    return LedgerEntry(
        turn,
        PLAYER_ORG_ID,
        memo,
        tuple(LedgerLine(code, amount, dims=dims) for code, amount in lines if amount),
        book=DIRTY,
    )


@dataclass(frozen=True, slots=True)
class LoanOut:
    books: Books
    entries: tuple[LedgerEntry, ...]
    log: tuple[LogItem, ...]


def borrow(data: GameData, books: Books, turn: int, financier_id: int, amount: int) -> LoanOut:
    financier = books.financier(financier_id)
    if financier is None:
        raise FinancierNotFoundError(f"no financier {financier_id}")
    if amount <= 0:
        raise BooksRuleError("a loan must be positive")
    if refuses(data, financier, turn):
        raise BooksRuleError(f"{financier.name} will not lend to the organisation")
    room = financier.limit_cents - owed_to(books, financier_id)
    if amount > room:
        raise BooksRuleError(f"{financier.name} lends at most {room} cents more")
    loan = Loan(
        id=books.next_loan_id,
        financier_id=financier_id,
        opened_turn=turn,
        principal_cents=amount,
        outstanding_cents=amount,
        principal_share_cents=-(-amount // financier.term_months),
        months_left=financier.term_months,
    )
    books = replace(books.put_loan(loan), next_loan_id=loan.id + 1)
    books = books.put_financier(replace(financier, loans_made=financier.loans_made + 1))
    e = _loan_entry(turn, "Loan", ((DIRTY_CASH, amount), (LOANS, -amount)), loan.id)
    item = log_item(turn, "loan_taken", "loan", loan.id, financier=financier.name, amount=amount)
    return LoanOut(books, (e,), (item,))


def _settled(books: Books, loan: Loan) -> Books:
    """A loan paid off is repaid, and the financier remembers it."""
    if loan.outstanding_cents > 0:
        return books.put_loan(loan)
    financier = books.financier(loan.financier_id)
    assert financier is not None
    books = books.put_loan(replace(loan, status="repaid"))
    return books.put_financier(replace(financier, loans_repaid=financier.loans_repaid + 1))


def repay(books: Books, turn: int, loan_id: int, amount: int, dirty_cash: int) -> LoanOut:
    loan = books.loan(loan_id)
    if loan is None or loan.status == "repaid":
        raise LoanNotFoundError(f"no loan {loan_id} to repay")
    if amount <= 0 or amount > loan.outstanding_cents:
        raise BooksRuleError("repay between one cent and what is owed")
    if amount > dirty_cash:
        raise BooksRuleError("not enough dirty cash")
    e = _loan_entry(turn, "Loan repaid", ((LOANS, amount), (DIRTY_CASH, -amount)), loan.id)
    books = _settled(books, replace(loan, outstanding_cents=loan.outstanding_cents - amount))
    return LoanOut(books, (e,), ())


def rate_bp_of(state: CoreState, data: GameData, rate_bp: int) -> int:
    """A financier's monthly rate for the player: PL-M11's `financier.rate` factor on it."""
    return scale(rate_bp, player_factor_bp(state, data, "financier.rate"))


def instalment(loan: Loan, rate_bp: int) -> tuple[int, int]:
    """(principal, interest) due this month: the principal share (all of it in the last month
    or after the term) and a month's interest on what is outstanding, none once it has
    defaulted."""
    interest = 0 if loan.status == "defaulted" else loan.outstanding_cents * rate_bp // BP
    if loan.months_left <= 1:
        return loan.outstanding_cents, interest
    return min(loan.outstanding_cents, loan.principal_share_cents), interest


def loans_month(state: CoreState, data: GameData, dirty_cash: int) -> BooksMonth:
    """Every loan not repaid, in id order (module docstring)."""
    terms = data.balance.books.financiers
    books = state.sub(Books)
    turn = state.turn
    cash = dirty_cash
    entries: list[LedgerEntry] = []
    logs: list[LogItem] = []
    for loan in books.loans:
        if loan.status == "repaid":
            continue
        financier = books.financier(loan.financier_id)
        assert financier is not None
        principal, interest = instalment(loan, rate_bp_of(state, data, financier.rate_bp))
        due = principal + interest
        if due <= cash:
            lines = ((LOANS, principal), (INTEREST, interest), (DIRTY_CASH, -due))
            entries.append(_loan_entry(turn, "Instalment", lines, loan.id))
            cash -= due
            paid = replace(
                loan,
                outstanding_cents=loan.outstanding_cents - principal,
                months_left=max(0, loan.months_left - 1),
                missed_in_row=0,
                last_turn=turn,
                last_interest_cents=interest,
                last_principal_cents=principal,
                last_missed=False,
            )
            books = _settled(books, paid)
            continue
        if interest > 0:
            added = ((INTEREST, interest), (LOANS, -interest))
            entries.append(_loan_entry(turn, "Interest added", added, loan.id))
        missed = replace(
            loan,
            outstanding_cents=loan.outstanding_cents + interest,
            missed_in_row=loan.missed_in_row + 1,
            last_turn=turn,
            last_interest_cents=interest,
            last_principal_cents=0,
            last_missed=True,
        )
        remembered = replace(financier, missed=financier.missed + 1)
        logs.append(log_item(turn, "instalment_missed", "loan", loan.id, financier=financier.name))
        if loan.status == "open" and missed.missed_in_row >= terms.default_after_missed:
            missed = replace(missed, status="defaulted")
            remembered = replace(
                remembered,
                defaults=remembered.defaults + 1,
                last_default_turn=turn,
                rate_bp=remembered.rate_bp + terms.rate_step_bp,
            )
            logs.append(log_item(turn, "loan_defaulted", "loan", loan.id, financier=financier.name))
        books = books.put_loan(missed).put_financier(remembered)
    return BooksMonth(state.with_sub(books), tuple(entries), tuple(logs), cash)

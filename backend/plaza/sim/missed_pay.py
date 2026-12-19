"""Missed pay and its morale shock (PL-M4 sub-task 8; PL-M1b's follow-up; Reece's decision 3).

Payroll (PL-M1b) posts each month's whole pay bill as a cost. When dirty cash cannot cover it,
members are paid in id order while the cash covers each one's month; the rest is **owed**: the
unpaid amount moves from cash to a liability (`D2200_pay_owed`), so the cost stays whole and
the cash falls only by what was paid. Next month, pay owed is paid first (person id order,
while cash covers each one's whole debt). Each member owed pay at the month's end loses
`books.missed_pay_morale` morale points that month (a sim-core nudge), and the unpaid share
counts as underpayment in PL-M1b's informant-risk drift. Nothing here draws.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Final

from simcore.kernel.ledger import LedgerEntry, LedgerLine

from plaza.sim.books import DIRTY, DIRTY_CASH
from plaza.sim.books_state import Books, PayOwed

PAY_OWED: Final = "D2200_pay_owed"
PAY_WRITTEN_OFF: Final = "D4900_pay_written_off"  # PL-M10c: owed pay a departed member forfeits
MISSED_PAY: Final = "missed_pay"  # the nudge's reason


@dataclass(frozen=True, slots=True)
class Due:
    """A member's month of pay, as payroll posts it."""

    person_id: int
    region: str
    monthly_cents: int


@dataclass(frozen=True, slots=True)
class PayOut:
    books: Books
    entries: tuple[LedgerEntry, ...]
    unpaid: Mapping[int, int]  # person id -> this month's pay not paid
    cash: int  # dirty cash left


def _owed_entry(turn: int, entity_id: int, memo: str, lines: list[LedgerLine]) -> LedgerEntry:
    return LedgerEntry(turn, entity_id, memo, tuple(lines), book=DIRTY)


def settle_owed(
    books: Books, turn: int, entity_id: int, cash: int
) -> tuple[Books, tuple[LedgerEntry, ...], int]:
    """Pay owed first, in person id order, while cash covers each member's whole debt."""
    kept: list[PayOwed] = []
    paid = 0
    for owed in books.owed:
        if owed.owed_cents <= cash - paid:
            paid += owed.owed_cents
        else:
            kept.append(owed)
    if paid == 0:
        return books, (), cash
    e = _owed_entry(
        turn,
        entity_id,
        "Pay owed paid",
        [LedgerLine(PAY_OWED, paid), LedgerLine(DIRTY_CASH, -paid)],
    )
    return books.with_owed(tuple(kept)), (e,), cash - paid


def gate_payroll(books: Books, turn: int, entity_id: int, dues: Iterable[Due], cash: int) -> PayOut:
    """After payroll has posted the whole month: whoever the cash does not cover is owed
    (one entry, a line pair per region), in person id order."""
    unpaid: dict[int, int] = {}
    by_region: dict[str, int] = {}
    left = cash
    for due in sorted(dues, key=lambda d: d.person_id):
        if due.monthly_cents <= 0:
            continue
        if due.monthly_cents <= left:
            left -= due.monthly_cents
            continue
        unpaid[due.person_id] = due.monthly_cents
        by_region[due.region] = by_region.get(due.region, 0) + due.monthly_cents
    owed = {o.person_id: o for o in books.owed}
    for pid, amount in unpaid.items():
        before = owed.get(pid)
        owed[pid] = PayOwed(
            pid,
            amount + (0 if before is None else before.owed_cents),
            1 + (0 if before is None else before.months_owed),
        )
    entries: tuple[LedgerEntry, ...] = ()
    if by_region:
        lines: list[LedgerLine] = []
        for region, amount in sorted(by_region.items()):
            dims = (("region", region),)
            lines += [
                LedgerLine(DIRTY_CASH, amount, dims=dims),
                LedgerLine(PAY_OWED, -amount, dims=dims),
            ]
        entries = (_owed_entry(turn, entity_id, "Pay owed", lines),)
    return PayOut(books.with_owed(tuple(owed.values())), entries, unpaid, left)


@dataclass(frozen=True, slots=True)
class Departed:
    """PL-M10c: what the departure sweep did, for the report line."""

    books: Books
    entries: tuple[LedgerEntry, ...]
    cash: int
    paid: int  # members paid in full on leaving
    written_off: int  # members whose debt was written off


def settle_departed(
    books: Books, turn: int, entity_id: int, cash: int, staff: frozenset[int]
) -> Departed:
    """PL-M10c (PL-M4 follow-up b; ADR PL-0020): pay owed to a member who has left, for any
    reason, is settled from dirty cash if it covers the whole debt (person id order), and is
    otherwise written off: debit `D2200_pay_owed`, credit `D4900_pay_written_off`. Either way
    the row goes, so nobody who has left is owed. Run once a month, at the end of the people
    phase, after the month's departures."""
    kept: list[PayOwed] = []
    paid_cents = written_cents = paid = written = 0
    for owed in books.owed:
        if owed.person_id in staff:
            kept.append(owed)
        elif owed.owed_cents <= cash - paid_cents:
            paid_cents += owed.owed_cents
            paid += 1
        else:
            written_cents += owed.owed_cents
            written += 1
    entries: list[LedgerEntry] = []
    if paid_cents:
        entries.append(
            _owed_entry(
                turn,
                entity_id,
                "Pay owed settled on leaving",
                [LedgerLine(PAY_OWED, paid_cents), LedgerLine(DIRTY_CASH, -paid_cents)],
            )
        )
    if written_cents:
        entries.append(
            _owed_entry(
                turn,
                entity_id,
                "Pay owed written off on leaving",
                [LedgerLine(PAY_OWED, written_cents), LedgerLine(PAY_WRITTEN_OFF, -written_cents)],
            )
        )
    if not entries:
        return Departed(books, (), cash, 0, 0)
    return Departed(books.with_owed(tuple(kept)), tuple(entries), cash - paid_cents, paid, written)

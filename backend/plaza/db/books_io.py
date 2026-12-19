"""The books mapper (PL-M4, schema v7): Plaza's `Books` sub-state <-> its tables.

Rows are written only when they change (PL-M3b's rule, through `supply_io`'s sync), and a
state read back encodes exactly as the one written (SC-0003's mapper contract). The financier
rows carry the hidden patience: it is stored, never served (SC-0008).
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from sqlalchemy.orm import Session

from plaza.db.models import (
    Base,
    BooksMetaRow,
    CourtRecordRow,
    FinancierRow,
    FrontRow,
    LoanRow,
    PayOwedRow,
    UnpaidRow,
)
from plaza.db.supply_io import _load, _plain, _sync
from plaza.sim.books_state import Books, CourtRecord, Financier, Front, Loan, PayOwed, Unpaid

BOOKS_META_ID = 1  # tunable-exempt: the single books_meta row

type Row = dict[str, Any]


def meta_row(books: Books) -> Row:
    return {
        "id": BOOKS_META_ID,
        "next_front_id": books.next_front_id,
        "next_loan_id": books.next_loan_id,
        "last_theft_turn": books.last_theft_turn,
        "last_theft_chance_bp": books.last_theft_chance_bp,
        "last_theft_cents": books.last_theft_cents,
        "cost_mark_cents": books.cost_mark_cents,
        "last_month_costs_cents": books.last_month_costs_cents,
    }


def write_books(session: Session, books: Books) -> int:
    """Write the books sub-state, changed rows only. Returns the rows written."""
    tables: tuple[tuple[type[Base], Iterable[Row]], ...] = (
        (BooksMetaRow, (meta_row(books),)),
        (FrontRow, (_plain(f) for f in books.fronts)),
        (FinancierRow, (_plain(f) for f in books.financiers)),
        (LoanRow, (_plain(ln) for ln in books.loans)),
        (PayOwedRow, (_plain(o) for o in books.owed)),
        (CourtRecordRow, (_plain(r) for r in books.court_records)),
        (UnpaidRow, (_plain(u) for u in books.unpaid)),  # PL-M10c
    )
    return sum(_sync(session, model, rows) for model, rows in tables)


def load_books(session: Session) -> Books:
    meta = session.get(BooksMetaRow, BOOKS_META_ID)
    if meta is None:
        return Books()
    return Books(
        fronts=_load(session, FrontRow, "id", lambda r: Front(**r)),
        financiers=_load(session, FinancierRow, "id", lambda r: Financier(**r)),
        loans=_load(session, LoanRow, "id", lambda r: Loan(**r)),
        owed=_load(session, PayOwedRow, "person_id", lambda r: PayOwed(**r)),
        court_records=_load(session, CourtRecordRow, "id", lambda r: CourtRecord(**r)),
        next_front_id=meta.next_front_id,
        next_loan_id=meta.next_loan_id,
        last_theft_turn=meta.last_theft_turn,
        last_theft_chance_bp=meta.last_theft_chance_bp,
        last_theft_cents=meta.last_theft_cents,
        cost_mark_cents=meta.cost_mark_cents,
        last_month_costs_cents=meta.last_month_costs_cents,
        unpaid=_load(session, UnpaidRow, "kind,target", lambda r: Unpaid(**r)),  # PL-M10c
    )

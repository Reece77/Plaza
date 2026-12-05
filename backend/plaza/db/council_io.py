"""The council mapper (PL-M6, schema v9): Plaza's `Council` sub-state <-> its tables.

Rows are written only when they change (PL-M3b's rule, through `supply_io`'s sync), and a
state read back encodes exactly as the one written (SC-0003's mapper contract).
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import fields
from typing import Any, Final

from sqlalchemy.orm import Session

from plaza.db.models import (
    Base,
    CouncilChallengeRow,
    CouncilMetaRow,
    CouncilMotionRow,
    FormerHolderRow,
    HolderMonthRow,
    MotionSeatRow,
    PlazaHolderRow,
    SplinterRow,
    WorkPlazaRow,
)
from plaza.db.supply_io import _load, _plain, _sync
from plaza.sim.council_state import (
    Challenge,
    Council,
    CouncilMotion,
    FormerHolder,
    HolderMonth,
    MotionSeat,
    PlazaHolder,
    Splinter,
    WorkPlaza,
)

COUNCIL_META_ID: Final = 1  # tunable-exempt: the single council_meta row
META_FIELDS: Final = tuple(
    f.name for f in fields(Council) if not isinstance(f.default, tuple)
)  # the scalar fields; every tuple is a table of its own

type Row = dict[str, Any]


def meta_row(council: Council) -> Row:
    return {"id": COUNCIL_META_ID, **{k: getattr(council, k) for k in META_FIELDS}}


def tables(council: Council) -> tuple[tuple[type[Base], Iterable[Row]], ...]:
    return (
        (CouncilMetaRow, (meta_row(council),)),
        (PlazaHolderRow, (_plain(h) for h in council.holders)),
        (HolderMonthRow, (_plain(m) for m in council.months)),
        (CouncilMotionRow, (_plain(m) for m in council.motions)),
        (MotionSeatRow, (_plain(s) for s in council.motion_seats)),
        (CouncilChallengeRow, (_plain(c) for c in council.challenges)),
        (SplinterRow, (_plain(s) for s in council.splinters)),
        (WorkPlazaRow, (_plain(w) for w in council.work)),
        (FormerHolderRow, (_plain(f) for f in council.former)),
    )


def write_council(session: Session, council: Council) -> int:
    """Write the council sub-state, changed rows only. Returns the rows written."""
    return sum(_sync(session, model, rows) for model, rows in tables(council))


def load_council(session: Session) -> Council:
    meta = session.get(CouncilMetaRow, COUNCIL_META_ID)
    if meta is None:
        return Council()
    return Council(
        holders=_load(session, PlazaHolderRow, "plaza_id", lambda r: PlazaHolder(**r)),
        months=_load(session, HolderMonthRow, "person_id,turn", lambda r: HolderMonth(**r)),
        motions=_load(session, CouncilMotionRow, "id", lambda r: CouncilMotion(**r)),
        motion_seats=_load(
            session, MotionSeatRow, "motion_id,person_id", lambda r: MotionSeat(**r)
        ),
        challenges=_load(session, CouncilChallengeRow, "id", lambda r: Challenge(**r)),
        splinters=_load(session, SplinterRow, "id", lambda r: Splinter(**r)),
        work=_load(session, WorkPlazaRow, "person_id", lambda r: WorkPlaza(**r)),
        former=_load(session, FormerHolderRow, "person_id", lambda r: FormerHolder(**r)),
        **{k: getattr(meta, k) for k in META_FIELDS},
    )

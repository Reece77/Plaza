"""The rivals mapper (PL-M7a, schema v12): Plaza's `Rivals` sub-state <-> its tables.

Each rival is one row holding sim-core's canonical encoding of the record (SC-0003), so a
state read back encodes exactly as the one written; World news and History are plain rows.
Rows are written only when they change (PL-M3b's rule, through `supply_io`'s sync). A
rival's organisation row (the ledger's entity) is written before any entry names it.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from typing import Any, Final

from simcore.state.codec import decode, encode
from sqlalchemy import select
from sqlalchemy.orm import Session

from plaza.db.models import (
    Base,
    OrganisationRow,
    RivalHistoryRow,
    RivalNewsRow,
    RivalRow,
    RivalsMetaRow,
)
from plaza.db.supply_io import _load, _sync
from plaza.sim.rivals_state import HistoryRow, Rival, RivalMove, Rivals

RIVALS_META_ID: Final = 1  # tunable-exempt: the single rivals_meta row

type Row = dict[str, Any]


def meta_row(rivals: Rivals) -> Row:
    return {
        "id": RIVALS_META_ID,
        "generated": rivals.generated,
        "next_id": rivals.next_id,
        "next_splinter": rivals.next_splinter,
        "next_move_id": rivals.next_move_id,
        "next_motion_id": rivals.next_motion_id,
        "last_splinter_id": rivals.last_splinter_id,
    }


def rival_row(r: Rival) -> Row:
    return {
        "id": r.id,
        "status": r.status,
        "record_json": json.dumps(encode(r), sort_keys=True, separators=(",", ":")),
    }


def news_row(m: RivalMove) -> Row:
    return {
        "id": m.id,
        "turn": m.turn,
        "rival_id": m.rival_id,
        "action": m.action,
        "target_kind": m.target_kind,
        "target_id": m.target_id,
        "line": m.line,
    }


def history_row(h: HistoryRow) -> Row:
    return {
        "year": h.year,
        "org_id": h.org_id,
        "name": h.name,
        "plazas": h.plazas,
        "members_band": h.members_band,
        "products_json": json.dumps(list(h.products)),
        "wars": h.wars,
        "alliances": h.alliances,
    }


def tables(rivals: Rivals) -> tuple[tuple[type[Base], Iterable[Row]], ...]:
    return (
        (RivalsMetaRow, (meta_row(rivals),)),
        (RivalRow, (rival_row(r) for r in rivals.rivals)),
        (RivalNewsRow, (news_row(m) for m in rivals.news)),
        (RivalHistoryRow, (history_row(h) for h in rivals.history)),
    )


def write_rival_orgs(session: Session, rivals: Rivals) -> None:
    """Each rival's organisation row, once: the ledger's entries name it."""
    if not rivals.rivals:
        return
    have = set(session.scalars(select(OrganisationRow.id)))
    new = [r for r in rivals.rivals if r.id not in have]
    if new:
        session.add_all(
            OrganisationRow(
                id=r.id,
                name=r.name,
                leader_name=r.figures[0].name if r.figures else "",
                background=r.kind,
                is_player=False,
            )
            for r in new
        )
        session.flush()


def write_rivals(session: Session, rivals: Rivals) -> int:
    """Write the rivals sub-state, changed rows only. Returns the rows written."""
    write_rival_orgs(session, rivals)
    return sum(_sync(session, model, rows) for model, rows in tables(rivals))


def load_rivals(session: Session) -> Rivals:
    meta = session.get(RivalsMetaRow, RIVALS_META_ID)
    if meta is None:
        return Rivals()  # a save made before PL-M7a: generated at its next month
    rivals = _load(session, RivalRow, "id", lambda r: decode(Rival, json.loads(r["record_json"])))
    news = _load(
        session,
        RivalNewsRow,
        "id",
        lambda r: RivalMove(
            r["id"],
            r["turn"],
            r["rival_id"],
            r["action"],
            r["target_kind"],
            r["target_id"],
            r["line"],
        ),
    )
    history = _load(
        session,
        RivalHistoryRow,
        "year,org_id",
        lambda r: HistoryRow(
            org_id=r["org_id"],
            year=r["year"],
            name=r["name"],
            plazas=r["plazas"],
            members_band=r["members_band"],
            products=tuple(json.loads(r["products_json"])),
            wars=r["wars"],
            alliances=r["alliances"],
        ),
    )
    return Rivals(
        rivals=rivals,
        news=news,
        history=history,
        generated=meta.generated,
        next_id=meta.next_id,
        next_splinter=meta.next_splinter,
        next_move_id=meta.next_move_id,
        next_motion_id=meta.next_motion_id,
        last_splinter_id=meta.last_splinter_id,
    )

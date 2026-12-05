"""The heat mapper (PL-M5a, schema v10): Plaza's `Heat` sub-state <-> its tables.

Rows are written only when they change (PL-M3b's rule, through `supply_io`'s sync), and a
state read back encodes exactly as the one written (SC-0003's mapper contract). Every value
here is hidden (SC-0008): the tables are read only to rebuild the state.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from typing import Any, Final

from sqlalchemy.orm import Session

from plaza.db.models import Base, HeatMetaRow, HeatPartRow, HeatRecordRow
from plaza.db.supply_io import _load, _sync
from plaza.sim.heat_state import Heat, HeatPart, HeatRecord

HEAT_META_ID: Final = 1  # tunable-exempt: the single heat_meta row

type Row = dict[str, Any]


def meta_row(heat: Heat) -> Row:
    return {
        "id": HEAT_META_ID,
        "org_bp": heat.org_bp,
        "org_prev_bp": heat.org_prev_bp,
        "org_mean_bp": heat.org_mean_bp,
        "leader_mark_cents": heat.leader_mark_cents,
        "sitdowns_seen": heat.sitdowns_seen,
        "contested_seen_json": json.dumps(list(heat.contested_seen)),
        "last_turn": heat.last_turn,
        "started": heat.started,
    }


def record_row(r: HeatRecord) -> Row:
    return {
        "level": r.level,
        "target_id": r.target_id,
        "prev_bp": r.prev_bp,
        "mean_bp": r.mean_bp,
        "last_turn": r.last_turn,
    }


def part_rows(r: HeatRecord) -> list[Row]:
    return [
        {
            "level": r.level,
            "target_id": r.target_id,
            "source": p.source,
            "bp": p.bp,
            "added_bp": p.added_bp,
        }
        for p in r.parts
    ]


def tables(heat: Heat) -> tuple[tuple[type[Base], Iterable[Row]], ...]:
    return (
        (HeatMetaRow, (meta_row(heat),)),
        (HeatRecordRow, (record_row(r) for r in heat.records)),
        (HeatPartRow, (row for r in heat.records for row in part_rows(r))),
    )


def write_heat(session: Session, heat: Heat) -> int:
    """Write the heat sub-state, changed rows only. Returns the rows written."""
    return sum(_sync(session, model, rows) for model, rows in tables(heat))


def load_heat(session: Session) -> Heat:
    meta = session.get(HeatMetaRow, HEAT_META_ID)
    if meta is None:
        return Heat()
    parts: dict[tuple[str, int], list[HeatPart]] = {}
    for p in _load(session, HeatPartRow, "level,target_id,source", lambda r: r):
        parts.setdefault((p["level"], p["target_id"]), []).append(
            HeatPart(p["source"], bp=p["bp"], added_bp=p["added_bp"])
        )
    records = _load(
        session,
        HeatRecordRow,
        "level,target_id",
        lambda r: HeatRecord(
            level=r["level"],
            target_id=r["target_id"],
            parts=tuple(parts.get((r["level"], r["target_id"]), ())),
            prev_bp=r["prev_bp"],
            mean_bp=r["mean_bp"],
            last_turn=r["last_turn"],
        ),
    )
    return Heat(
        records=records,
        org_bp=meta.org_bp,
        org_prev_bp=meta.org_prev_bp,
        org_mean_bp=meta.org_mean_bp,
        leader_mark_cents=meta.leader_mark_cents,
        sitdowns_seen=meta.sitdowns_seen,
        contested_seen=tuple(json.loads(meta.contested_seen_json)),
        last_turn=meta.last_turn,
        started=meta.started,
    )

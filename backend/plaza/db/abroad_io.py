"""The abroad mapper (PL-M14b, schema v25): Plaza's `abroad` sub-state <-> its one row,
sim-core's canonical encoding (SC-0003), synced whole by `plaza.db.rows` when it changes. A save
made before PL-M14b has no row and reads as no export market open."""

from __future__ import annotations

import json
from typing import Any, Final

from simcore.state.codec import decode, encode
from sqlalchemy.orm import Session

from plaza.db.models import AbroadRow
from plaza.sim.abroad_state import Abroad

ABROAD_ID: Final = 1  # tunable-exempt: the single abroad row

type Row = dict[str, Any]


def abroad_row(a: Abroad) -> Row:
    return {
        "id": ABROAD_ID,
        "record_json": json.dumps(encode(a), sort_keys=True, separators=(",", ":")),
    }


def write_abroad(session: Session, a: Abroad) -> None:
    row = session.get(AbroadRow, ABROAD_ID)
    record = abroad_row(a)["record_json"]
    if row is None:
        session.add(AbroadRow(id=ABROAD_ID, record_json=record))
    elif row.record_json != record:
        row.record_json = record


def load_abroad(session: Session) -> Abroad:
    row = session.get(AbroadRow, ABROAD_ID)
    return Abroad() if row is None else decode(Abroad, json.loads(row.record_json))

"""The corridors mapper (PL-M14, schema v23): Plaza's `corridors` sub-state <-> its one row,
sim-core's canonical encoding (SC-0003), synced whole by `plaza.db.rows` when it changes. A save
made before PL-M14 has no row and reads as no region entered and no flow started."""

from __future__ import annotations

import json
from typing import Any, Final

from simcore.state.codec import decode, encode
from sqlalchemy.orm import Session

from plaza.db.models import CorridorsRow
from plaza.sim.corridors_state import Corridors

CORRIDORS_ID: Final = 1  # tunable-exempt: the single corridors row

type Row = dict[str, Any]


def corridors_row(a: Corridors) -> Row:
    return {
        "id": CORRIDORS_ID,
        "record_json": json.dumps(encode(a), sort_keys=True, separators=(",", ":")),
    }


def write_corridors(session: Session, a: Corridors) -> None:
    row = session.get(CorridorsRow, CORRIDORS_ID)
    record = corridors_row(a)["record_json"]
    if row is None:
        session.add(CorridorsRow(id=CORRIDORS_ID, record_json=record))
    elif row.record_json != record:
        row.record_json = record


def load_corridors(session: Session) -> Corridors:
    row = session.get(CorridorsRow, CORRIDORS_ID)
    return Corridors() if row is None else decode(Corridors, json.loads(row.record_json))

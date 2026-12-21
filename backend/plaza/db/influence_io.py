"""The influence mapper (PL-M16, schema v20): Plaza's `influence` sub-state <-> its one row,
sim-core's canonical encoding (SC-0003), synced whole by `plaza.db.rows` when it changes. A save
made before PL-M16 has no row and reads as no reach bought."""

from __future__ import annotations

import json
from typing import Any, Final

from simcore.state.codec import decode, encode
from sqlalchemy.orm import Session

from plaza.db.models import InfluenceRow
from plaza.sim.influence_state import Influence

INFLUENCE_ID: Final = 1  # tunable-exempt: the single influence row

type Row = dict[str, Any]


def influence_row(a: Influence) -> Row:
    return {
        "id": INFLUENCE_ID,
        "record_json": json.dumps(encode(a), sort_keys=True, separators=(",", ":")),
    }


def write_influence(session: Session, a: Influence) -> None:
    row = session.get(InfluenceRow, INFLUENCE_ID)
    record = influence_row(a)["record_json"]
    if row is None:
        session.add(InfluenceRow(id=INFLUENCE_ID, record_json=record))
    elif row.record_json != record:
        row.record_json = record


def load_influence(session: Session) -> Influence:
    row = session.get(InfluenceRow, INFLUENCE_ID)
    return Influence() if row is None else decode(Influence, json.loads(row.record_json))

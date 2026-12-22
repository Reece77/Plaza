"""The legitimacy mapper (PL-M19, schema v23): Plaza's `legitimacy` sub-state <-> its one row,
sim-core's canonical encoding (SC-0003), synced whole by `plaza.db.rows` when it changes. A save
made before PL-M19 has no row and reads as no group founded."""

from __future__ import annotations

import json
from typing import Any, Final

from simcore.state.codec import decode, encode
from sqlalchemy.orm import Session

from plaza.db.models import LegitimacyRow
from plaza.sim.legitimacy.state import Legitimacy

LEGITIMACY_ID: Final = 1  # tunable-exempt: the single legitimacy row

type Row = dict[str, Any]


def legitimacy_row(g: Legitimacy) -> Row:
    return {
        "id": LEGITIMACY_ID,
        "record_json": json.dumps(encode(g), sort_keys=True, separators=(",", ":")),
    }


def write_legitimacy(session: Session, g: Legitimacy) -> None:
    row = session.get(LegitimacyRow, LEGITIMACY_ID)
    record = legitimacy_row(g)["record_json"]
    if row is None:
        session.add(LegitimacyRow(id=LEGITIMACY_ID, record_json=record))
    elif row.record_json != record:
        row.record_json = record


def load_legitimacy(session: Session) -> Legitimacy:
    row = session.get(LegitimacyRow, LEGITIMACY_ID)
    return Legitimacy() if row is None else decode(Legitimacy, json.loads(row.record_json))

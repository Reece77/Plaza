"""The sit-downs mapper (PL-M15, schema v26): Plaza's `sitdowns` sub-state <-> its one row,
sim-core's canonical encoding (SC-0003), synced whole by `plaza.db.rows` when it changes. A save
made before PL-M15 has no row and reads as none held."""

from __future__ import annotations

import json
from typing import Any, Final

from simcore.state.codec import decode, encode
from sqlalchemy.orm import Session

from plaza.db.models import SitdownsRow
from plaza.sim.sitdowns.state import Sitdowns

SITDOWNS_ID: Final = 1  # tunable-exempt: the single sit-downs row

type Row = dict[str, Any]


def sitdowns_row(s: Sitdowns) -> Row:
    return {
        "id": SITDOWNS_ID,
        "record_json": json.dumps(encode(s), sort_keys=True, separators=(",", ":")),
    }


def write_sitdowns(session: Session, s: Sitdowns) -> None:
    row = session.get(SitdownsRow, SITDOWNS_ID)
    record = sitdowns_row(s)["record_json"]
    if row is None:
        session.add(SitdownsRow(id=SITDOWNS_ID, record_json=record))
    elif row.record_json != record:
        row.record_json = record


def load_sitdowns(session: Session) -> Sitdowns:
    row = session.get(SitdownsRow, SITDOWNS_ID)
    return Sitdowns() if row is None else decode(Sitdowns, json.loads(row.record_json))

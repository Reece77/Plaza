"""The research mapper (PL-M11, schema v22): Plaza's `research` sub-state <-> its one row,
sim-core's canonical encoding (SC-0003), synced whole by `plaza.db.rows` when it changes. A save
made before PL-M11 has no row and reads as nothing researched."""

from __future__ import annotations

import json
from typing import Any, Final

from simcore.state.codec import decode, encode
from sqlalchemy.orm import Session

from plaza.db.models import ResearchRow
from plaza.sim.research.state import Research

RESEARCH_ID: Final = 1  # tunable-exempt: the single research row

type Row = dict[str, Any]


def research_row(r: Research) -> Row:
    return {
        "id": RESEARCH_ID,
        "record_json": json.dumps(encode(r), sort_keys=True, separators=(",", ":")),
    }


def write_research(session: Session, r: Research) -> None:
    row = session.get(ResearchRow, RESEARCH_ID)
    record = research_row(r)["record_json"]
    if row is None:
        session.add(ResearchRow(id=RESEARCH_ID, record_json=record))
    elif row.record_json != record:
        row.record_json = record


def load_research(session: Session) -> Research:
    row = session.get(ResearchRow, RESEARCH_ID)
    return Research() if row is None else decode(Research, json.loads(row.record_json))

"""The leader-life mappers (PL-M18, schema v20): Plaza's `leader` and `family` sub-states <->
one row each, sim-core's canonical encoding (SC-0003), synced whole by `plaza.db.rows` when they
change. A save made before PL-M18 has no rows and reads as a leader with no recorded life yet and
no family (the default setting, `none`)."""

from __future__ import annotations

import json
from typing import Any, Final

from simcore.state.codec import decode, encode
from sqlalchemy.orm import Session

from plaza.db.models import FamilyRow, LeaderRow
from plaza.sim.family.state import Family
from plaza.sim.leader.state import Leader

LEADER_ID: Final = 1  # tunable-exempt: the single leader row
FAMILY_ID: Final = 1  # tunable-exempt: the single family row

type Row = dict[str, Any]


def _json(record: object) -> str:
    return json.dumps(encode(record), sort_keys=True, separators=(",", ":"))


def leader_row(leader: Leader) -> Row:
    return {"id": LEADER_ID, "record_json": _json(leader)}


def family_row(family: Family) -> Row:
    return {"id": FAMILY_ID, "record_json": _json(family)}


def write_leader(session: Session, leader: Leader, family: Family) -> None:
    text = _json(leader)
    row = session.get(LeaderRow, LEADER_ID)
    if row is None:
        session.add(LeaderRow(id=LEADER_ID, record_json=text))
    elif row.record_json != text:
        row.record_json = text
    text = _json(family)
    frow = session.get(FamilyRow, FAMILY_ID)
    if frow is None:
        session.add(FamilyRow(id=FAMILY_ID, record_json=text))
    elif frow.record_json != text:
        frow.record_json = text


def load_leader(session: Session) -> Leader:
    row = session.get(LeaderRow, LEADER_ID)
    return Leader() if row is None else decode(Leader, json.loads(row.record_json))


def load_family(session: Session) -> Family:
    row = session.get(FamilyRow, FAMILY_ID)
    return Family() if row is None else decode(Family, json.loads(row.record_json))

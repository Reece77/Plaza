"""The automation mapper (PL-M17, schema v18): Plaza's `automation` sub-state <-> its one row,
sim-core's canonical encoding (SC-0003), synced whole by `plaza.db.rows` when it changes. A save
made before PL-M17 has no row and reads as nothing automated."""

from __future__ import annotations

import json
from typing import Any, Final

from simcore.state.codec import decode, encode
from sqlalchemy.orm import Session

from plaza.db.models import AutomationRow
from plaza.sim.automation.state import Automation

AUTOMATION_ID: Final = 1  # tunable-exempt: the single automation row

type Row = dict[str, Any]


def automation_row(a: Automation) -> Row:
    return {
        "id": AUTOMATION_ID,
        "record_json": json.dumps(encode(a), sort_keys=True, separators=(",", ":")),
    }


def write_automation(session: Session, a: Automation) -> None:
    row = session.get(AutomationRow, AUTOMATION_ID)
    record = automation_row(a)["record_json"]
    if row is None:
        session.add(AutomationRow(id=AUTOMATION_ID, record_json=record))
    elif row.record_json != record:
        row.record_json = record


def load_automation(session: Session) -> Automation:
    row = session.get(AutomationRow, AUTOMATION_ID)
    return Automation() if row is None else decode(Automation, json.loads(row.record_json))

"""The territory mapper (PL-M3a, schema v5): Plaza's `Territory` sub-state <-> its tables.

Current state. `write_territory` replaces every row (a new save, and the reference for
PL-M3a.1's changed-row writes, `plaza.db.rows`; 24 plazas at most). A
state read back encodes exactly as the one written (SC-0003's mapper contract).
"""

from __future__ import annotations

from dataclasses import asdict, fields

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from plaza.db.models import PlazaAssignmentRow, PlazaHoldRow, TerritoryRow
from plaza.sim.territory_state import PlazaHold, Territory

TERRITORY_ID = 1  # tunable-exempt: the single territory row
_HOLD_FIELDS = tuple(f.name for f in fields(PlazaHold))


def write_territory(session: Session, terr: Territory) -> None:
    for table in (PlazaAssignmentRow, PlazaHoldRow, TerritoryRow):
        session.execute(delete(table))
    session.add(TerritoryRow(id=TERRITORY_ID, home_plaza_id=terr.home_plaza_id))
    session.add_all(PlazaHoldRow(**asdict(h)) for h in terr.holds)
    session.add_all(PlazaAssignmentRow(unit_id=u, plaza_id=p) for u, p in terr.assignments)


def load_territory(session: Session) -> Territory:
    row = session.get(TerritoryRow, TERRITORY_ID)
    if row is None:
        return Territory()
    holds = tuple(
        PlazaHold(**{name: getattr(r, name) for name in _HOLD_FIELDS})
        for r in session.scalars(select(PlazaHoldRow).order_by(PlazaHoldRow.plaza_id))
    )
    assignments = tuple(
        (r.unit_id, r.plaza_id)
        for r in session.scalars(select(PlazaAssignmentRow).order_by(PlazaAssignmentRow.unit_id))
    )
    return Territory(holds=holds, assignments=assignments, home_plaza_id=row.home_plaza_id)

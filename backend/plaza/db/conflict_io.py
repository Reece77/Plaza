"""The conflict mapper (PL-M7b, schema v13): Plaza's `Conflict` sub-state <-> its tables.

Each war is one row holding sim-core's canonical encoding of the record (SC-0003), as a
rival is; alliances are plain rows; betrayals, truces and pending truce offers are small
lists kept on the meta row. Rows are written only when they change (PL-M3b's rule, through
`supply_io`'s sync). A save made before PL-M7b has no meta row and reads as no wars.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from typing import Any, Final

from simcore.state.codec import decode, encode
from sqlalchemy.orm import Session

from plaza.db.models import AllianceRow, Base, ConflictMetaRow, WarRow
from plaza.db.supply_io import _load, _sync
from plaza.sim.conflict_state import Alliance, Betrayal, Conflict, PendingTruce, TruceRecord, War

CONFLICT_META_ID: Final = 1  # tunable-exempt: the single conflict_meta row

type Row = dict[str, Any]


def _json(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def meta_row(c: Conflict) -> Row:
    return {
        "id": CONFLICT_META_ID,
        "next_war_id": c.next_war_id,
        "next_alliance_id": c.next_alliance_id,
        "betrayals_json": _json([[b.betrayer, b.betrayed, b.turn] for b in c.betrayals]),
        "truces_json": _json([[t.a, t.b, t.until_turn] for t in c.truces]),
        "offers_json": _json([[o.war_id, o.turn] for o in c.offers]),
    }


def war_row(w: War) -> Row:
    return {"id": w.id, "status": w.status, "record_json": _json(encode(w))}


def alliance_row(a: Alliance) -> Row:
    return {"id": a.id, "a": a.a, "b": a.b, "since_turn": a.since_turn}


def tables(c: Conflict) -> tuple[tuple[type[Base], Iterable[Row]], ...]:
    return (
        (ConflictMetaRow, (meta_row(c),)),
        (WarRow, (war_row(w) for w in c.wars)),
        (AllianceRow, (alliance_row(a) for a in c.alliances)),
    )


def write_conflict(session: Session, conflict: Conflict) -> int:
    """Write the conflict sub-state, changed rows only. Returns the rows written."""
    return sum(_sync(session, model, rows) for model, rows in tables(conflict))


def load_conflict(session: Session) -> Conflict:
    meta = session.get(ConflictMetaRow, CONFLICT_META_ID)
    if meta is None:
        return Conflict()  # a save made before PL-M7b: no wars yet
    wars = _load(session, WarRow, "id", lambda r: decode(War, json.loads(r["record_json"])))
    alliances = _load(
        session, AllianceRow, "id", lambda r: Alliance(r["id"], r["a"], r["b"], r["since_turn"])
    )
    return Conflict(
        wars=wars,
        alliances=alliances,
        betrayals=tuple(Betrayal(*map(int, b)) for b in json.loads(meta.betrayals_json)),
        truces=tuple(TruceRecord(*map(int, t)) for t in json.loads(meta.truces_json)),
        offers=tuple(PendingTruce(*map(int, o)) for o in json.loads(meta.offers_json)),
        next_war_id=meta.next_war_id,
        next_alliance_id=meta.next_alliance_id,
    )

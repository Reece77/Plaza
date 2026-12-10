"""The imports mapper (PL-M7c, schema v14): Plaza's `Imports` sub-state <-> its tables.

Each producer, import in transit and resolved import is one row holding sim-core's canonical
encoding of the record (SC-0003), as a war is; the month's offers, money owed, import stock and
the month's totals are small lists on the meta row. Rows are written only when they change
(PL-M3b's rule, through `supply_io`'s sync). A save made before PL-M7c has no meta row and reads
as not started.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from dataclasses import asdict
from typing import Any, Final

from simcore.state.codec import decode, encode
from sqlalchemy.orm import Session

from plaza.db.models import (
    Base,
    ImportConsignmentRow,
    ImportResultRow,
    ImportsMetaRow,
    ProducerRow,
)
from plaza.db.supply_io import _load, _sync
from plaza.sim.imports_state import (
    ImportConsignment,
    ImportResult,
    Imports,
    ImportsMonth,
    ImportStock,
    Offer,
    Payable,
    Producer,
)

IMPORTS_META_ID: Final = 1  # tunable-exempt: the single imports_meta row

type Row = dict[str, Any]


def _json(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def meta_row(imp: Imports) -> Row:
    return {
        "id": IMPORTS_META_ID,
        "started": imp.started,
        "offers_json": _json([asdict(o) for o in imp.offers]),
        "payables_json": _json([asdict(p) for p in imp.payables]),
        "stock_json": _json([asdict(s) for s in imp.stock]),
        "month_json": _json(asdict(imp.month)),
    }


def producer_row(p: Producer) -> Row:
    return {"id": p.id, "record_json": _json(encode(p))}


def consignment_row(c: ImportConsignment) -> Row:
    return {"id": c.id, "record_json": _json(encode(c))}


def result_row(r: ImportResult) -> Row:
    return {"id": r.id, "record_json": _json(encode(r))}


def tables(imp: Imports) -> tuple[tuple[type[Base], Iterable[Row]], ...]:
    return (
        (ImportsMetaRow, (meta_row(imp),)),
        (ProducerRow, (producer_row(p) for p in imp.producers)),
        (ImportConsignmentRow, (consignment_row(c) for c in imp.in_transit)),
        (ImportResultRow, (result_row(r) for r in imp.results)),
    )


def write_imports(session: Session, imports: Imports) -> int:
    """Write the imports sub-state, changed rows only. Returns the rows written."""
    return sum(_sync(session, model, rows) for model, rows in tables(imports))


def load_imports(session: Session) -> Imports:
    meta = session.get(ImportsMetaRow, IMPORTS_META_ID)
    if meta is None:
        return Imports()  # a save made before PL-M7c: producers come in its first month

    def record[T](cls: type[T]) -> Any:
        return lambda r: decode(cls, json.loads(r["record_json"]))

    return Imports(
        producers=_load(session, ProducerRow, "id", record(Producer)),
        offers=tuple(Offer(**o) for o in json.loads(meta.offers_json)),
        in_transit=_load(session, ImportConsignmentRow, "id", record(ImportConsignment)),
        payables=tuple(Payable(**p) for p in json.loads(meta.payables_json)),
        stock=tuple(ImportStock(**s) for s in json.loads(meta.stock_json)),
        results=_load(session, ImportResultRow, "id", record(ImportResult)),
        month=ImportsMonth(**json.loads(meta.month_json)),
        started=bool(meta.started),
    )

"""The supply mapper (PL-M3b, schema v6): Plaza's `Supply` sub-state <-> its tables.

Rows are written only when they change (Reece, PL-M3b): each table's rows are read by key and
compared with the state's records; a changed row is updated, a new one inserted and a gone one
deleted, and an unchanged row is not touched. A quiet month therefore writes only the sites,
suppliers, stock and market months that moved. A state read back encodes exactly as the one
written (SC-0003's mapper contract).

The supplier rows carry the hidden reliability: it is stored, never served (SC-0008).
"""

from __future__ import annotations

import json
from collections.abc import Callable, Iterable, Mapping
from dataclasses import asdict, fields
from typing import Any, cast

from sqlalchemy import Table, delete, select, update
from sqlalchemy.orm import Session

from plaza.db.models import (
    Base,
    MarketMonthRow,
    SellCapRow,
    SiteRow,
    StockRow,
    SupplierRow,
    SupplyMetaRow,
)
from plaza.sim.supply_state import MarketMonth, Site, Stock, Supplier, Supply

SUPPLY_META_ID = 1  # tunable-exempt: the single supply_meta row

type Row = dict[str, Any]
type Key = tuple[Any, ...]


def _site_row(site: Site) -> Row:
    row = asdict(site)
    row["suppliers_json"] = json.dumps([list(p) for p in row.pop("suppliers")])
    return row


def _site_of(row: Row) -> Site:
    data = dict(row)
    data["suppliers"] = tuple((str(k), int(v)) for k, v in json.loads(data.pop("suppliers_json")))
    return Site(**data)


def _table(model: type[Base]) -> Table:
    return cast(Table, model.__table__)


def _columns(model: type[Base]) -> tuple[str, ...]:
    return tuple(c.name for c in _table(model).columns)


def _pk(model: type[Base]) -> tuple[str, ...]:
    return tuple(c.name for c in _table(model).primary_key.columns)


def _sync(session: Session, model: type[Base], rows: Iterable[Row]) -> int:
    """Make the table hold exactly `rows`, touching only rows that differ. Returns the number
    of rows inserted, updated or deleted."""
    cols, pk = _columns(model), _pk(model)
    table = _table(model)
    have: dict[Key, Row] = {}
    for found in session.execute(select(table)).mappings():
        have[tuple(found[k] for k in pk)] = {c: found[c] for c in cols}
    want = {tuple(r[k] for k in pk): r for r in rows}
    writes = 0
    gone = [k for k in have if k not in want]
    for key in gone:
        session.execute(
            delete(table).where(*(table.c[n] == v for n, v in zip(pk, key, strict=True)))
        )
        writes += 1
    for key, row in want.items():
        old = have.get(key)
        if old is None:
            session.execute(table.insert().values(**row))
            writes += 1
        elif old != row:
            changed = {c: row[c] for c in cols if old[c] != row[c]}
            session.execute(
                update(table)
                .where(*(table.c[n] == v for n, v in zip(pk, key, strict=True)))
                .values(**changed)
            )
            writes += 1
    return writes


def _plain(obj: object) -> Row:
    return {f.name: getattr(obj, f.name) for f in fields(obj)}  # type: ignore[arg-type]


def write_supply(session: Session, supply: Supply) -> int:
    """Write the supply sub-state, changed rows only. Returns the rows written."""
    tables: tuple[tuple[type[Base], Iterable[Row]], ...] = (
        (SupplyMetaRow, ({"id": SUPPLY_META_ID, "next_site_id": supply.next_site_id},)),
        (SiteRow, (_site_row(s) for s in supply.sites)),
        (SupplierRow, (_plain(s) for s in supply.suppliers)),
        (StockRow, (_plain(s) for s in supply.stock)),
        (MarketMonthRow, (_plain(m) for m in supply.markets)),
        (SellCapRow, ({"product": p, "lots": n} for p, n in supply.sell_caps)),
    )
    return sum(_sync(session, model, rows) for model, rows in tables)


def _load(
    session: Session, model: type[Base], order: str, make: Callable[[Row], Any]
) -> tuple[Any, ...]:
    table = _table(model)
    cols = _columns(model)
    rows = session.execute(select(table).order_by(*(table.c[k] for k in order.split(","))))
    return tuple(make({c: r[c] for c in cols}) for r in rows.mappings())


def load_supply(session: Session) -> Supply:
    meta = session.get(SupplyMetaRow, SUPPLY_META_ID)
    if meta is None:
        return Supply()
    caps: Mapping[str, int] = {
        r.product: r.lots for r in session.scalars(select(SellCapRow).order_by(SellCapRow.product))
    }
    return Supply(
        sites=_load(session, SiteRow, "id", _site_of),
        suppliers=_load(session, SupplierRow, "id", lambda r: Supplier(**r)),
        stock=_load(session, StockRow, "product", lambda r: Stock(**r)),
        markets=_load(session, MarketMonthRow, "market_id,product", lambda r: MarketMonth(**r)),
        sell_caps=tuple(sorted(caps.items())),
        next_site_id=meta.next_site_id,
    )

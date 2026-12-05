"""The logistics mapper (PL-M3c, schema v7): Plaza's `Logistics` sub-state <-> its tables.

`write_logistics` is the reference writer (changed rows only, as `supply_io.write_supply`);
the live path writes the same rows through the row sync (`plaza.db.rows`). A state read back
encodes exactly as the one written (SC-0003's mapper contract). A save with no
`logistics_meta` row (one made before schema v7) loads with no routes and `started` false.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from dataclasses import asdict, fields
from typing import Any

from sqlalchemy.orm import Session

from plaza.db.models import (
    Base,
    ConsignmentRow,
    LogisticsMetaRow,
    MarketStockRow,
    OpenRouteRow,
    ShipmentResultRow,
)
from plaza.db.supply_io import _load, _sync
from plaza.sim.logistics_state import (
    Consignment,
    Logistics,
    LogisticsMonth,
    MarketStock,
    OpenRoute,
    ShipmentResult,
)

LOGISTICS_META_ID = 1  # tunable-exempt: the single logistics_meta row

type Row = dict[str, Any]


def meta_row(logistics: Logistics) -> Row:
    m = logistics.month
    return {
        "id": LOGISTICS_META_ID,
        "next_shipment_id": logistics.next_shipment_id,
        "started": logistics.started,
        "ever_cash_home": logistics.ever_cash_home,
        "month_turn": m.turn,
        "lots_shipped": m.lots_shipped,
        "lots_lost": m.lots_lost,
        "named": m.named,
        "cash_home_cents": m.cash_home_cents,
        "cash_lost_cents": m.cash_lost_cents,
        "cost_cents": m.cost_cents,
        "stage": m.stage,
        "by_product_json": json.dumps([list(p) for p in m.by_product]),
    }


def route_row(route: OpenRoute) -> Row:
    row = asdict(route)
    row["loads_json"] = json.dumps([list(p) for p in row.pop("loads")])
    return row


def _route_of(row: Row) -> OpenRoute:
    data = dict(row)
    data["loads"] = tuple((str(p), int(n)) for p, n in json.loads(data.pop("loads_json")))
    return OpenRoute(**data)


def plain(obj: object) -> Row:
    return {f.name: getattr(obj, f.name) for f in fields(obj)}  # type: ignore[arg-type]


def write_logistics(session: Session, logistics: Logistics) -> int:
    """Write the logistics sub-state, changed rows only. Returns the rows written."""
    tables: tuple[tuple[type[Base], Iterable[Row]], ...] = (
        (LogisticsMetaRow, (meta_row(logistics),)),
        (OpenRouteRow, (route_row(r) for r in logistics.routes)),
        (ConsignmentRow, (plain(c) for c in logistics.in_transit)),
        (ShipmentResultRow, (plain(r) for r in logistics.results)),
        (MarketStockRow, (plain(s) for s in logistics.market_stock)),
    )
    return sum(_sync(session, model, rows) for model, rows in tables)


def load_logistics(session: Session) -> Logistics:
    meta = session.get(LogisticsMetaRow, LOGISTICS_META_ID)
    if meta is None:
        return Logistics()
    month = LogisticsMonth(
        turn=meta.month_turn,
        lots_shipped=meta.lots_shipped,
        lots_lost=meta.lots_lost,
        named=meta.named,
        cash_home_cents=meta.cash_home_cents,
        cash_lost_cents=meta.cash_lost_cents,
        cost_cents=meta.cost_cents,
        stage=meta.stage,
        by_product=tuple((str(p), int(n), int(c)) for p, n, c in json.loads(meta.by_product_json)),
    )
    return Logistics(
        routes=_load(session, OpenRouteRow, "route_id", _route_of),
        in_transit=_load(session, ConsignmentRow, "id", lambda r: Consignment(**r)),
        results=_load(session, ShipmentResultRow, "id", lambda r: ShipmentResult(**r)),
        market_stock=_load(
            session, MarketStockRow, "market_id,product", lambda r: MarketStock(**r)
        ),
        month=month,
        next_shipment_id=meta.next_shipment_id,
        started=meta.started,
        ever_cash_home=meta.ever_cash_home,
    )

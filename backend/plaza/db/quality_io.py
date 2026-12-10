"""The cut-and-quality mapper (PL-M7d, schema v16): Plaza's `MarketQuality` sub-state <-> its
tables.

Each brand, sale month and harm record is one row holding sim-core's canonical encoding of the
record (SC-0003); the cut levels, the agency's harm parts and their dated changes sit on the
meta row. Rows are written only when they change (PL-M3b's rule, through `supply_io`'s sync).
A save made before PL-M7d has no meta row and reads as every cut at none, no brand and no harm.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from typing import Any, Final

from simcore.state.codec import decode, encode
from sqlalchemy.orm import Session

from plaza.db.models import Base, QualityBrandRow, QualityHarmRow, QualityMetaRow, QualitySaleRow
from plaza.db.supply_io import _load, _sync
from plaza.sim.quality_state import Brand, CutChoice, Harm, LevelChange, MarketQuality, SaleMonth

QUALITY_META_ID: Final = 1  # tunable-exempt: the single quality_meta row

type Row = dict[str, Any]


def _json(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def meta_row(mq: MarketQuality) -> Row:
    record = {
        "cuts": [encode(c) for c in mq.cuts],
        "agency_parts": [[p, bp] for p, bp in mq.agency_parts],
        "level_changes": [encode(c) for c in mq.level_changes],
    }
    return {"id": QUALITY_META_ID, "started": mq.started, "record_json": _json(record)}


def brand_row(b: Brand) -> Row:
    return {
        "owner_id": b.owner_id,
        "market_id": b.market_id,
        "product": b.product,
        "record_json": _json(encode(b)),
    }


def sale_row(s: SaleMonth) -> Row:
    return {"market_id": s.market_id, "product": s.product, "record_json": _json(encode(s))}


def harm_row(h: Harm) -> Row:
    return {"market_id": h.market_id, "record_json": _json(encode(h))}


def tables(mq: MarketQuality) -> tuple[tuple[type[Base], Iterable[Row]], ...]:
    return (
        (QualityMetaRow, (meta_row(mq),)),
        (QualityBrandRow, (brand_row(b) for b in mq.brands)),
        (QualitySaleRow, (sale_row(s) for s in mq.sales)),
        (QualityHarmRow, (harm_row(h) for h in mq.harm)),
    )


def write_quality(session: Session, mq: MarketQuality) -> int:
    """Write the market-quality sub-state, changed rows only. Returns the rows written."""
    return sum(_sync(session, model, rows) for model, rows in tables(mq))


def load_quality(session: Session) -> MarketQuality:
    meta = session.get(QualityMetaRow, QUALITY_META_ID)
    if meta is None:
        return MarketQuality()  # a save made before PL-M7d
    record = json.loads(meta.record_json)
    return MarketQuality(
        cuts=tuple(decode(CutChoice, c) for c in record["cuts"]),
        brands=_load(
            session,
            QualityBrandRow,
            "owner_id,market_id,product",
            lambda r: decode(Brand, json.loads(r["record_json"])),
        ),
        sales=_load(
            session,
            QualitySaleRow,
            "market_id,product",
            lambda r: decode(SaleMonth, json.loads(r["record_json"])),
        ),
        harm=_load(
            session,
            QualityHarmRow,
            "market_id",
            lambda r: decode(Harm, json.loads(r["record_json"])),
        ),
        agency_parts=tuple((str(p), int(bp)) for p, bp in record["agency_parts"]),
        level_changes=tuple(decode(LevelChange, c) for c in record["level_changes"]),
        started=bool(meta.started),
    )

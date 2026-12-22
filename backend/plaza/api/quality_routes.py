"""The cut-and-quality API (PL-M7d sub-task 10): each market's harm band and each product's cut
level and reputation band, with trends; Explain on a reputation and on a market's harm; and
the inbox lines PL-M7d writes. The cut itself is set through `POST /actions` (`set_cut`).

Responses are built only from `plaza.sim.quality_views` (SC-0008): bands, trends, tiers,
whole-point percentages and shares in 5% steps. No response carries a true reputation or harm
value, nor anything of a rival's cut.
"""

from __future__ import annotations

from typing import Any, Final, Literal

from fastapi import APIRouter
from pydantic import BaseModel

from plaza import loader
from plaza.config import get_settings
from plaza.db import saves
from plaza.sim.heat_views import HeatShare
from plaza.sim.quality_data import CUT_LEVELS
from plaza.sim.quality_views import (
    HarmExplain,
    QualityLine,
    ReputationExplain,
    explain_harm,
    explain_reputation,
    harm_view,
    reputation_view,
)
from plaza.sim.supply import demand_series, unlocked, ym

TEMPLATES: Final[dict[str, str]] = {
    "cut_set": "{product} is now sold at a {level} cut.",
    "reputation_band": "Our reputation for {product} is now {band}.",
    "harm_band": "Harm in {market} is now {band}.",
    "agency_harm_level": (
        "The agency {direction} its attention on {product} after harm in the market."
    ),
}

type Trend = Literal["rising", "steady", "falling"]


class ReputationOut(BaseModel):
    product: str
    product_name: str
    traded: bool
    cut_level: str
    band: str
    month: Trend
    year: Trend


class MarketQualityOut(BaseModel):
    market: str
    market_name: str
    harm_band: str
    harm_month: Trend
    harm_year: Trend
    harm_active: bool
    cut_levels: list[str]
    products: list[ReputationOut]


class QualityLineOut(BaseModel):
    label: str
    value: int
    unit: Literal["lots", "pct", "points", "tier", "band"]
    text: str


class ShareOut(BaseModel):
    key: str
    label: str
    pct: int


class ReputationExplainOut(BaseModel):
    subject: str
    band: str
    month: Trend
    year: Trend
    lines: list[QualityLineOut]


class HarmExplainOut(BaseModel):
    subject: str
    band: str
    month: Trend
    year: Trend
    sources: list[ShareOut]
    month_sources: list[ShareOut]
    outcomes: list[QualityLineOut]


def _line(x: QualityLine) -> QualityLineOut:
    return QualityLineOut(label=x.label, value=x.value, unit=x.unit, text=x.text)


def _share(s: HeatShare) -> ShareOut:
    return ShareOut(key=s.key, label=s.label, pct=s.pct)


def reputation_explain_out(e: ReputationExplain) -> ReputationExplainOut:
    return ReputationExplainOut(
        subject=e.subject,
        band=e.band,
        month=e.month,
        year=e.year,
        lines=[_line(x) for x in e.lines],
    )


def harm_explain_out(e: HarmExplain) -> HarmExplainOut:
    return HarmExplainOut(
        subject=e.subject,
        band=e.band,
        month=e.month,
        year=e.year,
        sources=[_share(s) for s in e.sources],
        month_sources=[_share(s) for s in e.month_sources],
        outcomes=[_line(x) for x in e.outcomes],
    )


def register(errors: dict[int | str, dict[str, Any]]) -> APIRouter:
    router = APIRouter()

    def _read(slug: str) -> Any:
        path = saves.open_save(get_settings().resolved_save_dir(), slug)
        state, _ = saves.read_state(path)
        return state, loader.data_for(state)

    @router.get(
        "/api/saves/{slug}/market-quality",
        response_model=list[MarketQualityOut],
        responses=errors,
        operation_id="getMarketQuality",
    )
    def get_market_quality(slug: str) -> list[MarketQualityOut]:
        """Each market's harm band and trend, and each product's cut level and reputation band
        and trend there."""
        state, data = _read(slug)
        now = ym(state)
        out = []
        for market in sorted(data.markets.markets, key=lambda m: m.id):
            h = harm_view(state, data, market.key)
            products = []
            for product in sorted(data.products.products, key=lambda p: p.id):
                if demand_series(market, product.key) is None:
                    continue
                r = reputation_view(state, data, market.key, product.key)
                products.append(
                    ReputationOut(
                        product=product.key,
                        product_name=product.name,
                        traded=unlocked(product, now),
                        cut_level=r.cut_level,
                        band=r.band,
                        month=r.month,
                        year=r.year,
                    )
                )
            out.append(
                MarketQualityOut(
                    market=market.key,
                    market_name=market.name,
                    harm_band=h.band,
                    harm_month=h.month,
                    harm_year=h.year,
                    harm_active=h.active,
                    cut_levels=list(CUT_LEVELS),
                    products=products,
                )
            )
        return out

    @router.get(
        "/api/saves/{slug}/markets/{market}/products/{product}/explain/reputation",
        response_model=ReputationExplainOut,
        responses=errors,
        operation_id="explainReputation",
    )
    def get_explain_reputation(slug: str, market: str, product: str) -> ReputationExplainOut:
        """Explain a product's reputation in a market: band, trend, the quality sold as a tier
        and the price and demand factors it sets."""
        state, data = _read(slug)
        return reputation_explain_out(explain_reputation(state, data, market, product))

    @router.get(
        "/api/saves/{slug}/markets/{market}/explain/harm",
        response_model=HarmExplainOut,
        responses=errors,
        operation_id="explainHarm",
    )
    def get_explain_harm(slug: str, market: str) -> HarmExplainOut:
        """Explain a market's harm index: band, trend, the shares of its sources and its
        outcomes."""
        state, data = _read(slug)
        return harm_explain_out(explain_harm(state, data, market))

    return router

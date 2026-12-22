"""PL-M14b's markets beyond the US Southwest (ADR PL-0015): `data/export_markets.yaml`, and
the `abroad` balance section.

An export market is a `Market` with its region, a price level, its own quality preferences and
the share of demand its region's holders meet. `demand_like` copies another market's demand
indexes at a scale (the two US markets, which have no series of their own), so the series are
written once. `GameData.markets` lists only the markets a save has open; `GameData.all_markets`
lists every one.
"""

from __future__ import annotations

from typing import Final, Self

from pydantic import Field, model_validator

from plaza.sim.world_data import DemandSeries, Market, Markets, Source, _Strict

HOME_MARKET: Final = 1  # tunable-exempt: the US Southwest, v1's only market
BP: Final = 10_000  # tunable-exempt: basis points of a whole


class ExportMarket(_Strict):
    id: int = Field(gt=HOME_MARKET)
    key: str
    name: str
    region: str  # the market region (corridors.yaml) it is met in
    plazas: tuple[str, ...] = Field(min_length=1)
    national_share_bp: int = Field(gt=0, le=BP)
    supplied_bp: int = Field(ge=0, le=BP)
    demand_like: str | None = None
    demand_scale_bp: int = Field(default=BP, gt=0)
    price_bp: dict[str, int]
    quality_preference_bp: dict[str, int]
    demand: tuple[DemandSeries, ...] = ()

    @model_validator(mode="after")
    def _one_demand(self) -> Self:
        if (self.demand_like is None) == (not self.demand):
            raise ValueError(f"export market {self.key}: give `demand` or `demand_like`, not both")
        return self

    def market(self, home: Markets) -> Market:
        series = self.demand
        if self.demand_like is not None:
            like = home.market(self.demand_like)
            if like is None:
                raise ValueError(f"export market {self.key}: unknown market {self.demand_like!r}")
            series = tuple(
                s.model_copy(update={"base_lots": s.base_lots * self.demand_scale_bp // BP})
                for s in like.demand
            )
        return Market(
            id=self.id,
            key=self.key,
            name=self.name,
            zone="consumer_market",
            plazas=self.plazas,
            national_share_bp=self.national_share_bp,
            demand=series,
            price_bp=self.price_bp,
            quality_preference_bp=self.quality_preference_bp,
            supplied_bp=self.supplied_bp,
        )


class ExportMarkets(_Strict):
    markets: tuple[ExportMarket, ...]
    sources: tuple[Source, ...]

    def region_key(self, market_id: int) -> str | None:
        return next((m.region for m in self.markets if m.id == market_id), None)


class PriceWalk(_Strict):
    """PL-M13's follow-up 1: each market's price for a product after the known history."""

    from_year: int
    noise_bp: int = Field(ge=0)
    pull_bp: int = Field(ge=0, le=BP)
    range_bp: tuple[int, int]


class AbroadBalance(_Strict):
    price_walk: PriceWalk
    cash_capacity_bp: int = Field(gt=0)  # a cash route's capacity from an export market

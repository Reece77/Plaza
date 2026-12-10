"""Views and Explain for cut and quality (PL-M7d sub-task 8; spec 17; SC-0008).

The player sees a reputation and a harm index as a band and a trend only; reputation's price
and demand factors appear as whole-point percentages (they are the player's own prices,
brief question 11); harm's sources appear as shares in 5% steps, and its outcomes as bands
and 5-point steps. No view carries a true reputation, harm or rival value. Pure functions
over the same numbers the phases use.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, Literal

from simcore.kernel.hidden import view
from simcore.state import CoreState

from plaza.sim.data_models import GameData
from plaza.sim.errors import SupplyRuleError
from plaza.sim.heat_views import HeatShare, shares
from plaza.sim.quality import (
    BAND_NAMES_HARM,
    BAND_NAMES_REP,
    band_of,
    brand_value,
    demand_factor_bp,
    heavy_lots,
    price_factor_bp,
    terms_of,
)
from plaza.sim.quality_data import BP, CUT_LEVELS
from plaza.sim.quality_state import (
    ORG_SOURCE,
    PLAYER,
    RIVALS_SOURCE,
    Brand,
    Harm,
    MarketQuality,
)

STEADY_BP: Final = 100  # tunable-exempt: a change within 1 point reads steady (as heat's)
POINT_BP: Final = 100  # tunable-exempt: basis points in one point of 0-100
LEVEL_STEP: Final = 500  # tunable-exempt: the agency's level shown in 5-point steps (PL-M7c)
HARM_LABELS: Final = {
    ORG_SOURCE: "The organisation's heavy cuts",
    RIVALS_SOURCE: "Rivals' heavy cuts",
}

type Trend = Literal["rising", "steady", "falling"]


def _trend(now: int, before: int) -> Trend:
    if now > before + STEADY_BP:
        return "rising"
    if now < before - STEADY_BP:
        return "falling"
    return "steady"


def _pct(factor_bp: int) -> int:
    """A factor as a whole-point percentage change (10,500 -> +5)."""
    return round((factor_bp - BP) * 100 / BP)


def _market(data: GameData, key: str) -> int:
    market = data.markets.market(key)
    if market is None:
        raise SupplyRuleError(f"no market {key!r}")
    return market.id


# --- the Markets screen's rows -------------------------------------------------------------


@view(source=Brand)
@dataclass(frozen=True, slots=True)
class ReputationView:
    market: str
    product: str
    cut_level: str
    band: str
    month: Trend
    year: Trend


@view(source=Harm)
@dataclass(frozen=True, slots=True)
class HarmView:
    market: str
    band: str
    month: Trend
    year: Trend
    active: bool  # harm can rise (the month is at or after harm.from_ym)


def reputation_view(
    state: CoreState, data: GameData, market_key: str, product: str
) -> ReputationView:
    t = terms_of(data).reputation
    mid = _market(data, market_key)
    b = state.sub(MarketQuality).brand(PLAYER, mid, product)
    now = brand_value(state, data, PLAYER, mid, product)
    prev = now if b is None else b.prev_bp
    mean = now if b is None else b.mean_bp
    return ReputationView(
        market=market_key,
        product=product,
        cut_level=state.sub(MarketQuality).cut_of(mid, product),
        band=BAND_NAMES_REP[band_of(t.bands, now)],
        month=_trend(now, prev),
        year=_trend(now, mean),
    )


def harm_view(state: CoreState, data: GameData, market_key: str) -> HarmView:
    from simcore.kernel.calendar import turn_to_ym

    t = terms_of(data).harm
    mid = _market(data, market_key)
    h = state.sub(MarketQuality).harm_of(mid)
    now = h.value()
    return HarmView(
        market=market_key,
        band=BAND_NAMES_HARM[band_of(t.bands, now)],
        month=_trend(now, h.prev_bp),
        year=_trend(now, h.mean_bp),
        active=turn_to_ym(state.turn, state.meta.start_ym) >= tuple(t.from_ym),
    )


# --- Explain --------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class QualityLine:
    label: str
    value: int
    unit: Literal["lots", "pct", "points", "tier", "band"]
    text: str = ""  # a band or tier name where the unit is band or tier


@dataclass(frozen=True, slots=True)
class ReputationExplain:
    subject: str
    band: str
    month: Trend
    year: Trend
    lines: tuple[QualityLine, ...]


@dataclass(frozen=True, slots=True)
class HarmExplain:
    subject: str
    band: str
    month: Trend
    year: Trend
    sources: tuple[HeatShare, ...]  # the index's parts, in 5% steps
    month_sources: tuple[HeatShare, ...]  # this month's rise, in 5% steps
    outcomes: tuple[QualityLine, ...]


def explain_reputation(
    state: CoreState, data: GameData, market_key: str, product_key: str
) -> ReputationExplain:
    """The reputation's band and trend, the quality sold last month as a tier against it,
    and the price and demand factors it sets now, as whole-point percentages."""
    product = data.products.product(product_key)
    if product is None:
        raise SupplyRuleError(f"no product {product_key!r}")
    v = reputation_view(state, data, market_key, product_key)
    mid = _market(data, market_key)
    value = brand_value(state, data, PLAYER, mid, product_key)
    sale = state.sub(MarketQuality).sale(mid, product_key)
    tiers = data.balance.supply
    lines = [QualityLine("Cut level", 0, "band", v.cut_level)]
    if sale is not None and sale.sold_lots > 0:
        lines += [
            QualityLine("Lots sold last month", sale.sold_lots, "lots"),
            QualityLine(
                "Quality delivered (tier)", 0, "tier", tiers.tier_of(sale.quality_in_bp).label
            ),
            QualityLine(
                "Quality sold (tier)", 0, "tier", tiers.tier_of(sale.quality_sold_bp).label
            ),
        ]
    else:
        lines.append(QualityLine("No sales last month: the reputation held", 0, "lots"))
    lines += [
        QualityLine("Reputation", 0, "band", v.band),
        QualityLine("Price from reputation", _pct(price_factor_bp(data, value)), "pct"),
        QualityLine("Share of demand from reputation", _pct(demand_factor_bp(data, value)), "pct"),
        QualityLine(
            "Moves toward the quality sold each month with sales",
            round(terms_of(data).reputation.drift_bp * 100 / BP),
            "pct",
        ),
    ]
    market = data.markets.market(market_key)
    assert market is not None
    return ReputationExplain(
        f"{product.name} in {market.name}", v.band, v.month, v.year, tuple(lines)
    )


def explain_harm(state: CoreState, data: GameData, market_key: str) -> HarmExplain:
    """Harm's band and trend; the shares of the organisation's and rivals' heavy cuts in the
    index and in this month's rise (5% steps); and its outcomes: the press it adds a month as
    a band, the site heat it adds a month on the organisation's sites as a band, and the
    agency's level from harm for each opioid in 5-point steps."""
    t = terms_of(data)
    mid = _market(data, market_key)
    market = data.markets.market(market_key)
    assert market is not None
    v = harm_view(state, data, market_key)
    mq = state.sub(MarketQuality)
    h = mq.harm_of(mid)
    value = h.value()
    sources = shares([(p.source, p.bp) for p in h.parts], HARM_LABELS)
    month_sources = shares([(p.source, p.added_bp) for p in h.parts], HARM_LABELS)
    press = t.harm.press_bp * value // BP
    org = total = 0
    for sale in mq.sales:
        if sale.market_id == mid and sale.turn == state.turn - 1:
            o, r = heavy_lots(data, sale)
            org, total = org + o, total + o + r
    site = t.harm.site_heat_bp * value // BP * org // total if total else 0
    heat_bands = data.balance.heat.bands
    outcomes = [
        QualityLine("Press attention added a month", 0, "band", _small_band(press, heat_bands)),
        QualityLine(
            "Heat on the organisation's sites a month", 0, "band", _small_band(site, heat_bands)
        ),
    ]
    for product in sorted(data.products.products, key=lambda p: p.id):
        if product.opioid:
            part = mq.agency_part(product.key)
            outcomes.append(
                QualityLine(
                    f"The agency's level for {product.name} from harm",
                    LEVEL_STEP * ((part + LEVEL_STEP // 2) // LEVEL_STEP) // POINT_BP,
                    "points",
                )
            )
    return HarmExplain(
        f"Harm in {market.name}", v.band, v.month, v.year, sources, month_sources, tuple(outcomes)
    )


def _small_band(points_bp: int, bands: tuple[int, ...] | list[int]) -> str:
    """A month's addition named by size: none, or small, moderate or large against heat's
    first band (a month's addition is a fraction of a band)."""
    if points_bp <= 0:
        return "none"
    first = bands[0]
    if points_bp * 20 < first:  # tunable-exempt: under a twentieth of a band
        return "small"
    if points_bp * 5 < first:  # tunable-exempt: under a fifth of a band
        return "moderate"
    return "large"


def cut_levels() -> tuple[str, ...]:
    return CUT_LEVELS

"""Cut and quality (PL-M7d; spec 6.2, 6.3, 12.1, 13.2, 14; ADR PL-0008).

A **cut level** per product and market, chosen by the player (rivals take theirs from their
personality), is a number with outcomes: from the lots delivered to a market it sells
`lots_bp` more, and the lots sold carry `quality_drop_bp` less quality, so a lower tier and a
lower price through PL-M3b's price formula, unchanged. Nothing here names or implies what goes
into a cut, or how one is made.

A **brand reputation** per organisation, product and market (0-10,000) moves slowly toward
the quality sold in each month with sales. It sets two factors: one on the price, one on the
weight of the seller's offer in PL-M7a's share of demand (at neutral both are 1.0, and the
sale is exactly PL-M3b's and PL-M7a's).

A **market harm index** (0-10,000) rises from heavy cuts of the products flagged `opioid`,
from `harm.from_ym`, by the share of the month's opioid demand those lots took, and decays.
It is an index and nothing more: the heat phase turns it into press attention and site heat
through PL-M5a's `add_heat` effects, and each December it sets the harm part of the agency's
level for each opioid. Nothing draws.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Final

from simcore.interfaces import KpiValue
from simcore.kernel.calendar import turn_to_ym
from simcore.kernel.log import LogItem
from simcore.state import CoreState
from simcore.turn import TurnContext

from plaza.sim.abroad import BACKGROUND, kpi_suffix
from plaza.sim.agency_state import AgencyState
from plaza.sim.data_models import GameData
from plaza.sim.quality_data import BP, CUT_LEVELS, HEAVY, NO_CUT, CutLevel, CutTerms, QualityBalance
from plaza.sim.quality_state import (
    ORG_SOURCE,
    PLAYER,
    RIVALS_SOURCE,
    Brand,
    Harm,
    HarmPart,
    LevelChange,
    MarketQuality,
    RivalSale,
    SaleMonth,
)
from plaza.sim.rivals_market import share_demand
from plaza.sim.rivals_state import Rivals
from plaza.sim.supply_state import Supply
from plaza.sim.world_data import Market, Product

DECEMBER: Final = 12  # tunable-exempt: the agency's level is set in December
TREND_MONTHS: Final = 12  # tunable-exempt: the year's trend, as heat's (heat.trend_months)
BAND_NAMES_REP: Final = ("poor", "weak", "fair", "good", "strong")
BAND_NAMES_HARM: Final = ("low", "raised", "high", "severe", "extreme")


def terms_of(data: GameData) -> QualityBalance:
    return data.balance.market_quality


def _month_of(state: CoreState) -> tuple[int, int]:
    return turn_to_ym(state.turn, state.meta.start_ym)


def log_item(
    turn: int, template: str, link_kind: str, link_id: int, **params: int | str
) -> LogItem:
    ordered = tuple(sorted(params.items()))
    return LogItem(
        turn=turn,
        entity_id=PLAYER,
        kind=template,
        message=", ".join(f"{k}={v}" for k, v in ordered),
        template=template,
        params=ordered,
        link_kind=link_kind,
        link_id=link_id,
    )


# --- the start ------------------------------------------------------------------------------


def ensure_quality(state: CoreState) -> CoreState:
    """Mark the sub-state started (a new game or a save from before PL-M7d). Brands are made
    when first needed, at `reputation.start_bp`; cuts default to none and harm to 0."""
    mq = state.sub(MarketQuality)
    return state if mq.started else state.with_sub(replace(mq, started=True))


def brand_value(state: CoreState, data: GameData, owner: int, market_id: int, product: str) -> int:
    b = state.sub(MarketQuality).brand(owner, market_id, product)
    return terms_of(data).reputation.start_bp if b is None else b.value_bp


# --- factors --------------------------------------------------------------------------------


def _factor(span_bp: int, neutral_bp: int, value_bp: int) -> int:
    """10,000 at neutral, 10,000 +/- span at 10,000 and 0, linear on each side."""
    if value_bp >= neutral_bp:
        return BP + span_bp * (value_bp - neutral_bp) // (BP - neutral_bp)
    return BP - span_bp * (neutral_bp - value_bp) // neutral_bp


def price_factor_bp(data: GameData, value_bp: int) -> int:
    t = terms_of(data)
    if not t.enabled:
        return BP
    return _factor(t.reputation.price_span_bp, t.reputation.neutral_bp, value_bp)


def demand_factor_bp(data: GameData, value_bp: int) -> int:
    t = terms_of(data)
    if not t.enabled:
        return BP
    return _factor(t.reputation.demand_span_bp, t.reputation.neutral_bp, value_bp)


def player_cut(state: CoreState, data: GameData, market_id: int, product: str) -> CutLevel:
    return state.sub(MarketQuality).cut_of(market_id, product) if terms_of(data).enabled else NO_CUT


def rival_cut(state: CoreState, data: GameData, rival_id: int) -> CutLevel:
    t = terms_of(data)
    if not t.enabled:
        return NO_CUT
    rival = state.sub(Rivals).rival(rival_id)
    return NO_CUT if rival is None else t.rivals.get(rival.personality, NO_CUT)


def cut_lots(offer: int, cut: CutTerms) -> int:
    """The lots a cut offers from `offer` lots delivered."""
    return offer * (BP + cut.lots_bp) // BP


def stock_used(sold: int, cut: CutTerms, stock: int) -> int:
    """The lots delivered that `sold` cut lots took: sold x 10,000 / (10,000 + lots), rounded
    up, never above the stock."""
    return min(stock, -(-sold * BP // (BP + cut.lots_bp)))


def quality_sold(quality_bp: int, cut: CutTerms) -> int:
    return max(0, quality_bp - cut.quality_drop_bp)


# --- the sale (called from PL-M3b's markets and sales phase) -------------------------------


@dataclass(frozen=True, slots=True)
class Sale:
    """The month's sale of one product in one market, as the cut and reputation set it."""

    sold: int  # the player's lots sold (cut lots)
    used: int  # the lots taken from the player's stock at the market
    quality_bp: int  # the quality the player's lots sold at
    demand_factor_bp: int
    rival_sold: Mapping[int, int]
    rival_levels: Mapping[int, CutLevel]
    rival_factors: Mapping[int, tuple[int, int]]  # rival id -> (price factor, demand factor)


def share(
    state: CoreState,
    data: GameData,
    market: Market,
    product: Product,
    offer: int,
    stock_quality_bp: int,
    rival_offers: Sequence[tuple[int, int]],
    demand: int,
) -> Sale:
    """Each seller's lots sold. The player offers its lots at its cut; a rival offers its flow
    as it is, its cut setting only its quality (Reece, 2026-12-10: a rival's cut does not add
    lots). Each offer counts in the share of demand at its reputation's demand factor (PL-M7a's
    `share_demand` on the weighted offers), and sells at most its own offer. With every cut at
    none and every reputation at neutral this is `share_demand` exactly."""
    t = terms_of(data)
    level = player_cut(state, data, market.id, product.key)
    cut = t.cut(level)
    p_offer = cut_lots(offer, cut)
    p_demand = demand_factor_bp(data, brand_value(state, data, PLAYER, market.id, product.key))
    weighted: list[tuple[int, int]] = []
    r_offers: dict[int, int] = {}
    levels: dict[int, CutLevel] = {}
    factors: dict[int, tuple[int, int]] = {}
    for rid, n in rival_offers:
        lv = rival_cut(state, data, rid)
        value = brand_value(state, data, rid, market.id, product.key)
        pf, df = price_factor_bp(data, value), demand_factor_bp(data, value)
        r_offers[rid] = n  # a rival's cut lowers its quality only
        levels[rid], factors[rid] = lv, (pf, df)
        weighted.append((rid, r_offers[rid] * df // BP))
    sold_w, rival_w = share_demand(p_offer * p_demand // BP, weighted, demand)
    sold = min(p_offer, sold_w)
    rival_sold = {rid: min(r_offers[rid], n) for rid, n in rival_w.items()}
    return Sale(
        sold=sold,
        used=stock_used(sold, cut, offer),
        quality_bp=quality_sold(stock_quality_bp, cut),
        demand_factor_bp=p_demand,
        rival_sold={rid: n for rid, n in rival_sold.items() if n > 0},
        rival_levels=levels,
        rival_factors=factors,
    )


def record_sale(
    state: CoreState,
    data: GameData,
    market: Market,
    product: Product,
    sale: Sale,
    stock_quality_bp: int,
    base_price_cents: int,
    price_factor: int,
    demand: int,
    rival_quality_bp: int,
) -> CoreState:
    """Keep the month's figures for the reputation and harm phase and for Explain."""
    t = terms_of(data)
    rivals = tuple(
        RivalSale(
            rid,
            sale.rival_levels[rid],
            n,
            quality_sold(rival_quality_bp, t.cut(sale.rival_levels[rid])),
        )
        for rid, n in sorted(sale.rival_sold.items())
    )
    month = SaleMonth(
        market_id=market.id,
        product=product.key,
        turn=state.turn,
        level=player_cut(state, data, market.id, product.key),
        stock_used_lots=sale.used,
        sold_lots=sale.sold,
        quality_in_bp=stock_quality_bp if sale.sold else 0,
        quality_sold_bp=sale.quality_bp if sale.sold else 0,
        base_price_cents=base_price_cents,
        price_factor_bp=price_factor,
        demand_factor_bp=sale.demand_factor_bp,
        demand_lots=demand,
        rivals=rivals,
    )
    return state.with_sub(state.sub(MarketQuality).put_sale(month))


# --- reputation and harm (the market_quality phase) ----------------------------------------


def _toward(value: int, target: int, share_bp: int) -> int:
    """`value` moved `share_bp` of the way to `target`, rounded toward the value."""
    gap = target - value
    step = abs(gap) * share_bp // BP
    return value + step if gap >= 0 else value - step


def _trend_mean(mean_bp: int, value_bp: int) -> int:
    return _toward(mean_bp, value_bp, BP // TREND_MONTHS)


def band_of(bands: Sequence[int], value_bp: int) -> int:
    return sum(1 for b in bands if value_bp >= b)


def _drift(
    state: CoreState, data: GameData, owner: int, market_id: int, product: str, quality: int | None
) -> tuple[Brand, Brand | None]:
    """(the brand after this month, the brand before, or None if new)."""
    t = terms_of(data).reputation
    old = state.sub(MarketQuality).brand(owner, market_id, product)
    value = t.start_bp if old is None else old.value_bp
    new = value if quality is None else _toward(value, quality, t.drift_bp)
    mean = value if old is None else old.mean_bp
    brand = Brand(owner, market_id, product, new, value, _trend_mean(mean, new), state.turn)
    return brand, old


@dataclass(frozen=True, slots=True)
class QualityOutcome:
    state: CoreState
    log: tuple[LogItem, ...]


def quality_month(state: CoreState, data: GameData) -> QualityOutcome:
    """The market_quality phase's body: each sold product's reputation drifts toward the
    quality sold (the player's and each rival's), then each market's harm decays and rises."""
    t = terms_of(data)
    state = ensure_quality(state)
    if not t.enabled:
        return QualityOutcome(state, ())
    mq = state.sub(MarketQuality)
    logs: list[LogItem] = []
    now = _month_of(state)
    harm_on = now >= tuple(t.harm.from_ym)
    for sale in mq.sales:
        if sale.turn != state.turn:
            continue
        quality = sale.quality_sold_bp if sale.sold_lots > 0 else None
        brand, old = _drift(state, data, PLAYER, sale.market_id, sale.product, quality)
        before = t.reputation.start_bp if old is None else old.value_bp
        if old is not None or quality is not None:
            state = state.with_sub(state.sub(MarketQuality).put_brand(brand))
            b0 = band_of(t.reputation.bands, before)
            b1 = band_of(t.reputation.bands, brand.value_bp)
            if b0 != b1:
                product = data.products.product(sale.product)
                assert product is not None
                logs.append(
                    log_item(
                        state.turn,
                        "reputation_band",
                        "product",
                        product.id,
                        product=product.name,
                        band=BAND_NAMES_REP[b1],
                    )
                )
        for rs in sale.rivals:
            if rs.rival_id == BACKGROUND:  # PL-M14b: no organisation, so no reputation
                continue
            rb, _ = _drift(state, data, rs.rival_id, sale.market_id, sale.product, rs.quality_bp)
            state = state.with_sub(state.sub(MarketQuality).put_brand(rb))
    for market in sorted(data.markets.markets, key=lambda m: m.id):
        state, log = _harm_month(state, data, market, harm_on)
        logs += log
    return QualityOutcome(state, tuple(logs))


def heavy_lots(data: GameData, sale: SaleMonth) -> tuple[int, int]:
    """(the player's, rivals') heavy-cut lots of an opioid sold this month."""
    product = data.products.product(sale.product)
    if product is None or not product.opioid:
        return 0, 0
    org = sale.sold_lots if sale.level == HEAVY else 0
    rivals = sum(r.sold_lots for r in sale.rivals if r.level == HEAVY)
    return org, rivals


def _harm_month(
    state: CoreState, data: GameData, market: Market, harm_on: bool
) -> tuple[CoreState, list[LogItem]]:
    t = terms_of(data).harm
    mq = state.sub(MarketQuality)
    old = mq.harm_of(market.id)
    org = rivals = demand = 0
    if harm_on:
        for sale in mq.sales:
            product = data.products.product(sale.product)
            if sale.market_id != market.id or sale.turn != state.turn or product is None:
                continue
            if not product.opioid:
                continue
            o, r = heavy_lots(data, sale)
            org, rivals, demand = org + o, rivals + r, demand + sale.demand_lots
    rise_org = t.rise_bp * org // demand if demand > 0 else 0
    rise_rivals = t.rise_bp * rivals // demand if demand > 0 else 0
    parts = {p.source: p.bp - p.bp * t.decay_bp // BP for p in old.parts}
    added = {ORG_SOURCE: rise_org, RIVALS_SOURCE: rise_rivals}
    for src, n in added.items():
        parts[src] = parts.get(src, 0) + n
    total = sum(parts.values())
    if total > BP:  # clamp, scaling the parts in proportion
        parts = {s: v * BP // total for s, v in parts.items()}
    new_parts = tuple(
        HarmPart(s, parts.get(s, 0), added.get(s, 0))
        for s in (ORG_SOURCE, RIVALS_SOURCE)
        if parts.get(s, 0) or added.get(s, 0)
    )
    value = sum(p.bp for p in new_parts)
    if not new_parts and not old.parts:
        return state, []
    harm = Harm(
        market.id,
        new_parts,
        old.value(),
        _trend_mean(old.mean_bp, value),
        state.turn,
    )
    state = state.with_sub(mq.put_harm(harm))
    b0, b1 = band_of(t.bands, old.value()), band_of(t.bands, value)
    if b0 == b1:
        return state, []
    item = log_item(
        state.turn, "harm_band", "market", market.id, market=market.name, band=BAND_NAMES_HARM[b1]
    )
    return state, [item]


# --- harm's outcomes in the heat phase ------------------------------------------------------


def harm_press_bp(state: CoreState, data: GameData) -> int:
    """Press added this month from every market's harm."""
    t = terms_of(data)
    if not t.enabled:
        return 0
    mq = state.sub(MarketQuality)
    return sum(t.harm.press_bp * h.value() // BP for h in mq.harm)


def harm_site_heat(state: CoreState, data: GameData) -> dict[int, int]:
    """Site id -> heat added this month from harm: in each market, harm x the player's share of
    this month's heavy-cut opioid lots, by product, split among the player's sites making that
    product by last month's output (equal shares when none had output)."""
    t = terms_of(data)
    out: dict[int, int] = {}
    if not t.enabled:
        return out
    mq = state.sub(MarketQuality)
    sites = state.sub(Supply).sites
    for harm in mq.harm:
        value = harm.value()
        if value <= 0:
            continue
        heavy = [
            (s.product, *heavy_lots(data, s))
            for s in mq.sales
            if s.market_id == harm.market_id and s.turn == state.turn
        ]
        total = sum(o + r for _, o, r in heavy)
        if total <= 0:
            continue
        for product, org, _ in heavy:
            if org <= 0:
                continue
            points = t.harm.site_heat_bp * value // BP * org // total
            making = [s for s in sites if s.product == product]
            if not making or points <= 0:
                continue
            weights = [max(0, s.last_output_lots) for s in making]
            if sum(weights) <= 0:
                weights = [1] * len(making)
            whole = sum(weights)
            for site, w in zip(making, weights, strict=True):
                out[site.id] = out.get(site.id, 0) + points * w // whole
    return out


# --- the agency's level (December, before the agency scores its targets) ------------------


def harm_levels(state: CoreState, data: GameData) -> QualityOutcome:
    """Each December, each opioid's harm part of the agency's level is reset to `level_max_bp`
    x the highest harm in any market; the difference is applied to the level as a dated change
    (clamped 0-10,000) and recorded (brief question 8)."""
    t = terms_of(data)
    if not t.enabled or _month_of(state)[1] != DECEMBER:
        return QualityOutcome(state, ())
    ag = state.sub(AgencyState)
    if not ag.started:
        return QualityOutcome(state, ())
    mq = state.sub(MarketQuality)
    top = max((h.value() for h in mq.harm), default=0)
    levels = dict(ag.priorities)
    parts = dict(mq.agency_parts)
    changes = list(mq.level_changes)
    logs: list[LogItem] = []
    for product in sorted(data.products.products, key=lambda p: p.id):
        if not product.opioid:
            continue
        old_part = parts.get(product.key, 0)
        want = t.harm.level_max_bp * top // BP
        level = levels.get(product.key, 0)
        new_level = max(0, min(BP, level + want - old_part))
        by = new_level - level
        if by == 0 and want == old_part:
            continue
        levels[product.key] = new_level
        parts[product.key] = old_part + by
        changes.append(LevelChange(state.turn, product.key, by, old_part + by))
        logs.append(
            log_item(
                state.turn,
                "agency_harm_level",
                "product",
                product.id,
                product=product.name,
                direction="raised" if by > 0 else "lowered",
            )
        )
    order = {p.key: p.id for p in data.products.products}
    ag = replace(ag, priorities=tuple(sorted(levels.items(), key=lambda kv: order.get(kv[0], 0))))
    mq = replace(
        mq,
        agency_parts=tuple(sorted((k, v) for k, v in parts.items() if v)),
        level_changes=tuple(changes),
    )
    return QualityOutcome(state.with_sub(ag).with_sub(mq), tuple(logs))


# --- the phases (registered in plaza.sim.turn's EXTRA_PHASES) ------------------------------


def market_quality_phase(ctx: TurnContext) -> TurnContext:
    """PL-M7d, after markets and sales: reputation drifts toward the quality sold and each
    market's harm decays and rises. Nothing draws."""
    data = ctx.data
    assert isinstance(data, GameData)
    out = quality_month(ctx.state, data)
    return ctx.with_state(out.state).log(*out.log)


def harm_levels_phase(ctx: TurnContext) -> TurnContext:
    """PL-M7d, in December before the agency's month: the harm part of each opioid's level."""
    data = ctx.data
    assert isinstance(data, GameData)
    if not data.balance.agency.enabled:
        return ctx
    out = harm_levels(ctx.state, data)
    return ctx.with_state(out.state).log(*out.log)


# --- KPIs (brief sub-task 9) ----------------------------------------------------------------


class MarketQualityKpis:
    """A `KpiProvider`: bands only (a served value, as the band's index 0-4), each product's
    cut level (its index in `CUT_LEVELS`, 0 none to 3 heavy) and the lots its sales took from
    stock this month (`lots_delivered_sold.<product>`)."""

    key = "market_quality"

    def __init__(self, data: GameData) -> None:
        self._data = data

    def kpis(self, state: CoreState, entity_id: int) -> Mapping[str, KpiValue]:
        del entity_id
        data, t = self._data, terms_of(self._data)
        mq = state.sub(MarketQuality)
        out: dict[str, KpiValue] = {}
        for sale in mq.sales:
            if sale.turn != state.turn:
                continue
            value = brand_value(state, data, PLAYER, sale.market_id, sale.product)
            tag = f"{sale.product}{kpi_suffix(data, sale.market_id)}"
            out[f"reputation_band.{tag}"] = band_of(t.reputation.bands, value)
            out[f"cut_level.{tag}"] = CUT_LEVELS.index(sale.level)
            out[f"lots_delivered_sold.{tag}"] = sale.stock_used_lots
        for market in data.markets.markets:
            out[f"harm_band.{market.key}"] = band_of(t.harm.bands, mq.harm_of(market.id).value())
        return out

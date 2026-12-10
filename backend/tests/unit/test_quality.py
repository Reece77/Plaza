"""PL-M7d: cut and quality. The data, the cut action and its refusals, the cut in the sale,
reputation's factors and drift, harm's rise, decay and sources, harm's press, site heat and
agency level, rivals' levels, Explain and views (bands only), and the draws."""

from __future__ import annotations

from dataclasses import replace

import pytest
from simcore.kernel.errors import InvalidActionError, InvalidDataError
from simcore.kernel.hidden import hidden_names
from simcore.state import CoreState, state_digest

from plaza.sim.agency_state import AgencyState
from plaza.sim.data_models import GameData, check_consistency
from plaza.sim.errors import SupplyRuleError
from plaza.sim.logistics_state import Logistics, MarketStock
from plaza.sim.quality import (
    BAND_NAMES_HARM,
    Sale,
    brand_value,
    cut_lots,
    demand_factor_bp,
    harm_levels,
    harm_press_bp,
    harm_site_heat,
    price_factor_bp,
    quality_month,
    quality_sold,
    rival_cut,
    share,
    stock_used,
    terms_of,
)
from plaza.sim.quality_data import BP, CUT_LEVELS
from plaza.sim.quality_state import (
    ORG_SOURCE,
    PLAYER,
    RIVALS_SOURCE,
    Brand,
    Harm,
    HarmPart,
    MarketQuality,
    RivalSale,
    SaleMonth,
)
from plaza.sim.quality_views import explain_harm, explain_reputation, harm_view, reputation_view
from plaza.sim.rivals_market import share_demand
from plaza.sim.rivals_state import Rivals
from plaza.sim.streams import rng_factory
from plaza.sim.supply import sales_month
from plaza.sim.supply_actions import SetCut, apply_action
from plaza.sim.supply_state import Supply
from tests.support import Game, play, quality_disabled, started

MARKET = 1
KEY = "us_southwest"


def _at(state: CoreState, year: int, month: int) -> CoreState:
    from simcore.kernel.calendar import ym_to_turn

    return replace(state, turn=ym_to_turn(year, month, state.meta.start_ym))


def _with_data(data: GameData, **update: object) -> GameData:
    from simcore.data import DataSet

    q = data.balance.market_quality.model_copy(update=update)
    balance = data.balance.model_copy(update={"market_quality": q})
    sections = dict(data._set._sections)
    sections["balance"] = balance
    return GameData(DataSet(sections))  # type: ignore[arg-type]


# --- data -------------------------------------------------------------------------------------


def test_data_loads_with_levels_in_order(data: GameData) -> None:
    t = terms_of(data)
    assert tuple(t.cut_levels) == CUT_LEVELS
    assert t.cut("none").lots_bp == 0 and t.cut("none").quality_drop_bp == 0
    lots = [t.cut(lv).lots_bp for lv in CUT_LEVELS]
    drops = [t.cut(lv).quality_drop_bp for lv in CUT_LEVELS]
    assert lots == sorted(lots) and drops == sorted(drops)
    assert [p.key for p in data.products.products if p.opioid] == ["fentanyl", "heroin"]


def test_every_personality_has_a_cut_level(data: GameData) -> None:
    keys = {p.key for p in data.rivals.personalities}
    assert set(terms_of(data).rivals) == keys
    broken = _with_data(data, rivals={"cautious": "none"})
    with pytest.raises(InvalidDataError):
        check_consistency(broken)


def test_disabled_reads_every_cut_as_none(data: GameData) -> None:
    off = quality_disabled(data)
    assert terms_of(off).cut("heavy").lots_bp == 0
    assert price_factor_bp(off, 0) == BP == demand_factor_bp(off, 0)


# --- the action -------------------------------------------------------------------------------


def test_set_cut_and_its_refusals(data: GameData) -> None:
    state = started(data)
    state, _e, log = apply_action(state, SetCut(KEY, "cannabis", "heavy"), data, 0)
    assert state.sub(MarketQuality).cut_of(MARKET, "cannabis") == "heavy"
    assert [i.template for i in log] == ["cut_set"]
    state, _e, log = apply_action(state, SetCut(KEY, "cannabis", "none"), data, 0)
    assert state.sub(MarketQuality).cuts == ()  # none is the default and is not stored
    with pytest.raises(InvalidActionError):
        apply_action(state, SetCut("nowhere", "cannabis", "heavy"), data, 0)
    with pytest.raises(InvalidActionError):
        apply_action(state, SetCut(KEY, "nothing", "heavy"), data, 0)
    with pytest.raises(InvalidActionError):
        apply_action(state, SetCut(KEY, "cannabis", "extreme"), data, 0)  # type: ignore[arg-type]
    with pytest.raises(SupplyRuleError):
        apply_action(state, SetCut(KEY, "fentanyl", "heavy"), data, 0)  # not traded in 2006


# --- the cut in the sale ----------------------------------------------------------------------


def test_cut_terms(data: GameData) -> None:
    heavy = terms_of(data).cut("heavy")
    assert cut_lots(100, heavy) == 100 + 100 * heavy.lots_bp // BP
    assert stock_used(cut_lots(100, heavy), heavy, 100) == 100
    assert stock_used(1, heavy, 100) == 1  # rounded up
    assert stock_used(10**6, heavy, 7) == 7  # never above the stock
    assert quality_sold(500, heavy) == 0  # clamped at 0
    assert quality_sold(6000, heavy) == 6000 - heavy.quality_drop_bp


def _selling(data: GameData, level: str, lots: int = 300) -> CoreState:
    state = started(data)
    state = state.with_sub(
        state.sub(Logistics).put_stock(MarketStock(MARKET, "cannabis", lots, 5000))
    )
    if level != "none":
        state, _e, _l = apply_action(state, SetCut(KEY, "cannabis", level), data, 0)  # type: ignore[arg-type]
    return state


def test_a_heavy_cut_sells_more_lots_at_a_lower_tier_and_price(data: GameData) -> None:
    plain = sales_month(_selling(data, "none"), rng_factory(7), data).state
    heavy = sales_month(_selling(data, "heavy"), rng_factory(7), data).state
    p, h = (
        plain.sub(Supply).market(MARKET, "cannabis"),
        heavy.sub(Supply).market(MARKET, "cannabis"),
    )
    assert p is not None and h is not None
    cut = terms_of(data).cut("heavy")
    assert h.sold_lots == cut_lots(300, cut) > p.sold_lots == 300
    assert h.quality_bp == 5000 - cut.quality_drop_bp
    tiers = data.balance.supply
    assert tiers.tier_of(h.quality_bp).from_bp < tiers.tier_of(p.quality_bp).from_bp
    assert h.price_cents < p.price_cents
    assert heavy.sub(Logistics).stock_at(MARKET, "cannabis").lots == 0
    sale = heavy.sub(MarketQuality).sale(MARKET, "cannabis")
    assert sale is not None and sale.level == "heavy" and sale.stock_used_lots == 300


def test_none_and_disabled_sell_exactly_as_before(data: GameData) -> None:
    """At none and neutral reputation the sale is PL-M3b's and PL-M7a's exactly."""
    off = quality_disabled(data)
    on = sales_month(_selling(data, "none"), rng_factory(7), data)
    heavy_off = sales_month(_selling(off, "heavy"), rng_factory(7), off)
    a = on.state.sub(Supply).markets
    b = heavy_off.state.sub(Supply).markets
    assert a == b
    assert on.entries == heavy_off.entries


def test_share_is_share_demand_at_neutral(data: GameData) -> None:
    data = quality_disabled(data)  # every cut, rivals' included, at none
    state = started(data)
    market = data.markets.markets[0]
    product = data.products.product("cannabis")
    assert product is not None
    for offer, rivals, demand in ((50, [], 100), (80, [(100, 60)], 100), (0, [(100, 5)], 3)):
        sale = share(state, data, market, product, offer, 5000, rivals, demand)
        sold, rsold = share_demand(offer, rivals, demand)
        assert (sale.sold, dict(sale.rival_sold)) == (sold, rsold)


def test_a_rivals_cut_lowers_its_quality_and_adds_no_lots(data: GameData) -> None:
    """Reece, 2026-12-10: a rival's cut sets only the quality it sells at; it offers its flow
    as it is, so a cutting rival never squeezes an uncut seller by volume."""
    heavy = _with_data(data, rivals=dict.fromkeys(terms_of(data).rivals, "heavy"))
    state = played = play(heavy, 7, 1).state
    rid = played.sub(Rivals).rivals[0].id
    assert rival_cut(state, heavy, rid) == "heavy"
    market = data.markets.markets[0]
    product = data.products.product("cannabis")
    assert product is not None
    state = state.with_sub(MarketQuality())  # every reputation at its neutral start
    sale = share(state, heavy, market, product, 80, 5000, [(rid, 60)], 100)
    sold, rsold = share_demand(80, [(rid, 60)], 100)
    assert (sale.sold, dict(sale.rival_sold)) == (sold, rsold)
    assert sale.rival_levels[rid] == "heavy"
    assert quality_sold(5000, terms_of(heavy).cut("heavy")) < 5000


def test_a_poor_reputation_loses_buyers_and_price(data: GameData) -> None:
    state = started(data)
    mq = state.sub(MarketQuality).put_brand(Brand(PLAYER, MARKET, "cannabis", 0, 0, 0, 0))
    state = state.with_sub(mq)
    market = data.markets.markets[0]
    product = data.products.product("cannabis")
    assert product is not None
    sale: Sale = share(state, data, market, product, 100, 5000, [], 10_000)
    assert sale.sold == 100 * demand_factor_bp(data, 0) // BP < 100
    assert price_factor_bp(data, 0) == BP - terms_of(data).reputation.price_span_bp


def test_factors_at_both_ends_and_neutral(data: GameData) -> None:
    t = terms_of(data).reputation
    assert price_factor_bp(data, t.neutral_bp) == BP == demand_factor_bp(data, t.neutral_bp)
    assert price_factor_bp(data, BP) == BP + t.price_span_bp
    assert demand_factor_bp(data, 0) == BP - t.demand_span_bp
    values = [price_factor_bp(data, v) for v in range(0, BP + 1, 500)]
    assert values == sorted(values)


def test_rivals_take_their_level_from_their_personality(data: GameData) -> None:
    played = play(data, 7, 1)
    rivals = played.state.sub(Rivals).rivals
    assert rivals
    for r in rivals:
        assert rival_cut(played.state, data, r.id) == terms_of(data).rivals[r.personality]
        assert rival_cut(played.state, quality_disabled(data), r.id) == "none"


# --- reputation and harm ----------------------------------------------------------------------


def _sale(
    product: str, level: str, sold: int, quality: int, demand: int = 1000, rivals=()
) -> SaleMonth:  # type: ignore[no-untyped-def]
    return SaleMonth(
        MARKET,
        product,
        0,
        level,
        sold,
        sold,
        quality,
        quality,
        1,
        BP,
        BP,
        demand,
        tuple(rivals),  # type: ignore[arg-type]
    )


def test_reputation_drifts_toward_the_quality_sold_and_holds_without_sales(data: GameData) -> None:
    t = terms_of(data).reputation
    state = started(data)
    state = state.with_sub(state.sub(MarketQuality).put_sale(_sale("cannabis", "heavy", 10, 0)))
    after = quality_month(state, data).state
    v = brand_value(after, data, PLAYER, MARKET, "cannabis")
    assert v == t.start_bp - t.start_bp * t.drift_bp // BP
    held = replace(after, turn=after.turn + 1)  # no sale this month
    again = quality_month(held, data).state
    assert brand_value(again, data, PLAYER, MARKET, "cannabis") == v


def test_harm_rises_only_from_heavy_cuts_of_opioids_from_2013(data: GameData) -> None:
    t = terms_of(data).harm
    base = _at(started(data), 2013, 3)
    for product, level, rises in (
        ("fentanyl", "heavy", True),
        ("fentanyl", "standard", False),
        ("methamphetamine", "heavy", False),
    ):
        sale = replace(_sale(product, level, 100, 2000), turn=base.turn)
        state = base.with_sub(base.sub(MarketQuality).put_sale(sale))
        h = quality_month(state, data).state.sub(MarketQuality).harm_of(MARKET)
        assert (h.value() > 0) is rises
        if rises:
            assert h.value() == t.rise_bp * 100 // 1000
    early = _at(started(data), 2012, 12)
    sale = replace(_sale("fentanyl", "heavy", 100, 2000), turn=early.turn)
    state = early.with_sub(early.sub(MarketQuality).put_sale(sale))
    assert quality_month(state, data).state.sub(MarketQuality).harm_of(MARKET).value() == 0


def test_harm_splits_by_source_and_decays(data: GameData) -> None:
    t = terms_of(data).harm
    state = _at(started(data), 2014, 1)
    rivals = (RivalSale(100, "heavy", 300, 1000), RivalSale(101, "none", 50, 4000))
    sale = replace(_sale("fentanyl", "heavy", 100, 1000, rivals=rivals), turn=state.turn)
    state = state.with_sub(state.sub(MarketQuality).put_sale(sale))
    h = quality_month(state, data).state.sub(MarketQuality).harm_of(MARKET)
    assert h.part(ORG_SOURCE) == t.rise_bp * 100 // 1000
    assert h.part(RIVALS_SOURCE) == t.rise_bp * 300 // 1000
    assert h.value() == h.part(ORG_SOURCE) + h.part(RIVALS_SOURCE)
    quiet = state.with_sub(
        state.sub(MarketQuality).put_harm(Harm(MARKET, (HarmPart(ORG_SOURCE, 5000),)))
    )
    quiet = replace(quiet, turn=quiet.turn + 1)
    h2 = quality_month(quiet, data).state.sub(MarketQuality).harm_of(MARKET)
    assert h2.value() == 5000 - 5000 * t.decay_bp // BP


def _harmed(data: GameData, value: int, own: int, theirs: int) -> CoreState:
    state = _at(started(data), 2014, 6)
    rivals = (RivalSale(100, "heavy", theirs, 1000),) if theirs else ()
    sale = replace(_sale("fentanyl", "heavy", own, 1000, rivals=rivals), turn=state.turn)
    mq = (
        state.sub(MarketQuality)
        .put_sale(sale)
        .put_harm(Harm(MARKET, (HarmPart(ORG_SOURCE, value),)))
    )
    return state.with_sub(mq)


def test_harm_adds_press_from_the_whole_index(data: GameData) -> None:
    t = terms_of(data).harm
    assert harm_press_bp(_harmed(data, 6000, 0, 10), data) == t.press_bp * 6000 // BP
    assert harm_press_bp(_harmed(data, 6000, 0, 10), quality_disabled(data)) == 0


def test_harm_heat_falls_on_the_players_sites_by_their_share(data: GameData) -> None:
    from plaza.sim.supply_state import Site

    t = terms_of(data).harm
    state = _harmed(data, 5000, 100, 300)
    site = Site(
        50, 4, "small_lab", "small_lab", "fentanyl", "x", None, 100, (), 0, 0, last_output_lots=10
    )
    state = state.with_sub(state.sub(Supply).put_site(site))
    heat = harm_site_heat(state, data)
    assert heat == {50: t.site_heat_bp * 5000 // BP * 100 // 400}
    assert harm_site_heat(_harmed(data, 5000, 0, 300), data) == {}  # rivals' harm: press only


def test_the_agency_level_follows_harm_each_december_up_and_down(data: GameData) -> None:
    """Each opioid's level (fentanyl and heroin, independent since PL-M7c) carries harm's part,
    reset each December from the highest market harm."""
    t = terms_of(data).harm
    opioids = ("fentanyl", "heroin")
    state = _at(play(data, 7, 1).state, 2014, 12)
    assert state.sub(AgencyState).started
    before = {p: state.sub(AgencyState).priority(p) for p in opioids}
    up = state.with_sub(
        state.sub(MarketQuality).put_harm(Harm(MARKET, (HarmPart(ORG_SOURCE, 8000),)))
    )
    out = harm_levels(up, data)
    want = t.level_max_bp * 8000 // BP
    for p in opioids:
        assert out.state.sub(AgencyState).priority(p) == min(BP, before[p] + want)
        assert out.state.sub(MarketQuality).agency_part(p) == want
    assert out.state.sub(AgencyState).priority("cannabis") == state.sub(AgencyState).priority(
        "cannabis"
    )  # independent levels: no other product moves
    assert [i.template for i in out.log] == ["agency_harm_level"] * len(opioids)
    down = out.state.with_sub(out.state.sub(MarketQuality).put_harm(Harm(MARKET)))
    back = harm_levels(down, data).state
    for p in opioids:
        assert back.sub(AgencyState).priority(p) == before[p]
        assert back.sub(MarketQuality).agency_part(p) == 0
    changes = back.sub(MarketQuality).level_changes
    assert sorted(c.by_bp for c in changes) == sorted([want, want, -want, -want])
    june = _at(up, 2014, 6)
    assert harm_levels(june, data).state == june  # December only


# --- views and Explain -----------------------------------------------------------------------


def test_views_carry_bands_never_values(data: GameData) -> None:
    state = _harmed(data, 6500, 100, 0)
    hv = harm_view(state, data, KEY)
    assert hv.band == BAND_NAMES_HARM[3] and hv.active
    rv = reputation_view(state, data, KEY, "fentanyl")
    assert rv.band in ("poor", "weak", "fair", "good", "strong")
    for cls in (Brand, Harm, SaleMonth):
        assert hidden_names(cls)
    e = explain_harm(state, data, KEY)
    assert sum(s.pct for s in e.sources) == 100
    values = {x.value for x in e.outcomes}
    assert 6500 not in values and 65 not in values
    r = explain_reputation(state, data, KEY, "fentanyl")
    assert all(
        x.value != brand_value(state, data, PLAYER, MARKET, "fentanyl") or x.value == 0
        for x in r.lines
    )


# --- the turn -------------------------------------------------------------------------------


def test_a_heavy_cut_lowers_reputation_over_months_and_draws_nothing_new(data: GameData) -> None:
    def run(level: str) -> CoreState:
        g = Game(data, 7)
        g.act(SetCut(KEY, "cannabis", level))  # type: ignore[arg-type]
        g.advance(24)
        return g.state

    none, heavy = run("none"), run("heavy")
    assert brand_value(heavy, data, PLAYER, MARKET, "cannabis") < brand_value(
        none, data, PLAYER, MARKET, "cannabis"
    )
    assert state_digest(run("heavy")) == state_digest(heavy)  # seeded: same seed and actions
    # the cut changes no draw: members, territory and rivals' draws are the same
    assert none.sub(Rivals).rivals[0].personality == heavy.sub(Rivals).rivals[0].personality

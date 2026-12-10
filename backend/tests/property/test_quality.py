"""PL-M7d's Hypothesis properties: a cut never takes more stock than there is, never sells fewer
lots than it took, and never sells at a higher quality than was delivered; the reputation
factors stay within their spans; after any sequence of cut choices and months (and over 120
months of heavy cutting on seeds 1-2, past 2013), every brand and harm index stays within
0-10,000, a harm index equals the sum of its parts, every sale's stock used and quality obey
the cut, the agency's levels stay within 0-10,000, and the books balance (each month's entries
are applied through sim-core's ledger, which refuses an unbalanced one)."""

from __future__ import annotations

import contextlib

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from simcore.kernel.errors import SimError
from simcore.state import CoreState

from plaza.loader import load_game_data
from plaza.sim.agency_state import AgencyState
from plaza.sim.data_models import GameData
from plaza.sim.quality import cut_lots, demand_factor_bp, price_factor_bp, quality_sold, stock_used
from plaza.sim.quality_data import BP, CUT_LEVELS
from plaza.sim.quality_state import MarketQuality
from plaza.sim.supply_actions import SetCut
from tests.conftest import DATA_DIR
from tests.support import Game

DATA: GameData = load_game_data(DATA_DIR)
TERMS = DATA.balance.market_quality
MARKETS = tuple(m.key for m in DATA.markets.markets)
PRODUCTS = tuple(p.key for p in DATA.products.products)


@given(st.sampled_from(CUT_LEVELS), st.integers(0, 10_000), st.integers(0, 10_000))
def test_a_cut_never_takes_more_than_the_stock(level: str, offer: int, stock: int) -> None:
    cut = TERMS.cut(level)  # type: ignore[arg-type]
    sold = cut_lots(offer, cut)
    assert sold >= offer
    used = stock_used(sold, cut, stock)
    assert 0 <= used <= stock
    assert used <= sold
    if level == "none":
        assert sold == offer and used == min(stock, offer)


@given(st.sampled_from(CUT_LEVELS), st.integers(0, BP))
def test_a_cut_never_raises_quality(level: str, quality: int) -> None:
    q = quality_sold(quality, TERMS.cut(level))  # type: ignore[arg-type]
    assert 0 <= q <= quality
    if level == "none":
        assert q == quality


@given(st.integers(0, BP))
def test_reputation_factors_stay_within_their_spans(value: int) -> None:
    rep = TERMS.reputation
    for factor, span in (
        (price_factor_bp(DATA, value), rep.price_span_bp),
        (demand_factor_bp(DATA, value), rep.demand_span_bp),
    ):
        assert BP - span <= factor <= BP + span
    assert price_factor_bp(DATA, rep.neutral_bp) == BP


def check_month(state: CoreState) -> None:
    mq = state.sub(MarketQuality)
    for b in mq.brands:
        assert 0 <= b.value_bp <= BP and 0 <= b.mean_bp <= BP
    for h in mq.harm:
        assert all(p.bp >= 0 for p in h.parts)
        assert h.value() == sum(p.bp for p in h.parts)
        assert 0 <= h.value() <= BP
    for s in mq.sales:
        assert 0 <= s.stock_used_lots <= s.sold_lots
        assert 0 <= s.quality_sold_bp <= s.quality_in_bp
    ag = state.sub(AgencyState)
    assert all(0 <= w <= BP for _p, w in ag.priorities)
    for _source, part in mq.agency_parts:
        assert 0 <= part <= TERMS.harm.level_max_bp


cuts = st.builds(
    SetCut,
    st.sampled_from(MARKETS),
    st.sampled_from(PRODUCTS),
    st.sampled_from(CUT_LEVELS),
)


@settings(
    max_examples=10,
    deadline=None,
    suppress_health_check=[HealthCheck.too_slow, HealthCheck.data_too_large],
)
@given(st.integers(1, 40), st.lists(st.one_of(cuts, st.just("month")), max_size=40))
def test_any_cut_play_keeps_quality_in_bounds(seed: int, steps: list[object]) -> None:
    game = Game(DATA, seed)
    for step in steps:
        if step == "month":
            game.advance()
            check_month(game.state)
        else:
            with contextlib.suppress(SimError):
                game.act(step)


def _all_heavy() -> GameData:
    """The data with every rival personality cutting heavy, so harm rises from 2013."""
    from simcore.data import DataSet

    q = TERMS.model_copy(update={"rivals": dict.fromkeys(TERMS.rivals, "heavy")})
    balance = DATA.balance.model_copy(update={"market_quality": q})
    sections = dict(DATA._set._sections)
    sections["balance"] = balance
    return GameData(DataSet(sections))  # type: ignore[arg-type]


def test_ten_years_of_heavy_cutting_keep_quality_in_bounds() -> None:
    data = _all_heavy()
    for seed in (1, 2):
        game = Game(data, seed)
        for _ in range(120):
            for market in MARKETS:
                for product in PRODUCTS:
                    with contextlib.suppress(SimError):
                        game.act(SetCut(market, product, "heavy"))
            game.advance()
            check_month(game.state)
        assert any(h.value() > 0 for h in game.state.sub(MarketQuality).harm)

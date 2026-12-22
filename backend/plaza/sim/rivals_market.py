"""Markets shared with rivals (PL-M7a sub-task 6; brief question 7).

Each month, after production and logistics, a product's demand in the market is shared
between the lots offered: the player's and each rival's, pro rata when the offers exceed
demand (rivals' shares by the largest remainder, ties to the lower id). The price's saturation
term reads the total sold against demand. Rivals sell in the first market (v1 has one); each
rival's lots stay hidden, and the player sees rivals' supply as a share in 5% steps.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import replace
from typing import Final

from simcore.state import CoreState

from plaza.sim.data_models import GameData
from plaza.sim.quality_state import MarketQuality
from plaza.sim.rivals_state import Rivals

SALES: Final = "D4000_sales"
TOLLS_IN: Final = "D4200_tolls_received"
SHARE_STEP_BP: Final = 500  # tunable-exempt: rivals' share is shown in 5% steps (brief)


def first_market(data: GameData) -> int:
    return min(m.id for m in data.markets.markets)


def share_demand(
    player: int, rivals: Sequence[tuple[int, int]], demand: int
) -> tuple[int, dict[int, int]]:
    """(the player's lots sold, {rival id: lots sold}). With no rival offer, the player sells
    min(offer, demand), exactly as before PL-M7a."""
    total = player + sum(n for _, n in rivals)
    if total <= demand:
        return player, {rid: n for rid, n in rivals if n > 0}
    if total <= 0 or demand <= 0:
        return 0, {}
    sold = player * demand // total
    left = demand - sold
    rival_total = total - player
    shares = {rid: n * left // rival_total for rid, n in rivals}
    rest = left - sum(shares.values())
    order = sorted(rivals, key=lambda x: (-(x[1] * left % rival_total), x[0]))
    for rid, _ in order[:rest]:
        shares[rid] += 1
    return sold, {rid: n for rid, n in shares.items() if n > 0}


def shown_share_bp(rival_lots: int, total_lots: int) -> int:
    """Rivals' share of lots sold, rounded to 5% steps (never their lots)."""
    if total_lots <= 0:
        return 0
    raw = rival_lots * 10_000 // total_lots
    return (raw + SHARE_STEP_BP // 2) // SHARE_STEP_BP * SHARE_STEP_BP


def offers(state: CoreState, product: str) -> tuple[tuple[int, int], ...]:
    """(rival id, lots) each active rival offers this month, by id."""
    return tuple(
        (r.id, n)
        for r in state.sub(Rivals).active()
        for p, n in r.offered
        if p == product and n > 0
    )


def rivals_sold(state: CoreState, data: GameData, market_id: int, product: str) -> int:
    """Rivals' lots sold of a product in a market this month (in an export market,
    its background seller's: PL-M14b). For the price's saturation and the 5% share; never
    shown."""
    if market_id != first_market(data):  # PL-M14b: the background seller's, as recorded
        sale = state.sub(MarketQuality).sale(market_id, product)
        return 0 if sale is None else sum(r.sold_lots for r in sale.rivals)
    return sum(n for r in state.sub(Rivals).rivals for p, n in r.last_sold if p == product)


def record_sales(
    state: CoreState, product: str, sold: Mapping[int, int], price_cents: int
) -> CoreState:
    """Each rival's lots sold and their revenue, into its pending sales."""
    rivals = state.sub(Rivals)
    for rid, lots in sorted(sold.items()):
        r = rivals.rival(rid)
        if r is None or lots <= 0:
            continue
        have = dict(r.last_sold)
        have[product] = have.get(product, 0) + lots
        r = replace(r.add_pending(SALES, lots * price_cents), last_sold=tuple(sorted(have.items())))
        rivals = rivals.put(r)
    return state.with_sub(rivals)


def credit_tolls(state: CoreState, tolls: Mapping[int, int]) -> CoreState:
    """Tolls the player's routes paid to rival holders this month, into each rival's pending
    income (posted with its summary entry)."""
    if not tolls:
        return state
    rivals = state.sub(Rivals)
    for rid, cents in sorted(tolls.items()):
        r = rivals.rival(rid)
        if r is not None and cents > 0:
            rivals = rivals.put(r.add_pending(TOLLS_IN, cents))
    return state.with_sub(rivals)


def market_pull(state: CoreState, data: GameData) -> float:
    """PL-M1b's lateral market pull: 1.0, plus `poach.market_pull_bp` for each rival that
    recruited this month (the pull has no region in sim-core's hiring context, so it is
    global; brief sub-task 8, Decisions made)."""
    bal = data.balance.rivals
    n = sum(1 for r in state.sub(Rivals).active() if r.recruiting_turn == state.turn)
    return 1.0 + n * bal.poach.market_pull_bp / 10_000 if n else 1.0

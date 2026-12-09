"""The market-quality sub-state (PL-M7d; spec 6.2, 6.3, 14): the player's cut levels, brand
reputations, each market's harm index and last month's figures. Rules live in
`plaza.sim.quality`; this module only holds the records, so `plaza.sim.state` can register it
without importing the rules. Every tuple is sorted by its key.

Reputation and harm values are hidden (SC-0008): the player sees bands, trends and shares
through views only. A rival's reputation, cut and lots sold are never served at all.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Final

from simcore.kernel.hidden import hidden_field

from plaza.sim.quality_data import NO_CUT, CutLevel

NEVER: Final = -(10**6)  # tunable-exempt: a turn before any game
PLAYER: Final = 1  # tunable-exempt: the player's organisation id (plaza.sim.state)
ORG_SOURCE: Final = "organisation"
RIVALS_SOURCE: Final = "rivals"
HARM_SOURCES: Final = (ORG_SOURCE, RIVALS_SOURCE)


@dataclass(frozen=True, slots=True)
class CutChoice:
    """The player's cut level for one product in one market (a missing pair is `none`)."""

    market_id: int
    product: str
    level: CutLevel


@dataclass(frozen=True, slots=True)
class Brand:
    """One organisation's reputation for a product in a market, 0-10,000. `owner_id` is the
    player (1) or a rival. `prev_bp` is the value before the last month, `mean_bp` a moving
    mean over the trend months, for the trend."""

    owner_id: int
    market_id: int
    product: str
    value_bp: int = hidden_field(default=0)
    prev_bp: int = hidden_field(default=0)
    mean_bp: int = hidden_field(default=0)
    last_turn: int = NEVER

    @property
    def key(self) -> tuple[int, int, str]:
        return (self.owner_id, self.market_id, self.product)


@dataclass(frozen=True, slots=True)
class RivalSale:
    """A rival's lots sold of a product in a market this month, at its cut (hidden)."""

    rival_id: int
    level: CutLevel
    sold_lots: int
    quality_bp: int


@dataclass(frozen=True, slots=True)
class SaleMonth:
    """One market-product's month as the cut saw it, for Explain and the next phases: the
    player's level, the lots taken from stock, the lots sold, quality delivered and sold, the
    reputation's factors, the month's demand, and rivals' sales (hidden)."""

    market_id: int
    product: str
    turn: int
    level: CutLevel = NO_CUT
    stock_used_lots: int = 0
    sold_lots: int = 0
    quality_in_bp: int = 0
    quality_sold_bp: int = 0
    base_price_cents: int = 0  # PL-M3b's price at the quality sold, before reputation
    price_factor_bp: int = 0
    demand_factor_bp: int = 0
    demand_lots: int = 0
    rivals: tuple[RivalSale, ...] = hidden_field(default=())


@dataclass(frozen=True, slots=True)
class HarmPart:
    source: str  # organisation or rivals
    bp: int
    added_bp: int = 0  # this month's rise from the source


@dataclass(frozen=True, slots=True)
class Harm:
    """A market's harm index, split by source (its value is the sum of its parts)."""

    market_id: int
    parts: tuple[HarmPart, ...] = hidden_field(default=())
    prev_bp: int = hidden_field(default=0)
    mean_bp: int = hidden_field(default=0)
    last_turn: int = NEVER

    def value(self) -> int:
        return sum(p.bp for p in self.parts)

    def part(self, source: str) -> int:
        return next((p.bp for p in self.parts if p.source == source), 0)

    def added(self, source: str) -> int:
        return next((p.added_bp for p in self.parts if p.source == source), 0)


@dataclass(frozen=True, slots=True)
class LevelChange:
    """A December change to the agency's level for a product from harm (brief question 8)."""

    turn: int
    product: str
    by_bp: int
    part_bp: int  # the harm part of the level after the change


@dataclass(frozen=True, slots=True)
class MarketQuality:
    cuts: tuple[CutChoice, ...] = ()
    brands: tuple[Brand, ...] = ()
    sales: tuple[SaleMonth, ...] = ()
    harm: tuple[Harm, ...] = ()
    agency_parts: tuple[tuple[str, int], ...] = ()  # (product, the harm part of its level)
    level_changes: tuple[LevelChange, ...] = ()
    started: bool = False

    def cut_of(self, market_id: int, product: str) -> CutLevel:
        return next(
            (c.level for c in self.cuts if (c.market_id, c.product) == (market_id, product)),
            NO_CUT,
        )

    def with_cut(self, market_id: int, product: str, level: CutLevel) -> MarketQuality:
        rest = [c for c in self.cuts if (c.market_id, c.product) != (market_id, product)]
        if level != NO_CUT:
            rest.append(CutChoice(market_id, product, level))
        return replace(self, cuts=tuple(sorted(rest, key=lambda c: (c.market_id, c.product))))

    def brand(self, owner_id: int, market_id: int, product: str) -> Brand | None:
        key = (owner_id, market_id, product)
        return next((b for b in self.brands if b.key == key), None)

    def put_brand(self, brand: Brand) -> MarketQuality:
        rest = [b for b in self.brands if b.key != brand.key]
        rest.append(brand)
        return replace(self, brands=tuple(sorted(rest, key=lambda b: b.key)))

    def sale(self, market_id: int, product: str) -> SaleMonth | None:
        return next(
            (s for s in self.sales if (s.market_id, s.product) == (market_id, product)), None
        )

    def put_sale(self, sale: SaleMonth) -> MarketQuality:
        key = (sale.market_id, sale.product)
        rest = [s for s in self.sales if (s.market_id, s.product) != key]
        rest.append(sale)
        return replace(self, sales=tuple(sorted(rest, key=lambda s: (s.market_id, s.product))))

    def harm_of(self, market_id: int) -> Harm:
        return next((h for h in self.harm if h.market_id == market_id), Harm(market_id))

    def put_harm(self, harm: Harm) -> MarketQuality:
        rest = [h for h in self.harm if h.market_id != harm.market_id]
        rest.append(harm)
        return replace(self, harm=tuple(sorted(rest, key=lambda h: h.market_id)))

    def agency_part(self, product: str) -> int:
        return next((bp for p, bp in self.agency_parts if p == product), 0)

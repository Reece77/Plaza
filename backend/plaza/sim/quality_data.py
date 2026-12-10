"""The `market_quality` section of balance.yaml (PL-M7d; spec 6.2, 6.3 and 14; TST ADR-0008).

A cut level is a number with outcomes (ADR PL-0008 and the brief's content rules): the extra
lots sold from the lots delivered to a market, and the quality taken off the lots sold. Brand
reputation and the market harm index are held in basis points 0-10,000 and shown only as
bands. Every number is a balance-tuned fiction in abstract lots and a placeholder (A).
"""

from __future__ import annotations

from typing import Final, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

BP: Final = 10_000  # tunable-exempt: basis points in one, and the top of each index
BANDS: Final = 5  # tunable-exempt: five bands for reputation and for harm (brief questions 4, 6)

type CutLevel = Literal["none", "light", "standard", "heavy"]
CUT_LEVELS: Final[tuple[CutLevel, ...]] = ("none", "light", "standard", "heavy")
NO_CUT: Final[CutLevel] = "none"
HEAVY: Final[CutLevel] = "heavy"


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class CutTerms(_Strict):
    lots_bp: int = Field(ge=0, le=BP)  # extra lots sold, of the lots delivered to the market
    quality_drop_bp: int = Field(ge=0, le=BP)  # quality taken off the lots sold


class ReputationTerms(_Strict):
    start_bp: int = Field(ge=0, le=BP)  # every reputation at New game and on an older save
    neutral_bp: int = Field(gt=0, lt=BP)  # the reputation whose factors are 1.0
    drift_bp: int = Field(ge=0, le=BP)  # share of the gap to the quality sold closed a month
    price_span_bp: int = Field(ge=0, lt=BP)  # the price factor's swing at 0 and at 10,000
    demand_span_bp: int = Field(ge=0, lt=BP)  # the demand factor's swing at 0 and at 10,000
    bands: tuple[int, int, int, int]  # lower bounds of weak, fair, good and strong

    @model_validator(mode="after")
    def _bands(self) -> Self:
        if list(self.bands) != sorted(self.bands) or not 0 < self.bands[0] <= self.bands[-1] < BP:
            raise ValueError("market_quality.reputation.bands must rise within 1..9,999")
        return self


class HarmTerms(_Strict):
    from_ym: tuple[int, int]  # the first month heavy cuts of an opioid raise harm
    rise_bp: int = Field(ge=0, le=BP)  # a month, at heavy-cut lots equal to the opioid demand
    decay_bp: int = Field(ge=0, le=BP)  # share of the index lost a month
    bands: tuple[int, int, int, int]  # lower bounds of raised, high, severe and extreme
    press_bp: int = Field(ge=0)  # press attention added a month at harm 100
    site_heat_bp: int = Field(ge=0)  # site heat a month at harm 100 and the whole heavy-cut share
    level_max_bp: int = Field(ge=0, le=BP)  # the agency's level added at harm 100 (December)

    @model_validator(mode="after")
    def _check(self) -> Self:
        if not 1 <= self.from_ym[1] <= 12:  # tunable-exempt: months in a year
            raise ValueError("market_quality.harm.from_ym: month must be 1..12")
        if list(self.bands) != sorted(self.bands) or not 0 < self.bands[0] <= self.bands[-1] < BP:
            raise ValueError("market_quality.harm.bands must rise within 1..9,999")
        return self


class QualityBalance(_Strict):
    enabled: bool  # false: cuts read as none, and reputation and harm feed nothing
    cut_levels: dict[str, CutTerms]  # exactly none, light, standard, heavy
    reputation: ReputationTerms
    harm: HarmTerms
    rivals: dict[str, CutLevel]  # a cut level by personality key (rivals.yaml)

    @model_validator(mode="after")
    def _levels(self) -> Self:
        if tuple(self.cut_levels) != CUT_LEVELS:
            raise ValueError(f"market_quality.cut_levels must be exactly {list(CUT_LEVELS)}")
        none = self.cut_levels[NO_CUT]
        if none.lots_bp or none.quality_drop_bp:
            raise ValueError("market_quality.cut_levels.none must change nothing")
        prev = none
        for key in CUT_LEVELS[1:]:
            cur = self.cut_levels[key]
            if cur.lots_bp < prev.lots_bp or cur.quality_drop_bp < prev.quality_drop_bp:
                raise ValueError(f"market_quality.cut_levels.{key} must not be below the last")
            prev = cur
        return self

    def cut(self, level: str) -> CutTerms:
        return self.cut_levels[level if self.enabled else NO_CUT]

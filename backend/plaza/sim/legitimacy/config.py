"""The `legitimacy` section of balance.yaml (PL-M19; ADR PL-0018). Every number is a
balance-tuned fiction; nothing here says how a business is examined or how value moves
(ADR PL-0008)."""

from __future__ import annotations

from typing import Final, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

BP: Final = 10_000  # tunable-exempt: basis points in one


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class ScrutinyEra(_Strict):
    """From January of `from_year`, the group's scrutiny is multiplied by `scrutiny_bp`."""

    from_year: int
    scrutiny_bp: int = Field(ge=BP)


class ScrutinyBalance(_Strict):
    nearness_extra_bp: int = Field(ge=0)
    finding_floor_bp: int = Field(ge=0, le=BP)
    eras: tuple[ScrutinyEra, ...] = Field(min_length=1)
    bands: tuple[int, int, int]

    @model_validator(mode="after")
    def _check(self) -> Self:
        years = [e.from_year for e in self.eras]
        if years != sorted(set(years)):
            raise ValueError("legitimacy.scrutiny.eras must rise by from_year")
        if list(self.bands) != sorted(self.bands):
            raise ValueError("legitimacy.scrutiny.bands must rise")
        return self

    def era_bp(self, year: int) -> int:
        found = BP
        for era in self.eras:
            if year >= era.from_year:
                found = era.scrutiny_bp
        return found


class TraceBalance(_Strict):
    base_bp: int = Field(ge=0, le=BP)
    per_level_bp: int = Field(ge=0)
    window_years: int = Field(ge=1)
    seized_bp: int = Field(ge=1, le=BP)
    bands: tuple[int, int, int]

    @model_validator(mode="after")
    def _check(self) -> Self:
        if list(self.bands) != sorted(self.bands):
            raise ValueError("legitimacy.trace.bands must rise")
        return self


class ScorePart(_Strict):
    """`points` for each `per` of the part's quantity, up to `cap`."""

    points: int = Field(ge=0)
    per: int = Field(ge=1)
    cap: int = Field(ge=0)


class ScoreBalance(_Strict):
    revenue: ScorePart
    territory: ScorePart
    survival: ScorePart
    clean_wealth: ScorePart
    legacy: ScorePart
    wealth_retained: ScorePart
    since_last_case: ScorePart


class LegitimacyBalance(_Strict):
    threshold_cents: int = Field(ge=1)
    clean_months: int = Field(ge=1)
    review_months: int = Field(ge=1)
    wait_months: int = Field(ge=0)
    build_months: int = Field(ge=1)
    season_months: int = Field(ge=0)
    level_return_bp: tuple[int, ...] = Field(min_length=1)
    scrutiny: ScrutinyBalance
    trace: TraceBalance
    score: ScoreBalance

    @model_validator(mode="after")
    def _check(self) -> Self:
        if any(not 0 <= r <= BP for r in self.level_return_bp):
            raise ValueError("legitimacy.level_return_bp: each lies in 0-10,000")
        if list(self.level_return_bp) != sorted(self.level_return_bp, reverse=True):
            raise ValueError("legitimacy.level_return_bp: each level returns no more than the last")
        return self

    @property
    def max_level(self) -> int:
        return 1 + len(self.level_return_bp)

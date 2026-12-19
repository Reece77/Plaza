"""The generated years' data (PL-M13 sub-task 5; ADR PL-0019): `world_cycles.yaml`.

From `first_year` to `last_year` the world's events are generated from seeded cycles, never
dated: each kind has a yearly chance, a cooldown, title variants and an effect on the agency
(and, for a passing legalisation debate, a step down in a product's demand). Every number is
data, tagged [A] in the file; PL-M20 tunes them. Titles name no real person, office, statute,
party, organisation or country (`tests/unit/test_world_cycles.py` lints them): enforcement is
the game's fictional agency, written `{agency}`, and a precursor control names its product as
`{product}`.
"""

from __future__ import annotations

from typing import Final, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from plaza.sim.world_data import CAPABILITY_KEYS, LevelChange

BP: Final = 10_000  # tunable-exempt: basis points in a whole
MONTHS: Final = 12  # tunable-exempt: the calendar

type Group = Literal["enforcement", "precursor", "legalisation", "technology"]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class ProductPick(_Strict):
    product: str
    weight_bp: int = Field(gt=0, le=BP)


class CycleEffect(_Strict):
    """What an entry does to the agency, as a dated shock's response does (PL-M5b)."""

    budget_bp: int = 0
    pressure_bp: int = Field(default=0, ge=0, le=BP)
    points: dict[str, int] = Field(default_factory=dict)
    levels: tuple[LevelChange, ...] = ()
    pick_by_bp: int = 0  # the level change for one product drawn from the kind's `pick`

    @model_validator(mode="after")
    def _caps(self) -> Self:
        for cap in self.points:
            if cap not in CAPABILITY_KEYS:
                raise ValueError(f"unknown capability {cap!r}")
        return self


class DemandStep(_Strict):
    """A passing debate's step: the product's demand falls by `annual_decline_bp` a year,
    compounding, for `years` years from the next January."""

    product: str
    annual_decline_bp: int = Field(gt=0, lt=BP)
    years: int = Field(gt=0)


class CycleKind(_Strict):
    key: str
    group: Group
    first_year: int  # the first year the kind may start
    chance_bp: int = Field(ge=0, le=BP)  # the chance it starts in an eligible year
    cooldown_years: int = Field(ge=0)  # whole years after its end before it may start again
    once: bool = False  # starts at most once (a technology era)
    lasts_years: int = Field(default=0, ge=0)  # 0: no end entry; else an end entry this later
    variants: tuple[str, ...] = Field(min_length=1)  # titles when it starts (or passes)
    fail_variants: tuple[str, ...] = ()  # titles when a debate fails
    end_variants: tuple[str, ...] = ()  # titles when a lasting kind ends
    effect: CycleEffect = CycleEffect()
    end_effect: CycleEffect = CycleEffect()
    pick: tuple[ProductPick, ...] = ()  # one product drawn by weight (precursor controls)
    passes_bp: int | None = Field(default=None, ge=0, le=BP)  # a debate's chance to pass
    demand: DemandStep | None = None  # a passing debate's step

    @model_validator(mode="after")
    def _shape(self) -> Self:
        if self.lasts_years and not self.end_variants:
            raise ValueError(f"cycle {self.key}: a lasting kind needs end_variants")
        if not self.lasts_years and self.end_variants:
            raise ValueError(f"cycle {self.key}: end_variants need lasts_years")
        if (self.passes_bp is None) != (not self.fail_variants):
            raise ValueError(f"cycle {self.key}: passes_bp and fail_variants go together")
        if self.demand is not None and self.passes_bp is None:
            raise ValueError(f"cycle {self.key}: a demand step belongs to a debate")
        if bool(self.pick) != bool(self.effect.pick_by_bp):
            raise ValueError(f"cycle {self.key}: pick and effect.pick_by_bp go together")
        if self.pick and sum(p.weight_bp for p in self.pick) != BP:
            raise ValueError(f"cycle {self.key}: pick weights must sum to 10,000 bp")
        return self


class WorldCycles(_Strict):
    first_year: int
    last_year: int
    notice: str  # January of first_year: the generated years are not predictions
    kinds: tuple[CycleKind, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def _span(self) -> Self:
        if self.last_year < self.first_year:
            raise ValueError("world cycles: last_year before first_year")
        keys = [k.key for k in self.kinds]
        if len(set(keys)) != len(keys):
            raise ValueError("world cycles: duplicate kind key")
        for kind in self.kinds:
            if kind.first_year < self.first_year:
                raise ValueError(f"cycle {kind.key}: starts before the generated years")
        return self

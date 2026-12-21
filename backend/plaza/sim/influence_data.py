"""Influence's data (PL-M16 sub-task 1; ADR PL-0016; spec 13.5).

`influence.yaml` holds the four institution types: their labels, the plaza kinds where each
exists and the odds keys each lowers, and the level labels. `balance.yaml`'s `influence`
section holds every tunable number: points and levels, build and decay, cost, each relief and
its cap, the resets, informant risk, exposure and what an exposed line costs.

An institution type is an abstract game category tied to no country, government, body,
office or rank (PL-0008 section 3). Reach is the organisation's quantity in a plaza; no text
says that an institution or official acted (`tests/unit/test_influence_data.py` lints every
label).
"""

from __future__ import annotations

from typing import Final, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator
from simcore.people.config import KEY_PATTERN

BP: Final = 10_000  # tunable-exempt: basis points in a whole

# The odds keys reach lowers (ADR PL-0016 section 2).
type ReliefKey = Literal[
    "case_discovery", "raid_equipment", "raid_arrests", "heat_relief", "seizure",
    "case_late", "case_early",
]  # fmt: skip
RELIEF_KEYS: Final[tuple[ReliefKey, ...]] = (
    "case_discovery",
    "raid_equipment",
    "raid_arrests",
    "heat_relief",
    "seizure",
    "case_late",
    "case_early",
)
PLAZA_KINDS: Final = ("district", "port", "corridor", "crossing")  # plazas.yaml's kinds


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Institution(_Strict):
    key: str = Field(pattern=KEY_PATTERN)
    label: str = Field(min_length=1)
    kinds: tuple[str, ...] = Field(min_length=1)  # plaza kinds where it exists
    lowers: tuple[ReliefKey, ...] = Field(min_length=1)
    summary: str = Field(min_length=1)  # the Influence screen's line on what it lowers


class InfluenceFile(_Strict):
    """`influence.yaml`."""

    institutions: tuple[Institution, ...] = Field(min_length=1)
    level_labels: tuple[str, ...] = Field(min_length=2)  # level 0 to the top level

    @model_validator(mode="after")
    def _check(self) -> Self:
        keys = [i.key for i in self.institutions]
        if len(set(keys)) != len(keys):
            raise ValueError("influence: institution keys must be unique")
        for inst in self.institutions:
            unknown = sorted(set(inst.kinds) - set(PLAZA_KINDS))
            if unknown:
                raise ValueError(f"influence.{inst.key}: unknown plaza kinds {unknown}")
        lowered = [k for i in self.institutions for k in i.lowers]
        if len(set(lowered)) != len(lowered):
            raise ValueError("influence: each odds key is lowered by one institution only")
        return self

    def institution(self, key: str) -> Institution | None:
        return next((i for i in self.institutions if i.key == key), None)

    def index_of(self, key: str) -> int:
        """The institution's index in data order: part of row 44's key (ADR PL-0016)."""
        return [i.key for i in self.institutions].index(key)

    def lowered_by(self, relief: str) -> Institution:
        return next(i for i in self.institutions if relief in i.lowers)


class ReliefTerm(_Strict):
    """One odds key's relief: `per_level_bp` a level of reach, never past `cap_bp` (the
    `odds_relief` effect's clamp). `from_level`: the first level that gives any."""

    per_level_bp: int = Field(ge=0, le=BP)
    cap_bp: int = Field(ge=0, le=BP)
    from_level: int = Field(default=1, ge=1)

    def at(self, level: int) -> int:
        if level < self.from_level:
            return 0
        return min(self.cap_bp, self.per_level_bp * level)


class ResetBalance(_Strict):
    cycle: dict[str, int]  # institution -> bp of points lost when a political cycle begins
    shock: dict[str, int]  # institution -> bp of points lost in an enforcement shock's month
    shock_pressure_line_bp: int = Field(ge=1, le=BP)

    @model_validator(mode="after")
    def _shares(self) -> Self:
        for share in (*self.cycle.values(), *self.shock.values()):
            if not 0 <= share <= BP:
                raise ValueError("influence.reset: shares must lie in 0-10,000")
        return self


class TurnBalance(_Strict):
    """Informant risk: the chance a month a line turns (ADR PL-0016 section 4)."""

    per_level_bp: dict[str, int]  # institution -> bp a level, before the agency's programmes
    divisor: int = Field(ge=1)
    max_bp: int = Field(ge=0, le=BP)
    intel_bp: int = Field(ge=0, le=BP)  # intel a month a turned line gives on each target


class ExposureBalance(_Strict):
    per_level_bp: dict[str, int]  # institution -> exposure value a level
    scale_bp: int = Field(ge=0, le=BP)  # the month's chance = value x namers x scale / BP
    max_bp: int = Field(ge=0, le=BP)


class ExposedBalance(_Strict):
    pressure_bp: int = Field(ge=0, le=BP)
    press_bp: int = Field(ge=0, le=BP)
    intel_bp: int = Field(ge=0, le=BP)


class BandsBalance(_Strict):
    """Display bands: a value at or above a threshold reads that band's label."""

    labels: tuple[str, ...] = Field(min_length=2)
    exposure_bp: tuple[int, ...]  # thresholds for labels[1:], ascending
    risk_bp: tuple[int, ...]  # thresholds for labels[1:], ascending (a month's turn chance)

    @model_validator(mode="after")
    def _check(self) -> Self:
        for name, th in (("exposure_bp", self.exposure_bp), ("risk_bp", self.risk_bp)):
            if len(th) != len(self.labels) - 1 or list(th) != sorted(th) or th[0] <= 0:
                raise ValueError(f"influence.bands.{name}: one ascending positive threshold a band")
        return self


class InfluenceBalance(_Strict):
    points_per_level: int = Field(ge=1)
    max_level: int = Field(ge=1)
    build_bp: int = Field(ge=1, le=BP)
    decay_bp: int = Field(ge=1, le=BP)
    cooldown_months: int = Field(ge=0)
    cost_cents: dict[str, int]  # institution -> a level a month at trade 10,000
    relief: dict[ReliefKey, ReliefTerm]
    extradition_courts_bp: int = Field(ge=0, le=BP)
    reset: ResetBalance
    turn: TurnBalance
    exposure: ExposureBalance
    exposed: ExposedBalance
    bands: BandsBalance

    @model_validator(mode="after")
    def _check(self) -> Self:
        if self.points_per_level * self.max_level != BP:
            raise ValueError("influence: points_per_level x max_level must be 10,000")
        if sorted(self.relief) != sorted(RELIEF_KEYS):
            raise ValueError("influence.relief: one term for every odds key")
        for key, term in self.relief.items():
            if term.cap_bp < term.per_level_bp:
                raise ValueError(f"influence.relief.{key}: the cap is below one level's relief")
        if any(c < 0 for c in self.cost_cents.values()):
            raise ValueError("influence.cost_cents: costs are not negative")
        return self

    def level_of(self, points: int) -> int:
        return min(self.max_level, max(0, points) // self.points_per_level)

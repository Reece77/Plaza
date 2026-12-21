"""The family's data (PL-M18; ADR PL-0021): `balance.yaml`'s `family` section. Ported as
PATTERN from Partner Track `backend/ptk/sim/family/` at `0bf57f6` and Tech Startup Tycoon
`backend/tst/sim/family/config.py` (TST formulas.md 45.1, 45.2, 45.4, 45.5), cut to adults.
Every number is a balance-tuned fiction (ADR PL-0008)."""

from __future__ import annotations

from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

SETTINGS: Final = ("none", "partner", "partner_children")  # New game's family setting
type Setting = Literal["none", "partner", "partner_children"]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Span(_Strict):
    lo: int = Field(ge=0)
    hi: int = Field(ge=0)

    @model_validator(mode="after")
    def _order(self) -> Span:
        if self.lo > self.hi:
            raise ValueError("a span's lo is above its hi")
        return self


class BondBalance(_Strict):
    start: float = Field(ge=0, le=100)
    neutral_time: int = Field(ge=1)
    step: float = Field(ge=0)
    burnout: float = Field(ge=0)


class SeparationBalance(_Strict):
    below: float = Field(ge=0, le=100)
    months: int = Field(ge=1)
    share_bp: int = Field(ge=0, le=10_000)


class RivalPressureBalance(_Strict):
    chance_bp: int = Field(ge=0, le=10_000)
    stress: float = Field(ge=0)
    relationship: float = Field(ge=0)
    confidence: float = Field(ge=0)


class AgencyTraceBalance(_Strict):
    chance_bp: int = Field(ge=0, le=10_000)
    share_bp: int = Field(ge=0, le=10_000)


class HeirBalance(_Strict):
    role: str = Field(min_length=1)
    rank: str = Field(min_length=1)
    own_way_months: int = Field(ge=1)
    bonus: float = Field(ge=0)
    nepotism_shock: float = Field(ge=0)
    readiness_bands: tuple[float, float, float]  # developing, ready, strong
    rank_points: float = Field(ge=0)
    year_points: float = Field(ge=0)
    max_years: int = Field(ge=0)


class FamilyBalance(_Strict):
    adult_age: int = Field(ge=18)  # ADR PL-0008 section 4: never below 18
    partner_age_sd: float = Field(ge=0)
    partner_min_age: int = Field(ge=18)
    start_children: Span
    child_gap_years: int = Field(ge=18)  # the youngest a leader is at a child's birth
    meet_rate_bp: int = Field(ge=0, le=10_000)  # a year
    meet_ages: Span
    meet_stress_max: float = Field(ge=0, le=100)
    birth_rate_bp: int = Field(ge=0, le=10_000)  # a year
    birth_partner_max_age: int = Field(ge=18)
    max_children: int = Field(ge=0)
    bond: BondBalance
    separation: SeparationBalance
    rival_pressure: RivalPressureBalance
    agency_trace: AgencyTraceBalance
    heir: HeirBalance

    @model_validator(mode="after")
    def _check(self) -> FamilyBalance:
        if self.start_children.hi > self.max_children:
            raise ValueError("family.start_children.hi is above max_children")
        if not self.heir.readiness_bands[0] <= self.heir.readiness_bands[1]:
            raise ValueError("family.heir.readiness_bands must rise")
        if not self.heir.readiness_bands[1] <= self.heir.readiness_bands[2]:
            raise ValueError("family.heir.readiness_bands must rise")
        return self


# --- family.yaml ------------------------------------------------------------------------------

RELATIONS: Final = ("partner", "child", "former_partner", "late_partner")
# The family's outcome lines (their text is in `plaza.api.leader_routes.TEMPLATES`). A birth and
# a minor have none: a child first appears as an adult heir (ADR PL-0021 section 6).
LINE_KINDS: Final = (
    "family_partner_met",
    "family_partner_left",
    "family_heir_of_age",
    "family_heir_joined",
    "family_heir_own_way",
    "family_rival_pressure",
    "family_agency_trace",
)


class SettingDef(_Strict):
    key: Setting
    label: str
    explain: str


class RelationDef(_Strict):
    key: str
    label: str

    @model_validator(mode="after")
    def _known(self) -> RelationDef:
        if self.key not in RELATIONS:
            raise ValueError(f"unknown relation {self.key!r}")
        return self


class LineDef(_Strict):
    key: str
    template: str  # the inbox line's template key

    @model_validator(mode="after")
    def _known(self) -> LineDef:
        if self.key not in LINE_KINDS:
            raise ValueError(f"unknown family line kind {self.key!r}")
        return self


class FamilyFile(_Strict):
    """`family.yaml`: New game's settings, the relations shown, and the outcome lines."""

    settings: tuple[SettingDef, ...]
    relations: tuple[RelationDef, ...]
    lines: tuple[LineDef, ...]

    @model_validator(mode="after")
    def _complete(self) -> FamilyFile:
        if tuple(s.key for s in self.settings) != SETTINGS:
            raise ValueError(f"family settings must be {SETTINGS} in that order")
        if sorted(r.key for r in self.relations) != sorted(RELATIONS):
            raise ValueError("family relations must define every relation once")
        if sorted(x.key for x in self.lines) != sorted(LINE_KINDS):
            raise ValueError("family lines must define every line kind once")
        return self

    def setting(self, key: str) -> SettingDef:
        return next(s for s in self.settings if s.key == key)

    def relation(self, key: str) -> RelationDef:
        return next(r for r in self.relations if r.key == key)

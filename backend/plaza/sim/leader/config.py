"""The leader's life's data (PL-M18; ADR PL-0021): `leader.yaml` (the persona's traits, their
sources and effects, and the lifestyle and protection levels) and `balance.yaml`'s `leader` and
`dynasty` sections. Ported as PATTERN from Partner Track `backend/ptk/sim/founder/config.py` at
`0bf57f6` (TST formulas.md 32.1 and 32.4, in Plaza's terms). Every number is a balance-tuned
fiction (ADR PL-0008)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator
from simcore.people.config import KEY_PATTERN

# The four public traits in their fixed order (PL-M18 question 3).
TRAITS: Final = ("feared", "respected", "reckless", "discreet")
TRAIT_MAX: Final = 100.0  # tunable-exempt: traits run 0-100
STRESS_MAX: Final = 100.0  # tunable-exempt: strain runs 0-100 (sim-core)

# The monthly conditions a persona source may name; each is read in `plaza.sim.leader.persona`.
SOURCE_KINDS: Final = (
    "harsh_tribute",  # a tribute rule above the council's start rate
    "fair_tribute",  # a tribute rule below it
    "members_expelled",  # members expelled or cut out this month
    "pay_below_market",  # the pay policy lags the market
    "pay_above_market",  # the pay policy leads the market
    "war_started",  # a war the organisation started is running
    "lavish_living",  # the lavish lifestyle
    "modest_living",  # the modest lifestyle
    "over_plausible",  # a front planned above its plausible laundering
    "org_heat_severe",  # the organisation's heat severe or worse
    "low_personal_heat",  # the leader's own heat in the low band
    "push_on",  # the player pushed on through a burnout (an action's one-off source)
)
EFFECT_KINDS: Final = ("confidence", "control", "heat")
LIFESTYLES: Final = ("modest", "comfortable", "lavish")
PROTECTIONS: Final = ("none", "some", "full")


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


# --- leader.yaml -------------------------------------------------------------------------


class TraitDef(_Strict):
    key: Literal["feared", "respected", "reckless", "discreet"]
    label: str = Field(min_length=1)
    words: str = Field(min_length=1)  # how the leader is known once this trait leads
    explain: str = Field(min_length=1)


class SourceDef(_Strict):
    key: str = Field(pattern=KEY_PATTERN)
    trait: Literal["feared", "respected", "reckless", "discreet"]
    points: float = Field(gt=0)  # trait points a month the condition holds (once, for push_on)
    cap: float = Field(gt=0)  # the most this source adds in one campaign year
    label: str = Field(min_length=1)  # the cause's words on the Leader screen

    @model_validator(mode="after")
    def _known(self) -> SourceDef:
        if self.key not in SOURCE_KINDS:
            raise ValueError(f"leader.yaml source {self.key!r} is not one the engine reads")
        return self


class EffectDef(_Strict):
    trait: Literal["feared", "respected", "reckless", "discreet"]
    effect: Literal["confidence", "control", "heat"]
    size: float  # confidence points, control basis points or heat basis points a month
    label: str = Field(min_length=1)


class LifestyleDef(_Strict):
    key: Literal["modest", "comfortable", "lavish"]
    label: str = Field(min_length=1)
    cost_cents: int = Field(ge=0)  # a month, from the leader's account
    stress: float  # points a month added to the leader's stress (negative: relief)


class ProtectionDef(_Strict):
    key: Literal["none", "some", "full"]
    label: str = Field(min_length=1)
    cost_cents: int = Field(ge=0)  # a month, from the leader's account
    pressure_bp: int = Field(ge=0, le=10_000)  # family pressure's effects are scaled by this
    risk_bp: int = Field(ge=0, le=10_000)  # the risk-death chance is scaled by this


class LeaderFile(_Strict):
    traits: tuple[TraitDef, ...] = Field(min_length=4, max_length=4)
    sources: tuple[SourceDef, ...] = Field(min_length=1)
    effects: tuple[EffectDef, ...] = ()
    lifestyles: tuple[LifestyleDef, ...] = Field(min_length=3, max_length=3)
    protections: tuple[ProtectionDef, ...] = Field(min_length=3, max_length=3)

    @model_validator(mode="after")
    def _check(self) -> LeaderFile:
        if tuple(t.key for t in self.traits) != TRAITS:
            raise ValueError(f"leader.yaml traits must be {list(TRAITS)}, in that order")
        keys = [s.key for s in self.sources]
        if len(keys) != len(set(keys)):
            raise ValueError("leader.yaml sources repeat a key")
        if tuple(x.key for x in self.lifestyles) != LIFESTYLES:
            raise ValueError(f"leader.yaml lifestyles must be {list(LIFESTYLES)}")
        if tuple(x.key for x in self.protections) != PROTECTIONS:
            raise ValueError(f"leader.yaml protections must be {list(PROTECTIONS)}")
        return self

    def trait(self, key: str) -> TraitDef:
        return next(t for t in self.traits if t.key == key)

    def source(self, key: str) -> SourceDef | None:
        return next((s for s in self.sources if s.key == key), None)

    def lifestyle(self, key: str) -> LifestyleDef:
        return next(x for x in self.lifestyles if x.key == key)

    def protection(self, key: str) -> ProtectionDef:
        return next(x for x in self.protections if x.key == key)


# --- balance.yaml: leader ------------------------------------------------------------------


class EnergyBalance(_Strict):
    per_month: int = Field(ge=1)
    burnout_cut_bp: int = Field(ge=0, le=10_000)
    sitdown: int = Field(ge=0)
    bring_in: int = Field(ge=0)
    ground: int = Field(ge=0)
    family_time_max: int = Field(ge=0)
    family_time_default: int = Field(ge=0)

    @model_validator(mode="after")
    def _check(self) -> EnergyBalance:
        if self.family_time_default > self.family_time_max:
            raise ValueError("leader.energy.family_time_default is above family_time_max")
        if self.family_time_max >= self.per_month:
            raise ValueError("leader.energy.family_time_max must leave energy for the month")
        return self


class StressBalance(_Strict):
    comfort_share_bp: int = Field(ge=0, le=10_000)
    energy_load: float = Field(ge=0)
    heat_from_band: int = Field(ge=0, le=4)
    heat_band: float = Field(ge=0)
    org_heat_from_band: int = Field(ge=0, le=4)  # PL-M20b: the organisation's heat band
    org_heat_band: float = Field(ge=0)
    case: float = Field(ge=0)
    war: float = Field(ge=0)
    low_confidence: float = Field(ge=0)
    critical_event: float = Field(ge=0)
    family_calm: float = Field(ge=0)
    rest: float = Field(ge=0)
    push_on: float = Field(ge=0)


class PersonaBalance(_Strict):
    start: float = Field(ge=0, le=TRAIT_MAX)
    lean: float = Field(ge=0, le=TRAIT_MAX)
    drift: float = Field(ge=0)
    threshold: float = Field(ge=0, le=TRAIT_MAX)
    top_lead: float = Field(ge=0)
    causes_kept: int = Field(ge=1)
    inherit_share: float = Field(ge=0, le=1)


class MortalityBalance(_Strict):
    from_age: int = Field(ge=1)
    table: Mapping[int, float] = Field(min_length=1)  # age -> yearly chance, the band from it
    mult: float = Field(ge=0)
    stress_lo: float = Field(gt=0)
    stress_hi: float = Field(gt=0)
    family_relief: float = Field(ge=0, lt=1)

    @model_validator(mode="after")
    def _check(self) -> MortalityBalance:
        if any(not 0 <= q <= 1 for q in self.table.values()):
            raise ValueError("leader.mortality.table chances must lie in 0-1")
        if min(self.table) > self.from_age:
            raise ValueError("leader.mortality.table must start at or below from_age")
        return self

    def chance(self, age: int) -> float:
        """The table's yearly chance for `age`: the band of the highest age at or below it."""
        at = [a for a in self.table if a <= age]
        return 0.0 if not at else self.table[max(at)]


class RiskBalance(_Strict):
    # the personal heat band index (4 extreme) from which, in a war, the leader is warned
    band: int = Field(ge=1, le=4)
    death_bp: int = Field(ge=0, le=10_000)
    ground_months: int = Field(ge=1)
    ground_share_bp: int = Field(ge=0, le=10_000)


class LeaderBalance(_Strict):
    energy: EnergyBalance
    stress: StressBalance
    persona: PersonaBalance
    default_lifestyle: Literal["modest", "comfortable", "lavish"]
    default_protection: Literal["none", "some", "full"]
    mortality: MortalityBalance
    risk: RiskBalance
    burnout_share_bp: int = Field(ge=0, le=10_000)


class DynastyBalance(_Strict):
    campaign_turns: int = Field(ge=1)  # the dynasty campaign's months from the start


__all__ = [
    "DynastyBalance",
    "LeaderBalance",
    "LeaderFile",
]

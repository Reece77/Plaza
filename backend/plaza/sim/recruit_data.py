"""Pydantic schemas for PL-M1b's balance sections: regions, pay, hiring, channels, morale and
desertion (spec 5.3-5.6; PL-M1b brief, sub-task 2).

Each satisfies the `simcore.hiring` protocol its section feeds (`RecruitingTerms`,
`ChannelTerms`, `MoraleSettings`, `ResignTerms`), checked statically by `_protocols_hold`.
Money is integer cents; rates and indexes are basis points. Every number is unchanged at
PL-M10: no v1 target reads it.
"""

from __future__ import annotations

from typing import Final

from pydantic import BaseModel, ConfigDict, Field, model_validator
from simcore.kernel.money import BP_DENOMINATOR
from simcore.people.config import REVEAL_ACTIONS

FULL_BP: Final = BP_DENOMINATOR  # tunable-exempt: 100%


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class RegionDef(_Strict):
    id: int = Field(gt=0)  # a payroll place: never 0 (sim-core's home place)
    zone: str
    pay_index_bp: int = Field(gt=0)


class RegionsBalance(_Strict):
    home: str
    zones: tuple[RegionDef, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def _check(self) -> RegionsBalance:
        ids = [r.id for r in self.zones]
        zones = [r.zone for r in self.zones]
        if len(set(ids)) != len(ids) or len(set(zones)) != len(zones):
            raise ValueError("regions: ids and zones must be unique")
        if self.home not in zones:
            raise ValueError(f"regions.home {self.home!r} is not a region")
        return self

    def by_zone(self, zone: str) -> RegionDef:
        for r in self.zones:
            if r.zone == zone:
                return r
        raise KeyError(zone)

    def by_id(self, region_id: int) -> RegionDef:
        for r in self.zones:
            if r.id == region_id:
                return r
        raise KeyError(region_id)

    @property
    def home_id(self) -> int:
        return self.by_zone(self.home).id


class PayBalance(_Strict):
    rank_rate_cents: dict[str, int]
    role_factor_bp: dict[str, int]
    round_to_cents: int = Field(gt=0)
    policy_limits_bp: tuple[int, int]
    informant_floor_bp: int = Field(gt=0, le=FULL_BP)
    informant_drift: float = Field(ge=0)

    @model_validator(mode="after")
    def _check(self) -> PayBalance:
        if any(v <= 0 for v in self.rank_rate_cents.values()):
            raise ValueError("pay.rank_rate_cents must be positive")
        if any(v <= 0 for v in self.role_factor_bp.values()):
            raise ValueError("pay.role_factor_bp must be positive")
        lo, hi = self.policy_limits_bp
        if not 0 < lo < FULL_BP < hi:
            raise ValueError("pay.policy_limits_bp must be [lag floor < 10000 < lead cap]")
        return self

    def role_factor(self, role: str) -> int:
        return self.role_factor_bp.get(role, FULL_BP)


class BandLoHi(_Strict):
    lo: float
    hi: float

    @model_validator(mode="after")
    def _ordered(self) -> BandLoHi:
        if self.lo > self.hi:
            raise ValueError("band lo must not exceed hi")
        return self


class OfferBalance(_Strict):
    w_salary: float
    w_fit: float
    w_risk: float
    k: float = Field(gt=0)
    threshold: float


class AskBalance(_Strict):
    noise_sd: float = Field(ge=0)
    round_to_cents: int = Field(gt=0)
    tier_bp: dict[str, int]


class HiringBalance(_Strict):
    """sim-core's `RecruitingTerms`, plus the rank mix of recruits."""

    candidate_shelf_turns: int = Field(gt=0)
    retire_after_months: int = Field(ge=0)  # sim-core 0.5's retire_unhired (PL-M4)
    lowball_ratio: float = Field(gt=0, le=1)
    hint_bands: BandLoHi
    offer: OfferBalance
    pitch_per_recruiting: float  # per point of the sponsor's charisma above 10
    ask: AskBalance
    rank_mix: dict[str, float] = Field(min_length=1)

    @model_validator(mode="after")
    def _check(self) -> HiringBalance:
        if any(w < 0 for w in self.rank_mix.values()) or not any(
            w > 0 for w in self.rank_mix.values()
        ):
            raise ValueError("hiring.rank_mix needs a positive weight and none negative")
        return self


class ChannelDef(_Strict):
    """sim-core's `ChannelTerms`, plus the role a channel's sponsor must hold."""

    size: BandLoHi
    knowledge: tuple[str, ...] = ()
    role: str | None = None  # None: any member may sponsor
    sociability_threshold: float | None = None
    sociability_bonus: int = 0

    @model_validator(mode="before")
    @classmethod
    def _size(cls, raw: object) -> object:
        if isinstance(raw, dict) and isinstance(raw.get("size"), list | tuple):
            lo, hi = raw["size"]
            raw = {**raw, "size": {"lo": lo, "hi": hi}}
        return raw

    @model_validator(mode="after")
    def _check(self) -> ChannelDef:
        if (
            self.size.lo < 1
            or self.size.lo != int(self.size.lo)
            or self.size.hi != int(self.size.hi)
        ):
            raise ValueError("a channel's size is whole recruits, at least 1")
        unknown = [k for k in self.knowledge if k not in REVEAL_ACTIONS]
        if unknown:
            raise ValueError(f"unknown knowledge actions {unknown}")
        return self


class MoraleBalance(_Strict):
    """sim-core's `MoraleSettings`, plus Plaza's fairness and leadership terms."""

    new_hire: float = Field(ge=0, le=100)
    start: float = Field(ge=0, le=100)
    target_base: float
    rate: float = Field(gt=0, le=1)
    noise_scale: float = Field(ge=0)
    pay_slope: float
    pay_min: float
    pay_max: float
    interest_per_match: float
    interest_weight_from: float
    hours_over_from: float
    hours_over_slope: float
    hours_idle_below: float
    hours_idle: float
    prospects_levels: tuple[str, ...]
    prospects_no_sponsor: float
    prospects_sponsor: float
    bonus_slope: float
    bonus_min: float
    bonus_max: float
    layoff_penalty: float
    fairness_slope: float = Field(ge=0)
    fairness_min: float = Field(le=0)
    leadership_per_point: float = Field(ge=0)
    leadership_cap: float = Field(ge=0)
    band_edges: tuple[float, float, float]  # shown bands: low, steady, high from these

    @model_validator(mode="after")
    def _bands(self) -> MoraleBalance:
        a, b, c = self.band_edges
        if not 0 < a < b < c < 100:  # tunable-exempt: morale is 0-100
            raise ValueError("morale.band_edges must rise within 0-100")
        return self


class DesertionBalance(_Strict):
    """sim-core's `ResignTerms` (desertion is its resignation roll)."""

    base_bp: float = Field(ge=0)
    morale_floor: float
    morale_divisor: float = Field(gt=0)
    loyalty_divisor: float = Field(gt=0)
    job_hopper_mult: float
    burnout_mult: float
    lifer_loyalty_floor: float
    cap_bp: float = Field(ge=0, le=FULL_BP)
    lateral_market_pull: float = Field(ge=0)


def _protocols_hold(
    hiring: HiringBalance,
    channel: ChannelDef,
    morale: MoraleBalance,
    desertion: DesertionBalance,
) -> None:
    """Static check only (mypy): the sections satisfy sim-core's hiring protocols."""
    from simcore.hiring.context import ChannelTerms, MoraleSettings, RecruitingTerms
    from simcore.hiring.formulas import ResignTerms

    _h: RecruitingTerms = hiring
    _c: ChannelTerms = channel
    _m: MoraleSettings = morale
    _d: ResignTerms = desertion

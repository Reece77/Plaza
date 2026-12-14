"""Schemas for the `territory` section of balance.yaml (PL-M3a; ADR PL-0004; TST ADR-0008).

Every number is a balance-tuned fiction (ADR PL-0008 section 2), calibrated at PL-M10 (balance.yaml
gives each tuned key's value before). Control and loyalty are integer basis points (0-10,000, shown
as 0-100); money is integer cents.
"""

from __future__ import annotations

from typing import Final, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

BP: Final = 10_000  # tunable-exempt: basis points in one


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class KindTerms(_Strict):
    """A plaza kind's norms at trade 10,000."""

    tax_cents: int = Field(gt=0)  # a month's tax at full control and the standard level
    garrison: float = Field(gt=0)  # weighted members working the plaza for full presence
    pressure_bp: int = Field(ge=0, le=BP)  # the standing pressure on control


class ControlTerms(_Strict):
    base_bp: int = Field(ge=0, le=BP)
    presence_max_bp: int = Field(ge=0, le=BP)
    spend_max_bp: int = Field(ge=0, le=BP)
    spend_half_bp: int = Field(gt=0)
    loyalty_span_bp: int = Field(ge=0, le=BP)
    drift_bp: int = Field(gt=0, le=BP)
    noise_sd_bp: int = Field(ge=0, le=BP)
    contest_below_bp: int = Field(ge=0, le=BP)
    contest_clear_bp: int = Field(ge=0, le=BP)

    @model_validator(mode="after")
    def _band(self) -> Self:
        if self.contest_clear_bp < self.contest_below_bp:
            raise ValueError("territory.control.contest_clear_bp must be at least contest_below_bp")
        return self


class LoyaltyTerms(_Strict):
    base_bp: int = Field(ge=0, le=BP)
    patronage_max_bp: int = Field(ge=0, le=BP)
    patronage_half_bp: int = Field(gt=0)
    drift_bp: int = Field(gt=0, le=BP)
    noise_sd_bp: int = Field(ge=0, le=BP)


class TaxLevel(_Strict):
    yield_bp: int = Field(ge=0)  # bp of the standard tax
    loyalty_bp: int = Field(ge=-BP, le=BP)  # points added to the loyalty target


class RoleWeights(_Strict):
    model_config = ConfigDict(extra="allow", frozen=True)
    default: float = Field(ge=0)

    def of(self, role: str) -> float:
        extra = self.model_extra or {}
        return float(extra.get(role, self.default))

    def roles(self) -> tuple[str, ...]:
        return tuple(sorted(self.model_extra or {}))

    @model_validator(mode="after")
    def _non_negative(self) -> Self:
        for key, value in (self.model_extra or {}).items():
            if not isinstance(value, int | float) or value < 0:
                raise ValueError(f"territory.role_weight.{key} must be a number >= 0")
        return self


class TerritoryBalance(_Strict):
    kinds: dict[str, KindTerms]
    start_plaza: str
    start_tax_bp: int = Field(
        gt=0
    )  # PL-M10: bp of its kind-and-trade tax base the start plaza pays
    start_control_bp: int = Field(ge=0, le=BP)
    start_loyalty_bp: int = Field(ge=0, le=BP)
    claim_control_bp: int = Field(ge=0, le=BP)
    claim_loyalty_bp: int = Field(ge=0, le=BP)
    control: ControlTerms
    loyalty: LoyaltyTerms
    role_weight: RoleWeights
    tax_levels: dict[str, TaxLevel] = Field(min_length=1)
    default_tax_level: str
    contested_yield_bp: int = Field(ge=0, le=BP)
    max_upkeep_cents: int = Field(ge=0)
    max_patronage_cents: int = Field(ge=0)
    estimate_months: int = Field(gt=0)

    @model_validator(mode="after")
    def _check(self) -> Self:
        if self.default_tax_level not in self.tax_levels:
            raise ValueError("territory.default_tax_level must be one of tax_levels")
        if self.claim_control_bp >= self.control.contest_clear_bp:
            raise ValueError("territory.claim_control_bp must start below contest_clear_bp")
        return self

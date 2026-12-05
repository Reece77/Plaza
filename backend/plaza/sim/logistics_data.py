"""The `logistics` section of balance.yaml (PL-M3c; spec 8; ADR PL-0008; TST ADR-0008).

Each route method's five ratings (routes.yaml, 1 to 5) map to numbers here: lots a month,
cash a month, cost a lot a hop, months in transit and a stored seizure risk. The path adds
hops, tolls at unaligned plazas and cuts at held ones; the crew scales capacity; flat outcome
rates decide named shipments until PL-M5 reads the stored risk (Reece's decision 4).

Every number is a balance-tuned fiction in abstract lots and cents, and a placeholder until
PL-M10. Money is integer cents; rates are basis points.
"""

from __future__ import annotations

from typing import Final, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

BP: Final = 10_000  # tunable-exempt: basis points in one

type ByRating = tuple[int, int, int, int, int]  # rating 1-5


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class RoleWeights(_Strict):
    model_config = ConfigDict(extra="allow", frozen=True)
    default: float = Field(ge=0)

    def of(self, role: str) -> float:
        extra = self.model_extra or {}
        return float(extra.get(role, self.default))

    def roles(self) -> tuple[str, ...]:
        return tuple(sorted(self.model_extra or {}))


class Outcomes(_Strict):
    """Flat outcome rates for a named shipment, in bp, drawn in this order (cumulative)."""

    seizure_bp: int = Field(ge=0, le=BP)
    partial_bp: int = Field(ge=0, le=BP)
    partial_share_bp: tuple[int, int]
    stolen_bp: int = Field(ge=0, le=BP)
    delayed_bp: int = Field(ge=0, le=BP)
    crew_cut_bp: int = Field(ge=0, le=BP)  # the share of theft and delay a full crew removes
    delay_months: int = Field(ge=1)

    @model_validator(mode="after")
    def _check(self) -> Self:
        lo, hi = self.partial_share_bp
        if not 0 < lo <= hi < BP:
            raise ValueError("logistics.outcomes.partial_share_bp must lie inside 0-10,000")
        total = self.seizure_bp + self.partial_bp + self.stolen_bp + self.delayed_bp
        if total > BP:
            raise ValueError("logistics.outcomes: the rates must not add up beyond 10,000")
        return self


class Thresholds(_Strict):
    """Named-shipment thresholds by stage (1-4), in cents; None: nothing is named."""

    cargo_cents: tuple[int | None, int | None, int | None, int | None]
    cash_cents: tuple[int | None, int | None, int | None, int | None]


class LogisticsBalance(_Strict):
    capacity_lots: ByRating
    cash_capacity_cents: ByRating
    cost_cents_per_lot_hop: ByRating
    transit_months: ByRating
    risk_bp: ByRating
    bulk_bp: ByRating  # by product bulk 1-5
    risk_per_hop_bp: int = Field(ge=0, le=BP)
    long_route_hops: int = Field(ge=1)
    long_route_extra_months: int = Field(ge=0)
    toll_bp: int = Field(ge=0, le=BP)
    held_cost_bp: int = Field(ge=0, le=BP)
    held_risk_bp: int = Field(ge=0, le=BP)
    cash_cost_bp: int = Field(ge=0, le=BP)
    role_weight: RoleWeights
    crew_needed: dict[str, float]  # by method key
    uncrewed_bp: int = Field(ge=0, le=BP)
    outcomes: Outcomes
    stage_members: tuple[int, int, int]  # active members from which stages 2, 3 and 4 begin
    named_threshold: Thresholds
    start_route: int = Field(gt=0)
    smuggler_risk_bp: int = Field(ge=0, le=BP)
    smuggler_cost_bp: int = Field(ge=0, le=BP)
    max_load_lots: int = Field(gt=0)

    @model_validator(mode="after")
    def _check(self) -> Self:
        for name in (
            "capacity_lots",
            "cash_capacity_cents",
            "cost_cents_per_lot_hop",
            "transit_months",
            "risk_bp",
            "bulk_bp",
        ):
            values = getattr(self, name)
            if any(v < 0 for v in values) or list(values) != sorted(values):
                raise ValueError(f"logistics.{name} must be non-negative and rise with the rating")
        if any(v > BP for v in self.risk_bp):
            raise ValueError("logistics.risk_bp must lie in 0-10,000")
        if list(self.stage_members) != sorted(set(self.stage_members)):
            raise ValueError("logistics.stage_members must rise")
        if any(v <= 0 for v in self.crew_needed.values()):
            raise ValueError("logistics.crew_needed must be positive")
        return self

    def stage_of(self, members: int) -> int:
        """The organisation's stage (spec 3): 1 below the first threshold, up to 4."""
        return 1 + sum(1 for m in self.stage_members if members >= m)

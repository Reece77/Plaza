"""The `council` section of balance.yaml (PL-M6; ADR PL-0007; ADR PL-0011 questions 12-13;
PT ADR PT-0007; TST ADR-0008).

Every number is a balance-tuned fiction, calibrated at PL-M10 (balance.yaml gives each tuned key's
value before). Rates are basis points; confidence is 0-100; utilities are in the units of sim-core's
ballot (a member votes yes when utility plus noise is above zero).
"""

from __future__ import annotations

from typing import Final, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

BP: Final = 10_000  # tunable-exempt: basis points in one
CONFIDENCE_SCALE: Final = 100.0  # tunable-exempt: confidence runs 0-100 (sim-core)


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class TributeTerms(_Strict):
    start_rate_bp: int = Field(ge=0, le=BP)  # the rule at New game (ADR PL-0011 question 13)
    min_rate_bp: int = Field(ge=0, le=BP)  # the lowest rule the leader may propose
    max_rate_bp: int = Field(ge=0, le=BP)  # the highest
    step_bp: int = Field(gt=0, le=BP)  # the rule's grid

    @model_validator(mode="after")
    def _grid(self) -> Self:
        if not self.min_rate_bp <= self.start_rate_bp <= self.max_rate_bp:
            raise ValueError("council.tribute: start_rate_bp must lie between min and max")
        for label, v in (("start", self.start_rate_bp), ("min", self.min_rate_bp)):
            if (v - self.min_rate_bp) % self.step_bp:
                raise ValueError(f"council.tribute: {label}_rate_bp is off the step grid")
        if (self.max_rate_bp - self.min_rate_bp) % self.step_bp:
            raise ValueError("council.tribute: max_rate_bp is off the step grid")
        return self


class ConfidenceTerms(_Strict):
    start: float = Field(ge=0, le=CONFIDENCE_SCALE)  # a new holder's confidence
    drift_bp: int = Field(gt=0, le=BP)  # share of the gap to the target closed a month
    earnings_span: float = Field(ge=0)  # points at twice (or none of) the expected share
    fairness_span: float = Field(ge=0)  # points across the whole tribute range
    losses_span: float = Field(ge=0)  # the most the losses term takes away
    loss_per_member: float = Field(ge=0)  # points per member of their plaza lost in 12 months
    owed_per_member: float = Field(ge=0)  # points per member of their plaza owed pay
    relationship_span: float = Field(ge=0)  # points at loyalty 20 (and minus at 1)
    appointed_bonus: float = Field(ge=0)  # points on appointment, fading to 0
    appointed_months: int = Field(gt=0)  # months the appointment bonus takes to fade
    fixer_bonus: float = Field(ge=0)  # the Fixer background's points (spec 2.1)
    removal_shock: float = Field(ge=0)  # points a removed holder loses
    low: float = Field(ge=0, le=CONFIDENCE_SCALE)  # the deposition line (ADR PL-0007 section 4)
    low_months: int = Field(gt=0)  # months below the line that raise a challenger


class VoteTerms(_Strict):
    sd: float = Field(gt=0)  # sd of each ballot's noise
    confidence_weight: float = Field(ge=0)  # utility at confidence 100 (and minus at 0)
    tribute_weight: float = Field(ge=0)  # utility per 10 points of tribute rate cut (or raised)
    expansion_term: float = Field(ge=0)  # utility per claim approved
    crowding: float = Field(gt=0)  # held plazas per holder above which expansion is opposed
    tribute_threshold_bp: int = Field(gt=0, le=BP)  # yes weight needed of the weight cast
    expansion_threshold_bp: int = Field(gt=0, le=BP)
    remove_threshold_bp: int = Field(gt=0, le=BP)
    weight_unit_cents: int = Field(gt=0)  # a seat's weight: 12 months' earnings in these units
    min_weight: int = Field(gt=0)  # the least weight a seat carries


class LobbyTerms(_Strict):
    payment_cents: int = Field(gt=0)  # dirty cash a payment costs
    payment_utility: float = Field(ge=0)  # added to that member's utility on that motion
    payment_confidence: float = Field(ge=0)  # confidence points a payment adds at once
    sitdown_utility: float = Field(ge=0)  # added to that member's utility on that motion
    sitdowns_per_meeting: int = Field(ge=0)  # sit-downs the leader has for a meeting


class ExpansionTerms(_Strict):
    start_mandate: int = Field(ge=0)  # new claims approved for the first year
    max_mandate: int = Field(ge=0)  # the most the leader may propose
    over_mandate_shock: float = Field(ge=0)  # points every holder loses per claim beyond it

    @model_validator(mode="after")
    def _range(self) -> Self:
        if self.start_mandate > self.max_mandate:
            raise ValueError("council.expansion: start_mandate above max_mandate")
        return self


class DepositionTerms(_Strict):
    split_bp: int = Field(ge=0, le=BP)  # chance a failed challenger splits, at confidence 0
    failed_challenge_shock: float = Field(ge=0)  # points a failed challenger who stays loses


class CouncilBalance(_Strict):
    max_seats: int = Field(gt=0)  # ADR PL-0011 question 12
    holder_min_rank: str  # the lowest rank that may hold a plaza (roles.yaml)
    leader_direct_max: int = Field(ge=1)  # plazas the leader holds directly, home included
    no_holder_penalty_bp: int = Field(ge=0, le=BP)  # control target lost by a plaza beyond them
    min_members: int = Field(ge=1)  # seated holders needed for a meeting
    agenda_month: int = Field(ge=1, le=12)  # the calendar month the agenda opens
    meeting_month: int = Field(ge=1, le=12)  # the calendar month the council meets
    tribute: TributeTerms
    confidence: ConfidenceTerms
    vote: VoteTerms
    lobby: LobbyTerms
    expansion: ExpansionTerms
    deposition: DepositionTerms
    succession_confidence_weight: float = Field(ge=0)  # rating points per confidence point

    @model_validator(mode="after")
    def _months(self) -> Self:
        if self.agenda_month % 12 + 1 != self.meeting_month:
            raise ValueError("council: the agenda opens the month before the meeting")
        return self

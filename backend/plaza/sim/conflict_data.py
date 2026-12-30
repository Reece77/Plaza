"""Conflict's data (PL-M7b; ADR PL-0010; brief questions 12-16): the `conflict` section of
balance.yaml. Wars between organisations over contested plazas, fought at an intensity each side
chooses, resolved monthly from strength, intelligence and money; truces, exhaustion, collapse and
the agency's pressure end them; alliances commit a share of strength. Every number is a
balance-tuned fiction, calibrated at PL-M10 (balance.yaml gives each tuned key's value before) [A].
Rates are basis points; money is integer cents; strength is a plain number of weighted members.
"""

from __future__ import annotations

from typing import Final, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from plaza.sim.agency_data import CASE_KINDS, STAGES
from plaza.sim.rivals_data import INTENSITIES

BP: Final = 10_000  # tunable-exempt: basis points in one


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class IntensityTerms(_Strict):
    """One intensity's monthly terms (question 13)."""

    factor: int = Field(gt=0)  # the shift's multiplier
    cost_cents: int = Field(ge=0)  # a month per committed member
    loss_bp: int = Field(ge=0, le=BP)  # of committed members a month, x the other side's share
    heat_bp: int = Field(ge=0)  # a month on each member working a contested plaza
    leader_heat_bp: int = Field(ge=0)  # a month on the leader
    press_bp: int = Field(ge=0)  # a month on the press record
    loyalty_bp: int = Field(le=0)  # local loyalty a month in each contested plaza


class StrengthTerms(_Strict):
    """Strength (PL-0010 section 2; question 12)."""

    role_weights: dict[str, float]  # by member role key
    default_role_weight: float = Field(ge=0)  # any other role
    rival_role_weights: dict[str, float]  # by a rival's pool role
    morale_floor: float = Field(ge=0, le=1)  # the morale factor at morale 0 (1 at 100)
    spending_unit_cents: int = Field(gt=0)  # a month's spending per point of strength
    rival_share_bp: int = Field(ge=0, le=BP)  # of a rival's members per held plaza who fight
    counter_intel_per_point: float = Field(ge=0)  # the head of security's score x this
    intel_weight: float = Field(ge=0)  # intel on the other side (bp / 10,000) x this
    shown_width_bp: int = Field(ge=0, le=BP)  # a rival's strength range at no intel, +/-
    shown_narrow_bp: int = Field(ge=0, le=BP)  # the range at full intel, +/-
    shown_member_strength: float = Field(gt=0)  # a rival member's nominal strength, shown


class Endurance(_Strict):
    exhaust_months: int = Field(ge=0)  # months of cash at the current cost under which a side
    exhaust_morale: float = Field(ge=0, le=100)  # or morale under which, for `streak` months
    streak: int = Field(gt=0)  # months under a line before the side stops
    collapse_members: int = Field(ge=0)  # a rival under this many members collapses


class Truce(_Strict):
    """A truce at a sit-down (question 15)."""

    months: int = Field(gt=0)  # holdings frozen and no new war between the two
    loss_weight_bp: int = Field(ge=0)  # added to the answer per 10% of members lost
    cash_weight_bp: int = Field(ge=0)  # added per month of cash under `cash_months`
    cash_months: int = Field(ge=0)
    relation_weight_bp: int = Field(ge=0)  # added per point of relation, / 100
    rival_offer_bp: int = Field(ge=0, le=BP)  # a rival's monthly chance to offer, when losing


class AllianceTerms(_Strict):
    share_bp: int = Field(ge=0, le=BP)  # of an ally's strength committed to its partner's wars
    accept_relation: int  # the relation at which an organisation agrees
    shared_enemy_bonus: int = Field(ge=0)  # relation points added per shared enemy at war
    betrayal_relation: int = Field(ge=0)  # relation lost by the betrayed side
    betrayal_years: int = Field(ge=0)  # years the betrayed side refuses to ally
    break_threshold_bp: int = Field(gt=0, le=BP)  # the council's yes weight to break one


class AgencyTerms(_Strict):
    stand_down_stage: str  # a case at this stage or later on either side stands both down
    stand_down_kinds: tuple[str, ...]  # PL-M20: the kinds of case that do
    war_utility_bp: int = Field(ge=0)  # added to each side's target utility while at war
    all_out_utility_bp: int = Field(ge=0)  # and while all-out


class ConflictAi(_Strict):
    """A rival's war by rule (sub-task 16)."""

    contest_need: float = Field(ge=0)  # need to take a weaker neighbour's plaza
    contest_cash_months: int = Field(ge=0)  # months of costs in cash before it contests
    ally_need: float = Field(ge=0)  # need to ally against a shared enemy
    losing_share_bp: int = Field(ge=0, le=BP)  # its share of strength under which it escalates
    short_cash_months: int = Field(ge=0)  # months of cash under which it de-escalates


class ConflictBalance(_Strict):
    enabled: bool  # false: no war opens (equivalence checks, tests)
    intensities: dict[str, IntensityTerms]
    k_bp: int = Field(ge=0)  # the shift's scale a month (PL-0010 section 3)
    noise_sd_bp: int = Field(ge=0)  # sd of a plaza's monthly local events
    max_shift_bp: int = Field(gt=0, le=BP)  # a month's shift is clamped to this (war_shift)
    capture_control_bp: int = Field(ge=0, le=BP)  # the taker's control at capture
    capture_loyalty_bp: int = Field(ge=0, le=BP)  # and its local loyalty
    max_member_losses: int = Field(gt=0)  # members one member_loss effect may take
    max_spending_cents: int = Field(ge=0)  # the most a side may add a month (set_war_spending)
    strength: StrengthTerms
    endurance: Endurance
    truce: Truce
    alliance: AllianceTerms
    agency: AgencyTerms
    ai: ConflictAi

    @model_validator(mode="after")
    def _check(self) -> Self:
        if set(self.intensities) != set(INTENSITIES):
            raise ValueError(f"conflict.intensities must be exactly {list(INTENSITIES)}")
        if self.agency.stand_down_stage not in STAGES:
            raise ValueError(f"conflict.agency.stand_down_stage must be one of {list(STAGES)}")
        if not set(self.agency.stand_down_kinds) <= set(CASE_KINDS):
            raise ValueError(f"conflict.agency.stand_down_kinds must be among {list(CASE_KINDS)}")
        factors = [self.intensities[k].factor for k in INTENSITIES]
        if factors != sorted(factors):
            raise ValueError("conflict.intensities: factors must rise with intensity")
        return self

"""The `agency` section of balance.yaml (PL-M5b; ADR PL-0006; spec 13.2-13.4; TST ADR-0008).

The agency's budget, pressure and research; the December target table; the cases' stages, odds and
outcomes; seizure odds for named shipments; informants and suspicions; the leader's custody; heat's
feeds into people; and the difficulty multipliers (PL-0011 question 6). Every number is a
balance-tuned fiction, calibrated at PL-M10 (balance.yaml gives each tuned key's value before) (A).
Basis points are of 10,000 unless a comment says otherwise.
"""

from __future__ import annotations

from typing import Final, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

BP: Final = 10_000  # tunable-exempt: basis points in one
STAGES: Final = ("surveillance", "investigation", "action", "indictment", "trial")
CASE_KINDS: Final = ("organisation", "person", "site", "route", "front", "rival")  # PL-M7a
HEAT_BANDS: Final = 5  # tunable-exempt: PL-M5a's five bands
SUSPICION_STEPS: Final = 5  # tunable-exempt: none, slight, some, strong, grave (question 10)


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class BudgetTerms(_Strict):
    growth_bp: int  # the budget index's growth a year, before pressure, cycle and noise
    pressure_bp: int = Field(ge=0)  # extra growth a year at pressure 10,000
    noise_bp: int = Field(ge=0)  # the year's noise, uniform within +/- this
    floor: int = Field(gt=0)  # the budget index never falls below this


class PressureTerms(_Strict):
    decay_bp: int = Field(ge=0, le=BP)  # share of stored pressure lost a month
    press_bp: int = Field(ge=0)  # pressure added a month at press 100


class ResearchTerms(_Strict):
    # points at which each level 0-5 begins (level 0 at 0); a capability's points a year are
    # the budget index x its weight_bp / 10,000
    thresholds: tuple[int, ...] = Field(min_length=6, max_length=6)

    @model_validator(mode="after")
    def _rising(self) -> Self:
        if self.thresholds[0] != 0 or list(self.thresholds) != sorted(set(self.thresholds)):
            raise ValueError("agency.research.thresholds must start at 0 and rise strictly")
        return self


class Prominence(_Strict):
    """Political value's prominence of each candidate (0-10,000)."""

    organisation_bp: int = Field(ge=0, le=BP)
    leader_bp: int = Field(ge=0, le=BP)
    holder_bp: int = Field(ge=0, le=BP)  # a member who holds a plaza
    member_bp: int = Field(ge=0, le=BP)  # any other member
    site_per_footprint_bp: int = Field(ge=0, le=BP)  # per footprint point (1-5)
    route_per_heat_bp: int = Field(ge=0, le=BP)  # per method heat point (1-5)
    front_bp: int = Field(ge=0, le=BP)


class TargetTerms(_Strict):
    """The December target table (sub-task 4, question 4). Each weight is the bp of a term
    (0-10,000) that counts toward the candidate's utility."""

    own_heat_bp: int = Field(ge=0, le=BP)
    org_heat_bp: int = Field(ge=0, le=BP)
    press_bp: int = Field(ge=0, le=BP)
    size_bp: int = Field(ge=0, le=BP)
    priority_bp: int = Field(ge=0, le=BP)
    political_bp: int = Field(ge=0, le=BP)
    intel_bp: int = Field(ge=0, le=BP)
    open_case_bp: int = Field(ge=0)  # subtracted when a case is open on the same target
    size_ref_members: int = Field(gt=0)  # the size term is 10,000 at this many members
    rival_size_ref_members: int = Field(gt=0)  # a rival's size term is 10,000 at this many (PL-M10)
    open_line_bp: int = Field(ge=0, le=BP)  # a case opens at or above this utility
    warn_line_bp: int = Field(ge=0, le=BP)  # a warning shows at or above this utility
    noise_bp: int = Field(ge=0)  # each candidate's noise, uniform within +/- this
    cases_per_100_budget: int = Field(ge=0)  # open cases the budget carries, per 100 points
    prominence: Prominence

    @model_validator(mode="after")
    def _check(self) -> Self:
        total = (
            self.own_heat_bp + self.org_heat_bp + self.press_bp + self.size_bp
            + self.priority_bp + self.political_bp + self.intel_bp
        )  # fmt: skip
        if total > BP:
            raise ValueError("agency.targets: the weights must not exceed 10,000")
        if self.warn_line_bp > self.open_line_bp:
            raise ValueError("agency.targets: warn_line_bp must not exceed open_line_bp")
        return self


class StageTerms(_Strict):
    min_months: int = Field(ge=1)
    max_months: int = Field(ge=1)
    progress_shift_bp: int = 0  # added to the odds for this stage's progress check
    discovery_bp: int = Field(ge=0, le=BP)  # a month's chance a hidden case at this stage is found

    @model_validator(mode="after")
    def _months(self) -> Self:
        if self.min_months > self.max_months:
            raise ValueError("agency.cases.stages: min_months must not exceed max_months")
        return self


class CaseTerms(_Strict):
    stages: dict[str, StageTerms]
    base_bp: dict[str, int]  # a case's odds before its terms, by kind
    heat_weight_bp: int = Field(ge=0)  # odds added at target heat 100
    capability_bp: int = Field(ge=0)  # odds added per capability level above 1
    counter_max_bp: int = Field(ge=0)  # odds removed by the head of security at full effect
    discovery_security_bp: int = Field(ge=0, le=BP)  # discovery added at full effect
    min_odds_bp: int = Field(ge=0, le=BP)
    max_odds_bp: int = Field(ge=0, le=BP)
    gone_shift_bp: int = Field(ge=0, le=BP)  # odds removed when the target no longer exists
    odds_band_bp: int = Field(ge=0, le=BP)  # the shown range's width
    warn_months: int = Field(ge=1)  # a stage's end is warned this many months ahead
    counsel_cents: int = Field(ge=0)  # retain counsel's cost, dirty cash
    counsel_shift_bp: int = Field(ge=0, le=BP)  # odds removed by retaining counsel

    @model_validator(mode="after")
    def _check(self) -> Self:
        if set(self.stages) != set(STAGES):
            raise ValueError(f"agency.cases.stages must be exactly {list(STAGES)}")
        if set(self.base_bp) != set(CASE_KINDS):
            raise ValueError(f"agency.cases.base_bp must name exactly {list(CASE_KINDS)}")
        if self.min_odds_bp > self.max_odds_bp:
            raise ValueError("agency.cases: min_odds_bp must not exceed max_odds_bp")
        return self


class OutcomeTerms(_Strict):
    equipment_bp: int = Field(ge=0, le=BP)  # a raid's chance the site's equipment is seized
    paused_months: int = Field(ge=0)  # a raided site that keeps its equipment makes nothing
    product_share_bp: int = Field(ge=0, le=BP)  # share of the site's product at home seized
    crew_arrests: int = Field(ge=0)  # a site raid arrests up to this many of its crew
    org_arrests: int = Field(ge=0)  # an organisation case arrests up to this many members
    interdict_months: int = Field(ge=0)  # a route case raises the route's seizure odds so long
    interdiction_case_bp: int = Field(ge=0)  # seizure odds added on an interdicted route
    conviction_dirty_bp: int = Field(ge=0, le=BP)  # share of dirty cash seized on conviction
    conviction_clean_bp: int = Field(ge=0, le=BP)  # share of clean cash (front, organisation)
    plea_bp: int = Field(ge=0, le=BP)  # the share seized on a plea, dirty and clean
    press_raid_bp: int = Field(ge=0)
    press_arrest_bp: int = Field(ge=0)  # per member arrested
    press_trial_bp: int = Field(ge=0)  # a trial's end, either way, or a plea
    enforcement_heat_bp: int = Field(ge=0)  # heat added to the target by an action
    control_bp: int = Field(ge=0, le=BP)  # control lost in the plaza of a raid or arrest
    loyalty_bp: int = Field(ge=0, le=BP)  # local loyalty lost the same way


class SeizureOdds(_Strict):
    """Named shipments' seizure odds (sub-task 6, question 6)."""

    ref_risk_bp: int = Field(gt=0)  # a route's stored risk at which the risk factor is 1
    risk_min_bp: int = Field(ge=0)  # the risk factor's floor (bp of 1)
    risk_max_bp: int = Field(ge=0)  # the risk factor's cap
    heat_factor_bp: tuple[int, ...] = Field(min_length=HEAT_BANDS, max_length=HEAT_BANDS)
    interdiction_step_bp: int = Field(ge=0)  # factor added per interdiction level above 1
    priority_floor_bp: int = Field(ge=0)  # the priority factor is this plus the product's level
    cap_bp: int = Field(ge=0, le=BP)  # seized plus partly seized never above this


class InformantTerms(_Strict):
    """Recruitment by the agency (sub-task 8, question 9)."""

    approach_line_bp: int = Field(ge=0, le=BP)  # personal heat above this draws an approach
    heat_rate: float = Field(ge=0)  # approach bp per bp of heat above the line
    loyalty_line: float = Field(ge=1, le=20)  # the member's (hidden) loyalty below this counts
    loyalty_bp: int = Field(ge=0)  # approach bp per loyalty point below the line
    pay_rate: float = Field(ge=0)  # approach bp per bp of pay below the market rate
    pressure_bp: int = Field(ge=0)  # approach bp under an open case on them, their job or plaza
    level_divisor: int = Field(gt=0)  # the sum times the programme level, divided by this
    approach_max_bp: int = Field(ge=0, le=BP)
    flip_scale: float = Field(ge=0, le=1)  # flips when u < informant risk / 20 x this
    intel_bp: int = Field(ge=0)  # intel a month at exposure 10,000
    intel_max_bp: int = Field(ge=0, le=BP)  # intel on a target never passes this, any source
    intel_decay_bp: int = Field(ge=0, le=BP)  # share of each target's intel lost a month
    reveal_on_expel_bp: int = Field(ge=0, le=BP)  # chance expelling an informant reveals it
    cut_out_overhead_bp: int = Field(ge=0, le=BP)  # coordination overhead of a cut-out member
    cut_out_morale: float = Field(ge=0)  # morale points lost when cut out


class SuspicionTerms(_Strict):
    """Suspicion readings (sub-task 9, question 10)."""

    months: tuple[int, ...] = Field(min_length=1)  # months of the year with a reading
    width_poor: int = Field(ge=2, le=SUSPICION_STEPS)  # steps wide at a poor seat score
    width_good: int = Field(ge=2, le=SUSPICION_STEPS)  # steps wide at a good one
    good_effect: float  # the seat's effect at or above which readings are narrow
    informant_centre: int = Field(ge=0, lt=SUSPICION_STEPS)  # a flipped member's centre step
    clean_centre: int = Field(ge=0, lt=SUSPICION_STEPS)  # a clean member's centre step
    risk_step_line: float = Field(ge=1, le=20)  # a clean member above this risk reads 1 higher


class CustodyTerms(_Strict):
    """The leader in custody (sub-task 10, question 11)."""

    leader_arrest_bp: int = Field(ge=0, le=BP)  # the chance an action reaches the leader
    influence_bp: int = Field(ge=0, le=BP)  # the leader's lobbying and sit-downs count this much
    extradition_influence_bp: int = Field(ge=0, le=BP)  # the same, in the extradition era
    confidence_points: float  # added to every holder's confidence target in custody
    extradition_trial_min: int = Field(ge=1)
    extradition_trial_max: int = Field(ge=1)


class PeopleFeeds(_Strict):
    """Heat's feeds into people (sub-task 11, question 13; PL-M5a follow-up c)."""

    strain_band_bp: int = Field(ge=0)  # strain factor added per band above raised
    morale_band_points: float = Field(ge=0)  # morale lost a month per band above raised
    case_morale_points: float = Field(ge=0)  # morale lost a month under a discovered open case


class DifficultyTerms(_Strict):
    budget_bp: int = Field(gt=0)  # the agency's budget growth and start, x this / 10,000
    approach_bp: int = Field(ge=0)  # informant approach chance, x this / 10,000


class EffectBounds(_Strict):
    max_share_bp: int = Field(ge=0, le=BP)  # the largest share one asset seizure may take
    max_arrests: int = Field(ge=0)  # members one action may arrest


class AgencyBalance(_Strict):
    enabled: bool  # false only in the equivalence test: no agency, PL-M3c's flat seizure rates
    budget: BudgetTerms
    pressure: PressureTerms
    research: ResearchTerms
    targets: TargetTerms
    cases: CaseTerms
    outcomes: OutcomeTerms
    seizure: SeizureOdds
    informants: InformantTerms
    suspicion: SuspicionTerms
    custody: CustodyTerms
    people: PeopleFeeds
    difficulty: dict[str, DifficultyTerms]
    effects: EffectBounds

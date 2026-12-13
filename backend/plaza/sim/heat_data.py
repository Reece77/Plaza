"""The `heat` section of balance.yaml (PL-M5a; ADR PL-0005; spec 13.1 and 14; TST ADR-0008).

Heat is held in basis points 0-10,000 and shown only as bands. Every number is a balance-tuned
fiction, calibrated at PL-M10 (balance.yaml gives each tuned key's value before). A source's `*_bp`
value is the heat it adds a month at the reference the comment names; points are basis points of the
0-10,000 scale unless a comment says otherwise.
"""

from __future__ import annotations

from typing import Final, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

BP: Final = 10_000  # tunable-exempt: basis points in one, and the top of the heat scale
BANDS: Final = 5  # tunable-exempt: low, raised, high, severe, extreme (Reece, question 1)


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class SiteTerms(_Strict):
    standing_bp: int = Field(ge=0)  # a month per footprint point (1-5)
    volume_bp: int = Field(ge=0)  # a month at full capacity, product, family and detectability 3
    supply_bp: int = Field(ge=0)  # a month per tracking point of its inputs at full delivery


class RouteTerms(_Strict):
    standing_bp: int = Field(ge=0)  # a month per method heat point (1-5) on an open route
    volume_bp: int = Field(ge=0)  # a month at full capacity and method heat 3
    risk_weight: float = Field(ge=0)  # volume times (1 + this x stored risk / 10,000)
    seized_bp: int = Field(ge=0)  # a named shipment seized
    partial_bp: int = Field(ge=0)  # a named shipment partly seized, times the share lost
    delayed_bp: int = Field(ge=0)  # a named shipment delayed
    flow_loss_bp: int = Field(ge=0)  # per 1% of the month's flow lots or cash lost


class PlazaTerms(_Strict):
    held_bp: dict[str, int]  # a month on the members working a held plaza, by plaza kind
    claim_bp: int = Field(ge=0)  # a claim
    contested_bp: int = Field(ge=0)  # a contested plaza, held or claimed
    heavy_tax_level: str  # the territory tax level that counts as heavy
    heavy_tax_bp: int = Field(ge=0)  # a held plaza at the heavy tax level
    low_loyalty_line_bp: int = Field(ge=0, le=BP)  # local loyalty below this adds heat
    low_loyalty_per_point_bp: int = Field(ge=0)  # per point (100 bp) of loyalty below the line
    holder_extra_bp: int = Field(ge=0)  # carried by the plaza's holder on top of their share


class SpendingTerms(_Strict):
    pay_lead_bp: int = Field(ge=0)  # per 10 points of pay above the member's market rate
    leader_free_cents: int = Field(ge=0)  # the leader's account may rise this much a month
    leader_bp: int = Field(ge=0)  # per $10,000 the leader's account rose above the free line
    mixed_purchase_bp: int = Field(ge=0)  # per $10,000 of dirty cash bridged to buy a front


class LeaderTerms(_Strict):
    sitdown_bp: int = Field(ge=0)  # per lobbying sit-down (spec 2.2: personal attention)
    gain_background: str  # the background whose leader draws more heat (spec 2.1: the Enforcer)
    enforcer_gain_bp: int = Field(ge=BP)  # the Enforcer's additions to their own heat (spec 2.1)


class RollUp(_Strict):
    """The organisation's heat (Reece, question 3): computed, never stored."""

    leader_bp: int = Field(ge=0, le=BP)  # weight of the leader's heat
    people_bp: int = Field(ge=0, le=BP)  # weight of the mean of the hottest other members
    sites_bp: int = Field(ge=0, le=BP)  # weight of (hottest site + site mean) / 2
    routes_bp: int = Field(ge=0, le=BP)  # weight of (hottest route + route mean) / 2
    top_people: int = Field(gt=0)  # how many of the hottest other members count
    front_max_bp: int = Field(ge=0, le=BP)  # the fronts' term at full exposure
    cash_floor_cents: int = Field(ge=0)  # dirty cash above this adds heat
    cash_bp_per_100k: int = Field(ge=0)  # per $100,000 above the floor
    cash_max_bp: int = Field(ge=0, le=BP)  # the dirty-cash term's cap
    press_max_bp: int = Field(ge=0, le=BP)  # the press term at press 100

    @model_validator(mode="after")
    def _weights(self) -> Self:
        if self.leader_bp + self.people_bp + self.sites_bp + self.routes_bp > BP:
            raise ValueError("heat.organisation: the four weights must not exceed 10,000")
        return self


class PlazaHeat(_Strict):
    """A plaza's displayed heat (question 4), derived from what is in it."""

    site_bp: int = Field(ge=0, le=BP)  # weight of its hottest site
    people_bp: int = Field(ge=0, le=BP)  # weight of the mean of the members working it
    route_bp: int = Field(ge=0, le=BP)  # weight of the hottest open route through it

    @model_validator(mode="after")
    def _weights(self) -> Self:
        if self.site_bp + self.people_bp + self.route_bp > BP:
            raise ValueError("heat.plaza_heat: the weights must not exceed 10,000")
        return self


class PressTerms(_Strict):
    decay_bp: int = Field(ge=0, le=BP)  # share of the index lost a month
    seized_bp: int = Field(ge=0)  # per $10,000 of value lost in a named seizure
    audit_bp: int = Field(ge=0)  # per front audit
    contested_bp: int = Field(ge=0)  # per plaza newly contested
    split_bp: int = Field(ge=0)  # per crew that split away


class Feeds(_Strict):
    """What reads heat (Reece, question 2): bands for what Explain shows, the exact value for
    the hidden informant drift."""

    council_points: tuple[float, ...] = Field(min_length=BANDS, max_length=BANDS)
    pressure_bp: tuple[int, ...] = Field(min_length=BANDS, max_length=BANDS)
    informant_line_bp: int = Field(ge=0, lt=BP)  # personal heat above this drifts the risk
    informant_drift: float = Field(ge=0)  # risk points a month at heat 100 (1-20 scale)


class EffectBounds(_Strict):
    max_effect_bp: int = Field(gt=0, le=BP)  # the largest heat change one effect may make
    seizure_control_bp: int = Field(ge=0, le=BP)  # control lost in each held plaza on the path
    seizure_loyalty_bp: int = Field(ge=0, le=BP)  # loyalty lost the same way


class HeatBalance(_Strict):
    bands: tuple[int, ...] = Field(min_length=BANDS - 1, max_length=BANDS - 1)
    steady_bp: int = Field(ge=0)  # a change within this reads "steady"
    trend_months: int = Field(gt=0)  # the year's trend compares with a moving mean of this span
    decay_max_bp: int = Field(ge=0, le=BP)  # the month's decay at heat 0
    decay_min_bp: int = Field(ge=0, le=BP)  # the month's decay at heat 100
    crew_share_bp: int = Field(ge=0, le=BP)  # a site's or route's month its crew carries
    site: SiteTerms
    route: RouteTerms
    plaza: PlazaTerms
    spending: SpendingTerms
    leader: LeaderTerms
    organisation: RollUp
    plaza_heat: PlazaHeat
    press: PressTerms
    feeds: Feeds
    effects: EffectBounds

    @model_validator(mode="after")
    def _check(self) -> Self:
        if list(self.bands) != sorted(set(self.bands)) or not 0 < self.bands[0] < BP:
            raise ValueError("heat.bands must rise strictly within 0-10,000")
        if self.bands[-1] >= BP:
            raise ValueError("heat.bands must rise strictly within 0-10,000")
        if self.decay_min_bp > self.decay_max_bp:
            raise ValueError("heat: decay_min_bp must not exceed decay_max_bp")
        return self

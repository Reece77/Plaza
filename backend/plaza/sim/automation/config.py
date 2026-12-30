"""Automation's data (PL-M17; ADR PL-0017; TST formulas.md 40, ported as PATTERN from TST
`backend/tst/sim/automation/config.py` at `47e366d9`: Plaza's five areas, its seats and
ranks, limits in dirty cash, and quality on sim-core's `run_areas`).

`automation.yaml` holds the five areas: their seat, lead roles, energy, skill weights, the KPIs
the digest reads, the event categories an owner answers, guardrails, and the action kinds the
owner takes as ordinary decisions or only ever proposes (one-offs). `balance.yaml`'s
`automation` and `holiday` sections hold the tunable numbers.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator
from simcore.people.config import KEY_PATTERN

# The five areas in the table order of the brief (spec 11.3); `run_areas` keys its draws by
# each area's index in key order (ADR PL-0017 section 4).
AREA_KEYS: Final = ("production", "logistics", "laundering", "security", "recruitment")
WEIGHT_TOLERANCE: Final = 1e-9  # tunable-exempt: float sum tolerance


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Guardrail(_Strict):
    key: str = Field(pattern=KEY_PATTERN)
    label: str = Field(min_length=1)
    default: int
    min: int
    max: int

    @model_validator(mode="after")
    def _range(self) -> Guardrail:
        if not self.min <= self.default <= self.max:
            raise ValueError(f"guardrail {self.key}: default outside [{self.min}, {self.max}]")
        return self


class AreaDef(_Strict):
    key: str = Field(pattern=KEY_PATTERN)
    label: str = Field(min_length=1)
    seat: str | None  # the seat whose holder owns it with its authority (None: no seat)
    lead_roles: tuple[str, ...] = Field(min_length=1)
    energy: int = Field(ge=1)  # an owner's energy points for the area's month
    weights: Mapping[str, float] = Field(min_length=1)  # true skills -> area score (sum 1)
    kpis: tuple[str, ...] = Field(min_length=1, max_length=3)  # snapshot keys the digest reads
    event_categories: tuple[str, ...] = ()  # non-critical events its owner answers
    guardrails: tuple[Guardrail, ...] = ()
    ordinary: tuple[str, ...] = Field(min_length=1)  # action kinds taken under the limit
    one_off: tuple[str, ...] = ()  # action kinds only ever proposed
    does: str = Field(min_length=1)  # the Automation screen's line on what the owner does

    @model_validator(mode="after")
    def _check(self) -> AreaDef:
        total = sum(self.weights.values())
        if abs(total - 1.0) > WEIGHT_TOLERANCE:
            raise ValueError(f"area {self.key}: weights add up to {total}, not 1")
        both = set(self.ordinary) & set(self.one_off)
        if both:
            raise ValueError(f"area {self.key}: {sorted(both)} both ordinary and one-off")
        return self

    def rail(self, key: str) -> Guardrail:
        for g in self.guardrails:
            if g.key == key:
                return g
        raise KeyError(key)


class AutomationFile(_Strict):
    """`automation.yaml`."""

    areas: tuple[AreaDef, ...]

    @model_validator(mode="after")
    def _check(self) -> AutomationFile:
        keys = tuple(a.key for a in self.areas)
        if keys != AREA_KEYS:
            raise ValueError(f"automation.yaml must define exactly {list(AREA_KEYS)}, in order")
        return self

    def area(self, key: str) -> AreaDef:
        for a in self.areas:
            if a.key == key:
                return a
        raise KeyError(key)


class TemperBalance(_Strict):
    """`balance.yaml` `automation.temper` (PL-M18): when a cautious owner holds output back."""

    cautious_from_band: int = Field(ge=0, le=4)  # heat band index from which output is held


class AutomationBalance(_Strict):
    """`balance.yaml` `automation` (TST formulas.md 40.2-40.3, in Plaza's money and ranks)."""

    default_limit_bp: int = Field(ge=0)  # of dirty cash at home at appointment
    limit_round_cents: int = Field(ge=1)  # the default limit is rounded down to this
    min_limit_cents: int = Field(ge=0)
    monthly_limit_mult: int = Field(ge=1)  # an area commits at most this x its limit a month
    proposal_months: int = Field(ge=1)  # an unanswered proposal expires after this
    cooloff_months: int = Field(ge=0)  # no new proposal of the same move after a decline
    owner_energy: int = Field(ge=1)  # each owner's energy a month across their areas
    free_areas: int = Field(ge=1)  # areas one owner runs without loss (PL-M20b)
    overload_bp: int = Field(ge=0, le=10_000)  # skill share lost on each area per area past them
    cut_share_bp: int = Field(ge=0)  # cutting this share of a unit in a month is a one-off
    lead_min_rank: str = Field(pattern=KEY_PATTERN)  # an area lead's lowest rank
    spread: float = Field(ge=0)  # sd of the owner's month quality (run_areas)
    right_from: float = Field(ge=0, le=1)  # the right rule when quality q >= this
    take_back_ego: int = Field(ge=1, le=20)  # an owner this proud resents a quick take-back
    take_back_months: int = Field(ge=0)  # ... within this many months of being given it
    take_back_morale: float = Field(ge=0)  # morale points lost once
    record_years: int = Field(ge=1)  # years of each owner's record kept
    months_kept: int = Field(ge=1)  # months of per-area month records kept for the digest
    plan_step_pct: int = Field(ge=1, le=100)  # production: points of a site's plan moved a month
    stock_months: int = Field(ge=0)  # production: unsold stock tolerated, in months of sales
    good_record_bp: int = Field(ge=0, le=10_000)  # production: a supplier kept while it delivers
    trial_months: int = Field(ge=1)  # production: months ordered before a record counts
    over_plausible_bp: int = Field(ge=10_000)  # laundering's mistake: share of plausible
    repay_buffer_months: int = Field(ge=0)  # laundering: costs kept at home before repaying
    suspect_high: str  # security: the shown suspicion label from which a cut-out is proposed
    event_weights: dict[str, float]  # routine events: a choice's score per unit of each effect
    worth_lines: int = Field(ge=0)  # the digest's "worth your attention" lines
    did_lines: int = Field(ge=0)  # the digest's lines of what an owner did, per area
    temper: TemperBalance  # PL-M18: cautious owners


Severity = Literal["minor", "major", "critical"]


class HolidayBalance(_Strict):
    """`balance.yaml` `holiday` (TST formulas.md 17.1, in Plaza's terms)."""

    max_months: int = Field(ge=1)
    default_months: int = Field(ge=1)
    default_stop: Severity
    stop_cash_months: int = Field(ge=0)  # dirty cash at home under this many months of costs

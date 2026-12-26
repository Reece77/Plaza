"""The `events` section of balance.yaml, the event templates (`data/events/*.yaml`) and the
offline text templates (`data/texts.yaml`) (PL-M8 sub-task 1; TST ADR-0008).

Every number is a balance-tuned fiction, calibrated at PL-M10 (balance.yaml gives each tuned key's
value before) (A). `EventsBalance` fits sim-core's `DirectorTerms` and `CapTerms` without
inheriting: the director, the caps and the draft checks read it as it is. Caps are per effect by
severity (minor, major, critical), each in its effect's units: morale and confidence points, heat
and press in basis points of the 0-10,000 scale, control and loyalty in basis points, relation
points (-100..100), and money in basis points of the event's cash base.
"""

from __future__ import annotations

from typing import Final, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator
from simcore.events.config import ColleaguesBalance, TriggerBalance
from simcore.events.templates import template_problems

from plaza.sim.events_catalog import CATALOG, EFFECTS, TRIGGERS, PlazaTemplate

SEVERITY_INDEX: Final = {"minor": 0, "major": 1, "critical": 2}
TEXT_KINDS: Final = (
    "council_minutes",
    "field_report",
    "informant_tip",
    "monthly_digest",  # PL-M17
    "sitdown_report",  # PL-M15
    "year_end_report",
)


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class EventTexts(_Strict):
    """How often the text kinds are written (brief question 10)."""

    tips_per_month: int = Field(ge=0)  # informant tips at most this many a month
    year_end_month: int = Field(ge=1, le=12)  # the calendar month the year-end report lands
    minutes_month: int = Field(ge=1, le=12)  # the month after the December meeting
    confidence_bands: tuple[
        float, float
    ]  # council confidence: below the first low, from the second high
    war_loss_bands: tuple[int, int]  # PL-M8b: war losses, bp of starting members: light, heavy


class EventsBalance(_Strict):
    enabled: bool  # false skips the events phase entirely (the equivalence check)
    count_weights: tuple[float, ...] = Field(min_length=2)  # P(0, 1, 2, ... drawn events)
    max_slots: int = Field(ge=1)  # drawn events a month at most (the count's top)
    category_repeat_factor: float = Field(gt=0, le=1)
    template_cooldown_turns: int = Field(ge=0)
    person_cooldown_turns: int = Field(ge=0)
    rival_cooldown_turns: int = Field(ge=0)
    plaza_cooldown_turns: int = Field(ge=0)
    critical_gap_turns: int = Field(ge=1)
    major_from: float = Field(gt=0, le=1)
    light_tone_chance_bp: int = Field(ge=0, le=10_000)
    max_storylines: int = Field(ge=0)
    progress_months: int = Field(ge=1)  # months between a running storyline's progress steps
    informant_clear_months: int = Field(ge=1)  # months read below the line that clear a suspicion
    rival_peak_months: int = Field(ge=1)  # months without a further rise that end a rival's rise
    body_words: int = Field(gt=0)
    summary_words: int = Field(gt=0)
    recent_summaries: int = Field(ge=0)
    cash_revenue_months: float = Field(ge=0)
    cash_gain_share: float = Field(ge=0, le=1)
    effect_size_bounds: tuple[float, float]
    trigger: dict[str, TriggerBalance]
    caps: dict[str, tuple[float, float, float]]
    texts: EventTexts
    colleagues: ColleaguesBalance  # PL-M10c: relationships between colleagues (sim-core)

    @model_validator(mode="after")
    def _check(self) -> Self:
        if abs(sum(self.count_weights) - 1.0) > 1e-9:
            raise ValueError("events.count_weights must sum to 1")
        if len(self.count_weights) - 1 > self.max_slots:
            raise ValueError("events.count_weights may not draw more than max_slots")
        missing = sorted(set(TRIGGERS) - set(self.trigger))
        if missing:
            raise ValueError(f"events.trigger: missing {missing}")
        sized = {e.name for e in EFFECTS if not e.valueless}
        if set(self.caps) != sized:
            raise ValueError(f"events.caps must list exactly {sorted(sized)}")
        for name, row in self.caps.items():
            if any(v < 0 for v in row) or list(row) != sorted(row):
                raise ValueError(f"events.caps.{name}: non-negative and rising by severity")
        return self

    # --- sim-core's DirectorTerms / CapTerms ---

    def cap(self, effect: str, severity: str) -> float:
        return self.caps[effect][SEVERITY_INDEX[severity]]

    def max_months(self, severity: str) -> int:
        return 0  # Plaza has no modifiers (brief question 8)

    def fixed(self, trigger: str) -> float:
        found = self.trigger.get(trigger)
        return found.strength if found is not None and found.strength is not None else 0.0


class EventsFile(_Strict):
    """Every event template, in file order (the director's order)."""

    templates: tuple[PlazaTemplate, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def _check(self) -> Self:
        found = template_problems(self.templates, CATALOG)
        if found:
            raise ValueError("; ".join(found[:5]))
        return self

    def template(self, template_id: str) -> PlazaTemplate:
        return next(t for t in self.templates if t.id == template_id)


class TextTemplate(_Strict):
    kind: str
    title: str = Field(min_length=1)
    lines: tuple[str, ...] = Field(min_length=1)  # each a line with {placeholders}


class TextsFile(_Strict):
    """The offline body of each text kind: the template adapter's words and every fallback."""

    texts: tuple[TextTemplate, ...]

    @model_validator(mode="after")
    def _check(self) -> Self:
        kinds = tuple(sorted(t.kind for t in self.texts))
        if kinds != TEXT_KINDS:
            raise ValueError(f"texts.yaml must define exactly {list(TEXT_KINDS)}")
        return self

    def of(self, kind: str) -> TextTemplate:
        return next(t for t in self.texts if t.kind == kind)

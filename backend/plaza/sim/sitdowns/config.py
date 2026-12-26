"""The `sitdowns` section of balance.yaml (PL-M15; ADR PL-0023). Every number is a
balance-tuned fiction; a sit-down is moves by name, an answer and a term (ADR PL-0008)."""

from __future__ import annotations

from typing import Final, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator
from simcore.talks.config import NEUTRAL, Band, TalksConfig

BP: Final = 10_000  # tunable-exempt: basis points in one
TALK: Final = "sitdown"  # the one conversation kind: who is across the table changes its factors
HUNDREDTHS: Final = 100  # tunable-exempt: basis points in one percent, hundredths in one
GOODWILL: Final = "goodwill"  # its one output, in basis points of chance
TOPICS: Final = ("standing", "terms", "doubt", "interest")
MOVES: Final = ("respect", "reason", "reassure", "common_ground", "press", NEUTRAL)
COMMON_GROUND: Final = "common_ground"  # the move, and the flag it needs


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class StepTable(_Strict):
    """A term's steps, smallest first, and the counterpart's chance of accepting each before
    anything is said. `months` is how long the term runs (0: as long as its subject)."""

    values: tuple[int, ...] = Field(min_length=2)
    chance_bp: tuple[int, ...]
    months: int = Field(ge=0)

    @model_validator(mode="after")
    def _check(self) -> Self:
        if len(self.values) != len(self.chance_bp):
            raise ValueError("a step table needs one chance a step")
        if list(self.values) != sorted(set(self.values)) or self.values[0] <= 0:
            raise ValueError("a step table's values rise from above 0")
        if list(self.chance_bp) != sorted(self.chance_bp, reverse=True) or self.chance_bp[-1] < 0:
            raise ValueError("a larger step is never likelier than a smaller one")
        return self


class TruceTable(StepTable):
    """`values` are months of truce; `chance_bp` multiplies PL-M7b's own chance."""


class SupplierTable(StepTable):
    per_month_bp: int = Field(ge=0)
    record_cap_bp: int = Field(ge=0, le=BP)
    clean_months: int = Field(ge=1)


class ProducerTable(StepTable):
    on_time_bp: int = Field(ge=0)
    late_bp: int = Field(ge=0)
    record_cap_bp: int = Field(ge=0, le=BP)
    home_region: str
    present_bp: int = Field(ge=0, le=BP)


class TollTable(StepTable):
    temper_weight_bp: int = Field(ge=0, le=BP)
    relation_weight_bp: int = Field(ge=0, le=BP)


class CouncilTable(StepTable):
    confidence_weight_bp: int = Field(ge=0, le=BP)


class SitdownsBalance(_Strict):
    energy: int = Field(ge=0)
    wait_months: int = Field(ge=1)
    walkout_wait_months: int = Field(ge=1)
    walkout_relation: int = Field(ge=0, le=100)
    results_kept: int = Field(ge=1)
    patience: Band
    refused_cost: int = Field(ge=1)
    far_cost: int = Field(ge=1)
    press_cost: int = Field(ge=0)
    speaker: dict[str, float]
    rival_traits: dict[str, dict[str, float]]
    talks: TalksConfig
    truce: TruceTable
    supplier: SupplierTable
    producer: ProducerTable
    toll: TollTable
    council: CouncilTable

    @model_validator(mode="after")
    def _check(self) -> Self:
        if set(self.talks.kinds) != {TALK}:
            raise ValueError(f"sitdowns.talks.kinds must define exactly {TALK!r}")
        kind = self.talks.kinds[TALK]
        if set(kind.moves) != set(MOVES):
            raise ValueError(f"sitdowns.talks: the moves are {list(MOVES)}")
        if set(kind.outputs) != {GOODWILL}:
            raise ValueError(f"sitdowns.talks moves exactly {GOODWILL!r}")
        if set(kind.topic_effects) != set(TOPICS) or int(kind.prompts.hi) > len(TOPICS):
            raise ValueError(f"sitdowns.talks: one table for each of {list(TOPICS)}")
        if kind.requires != {COMMON_GROUND: COMMON_GROUND} or kind.cites != ("reason",):
            raise ValueError("sitdowns.talks: common ground needs its flag; reason names a fact")
        if self.patience.lo < 1:
            raise ValueError("sitdowns.patience starts from 1")
        if abs(sum(self.speaker.values()) - 1) > 1e-9:  # tunable-exempt: weights sum to 1
            raise ValueError("sitdowns.speaker weights sum to 1")
        if self.walkout_wait_months < self.wait_months:
            raise ValueError("a counterpart that left waits at least as long as one that did not")
        for about in (self.supplier, self.producer, self.toll):
            if about.values[-1] >= BP or about.months < 1:
                raise ValueError("a price or toll cut is under 100% and runs for a month or more")
        return self

    def table(self, about: str) -> StepTable:
        table = getattr(self, about)
        assert isinstance(table, StepTable)
        return table

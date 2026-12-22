"""Research's data (PL-M11; ADR PL-0014; spec 15.1; v2 design pack section 4).

`research.yaml` holds the six branches and their nodes. A node is a name, a branch, a cost in
dirty cash and months, prerequisites, and modifiers on keys the engine already reads
(`plaza.sim.research.keys`). Founding nodes are v1's process families and equipment tiers:
known on their v1 dates at no cost; a family may also carry an `early` project that opens it
before its date. `balance.yaml`'s `research` section holds the tunable numbers. Every name is a
label and every summary names an effect, never a method (ADR PL-0008).
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator
from simcore.people.config import KEY_PATTERN

from plaza.sim.research.keys import CAPABILITIES, KEYS, RIVAL_KEYS

# The six branches in the brief's fixed order; the Research screen's columns.
BRANCH_KEYS: Final = (
    "production",
    "logistics",
    "concealment",
    "finance",
    "security",
    "organisation",
)

type NodeKind = Literal["founding", "research"]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


def _check_month(ym: tuple[int, int], what: str) -> None:
    if not 1 <= ym[1] <= 12:  # tunable-exempt: months of the year
        raise ValueError(f"{what}: month {ym[1]} is not 1-12")


class Branch(_Strict):
    key: str = Field(pattern=KEY_PATTERN)
    label: str = Field(min_length=1)
    skill: str = Field(pattern=KEY_PATTERN)  # the researcher's skill that speeds its projects


class Modifier(_Strict):
    key: str  # one of `keys.KEYS`
    bp: int  # signed basis points on the key's value (-1,000 is -10%)

    @model_validator(mode="after")
    def _known(self) -> Modifier:
        if self.key not in KEYS:
            raise ValueError(f"modifier key {self.key!r} is not one the engine reads")
        if self.bp == 0:
            raise ValueError(f"modifier {self.key}: 0 bp changes nothing")
        return self


class Decay(_Strict):
    capability: str  # the agency capability whose level the node is rated against
    rated_level: int = Field(ge=0, le=5)

    @model_validator(mode="after")
    def _known(self) -> Decay:
        if self.capability not in CAPABILITIES:
            raise ValueError(f"decay: {self.capability!r} is not an agency capability")
        return self


class Founding(_Strict):
    """What a founding node stands for: one equipment tier or one process family."""

    tier: str | None = None
    family: str | None = None

    @model_validator(mode="after")
    def _one(self) -> Founding:
        if (self.tier is None) == (self.family is None):
            raise ValueError("a founding node names exactly one tier or one family")
        return self


class Early(_Strict):
    """A founding family that can be researched before it opens to everyone. PL-M12: with no
    date, from the month a generated control prompts it."""

    available_from: tuple[int, int] | None = None
    cost_cents: int = Field(gt=0)
    months: int = Field(ge=1)

    @model_validator(mode="after")
    def _month(self) -> Early:
        if self.available_from is not None:
            _check_month(self.available_from, "early")
        return self


class Node(_Strict):
    id: int = Field(ge=1)
    key: str = Field(pattern=KEY_PATTERN)
    name: str = Field(min_length=1)
    branch: str
    kind: NodeKind
    summary: str = Field(min_length=1)
    tier: int = Field(ge=0, le=3, default=0)  # I-III for research nodes; 0 for founding
    cost_cents: int = Field(ge=0, default=0)
    months: int = Field(ge=0, default=0)
    requires: tuple[str, ...] = ()
    available_from: tuple[int, int] | None = None
    modifiers: tuple[Modifier, ...] = ()
    decay: Decay | None = None
    rival_key: str | None = None
    founding: Founding | None = None
    early: Early | None = None

    @model_validator(mode="after")
    def _check(self) -> Node:
        if self.branch not in BRANCH_KEYS:
            raise ValueError(f"node {self.key}: unknown branch {self.branch!r}")
        if self.available_from is not None:
            _check_month(self.available_from, f"node {self.key}")
        if self.kind == "founding":
            if self.founding is None or self.modifiers or self.cost_cents or self.months:
                raise ValueError(f"node {self.key}: a founding node has no cost or modifiers")
            if self.early is not None and self.founding.family is None:
                raise ValueError(f"node {self.key}: only a family can be researched early")
        else:
            if self.founding is not None or self.early is not None:
                raise ValueError(f"node {self.key}: a research node founds nothing")
            if self.cost_cents <= 0 or self.months <= 0 or not self.modifiers:
                raise ValueError(f"node {self.key}: a research node needs cost, months, effect")
        if self.rival_key is not None and self.rival_key not in RIVAL_KEYS:
            raise ValueError(f"node {self.key}: unknown rival key {self.rival_key!r}")
        return self

    @property
    def researchable(self) -> bool:
        return self.kind == "research" or self.early is not None

    def project_cost(self) -> tuple[int, int]:
        """(cost in cents, months at base speed) of researching it."""
        if self.early is not None:
            return self.early.cost_cents, self.early.months
        return self.cost_cents, self.months

    def start_from(self) -> tuple[int, int] | None:
        """The first month a project on it may start."""
        return self.early.available_from if self.early is not None else self.available_from


class ResearchFile(_Strict):
    branches: tuple[Branch, ...]
    nodes: tuple[Node, ...]

    @model_validator(mode="after")
    def _check(self) -> ResearchFile:
        if tuple(b.key for b in self.branches) != BRANCH_KEYS:
            raise ValueError(f"research branches must be {BRANCH_KEYS} in that order")
        ids = [n.id for n in self.nodes]
        keys = [n.key for n in self.nodes]
        if len(set(ids)) != len(ids) or len(set(keys)) != len(keys):
            raise ValueError("research node ids and keys must be unique")
        if ids != sorted(ids):
            raise ValueError("research nodes must be listed by id")
        known = set(keys)
        for n in self.nodes:
            for r in n.requires:
                if r not in known:
                    raise ValueError(f"node {n.key}: requires unknown node {r!r}")
        order = {k: i for i, k in enumerate(keys)}
        for n in self.nodes:  # prerequisites come first, so the tree has no cycle
            if any(order[r] >= order[n.key] for r in n.requires):
                raise ValueError(f"node {n.key}: a prerequisite must be listed before it")
        return self

    def by_key(self, key: str) -> Node | None:
        return next((n for n in self.nodes if n.key == key), None)

    def branch(self, key: str) -> Branch:
        return next(b for b in self.branches if b.key == key)

    def of_branch(self, branch: str) -> tuple[Node, ...]:
        return tuple(n for n in self.nodes if n.branch == branch)

    def founding_family(self, family: str) -> Node | None:
        return next(
            (n for n in self.nodes if n.founding is not None and n.founding.family == family),
            None,
        )


class ResearchBalance(_Strict):
    """`balance.yaml` `research`: the tunable numbers (ADR PL-0014)."""

    enabled: bool  # off: no research phase, no research action (v1 exactly)
    rivals_enabled: bool  # off: rivals do not research (the equivalence switch, sub-task 4)
    ref_skill: float = Field(ge=1.0, le=20.0)  # a researcher's skill above this speeds work
    skill_step_bp: int = Field(ge=0)  # speed added per skill point above ref_skill
    style_bp: int = Field(ge=0)  # speed added for the `researcher` work style
    max_speed_bp: int = Field(ge=10_000)  # the most a researcher can speed a project
    decay_bp: int = Field(ge=0, le=10_000)  # a concealment node's effect lost a level above rating
    caps_bp: Mapping[str, int]  # the largest |sum| of a key's modifiers for one organisation
    rival_speed_bp: int = Field(gt=0)  # a rival project's speed (no researcher)
    rival_need_heat_bp: int = Field(ge=0)  # concealment's weight rises with a rival's heat
    rival_cash_months: int = Field(ge=0)  # a rival starts only with this many months' costs
    rival_band_lines: tuple[int, int]  # nodes in a branch for "some", then "much" (shown bands)

    @model_validator(mode="after")
    def _caps(self) -> ResearchBalance:
        if set(self.caps_bp) != set(KEYS):
            raise ValueError(f"research.caps_bp must give every key: {sorted(KEYS)}")
        if any(v <= 0 for v in self.caps_bp.values()):
            raise ValueError("research.caps_bp must be positive")
        if not 0 < self.rival_band_lines[0] < self.rival_band_lines[1]:
            raise ValueError("research.rival_band_lines must rise from above 0")
        return self

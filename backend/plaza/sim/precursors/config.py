"""The schema of `precursor_eras.yaml` and of `balance.yaml`'s `eras` (PL-M12; ADR PL-0022).

A control names a dated entry of `policy_shocks.yaml` and the precursors it reaches; a naming
holds the generic name a precursor carries until a public list names it; an era family names the
control that prompts it. Nothing links one precursor to another (ADR PL-0008).
"""

from __future__ import annotations

from typing import Final, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

BP: Final = 10_000  # tunable-exempt: basis points
GENERATED: Final = "generated"  # prompted or listed by one of PL-M13's generated controls

type StepKind = Literal["shown", "listing", "tightening"]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Control(_Strict):
    entry: str  # a policy_shocks.yaml id
    step: StepKind
    nodes: tuple[str, ...] = ()
    scope: Literal["listed"] | None = None  # every synthetic precursor on a list when it lands
    region: str | None = None  # with a scope: only nodes whose suppliers sit there
    lands: tuple[int, int] | None = None  # overrides the entry's in_force_ym

    @model_validator(mode="after")
    def _check(self) -> Self:
        if bool(self.nodes) == (self.scope is not None):
            raise ValueError(f"control {self.entry}: give nodes or a scope, not both")
        if self.region is not None and self.scope is None:
            raise ValueError(f"control {self.entry}: a region narrows a scope")
        if self.scope is not None and self.step != "tightening":
            raise ValueError(f"control {self.entry}: a scope can only tighten")
        return self


class Naming(_Strict):
    node: str
    unlisted: str = Field(min_length=1)  # shown until a list names the node
    listed_by: str  # a policy_shocks.yaml id, or `generated`


class EraFamily(_Strict):
    family: str
    prompted_by: str  # a policy_shocks.yaml id, or `generated`


class ErasFile(_Strict):
    controls: tuple[Control, ...]
    nodes: tuple[Naming, ...]
    families: tuple[EraFamily, ...]

    @model_validator(mode="after")
    def _unique(self) -> Self:
        for label, keys in (
            ("node", [n.node for n in self.nodes]),
            ("family", [f.family for f in self.families]),
            ("control", [f"{c.entry}/{c.step}" for c in self.controls]),
        ):
            if len(keys) != len(set(keys)):
                raise ValueError(f"precursor eras: duplicate {label}")
        return self

    def naming(self, node: str) -> Naming | None:
        return next((n for n in self.nodes if n.node == node), None)


class StepTerms(_Strict):
    cost_bp: int = Field(ge=0)  # share of the base cost added
    risk_bp: int = Field(ge=0, le=BP)  # scheduling risk added
    tracking: int = Field(ge=0)  # tracking points added
    drop_bp: int = Field(ge=0, le=BP)  # each supplier's chance to stop trading in it


class ErasBalance(_Strict):
    enabled: bool
    listing: StepTerms
    tightening: StepTerms
    cost_cap_bp: int = Field(ge=BP)
    risk_cap_bp: int = Field(ge=0, le=BP)
    generated_lands_months: int = Field(ge=0)
    opens_months: int = Field(ge=1)
    rival_start_bp: int = Field(ge=0, le=BP)
    lead_output_bp: int = Field(ge=0)
    lead_months: int = Field(ge=0)

    def step(self, kind: StepKind) -> StepTerms | None:
        """A step's terms; None for one that is only shown."""
        return {"shown": None, "listing": self.listing, "tightening": self.tightening}[kind]

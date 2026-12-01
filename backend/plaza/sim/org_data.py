"""Schemas for the organisation's structure and seats (PL-M2; spec 3, 11.2; ADR PL-0013).

Data files: `org.yaml` (unit kinds and compartment levels) and `seats.yaml` (the four seats,
sim-core's `SeatSchema` narrowed to Plaza's words). Balance sections: `org` (sim-core's
`OrgTerms`, the unlock and Plaza's coordination terms), `compartments` (each level's
overhead), `seats` (sim-core's `SeatScoreTerms` and the seats' effect coefficients) and
`authority` (sim-core's `QualityTerms`). All validated at load (TST ADR-0008).
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator
from simcore.org.seats import SeatSchema, SeatsSchema

type UnitParent = Literal["root", "crew", "cell", "region"]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


# --- org.yaml ----------------------------------------------------------------------------


class UnitKind(_Strict):
    key: Literal["crew", "cell", "region"]
    label: str = Field(min_length=1)
    summary: str = Field(min_length=1)
    parents: tuple[UnitParent, ...] = Field(min_length=1)  # where a unit of this kind may sit
    leader_min_rank: str  # the lowest rank that may lead it (roles.yaml)
    compartmented: bool = False  # has a compartment level (cells)
    zone: bool = False  # covers a zone of the map (regions; one per zone)
    unlock: Literal["start", "cells"]  # "cells": from org.cells_unlock_members


class CompartmentLevel(_Strict):
    key: Literal["open", "standard", "tight"]
    label: str = Field(min_length=1)
    summary: str = Field(min_length=1)


class OrgData(_Strict):
    unit_kinds: tuple[UnitKind, ...] = Field(min_length=1)
    compartment_levels: tuple[CompartmentLevel, ...]  # loosest first
    default_level: str

    @model_validator(mode="after")
    def _check(self) -> OrgData:
        keys = [k.key for k in self.unit_kinds]
        if len(keys) != len(set(keys)):
            raise ValueError("duplicate unit kinds")
        for kind in self.unit_kinds:
            for parent in kind.parents:
                if parent != "root" and parent not in keys:
                    raise ValueError(f"unit kind {kind.key}: unknown parent {parent!r}")
        levels = [lv.key for lv in self.compartment_levels]
        if levels != ["open", "standard", "tight"]:
            raise ValueError("compartment_levels must be open, standard, tight in that order")
        if self.default_level not in levels:
            raise ValueError(f"unknown default_level {self.default_level!r}")
        return self

    def kind(self, key: str) -> UnitKind:
        for k in self.unit_kinds:
            if k.key == key:
                return k
        raise KeyError(key)

    def level_keys(self) -> tuple[str, ...]:
        return tuple(lv.key for lv in self.compartment_levels)


# --- seats.yaml --------------------------------------------------------------------------


class PlazaSeat(SeatSchema):
    """sim-core's seat narrowed to Plaza (spec 11.2): any member at `min_rank` or above who is
    not the leader may sit; one slot each. `milestone` names when an inert seat gains its
    effect and authority (empty: it has them now)."""

    who: Literal["member"]
    slots: Literal["one"]
    min_rank: str
    milestone: str = ""


class Seats(SeatsSchema):
    seats: tuple[PlazaSeat, ...] = Field(min_length=1)

    def seat(self, key: str) -> PlazaSeat:
        for s in self.seats:
            if s.key == key:
                return s
        raise KeyError(key)


# --- balance.yaml sections ---------------------------------------------------------------


class Bands(_Strict):
    lo: float
    hi: float


class ReorgBalance(_Strict):
    move: float
    new_leader_members: float
    replaced_leader: float
    dissolve_members: float


class DelegateCosts(_Strict):
    """Energy points each of a delegate's requests costs (TST formulas.md 13.10)."""

    open_search: int = Field(ge=0)
    interview: int = Field(ge=0)
    scout: int = Field(ge=0)
    offer: int = Field(ge=0)
    close_search: int = Field(ge=0)

    def of(self, kind: str) -> int:
        value = getattr(self, kind)
        assert isinstance(value, int)
        return value


class OrgBalance(_Strict):
    """sim-core's `OrgTerms` and `ReorgTerms`, the unlock and Plaza's coordination terms."""

    cells_unlock_members: int = Field(gt=0)
    span_base: int = Field(ge=1)
    span_per_leadership: float = Field(gt=0)
    manager_morale_slope: float
    manager_morale_cap: float = Field(ge=0)
    manager_label_bands: Bands
    mentor_tag_bonus: float
    mentoring_neutral: float
    mentoring_divisor: float = Field(gt=0)
    growth_mult_min: float = Field(gt=0)
    growth_mult_max: float = Field(gt=0)
    pitch_per_recruiting: float
    pitch_neutral: float
    raise_threshold_bp: int = Field(ge=0)
    manager_keys: tuple[str, str, str]  # Plaza's leadership, communication, mentoring skills
    reorg: ReorgBalance
    layer_overhead_bp: int = Field(ge=0, le=10_000)
    overspan_overhead_bp: int = Field(ge=0, le=10_000)
    max_overhead_bp: int = Field(ge=0, le=10_000)
    delegate_energy: int = Field(ge=0)
    delegate_reserve: int = Field(ge=0)
    delegate_costs: DelegateCosts
    plan_target_max: int = Field(ge=1)
    plan_ratio_bp: tuple[int, int]

    @model_validator(mode="after")
    def _check(self) -> OrgBalance:
        lo, hi = self.plan_ratio_bp
        if not 0 < lo <= hi:
            raise ValueError("org.plan_ratio_bp must be an ascending positive range")
        if self.growth_mult_min > self.growth_mult_max:
            raise ValueError("org.growth_mult_min must not exceed growth_mult_max")
        return self


class LevelBalance(_Strict):
    overhead_bp: int = Field(ge=0, le=10_000)  # share of a member's month spent on coordination


class CompartmentsBalance(_Strict):
    open: LevelBalance
    standard: LevelBalance
    tight: LevelBalance

    def of(self, level: str) -> LevelBalance:
        value = getattr(self, level)
        assert isinstance(value, LevelBalance)
        return value

    @model_validator(mode="after")
    def _ordered(self) -> CompartmentsBalance:
        if not self.open.overhead_bp <= self.standard.overhead_bp <= self.tight.overhead_bp:
            raise ValueError("compartments: overhead must not fall as a cell tightens")
        return self


class SeatEffects(_Strict):
    second_span: float = Field(ge=0)  # extra reports on the leader's span limit per unit of e
    security_overhead: float = Field(ge=0, le=1)  # cut in cell overhead per unit of e


class SeatsBalance(_Strict):
    """sim-core's `SeatScoreTerms` and Plaza's seat effects."""

    vacant_effect: float
    score_mid: float
    score_span: float = Field(gt=0)
    effect_range: tuple[float, float]
    fit_bands: tuple[float, float, float]
    candidates_shown: int = Field(ge=1)
    effects: SeatEffects

    @model_validator(mode="after")
    def _check(self) -> SeatsBalance:
        lo, hi = self.effect_range
        if not lo <= self.vacant_effect <= hi:
            raise ValueError("seats.vacant_effect must lie in effect_range")
        if list(self.fit_bands) != sorted(self.fit_bands):
            raise ValueError("seats.fit_bands must ascend")
        return self


class Quality(_Strict):
    base: float
    per_score: float
    min: float = Field(ge=0, le=1)
    max: float = Field(ge=0, le=1)


class AuthorityBalance(_Strict):
    energy_per_month: int = Field(ge=0)
    quality: Quality
    keep_decision_turns: int = Field(ge=1)

"""Schemas for the front types and the `books` section of balance.yaml (PL-M4; ADR PL-0003;
ADR PL-0008; TST ADR-0008).

`front_types.yaml` lists the clean-book businesses a front can be: a category with abstract
stats (price, lawful revenue, cost share, plausible laundering share, ceiling, fee, leakage and
audit chance) and a one-line news-level description. Nothing in it says how value moves through
a front (ADR PL-0008 section 2): laundering is one verb with numbers.

Every number is a balance-tuned fiction, calibrated at PL-M10 (balance.yaml gives each tuned key's
value before). Money is integer cents; rates are basis points.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Final, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

BP: Final = 10_000  # tunable-exempt: basis points in one
DESCRIPTION_MAX: Final = 160  # tunable-exempt: a front type's description is one news-level line


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


def _unique(label: str, values: Sequence[str | int]) -> None:
    if len(values) != len(set(values)):
        raise ValueError(f"duplicate {label}")


def _range(label: str, pair: tuple[int, int]) -> None:
    if pair[0] > pair[1]:
        raise ValueError(f"{label}: low above high")


# --- front_types.yaml --------------------------------------------------------------------------


class FrontType(_Strict):
    id: int = Field(gt=0)
    key: str
    name: str
    description: str = Field(min_length=1, max_length=DESCRIPTION_MAX)
    price_cents: int = Field(gt=0)  # the price of buying one (clean book, C1100_fronts)
    revenue_cents: int = Field(gt=0)  # a month's lawful revenue at standard
    cost_bp: int = Field(ge=0, le=BP)  # its lawful costs as a share of revenue
    plausible_bp: int = Field(gt=0, le=BP)  # plausible laundering a month, share of revenue
    ceiling_bp: int = Field(ge=BP)  # the most it can take, as a share of plausible
    fee_bp: int = Field(ge=0, lt=BP)  # the front's fee on each amount laundered
    leakage_bp: int = Field(ge=0, lt=BP)  # lost crossing the bridge (fixed by type)
    audit_bp: int = Field(ge=0, le=BP)  # a month's audit chance at no exposure
    revenue_noise_sd_bp: int = Field(ge=0, le=BP)  # sd of a month's lawful revenue noise
    zones: tuple[str, ...] = Field(min_length=1)  # plazas.yaml zones it may open in

    @property
    def bridge(self) -> str:
        """Its laundering bridge's code in the chart (one bridge per type; Reece's decision 2)."""
        return f"launder.{self.key}"


class FrontTypes(_Strict):
    types: tuple[FrontType, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def _check(self) -> Self:
        _unique("front type ids", [t.id for t in self.types])
        _unique("front type keys", [t.key for t in self.types])
        if [t.id for t in self.types] != sorted(t.id for t in self.types):
            raise ValueError("front types must be listed by id")
        return self

    def by_key(self, key: str) -> FrontType | None:
        return next((t for t in self.types if t.key == key), None)


# --- balance.yaml: books ---------------------------------------------------------------------


class TheftTerms(_Strict):
    floor_cents: int = Field(ge=0)  # dirty cash above which theft is possible
    bp_per_100k: int = Field(ge=0, le=BP)  # monthly chance per $100,000 above the floor
    cap_bp: int = Field(ge=0, le=BP)  # the chance's cap
    share_bp: int = Field(ge=0, le=BP)  # share of the excess lost when it happens


class FinancierTerms(_Strict):
    count: int = Field(gt=0)
    rate_bp: tuple[int, int]  # a month's interest, drawn per financier
    limit_cents: tuple[int, int]  # the most it lends this organisation at once
    term_months: tuple[int, int]  # months to repay a loan in equal principal shares
    patience: tuple[int, int]  # hidden: missed instalments tolerated before refusing new loans
    default_after_missed: int = Field(gt=0)  # missed instalments in a row that make a default
    memory_months: int = Field(ge=0)  # months a default bars new loans
    rate_step_bp: int = Field(ge=0)  # the rate's rise for this organisation after a default
    name_first: tuple[str, ...] = Field(min_length=1)  # fictional names (ADR PL-0008 section 3)
    name_second: tuple[str, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def _check(self) -> Self:
        for label, pair in (
            ("rate_bp", self.rate_bp),
            ("limit_cents", self.limit_cents),
            ("term_months", self.term_months),
            ("patience", self.patience),
        ):
            _range(f"books.financiers.{label}", pair)
            if pair[0] < 0:
                raise ValueError(f"books.financiers.{label} must not be negative")
        if self.term_months[0] < 1 or self.limit_cents[0] < 1:
            raise ValueError("books.financiers: a loan needs a term and a limit")
        return self


class BooksBalance(_Strict):
    exposure_gain_bp: int = Field(ge=0)  # exposure added per plausible's worth of excess
    exposure_decay_bp: int = Field(ge=0, le=BP)  # exposure lost a month at or below plausible
    audit_penalty_bp: int = Field(ge=0)  # an audit's penalty, share of the month's revenue
    audit_frozen_months: int = Field(ge=0)  # months a front takes nothing after an audit
    cash_purchase_premium_bp: int = Field(ge=0, lt=BP)  # extra lost buying a front with dirty cash
    accountant_fee_bp: int = Field(ge=0, le=BP)  # the Accountant's fee, share of the type's fee
    background_front: dict[str, str]  # background -> a front type it starts with (free)
    missed_pay_morale: float = Field(ge=0)  # morale points lost a month per member owed pay
    theft: TheftTerms
    financiers: FinancierTerms


BOOKS_SECTIONS: Final = (("front_types", FrontTypes),)

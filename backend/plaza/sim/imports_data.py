"""The imports' balance terms (PL-M7c sub-tasks 2 and 4-5; brief questions 5-7).

An imported product is bought from generated, off-map producers and delivered along an import
lane to a port or crossing. Every number is a balance-tuned fiction (ADR PL-0008) and A,
calibrated at PL-M10 (balance.yaml gives each tuned key's value before).
"""

from __future__ import annotations

from typing import Final, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

BP: Final = 10_000  # tunable-exempt: basis points in one


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


def _range(name: str, pair: tuple[int, int]) -> None:
    lo, hi = pair
    if lo > hi:
        raise ValueError(f"imports.{name}: the low end must not exceed the high end")


class ProducerTerms(_Strict):
    """Producers drawn at the turn before the first month (stream `producer`, key its id)."""

    count: int = Field(gt=0)
    regions: tuple[str, ...] = Field(min_length=1)  # source regions, in turn by producer id
    reliability_bp: tuple[int, int]  # hidden: the chance a month brings an offer
    price_bp: tuple[int, int]  # hidden: the base price factor
    name_first: tuple[str, ...] = Field(min_length=1)
    name_second: tuple[str, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def _ranges(self) -> Self:
        _range("producers.reliability_bp", self.reliability_bp)
        _range("producers.price_bp", self.price_bp)
        if not (self.reliability_bp[0] > 0 and self.reliability_bp[1] <= BP):
            raise ValueError("imports.producers.reliability_bp must lie in 1-10,000")
        return self


class OfferTerms(_Strict):
    """Each producer's monthly offer, drawn whether or not the player buys."""

    lots: tuple[int, int]
    quality_bp: tuple[int, int]
    price_noise_bp: tuple[int, int]  # the month's price against the producer's factor

    @model_validator(mode="after")
    def _ranges(self) -> Self:
        _range("offers.lots", self.lots)
        _range("offers.quality_bp", self.quality_bp)
        _range("offers.price_noise_bp", self.price_noise_bp)
        if self.lots[0] <= 0:
            raise ValueError("imports.offers.lots must be positive")
        return self


class PaymentTerms(_Strict):
    """Payment for arrived lots only, from dirty cash at home: each bill whole or not at all,
    oldest first (question 7)."""

    due_months: int = Field(ge=0)
    late_price_bp: int = Field(ge=0)
    late_decay_bp: int = Field(ge=0, le=BP)
    refuse_late_months: int = Field(gt=0)


class ImportsBalance(_Strict):
    enabled: bool = True
    product: str  # the imported product the producers sell
    price_ref_bp: int = Field(gt=0)  # a lot's price at factor 1, against its reference price
    producers: ProducerTerms
    offers: OfferTerms
    payment: PaymentTerms

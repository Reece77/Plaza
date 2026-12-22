"""Schemas for the supply graph and the `supply` section of balance.yaml (PL-M3b; spec 6-7;
ADR PL-0008; TST ADR-0008).

Four files in `backend/plaza/data/`: `precursors.yaml` (supply nodes named as public control
lists name them), `reagent_categories.yaml` (generic categories only), `process_families.yaml`
(named eras) and `equipment_tiers.yaml` (names and abstract ratings). The graph is linked by
"requires" only: a product requires reagent categories; a process family of a product accepts
precursors; a precursor names other precursors only as `substitutes`. No node says how
anything is made, and no figure ties a supply to an output (ADR PL-0008 section 2).

Every number is a balance-tuned fiction in abstract lots and supply units, calibrated at PL-M10
(balance.yaml gives each tuned key's value before). Money is integer cents; rates are basis points.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Final, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from plaza.sim.world_data import RATING_MAX, RATING_MIN, Product, ProductKind

BP: Final = 10_000  # tunable-exempt: basis points in one
MONTHS: Final = 12  # tunable-exempt: the calendar

type SiteKindKey = Literal["field", "small_lab", "industrial_lab"]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


def _unique(label: str, values: Sequence[str | int]) -> None:
    if len(values) != len(set(values)):
        raise ValueError(f"duplicate {label}")


def _check_month(ym: tuple[int, int], what: str) -> None:
    if not 1 <= ym[1] <= MONTHS:
        raise ValueError(f"{what}: month must be 1..12")


# --- precursors.yaml -------------------------------------------------------------------------


class Precursor(_Strict):
    id: int = Field(gt=0)
    key: str
    # PL-M7c: a plant input is the controlled plant a family requires, named as the 1961
    # Single Convention names it; a precursor is named as a control list names it.
    kind: Literal["precursor", "plant_input"] = "precursor"
    name: str  # as the cited control list names it
    control_list: str = Field(min_length=1)  # the list (and year) that names it
    source_region: str
    cost_cents: int = Field(gt=0)  # one supply unit
    scheduling_risk_bp: int = Field(ge=0, le=BP)
    tracking: int = Field(ge=RATING_MIN, le=RATING_MAX)  # stored for PL-M5
    substitutes: tuple[str, ...] = ()
    available_from: tuple[int, int] | None  # None: dated by a generated control (PL-M12)

    @model_validator(mode="after")
    def _check(self) -> Self:
        if self.available_from is not None:
            _check_month(self.available_from, f"precursor {self.key}")
        if self.key in self.substitutes:
            raise ValueError(f"precursor {self.key} cannot substitute for itself")
        return self


class Precursors(_Strict):
    precursors: tuple[Precursor, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def _check(self) -> Self:
        _unique("precursor ids", [p.id for p in self.precursors])
        _unique("precursor keys", [p.key for p in self.precursors])
        keys = {p.key for p in self.precursors}
        for p in self.precursors:
            for sub in p.substitutes:
                if sub not in keys:
                    raise ValueError(f"precursor {p.key}: unknown substitute {sub!r}")
        return self

    def by_key(self, key: str) -> Precursor | None:
        return next((p for p in self.precursors if p.key == key), None)


# --- reagent_categories.yaml -----------------------------------------------------------------


class ReagentCategory(_Strict):
    id: int = Field(gt=0)
    key: str
    name: str
    source_region: str
    cost_cents: int = Field(gt=0)
    tracking: int = Field(ge=RATING_MIN, le=RATING_MAX)


class ReagentCategories(_Strict):
    categories: tuple[ReagentCategory, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def _check(self) -> Self:
        _unique("reagent category ids", [c.id for c in self.categories])
        _unique("reagent category keys", [c.key for c in self.categories])
        return self

    def by_key(self, key: str) -> ReagentCategory | None:
        return next((c for c in self.categories if c.key == key), None)


# --- process_families.yaml -------------------------------------------------------------------


class ProcessFamily(_Strict):
    id: int = Field(gt=0)
    key: str
    name: str
    product: str
    era: str = Field(min_length=1)  # one news-level line
    available_from: tuple[int, int] | None  # None: dated by a generated control (PL-M12)
    accepts: tuple[str, ...] = ()  # precursor keys
    cost_bp: int = Field(gt=0)
    quality_ceiling_bp: int = Field(gt=0, le=BP)
    heat: int = Field(ge=RATING_MIN, le=RATING_MAX)

    @model_validator(mode="after")
    def _check(self) -> Self:
        if self.available_from is not None:
            _check_month(self.available_from, f"family {self.key}")
        _unique(f"precursors accepted by {self.key}", list(self.accepts))
        return self


class ProcessFamilies(_Strict):
    families: tuple[ProcessFamily, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def _check(self) -> Self:
        _unique("family ids", [f.id for f in self.families])
        _unique("family keys", [f.key for f in self.families])
        return self

    def by_key(self, key: str) -> ProcessFamily | None:
        return next((f for f in self.families if f.key == key), None)

    def of_product(self, product: str) -> tuple[ProcessFamily, ...]:
        return tuple(f for f in self.families if f.product == product)


# --- equipment_tiers.yaml --------------------------------------------------------------------


class EquipmentTier(_Strict):
    id: int = Field(gt=0)
    key: str
    name: str
    capacity_lots: int = Field(gt=0)
    supply_count: int = Field(gt=0)  # supply units of each input a month at full plan
    quality_ceiling_bp: int = Field(gt=0, le=BP)
    footprint: int = Field(ge=RATING_MIN, le=RATING_MAX)  # stored for PL-M5
    detectability: int = Field(ge=RATING_MIN, le=RATING_MAX)  # stored for PL-M5
    crew_needed: float = Field(gt=0)
    setup_cents: int = Field(gt=0)
    running_cents: int = Field(ge=0)


class EquipmentTiers(_Strict):
    tiers: tuple[EquipmentTier, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def _check(self) -> Self:
        _unique("tier ids", [t.id for t in self.tiers])
        _unique("tier keys", [t.key for t in self.tiers])
        if [t.id for t in self.tiers] != sorted(t.id for t in self.tiers):
            raise ValueError("tiers must be listed lowest first, in id order")
        return self

    def by_key(self, key: str) -> EquipmentTier | None:
        return next((t for t in self.tiers if t.key == key), None)


# --- balance.yaml `supply` -------------------------------------------------------------------


class SiteKind(_Strict):
    products: tuple[ProductKind, ...] = Field(min_length=1)
    tiers: tuple[str, ...] = Field(min_length=1)  # lowest first


class SupplyRoleWeights(_Strict):
    model_config = ConfigDict(extra="allow", frozen=True)
    default: float = Field(ge=0)

    def of(self, role: str) -> float:
        extra = self.model_extra or {}
        return float(extra.get(role, self.default))

    def roles(self) -> tuple[str, ...]:
        return tuple(sorted(self.model_extra or {}))


class QualityTier(_Strict):
    key: str
    label: str
    from_bp: int = Field(ge=0, le=BP)
    price_bp: int = Field(gt=0)


def _pair(value: tuple[int, int], what: str) -> None:
    if value[0] > value[1]:
        raise ValueError(f"supply.{what}: low end above high end")


class SupplierTerms(_Strict):
    per_precursor: tuple[int, int]
    per_category: tuple[int, int]
    price_bp: tuple[int, int]
    reliability_bp: tuple[int, int]
    partial_bp: tuple[int, int]
    name_first: tuple[str, ...] = Field(min_length=1)
    name_second: tuple[str, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def _check(self) -> Self:
        for what in ("per_precursor", "per_category", "price_bp", "reliability_bp", "partial_bp"):
            _pair(getattr(self, what), f"suppliers.{what}")
        if self.per_precursor[0] < 1 or self.per_category[0] < 1:
            raise ValueError("supply.suppliers: every node needs at least one supplier")
        for what in ("reliability_bp", "partial_bp"):
            lo, hi = getattr(self, what)
            if not 0 <= lo <= hi <= BP:
                raise ValueError(f"supply.suppliers.{what} must lie in 0-10,000")
        return self


class StartSite(_Strict):
    kind: SiteKindKey
    tier: str
    product: str
    family: str
    background_tier: dict[str, str] = Field(default_factory=dict)


class SupplyBalance(_Strict):
    site_kinds: dict[SiteKindKey, SiteKind]
    role_weight: SupplyRoleWeights
    quality_base_bp: int = Field(ge=0, le=BP)
    quality_crew_bp: int = Field(ge=0, le=BP)
    output_noise_sd_bp: int = Field(ge=0, le=BP)
    quality_noise_sd_bp: int = Field(ge=0, le=BP)
    quality_tiers: tuple[QualityTier, ...] = Field(min_length=1)
    demand_noise_sd_bp: int = Field(ge=0, le=BP)
    scheduling_weight_bp: int = Field(ge=0, le=BP)
    suppliers: SupplierTerms
    start_site: StartSite
    max_sell_cap_lots: int = Field(gt=0)

    @model_validator(mode="after")
    def _check(self) -> Self:
        if self.quality_base_bp + self.quality_crew_bp > BP:
            raise ValueError("supply.quality_base_bp + quality_crew_bp must not exceed 10,000")
        froms = [t.from_bp for t in self.quality_tiers]
        if froms[0] != 0 or froms != sorted(set(froms)):
            raise ValueError("supply.quality_tiers must start at 0 and rise")
        return self

    def tier_of(self, quality_bp: int) -> QualityTier:
        """The quality tier a quality falls in."""
        found = self.quality_tiers[0]
        for tier in self.quality_tiers:
            if quality_bp >= tier.from_bp:
                found = tier
        return found

    def tier_index(self, quality_bp: int) -> int:
        """1-based tier number (1 low ... 4 premium)."""
        return self.quality_tiers.index(self.tier_of(quality_bp)) + 1


def product_site_kinds(
    product: Product, site_kinds: Mapping[SiteKindKey, SiteKind]
) -> tuple[str, ...]:
    """The site kinds that may make a product (PL-M7c): its own `site_kinds` when it lists
    them, otherwise every kind whose product kinds include its kind; none for an imported
    product."""
    if product.imported:
        return ()
    if product.site_kinds:
        return tuple(k for k in site_kinds if k in product.site_kinds)
    return tuple(k for k, terms in site_kinds.items() if product.kind in terms.products)


SUPPLY_SECTIONS: Final = (
    ("precursors", Precursors),
    ("reagent_categories", ReagentCategories),
    ("process_families", ProcessFamilies),
    ("equipment_tiers", EquipmentTiers),
)

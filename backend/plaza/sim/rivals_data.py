"""Rival organisations' data (PL-M7a; spec 12.1-12.2; ADR PL-0011 question 2).

Two parts: `rivals.yaml` (fictional name parts, the personalities and the size templates) and the
`rivals` section of balance.yaml (generation, the monthly flows at lower fidelity, the December
utility AI, poaching, informing and the rival councils). Every number is a balance-tuned fiction,
calibrated at PL-M10 (balance.yaml gives each tuned key's value before) [A]. Rates are basis points;
money is integer cents; lots are the game's abstract unit.
"""

from __future__ import annotations

from typing import Final, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

BP: Final = 10_000  # tunable-exempt: basis points in one

# The December actions, in the order their noise is drawn (PT's RIVAL_ACTIONS). Appended
# only: a new action draws after the others, so earlier draws do not move.
ACTIONS: Final = ("expand", "poach", "inform", "go_quiet", "launder", "contest", "ally")
# PL-M7b's: their noise is drawn only while conflict is on, after the first five, so a game
# with conflict off draws as PL-M7a did.
WAR_ACTIONS: Final = ("contest", "ally")
# Actions that commit the organisation go to its council first (brief sub-task 5).
COUNCIL_ACTIONS: Final = frozenset({"expand", "contest"})
# War intensities, mildest first (ADR PL-0010; the war itself is PL-M7b).
INTENSITIES: Final = ("pressure", "open_conflict", "all_out")


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


# --- rivals.yaml --------------------------------------------------------------------------------


class NameParts(_Strict):
    """Fictional name parts: a form is filled with a place word or a surname (ADR PL-0008
    section 3; the content guard rejects real organisations' names)."""

    places: tuple[str, ...] = Field(min_length=5)
    forms: tuple[str, ...] = Field(min_length=1)  # "{place}" or "{surname}" in each
    surname_pool: str  # a names.yaml pool for "{surname}" and the figures' names

    @model_validator(mode="after")
    def _forms(self) -> Self:
        for f in self.forms:
            if ("{place}" in f) == ("{surname}" in f):
                raise ValueError(
                    f"rivals.names.forms: {f!r} needs exactly one of {{place}}, {{surname}}"
                )
        if len(set(self.places)) != len(self.places):
            raise ValueError("rivals.names.places: duplicate place word")
        return self


class PersonalityDef(_Strict):
    key: str
    label: str
    summary: str
    weights: dict[str, float]  # an action's weight in its utility; a missing action weighs 0
    toll_factor_bp: int = Field(ge=BP)  # tolls its plazas charge, of logistics.toll_bp
    intensity: str  # its preferred war intensity (PL-M7b)
    truce_bp: int = Field(ge=0, le=BP)  # how readily it accepts a truce (PL-M7b)
    toward_player_bp: int = Field(ge=0)  # poach and contest weights toward the player
    research_bp: dict[str, int] = {}  # PL-M11: weight by research branch (missing: never)


class SizeTemplate(_Strict):
    key: str
    label: str
    plazas: int = Field(gt=0)  # plazas held at New game, a cluster around its home
    pools: dict[str, int]  # members by role
    security: dict[str, float]  # mean security skill (1-20) by role; others take default
    capacity: dict[str, int]  # lots a month by product
    lieutenants: int = Field(ge=0)  # named council members beside the leader
    routes: int = Field(gt=0)  # catalogue routes it runs
    dirty_cents: int = Field(ge=0)  # its starting dirty cash
    clean_cents: int = Field(ge=0)  # its starting clean cash


class MixDef(_Strict):
    """PL-M7c: a named product mix, merged onto a size's capacity (a product listed here
    takes this capacity; 0 drops it)."""

    key: str
    label: str
    capacity: dict[str, int]  # lots a month by product


class RivalsFile(_Strict):
    names: NameParts
    personalities: tuple[PersonalityDef, ...] = Field(min_length=1)
    splinter_personality: str  # a crew that split away (PL-M6) takes this personality
    sizes: tuple[SizeTemplate, ...] = Field(min_length=1)
    mixes: tuple[MixDef, ...] = ()  # PL-M7c: by generated rival slot (balance generation.mixes)

    @model_validator(mode="after")
    def _check(self) -> Self:
        keys = [p.key for p in self.personalities]
        if len(set(keys)) != len(keys):
            raise ValueError("rivals.personalities: duplicate key")
        if self.splinter_personality not in keys:
            raise ValueError("rivals.splinter_personality is not a personality")
        for p in self.personalities:
            unknown = set(p.weights) - set(ACTIONS) - {"contest", "ally", "truce"}
            if unknown:
                raise ValueError(f"rivals.personalities.{p.key}: unknown actions {sorted(unknown)}")
        sizes = [s.key for s in self.sizes]
        if len(set(sizes)) != len(sizes):
            raise ValueError("rivals.sizes: duplicate key")
        return self

    def personality(self, key: str) -> PersonalityDef:
        return next(p for p in self.personalities if p.key == key)

    def size(self, key: str) -> SizeTemplate:
        return next(s for s in self.sizes if s.key == key)

    def mix(self, key: str) -> MixDef | None:
        return next((m for m in self.mixes if m.key == key), None)


# --- balance.yaml: rivals ------------------------------------------------------------------------


class Generation(_Strict):
    sizes: tuple[str, ...] = Field(min_length=1)  # one rival per entry, by org_index
    mixes: tuple[str, ...] = ()  # PL-M7c: each rival's product mix, by org_index (no draw)
    first_id: int = Field(gt=1)  # rival ids start here (the player is 1)
    home_min_distance: int = Field(ge=1)  # edges from the start plaza to a rival's home
    start_control_bp: int = Field(ge=0, le=BP)  # a rival's plazas at New game
    start_loyalty_bp: int = Field(ge=0, le=BP)
    start_morale: float = Field(ge=0, le=100)
    start_confidence: float = Field(ge=0, le=100)  # each council figure's
    default_security: float = Field(ge=1, le=20)  # a pool's mean security skill if unset


class Flows(_Strict):
    """A rival's month at lower fidelity (brief sub-task 4)."""

    output_noise_sd_bp: int = Field(ge=0)  # sd of each product's monthly output
    cost_bp: dict[str, int]  # supply and haul a lot, of the product's reference price
    quality_bp: int = Field(ge=0, le=BP)  # the quality its lots sell at
    pay_cents: int = Field(ge=0)  # a member's monthly pay
    toll_value_bp: int = Field(ge=0, le=BP)  # the share of its cargo's value tolls are charged on
    launder_floor_cents: int = Field(ge=0)  # dirty cash kept back from laundering
    launder_share_bp: int = Field(ge=0, le=BP)  # of dirty cash above the floor, a month
    launder_leakage_bp: int = Field(ge=0, le=BP)  # the rival bridge's leakage
    grow_months_cash: int = Field(ge=0)  # months of costs in cash before pools grow
    grow_bp: int = Field(ge=0, le=BP)  # monthly growth of its members when it grows
    attrition_bp: int = Field(ge=0, le=BP)  # monthly loss of members at morale 0
    target_members_per_plaza: int = Field(gt=0)  # members its staffing wants per plaza held
    morale_drift_bp: int = Field(gt=0, le=BP)  # share of the gap closed a month
    morale_paid: float = Field(ge=0, le=100)  # the morale target when it pays in full
    morale_short: float = Field(ge=0, le=100)  # the target when its cash runs out


class Holdings(_Strict):
    """A rival's plazas, run through sim-core's `AreaRule` (brief sub-task 3)."""

    spread: float = Field(ge=0)  # sd of the owner's monthly quality (run_areas)
    members_full: int = Field(gt=0)  # members per plaza for a full quality share
    base_bp: int = Field(ge=0, le=BP)  # the control target before quality and pressure
    quality_span_bp: int = Field(ge=0, le=BP)  # added at quality 1
    drift_bp: int = Field(gt=0, le=BP)  # share of the gap closed a month
    loyalty_target_bp: int = Field(ge=0, le=BP)
    loyalty_drift_bp: int = Field(gt=0, le=BP)
    pressure_bp: tuple[int, int, int, int]  # on an adjacent player plaza, by strength band


class Heat(_Strict):
    decay_bp: int = Field(ge=0, le=BP)  # a month
    per_1000_lots_bp: int = Field(ge=0)  # a month per 1,000 lots shipped
    per_plaza_bp: int = Field(ge=0)  # a month per plaza held
    quiet_decay_bp: int = Field(ge=0, le=BP)  # extra decay a month while quiet


class CouncilTerms(_Strict):
    drift_bp: int = Field(gt=0, le=BP)  # PT-0007's 0.2
    earnings_span: float = Field(ge=0)  # points at a month's profit as large as its costs
    losses_per_member: float = Field(ge=0)  # points per member lost this year
    split_line: float = Field(ge=0, le=100)  # December: mean confidence below this may split
    split_bp: int = Field(ge=0, le=BP)  # the chance at confidence 0, scaled to the line
    vote_sd: float = Field(gt=0)  # sd of a figure's ballot noise
    vote_confidence_weight: float = Field(ge=0)
    action_utility: float  # a commitment's own term in each figure's ballot


class Ai(_Strict):
    noise_sd: float = Field(ge=0)  # sd of each action's utility noise
    second_action_min: float  # a second action runs when its utility reaches this
    cooldown_months: dict[str, int]
    expand_cash_months: int = Field(ge=0)  # months of costs in cash before it expands
    expand_need: float = Field(ge=0)
    poach_need: float = Field(ge=0)
    inform_need: float = Field(ge=0)
    quiet_line_bp: int = Field(ge=0, le=BP)  # heat above which going quiet is needed
    launder_cash_months: int = Field(ge=0)  # months of costs in dirty cash before it launders
    launder_need: float = Field(ge=0)
    difficulty: dict[str, float]  # contest, poach and inform weights by difficulty
    violence_shock: str  # policy_shocks.yaml id of the violence series
    violence_until_year: int  # the series' last year
    violence_contest: float = Field(ge=1)  # contest weight in those years
    violence_split: float = Field(ge=1)  # December split chance in those years


class Poach(_Strict):
    per_year: int = Field(ge=0)  # approaches a poach action makes
    base_bp: int = Field(ge=0, le=BP)  # the answer's base chance
    cap_bp: int = Field(ge=0, le=BP)
    contacts_intel_bp: int = Field(ge=0)  # intel on the player a defector carries, x exposure
    market_pull_bp: int = Field(ge=0)  # lateral market pull per rival recruiting this month


class Quiet(_Strict):
    months: int = Field(gt=0)
    output_bp: int = Field(ge=0, le=BP)  # output kept while quiet


class Inform(_Strict):
    intel_bp: int = Field(ge=0)  # agency intel an informing rival adds on its target
    min_band: int = Field(ge=1, le=4)  # the heat band (1 raised .. 4 extreme) a target needs


class LaunderAction(_Strict):
    months: int = Field(gt=0)
    share_bp: int = Field(ge=0, le=BP)  # the laundering share while it lasts


class RivalsBalance(_Strict):
    enabled: bool  # false: no rival is generated or acts (equivalence checks, tests)
    generation: Generation
    flows: Flows
    holdings: Holdings
    heat: Heat
    council: CouncilTerms
    ai: Ai
    poach: Poach
    quiet: Quiet
    inform: Inform
    launder: LaunderAction
    strength_bands: tuple[int, int, int]  # members at which a rival is fair, strong, dominant
    news_kept: int = Field(gt=0)  # World news items kept

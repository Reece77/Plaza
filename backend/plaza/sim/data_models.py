"""Pydantic schemas for Plaza's seed and balance data (TST ADR-0008; SC-0006's DataRegistry).

`plaza.loader` reads the YAML files in `backend/plaza/data/`; `DATA` validates each section
here, and invalid data fails at start-up. Money is integer cents; rates are basis points.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from types import MappingProxyType
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from simcore.data import DataRegistry, DataSet
from simcore.kernel.errors import InvalidDataError
from simcore.people.config import (
    KEY_PATTERN,
    REVEAL_ACTIONS,
    AgeBand,
    FamiliarityBalance,
    GrowthBalance,
    LevelCA,
    NamePool,
    RevealBalance,
    SkillNoise,
    Span,
    StrainBalance,
    Tag,
    check_bands,
)

from plaza.sim.abroad_data import HOME_MARKET, AbroadBalance, ExportMarkets
from plaza.sim.agency_data import AgencyBalance
from plaza.sim.automation.config import AutomationBalance, AutomationFile, HolidayBalance
from plaza.sim.books_data import BOOKS_SECTIONS, BooksBalance, FrontTypes
from plaza.sim.conflict_data import ConflictBalance
from plaza.sim.corridors_data import (
    BASE_REGION,
    CorridorsBalance,
    CorridorsFile,
    RegionMap,
    catalogue,
    join_problems,
)
from plaza.sim.council_data import CouncilBalance
from plaza.sim.events_data import EventsBalance, EventsFile, TextsFile
from plaza.sim.family.config import FamilyBalance, FamilyFile
from plaza.sim.heat_data import HeatBalance
from plaza.sim.imports_data import ImportsBalance
from plaza.sim.influence_data import InfluenceBalance, InfluenceFile
from plaza.sim.leader.config import DynastyBalance, LeaderBalance, LeaderFile
from plaza.sim.legitimacy.config import LegitimacyBalance
from plaza.sim.logistics_data import LogisticsBalance
from plaza.sim.org_data import (
    AuthorityBalance,
    CompartmentsBalance,
    OrgBalance,
    OrgData,
    Seats,
    SeatsBalance,
)
from plaza.sim.precursors.config import GENERATED, ErasBalance, ErasFile
from plaza.sim.quality_data import QualityBalance
from plaza.sim.recruit_data import (
    ChannelDef,
    DesertionBalance,
    HiringBalance,
    MoraleBalance,
    PayBalance,
    RegionsBalance,
)
from plaza.sim.research.config import ResearchBalance, ResearchFile
from plaza.sim.rivals_data import ACTIONS as RIVAL_ACTIONS
from plaza.sim.rivals_data import INTENSITIES, RivalsBalance, RivalsFile
from plaza.sim.sitdowns.config import SitdownsBalance
from plaza.sim.supply_data import (
    SUPPLY_SECTIONS,
    EquipmentTiers,
    Precursors,
    ProcessFamilies,
    ReagentCategories,
    SupplyBalance,
    product_site_kinds,
)
from plaza.sim.territory_data import TerritoryBalance
from plaza.sim.world_cycles_data import WorldCycles
from plaza.sim.world_data import (
    WORLD_SECTIONS,
    Agencies,
    Markets,
    PlazaMap,
    PolicyShocks,
    Products,
    Routes,
)

type AccountType = Literal["asset", "liability", "equity", "income", "cost"]
type BookCode = Literal["dirty", "clean"]

# ADR PL-0003 section 6: an account belongs to its book by its code's first letter.
BOOK_PREFIX: Final[dict[str, str]] = {"dirty": "D", "clean": "C"}
MONTHS_PER_YEAR: Final = 12  # tunable-exempt: the calendar
# PL-M6: the accounts the council posts to (plaza.sim.council names them).
COUNCIL_ACCOUNTS: Final = ("D5450_holders_share", "D5460_council_payments", "D1400_holder_purse")
# PL-M18: the clean accounts the leader's life posts to (plaza.sim.leader names them).
LEADER_ACCOUNTS: Final = (
    "C5600_leader_lifestyle",
    "C5610_family_protection",
    "C5620_separation",
    "C3100_estate_out",
)


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


# --- accounts.yaml -------------------------------------------------------------------------


class Account(_Strict):
    code: str
    name: str
    type: AccountType
    book: BookCode

    @model_validator(mode="after")
    def _code_matches_book(self) -> Account:
        if not self.code.startswith(BOOK_PREFIX[self.book]):
            raise ValueError(
                f"account {self.code}: {self.book}-book codes start with {BOOK_PREFIX[self.book]}"
            )
        return self


class Accounts(_Strict):
    accounts: tuple[Account, ...]

    @model_validator(mode="after")
    def _unique(self) -> Accounts:
        codes = [a.code for a in self.accounts]
        if len(codes) != len(set(codes)):
            raise ValueError("duplicate account codes")
        return self

    def by_code(self) -> dict[str, Account]:
        return {a.code: a for a in self.accounts}


# --- scenarios.yaml ------------------------------------------------------------------------


class Scenario(_Strict):
    id: str
    name: str
    description: str
    start_ym: tuple[int, int]  # ADR PL-0002 section 1: turn 0 is data
    campaign_turns: int = Field(gt=0)  # months played from turn 0

    @field_validator("start_ym")
    @classmethod
    def _month(cls, value: tuple[int, int]) -> tuple[int, int]:
        if not 1 <= value[1] <= MONTHS_PER_YEAR:
            raise ValueError("start month must be 1..12")
        return value


class Difficulty(_Strict):
    id: str
    name: str
    description: str


class Background(_Strict):
    id: str
    name: str
    lean: str  # the starting lean shown to the player (spec 2.1); mechanics from PL-M1a


class Scenarios(_Strict):
    scenarios: tuple[Scenario, ...]
    difficulties: tuple[Difficulty, ...]
    backgrounds: tuple[Background, ...]
    default_scenario: str
    default_difficulty: str

    @model_validator(mode="after")
    def _consistent(self) -> Scenarios:
        for label, keys in (
            ("scenario", [s.id for s in self.scenarios]),
            ("difficulty", [d.id for d in self.difficulties]),
            ("background", [b.id for b in self.backgrounds]),
        ):
            if len(keys) != len(set(keys)):
                raise ValueError(f"duplicate {label} ids")
        if self.scenario(self.default_scenario) is None:
            raise ValueError(f"default scenario {self.default_scenario!r} is not listed")
        if self.difficulty(self.default_difficulty) is None:
            raise ValueError(f"default difficulty {self.default_difficulty!r} is not listed")
        return self

    def scenario(self, scenario_id: str) -> Scenario | None:
        return next((s for s in self.scenarios if s.id == scenario_id), None)

    def difficulty(self, difficulty_id: str) -> Difficulty | None:
        return next((d for d in self.difficulties if d.id == difficulty_id), None)

    def background(self, background_id: str) -> Background | None:
        return next((b for b in self.backgrounds if b.id == background_id), None)


# --- balance.yaml --------------------------------------------------------------------------


class StartBalance(_Strict):
    dirty_stake_cents: int = Field(gt=0)


class BackupBalance(_Strict):
    every_turns: int = Field(gt=0)
    keep_periodic: int = Field(gt=0)


class Level(_Strict):
    """A rank as a sim-core level (`simcore.people.config.LevelLike`)."""

    kind: str = Field(pattern=KEY_PATTERN)
    ca: LevelCA
    age: Span
    capacity_hours: int = Field(gt=0)  # hours a year
    home_familiarity: Span | None = None  # the home plaza's range (PL-M3a: plazas are areas)
    next_level: str | None = None  # ranks never step up on their own


class PeopleBalance(_Strict):
    """sim-core's people section (`PeopleSection`), with Plaza's ranks as its levels."""

    levels: dict[str, Level]
    ca_clip: Span
    skill_noise_sd: SkillNoise
    secondary_offset: float
    other_skill_range: Span
    ca_tolerance: float = Field(gt=0)
    pa_gap_mean: tuple[AgeBand, ...]
    pa_gap_sd: float = Field(ge=0)
    personality_mean: float
    personality_sd: float = Field(ge=0)
    interest_count: Span
    max_tags: int = Field(ge=0)
    other_familiarity: Span
    portability_bp: Span
    class_year_month: int = Field(ge=1, le=MONTHS_PER_YEAR)
    initial_strain: Span

    @model_validator(mode="after")
    def _check(self) -> PeopleBalance:
        check_bands(self.pa_gap_mean, "people.pa_gap_mean")
        for key, level in self.levels.items():
            if level.next_level is not None and level.next_level not in self.levels:
                raise ValueError(f"level {key}: unknown next_level {level.next_level!r}")
        if (
            not 0 <= self.initial_strain.lo <= self.initial_strain.hi <= 100
        ):  # tunable-exempt: strain is 0-100
            raise ValueError("people.initial_strain must lie in 0-100")
        return self


class CrewSlot(_Strict):
    role: str
    rank: str


class WorkShare(_Strict):
    model_config = ConfigDict(extra="allow", frozen=True)
    default: float = Field(gt=0)

    def of(self, role: str) -> float:
        extra = self.model_extra or {}
        return float(extra.get(role, self.default))

    @model_validator(mode="after")
    def _positive(self) -> WorkShare:
        for key, value in (self.model_extra or {}).items():
            if not isinstance(value, int | float) or value <= 0:
                raise ValueError(f"members.work_share.{key} must be a positive number")
        return self


class MembersBalance(_Strict):
    """Plaza's own member rules (PL-M1a brief, sub-tasks 4-5)."""

    name_pool: str
    leader_default_age: int
    leader_age_range: tuple[int, int]
    background_bonus: dict[str, dict[str, float]]
    start_crew: tuple[CrewSlot, ...] = Field(min_length=1)
    work_share: WorkShare
    substantive_share: float = Field(ge=0, le=1)

    @model_validator(mode="after")
    def _check(self) -> MembersBalance:
        lo, hi = self.leader_age_range
        if not lo <= self.leader_default_age <= hi:
            raise ValueError("members.leader_default_age must lie in leader_age_range")
        return self


class Balance(_Strict):
    start: StartBalance
    backups: BackupBalance
    people: PeopleBalance
    growth: GrowthBalance
    familiarity: FamiliarityBalance
    reveal: RevealBalance
    strain: StrainBalance
    members: MembersBalance
    regions: RegionsBalance  # PL-M1b: recruitment and pay regions
    pay: PayBalance
    hiring: HiringBalance
    channels: dict[str, ChannelDef] = Field(min_length=1)
    morale: MoraleBalance
    desertion: DesertionBalance
    org: OrgBalance
    compartments: CompartmentsBalance
    seats: SeatsBalance
    authority: AuthorityBalance
    territory: TerritoryBalance  # PL-M3a: the plazas as live state
    supply: SupplyBalance  # PL-M3b: products, sites, suppliers and the market
    books: BooksBalance  # PL-M4: fronts, laundering, theft, financiers, missed pay
    logistics: LogisticsBalance  # PL-M3c: routes, shipments and cash home
    council: CouncilBalance  # PL-M6: holders, confidence, tribute, votes, deposition
    heat: HeatBalance  # PL-M5a: heat at four levels, press, and what reads heat
    agency: AgencyBalance  # PL-M5b: the agency, cases, informants, custody
    rivals: RivalsBalance  # PL-M7a: rival organisations at lower fidelity
    events: EventsBalance  # PL-M8: the event director, its caps and the text kinds
    conflict: ConflictBalance  # PL-M7b: wars, truces and alliances (ADR PL-0010)
    imports: ImportsBalance  # PL-M7c: producers, offers, lanes and payment
    market_quality: QualityBalance  # PL-M7d: cut levels, brand reputation, market harm
    automation: AutomationBalance  # PL-M17: owners, limits, proposals, quality, the digest
    holiday: HolidayBalance  # PL-M17: Continue until a date or an interruption
    influence: InfluenceBalance  # PL-M16: reach, its cost, relief, resets, risk and exposure
    leader: LeaderBalance  # PL-M18: persona, stress, energy, lifestyle, mortality, risk
    family: FamilyBalance  # PL-M18: the leader's family, pressure points, heirs
    dynasty: DynastyBalance  # PL-M18: the campaign's length after December 2035
    research: ResearchBalance  # PL-M11: projects, speed, decay, caps and rivals' research
    eras: ErasBalance  # PL-M12: precursor controls and substitution
    abroad: AbroadBalance  # PL-M14b: export markets and the price walk
    corridors: CorridorsBalance  # PL-M14: flows, entry, producers, projection, offers
    legitimacy: LegitimacyBalance  # PL-M19: the group, scrutiny, tracing, the exit, the score
    sitdowns: SitdownsBalance  # PL-M15: rounds, moves, steps, costs and waits


# --- skills.yaml, personality.yaml, interests.yaml, names.yaml, roles.yaml ---------------

type SkillGroup = Literal["operations", "discretion", "leadership"]

# The attribute names sim-core's people modules read by name (reported to sim-core: they
# should come from data). Plaza's data must define each in its place.
KERNEL_SKILLS: Final = ("stamina", "judgment_of_talent")
KERNEL_PERSONALITY: Final = ("professionalism",)
KERNEL_HIDDEN: Final = ("burnout_risk",)
INFORMANT_RISK: Final = "informant_risk"


class Labelled(_Strict):
    key: str = Field(pattern=KEY_PATTERN)
    label: str = Field(min_length=1)


class Skill(Labelled):
    short_label: str = Field(min_length=1)
    group: SkillGroup


class HiddenKey(_Strict):
    key: str = Field(pattern=KEY_PATTERN)


def _unique(keys: Sequence[str], what: str) -> None:
    if len(keys) != len(set(keys)):
        raise ValueError(f"duplicate {what} keys")


def _require(keys: Sequence[str], needed: Sequence[str], what: str) -> None:
    missing = [k for k in needed if k not in keys]
    if missing:
        raise ValueError(f"{what} must define {missing} (sim-core reads them by name)")


class Skills(_Strict):
    skills: tuple[Skill, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def _check(self) -> Skills:
        keys = [s.key for s in self.skills]
        _unique(keys, "skill")
        _require(keys, KERNEL_SKILLS, "skills")
        return self


class Personality(_Strict):
    personality: tuple[Labelled, ...] = Field(min_length=1)
    hidden: tuple[HiddenKey, ...] = Field(min_length=1)
    work_styles: tuple[Labelled, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def _check(self) -> Personality:
        traits = [p.key for p in self.personality]
        hidden = [h.key for h in self.hidden]
        _unique(traits + hidden, "personality and hidden")
        _unique([w.key for w in self.work_styles], "work style")
        _require(traits, KERNEL_PERSONALITY, "personality")
        _require(hidden, (*KERNEL_HIDDEN, INFORMANT_RISK), "hidden")
        return self


class Interests(_Strict):
    interests: tuple[Labelled, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def _check(self) -> Interests:
        _unique([i.key for i in self.interests], "interest")
        return self


class Names(_Strict):
    names: dict[str, NamePool] = Field(min_length=1)


class Rank(Labelled):
    leader_only: bool = False


class Role(Labelled):
    """A role (`simcore.people.config.RoleLike`; spec 5.2)."""

    summary: str = Field(min_length=1)
    kind: str = Field(default="member", pattern=KEY_PATTERN)
    leader_only: bool = False
    min_rank: str | None = None
    primary: tuple[str, ...] = Field(min_length=1)
    secondary: tuple[str, ...]
    work_style_weights: dict[str, float]
    interest_weights: dict[str, float]  # interests left out weigh 1

    @property
    def skills(self) -> tuple[str, ...]:
        return self.primary + self.secondary

    @model_validator(mode="after")
    def _check(self) -> Role:
        if len(set(self.skills)) != len(self.skills):
            raise ValueError(f"role {self.key!r}: a skill is listed twice")
        for name, weights in (
            ("work_style_weights", self.work_style_weights),
            ("interest_weights", self.interest_weights),
        ):
            if any(w < 0 for w in weights.values()):
                raise ValueError(f"role {self.key!r}: {name} must not be negative")
        if not any(w > 0 for w in self.work_style_weights.values()):
            raise ValueError(f"role {self.key!r}: some work style must have a weight")
        return self


class Roles(_Strict):
    ranks: tuple[Rank, ...] = Field(min_length=1)
    roles: tuple[Role, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def _check(self) -> Roles:
        ranks = [r.key for r in self.ranks]
        _unique(ranks, "rank")
        _unique([r.key for r in self.roles], "role")
        for role in self.roles:
            if role.min_rank is not None and role.min_rank not in ranks:
                raise ValueError(f"role {role.key!r}: unknown min_rank {role.min_rank!r}")
        return self

    def rank_keys(self) -> tuple[str, ...]:
        return tuple(r.key for r in self.ranks)

    def rank_index(self, key: str) -> int:
        return self.rank_keys().index(key)

    def role(self, key: str) -> Role:
        for role in self.roles:
            if role.key == key:
                return role
        raise KeyError(key)

    def holds(self, role: Role, rank: str) -> bool:
        """Whether a member of `rank` may hold `role` (its minimum rank, spec 5.2)."""
        return role.min_rank is None or self.rank_index(rank) >= self.rank_index(role.min_rank)


# --- the registry --------------------------------------------------------------------------

SECTIONS: Final = (
    ("accounts", Accounts),
    ("balance", Balance),
    ("scenarios", Scenarios),
    *WORLD_SECTIONS,  # PL-M0b: the v1 world (plaza.sim.world_data)
    ("skills", Skills),
    ("personality", Personality),
    ("interests", Interests),
    ("names", Names),
    ("roles", Roles),
    ("org", OrgData),  # PL-M2: unit kinds and compartment levels (plaza.sim.org_data)
    ("seats", Seats),  # PL-M2: the four seats
    *SUPPLY_SECTIONS,  # PL-M3b: the supply graph (plaza.sim.supply_data)
    *BOOKS_SECTIONS,  # PL-M4: the front types (plaza.sim.books_data)
    ("rivals", RivalsFile),  # PL-M7a: rival names, personalities and sizes
    ("events", EventsFile),  # PL-M8: event templates (a folder, data/events/)
    ("texts", TextsFile),  # PL-M8: the text kinds' offline bodies
    ("world_cycles", WorldCycles),  # PL-M13: the generated years (plaza.sim.world_cycles_data)
    ("automation", AutomationFile),  # PL-M17: the five areas
    ("influence", InfluenceFile),  # PL-M16: the four institution types
    ("leader", LeaderFile),  # PL-M18: traits, their sources and effects, lifestyles, protection
    ("family", FamilyFile),  # PL-M18: New game's family settings, relations, outcome lines
    ("research", ResearchFile),  # PL-M11: the six branches and their nodes
    ("precursor_eras", ErasFile),  # PL-M12: controls, names and substitution families
    ("corridors", CorridorsFile),  # PL-M14: regions, joins, corridor routes and lanes
    ("export_markets", ExportMarkets),  # PL-M14b: the markets beyond the US Southwest
    ("agencies_abroad", Agencies),  # PL-M14b: Europe's agency
)


def registry() -> DataRegistry:
    reg = DataRegistry()
    for name, model in SECTIONS:
        reg.register(name, model)
    return reg


class GameData:
    """The validated data a game runs on: typed access to each section.

    PL-M14 (ADR PL-0015): `plazas` is the live map, v1's until a region is entered; `live`
    gives the data as a save with those regions entered reads it, `world` the whole map."""

    __slots__ = (
        "_all_markets",
        "_catalogue",
        "_entered",
        "_foreign",
        "_markets",
        "_open",
        "_regions",
        "_set",
        "_views",
    )

    def __init__(
        self,
        data: DataSet,
        entered: frozenset[int] = frozenset(),
        opened: frozenset[int] = frozenset(),
        foreign: bool = False,
    ) -> None:
        self._set = data
        self._entered, self._open, self._foreign = entered, opened, foreign
        self._all_markets: Markets | None = None
        self._markets: Markets | None = None
        self._regions: RegionMap | None = None
        self._catalogue: Routes | None = None
        self._views: dict[tuple[frozenset[int], frozenset[int], bool], GameData] = {
            (entered, opened, foreign): self
        }

    def live(
        self,
        entered: frozenset[int],
        opened: frozenset[int] = frozenset(),
        foreign: bool = False,
    ) -> GameData:
        """This data with the live map of `entered` (region ids, never the base) and the export
        markets `opened` (PL-M14b); the same object for the same ones, so a game that enters and
        opens none runs on this very data. `foreign`: see `abroad`."""
        key = (entered, opened, foreign)
        view = self._views.get(key)
        if view is None:
            view = GameData(self._set, entered, opened, foreign)
            view._views = self._views
            view._regions, view._catalogue = self.regions, self.catalogue
            view._all_markets = self.all_markets
            self._views[key] = view
        return view

    @property
    def abroad(self) -> GameData:
        """PL-M14b: this data as Europe's agency reads it: `agencies` is that agency's file."""
        return self.live(self._entered, self._open, True)

    @property
    def is_abroad(self) -> bool:
        return self._foreign

    @property
    def export_markets(self) -> ExportMarkets:  # PL-M14b
        return self._set.section("export_markets", ExportMarkets)

    @property
    def all_markets(self) -> Markets:
        """PL-M14b: v1's market and every export market, open or not."""
        if self._all_markets is None:
            home = self._set.section("markets", Markets)
            more = tuple(m.market(home) for m in self.export_markets.markets)
            self._all_markets = Markets(
                first_year=home.first_year,
                last_year=home.last_year,
                markets=(*home.markets, *more),
                sources=(*home.sources, *self.export_markets.sources),
            )
        return self._all_markets

    @property
    def corridors(self) -> CorridorsFile:  # PL-M14
        return self._set.section("corridors", CorridorsFile)

    @property
    def regions(self) -> RegionMap:  # PL-M14
        if self._regions is None:
            self._regions = RegionMap(self._set.section("plazas", PlazaMap), self.corridors)
        return self._regions

    @property
    def world(self) -> PlazaMap:
        """PL-M14: every region's plazas, entered or not."""
        return self.regions.world

    @property
    def catalogue(self) -> Routes:
        """PL-M14: v1's routes and lanes (`routes`) with the corridors' own."""
        if self._catalogue is None:
            self._catalogue = catalogue(self.routes, self.corridors)
        return self._catalogue

    @property
    def accounts(self) -> Accounts:
        return self._set.section("accounts", Accounts)

    @property
    def balance(self) -> Balance:
        return self._set.section("balance", Balance)

    @property
    def scenarios(self) -> Scenarios:
        return self._set.section("scenarios", Scenarios)

    # --- the v1 world (PL-M0b) ---

    @property
    def plazas(self) -> PlazaMap:
        base = self._set.section("plazas", PlazaMap)
        return self.regions.live(self._entered) if self._entered else base

    @property
    def products(self) -> Products:
        return self._set.section("products", Products)

    @property
    def markets(self) -> Markets:
        """The open markets: v1's, and each export market the save has opened (PL-M14b)."""
        if not self._open:
            return self._set.section("markets", Markets)
        if self._markets is None:
            every = self.all_markets
            self._markets = every.model_copy(
                update={
                    "markets": tuple(
                        m for m in every.markets if m.id == HOME_MARKET or m.id in self._open
                    )
                }
            )
        return self._markets

    @property
    def routes(self) -> Routes:
        return self._set.section("routes", Routes)

    @property
    def agencies(self) -> Agencies:
        if self._foreign:  # PL-M14b
            return self._set.section("agencies_abroad", Agencies)
        return self._set.section("agencies", Agencies)

    @property
    def policy_shocks(self) -> PolicyShocks:
        return self._set.section("policy_shocks", PolicyShocks)

    @property
    def world_cycles(self) -> WorldCycles:
        return self._set.section("world_cycles", WorldCycles)

    @property
    def skills(self) -> Skills:
        return self._set.section("skills", Skills)

    @property
    def personality(self) -> Personality:
        return self._set.section("personality", Personality)

    @property
    def interests(self) -> Interests:
        return self._set.section("interests", Interests)

    @property
    def names(self) -> Names:
        return self._set.section("names", Names)

    @property
    def roles(self) -> Roles:
        return self._set.section("roles", Roles)

    @property
    def org(self) -> OrgData:
        return self._set.section("org", OrgData)

    @property
    def seats(self) -> Seats:
        return self._set.section("seats", Seats)

    @property
    def automation(self) -> AutomationFile:
        return self._set.section("automation", AutomationFile)

    @property
    def influence(self) -> InfluenceFile:
        return self._set.section("influence", InfluenceFile)

    @property
    def leader(self) -> LeaderFile:
        return self._set.section("leader", LeaderFile)

    @property
    def family(self) -> FamilyFile:
        return self._set.section("family", FamilyFile)

    @property
    def research(self) -> ResearchFile:  # PL-M11
        return self._set.section("research", ResearchFile)

    @property
    def precursor_eras(self) -> ErasFile:  # PL-M12
        return self._set.section("precursor_eras", ErasFile)

    # --- the supply graph (PL-M3b) ---

    @property
    def precursors(self) -> Precursors:
        return self._set.section("precursors", Precursors)

    @property
    def reagent_categories(self) -> ReagentCategories:
        return self._set.section("reagent_categories", ReagentCategories)

    @property
    def process_families(self) -> ProcessFamilies:
        return self._set.section("process_families", ProcessFamilies)

    @property
    def equipment_tiers(self) -> EquipmentTiers:
        return self._set.section("equipment_tiers", EquipmentTiers)

    @property
    def front_types(self) -> FrontTypes:  # PL-M4
        return self._set.section("front_types", FrontTypes)

    @property
    def rivals(self) -> RivalsFile:  # PL-M7a
        return self._set.section("rivals", RivalsFile)

    @property
    def events(self) -> EventsFile:  # PL-M8
        return self._set.section("events", EventsFile)

    @property
    def texts(self) -> TextsFile:  # PL-M8
        return self._set.section("texts", TextsFile)

    @property
    def people(self) -> PeopleTables:
        return PeopleTables.of(self)


class PeopleTables:
    """sim-core's `PeopleData` over Plaza's sections: keys in file order (the order of draws).

    The areas are the plazas, by key in id order (PL-M3a; PL-M1a decision 2). They were
    appended after PL-M1a's draws, so all of them draw from sim-core's jumped sub-stream
    (`familiarity_main_draws` 0) and no earlier draw moves. Plaza has no behaviour tags yet.
    """

    __slots__ = (
        "_roles",
        "area_keys",
        "familiarity_main_draws",
        "hidden_keys",
        "interest_keys",
        "names",
        "personality_keys",
        "skill_keys",
        "tags",
        "work_style_keys",
    )

    def __init__(self, data: GameData) -> None:
        self.skill_keys: tuple[str, ...] = tuple(s.key for s in data.skills.skills)
        self.personality_keys: tuple[str, ...] = tuple(p.key for p in data.personality.personality)
        self.hidden_keys: tuple[str, ...] = tuple(h.key for h in data.personality.hidden)
        self.area_keys: tuple[str, ...] = tuple(p.key for p in data.plazas.plazas)
        self.interest_keys: tuple[str, ...] = tuple(i.key for i in data.interests.interests)
        self.work_style_keys: tuple[str, ...] = tuple(w.key for w in data.personality.work_styles)
        self.tags: tuple[Tag, ...] = ()
        self.names: Mapping[str, NamePool] = MappingProxyType(dict(data.names.names))
        self.familiarity_main_draws = 0
        self._roles = data.roles

    @classmethod
    def of(cls, data: GameData) -> PeopleTables:
        return cls(data)

    def role(self, key: str) -> Role:
        return self._roles.role(key)


def _world_cycles_problems(data: GameData) -> list[str]:
    """PL-M13: every product a generated cycle names exists, and the generated years begin
    after the dated history ends."""
    problems: list[str] = []
    wc = data.world_cycles
    if wc.first_year <= data.markets.last_year:
        problems.append("world_cycles.first_year must follow markets.last_year")
    for kind in wc.kinds:
        named = [p.product for p in kind.pick]
        named += [c.product for c in (*kind.effect.levels, *kind.end_effect.levels)]
        named += [kind.demand.product] if kind.demand is not None else []
        problems += [
            f"world cycle {kind.key}: unknown product {k!r}"
            for k in named
            if data.products.product(k) is None
        ]
    return problems


def _corridor_problems(data: GameData) -> list[str]:
    """PL-M14: the joins link regions, and the whole map and catalogue are valid."""
    problems = join_problems(data._set.section("plazas", PlazaMap), data.corridors)
    if not problems:
        try:
            _world, _catalogue = data.world, data.catalogue
        except ValueError as exc:
            problems.append(f"corridors: {exc}")
    return problems


def check_consistency(data: GameData) -> None:
    """Checks across sections; invalid data fails at start-up (TST ADR-0008)."""
    problems: list[str] = []
    bal, roles = data.balance, data.roles
    skills = {s.key for s in data.skills.skills}
    ranks = roles.rank_keys()
    if tuple(bal.people.levels) != ranks:
        problems.append(f"balance people.levels must define exactly {list(ranks)}, in order")
    styles = {w.key for w in data.personality.work_styles}
    interests = {i.key for i in data.interests.interests}
    for role in roles.roles:
        problems += [
            f"role {role.key}: unknown skill {k!r}" for k in role.skills if k not in skills
        ]
        problems += [
            f"role {role.key}: unknown work style {k!r}"
            for k in role.work_style_weights
            if k not in styles
        ]
        problems += [
            f"role {role.key}: unknown interest {k!r}"
            for k in role.interest_weights
            if k not in interests
        ]
        for rank in ranks:
            level = bal.people.levels.get(rank)
            if level is not None and level.kind != role.kind and not role.leader_only:
                problems.append(f"role {role.key}: kind {role.kind!r} differs from rank {rank}")
    members = bal.members
    if members.name_pool not in data.names.names:
        problems.append(f"members.name_pool {members.name_pool!r} is not in names.yaml")
    backgrounds = {b.id for b in data.scenarios.backgrounds}
    for bg, bonus in members.background_bonus.items():
        if bg not in backgrounds:
            problems.append(f"members.background_bonus: unknown background {bg!r}")
        problems += [
            f"members.background_bonus.{bg}: unknown skill {k!r}" for k in bonus if k not in skills
        ]
    problems += [
        f"members.background_bonus has no entry for background {bg!r}"
        for bg in sorted(backgrounds - set(members.background_bonus))
    ]
    rank_by_key = {r.key: r for r in roles.ranks}
    role_keys = {r.key for r in roles.roles}
    for n, slot in enumerate(members.start_crew):
        if slot.role not in role_keys or slot.rank not in rank_by_key:
            problems.append(f"members.start_crew[{n}]: unknown role or rank")
            continue
        role = roles.role(slot.role)
        if role.leader_only or rank_by_key[slot.rank].leader_only:
            problems.append(f"members.start_crew[{n}]: the leader's role and rank are not drawn")
        elif not roles.holds(role, slot.rank):
            problems.append(f"members.start_crew[{n}]: a {slot.rank} cannot hold {slot.role}")
    problems += [
        f"members.work_share: unknown role {k!r}"
        for k in (members.work_share.model_extra or {})
        if k not in role_keys
    ]
    problems += _recruitment_problems(data)
    problems += _org_problems(data, skills, ranks)
    problems += _territory_problems(data)
    problems += _supply_problems(data)
    problems += _books_problems(data)  # PL-M4
    problems += _logistics_problems(data)
    problems += _council_problems(data)  # PL-M6
    problems += _heat_problems(data)  # PL-M5a
    problems += _agency_problems(data)  # PL-M5b
    problems += _rivals_problems(data)  # PL-M7a
    problems += _imports_problems(data)  # PL-M7c
    problems += _quality_problems(data)  # PL-M7d
    problems += _world_cycles_problems(data)  # PL-M13
    problems += _automation_problems(data)  # PL-M17
    problems += _influence_problems(data)  # PL-M16
    problems += _leader_problems(data)  # PL-M18
    problems += _research_problems(data)  # PL-M11
    problems += _eras_problems(data)  # PL-M12
    problems += _corridor_problems(data)  # PL-M14
    if sorted(bal.reveal.strength) != sorted(REVEAL_ACTIONS):  # also checked by sim-core
        problems.append("reveal.strength must define every knowledge action")
    if problems:
        raise InvalidDataError("; ".join(problems))


def _recruitment_problems(data: GameData) -> list[str]:
    """PL-M1b's checks across sections: regions are zones, every paid rank has a rate, roles
    and ranks named in pay, hiring, channels and morale exist."""
    bal, roles = data.balance, data.roles
    problems: list[str] = []
    zones = {z.id for z in data.plazas.zones}
    problems += [
        f"regions: unknown zone {r.zone!r}" for r in bal.regions.zones if r.zone not in zones
    ]
    paid = [r.key for r in roles.ranks if not r.leader_only]
    if sorted(bal.pay.rank_rate_cents) != sorted(paid):
        problems.append(f"pay.rank_rate_cents must define exactly {paid}")
    role_keys = {r.key for r in roles.roles if not r.leader_only}
    problems += [
        f"pay.role_factor_bp: unknown role {k!r}"
        for k in bal.pay.role_factor_bp
        if k not in role_keys
    ]
    problems += [
        f"hiring.rank_mix: unknown rank {k!r}" for k in bal.hiring.rank_mix if k not in paid
    ]
    problems += [
        f"channels.{key}: unknown role {c.role!r}"
        for key, c in bal.channels.items()
        if c.role is not None and c.role not in role_keys
    ]
    problems += [
        f"morale.prospects_levels: unknown rank {k!r}"
        for k in bal.morale.prospects_levels
        if k not in paid
    ]
    return problems


def _org_problems(data: GameData, skills: set[str], ranks: tuple[str, ...]) -> list[str]:
    """PL-M2's checks across sections: unit kinds' and seats' ranks, seat weights and the
    manager keys against the skills."""
    problems = [
        f"org unit kind {k.key}: unknown leader_min_rank {k.leader_min_rank!r}"
        for k in data.org.unit_kinds
        if k.leader_min_rank not in ranks
    ]
    for seat in data.seats.seats:
        if seat.min_rank not in ranks:
            problems.append(f"seat {seat.key}: unknown min_rank {seat.min_rank!r}")
        problems += [
            f"seat {seat.key}: unknown skill {k!r}" for k in seat.weights if k not in skills
        ]
    problems += [
        f"balance org.manager_keys: unknown skill {k!r}"
        for k in data.balance.org.manager_keys
        if k not in skills
    ]
    return problems


def _territory_problems(data: GameData) -> list[str]:
    """PL-M3a's checks across sections: every plaza kind has its norms, the start plaza is on
    the map, the roles weighed exist, and every rank has a home familiarity range."""
    terr = data.balance.territory
    plazas = data.plazas
    problems = [
        f"territory.kinds: no norms for plaza kind {k!r}"
        for k in sorted({p.kind for p in plazas.plazas})
        if k not in terr.kinds
    ]
    if plazas.plaza(terr.start_plaza) is None:
        problems.append(f"territory.start_plaza {terr.start_plaza!r} is not on the map")
    role_keys = {r.key for r in data.roles.roles}
    problems += [
        f"territory.role_weight: unknown role {k!r}"
        for k in terr.role_weight.roles()
        if k not in role_keys
    ]
    problems += [
        f"people.levels.{k}: home_familiarity is needed now that plazas are areas"
        for k, level in data.balance.people.levels.items()
        if level.home_familiarity is None
    ]
    return problems


def _supply_problems(data: GameData) -> list[str]:
    """PL-M3b's checks across sections: the supply graph's links, the site kinds' tiers, the
    start site, the roles weighed, and each product's terms against the markets."""
    sb = data.balance.supply
    products = {p.key: p for p in data.products.products}
    categories = {c.key for c in data.reagent_categories.categories}
    precursors = {p.key for p in data.precursors.precursors}
    tiers = [t.key for t in data.equipment_tiers.tiers]
    markets = {m.key for m in data.markets.markets}
    problems: list[str] = []
    for product in products.values():
        problems += [
            f"product {product.key}: unknown reagent category {k!r}"
            for k in product.requires
            if k not in categories
        ]
        problems += [
            f"product {product.key}: quality preference for unknown market {k!r}"
            for k in product.quality_preference_bp
            if k not in markets
        ]
        if product.imported:  # PL-M7c: bought from off-map producers; no family, no site
            if data.process_families.of_product(product.key):
                problems.append(f"product {product.key}: an imported product has no family")
            continue
        if not data.process_families.of_product(product.key):
            problems.append(f"product {product.key}: no process family")
        problems += [
            f"product {product.key}: unknown site kind {k!r}"
            for k in product.site_kinds
            if k not in sb.site_kinds
        ]
        if not product_site_kinds(product, sb.site_kinds):
            problems.append(f"product {product.key}: no site kind can make it")
    for family in data.process_families.families:
        made = products.get(family.product)
        if made is None:
            problems.append(f"family {family.key}: unknown product {family.product!r}")
            continue
        problems += [
            f"family {family.key}: unknown precursor {k!r}"
            for k in family.accepts
            if k not in precursors
        ]
        if family.available_from is not None and family.available_from < made.unlock_ym:
            problems.append(f"family {family.key}: available before its product unlocks")
    for kind_key, terms in sb.site_kinds.items():
        problems += [
            f"supply.site_kinds.{kind_key}: unknown tier {k!r}"
            for k in terms.tiers
            if k not in tiers
        ]
        known = [k for k in terms.tiers if k in tiers]
        if known != sorted(known, key=tiers.index):
            problems.append(f"supply.site_kinds.{kind_key}: tiers must run lowest first")
    start = sb.start_site
    start_family = data.process_families.by_key(start.family)
    if start_family is None or start_family.product != start.product:
        problems.append("supply.start_site: the family must be one of the product's")
    start_product = products.get(start.product)
    start_kind = sb.site_kinds.get(start.kind)
    if start_product is None or start_kind is None or start_product.kind not in start_kind.products:
        problems.append("supply.start_site: the kind cannot make the product")
    for tier in (start.tier, *start.background_tier.values()):
        if start_kind is not None and tier not in start_kind.tiers:
            problems.append(f"supply.start_site: tier {tier!r} is not one of the kind's")
    backgrounds = {b.id for b in data.scenarios.backgrounds}
    problems += [
        f"supply.start_site.background_tier: unknown background {k!r}"
        for k in start.background_tier
        if k not in backgrounds
    ]
    role_keys = {r.key for r in data.roles.roles}
    problems += [
        f"supply.role_weight: unknown role {k!r}"
        for k in sb.role_weight.roles()
        if k not in role_keys
    ]
    for market in data.markets.markets:
        problems += [
            f"product {s.product}: no quality preference in market {market.key}"
            for s in market.demand
            if s.product in products and market.key not in products[s.product].quality_preference_bp
        ]
    return problems


def _books_problems(data: GameData) -> list[str]:
    """PL-M4's checks across sections: front types' zones, the background fronts, and the
    accounts the books post to."""
    zones = {z.id for z in data.plazas.zones}
    types = {t.key for t in data.front_types.types}
    backgrounds = {b.id for b in data.scenarios.backgrounds}
    problems = [
        f"front type {t.key}: unknown zone {z!r}"
        for t in data.front_types.types
        for z in t.zones
        if z not in zones
    ]
    for background, front in data.balance.books.background_front.items():
        if background not in backgrounds:
            problems.append(f"books.background_front: unknown background {background!r}")
        if front not in types:
            problems.append(f"books.background_front: unknown front type {front!r}")
    return problems


def _council_problems(data: GameData) -> list[str]:
    """PL-M6's checks across sections: the holder rank, and the accounts the council posts to."""
    council = data.balance.council
    problems: list[str] = []
    if council.holder_min_rank not in data.roles.rank_keys():
        problems.append(f"council.holder_min_rank: unknown rank {council.holder_min_rank!r}")
    declared = data.accounts.by_code()
    problems += [
        f"accounts.yaml: the council's account {code} is not declared"
        for code in COUNCIL_ACCOUNTS
        if code not in declared
    ]
    return problems


def _heat_problems(data: GameData) -> list[str]:
    """PL-M5a's checks across sections: every plaza kind has a held-plaza heat, no heat key
    names a kind the map does not have, and the heavy tax level and the Enforcer's background
    exist."""
    kinds = set(data.balance.territory.kinds)
    held = set(data.balance.heat.plaza.held_bp)
    problems = [f"heat.plaza.held_bp: no value for plaza kind {k!r}" for k in sorted(kinds - held)]
    problems += [f"heat.plaza.held_bp: unknown plaza kind {k!r}" for k in sorted(held - kinds)]
    heat = data.balance.heat
    if heat.plaza.heavy_tax_level not in data.balance.territory.tax_levels:
        problems.append(
            f"heat.plaza.heavy_tax_level: unknown tax level {heat.plaza.heavy_tax_level!r}"
        )
    if data.scenarios.background(heat.leader.gain_background) is None:
        problems.append(
            f"heat.leader.gain_background: unknown background {heat.leader.gain_background!r}"
        )
    return problems


def _protocols_hold(data: GameData) -> None:
    """Static check only (mypy): Plaza's models satisfy sim-core's people protocols."""
    from simcore.org.actions import ReorgTerms
    from simcore.org.authority import QualityTerms
    from simcore.org.formulas import OrgTerms
    from simcore.org.seats import SeatScoreTerms
    from simcore.people.config import PeopleConfig, PeopleData, RoleLike

    _config: PeopleConfig = data.balance
    _data: PeopleData = data.people
    _role: RoleLike = data.roles.roles[0]
    _org: OrgTerms = data.balance.org
    _reorg: ReorgTerms = data.balance.org.reorg
    _seats: SeatScoreTerms = data.balance.seats
    _quality: QualityTerms = data.balance.authority.quality


def _logistics_problems(data: GameData) -> list[str]:
    """PL-M3c's checks across sections: every catalogue route follows plaza edges from a
    producing-region plaza to a market plaza; crews by known method and role; the start route
    exists, carries product and brings cash home."""
    lb = data.balance.logistics
    plazas = data.world  # PL-M14: v1's routes and the regions'
    region_of = {p.key: data.regions.region_of.get(p.id, BASE_REGION) for p in plazas.plazas}
    neighbours = plazas.neighbours()
    market_plazas = {k for m in data.all_markets.markets for k in m.plazas}
    problems: list[str] = []
    for route in data.catalogue.routes:
        missing = [k for k in route.path if plazas.plaza(k) is None]
        if missing:
            problems.append(f"route {route.key}: unknown plaza {missing[0]!r}")
            continue
        head = plazas.plaza(route.path[0])
        assert head is not None
        base = region_of[route.path[0]] == BASE_REGION  # another head loads import stock only
        if base and head.zone != "producing_region":
            problems.append(f"route {route.key}: its head is not in the producing region")
        if route.path[-1] not in market_plazas:
            problems.append(f"route {route.key}: it does not end at a market plaza")
        if not route.direct:
            problems += [
                f"route {route.key}: no edge {a}-{b}"
                for a, b in zip(route.path, route.path[1:], strict=False)
                if b not in neighbours[a]
            ]
    methods = {m.key for m in data.routes.methods}
    problems += [
        f"logistics.crew_needed: unknown method {k!r}" for k in lb.crew_needed if k not in methods
    ]
    problems += [
        f"logistics.crew_needed: no crew for method {k!r}"
        for k in sorted(methods)
        if k not in lb.crew_needed
    ]
    role_keys = {r.key for r in data.roles.roles}
    problems += [
        f"logistics.role_weight: unknown role {k!r}"
        for k in lb.role_weight.roles()
        if k not in role_keys
    ]
    start = data.routes.route(lb.start_route)
    if start is None:
        problems.append(f"logistics.start_route: no route {lb.start_route}")
    else:
        method = data.routes.method(start.method)
        if method is None or "product" not in method.carries or not start.cash:
            problems.append("logistics.start_route must carry product and bring cash home")
    return problems


AGENCY_ACCOUNTS: Final = ("D5470_legal_costs",)  # PL-M5b


def _agency_problems(data: GameData) -> list[str]:
    """PL-M5b's checks across sections: a multiplier for every difficulty and no other, the
    suspicion months within the year, and the legal-costs account declared."""
    agency = data.balance.agency
    ids = {d.id for d in data.scenarios.difficulties}
    have = set(agency.difficulty)
    problems = [f"agency.difficulty: no value for {k!r}" for k in sorted(ids - have)]
    problems += [f"agency.difficulty: unknown difficulty {k!r}" for k in sorted(have - ids)]
    if not all(1 <= m <= 12 for m in agency.suspicion.months):  # tunable-exempt: the year
        problems.append("agency.suspicion.months must lie within 1-12")
    declared = {a.code for a in data.accounts.accounts}
    problems += [
        f"accounts.yaml: the agency's account {code} is not declared"
        for code in AGENCY_ACCOUNTS
        if code not in declared
    ]
    return problems


RIVALS_ACCOUNTS: Final = ("D4200_tolls_received",)  # PL-M7a


def _imports_problems(data: GameData) -> list[str]:
    """PL-M7c's checks across sections: the imported product exists and is imported; each
    lane delivers only to known port or crossing plazas."""
    problems: list[str] = []
    ib = data.balance.imports
    product = data.products.product(ib.product)
    if product is None or not product.imported:
        problems.append(f"imports.product {ib.product!r} must be an imported product")
    for lane in data.routes.import_lanes:
        for key in lane.plazas:
            plaza = data.plazas.plaza(key)
            if plaza is None:
                problems.append(f"import lane {lane.key}: unknown plaza {key!r}")
            elif plaza.kind not in ("port", "crossing"):
                problems.append(f"import lane {lane.key}: {key} is not a port or crossing")
    if ib.enabled and not data.routes.import_lanes:
        problems.append("imports are enabled but routes.yaml lists no import lane")
    return problems


def _rivals_problems(data: GameData) -> list[str]:
    """PL-M7a's checks across sections: sizes, roles, products, difficulties, the violence
    series and the tolls account all exist, and the map has room for every rival's home."""
    bal, defs = data.balance.rivals, data.rivals
    problems: list[str] = []
    sizes = {s.key for s in defs.sizes}
    problems += [
        f"rivals.generation.sizes: unknown size {k!r}"
        for k in bal.generation.sizes
        if k not in sizes
    ]
    roles = {r.key for r in data.roles.roles if not r.leader_only}
    products = {p.key for p in data.products.products}
    for size in defs.sizes:
        problems += [
            f"rivals.sizes.{size.key}: unknown role {k!r}"
            for k in (*size.pools, *size.security)
            if k not in roles
        ]
        problems += [
            f"rivals.sizes.{size.key}: unknown product {k!r}"
            for k in size.capacity
            if k not in products
        ]
        if size.plazas > len(data.plazas.plazas):
            problems.append(f"rivals.sizes.{size.key}: more plazas than the map holds")
    mixes = {m.key for m in defs.mixes}  # PL-M7c
    problems += [
        f"rivals.generation.mixes: unknown mix {k!r}"
        for k in bal.generation.mixes
        if k not in mixes
    ]
    if len(bal.generation.mixes) > len(bal.generation.sizes):
        problems.append("rivals.generation.mixes: more mixes than generated rivals")
    problems += [
        f"rivals.mixes.{m.key}: unknown product {k!r}"
        for m in defs.mixes
        for k in m.capacity
        if k not in products
    ]
    problems += [
        f"rivals.flows.cost_bp: unknown product {k!r}"
        for k in bal.flows.cost_bp
        if k not in products
    ]
    problems += [
        f"rivals.flows.cost_bp: no cost for {k!r}"
        for k in sorted(products - set(bal.flows.cost_bp))
    ]
    problems += [
        f"rivals.personalities.{p.key}: unknown intensity {p.intensity!r}"
        for p in defs.personalities
        if p.intensity not in INTENSITIES
    ]
    if defs.names.surname_pool not in data.names.names:
        problems.append(
            f"rivals.names.surname_pool {defs.names.surname_pool!r} is not in names.yaml"
        )
    ids = {d.id for d in data.scenarios.difficulties}
    have = set(bal.ai.difficulty)
    problems += [f"rivals.ai.difficulty: no value for {k!r}" for k in sorted(ids - have)]
    problems += [f"rivals.ai.difficulty: unknown difficulty {k!r}" for k in sorted(have - ids)]
    problems += [
        f"rivals.ai.cooldown_months: unknown action {k!r}"
        for k in bal.ai.cooldown_months
        if k not in RIVAL_ACTIONS
    ]
    if bal.ai.violence_shock not in {s.id for s in data.policy_shocks.shocks}:
        problems.append(f"rivals.ai.violence_shock: no shock {bal.ai.violence_shock!r}")
    if list(bal.strength_bands) != sorted(set(bal.strength_bands)):
        problems.append("rivals.strength_bands must rise")
    declared = {a.code for a in data.accounts.accounts}
    problems += [
        f"accounts.yaml: the rivals' account {code} is not declared"
        for code in RIVALS_ACCOUNTS
        if code not in declared
    ]
    return problems


def _quality_problems(data: GameData) -> list[str]:
    """PL-M7d's checks across sections: every rival personality has a cut level and every
    level named is a personality."""
    levels = data.balance.market_quality.rivals
    keys = {p.key for p in data.rivals.personalities}
    problems = [
        f"market_quality.rivals: unknown personality {k!r}" for k in levels if k not in keys
    ]
    problems += [
        f"market_quality.rivals has no cut level for personality {k!r}"
        for k in sorted(keys - set(levels))
    ]
    return problems


def _automation_problems(data: GameData) -> list[str]:
    """PL-M17: every area's seat, lead roles and skills exist; its guardrail keys are unique;
    the lead rank exists; the suspicion label is a label (`agency_views.SUSPICION_LABELS`). The
    action kinds are checked against the dispatcher by tests/unit/test_automation_data.py."""
    from plaza.sim.agency_views import SUSPICION_LABELS

    bal, roles = data.balance.automation, data.roles
    skills = {s.key for s in data.skills.skills}
    seats = {s.key for s in data.seats.seats}
    role_keys = {r.key for r in roles.roles}
    problems: list[str] = []
    if bal.lead_min_rank not in roles.rank_keys():
        problems.append(f"automation.lead_min_rank {bal.lead_min_rank!r} is not a rank")
    if bal.suspect_high not in SUSPICION_LABELS:
        problems.append(f"automation.suspect_high {bal.suspect_high!r} is not a suspicion label")
    for area in data.automation.areas:
        if area.seat is not None and area.seat not in seats:
            problems.append(f"automation area {area.key}: no seat {area.seat!r}")
        problems += [
            f"automation area {area.key}: no role {r!r}"
            for r in area.lead_roles
            if r not in role_keys
        ]
        problems += [
            f"automation area {area.key}: no skill {k!r}" for k in area.weights if k not in skills
        ]
        keys = [g.key for g in area.guardrails]
        if len(keys) != len(set(keys)):
            problems.append(f"automation area {area.key}: guardrail keys repeat")
    if data.balance.holiday.default_months > data.balance.holiday.max_months:
        problems.append("holiday.default_months is above holiday.max_months")
    return problems


def _influence_problems(data: GameData) -> list[str]:
    """PL-M16: every institution has its numbers, every number names an institution, the
    level labels cover the levels, and every institution exists in some plaza."""
    bal, inf = data.balance.influence, data.influence
    keys = {i.key for i in inf.institutions}
    problems: list[str] = []
    for name, table in (
        ("cost_cents", bal.cost_cents),
        ("turn.per_level_bp", bal.turn.per_level_bp),
        ("exposure.per_level_bp", bal.exposure.per_level_bp),
    ):
        if set(table) != keys:
            problems.append(f"influence.{name} must name every institution, and only those")
    for name, table in (("reset.cycle", bal.reset.cycle), ("reset.shock", bal.reset.shock)):
        problems += [f"influence.{name}: unknown institution {k!r}" for k in table if k not in keys]
    if len(inf.level_labels) != bal.max_level + 1:
        problems.append("influence.level_labels: one label a level, 0 to max_level")
    kinds = {p.kind for p in data.plazas.plazas}
    problems += [
        f"influence.{i.key}: no plaza of its kinds exists"
        for i in inf.institutions
        if not kinds & set(i.kinds)
    ]
    return problems


def _leader_problems(data: GameData) -> list[str]:
    """PL-M18: the default lifestyle and protection exist; the heir's role and rank exist; the
    family's ages hang together; the four clean accounts the leader's life posts to exist."""
    bal, fam, leader = data.balance.leader, data.balance.family, data.leader
    problems: list[str] = []
    if bal.default_lifestyle not in {x.key for x in leader.lifestyles}:
        problems.append(f"leader.default_lifestyle {bal.default_lifestyle!r} is not a lifestyle")
    if bal.default_protection not in {x.key for x in leader.protections}:
        problems.append(f"leader.default_protection {bal.default_protection!r} is not defined")
    if fam.heir.role not in {r.key for r in data.roles.roles}:
        problems.append(f"family.heir.role {fam.heir.role!r} is not a role")
    if fam.heir.rank not in data.roles.rank_keys():
        problems.append(f"family.heir.rank {fam.heir.rank!r} is not a rank")
    if fam.partner_min_age < fam.adult_age:
        problems.append("family.partner_min_age must be at least family.adult_age")
    codes = {a.code for a in data.accounts.accounts}
    for code in LEADER_ACCOUNTS:
        if code not in codes:
            problems.append(f"account {code} (PL-M18) is missing")
    return problems


def _research_problems(data: GameData) -> list[str]:
    """PL-M11: every branch's skill is a skill; every founding node names a real tier or family,
    and a family's node is dated as the family is; every tier and family has its node."""
    research, problems = data.research, []
    skills = {s.key for s in data.skills.skills}
    problems += [
        f"research branch {b.key}: unknown skill {b.skill!r}"
        for b in research.branches
        if b.skill not in skills
    ]
    tiers = {t.key for t in data.equipment_tiers.tiers}
    families = {f.key: f for f in data.process_families.families}
    founded_tiers, founded_families = set(), set()
    for n in research.nodes:
        if n.founding is None:
            continue
        if n.founding.tier is not None:
            founded_tiers.add(n.founding.tier)
            if n.founding.tier not in tiers:
                problems.append(f"research node {n.key}: unknown tier {n.founding.tier!r}")
        if n.founding.family is not None:
            fam = families.get(n.founding.family)
            founded_families.add(n.founding.family)
            if fam is None:
                problems.append(f"research node {n.key}: unknown family {n.founding.family!r}")
            elif n.available_from != fam.available_from:
                problems.append(f"research node {n.key}: dated unlike its family")
            elif (
                n.early is not None
                and n.early.available_from is not None
                and fam.available_from is not None
                and n.early.available_from >= fam.available_from
            ):
                problems.append(f"research node {n.key}: early must come before the family")
    problems += [f"equipment tier {t} has no research node" for t in tiers - founded_tiers]
    problems += [
        f"process family {f} has no research node" for f in families.keys() - founded_families
    ]
    branches = set(research.branches[i].key for i in range(len(research.branches)))
    for p in data.rivals.personalities:
        problems += [
            f"rival personality {p.key}: research_bp names unknown branch {b!r}"
            for b in p.research_bp
            if b not in branches
        ]
    return problems


FIRST_ERA_YEAR: Final = 2017  # tunable-exempt: v1's window ends in December 2016


def _eras_problems(data: GameData) -> list[str]:
    """PL-M12 (ADR PL-0022): every control names a dated entry and known precursors, none acts
    before 2017, and each substitution family's dates agree across the files."""
    eras, bal = data.precursor_eras, data.balance.eras
    problems: list[str] = []
    precursors = {p.key: p for p in data.precursors.precursors}
    lands: dict[str, tuple[int, int]] = {}
    for control in eras.controls:
        shock = data.policy_shocks.shock(control.entry)
        if shock is None:
            problems.append(f"precursor control: unknown entry {control.entry!r}")
            continue
        month = control.lands or shock.in_force_ym or shock.ym
        lands[control.entry] = month
        if month < shock.ym:
            problems.append(f"precursor control {control.entry}: lands before it is announced")
        if control.step != "shown" and shock.ym[0] < FIRST_ERA_YEAR:
            problems.append(f"precursor control {control.entry}: acts before {FIRST_ERA_YEAR}")
        problems += [
            f"precursor control {control.entry}: unknown precursor {k!r}"
            for k in control.nodes
            if k not in precursors
        ]
    listing = {
        node: c.entry for c in eras.controls if c.step == "listing" for node in reversed(c.nodes)
    }
    for naming in eras.nodes:
        if naming.node not in precursors:
            problems.append(f"precursor eras: unknown precursor {naming.node!r}")
        elif naming.listed_by != listing.get(naming.node, GENERATED):
            problems.append(f"precursor eras: {naming.node} is not listed by {naming.listed_by}")
        elif precursors[naming.node].substitutes:
            problems.append(f"precursor eras: {naming.node} must name no substitute (PL-0008)")
    era_nodes = {n.node for n in eras.nodes}
    accepted: set[str] = set()
    for row in eras.families:
        family = data.process_families.by_key(row.family)
        node = data.research.founding_family(row.family)
        if family is None or node is None or node.early is None:
            problems.append(f"precursor eras: {row.family!r} is not a family with a project")
            continue
        accepted |= set(family.accepts)
        first = data.process_families.of_product(family.product)
        if all(f.key in {r.family for r in eras.families} for f in first):
            problems.append(f"family {row.family}: {family.product} has no family to replace")
        dated = [family.available_from, node.early.available_from]
        dated += [precursors[k].available_from for k in family.accepts if k in precursors]
        if row.prompted_by == GENERATED:
            if any(d is not None for d in dated):
                problems.append(f"family {row.family}: a generated control dates it, not the data")
            continue
        shock = data.policy_shocks.shock(row.prompted_by)
        if shock is None or row.prompted_by not in lands:
            problems.append(f"family {row.family}: {row.prompted_by!r} is no precursor control")
            continue
        index = lands[row.prompted_by][0] * MONTHS_PER_YEAR + lands[row.prompted_by][1] - 1
        index += bal.opens_months
        opens = (index // MONTHS_PER_YEAR, index % MONTHS_PER_YEAR + 1)
        if dated != [opens, *(shock.ym for _ in dated[1:])]:
            problems.append(
                f"family {row.family}: dates must be {shock.ym} (research, suppliers) and {opens}"
            )
    if accepted != era_nodes:
        problems.append("precursor eras: `nodes` must name exactly what the era families accept")
    undated = {f.key for f in data.process_families.families if f.available_from is None}
    if undated - {f.family for f in eras.families if f.prompted_by == GENERATED}:
        problems.append("a process family with no date must be prompted by a generated control")
    return problems

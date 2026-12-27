"""Recruitment, pay, morale and desertion (PL-M1b; spec 5.2-5.6) on `simcore.hiring`.

The organisation's hiring runs on sim-core's phases, actions and formulas as released, with
Plaza's rules as its `RecruitingContext` (`PlazaRecruiting`, SC-0015):

- **Regions** (brief question 2) are the zones of plazas.yaml until PL-M3a. A member's region
  is their `Person.city` (the zone key): a recruit takes the search's region, the starting
  crew and the leader the home region. A region's id is its payroll place.
- **Pay** (spec 5.4) is a rank's monthly rate x the role's factor x the region's index, rounded
  to whole steps: the member's market rate. The organisation's pay policy (match, lag, lead)
  sets pay as a share of it through sim-core's scale (`apply_scale`: pay rises, never falls).
  Payroll is one dirty-book entry per region, debit payroll, credit dirty cash (PL-0003).
- **The sponsor** (question 5) is the search's actor: their judgement of talent scouts the
  batch and their charisma is the offer's pitch (`HiringKeys.recruiting`). A hired recruit
  keeps their sponsor; while the sponsor is a member, the prospects term applies.
- **Morale** is sim-core's four terms plus Plaza's fairness and leadership terms; desertion is
  sim-core's resignation roll on the `desertion` stream (core row 11, PL-0009).
- **Informant risk** (question 4) drifts up, with no draw, while a member is paid below the
  floor share of their market rate. It is a hidden trait and never leaves the engine.

The leader is a founding member: never paid, no morale, never deserts. Energy is not tracked
and there are no intakes, so those parts of the context are inert.

Draws (TST ADR-0013; PL-0009), each keyed by its own record and named by the caller:
offers on `hiring` (offer id), morale on `morale` and desertion on `desertion` (person id),
pools on `recruit_pool` ((search id, n), the core's batch key, question 1).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Final

import numpy as np
from simcore.hiring.context import (
    CostLine,
    HiringAccounts,
    HiringKeys,
    HiringText,
    IntakeGroup,
    PayrollTally,
    Posting,
    SearchRequest,
)
from simcore.hiring.formulas import monthly_salary_cents
from simcore.hiring.models import Candidate, Offer, PayPolicy, PersonState, Search
from simcore.hiring.phases import apply_scale as scale_step
from simcore.hiring.phases import (
    end_notices,
    expire_candidates,
    lateral_batches,
    morale_and_departures,
    payroll,
    resolve_offers,
    retire_unhired,
    starting_pay,
)
from simcore.hiring.records import HiringRecords, with_employment, with_people
from simcore.hiring.rules import favoured_count
from simcore.kernel.calendar import MONTHS_PER_YEAR, YearMonth
from simcore.kernel.errors import InvalidActionError, UnknownPersonError
from simcore.kernel.fastcopy import replace
from simcore.kernel.ledger import AccountCode, LedgerBalances, LedgerEntry, LedgerLine
from simcore.kernel.log import LogItem, ParamValue
from simcore.kernel.money import BP_DENOMINATOR, Cents, pct_of, round_half_even
from simcore.kernel.rng import RngFactory
from simcore.org.actions import add_nudge
from simcore.org.models import OrgState
from simcore.people.generator import generate_person
from simcore.people.models import Employment, Person, RevealState, WorkMonth
from simcore.people.phase import people_month
from simcore.state import CoreState

from plaza.sim.books import DIRTY, DIRTY_CASH
from plaza.sim.books_state import Books
from plaza.sim.custody import custody_share
from plaza.sim.data_models import INFORMANT_RISK, Balance, GameData, PeopleTables
from plaza.sim.members import Members, work_month
from plaza.sim.missed_pay import MISSED_PAY, Due, gate_payroll, settle_departed, settle_owed
from plaza.sim.recruit_data import ChannelDef, DesertionBalance, HiringBalance, MoraleBalance
from plaza.sim.research.state import BP
from plaza.sim.streams import DESERTION_STREAM, MORALE_STREAM, OFFER_STREAM, POOL_STREAM

PAYROLL: Final[AccountCode] = "D5000_payroll"
REGION_DIM: Final = "region"
ATTR_NEUTRAL: Final = 10.0  # tunable-exempt: the 1-20 scale's midpoint
LOSS_REASONS: Final = ("arrested", "conflict", "expelled", "defected")  # PL-M5, PL-M7
DESERTED: Final = "deserted"

# Inbox templates and memos in Plaza's words (sim-core's `HiringText`).
TEXT: Final = HiringText(
    entity="organisation",
    employee_left="member_left",
    offer_declined="recruit_declined",
    offer_accepted="recruit_joined",
    candidates_arrived="recruits_arrived",
    resigned="member_deserted",
    laid_off="member_let_go",
    fee_memo="Introduction: {name}",
    costs_memo="Pay: {labels}",
    severance_memo="Settlement: {name}",
    founder_lay_off="the leader cannot be let go",
    resign_reason=DESERTED,  # sim-core 0.5: the resignation roll ends a member as deserted
)
MEMBER_LOST: Final = "member_lost"
PROMOTED: Final = "member_promoted"
ROLE_CHANGED: Final = "member_role_changed"


# --- The sub-state ------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Sponsor:
    """Who vouched for a member (brief question 5)."""

    person_id: int
    sponsor_id: int


@dataclass(frozen=True, slots=True)
class SearchRegion:
    """The region a search recruits in (recorded when it opens)."""

    search_id: int
    zone: str


@dataclass(frozen=True, slots=True)
class Recruitment:
    """The recruitment sub-state: sim-core's hiring tuples (searches, offers by id; candidates
    and person states by person id), the organisation's pay policy, each search's region and
    each recruited member's sponsor (by search id and person id)."""

    searches: tuple[Search, ...] = ()
    candidates: tuple[Candidate, ...] = ()
    offers: tuple[Offer, ...] = ()
    person_states: tuple[PersonState, ...] = ()
    pay_policy: PayPolicy = field(default_factory=PayPolicy)
    search_regions: tuple[SearchRegion, ...] = ()
    sponsors: tuple[Sponsor, ...] = ()


@dataclass(frozen=True, slots=True)
class Holder(HiringRecords):
    """sim-core's `HiringHolder` (and `PeopleHolder`) over the members and recruitment
    sub-states, for one step. Built by `holder_of` and written back by `commit`."""

    turn: int
    start_ym: YearMonth
    people: tuple[Person, ...]
    employments: tuple[Employment, ...]
    reveals: tuple[RevealState, ...]
    searches: tuple[Search, ...]
    candidates: tuple[Candidate, ...]
    offers: tuple[Offer, ...]
    person_states: tuple[PersonState, ...]
    pay_policy: PayPolicy
    search_regions: tuple[SearchRegion, ...]
    sponsors: tuple[Sponsor, ...]

    def sponsor_of(self, person_id: int) -> int | None:
        return next((s.sponsor_id for s in self.sponsors if s.person_id == person_id), None)

    def search_zone(self, search_id: int) -> str | None:
        return next((r.zone for r in self.search_regions if r.search_id == search_id), None)

    def is_member(self, person_id: int) -> bool:
        e = self.employment_of(person_id)
        return e is not None and e.status == "active"


def holder_of(state: CoreState) -> Holder:
    members = state.sub(Members)
    rec = state.sub(Recruitment)
    return Holder(
        turn=state.turn,
        start_ym=state.meta.start_ym,
        people=members.people,
        employments=members.employments,
        reveals=members.reveals,
        searches=rec.searches,
        candidates=rec.candidates,
        offers=rec.offers,
        person_states=rec.person_states,
        pay_policy=rec.pay_policy,
        search_regions=rec.search_regions,
        sponsors=rec.sponsors,
    )


def commit(state: CoreState, h: Holder) -> CoreState:
    """Write a holder's tuples back into the two sub-states."""
    state = state.with_sub(Members(h.people, h.employments, h.reveals))
    return state.with_sub(
        Recruitment(
            searches=h.searches,
            candidates=h.candidates,
            offers=h.offers,
            person_states=h.person_states,
            pay_policy=h.pay_policy,
            search_regions=h.search_regions,
            sponsors=h.sponsors,
        )
    )


# --- Pay -----------------------------------------------------------------------------------


def market_rate_cents(balance: Balance, person: Person) -> Cents:
    """A member's market rate a month: the rank's rate x the role's factor x the region's
    index, rounded to whole steps. The leader has none."""
    rate = balance.pay.rank_rate_cents.get(person.level)
    if rate is None:
        return 0
    region = balance.regions.by_zone(person.city or balance.regions.home)
    raw = pct_of(pct_of(rate, balance.pay.role_factor(person.role)), region.pay_index_bp)
    step = balance.pay.round_to_cents
    return max(step, round_half_even(raw, step) * step)


def market_pay_cents(balance: Balance, person: Person) -> Cents:
    """The market rate a year (sim-core salaries are yearly)."""
    return MONTHS_PER_YEAR * market_rate_cents(balance, person)


def policy_pay(balance: Balance, policy: PayPolicy, person: Person) -> Cents:
    """What the organisation's pay policy pays a member a year (0 for the leader). A whole
    number of cents a month, so a month's pay is exact."""
    market = market_rate_cents(balance, person)
    return MONTHS_PER_YEAR * pct_of(market, policy.pct_bp)


# --- The recruiting context ----------------------------------------------------------------


class PlazaRecruiting:
    """Plaza's `RecruitingContext[Holder, LedgerEntry, LogItem]` (SC-0015)."""

    def __init__(
        self,
        data: GameData,
        home_areas: Mapping[str, str] | None = None,
        morale_feeds: Mapping[int, float] | None = None,
        market_pull: float = 1.0,
        leader_share: float = 1.0,
        research: tuple[int, int] = (BP, BP),
    ) -> None:
        self._data = data
        # PL-M11: the player's `desertion` and `recruit.appeal` factors (untouched at 10,000)
        self._resign_bp, self._appeal_bp = research
        self._leader_share = leader_share  # PL-M10c: the leader in custody leads at a share
        self._pull = market_pull  # PL-M7a: rivals recruiting this month
        self._feeds = dict(morale_feeds or {})  # PL-M5b: heat bands and open cases, by member
        self._home_areas = dict(home_areas or {})  # PL-M3a: a recruit's home plaza by zone
        self._balance = data.balance
        self._tables = data.people
        self.keys = HiringKeys(recruiting="charisma")
        self.text = TEXT
        self.accounts = HiringAccounts(cash=DIRTY_CASH, fees=PAYROLL, bonuses=PAYROLL)

    # configuration
    @property
    def config(self) -> Balance:
        return self._balance

    @property
    def data(self) -> PeopleTables:
        return self._tables

    @property
    def hiring(self) -> HiringBalance:
        return self._balance.hiring

    @property
    def morale(self) -> MoraleBalance:
        return self._balance.morale

    @property
    def resign(self) -> DesertionBalance:
        return self._balance.desertion

    @property
    def tag_reveal_bp_per_month(self) -> float:
        return 0.0  # Plaza has no tags

    @property
    def tag_reveal_bp_on_check(self) -> float:
        return 0.0

    # books
    def entry(
        self, turn: int, entity_id: int, memo: str, postings: tuple[Posting, ...]
    ) -> LedgerEntry:
        lines = []
        for p in postings:
            dims: tuple[tuple[str, str | int], ...] = ()
            if p.place:
                dims = ((REGION_DIM, self._balance.regions.by_id(p.place).zone),)
            lines.append(LedgerLine(p.account, p.amount, dims=dims))
        return LedgerEntry(turn, entity_id, memo, tuple(lines), book=DIRTY)

    def inbox(
        self,
        turn: int,
        entity_id: int,
        template: str,
        link_kind: str | None,
        link_id: int | None,
        params: Mapping[str, ParamValue],
    ) -> LogItem:
        return _item(turn, entity_id, template, link_kind, link_id, params)

    # pay
    def start(self, state: Holder) -> YearMonth:
        return state.start_ym

    def entities(self, state: Holder) -> Sequence[int]:
        return tuple(sorted({e.entity_id for e in state.employments if e.counts_as_staff}))

    def pay_policy(self, state: Holder, entity_id: int) -> PayPolicy:
        return state.pay_policy

    def with_pay_policy(self, state: Holder, entity_id: int, policy: PayPolicy) -> Holder:
        return replace(state, pay_policy=policy)

    def market_pay(self, state: Holder, entity_id: int, person: Person) -> Cents:
        return market_pay_cents(self._balance, person)

    def scale_pay(self, state: Holder, entity_id: int, person: Person) -> Cents | None:
        if person.founding_member:
            return None
        return policy_pay(self._balance, state.pay_policy, person)

    def starting_salary(self, state: Holder, entity_id: int, person: Person) -> Cents:
        return self.scale_pay(state, entity_id, person) or 0

    def intake_salary(self, state: Holder, entity_id: int, person: Person) -> Cents:
        return 0  # no intakes

    def market_bonus(
        self, state: Holder, entity_id: int, person: Person, year: int, salary_cents: Cents
    ) -> Cents:
        return 0  # no cuts or bonuses until income (brief question 6)

    def bonus_follows_policy(self, person: Person) -> bool:
        return False

    def salary_account(self, person: Person) -> AccountCode | None:
        return None if person.founding_member else PAYROLL

    def benefits(self, monthly_cents: Cents) -> Cents:
        return 0

    def payroll_places(self, state: Holder, entity_id: int) -> tuple[int | None, ...]:
        return tuple(
            sorted(
                {
                    self.place_of(state, entity_id, state.person(e.person_id))
                    for e in state.staff(entity_id)
                }
            )
        )

    def place_of(self, state: Holder, entity_id: int, person: Person) -> int:
        regions = self._balance.regions
        return regions.by_zone(person.city or regions.home).id

    def cost_lines(
        self, state: Holder, entity_id: int, place: int | None, tally: PayrollTally
    ) -> tuple[CostLine, ...]:
        return (CostLine("pay", PAYROLL, tally.salary(PAYROLL)),)

    def placement_fee(
        self, state: Holder, candidate: Candidate, person: Person, salary: Cents
    ) -> Cents:
        return 0

    @property
    def bonus_month(self) -> int:
        return MONTHS_PER_YEAR  # December; no bonus is paid (market_bonus is 0)

    @property
    def severance_months(self) -> int:
        return 0

    @property
    def pay_policy_limits(self) -> tuple[int, int]:
        return self._balance.pay.policy_limits_bp

    # morale
    def favoured_interests(self, person: Person) -> int:
        weights = self._data.roles.role(person.role).interest_weights
        return favoured_count(person, weights, self._balance.morale.interest_weight_from)

    def hours_target(self, person: Person) -> int:
        return self._balance.people.levels[person.level].capacity_hours

    def has_sponsor(self, state: Holder, person_id: int) -> bool:
        sponsor = state.sponsor_of(person_id)
        return sponsor is not None and state.is_member(sponsor)

    def extra_morale_terms(
        self, state: Holder, employment: Employment, person: Person, work: WorkMonth | None
    ) -> Sequence[float]:
        terms = (
            fairness_term(state, employment, person, self._balance),
            leadership_term(state, employment.entity_id, self._balance) * self._leader_share,
        )
        feed = self._feeds.get(person.id, 0.0)
        return (*terms, feed) if feed else terms  # PL-M5b sub-task 11

    def morale_factor(self, state: Holder, person_id: int) -> float:
        return 1.0  # heat scales it from PL-M5

    def market_pull(self, state: Holder) -> float:
        return self._pull  # PL-M7a: 1.0, raised by each rival recruiting this month

    def resign_factor(self, state: Holder, entity_id: int) -> float:
        return 1.0 if self._resign_bp == BP else self._resign_bp / BP

    def month_mult(self, level: str, month: int) -> float:
        return 1.0

    def resigns(self, person: Person) -> bool:
        # PL-M20: nor does whoever leads now; a successor who left had no succession
        return not (person.founding_member or person.is_founder)

    # searches
    def channel_terms(self, channel: str) -> ChannelDef:
        found = self._balance.channels.get(channel)
        if found is None:
            raise InvalidActionError(f"unknown channel {channel!r}")
        return found

    def closes_after_batch(self, channel: str) -> bool:
        return False  # a pool is worked every month until the search is closed

    def level_mix(self, role: str) -> Mapping[str, float]:
        return recruit_rank_mix(self._data, role)

    def tier_weights(self, role: str, tiers: tuple[str, ...]) -> Mapping[str, float] | None:
        return None

    def new_person(
        self,
        state: Holder,
        gen: np.random.Generator,
        search: Search,
        level: str,
        person_id: int,
        tier: str | None,
        intake: bool,
    ) -> Person:
        zone = state.search_zone(search.id) or self._balance.regions.home
        home_area = self._home_areas.get(zone) or zone_home_area(self._data, zone)
        return generate_person(
            gen,
            self._tables,
            self._balance,
            state.turn,
            self._data.roles.role(search.role),
            level,
            person_id=person_id,
            city=zone,
            name_pool=self._balance.members.name_pool,
            home_area=home_area,
        )

    def standing(self, state: Holder, entity_id: int, role: str | None, intake: bool) -> float:
        return 0.0  # reputation by plaza arrives later (spec 14)

    def pitch_bonus(self, state: Holder, entity_id: int) -> float:
        """PL-M11: `recruit.appeal` scores an offer as if its pay were that share higher."""
        if self._appeal_bp == BP:
            return 0.0
        return self._balance.hiring.offer.w_salary * (self._appeal_bp - BP) / BP

    def check_search(
        self, state: Holder, entity_id: int, request: SearchRequest, balances: LedgerBalances
    ) -> None:
        channel = self.channel_terms(request.channel)
        # The sponsor is the search's actor (sim-core 0.5 passes it as `request.actor_id`): an
        # active member, and for the recruiter channel a member in that role.
        sponsor_id = request.actor_id
        sponsor = None if sponsor_id is None else state.employment_of(sponsor_id)
        if sponsor_id is None or sponsor is None or sponsor.status != "active":
            raise UnknownPersonError(f"person {sponsor_id} is not an active member")
        if channel.role is not None and state.person(sponsor_id).role != channel.role:
            raise InvalidActionError(
                f"only a {self.role_label(channel.role).lower()} can work that channel"
            )
        if not recruit_rank_mix(self._data, request.role):
            raise InvalidActionError(f"a {request.role!r} is promoted, not recruited")
        zones = {r.zone for r in self._balance.regions.zones}
        if request.place not in zones:
            raise InvalidActionError(f"unknown region {request.place!r}")

    def on_search_opened(
        self, state: Holder, entity_id: int, search: Search, request: SearchRequest
    ) -> Holder:
        assert request.place is not None  # check_search refused anything else
        regions = (*state.search_regions, SearchRegion(search.id, request.place))
        return replace(state, search_regions=tuple(sorted(regions, key=lambda r: r.search_id)))

    def check_offer(self, state: Holder, candidate: Candidate) -> None:
        return None

    def check_lay_off(self, state: Holder, person: Person) -> None:
        raise InvalidActionError("members cannot be let go yet")

    def energy_cost(self, key: str) -> int:
        return 0

    def role_label(self, role: str) -> str:
        return self._data.roles.role(role).label

    def level_label(self, level: str) -> str:
        return next(r.label for r in self._data.roles.ranks if r.key == level)

    def channel_label(self, channel: str) -> str:
        return channel

    @property
    def energy_per_month(self) -> int:
        return 0

    # intakes (none)
    def is_intake(self, channel: str) -> bool:
        return False

    def intake_start_turn(self, state: Holder) -> int:
        return state.turn

    def intake_pool_open(self, state: Holder) -> bool:
        return False

    def intake_groups(self, state: Holder, search: Search) -> Sequence[IntakeGroup]:
        return ()

    def intake_expires(self, state: Holder) -> int:
        return state.turn

    def intake_adjuster(self, state: Holder, search: Search) -> Callable[[Person], Person] | None:
        return None

    def trial_month(self, state: Holder) -> bool:
        return False

    @property
    def intake_level(self) -> str:
        return self._data.roles.ranks[0].key

    @property
    def intake_knowledge(self) -> Sequence[str]:
        return ()


def _item(
    turn: int,
    entity_id: int,
    template: str,
    link_kind: str | None,
    link_id: int | None,
    params: Mapping[str, ParamValue],
) -> LogItem:
    ordered = tuple(sorted(params.items()))
    return LogItem(
        turn=turn,
        entity_id=entity_id,
        kind=template,
        message=", ".join(f"{k}={v}" for k, v in ordered),
        template=template,
        params=ordered,
        link_kind=link_kind,
        link_id=link_id,
    )


def zone_home_area(data: GameData, zone: str) -> str:
    """A zone's lowest-id plaza by key: a recruit's home plaza when the organisation holds
    none there (PL-M3a; no draw)."""
    return next(p.key for p in data.plazas.plazas if p.zone == zone)


def recruit_rank_mix(data: GameData, role: str) -> Mapping[str, float]:
    """A recruit's rank weights for a role: `hiring.rank_mix` limited to ranks that can hold
    the role. Empty for the leader's role and for roles only a promotion reaches."""
    try:
        r = data.roles.role(role)
    except KeyError:
        return {}
    if r.leader_only:
        return {}
    return {
        rank: w
        for rank, w in data.balance.hiring.rank_mix.items()
        if w > 0 and data.roles.holds(r, rank)
    }


# --- Plaza's morale terms -------------------------------------------------------------------


def fairness_term(state: Holder, employment: Employment, person: Person, bal: Balance) -> float:
    """Pay below the average for the same rank in the organisation lowers morale:
    max(fairness_min, fairness_slope x (pay / average - 1)); nothing at or above it."""
    peers = [
        e.salary_cents
        for e in state.staff(employment.entity_id)
        if e.salary_cents > 0 and state.person(e.person_id).level == person.level
    ]
    if not peers or employment.salary_cents <= 0:
        return 0.0
    average = sum(peers) / len(peers)  # money-exact: ratio
    ratio = employment.salary_cents / average  # money-exact: ratio
    if ratio >= 1.0:
        return 0.0
    cfg = bal.morale
    return max(cfg.fairness_min, cfg.fairness_slope * (ratio - 1.0))


def leadership_term(state: Holder, entity_id: int, bal: Balance) -> float:
    """The leader's leadership against 10, clamped to +-leadership_cap points."""
    leader = next(
        (
            state.person(e.person_id)
            for e in state.staff(entity_id)
            if state.person(e.person_id).is_founder
        ),
        None,
    )
    if leader is None:
        return 0.0
    cfg = bal.morale
    raw = cfg.leadership_per_point * (leader.skills["leadership"] - ATTR_NEUTRAL)
    return min(max(raw, -cfg.leadership_cap), cfg.leadership_cap)


# --- Informant risk (question 4) ------------------------------------------------------------


def informant_drift(state: Holder, bal: Balance, unpaid: Mapping[int, int] | None = None) -> Holder:
    """Members paid below `pay.informant_floor_bp` of their market rate gain hidden informant
    risk: `pay.informant_drift` x (floor - pay share), clamped to 1-20. No draw; it never
    falls here. From PL-M4 a month's pay not paid (`unpaid`, cents by member) counts as
    underpayment: the share is of the pay actually paid."""
    missed = unpaid or {}
    floor = bal.pay.informant_floor_bp / BP_DENOMINATOR
    moved: list[Person] = []
    for e in state.employments:
        if e.status != "active":
            continue
        person = state.person(e.person_id)
        market = market_pay_cents(bal, person)
        if person.founding_member or market <= 0:
            continue
        share = e.salary_cents / market  # money-exact: ratio
        owed = missed.get(e.person_id, 0)
        monthly = monthly_salary_cents(e.salary_cents)
        if owed and monthly > 0:
            share *= (monthly - min(owed, monthly)) / monthly  # money-exact: ratio
        if share >= floor:
            continue
        risk = person.hidden[INFORMANT_RISK] + bal.pay.informant_drift * (floor - share)
        moved.append(replace(person, hidden=person.hidden.updated({INFORMANT_RISK: risk})))
    return with_people(state, moved)


# --- Promotion, role changes and losses (sub-tasks 9-10) ------------------------------------


def _active(state: Holder, entity_id: int, person_id: int) -> tuple[Employment, Person]:
    e = state.employment_of(person_id)
    if e is None or e.entity_id != entity_id or e.status != "active":
        raise UnknownPersonError(f"person {person_id} is not an active member")
    person = state.person(person_id)
    if person.founding_member:
        raise InvalidActionError("the leader's rank and role are their own")
    return e, person


def promote(
    state: Holder, data: GameData, entity_id: int, person_id: int
) -> tuple[Holder, LogItem]:
    """One rank up, to council at most (spec 5.2); pay follows the policy at once."""
    e, person = _active(state, entity_id, person_id)
    ranks = [r.key for r in data.roles.ranks if not r.leader_only]
    i = ranks.index(person.level)
    if i + 1 >= len(ranks):
        raise InvalidActionError(
            f"{person.first_name} {person.last_name} is already on the council"
        )
    promoted = replace(person, level=ranks[i + 1])
    state = _repay(with_people(state, [promoted]), data.balance, e, promoted)
    params: dict[str, ParamValue] = {
        "name": f"{person.first_name} {person.last_name}",
        "rank": next(r.label for r in data.roles.ranks if r.key == promoted.level),
    }
    return state, _item(state.turn, entity_id, PROMOTED, "person", person_id, params)


def change_role(
    state: Holder, data: GameData, entity_id: int, person_id: int, role: str
) -> tuple[Holder, LogItem]:
    """A new role whose minimum rank the member holds (spec 5.2); pay follows the policy."""
    e, person = _active(state, entity_id, person_id)
    try:
        target = data.roles.role(role)
    except KeyError:
        raise InvalidActionError(f"unknown role {role!r}") from None
    if target.leader_only:
        raise InvalidActionError("the leader's role is the leader's own")
    if target.key == person.role:
        raise InvalidActionError(f"already a {target.label.lower()}")
    if not data.roles.holds(target, person.level):
        raise InvalidActionError(f"a {target.label.lower()} must be at least {target.min_rank}")
    moved = replace(person, role=target.key)
    state = _repay(with_people(state, [moved]), data.balance, e, moved)
    params: dict[str, ParamValue] = {
        "name": f"{person.first_name} {person.last_name}",
        "role": target.label,
    }
    return state, _item(state.turn, entity_id, ROLE_CHANGED, "person", person_id, params)


def _repay(state: Holder, bal: Balance, e: Employment, person: Person) -> Holder:
    """Pay follows the policy for the member's new rank or role; it is never cut."""
    pay = policy_pay(bal, state.pay_policy, person)
    if pay > e.salary_cents:
        state = with_employment(state, replace(e, salary_cents=pay))
    return state


def reprice(state: Holder, data: GameData) -> Holder:
    """Every active member's pay set to the current policy at once, up or down (a new pay
    policy is the player's explicit choice; the monthly scale step only ever raises pay)."""
    for e in state.employments:
        if e.status != "active":
            continue
        person = state.person(e.person_id)
        if person.founding_member:
            continue
        pay = policy_pay(data.balance, state.pay_policy, person)
        if pay != e.salary_cents:
            state = with_employment(state, replace(e, salary_cents=pay))
    return state


def lose_member(
    state: Holder, entity_id: int, person_id: int, reason: str
) -> tuple[Holder, LogItem]:
    """A member lost to arrest, conflict or expulsion (PL-M5b, PL-M7): the employment ends
    at once, and the loss is reported as an outcome (ADR PL-0008 section 4). The leader's
    capture is PL-M18's succession, so the leader is refused."""
    if reason not in LOSS_REASONS:
        raise InvalidActionError(f"unknown reason {reason!r}")
    e, person = _active(state, entity_id, person_id)
    state = with_employment(
        state, replace(e, status="ended", end_turn=state.turn, end_reason=reason)
    )
    params: dict[str, ParamValue] = {
        "name": f"{person.first_name} {person.last_name}",
        "reason": reason,
    }
    return state, _item(state.turn, entity_id, MEMBER_LOST, "person", person_id, params)


# --- The month (sub-task 11) ----------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class MonthOut:
    state: CoreState
    entries: tuple[LedgerEntry, ...]
    log: tuple[LogItem, ...]


def _sponsor_new_hires(state: Holder, turn: int) -> Holder:
    """A recruit hired this month keeps the search's sponsor."""
    added = []
    for offer in state.offers:
        if offer.status != "accepted" or offer.resolved_turn != turn:
            continue
        candidate = state.candidate(offer.candidate_id)
        search = None if candidate is None else state.search(candidate.search_id)
        if search is not None:
            added.append(Sponsor(offer.candidate_id, search.actor_id))
    if not added:
        return state
    keep = [s for s in state.sponsors if s.person_id not in {a.person_id for a in added}]
    return replace(state, sponsors=tuple(sorted([*keep, *added], key=lambda s: s.person_id)))


def recruitment_month(
    state: CoreState,
    rng: RngFactory,
    data: GameData,
    mentoring: Mapping[int, float] | None = None,
    overhead: Mapping[int, int] | None = None,
    areas: Mapping[int, str] | None = None,
    default_area: str | None = None,
    home_areas: Mapping[str, str] | None = None,
    dirty_cash: int | None = None,
) -> MonthOut:
    """The people phase at PL-M1b, in a fixed order (brief sub-task 11): notices end, offers
    resolve, pay follows the policy, payroll; growth, strain and the reveal (PL-M1a); morale
    and desertion; informant-risk drift; recruits leave the pool; new batches arrive.

    From PL-M2 (`plaza.sim.org_month`): each member's supervisor sets their growth multiplier
    (`mentoring`, TST 13.5) and coordination overhead adds to their month (`overhead`, basis
    points; ADR PL-0013). The month's work, which morale's hours term also reads, includes it.

    From PL-M3a (`plaza.sim.org_month`): each member's hours fall in the plaza they work
    (`areas`, a plaza key by member; a member not listed, such as this month's hire, works
    `default_area`, the home plaza), and a recruit's home plaza is their region's
    (`home_areas`, by zone).

    From PL-M4 (`dirty_cash`, the balance when the phase starts): pay owed is paid first, and
    members the cash does not cover after payroll are owed their month, lose morale and count
    the unpaid share as underpayment (`plaza.sim.missed_pay`). Without it pay is never short,
    as before PL-M4."""
    from plaza.sim.informants import people_feeds
    from plaza.sim.research.modifiers import player_factor_bp
    from plaza.sim.rivals_market import market_pull

    morale_feeds, strain_feeds = people_feeds(state, data)  # PL-M5b sub-task 11
    ctx = PlazaRecruiting(
        data,
        home_areas,
        morale_feeds,
        market_pull(state, data),  # PL-M7a
        custody_share(state, data),  # PL-M10c
        (
            player_factor_bp(state, data, "desertion"),
            player_factor_bp(state, data, "recruit.appeal"),
        ),  # PL-M11
    )
    h = holder_of(state)
    logs: list[LogItem] = []
    entries: list[LedgerEntry] = []

    h, items = end_notices(h, ctx, ctx.text)
    logs += items
    h, posted, items = resolve_offers(h, rng, ctx, stream=OFFER_STREAM)
    entries += posted
    logs += items
    h = _sponsor_new_hires(h, h.turn)
    h = scale_step(h, ctx.scale_pay)
    cash = None if dirty_cash is None else dirty_cash + _cash_moved(entries)
    posted, items = payroll(h, ctx)
    entries += posted
    logs += items
    books = state.sub(Books)
    unpaid: Mapping[int, int] = {}
    if cash is not None:
        books, posted, cash = settle_owed(books, h.turn, PLAYER_ENTITY, cash)
        entries += posted
        gated = gate_payroll(books, h.turn, PLAYER_ENTITY, _dues(h), cash)
        books, unpaid, cash = gated.books, gated.unpaid, gated.cash
        entries += gated.entries
        if unpaid:
            logs.append(_missed_pay_item(h.turn, len(unpaid)))

    staff = {e.person_id for e in h.employments if e.counts_as_staff}
    extra = overhead or {}
    where = areas or {}
    work = {
        p.id: work_month(p, data, extra.get(p.id, 0), where.get(p.id, default_area))
        for p in h.people
        if p.id in staff
    }
    h = people_month(
        h,
        h.start_ym,
        rng,
        data.people,
        data.balance,
        work,
        mentoring,
        strain_factor=lambda pid: strain_feeds.get(pid, 1.0),
    )

    h, items = morale_and_departures(
        h, rng, ctx, work, morale_stream=MORALE_STREAM, resign_stream=DESERTION_STREAM
    )
    logs += items
    if cash is not None and books.owed:  # PL-M10c: nobody who has left is owed
        staff_now = frozenset(
            e.person_id for e in h.employments if e.entity_id == PLAYER_ENTITY and e.counts_as_staff
        )
        left = settle_departed(books, h.turn, PLAYER_ENTITY, cash, staff_now)
        books, cash = left.books, left.cash
        entries += left.entries
        if left.paid or left.written_off:
            logs.append(_departed_item(h.turn, left.paid, left.written_off))
    h = informant_drift(h, data.balance, unpaid)
    h = expire_candidates(h)
    # sim-core 0.5 (PL-M4 sub-task 1): recruits never hired leave the state some months after
    # they left the pool. Plaza keeps no rows of its own for them (sponsors and regions are
    # kept for hired members and searches), so the retired ids need no further step.
    h, _retired = retire_unhired(h, after_months=data.balance.hiring.retire_after_months)
    h, items = lateral_batches(h, rng, ctx, stream=POOL_STREAM)
    logs += items
    out = commit(state, h)
    if cash is not None:
        out = _owed_nudges(out.with_sub(books), data)
    return MonthOut(out, tuple(entries), tuple(logs))


# --- missed pay (PL-M4 sub-task 8; `plaza.sim.missed_pay`) ------------------------------------

PLAYER_ENTITY: Final = 1  # the player's organisation (plaza.sim.state.PLAYER_ORG_ID)
MISSED_PAY_ITEM: Final = "pay_missed"
DEPARTED_PAY_ITEM: Final = "pay_settled_on_leaving"  # PL-M10c


def _cash_moved(entries: Sequence[LedgerEntry]) -> int:
    """Dirty cash moved by the entries posted so far this phase (debit positive)."""
    return sum(ln.amount for e in entries for ln in e.lines if ln.account == DIRTY_CASH)


def _dues(h: Holder) -> list[Due]:
    """Each member's month of pay, as payroll posts it, with the member's region."""
    return [
        Due(e.person_id, h.person(e.person_id).city or "", monthly_salary_cents(e.salary_cents))
        for e in h.employments
        if e.entity_id == PLAYER_ENTITY and e.counts_as_staff and e.salary_cents > 0
    ]


def _departed_item(turn: int, paid: int, written_off: int) -> LogItem:
    """PL-M10c: the departure sweep's report line."""
    params = (("paid", paid), ("written_off", written_off))
    return LogItem(
        turn=turn,
        entity_id=PLAYER_ENTITY,
        kind=DEPARTED_PAY_ITEM,
        message=f"paid={paid}, written_off={written_off}",
        template=DEPARTED_PAY_ITEM,
        params=params,
        link_kind="books",
        link_id=PLAYER_ENTITY,
    )


def _missed_pay_item(turn: int, members: int) -> LogItem:
    return LogItem(
        turn=turn,
        entity_id=PLAYER_ENTITY,
        kind=MISSED_PAY_ITEM,
        message=f"members={members}",
        template=MISSED_PAY_ITEM,
        params=(("members", members),),
        link_kind="books",
        link_id=PLAYER_ENTITY,
    )


def _owed_nudges(state: CoreState, data: GameData) -> CoreState:
    """Each member still on the books and owed pay loses `books.missed_pay_morale` this month
    (a sim-core nudge, applied with PL-M2's after the month)."""
    points = data.balance.books.missed_pay_morale
    on_books = {e.person_id for e in state.sub(Members).employments if e.counts_as_staff}
    owed = [o.person_id for o in state.sub(Books).owed if o.person_id in on_books]
    if not owed or points == 0:
        return state
    org = state.sub(OrgState)
    for pid in owed:
        org = add_nudge(org, pid, state.turn, -points, MISSED_PAY)
    return state.with_sub(org)


def start_recruitment(state: CoreState, data: GameData) -> CoreState:
    """A new game: the crew paid at the match policy and at starting morale (sim-core's
    `starting_pay`). Plaza tracks no energy (`energy_per_month` 0), so from sim-core 0.5 the
    leader has no energy record."""
    ctx = PlazaRecruiting(data)
    return commit(state, starting_pay(holder_of(state), ctx))


def monthly_payroll_cents(state: CoreState, entity_id: int) -> Cents:
    """The month's pay bill: every member's monthly pay, as payroll posts it."""
    members = state.sub(Members)
    return sum(
        monthly_salary_cents(e.salary_cents)
        for e in members.employments
        if e.entity_id == entity_id and e.counts_as_staff and e.salary_cents > 0
    )

"""The player's immediate actions on members (PL-M1b brief, sub-task 12; TST ADR-0014).

Each action takes effect at once, in its own transaction, and is appended to the save's action
log with a sequence number. The dataclasses are Plaza's decision-log vocabulary (sim-core
keeps no action set yet, SC-0015 section 4); the dispatcher calls `simcore.hiring.actions`
for recruiting and pay, and `plaza.sim.recruitment` for promotion and role changes.

Who acts (sim-core's `actor_id`): a search's sponsor opens it, and its batch is scouted by the
sponsor's judgement of talent; an offer is made by the recruit's sponsor while they are a
member (their charisma is the pitch), else by the leader; the leader meets and checks
recruits, withdraws offers, closes searches and sets the pay policy. Energy is not tracked.

A new pay policy re-prices every member at once, down as well as up (the player's explicit
cut; sim-core's monthly scale step only ever raises pay).

An action's draws (a check's tag rolls; Plaza has no tags yet, so none are made) come from
`actions`, keyed by the action's sequence number.

PL-M2 adds the structure's and seats' actions (`plaza.sim.org_actions`): the same log, the same
endpoint, dispatched to their own handlers. They draw nothing. PL-M3a adds the territory's
(`plaza.sim.territory_actions`) the same way; after a structure action, a dissolved unit's
plaza assignment is dropped and a claim it alone worked lapses. PL-M3c adds the routes'
(`plaza.sim.logistics_actions`); a dissolved unit's route crew is cleared. PL-M6 adds the council's
(`plaza.sim.council_actions`): every action is first checked against the player's standing
(a deposed player acts only as a plaza holder), a claim counts against the council's
mandate, and a holder whose plaza or membership is gone loses the plaza.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, Literal

import numpy as np
from simcore.hiring import actions as core
from simcore.hiring.context import SearchRequest
from simcore.hiring.models import PolicyMode
from simcore.kernel.calendar import MONTHS_PER_YEAR
from simcore.kernel.errors import InvalidActionError, UnknownCandidateError
from simcore.kernel.ledger import LedgerBalances, LedgerEntry
from simcore.kernel.log import LogItem
from simcore.kernel.rng import RngFactory
from simcore.state import CoreState

from plaza.sim.automation.actions import (
    AUTOMATION_ACTION_TYPES,
    AUTOMATION_KINDS,
    AutomationAction,
)
from plaza.sim.books import chart
from plaza.sim.books_actions import BOOKS_ACTION_TYPES, BooksAction, Money
from plaza.sim.books_actions import REGISTRY as BOOKS_ACTIONS
from plaza.sim.books_actions import apply_action as apply_books_action
from plaza.sim.conflict_actions import CONFLICT_ACTION_TYPES, ConflictAction
from plaza.sim.conflict_actions import REGISTRY as CONFLICT_ACTIONS
from plaza.sim.conflict_actions import apply_action as apply_conflict_action
from plaza.sim.corridors import enter_for_claim, live_data
from plaza.sim.council import count_claims, reconcile
from plaza.sim.council_actions import COUNCIL_ACTION_TYPES, CouncilAction, check_standing
from plaza.sim.council_actions import REGISTRY as COUNCIL_ACTIONS
from plaza.sim.council_actions import apply_action as apply_council_action
from plaza.sim.data_models import GameData
from plaza.sim.enforcement_actions import ENFORCEMENT_ACTION_TYPES, EnforcementAction
from plaza.sim.enforcement_actions import REGISTRY as ENFORCEMENT_ACTIONS
from plaza.sim.enforcement_actions import apply_action as apply_enforcement_action
from plaza.sim.errors import GameOverError
from plaza.sim.events_actions import EVENTS_ACTION_TYPES, EventsAction
from plaza.sim.events_actions import REGISTRY as EVENTS_ACTIONS
from plaza.sim.events_actions import apply_action as apply_events_action
from plaza.sim.imports_actions import IMPORTS_ACTION_TYPES, ImportsAction
from plaza.sim.imports_actions import REGISTRY as IMPORTS_ACTIONS
from plaza.sim.imports_actions import apply_action as apply_imports_action
from plaza.sim.influence_actions import INFLUENCE_ACTION_TYPES, InfluenceAction
from plaza.sim.influence_actions import REGISTRY as INFLUENCE_ACTIONS
from plaza.sim.influence_actions import apply_action as apply_influence_action
from plaza.sim.leader.actions import AT_CAMPAIGN_END, LEADER_ACTION_TYPES, LeaderAction
from plaza.sim.leader.actions import REGISTRY as LEADER_ACTIONS
from plaza.sim.leader.actions import apply_action as apply_leader_action
from plaza.sim.leader.attention import charge_energy, nepotism
from plaza.sim.legitimacy.actions import LEGITIMACY_ACTION_TYPES, LegitimacyAction
from plaza.sim.legitimacy.actions import REGISTRY as LEGITIMACY_ACTIONS
from plaza.sim.legitimacy.actions import apply_action as apply_legitimacy_action
from plaza.sim.logistics import tidy_routes
from plaza.sim.logistics_actions import LOGISTICS_ACTION_TYPES, LogisticsAction
from plaza.sim.logistics_actions import REGISTRY as LOGISTICS_ACTIONS
from plaza.sim.logistics_actions import apply_action as apply_logistics_action
from plaza.sim.org_actions import ORG_ACTION_TYPES, OrgAction
from plaza.sim.org_actions import REGISTRY as ORG_ACTIONS
from plaza.sim.org_actions import apply_action as apply_org_action
from plaza.sim.recruitment import (
    Holder,
    PlazaRecruiting,
    change_role,
    commit,
    holder_of,
    promote,
    reprice,
)
from plaza.sim.research.actions import RESEARCH_ACTION_TYPES, RESEARCH_KINDS, ResearchAction
from plaza.sim.sitdowns.actions import SITDOWN_ACTION_TYPES, SITDOWN_KINDS, SitdownAction
from plaza.sim.sitdowns.actions import apply_action as apply_sitdown_action
from plaza.sim.state import PLAYER_ORG_ID, is_active
from plaza.sim.supply import tidy_sites
from plaza.sim.supply_actions import REGISTRY as SUPPLY_ACTIONS
from plaza.sim.supply_actions import SUPPLY_ACTION_TYPES, SupplyAction
from plaza.sim.supply_actions import apply_action as apply_supply_action
from plaza.sim.territory import forget_units
from plaza.sim.territory_actions import REGISTRY as TERRITORY_ACTIONS
from plaza.sim.territory_actions import TERRITORY_ACTION_TYPES, AssignUnit, TerritoryAction
from plaza.sim.territory_actions import apply_action as apply_territory_action


@dataclass(frozen=True, slots=True)
class OpenSearch:
    sponsor_id: int
    region: str  # a zone key (brief question 2)
    role: str
    channel: str
    kind: Literal["open_search"] = "open_search"


@dataclass(frozen=True, slots=True)
class CloseSearch:
    search_id: int
    kind: Literal["close_search"] = "close_search"


@dataclass(frozen=True, slots=True)
class Meet:
    """Sit down with a recruit (sim-core's interview; required before an offer)."""

    candidate_id: int
    kind: Literal["meet"] = "meet"


@dataclass(frozen=True, slots=True)
class Check:
    """Ask around about a recruit (sim-core's reference check)."""

    candidate_id: int
    kind: Literal["check"] = "check"


@dataclass(frozen=True, slots=True)
class MakeOffer:
    candidate_id: int
    monthly_cents: int  # pay a month (sim-core's salaries are yearly: x 12)
    kind: Literal["make_offer"] = "make_offer"


@dataclass(frozen=True, slots=True)
class WithdrawOffer:
    offer_id: int
    kind: Literal["withdraw_offer"] = "withdraw_offer"


@dataclass(frozen=True, slots=True)
class SetPayPolicy:
    mode: PolicyMode
    pct_bp: int = 10_000  # tunable-exempt: match pays 100%
    kind: Literal["set_pay_policy"] = "set_pay_policy"


@dataclass(frozen=True, slots=True)
class Promote:
    person_id: int
    kind: Literal["promote"] = "promote"


@dataclass(frozen=True, slots=True)
class ChangeRole:
    person_id: int
    role: str
    kind: Literal["change_role"] = "change_role"


type Action = (
    OpenSearch
    | CloseSearch
    | Meet
    | Check
    | MakeOffer
    | WithdrawOffer
    | SetPayPolicy
    | Promote
    | ChangeRole
    | OrgAction  # PL-M2
    | TerritoryAction  # PL-M3a
    | SupplyAction  # PL-M3b
    | BooksAction  # PL-M4
    | LogisticsAction  # PL-M3c
    | CouncilAction  # PL-M6
    | EnforcementAction  # PL-M5b
    | EventsAction  # PL-M8
    | ConflictAction  # PL-M7b
    | ImportsAction  # PL-M7c
    | AutomationAction  # PL-M17
    | InfluenceAction  # PL-M16
    | LeaderAction  # PL-M18
    | ResearchAction  # PL-M11
    | LegitimacyAction  # PL-M19
    | SitdownAction  # PL-M15
)

ACTION_KINDS: Final = (
    "open_search",
    "close_search",
    "meet",
    "check",
    "make_offer",
    "withdraw_offer",
    "set_pay_policy",
    "promote",
    "change_role",
    *ORG_ACTIONS.kinds,  # PL-M2
    *TERRITORY_ACTIONS.kinds,  # PL-M3a
    *SUPPLY_ACTIONS.kinds,  # PL-M3b
    *BOOKS_ACTIONS.kinds,  # PL-M4
    *LOGISTICS_ACTIONS.kinds,  # PL-M3c
    *COUNCIL_ACTIONS.kinds,  # PL-M6
    *ENFORCEMENT_ACTIONS.kinds,  # PL-M5b
    *EVENTS_ACTIONS.kinds,  # PL-M8
    *CONFLICT_ACTIONS.kinds,  # PL-M7b
    *IMPORTS_ACTIONS.kinds,  # PL-M7c
    *AUTOMATION_KINDS,  # PL-M17
    *INFLUENCE_ACTIONS.kinds,  # PL-M16
    *LEADER_ACTIONS.kinds,  # PL-M18
    *RESEARCH_KINDS,  # PL-M11
    *LEGITIMACY_ACTIONS.kinds,  # PL-M19
    *SITDOWN_KINDS,  # PL-M15
)


@dataclass(frozen=True, slots=True)
class ActionResult:
    state: CoreState
    entries: tuple[LedgerEntry, ...] = ()
    log: tuple[LogItem, ...] = ()


def player_id(state: CoreState) -> int:
    """The player's person: the chart's root (after a capture, the successor), else the
    founding leader's id (`structure.player_person`)."""
    from plaza.sim.structure import player_person

    return player_person(state)


def _offer_maker(h: Holder, candidate_id: int, leader: int) -> int:
    candidate = h.candidate(candidate_id)
    if candidate is None:
        raise UnknownCandidateError(f"no recruit {candidate_id}")
    search = h.search(candidate.search_id)
    if search is not None and h.is_member(search.actor_id):
        return search.actor_id
    return leader


def apply_action(
    state: CoreState,
    action: Action,
    data: GameData,
    rng: RngFactory,
    seq: int,
    dirty_cash: int = 0,
    balances: LedgerBalances | None = None,
) -> ActionResult:
    """Apply one action now. Pure: the same state, action, data, seed, sequence number and
    dirty cash always give the same result. `dirty_cash` is the balance a site's setup is
    paid from (PL-M3b). `balances` are the ledger's, which the books actions read (PL-M4)."""
    if isinstance(action, AT_CAMPAIGN_END):  # PL-M18: the choice at the campaign's end
        changed, entries, items = apply_leader_action(state, action, data)
        return ActionResult(changed, entries, items)
    if not is_active(state):
        raise GameOverError("the campaign has ended")
    opening: tuple[tuple[LedgerEntry, ...], tuple[LogItem, ...]] = ((), ())
    if isinstance(action, AssignUnit):  # PL-M14: a first claim in a region enters it
        state, stakes, news = enter_for_claim(state, rng, data, action.plaza_id)
        opening = (stakes, news)
    data = live_data(state, data)  # PL-M14
    check_standing(state, action.kind, getattr(action, "plaza_id", None))  # PL-M6
    state = charge_energy(state, action, data)  # PL-M18: a sit-down takes the leader's energy
    out = _apply(state, action, data, rng, seq, dirty_cash, balances)
    out = ActionResult(*nepotism(state, out.state, action, data, out.entries, out.log))
    if isinstance(action, TERRITORY_ACTION_TYPES):  # PL-M6: claims against the mandate
        counted, items = count_claims(state, out.state, data)
        return ActionResult(counted, (*opening[0], *out.entries), (*opening[1], *out.log, *items))
    reconciled, items = reconcile(out.state, data)  # PL-M6: a holder who left loses the plaza
    return ActionResult(reconciled, out.entries, (*out.log, *items))


def _apply(
    state: CoreState,
    action: Action,
    data: GameData,
    rng: RngFactory,
    seq: int,
    dirty_cash: int,
    balances: LedgerBalances | None,
) -> ActionResult:
    if isinstance(action, COUNCIL_ACTION_TYPES):  # PL-M6: holders, proposals, lobbying, votes
        changed, entries, items = apply_council_action(state, action, data, dirty_cash)
        return ActionResult(changed, entries, items)
    if isinstance(action, ORG_ACTION_TYPES):  # PL-M2: structure and seats
        reorganised = apply_org_action(state, action, data)
        reorganised, lapsed = forget_units(reorganised, data)  # PL-M3a: a dissolved unit's plaza
        # PL-M3b: its site; PL-M3c: its route
        return ActionResult(tidy_routes(tidy_sites(reorganised)), log=lapsed)
    if isinstance(action, TERRITORY_ACTION_TYPES):  # PL-M3a: territory
        claimed, items = apply_territory_action(state, action, data)
        return ActionResult(tidy_sites(claimed), log=items)  # PL-M3b: a unit moved off a site
    if isinstance(action, SUPPLY_ACTION_TYPES):  # PL-M3b: sites and sales
        changed, entries, items = apply_supply_action(state, action, data, dirty_cash)
        return ActionResult(tidy_routes(changed), entries, items)  # PL-M3c: a crew now at a site
    if isinstance(action, BOOKS_ACTION_TYPES):  # PL-M4: fronts, loans, the leader's account
        money = Money({} if balances is None else balances, chart(data))
        changed, entries, items = apply_books_action(state, action, data, money)
        return ActionResult(changed, entries, items)
    if isinstance(action, ENFORCEMENT_ACTION_TYPES):  # PL-M5b: cases and suspects
        changed, entries, items = apply_enforcement_action(state, action, data, rng, dirty_cash)
        return ActionResult(changed, entries, items)
    if isinstance(action, LOGISTICS_ACTION_TYPES):  # PL-M3c: routes
        routed, entries, items = apply_logistics_action(state, action, data)
        return ActionResult(routed, entries, items)
    if isinstance(action, IMPORTS_ACTION_TYPES):  # PL-M7c: buying an imported product
        changed, entries, items = apply_imports_action(state, action, data, rng, dirty_cash)
        return ActionResult(changed, entries, items)
    if isinstance(action, EVENTS_ACTION_TYPES):  # PL-M8: an answer to an event
        changed, entries, items = apply_events_action(state, action, data, rng, dirty_cash)
        return ActionResult(changed, entries, items)
    if isinstance(action, AUTOMATION_ACTION_TYPES):  # PL-M17: areas, owners and proposals
        from plaza.sim.automation.actions import apply_action as apply_automation_action

        def dispatch(
            now: CoreState, move: Action
        ) -> tuple[CoreState, tuple[LedgerEntry, ...], tuple[LogItem, ...]]:
            done = apply_action(now, move, data, rng, seq, dirty_cash, balances)
            return done.state, done.entries, done.log

        changed, entries, items = apply_automation_action(state, action, data, dirty_cash, dispatch)
        return ActionResult(changed, entries, items)
    if isinstance(action, LEADER_ACTION_TYPES):  # PL-M18: the leader's life and family
        changed, entries, items = apply_leader_action(state, action, data)
        return ActionResult(changed, entries, items)
    if isinstance(action, RESEARCH_ACTION_TYPES):  # PL-M11: research projects
        from plaza.sim.research.actions import apply_action as apply_research_action

        changed, items = apply_research_action(state, action, data)
        return ActionResult(changed, log=items)
    if isinstance(action, LEGITIMACY_ACTION_TYPES):  # PL-M19: the lawful group and the exit
        changed, entries, items = apply_legitimacy_action(state, action, data, balances or {})
        return ActionResult(changed, entries, items)
    if isinstance(action, SITDOWN_ACTION_TYPES):  # PL-M15: sit-downs
        changed, items = apply_sitdown_action(state, action, data, rng)
        return ActionResult(changed, log=items)
    if isinstance(action, CONFLICT_ACTION_TYPES):  # PL-M7b: wars and alliances
        changed, items = apply_conflict_action(state, action, data, rng, seq)
        return ActionResult(changed, log=items)
    if isinstance(action, INFLUENCE_ACTION_TYPES):  # PL-M16: reach
        changed, entries, items = apply_influence_action(state, action, data)
        return ActionResult(changed, entries, items)
    ctx = PlazaRecruiting(data)
    h = holder_of(state)
    leader = player_id(state)  # PL-M5b: after a capture the successor acts

    def draws() -> np.random.Generator:
        return rng.stream(state.turn, "actions", seq)

    match action:
        case OpenSearch():
            # The sponsor check is `PlazaRecruiting.check_search`'s (sim-core 0.5's actor_id).
            request = SearchRequest(role=action.role, channel=action.channel, place=action.region)
            out = core.open_search(h, ctx, action.sponsor_id, request, {})
        case CloseSearch():
            out = core.close_search(h, ctx, leader, action.search_id)
        case Meet():
            out = core.check_candidate(h, ctx, leader, action.candidate_id, "interview", draws)
        case Check():
            out = core.check_candidate(
                h, ctx, leader, action.candidate_id, "reference_check", draws
            )
        case MakeOffer():
            if action.monthly_cents <= 0:
                raise InvalidActionError("pay must be positive")
            out = core.make_offer(
                h,
                ctx,
                _offer_maker(h, action.candidate_id, leader),
                action.candidate_id,
                action.monthly_cents * MONTHS_PER_YEAR,
            )
        case WithdrawOffer():
            out = core.withdraw_offer(h, ctx, leader, action.offer_id)
        case SetPayPolicy():
            out = core.set_pay_policy(h, ctx, leader, action.mode, action.pct_bp)
            out = core.Outcome(reprice(out.state, data), out.entries, out.log)
        case Promote():
            moved, item = promote(h, data, PLAYER_ORG_ID, action.person_id)
            return ActionResult(commit(state, moved), log=(item,))
        case ChangeRole():
            moved, item = change_role(h, data, PLAYER_ORG_ID, action.person_id, action.role)
            return ActionResult(commit(state, moved), log=(item,))
    return ActionResult(commit(state, out.state), out.entries, out.log)

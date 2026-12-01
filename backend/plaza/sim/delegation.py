"""Delegated recruitment through a cell leader (PL-M2 sub-task 9; spec 5.6; TST formulas.md
13.10, ADR-0015; sim-core `simcore.org.delegates`).

A hiring plan is owned by a crew or cell leader, or the second-in-command, never the leader.
Each month, after PL-M1b's recruitment month, sim-core's `work_plans` has each active plan's
delegate open a search when the plan is short (in the plan's region, with the delegate as the
recruits' sponsor), meet the best recruits the organisation does not know well, scout the
role's searches, and make offers at the plan's share of the ask. Hires join the plan's unit.

`PlazaDelegation` is sim-core's `Delegation` over PL-M1b's recruitment, which it uses as is:
its requests are sim-core's hiring actions (`simcore.hiring.actions`) on PL-M1b's holder and
`PlazaRecruiting` context, so every rule of PL-M1b's (regions, channels, the interview before
an offer, the lowball floor) applies to a delegate as to the player. Choosing reads only what
the organisation can see (revealed ranges): a delegate with poor judgement of talent, whose
interviews narrow less, picks worse.

Plaza tracks no energy, so the delegate's month is a budget held for the month only
(`org.delegate_energy`, each request at `org.delegate_costs`). Draws come from core stream
`delegate`, key (person id, n), inside the requests (none are made: Plaza has no tags).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Final, Literal

from simcore.hiring import actions as core
from simcore.hiring.context import SearchRequest
from simcore.hiring.hook import (
    CandidateView,
    HireView,
    SearchView,
    candidate_views,
    hire_views,
    search_views,
)
from simcore.kernel.ledger import LedgerBalances, LedgerEntry
from simcore.kernel.log import LogItem
from simcore.kernel.rng import RngFactory
from simcore.kernel.scale import ATTR_NEUTRAL
from simcore.org.authority import Applied, Draws
from simcore.org.delegates import DelegateRun, activity_text, work_plans
from simcore.org.models import HiringPlan, OrgState, PlanActivity
from simcore.org.seat_models import LeadershipState
from simcore.people.models import PA_KEY
from simcore.people.reveal import revealed_range, shown_rating
from simcore.state import CoreState

from plaza.sim.data_models import GameData
from plaza.sim.members import Members
from plaza.sim.recruitment import PlazaRecruiting, commit, holder_of
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.streams import DELEGATE_STREAM
from plaza.sim.structure import SECOND_IN_COMMAND, root_leader

PLAN_ACTIVITY: Final = "plan_activity"  # the log kind of a delegate's month
LEADS_PLANS: Final = ("crew", "cell")  # unit kinds whose leaders may own a plan

type RequestKind = Literal["open_search", "interview", "scout", "offer", "close_search"]


@dataclass(frozen=True, slots=True)
class Request:
    """One thing a delegate asks recruitment to do."""

    kind: RequestKind
    role: str = ""
    channel: str = ""
    level: str | None = None
    plan_id: int | None = None
    candidate_id: int = 0
    search_id: int = 0
    salary_cents: int = 0  # a year, as sim-core's offers take it
    unit_id: int | None = None


def may_own_plan(state: CoreState, person_id: int) -> bool:
    """An active member who leads a crew or cell, or holds the second-in-command's seat;
    never the leader."""
    if person_id == root_leader(state) or person_id not in state.sub(Members).active_ids(
        PLAYER_ORG_ID
    ):
        return False
    led = state.sub(OrgState).led_unit(person_id)
    if led is not None and led.kind in LEADS_PLANS:
        return True
    holder = state.sub(LeadershipState).holder(PLAYER_ORG_ID, SECOND_IN_COMMAND)
    return holder is not None and holder.person_id == person_id


def plan_region(state: CoreState, data: GameData, plan: HiringPlan) -> str:
    """Where a plan recruits: the zone of the region its unit sits in, else the home region."""
    org = state.sub(OrgState)
    unit_id = plan.unit_id
    seen: set[int] = set()
    while unit_id is not None and unit_id not in seen:
        seen.add(unit_id)
        unit = org.unit(unit_id)
        if unit is None:
            break
        if unit.kind == "region" and unit.area is not None:
            return unit.area
        unit_id = unit.parent_id
    return data.balance.regions.home


class PlazaDelegation:
    """sim-core's `Delegation` (and `OrgAccess`) over Plaza's state, for one month."""

    def __init__(self, data: GameData) -> None:
        self._data = data
        self._ctx = PlazaRecruiting(data)
        self._left: dict[int, int] = {}

    # the org sub-state and the books
    def org(self, state: CoreState) -> OrgState:
        return state.sub(OrgState)

    def with_org(self, state: CoreState, org: OrgState) -> CoreState:
        return state.with_sub(org)

    def entities(self, state: CoreState) -> Sequence[int]:
        del state
        return (PLAYER_ORG_ID,)

    def employer_of(self, state: CoreState, person_id: int) -> int | None:
        return next(
            (
                e.entity_id
                for e in state.sub(Members).employments
                if e.person_id == person_id and e.counts_as_staff
            ),
            None,
        )

    def may_own_plan(self, state: CoreState, person_id: int) -> bool:
        return may_own_plan(state, person_id)

    # what the organisation can see of people
    def known_score(self, state: CoreState, entity_id: int, person_id: int) -> float:
        members = state.sub(Members)
        person = members.person(person_id)
        reveal = members.reveal(entity_id, person_id)
        if person is None or reveal is None:
            return float(ATTR_NEUTRAL)
        return shown_rating(person, reveal, self._data.roles.role(person.role).primary)

    def known_potential(self, state: CoreState, entity_id: int, person_id: int) -> float:
        members = state.sub(Members)
        person = members.person(person_id)
        reveal = members.reveal(entity_id, person_id)
        if person is None or reveal is None:
            return float(ATTR_NEUTRAL)
        lo, hi = revealed_range(person, reveal, PA_KEY)
        return (lo + hi) / 2

    def potential_level(self, level: str) -> bool:
        return level == self._data.roles.ranks[0].key  # the lowest rank: room to grow

    # the hiring system (PL-M1b's)
    def energy_cost(self, request: Request) -> int:
        return self._data.balance.org.delegate_costs.of(request.kind)

    def energy_left(self, state: CoreState, person_id: int) -> int | None:
        del state
        return self._left.get(person_id, 0)

    def set_energy(self, state: CoreState, person_id: int, energy: int) -> CoreState:
        self._left[person_id] = energy
        return state

    def searches(self, state: CoreState, entity_id: int) -> Sequence[SearchView]:
        return search_views(holder_of(state), entity_id)

    def candidates(self, state: CoreState, entity_id: int, role: str) -> Sequence[CandidateView]:
        return candidate_views(holder_of(state), entity_id, lambda _c: False, role)

    def hires(self, state: CoreState, entity_id: int, turn: int) -> Sequence[HireView]:
        return hire_views(holder_of(state), entity_id, turn)

    def apply(
        self,
        state: CoreState,
        request: Request,
        *,
        actor_id: int,
        draws: Draws,
        balances: LedgerBalances,
    ) -> Applied[CoreState, LedgerEntry, LogItem]:
        """One request as the delegate (sim-core's hiring actions, PL-M1b's rules); a refused
        one raises and changes nothing."""
        h, ctx = holder_of(state), self._ctx
        match request.kind:
            case "open_search":
                plan = state.sub(OrgState).plan(request.plan_id or 0)
                assert plan is not None
                search = SearchRequest(
                    role=request.role,
                    channel=request.channel,
                    level=request.level,
                    plan_id=request.plan_id,
                    place=plan_region(state, self._data, plan),
                )
                out = core.open_search(h, ctx, actor_id, search, balances)
            case "interview":
                out = core.check_candidate(
                    h, ctx, actor_id, request.candidate_id, "interview", draws
                )
            case "scout":
                out = core.scout(h, ctx, actor_id, request.search_id)
            case "offer":
                out = core.make_offer(
                    h,
                    ctx,
                    actor_id,
                    request.candidate_id,
                    request.salary_cents,
                    request.plan_id,
                    request.unit_id,
                )
            case "close_search":
                out = core.close_search(h, ctx, actor_id, request.search_id)
        self._left[actor_id] = self._left.get(actor_id, 0) - self.energy_cost(request)
        return Applied(commit(state, out.state), out.entries, out.log)

    def advance(self, balances: LedgerBalances, entries: tuple[LedgerEntry, ...]) -> LedgerBalances:
        del entries  # no recruitment request posts to the books
        return balances

    # the requests a delegate sends
    def open_search(self, role: str, channel: str, level: str | None, plan_id: int) -> Request:
        return Request("open_search", role=role, channel=channel, level=level, plan_id=plan_id)

    def interview(self, candidate_id: int) -> Request:
        return Request("interview", candidate_id=candidate_id)

    def scout(self, search_id: int) -> Request:
        return Request("scout", search_id=search_id)

    def offer(
        self, candidate_id: int, salary_cents: int, plan_id: int, unit_id: int | None
    ) -> Request:
        return Request(
            "offer",
            candidate_id=candidate_id,
            salary_cents=salary_cents,
            plan_id=plan_id,
            unit_id=unit_id,
        )

    def close_search(self, search_id: int) -> Request:
        return Request("close_search", search_id=search_id)

    # the month's terms, and the log of a plan's activity
    def search_channel(self, plan_channel: str) -> str:
        return plan_channel

    def plan_log(self, state: CoreState, plan: HiringPlan, activity: PlanActivity) -> LogItem:
        person = state.sub(Members).person(plan.owner_id)
        name = "" if person is None else f"{person.first_name} {person.last_name}"
        role = self._data.roles.role(plan.role).label.lower()
        text = activity_text(activity, role, plan.focus)
        return LogItem(
            turn=state.turn,
            entity_id=plan.entity_id,
            kind=PLAN_ACTIVITY,
            message=f"{name} {text}.",
            link_kind="plan",
            link_id=plan.id,
        )


def delegates_month(
    state: CoreState, rng: RngFactory, data: GameData
) -> DelegateRun[CoreState, Request, LedgerEntry, LogItem]:
    """Every active plan's delegate works it (sim-core's `work_plans`), after the month's
    recruitment: this month's hires join their plans' units first."""
    world = PlazaDelegation(data)
    org = data.balance.org
    return work_plans(
        state,
        turn=state.turn,
        world=world,
        access=world,
        rng=rng,
        stream=DELEGATE_STREAM,
        balances={},
        energy_per_month=org.delegate_energy,
        reserve=org.delegate_reserve,
    )

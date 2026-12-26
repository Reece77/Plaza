"""The player's council actions (PL-M6 brief, sub-task 3; TST ADR-0014: immediate actions).

Each is a frozen dataclass with a `kind`, applied at once through sim-core's `ActionRegistry`,
logged in PL-M1b's action log and posted through `POST /actions`. Every rule an action could
break raises a `SimError` and changes nothing. Nothing here draws.

- `appoint_holder`: a member of `council.holder_min_rank` or above holds a held plaza (not the
  home plaza, not a claim) and takes a seat if one is free (Reece's decisions 1 and 4).
- `remove_holder`: the plaza returns to the leader; the removed holder keeps a confidence
  `removal_shock` lower, which a later appointment starts from.
- `propose`: the leader's proposal on an open agenda motion (a tribute rate on the grid, or a
  claim count up to `max_mandate`).
- `lobby`: a payment (dirty cash, `D5460_council_payments`) or a sit-down with one seat on one
  open motion (decision 7).
- `cast_vote`: the player's vote as a plaza holder (decision 10).

In holder standing (the player deposed) only the actions in `HOLDER_KINDS` are allowed, and the
territory ones only on the player's own plaza (`check_standing`, called by the dispatcher).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Final, Literal

from simcore.actions import ActionRegistry
from simcore.kernel.ledger import LedgerEntry
from simcore.kernel.log import LogItem
from simcore.state import CoreState

from plaza.sim.books import DIRTY_CASH
from plaza.sim.council import (
    COUNCIL_PAYMENTS,
    clamp_confidence,
    ensure_council,
    entry,
    leader_id_of,
    log_item,
    name_of,
    plaza_name,
    rank_at_least,
    reseat,
)
from plaza.sim.council_state import HOLDER, LEADER, Council, FormerHolder, PlazaHolder
from plaza.sim.data_models import GameData
from plaza.sim.errors import CouncilRuleError, MotionNotFoundError, PlazaNotFoundError
from plaza.sim.members import Members
from plaza.sim.sitdowns.state import Sitdowns
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.structure import player_person
from plaza.sim.territory_state import Territory


@dataclass(frozen=True, slots=True)
class AppointHolder:
    plaza_id: int
    person_id: int
    kind: Literal["appoint_holder"] = "appoint_holder"


@dataclass(frozen=True, slots=True)
class RemoveHolder:
    plaza_id: int
    kind: Literal["remove_holder"] = "remove_holder"


@dataclass(frozen=True, slots=True)
class Propose:
    motion_id: int
    value: int  # a tribute rate in bp, or a number of claims
    kind: Literal["propose"] = "propose"


@dataclass(frozen=True, slots=True)
class Lobby:
    motion_id: int
    person_id: int
    method: Literal["payment", "sitdown"]
    kind: Literal["lobby"] = "lobby"


@dataclass(frozen=True, slots=True)
class CastVote:
    motion_id: int
    yes: bool
    kind: Literal["cast_vote"] = "cast_vote"


type CouncilAction = AppointHolder | RemoveHolder | Propose | Lobby | CastVote
type Outcome = tuple[CoreState, tuple[LedgerEntry, ...], tuple[LogItem, ...]]
type Handler = Callable[[CoreState, CouncilAction, GameData, int], Outcome]

# Kinds a deposed player may take as a plaza holder (decision 10): the council vote, their own
# plaza's tax and spending, and their own recruiting.
HOLDER_KINDS: Final = frozenset(
    {
        "cast_vote",
        "set_tax_level",
        "set_plaza_spending",
        "open_search",
        "close_search",
        "meet",
        "check",
        "make_offer",
        "withdraw_offer",
        "answer_event",  # PL-M8: a deposed player still answers events
    }
)
OWN_PLAZA_KINDS: Final = frozenset({"set_tax_level", "set_plaza_spending"})


def check_standing(state: CoreState, kind: str, plaza_id: int | None) -> None:
    """Refuse an action the player's standing does not allow, and a claim on a splinter's
    plaza."""
    council = state.sub(Council)
    if kind == "assign_unit" and plaza_id is not None and council.splinter_at(plaza_id):
        from plaza.sim.holders import SPLINTER_HOLDER, holder_of

        if holder_of(state, plaza_id) == SPLINTER_HOLDER:  # PL-M7a: until it is a rival
            raise CouncilRuleError("that plaza is held by a splinter")  # decision 13
    if council.standing == LEADER:
        if kind == "cast_vote":
            raise CouncilRuleError("the leader proposes and lobbies; holders vote")
        return
    if kind not in HOLDER_KINDS:
        raise CouncilRuleError("as a plaza holder you act only on your own plaza and recruiting")
    mine = council.holder(player_person(state))
    if kind in OWN_PLAZA_KINDS and (mine is None or plaza_id != mine.plaza_id):
        raise CouncilRuleError("as a plaza holder you act only on your own plaza")


def _leader_only(council: Council) -> None:
    if council.standing != LEADER:
        raise CouncilRuleError("only the leader may do that")


def _open_motion(council: Council, motion_id: int) -> None:
    motion = council.motion(motion_id)
    if motion is None:
        raise MotionNotFoundError(f"no motion {motion_id}")
    if motion.status != "open":
        raise CouncilRuleError("that motion is no longer open")


def appoint_holder(state: CoreState, action: CouncilAction, data: GameData, _cash: int) -> Outcome:
    assert isinstance(action, AppointHolder)
    cb = data.balance.council
    council = state.sub(Council)
    _leader_only(council)
    terr = state.sub(Territory)
    if not any(p.id == action.plaza_id for p in data.plazas.plazas):
        raise PlazaNotFoundError(f"no plaza {action.plaza_id}")
    hold = terr.hold(action.plaza_id)
    if hold is None or not hold.held:
        raise CouncilRuleError("only a plaza you hold can have a holder")
    if action.plaza_id == terr.home_plaza_id:
        raise CouncilRuleError("the home plaza is the leader's own")
    if council.holder_at(action.plaza_id) is not None:
        raise CouncilRuleError(f"{plaza_name(data, action.plaza_id)} already has a holder")
    members = state.sub(Members)
    person = members.person(action.person_id)
    if person is None or action.person_id not in members.active_ids(PLAYER_ORG_ID):
        raise CouncilRuleError("a holder must be an active member")
    player = player_person(state)
    if action.person_id in (player, leader_id_of(council, player)):
        raise CouncilRuleError("the leader holds plazas directly")
    if not rank_at_least(data, person.level, cb.holder_min_rank):
        raise CouncilRuleError("a holder must be a lieutenant or above")
    if council.holder(action.person_id) is not None:
        raise CouncilRuleError(f"{name_of(state, action.person_id)} already holds a plaza")
    former = {f.person_id: f.confidence for f in council.former}
    confidence = min(cb.confidence.start, former.get(action.person_id, cb.confidence.start))
    holder = PlazaHolder(action.plaza_id, action.person_id, state.turn, confidence)
    council = council.put_holder(holder)
    council = replace(
        council, former=tuple(f for f in council.former if f.person_id != action.person_id)
    )
    council = reseat(council, state.turn, cb, full=False)
    item = log_item(
        state.turn,
        "holder_appointed",
        "plaza",
        action.plaza_id,
        name=name_of(state, action.person_id),
        plaza=plaza_name(data, action.plaza_id),
    )
    return state.with_sub(council), (), (item,)


def remove_holder(state: CoreState, action: CouncilAction, data: GameData, _cash: int) -> Outcome:
    assert isinstance(action, RemoveHolder)
    cb = data.balance.council
    council = state.sub(Council)
    _leader_only(council)
    holder = council.holder_at(action.plaza_id)
    if holder is None:
        raise CouncilRuleError(f"{plaza_name(data, action.plaza_id)} has no holder")
    challenge = council.open_challenge()
    if challenge is not None and challenge.challenger_id == holder.person_id:
        raise CouncilRuleError("a challenger cannot be removed while the challenge stands")
    shocked = clamp_confidence(holder.confidence - cb.confidence.removal_shock)
    council = council.drop_holder(action.plaza_id)
    former = [f for f in council.former if f.person_id != holder.person_id]
    former.append(FormerHolder(holder.person_id, shocked))
    council = replace(council, former=tuple(sorted(former, key=lambda f: f.person_id)))
    council = reseat(council, state.turn, cb, full=False)
    item = log_item(
        state.turn,
        "holder_removed",
        "plaza",
        action.plaza_id,
        name=name_of(state, holder.person_id),
        plaza=plaza_name(data, action.plaza_id),
    )
    return state.with_sub(council), (), (item,)


def propose(state: CoreState, action: CouncilAction, data: GameData, _cash: int) -> Outcome:
    assert isinstance(action, Propose)
    cb = data.balance.council
    council = state.sub(Council)
    _leader_only(council)
    _open_motion(council, action.motion_id)
    motion = council.motion(action.motion_id)
    assert motion is not None
    if motion.kind == "tribute":
        t = cb.tribute
        if (
            not t.min_rate_bp <= action.value <= t.max_rate_bp
            or (action.value - t.min_rate_bp) % t.step_bp
        ):
            raise CouncilRuleError(
                f"a tribute rule is {t.min_rate_bp // 100}-{t.max_rate_bp // 100}% "
                f"in steps of {t.step_bp // 100}"
            )
    elif motion.kind == "expansion":
        if not 0 <= action.value <= cb.expansion.max_mandate:
            raise CouncilRuleError(f"the mandate is 0 to {cb.expansion.max_mandate} claims")
    else:
        raise CouncilRuleError("a challenge is not the leader's to propose")
    council = council.put_motion(replace(motion, proposal=action.value))
    item = log_item(
        state.turn, "motion_proposed", "motion", motion.id, motion=motion.kind, value=action.value
    )
    return state.with_sub(council), (), (item,)


def lobby(state: CoreState, action: CouncilAction, data: GameData, dirty_cash: int) -> Outcome:
    assert isinstance(action, Lobby)
    cb = data.balance.council
    council = state.sub(Council)
    _leader_only(council)
    _open_motion(council, action.motion_id)
    seat = next(
        (s for s in council.seats_of(action.motion_id) if s.person_id == action.person_id), None
    )
    if seat is None:
        raise CouncilRuleError("that member has no seat on this motion")
    if seat.fixed != -1:
        raise CouncilRuleError("that member's vote is already decided")
    entries: list[LedgerEntry] = []
    if action.method == "payment":
        if seat.paid:
            raise CouncilRuleError("that member has already been paid on this motion")
        cost = cb.lobby.payment_cents
        if dirty_cash < cost:
            raise CouncilRuleError("not enough dirty cash for the payment")
        entries.append(
            entry(state.turn, "Council payment", COUNCIL_PAYMENTS, DIRTY_CASH, cost, None)
        )
        council = council.put_seat(replace(seat, paid=True))
        holder = council.holder(action.person_id)
        if holder is not None:
            council = council.put_holder(
                replace(
                    holder,
                    confidence=clamp_confidence(holder.confidence + cb.lobby.payment_confidence),
                )
            )
    else:
        if seat.sitdown:
            raise CouncilRuleError("you have already sat down with that member on this motion")
        if state.sub(Sitdowns).held_on(action.motion_id, action.person_id):  # PL-M15
            raise CouncilRuleError("you have already sat down with that member on this motion")
        if council.sitdowns_used >= cb.lobby.sitdowns_per_meeting:
            raise CouncilRuleError("no sit-downs left for this meeting")
        council = council.put_seat(replace(seat, sitdown=True))
        council = replace(council, sitdowns_used=council.sitdowns_used + 1)
    item = log_item(
        state.turn,
        f"lobby_{action.method}",
        "person",
        action.person_id,
        name=name_of(state, action.person_id),
    )
    return state.with_sub(council), tuple(entries), (item,)


def cast_vote(state: CoreState, action: CouncilAction, data: GameData, _cash: int) -> Outcome:
    assert isinstance(action, CastVote)
    council = state.sub(Council)
    if council.standing != HOLDER:
        raise CouncilRuleError("the leader proposes and lobbies; holders vote")
    _open_motion(council, action.motion_id)
    player = player_person(state)
    seat = next((s for s in council.seats_of(action.motion_id) if s.person_id == player), None)
    if seat is None:
        raise CouncilRuleError("you have no seat on this motion")
    motion = council.motion(action.motion_id)
    assert motion is not None
    if motion.kind == "remove_leader" and motion.subject_id == player:
        raise CouncilRuleError("you are the challenger: your vote is yes")
    council = council.put_seat(replace(seat, fixed=1 if action.yes else 0))
    return state.with_sub(council), (), ()


_KINDS: Final = (
    ("appoint_holder", AppointHolder, appoint_holder),
    ("remove_holder", RemoveHolder, remove_holder),
    ("propose", Propose, propose),
    ("lobby", Lobby, lobby),
    ("cast_vote", CastVote, cast_vote),
)


def _registry() -> ActionRegistry[Handler]:
    reg: ActionRegistry[Handler] = ActionRegistry()
    for kind, cls, fn in _KINDS:
        reg.register({kind: cls}, fn)
    return reg


REGISTRY: Final = _registry()
COUNCIL_ACTION_TYPES: Final = tuple(cls for _, cls, _ in _KINDS)


def apply_action(
    state: CoreState, action: CouncilAction, data: GameData, dirty_cash: int
) -> Outcome:
    state = ensure_council(state, data)
    """Apply one action at once, or raise a `SimError` and change nothing."""
    return REGISTRY.handler(action)(state, action, data, dirty_cash)

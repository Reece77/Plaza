"""The player's legitimacy actions (PL-M19 sub-tasks 3 and 5; TST ADR-0014: immediate).

- `found_group`: free; needs a front that is not frozen.
- `join_group`: a front stops laundering and enters the group, its clean clock at 0.
- `leave_group`: the front leaves; its extra levels are sold at book value into clean cash,
  and its clock is lost.
- `expand_business`: the next level at the type's price from clean cash, held in
  `C1200_legitimate_assets`, earning after `build_months`.
- `declare_exit`: when every condition the player can see is met; the review starts.
- `withdraw_exit`: ends a review, with no wait.

A refusal names only what the player already sees: an undiscovered case never blocks or colours
a declaration. A deposed player may take none of them (`council_actions.check_standing`).
Nothing draws, and no entry crosses the books.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Final, Literal

from simcore.actions import ActionRegistry
from simcore.kernel.ledger import LedgerBalances, LedgerEntry, account_balance
from simcore.kernel.log import LogItem
from simcore.state import CoreState

from plaza.sim.books import CLEAN, CLEAN_CASH
from plaza.sim.books_state import Books, Front
from plaza.sim.data_models import GameData
from plaza.sim.errors import FrontNotFoundError, LegitimacyRuleError
from plaza.sim.fronts import FRONT_DIM, entry, front_type
from plaza.sim.legitimacy.rules import broken, refreshed
from plaza.sim.legitimacy.state import BuiltLevel, Business, Legitimacy
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.structure import player_person
from plaza.sim.supply import log_item

ASSETS: Final = "C1200_legitimate_assets"


@dataclass(frozen=True, slots=True)
class FoundGroup:
    kind: Literal["found_group"] = "found_group"


@dataclass(frozen=True, slots=True)
class JoinGroup:
    front_id: int
    kind: Literal["join_group"] = "join_group"


@dataclass(frozen=True, slots=True)
class LeaveGroup:
    front_id: int
    kind: Literal["leave_group"] = "leave_group"


@dataclass(frozen=True, slots=True)
class ExpandBusiness:
    front_id: int
    kind: Literal["expand_business"] = "expand_business"


@dataclass(frozen=True, slots=True)
class DeclareExit:
    kind: Literal["declare_exit"] = "declare_exit"


@dataclass(frozen=True, slots=True)
class WithdrawExit:
    kind: Literal["withdraw_exit"] = "withdraw_exit"


type LegitimacyAction = (
    FoundGroup | JoinGroup | LeaveGroup | ExpandBusiness | DeclareExit | WithdrawExit
)
type Outcome = tuple[CoreState, tuple[LedgerEntry, ...], tuple[LogItem, ...]]
type Handler = Callable[[CoreState, LegitimacyAction, GameData, LedgerBalances], Outcome]


def _front(state: CoreState, front_id: int) -> Front:
    front = state.sub(Books).front(front_id)
    if front is None:
        raise FrontNotFoundError(f"no front {front_id}")
    return front


def _group(state: CoreState) -> Legitimacy:
    group = state.sub(Legitimacy)
    if not group.founded:
        raise LegitimacyRuleError("found the lawful group first")
    return group


def _business(state: CoreState, front_id: int) -> Business:
    business = _group(state).business(front_id)
    if business is None:
        raise LegitimacyRuleError("that front is not in the group")
    return business


def _item(state: CoreState, template: str, front: Front, **params: object) -> LogItem:
    return log_item(state.turn, template, "front", front.id, front=front.id, **params)  # type: ignore[arg-type]


def found_group(
    state: CoreState, action: FoundGroup, data: GameData, balances: LedgerBalances
) -> Outcome:
    group = state.sub(Legitimacy)
    if group.founded:
        raise LegitimacyRuleError("the group is already founded")
    if not any(state.turn >= f.frozen_until for f in state.sub(Books).fronts):
        raise LegitimacyRuleError("a group needs a front that is not frozen")
    item = log_item(state.turn, "group_founded", "legitimacy", PLAYER_ORG_ID)
    return state.with_sub(replace(group, founded_turn=state.turn)), (), (item,)


def join_group(
    state: CoreState, action: JoinGroup, data: GameData, balances: LedgerBalances
) -> Outcome:
    group = _group(state)
    front = _front(state, action.front_id)
    if group.business(front.id) is not None:
        raise LegitimacyRuleError("that front is already in the group")
    if state.turn < front.frozen_until:
        raise LegitimacyRuleError("a frozen front cannot join the group")
    books = state.sub(Books).put_front(replace(front, planned_cents=0))
    state = state.with_sub(books).with_sub(group.put(Business(front.id, state.turn)))
    name = front_type(data, front.type).name
    return refreshed(state, data), (), (_item(state, "group_joined", front, business=name),)


def leave_group(
    state: CoreState, action: LeaveGroup, data: GameData, balances: LedgerBalances
) -> Outcome:
    business = _business(state, action.front_id)
    front = _front(state, action.front_id)
    entries: tuple[LedgerEntry, ...] = ()
    if business.built_cents > 0:
        dims = ((FRONT_DIM, str(front.id)),)
        cents = business.built_cents
        entries = (entry(state.turn, "Business sold down", CLEAN_CASH, ASSETS, cents, CLEAN, dims),)
    state = state.with_sub(state.sub(Legitimacy).drop(front.id))
    name = front_type(data, front.type).name
    return refreshed(state, data), entries, (_item(state, "group_left", front, business=name),)


def expand_business(
    state: CoreState, action: ExpandBusiness, data: GameData, balances: LedgerBalances
) -> Outcome:
    bal = data.balance.legitimacy
    business = _business(state, action.front_id)
    front = _front(state, action.front_id)
    ftype = front_type(data, front.type)
    if business.building(state.turn) is not None:
        raise LegitimacyRuleError("that business is still building its last level")
    if 1 + len(business.levels) >= bal.max_level:
        raise LegitimacyRuleError("that business is at its highest level")
    if state.turn < front.frozen_until:
        raise LegitimacyRuleError("a frozen business cannot expand")
    if account_balance(balances, PLAYER_ORG_ID, CLEAN_CASH) < ftype.price_cents:
        raise LegitimacyRuleError("an expansion is paid from clean cash, and there is too little")
    dims = ((FRONT_DIM, str(front.id)),)
    paid = entry(
        state.turn, "Business expanded", ASSETS, CLEAN_CASH, ftype.price_cents, CLEAN, dims
    )
    level = BuiltLevel(state.turn + bal.build_months, ftype.price_cents)
    grown = replace(business, levels=(*business.levels, level))
    state = state.with_sub(state.sub(Legitimacy).put(grown))
    item = _item(
        state, "business_expanding", front, business=ftype.name, level=1 + len(grown.levels)
    )
    return refreshed(state, data), (paid,), (item,)


CONDITION_TEXT: Final[dict[str, str]] = {
    "wealth": "clean wealth held in lawful businesses",
    "clean_years": "the years those businesses have run clean",
    "heat": "organisation heat in the low band",
    "case": "no open case on the leader",
}


def declare_exit(
    state: CoreState, action: DeclareExit, data: GameData, balances: LedgerBalances
) -> Outcome:
    group = _group(state)
    if group.in_review:
        raise LegitimacyRuleError("the exit is already under review")
    if state.turn < group.wait_until:
        raise LegitimacyRuleError("too soon after the last review to declare again")
    missing = broken(state, data)
    if missing:
        names = ", ".join(CONDITION_TEXT[k] for k in missing)
        raise LegitimacyRuleError(f"not yet met: {names}")
    group = replace(group, review_turn=state.turn, review_leader=player_person(state))
    item = log_item(state.turn, "exit_declared", "legitimacy", PLAYER_ORG_ID)
    return refreshed(state.with_sub(group), data), (), (item,)


def withdraw_exit(
    state: CoreState, action: WithdrawExit, data: GameData, balances: LedgerBalances
) -> Outcome:
    group = _group(state)
    if not group.in_review:
        raise LegitimacyRuleError("no exit is under review")
    item = log_item(state.turn, "exit_withdrawn", "legitimacy", PLAYER_ORG_ID)
    done = state.with_sub(group.end_review(state.turn, "withdrawn"))
    return refreshed(done, data), (), (item,)


# --- the registry --------------------------------------------------------------------------------

_KINDS: Final[tuple[tuple[str, type[LegitimacyAction], Callable[..., Outcome]], ...]] = (
    ("found_group", FoundGroup, found_group),
    ("join_group", JoinGroup, join_group),
    ("leave_group", LeaveGroup, leave_group),
    ("expand_business", ExpandBusiness, expand_business),
    ("declare_exit", DeclareExit, declare_exit),
    ("withdraw_exit", WithdrawExit, withdraw_exit),
)


def _registry() -> ActionRegistry[Handler]:
    reg: ActionRegistry[Handler] = ActionRegistry()
    for kind, cls, fn in _KINDS:
        reg.register({kind: cls}, fn)
    return reg


REGISTRY: Final = _registry()
LEGITIMACY_ACTION_TYPES: Final = tuple(cls for _, cls, _ in _KINDS)


def apply_action(
    state: CoreState, action: LegitimacyAction, data: GameData, balances: LedgerBalances
) -> Outcome:
    """Apply one action at once, or raise a `SimError` and change nothing."""
    return REGISTRY.handler(action)(state, action, data, balances)

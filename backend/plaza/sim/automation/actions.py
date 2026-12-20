"""The Automation screen's actions (PL-M17; ADR PL-0017 sections 2, 3 and 9; TST formulas.md
40.1-40.3, PATTERN from TST `backend/tst/sim/automation/actions.py` at `47e366d9`).

Each is an immediate action of the player's, through the dispatcher (`plaza.sim.actions`):

- `SetAreaOwner`: give an area to a member who may own it, at the default limit (2% of dirty
  cash at home) unless a limit is already set; `owner_id` None takes it back ("Manage
  myself"). Taking an area back from a proud owner (ego at or above `take_back_ego`) within
  `take_back_months` of giving it costs them `take_back_morale` once.
- `AutomateAll`: each area nobody owns given to the member whose shown fit for it is best,
  while their energy lasts (else the best fit whatever their energy); an area nobody may own
  is left as it is.
- `SetAreaLimit`, `SetAreaPriority`, `SetAreaOptions`, `SetGuardrail`: the area's settings.
- `AnswerProposal`: approve (optionally with a changed amount), or decline. An approved move is
  made through the dispatcher as the player's own; a move it refuses leaves the proposal
  waiting and raises its error.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Any, Final, Literal

from simcore.kernel.errors import InvalidActionError
from simcore.kernel.ledger import LedgerEntry
from simcore.kernel.log import LogItem, inbox_item
from simcore.org.actions import add_nudge
from simcore.org.models import OrgState
from simcore.state import CoreState

from plaza.sim.automation import owners as own
from plaza.sim.automation.config import AREA_KEYS, AreaDef
from plaza.sim.automation.state import TEMPERS, WAITING, AreaSetting, Automation
from plaza.sim.data_models import GameData
from plaza.sim.errors import AutomationRuleError
from plaza.sim.members import Members
from plaza.sim.state import PLAYER_ORG_ID

MAX_PRIORITY: Final = 9  # tunable-exempt: the screen's priority list, 0 (first) to 9
EGO: Final = "ego"  # the personality attribute a take-back offends


@dataclass(frozen=True, slots=True)
class SetAreaOwner:
    area: str
    owner_id: int | None  # None: Manage myself
    kind: Literal["set_area_owner"] = "set_area_owner"


@dataclass(frozen=True, slots=True)
class AutomateAll:
    kind: Literal["automate_all"] = "automate_all"


@dataclass(frozen=True, slots=True)
class SetAreaLimit:
    area: str
    limit_cents: int
    kind: Literal["set_area_limit"] = "set_area_limit"


@dataclass(frozen=True, slots=True)
class SetAreaPriority:
    area: str
    priority: int
    kind: Literal["set_area_priority"] = "set_area_priority"


@dataclass(frozen=True, slots=True)
class SetAreaOptions:
    area: str
    answer_events: bool
    kind: Literal["set_area_options"] = "set_area_options"


@dataclass(frozen=True, slots=True)
class SetGuardrail:
    area: str
    key: str
    value: int
    kind: Literal["set_guardrail"] = "set_guardrail"


@dataclass(frozen=True, slots=True)
class AnswerProposal:
    proposal_id: int
    approve: bool
    amount_cents: int | None = None  # approve with this amount instead (a move with one)
    kind: Literal["answer_proposal"] = "answer_proposal"


@dataclass(frozen=True, slots=True)
class SetOwnerTemper:
    """PL-M18 (ADR PL-0017 amendment): an owner's temper, steady or cautious."""

    person_id: int
    temper: Literal["steady", "cautious"]
    kind: Literal["set_owner_temper"] = "set_owner_temper"


type AutomationAction = (
    SetAreaOwner
    | AutomateAll
    | SetAreaLimit
    | SetAreaPriority
    | SetAreaOptions
    | SetGuardrail
    | AnswerProposal
    | SetOwnerTemper  # PL-M18
)
AUTOMATION_ACTION_TYPES: Final = (
    SetAreaOwner,
    AutomateAll,
    SetAreaLimit,
    SetAreaPriority,
    SetAreaOptions,
    SetGuardrail,
    AnswerProposal,
    SetOwnerTemper,  # PL-M18
)
AUTOMATION_KINDS: Final = tuple(
    str(t.__dataclass_fields__["kind"].default) for t in AUTOMATION_ACTION_TYPES
)

type Outcome = tuple[CoreState, tuple[LedgerEntry, ...], tuple[LogItem, ...]]
type Dispatch = Callable[[CoreState, Any], Outcome]


def _area(data: GameData, key: str) -> AreaDef:
    if key not in AREA_KEYS:
        raise InvalidActionError(f"no area {key!r}")
    return data.automation.area(key)


def _give(
    state: CoreState, data: GameData, area: AreaDef, person_id: int, dirty_cash: int
) -> CoreState:
    if own.owner_kind(state, data, area, person_id) is None:
        raise AutomationRuleError(
            f"that member cannot own {area.label.lower()}: a seat holder, the second-in-command"
            " or an area lead can"
        )
    auto = state.sub(Automation)
    old = auto.setting(area.key)
    limit = old.limit_cents or own.default_limit(data, dirty_cash)
    if old.owner_id == person_id:
        return state
    setting = replace(old, owner_id=person_id, limit_cents=limit, given_turn=state.turn)
    state = state.with_sub(auto.put_setting(setting))
    return _authority(state, data, area, person_id, enabled=True)


def _authority(
    state: CoreState, data: GameData, area: AreaDef, person_id: int, *, enabled: bool
) -> CoreState:
    """Giving a seat's area to its holder gives the seat its authority, with the area's
    guardrails; taking it back takes it away (the brief: one setting, TST decision 3). Seats
    with nothing to do under authority are left as they are."""
    from plaza.sim.org_actions import SetAuthority, set_authority

    if area.seat is None or own.seat_of(state, person_id) != area.seat:
        return state
    seat = data.seats.seat(area.seat)
    if not seat.has_authority:
        return state
    keys = {g.key for g in area.guardrails if _seat_has(seat, g.key)}
    setting = state.sub(Automation).setting(area.key)
    rails = tuple((k, setting.rail(k, area.rail(k).default)) for k in sorted(keys))
    return set_authority(state, SetAuthority(area.seat, enabled, rails), data)


def _take_back(state: CoreState, data: GameData, area: AreaDef) -> CoreState:
    auto = state.sub(Automation)
    old = auto.setting(area.key)
    if old.owner_id is None:
        return state
    state = state.with_sub(auto.put_setting(replace(old, owner_id=None)))
    state = _authority(state, data, area, old.owner_id, enabled=False)
    bal = data.balance.automation
    person = state.sub(Members).person(old.owner_id)
    if person is None or state.turn - old.given_turn >= bal.take_back_months:
        return state
    if EGO in person.personality and person.personality[EGO] >= bal.take_back_ego:
        org = add_nudge(
            state.sub(OrgState), old.owner_id, state.turn, -bal.take_back_morale, "area taken back"
        )
        state = state.with_sub(org)
    return state


def _seat_has(seat: Any, key: str) -> bool:
    try:
        seat.guardrail(key)
    except KeyError:
        return False
    return True


def set_owner(state: CoreState, action: SetAreaOwner, data: GameData, dirty_cash: int) -> Outcome:
    area = _area(data, action.area)
    if action.owner_id is None:
        state = _take_back(state, data, area)
        item = inbox_item(state.turn, PLAYER_ORG_ID, "automation_taken_back", area=area.label)
        return state, (), (item,)
    state = _give(state, data, area, action.owner_id, dirty_cash)
    item = inbox_item(
        state.turn,
        PLAYER_ORG_ID,
        "automation_given",
        area=area.label,
        name=_name(state, action.owner_id),
        limit_cents=state.sub(Automation).setting(area.key).limit_cents,
    )
    return state, (), (item,)


def _name(state: CoreState, person_id: int) -> str:
    from plaza.sim.council import name_of

    return name_of(state, person_id)


def automate_all(state: CoreState, data: GameData, dirty_cash: int) -> Outcome:
    items: list[LogItem] = []
    energy = data.balance.automation.owner_energy
    for area in data.automation.areas:
        auto = state.sub(Automation)
        if auto.setting(area.key).automated:
            continue
        candidates = own.eligible(state, data, area)
        if not candidates:
            continue

        now = state

        def rank(pid: int, area: AreaDef = area, now: CoreState = now) -> tuple[bool, float, int]:
            spare = energy - own.energy_used(data, now.sub(Automation), pid) >= area.energy
            return (not spare, -own.shown_rank(now, data, area, pid), pid)

        pid = min(candidates, key=rank)
        state = _give(state, data, area, pid, dirty_cash)
        items.append(
            inbox_item(
                state.turn,
                PLAYER_ORG_ID,
                "automation_given",
                area=area.label,
                name=_name(state, pid),
                limit_cents=state.sub(Automation).setting(area.key).limit_cents,
            )
        )
    return state, (), tuple(items)


def _put(state: CoreState, setting: AreaSetting) -> CoreState:
    return state.with_sub(state.sub(Automation).put_setting(setting))


def set_limit(state: CoreState, action: SetAreaLimit, data: GameData) -> Outcome:
    area = _area(data, action.area)
    if action.limit_cents < 0:
        raise InvalidActionError("a limit cannot be negative")
    old = state.sub(Automation).setting(area.key)
    return _put(state, replace(old, limit_cents=action.limit_cents)), (), ()


def set_priority(state: CoreState, action: SetAreaPriority, data: GameData) -> Outcome:
    area = _area(data, action.area)
    if not 0 <= action.priority <= MAX_PRIORITY:
        raise InvalidActionError(f"a priority is 0 to {MAX_PRIORITY}")
    old = state.sub(Automation).setting(area.key)
    return _put(state, replace(old, priority=action.priority)), (), ()


def set_options(state: CoreState, action: SetAreaOptions, data: GameData) -> Outcome:
    area = _area(data, action.area)
    old = state.sub(Automation).setting(area.key)
    return _put(state, replace(old, answer_events=action.answer_events)), (), ()


def set_guardrail(state: CoreState, action: SetGuardrail, data: GameData) -> Outcome:
    area = _area(data, action.area)
    try:
        rail = area.rail(action.key)
    except KeyError as exc:
        raise InvalidActionError(f"{area.label} has no guardrail {action.key!r}") from exc
    if not rail.min <= action.value <= rail.max:
        raise InvalidActionError(f"{rail.label} is {rail.min} to {rail.max}")
    old = state.sub(Automation).setting(area.key)
    rails = dict(old.guardrails)
    if action.value == rail.default:
        rails.pop(action.key, None)
    else:
        rails[action.key] = action.value
    state = _put(state, replace(old, guardrails=tuple(sorted(rails.items()))))
    if old.owner_id is not None and own.seat_acts(state, data, area, old.owner_id):
        state = _authority(state, data, area, old.owner_id, enabled=True)
    return state, (), ()


def set_temper(state: CoreState, action: SetOwnerTemper) -> Outcome:
    """PL-M18: the temper of a member who owns an area (it applies to every area they hold)."""
    auto = state.sub(Automation)
    if action.temper not in TEMPERS:
        raise InvalidActionError(f"a temper is one of {', '.join(TEMPERS)}")
    if not auto.areas_of(action.person_id):
        raise AutomationRuleError("a temper is set for a member who owns an area")
    return state.with_sub(auto.with_temper(action.person_id, action.temper)), (), ()


def answer_proposal(state: CoreState, action: AnswerProposal, dispatch: Dispatch) -> Outcome:
    from plaza.sim.automation.moves import rebuild  # it imports the dispatcher
    from plaza.sim.automation.run import year_of

    auto = state.sub(Automation)
    p = auto.proposal(action.proposal_id)
    if p is None or p.status != WAITING:
        raise InvalidActionError(f"no waiting proposal {action.proposal_id}")
    rec = auto.record(p.owner_id, p.area, year_of(state.turn))
    if not action.approve:
        auto = auto.put_proposal(replace(p, status="declined", answered_turn=state.turn))
        auto = auto.put_record(replace(rec, declined=rec.declined + 1))
        return state.with_sub(auto), (), ()
    params = p.params
    if action.amount_cents is not None:
        if not any(k == "amount_cents" for k, _ in params):
            raise InvalidActionError("that proposal has no amount to change")
        if action.amount_cents <= 0:
            raise InvalidActionError("an amount must be positive")
        params = tuple((k, action.amount_cents if k == "amount_cents" else v) for k, v in params)
    state, entries, items = dispatch(state, rebuild(p.action_kind, params))
    auto = state.sub(Automation)
    auto = auto.put_proposal(replace(p, status="approved", answered_turn=state.turn))
    auto = auto.put_record(replace(rec, approved=rec.approved + 1))
    return state.with_sub(auto), entries, items


def apply_action(
    state: CoreState,
    action: AutomationAction,
    data: GameData,
    dirty_cash: int,
    dispatch: Dispatch,
) -> Outcome:
    """Apply one Automation screen action at once, or raise a `SimError` and change nothing."""
    match action:
        case SetAreaOwner():
            return set_owner(state, action, data, dirty_cash)
        case AutomateAll():
            return automate_all(state, data, dirty_cash)
        case SetAreaLimit():
            return set_limit(state, action, data)
        case SetAreaPriority():
            return set_priority(state, action, data)
        case SetAreaOptions():
            return set_options(state, action, data)
        case SetGuardrail():
            return set_guardrail(state, action, data)
        case AnswerProposal():
            return answer_proposal(state, action, dispatch)
        case SetOwnerTemper():
            return set_temper(state, action)

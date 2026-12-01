"""The player's actions on the organisation's structure and seats (PL-M2 sub-task 5; TST
ADR-0014: immediate actions).

Each action is a frozen dataclass with a `kind`, applied at once by `apply_action` through
sim-core's `ActionRegistry`. Every rule an action could break raises a `SimError` and
changes nothing. Nothing here draws.

Reorganisations record sim-core morale nudges (TST 13.7) at the state's turn; morale applies
them from PL-M1b, and until then the org's month clears them unapplied (Reece's decision 6).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Final, Literal

from simcore.actions import ActionRegistry
from simcore.kernel.errors import InvalidActionError, OrgRuleError, UnknownSeatError
from simcore.org.actions import (
    add_nudge,
    change_leader,
    clean_name,
    close,
    dissolved_org,
    find_active_unit,
    find_live_plan,
    leader_rules,
    members_of,
    new_plan,
    new_unit,
    place_member,
    put_unit,
)
from simcore.org.models import HiringPlan, OrgState, OrgUnit
from simcore.org.seat_models import LeadershipState, SeatAuthority, put_authority, put_holder
from simcore.org.seats import merged_guardrails
from simcore.state import CoreState

from plaza.sim.data_models import GameData
from plaza.sim.delegation import may_own_plan
from plaza.sim.errors import PersonNotFoundError
from plaza.sim.members import Members
from plaza.sim.org_data import PlazaSeat
from plaza.sim.recruitment import recruit_rank_mix
from plaza.sim.state import PLAYER_ORG_ID, CellLevels
from plaza.sim.structure import cells_unlocked, root_leader, staff

ROOT: Final = "root"


@dataclass(frozen=True, slots=True)
class CreateUnit:
    unit_kind: str  # crew, cell or region (org.yaml)
    name: str
    parent_id: int | None = None  # None: directly under the leader
    zone: str | None = None  # a region's zone (plazas.yaml)
    kind: Literal["create_unit"] = "create_unit"


@dataclass(frozen=True, slots=True)
class RenameUnit:
    unit_id: int
    name: str
    kind: Literal["rename_unit"] = "rename_unit"


@dataclass(frozen=True, slots=True)
class DissolveUnit:
    unit_id: int
    kind: Literal["dissolve_unit"] = "dissolve_unit"


@dataclass(frozen=True, slots=True)
class SetUnitLeader:
    unit_id: int
    person_id: int | None  # None: remove the leader
    kind: Literal["set_unit_leader"] = "set_unit_leader"


@dataclass(frozen=True, slots=True)
class MoveMember:
    person_id: int
    unit_id: int | None  # None: directly under the leader
    kind: Literal["move_member"] = "move_member"


@dataclass(frozen=True, slots=True)
class SetCompartment:
    unit_id: int
    level: str  # open, standard or tight
    kind: Literal["set_compartment"] = "set_compartment"


@dataclass(frozen=True, slots=True)
class AppointSeat:
    seat: str
    person_id: int
    kind: Literal["appoint_seat"] = "appoint_seat"


@dataclass(frozen=True, slots=True)
class VacateSeat:
    seat: str
    kind: Literal["vacate_seat"] = "vacate_seat"


@dataclass(frozen=True, slots=True)
class SetAuthority:
    seat: str
    enabled: bool
    guardrails: tuple[tuple[str, int], ...] = ()  # (key, value); keys left out keep theirs
    kind: Literal["set_authority"] = "set_authority"


@dataclass(frozen=True, slots=True)
class OpenPlan:
    """A recruitment plan worked by a delegate (sub-task 9): a crew or cell leader, or the
    second-in-command."""

    owner_id: int
    role: str
    target: int
    channel: str = "vouched"
    ratio_bp: int = 10_000  # tunable-exempt: offers at the ask
    unit_id: int | None = None  # where hires join; None: the owner's unit
    focus: Literal["current", "potential"] = "current"
    kind: Literal["open_plan"] = "open_plan"


@dataclass(frozen=True, slots=True)
class ClosePlan:
    plan_id: int
    kind: Literal["close_plan"] = "close_plan"


type OrgAction = (
    CreateUnit
    | RenameUnit
    | DissolveUnit
    | SetUnitLeader
    | MoveMember
    | SetCompartment
    | AppointSeat
    | VacateSeat
    | SetAuthority
    | OpenPlan
    | ClosePlan
)
type Handler = Callable[[CoreState, OrgAction, GameData], CoreState]


# --- shared rules ------------------------------------------------------------------------


def _org(state: CoreState) -> OrgState:
    return state.sub(OrgState)


def _nudge(turn: int) -> Callable[[OrgState, int, float, str], OrgState]:
    def nudge(org: OrgState, pid: int, points: float, reason: str) -> OrgState:
        return add_nudge(org, pid, turn, points, reason)

    return nudge


def _on_books(state: CoreState) -> Callable[[int], bool]:
    active = set(staff(state))
    return lambda pid: pid in active


def _member(state: CoreState, person_id: int) -> str:
    """The rank of an active member who is not the leader."""
    if person_id not in staff(state):
        raise PersonNotFoundError(f"no member {person_id}")
    if person_id == root_leader(state):
        raise OrgRuleError("the leader runs the organisation from the top")
    person = state.sub(Members).person(person_id)
    assert person is not None
    return person.level


def _at_least(data: GameData, rank: str, minimum: str) -> bool:
    roles = data.roles
    return roles.rank_index(rank) >= roles.rank_index(minimum)


def _rank_label(data: GameData, rank: str) -> str:
    return next(r.label for r in data.roles.ranks if r.key == rank)


def _unit(state: CoreState, unit_id: int) -> OrgUnit:
    return find_active_unit(_org(state), PLAYER_ORG_ID, unit_id)


def _parent_word(state: CoreState, parent_id: int | None) -> str:
    return ROOT if parent_id is None else _unit(state, parent_id).kind


def _seat(data: GameData, key: str) -> PlazaSeat:
    try:
        return data.seats.seat(key)
    except KeyError:
        raise UnknownSeatError(f"no seat {key!r}") from None


# --- units ---------------------------------------------------------------------------------


def create_unit(state: CoreState, action: CreateUnit, data: GameData) -> CoreState:
    try:
        kind = data.org.kind(action.unit_kind)
    except KeyError:
        raise OrgRuleError(f"no unit kind {action.unit_kind!r}") from None
    if kind.unlock == "cells" and not cells_unlocked(state, data):
        n = data.balance.org.cells_unlock_members
        raise OrgRuleError(f"{kind.label.lower()}s open at {n} members")
    if _parent_word(state, action.parent_id) not in kind.parents:
        raise OrgRuleError(f"a {kind.label.lower()} cannot sit there")
    org = _org(state)
    area: str | None = None
    if kind.zone:
        zones = {z.id for z in data.plazas.zones}
        if action.zone not in zones:
            raise OrgRuleError(f"a {kind.label.lower()} needs one of the map's zones")
        if any(
            u.kind == kind.key and u.area == action.zone for u in org.entity_units(PLAYER_ORG_ID)
        ):
            raise OrgRuleError(f"there is already a {kind.label.lower()} for that zone")
        area = action.zone
    elif action.zone is not None:
        raise OrgRuleError(f"a {kind.label.lower()} covers no zone")
    unit = OrgUnit(
        id=org.next_unit_id,
        entity_id=PLAYER_ORG_ID,
        kind=kind.key,
        name=clean_name(org, PLAYER_ORG_ID, action.name),
        parent_id=action.parent_id,
        leader_id=None,
        created_turn=state.turn,
        area=area,
    )
    state = state.with_sub(new_unit(org, unit))
    if kind.compartmented:
        state = state.with_sub(state.sub(CellLevels).put(unit.id, data.org.default_level))
    return state


def rename_unit(state: CoreState, action: RenameUnit, data: GameData) -> CoreState:
    del data
    unit = _unit(state, action.unit_id)
    org = _org(state)
    name = clean_name(org, PLAYER_ORG_ID, action.name, keep=unit.id)
    return state.with_sub(put_unit(org, replace(unit, name=name)))


def dissolve_unit(state: CoreState, action: DissolveUnit, data: GameData) -> CoreState:
    unit = _unit(state, action.unit_id)
    org = _org(state)
    parent_word = _parent_word(state, unit.parent_id)
    for child in org.entity_units(PLAYER_ORG_ID):
        if child.parent_id == unit.id and parent_word not in data.org.kind(child.kind).parents:
            raise OrgRuleError(f"{child.name} cannot move up a level: move or dissolve it first")
    members = members_of(org, unit.id, _on_books(state))
    org = dissolved_org(org, unit, state.turn, members, data.balance.org.reorg, _nudge(state.turn))
    return state.with_sub(org).with_sub(state.sub(CellLevels).put(unit.id, None))


def set_unit_leader(state: CoreState, action: SetUnitLeader, data: GameData) -> CoreState:
    unit = _unit(state, action.unit_id)
    org = _org(state)
    if action.person_id is not None:
        rank = _member(state, action.person_id)
        kind = data.org.kind(unit.kind)
        if not _at_least(data, rank, kind.leader_min_rank):
            raise OrgRuleError(
                f"a {kind.label.lower()} is led by a "
                f"{_rank_label(data, kind.leader_min_rank).lower()} or above"
            )
    leader_rules(org, unit, action.person_id)
    members = members_of(org, unit.id, _on_books(state))
    org = change_leader(
        org, unit, action.person_id, members, data.balance.org.reorg, _nudge(state.turn)
    )
    return state.with_sub(org)


def move_member(state: CoreState, action: MoveMember, data: GameData) -> CoreState:
    _member(state, action.person_id)
    org = _org(state)
    if action.unit_id is not None:
        _unit(state, action.unit_id)
    placed = org.unit_of(action.person_id)
    unit = None if placed is None else org.unit(placed)
    current = placed if unit is not None and unit.status == "active" else None
    if current == action.unit_id:
        raise OrgRuleError("they are already there")
    if org.led_unit(action.person_id) is not None:
        raise OrgRuleError("they lead their unit: remove them as its leader first")
    org = place_member(org, action.person_id, action.unit_id)
    org = add_nudge(org, action.person_id, state.turn, data.balance.org.reorg.move, "moved")
    return state.with_sub(org)


def set_compartment(state: CoreState, action: SetCompartment, data: GameData) -> CoreState:
    unit = _unit(state, action.unit_id)
    if not data.org.kind(unit.kind).compartmented:
        raise OrgRuleError(f"a {unit.kind} has no compartment level")
    if action.level not in data.org.level_keys():
        raise InvalidActionError(f"no compartment level {action.level!r}")
    levels = state.sub(CellLevels)
    if levels.of(unit.id, data.org.default_level) == action.level:
        raise OrgRuleError(f"{unit.name} is already {action.level}")
    return state.with_sub(levels.put(unit.id, action.level))


# --- seats ---------------------------------------------------------------------------------


def appoint_seat(state: CoreState, action: AppointSeat, data: GameData) -> CoreState:
    seat = _seat(data, action.seat)
    rank = _member(state, action.person_id)
    if not _at_least(data, rank, seat.min_rank):
        raise OrgRuleError(f"the {seat.label.lower()} must be a {seat.min_rank} or above")
    ls = state.sub(LeadershipState)
    current = ls.holder(PLAYER_ORG_ID, seat.key)
    if current is not None and current.person_id == action.person_id:
        raise OrgRuleError(f"they already hold the {seat.label.lower()} seat")
    if ls.seats_of(action.person_id):
        raise OrgRuleError("a member holds at most one seat")
    return state.with_sub(put_holder(ls, PLAYER_ORG_ID, seat.key, 0, action.person_id, state.turn))


def vacate_seat(state: CoreState, action: VacateSeat, data: GameData) -> CoreState:
    seat = _seat(data, action.seat)
    ls = state.sub(LeadershipState)
    if ls.holder(PLAYER_ORG_ID, seat.key) is None:
        raise OrgRuleError(f"the {seat.label.lower()} seat is already vacant")
    return state.with_sub(put_holder(ls, PLAYER_ORG_ID, seat.key, 0, None, state.turn))


def set_authority(state: CoreState, action: SetAuthority, data: GameData) -> CoreState:
    seat = _seat(data, action.seat)
    if not seat.has_authority:
        later = f" until {seat.milestone}" if seat.milestone else ""
        raise InvalidActionError(f"the {seat.label.lower()} has no authority to give{later}")
    ls = state.sub(LeadershipState)
    current = ls.authority(PLAYER_ORG_ID, seat.key)
    rails = merged_guardrails(
        seat, None if current is None else current.guardrails, action.guardrails
    )
    grant = SeatAuthority(PLAYER_ORG_ID, seat.key, 0, action.enabled, rails)
    return state.with_sub(put_authority(ls, grant))


# --- recruitment plans (sub-task 9) ---------------------------------------------------------


def open_plan(state: CoreState, action: OpenPlan, data: GameData) -> CoreState:
    _member(state, action.owner_id)
    if not may_own_plan(state, action.owner_id):
        raise OrgRuleError("a plan is run by a crew or cell leader or the second-in-command")
    if not recruit_rank_mix(data, action.role):
        raise OrgRuleError(f"a {action.role!r} is promoted, not recruited")
    channel = data.balance.channels.get(action.channel)
    if channel is None:
        raise InvalidActionError(f"no channel {action.channel!r}")
    owner = state.sub(Members).person(action.owner_id)
    assert owner is not None
    if channel.role is not None and owner.role != channel.role:
        raise OrgRuleError(f"only a {channel.role} can work that channel")
    org_bal = data.balance.org
    if not 1 <= action.target <= org_bal.plan_target_max:
        raise InvalidActionError(f"a plan asks for 1 to {org_bal.plan_target_max} recruits")
    lo, hi = org_bal.plan_ratio_bp
    if not lo <= action.ratio_bp <= hi:
        raise InvalidActionError(f"a plan offers {lo // 100}% to {hi // 100}% of the ask")
    org = _org(state)
    unit_id = action.unit_id
    if unit_id is None:
        led = org.led_unit(action.owner_id)
        unit_id = None if led is None else led.id
    else:
        _unit(state, unit_id)
    plan = HiringPlan(
        id=org.next_plan_id,
        entity_id=PLAYER_ORG_ID,
        owner_id=action.owner_id,
        unit_id=unit_id,
        role=action.role,
        target=action.target,
        channel=action.channel,
        ratio_bp=action.ratio_bp,
        created_turn=state.turn,
        focus=action.focus,
    )
    return state.with_sub(new_plan(org, plan))


def close_plan(state: CoreState, action: ClosePlan, data: GameData) -> CoreState:
    del data
    org = _org(state)
    plan = find_live_plan(org, PLAYER_ORG_ID, action.plan_id)
    return state.with_sub(close(org, plan, state.turn))


# --- the registry --------------------------------------------------------------------------

_KINDS: Final[tuple[tuple[str, type[OrgAction], Callable[..., CoreState]], ...]] = (
    ("create_unit", CreateUnit, create_unit),
    ("rename_unit", RenameUnit, rename_unit),
    ("dissolve_unit", DissolveUnit, dissolve_unit),
    ("set_unit_leader", SetUnitLeader, set_unit_leader),
    ("move_member", MoveMember, move_member),
    ("set_compartment", SetCompartment, set_compartment),
    ("appoint_seat", AppointSeat, appoint_seat),
    ("vacate_seat", VacateSeat, vacate_seat),
    ("set_authority", SetAuthority, set_authority),
    ("open_plan", OpenPlan, open_plan),
    ("close_plan", ClosePlan, close_plan),
)


def _registry() -> ActionRegistry[Handler]:
    reg: ActionRegistry[Handler] = ActionRegistry()
    for kind, cls, fn in _KINDS:
        reg.register({kind: cls}, fn)
    return reg


REGISTRY: Final = _registry()
ORG_ACTION_TYPES: Final = (
    CreateUnit,
    RenameUnit,
    DissolveUnit,
    SetUnitLeader,
    MoveMember,
    SetCompartment,
    AppointSeat,
    VacateSeat,
    SetAuthority,
    OpenPlan,
    ClosePlan,
)


def apply_action(state: CoreState, action: OrgAction, data: GameData) -> CoreState:
    """Apply one action at once, or raise a `SimError` and change nothing."""
    return REGISTRY.handler(action)(state, action, data)

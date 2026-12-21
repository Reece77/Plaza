"""The leader's and the family's actions (PL-M18 sub-tasks 5-12; ADR PL-0021). Each is a frozen
dataclass with a `kind`, applied at once through sim-core's `ActionRegistry`, logged in
PL-M1b's action log and posted through `POST /actions`. A rule an action would break raises
`LeaderRuleError` and changes nothing. Nothing here draws.

- `set_lifestyle`, `set_protection`: the monthly levels paid from the leader's account;
  raising protection while warned answers the warning for the month.
- `set_family_time`: energy points a month for the family (needs a partner); the change applies
  to this month's energy at once.
- `bring_in_heir`: an adult heir joins the organisation (`leader.energy.bring_in`).
- `rest`, `push_on`: the answers to a burnout (TST M24 decision 5): rest a month (no energy
  left this month, and the month's rest relief), or push on (stress up, Reckless up). Handing
  more to owners needs no action.
- `go_to_ground`: the answer to a warning: energy, and the leader's own work counts for less
  for `leader.risk.ground_months`.
- `continue_dynasty`: the campaign runs to December 2065, chosen before the end or at it;
  `end_campaign`: the player ends it at the end.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Final, Literal

from simcore.actions import ActionRegistry
from simcore.kernel.ledger import LedgerEntry
from simcore.kernel.log import LogItem
from simcore.people.formulas import clamp_strain
from simcore.state import CoreState

from plaza.sim.council import log_item
from plaza.sim.data_models import GameData
from plaza.sim.errors import LeaderRuleError
from plaza.sim.family.heirs import bring_in
from plaza.sim.family.state import Family
from plaza.sim.leader.config import LIFESTYLES, PROTECTIONS
from plaza.sim.leader.month import ensure_leader
from plaza.sim.leader.persona import add_points
from plaza.sim.leader.state import STANDARD, Leader, LeaderLife
from plaza.sim.members import Members
from plaza.sim.state import ACTIVE, CAMPAIGN_COMPLETE, SaveInfo
from plaza.sim.structure import player_person

type Outcome = tuple[CoreState, tuple[LedgerEntry, ...], tuple[LogItem, ...]]


@dataclass(frozen=True, slots=True)
class SetLifestyle:
    level: Literal["modest", "comfortable", "lavish"]
    kind: Literal["set_lifestyle"] = "set_lifestyle"


@dataclass(frozen=True, slots=True)
class SetProtection:
    level: Literal["none", "some", "full"]
    kind: Literal["set_protection"] = "set_protection"


@dataclass(frozen=True, slots=True)
class SetFamilyTime:
    points: int
    kind: Literal["set_family_time"] = "set_family_time"


@dataclass(frozen=True, slots=True)
class BringInHeir:
    heir_index: int
    kind: Literal["bring_in_heir"] = "bring_in_heir"


@dataclass(frozen=True, slots=True)
class Rest:
    kind: Literal["rest"] = "rest"


@dataclass(frozen=True, slots=True)
class PushOn:
    kind: Literal["push_on"] = "push_on"


@dataclass(frozen=True, slots=True)
class GoToGround:
    kind: Literal["go_to_ground"] = "go_to_ground"


@dataclass(frozen=True, slots=True)
class ContinueDynasty:
    kind: Literal["continue_dynasty"] = "continue_dynasty"


@dataclass(frozen=True, slots=True)
class EndCampaign:
    kind: Literal["end_campaign"] = "end_campaign"


type LeaderAction = (
    SetLifestyle
    | SetProtection
    | SetFamilyTime
    | BringInHeir
    | Rest
    | PushOn
    | GoToGround
    | ContinueDynasty
    | EndCampaign
)


def life_now(state: CoreState, data: GameData) -> tuple[CoreState, LeaderLife]:
    state = ensure_leader(state, data)
    life = state.sub(Leader).life(player_person(state))
    if life is None:  # pragma: no cover - ensure_leader made it
        raise LeaderRuleError("the leader has no record")
    return state, life


def put_life(state: CoreState, life: LeaderLife) -> CoreState:
    return state.with_sub(state.sub(Leader).put_life(life))


def spend(life: LeaderLife, points: int, what: str) -> LeaderLife:
    """`points` of this month's energy, or a refusal naming what is needed."""
    if points > life.energy_left:
        raise LeaderRuleError(
            f"{what} needs {points} energy; the leader has {life.energy_left} left this month"
        )
    return replace(life, energy_left=life.energy_left - points)


def _burnt_out(state: CoreState) -> bool:
    person = state.sub(Members).person(player_person(state))
    return person is not None and person.burnt_out


def set_lifestyle(state: CoreState, action: SetLifestyle, data: GameData) -> Outcome:
    if action.level not in LIFESTYLES:
        raise LeaderRuleError(f"unknown lifestyle {action.level!r}")
    state, life = life_now(state, data)
    return put_life(state, replace(life, lifestyle=action.level)), (), ()


def set_protection(state: CoreState, action: SetProtection, data: GameData) -> Outcome:
    if action.level not in PROTECTIONS:
        raise LeaderRuleError(f"unknown protection {action.level!r}")
    state, life = life_now(state, data)
    raised = PROTECTIONS.index(action.level) > PROTECTIONS.index(life.protection)
    if raised and life.warning_months:
        life = replace(life, answered_turn=state.turn)
    return put_life(state, replace(life, protection=action.level)), (), ()


def set_family_time(state: CoreState, action: SetFamilyTime, data: GameData) -> Outcome:
    eb = data.balance.leader.energy
    if not 0 <= action.points <= eb.family_time_max:
        raise LeaderRuleError(f"family time runs 0 to {eb.family_time_max}")
    fam = state.sub(Family)
    if not fam.active or fam.partner() is None:
        raise LeaderRuleError("family time needs a partner")
    state, life = life_now(state, data)
    more = action.points - life.family_time
    if more > 0:
        life = spend(life, more, "More family time")
    else:
        life = replace(life, energy_left=life.energy_left - more)
    return put_life(state, replace(life, family_time=action.points)), (), ()


def bring_in_heir(state: CoreState, action: BringInHeir, data: GameData) -> Outcome:
    state, life = life_now(state, data)
    life = spend(life, data.balance.leader.energy.bring_in, "Bringing an heir in")
    changed, items = bring_in(put_life(state, life), data, action.heir_index)
    return changed, (), items


def rest(state: CoreState, action: Rest, data: GameData) -> Outcome:
    state, life = life_now(state, data)
    if not _burnt_out(state) or life.burnout_answered:
        raise LeaderRuleError("a month's rest answers a burnout")
    life = replace(life, energy_left=0, rest_turn=state.turn, burnout_answered=True)
    return put_life(state, life), (), ()


def push_on(state: CoreState, action: PushOn, data: GameData) -> Outcome:
    state, life = life_now(state, data)
    if not _burnt_out(state) or life.burnout_answered:
        raise LeaderRuleError("pushing on answers a burnout")
    pid = player_person(state)
    members = state.sub(Members)
    people = tuple(
        replace(p, strain=clamp_strain(p.strain + data.balance.leader.stress.push_on))
        if p.id == pid
        else p
        for p in members.people
    )
    state = state.with_sub(replace(members, people=people))
    sdef = data.leader.source("push_on")
    if sdef is not None:
        life = add_points(data, life, state.turn, "push_on", sdef.points)
    return put_life(state, replace(life, burnout_answered=True)), (), ()


def go_to_ground(state: CoreState, action: GoToGround, data: GameData) -> Outcome:
    state, life = life_now(state, data)
    if not life.warning_months:
        raise LeaderRuleError("going to ground answers a warning")
    rb = data.balance.leader.risk
    life = spend(life, data.balance.leader.energy.ground, "Going to ground")
    life = replace(life, ground_until=state.turn + rb.ground_months, answered_turn=state.turn)
    return put_life(state, life), (), ()


def continue_dynasty(state: CoreState, action: ContinueDynasty, data: GameData) -> Outcome:
    """The campaign runs to the dynasty's end: before the end (the length only) or at it (the
    save plays on from January 2036)."""
    leader = state.sub(Leader)
    info = state.sub(SaveInfo)
    if leader.length != STANDARD or leader.declined:
        raise LeaderRuleError("the campaign is already a dynasty, or was ended")
    status = state.meta.status
    if status not in (ACTIVE, CAMPAIGN_COMPLETE):
        raise LeaderRuleError("the game is over")
    turns = data.balance.dynasty.campaign_turns
    state = state.with_sub(replace(leader, length="dynasty"))
    state = state.with_sub(replace(info, campaign_turns=turns, ended_turn=None))
    if status == CAMPAIGN_COMPLETE:
        state = state.with_meta(status=ACTIVE)
    item = log_item(state.turn, "dynasty_chosen", None, None)
    return state, (), (item,)


def end_campaign(state: CoreState, action: EndCampaign, data: GameData) -> Outcome:
    leader = state.sub(Leader)
    if state.meta.status != CAMPAIGN_COMPLETE or leader.declined:
        raise LeaderRuleError("the campaign can be ended only at its end")
    leader = replace(leader, declined=True).close_generation(state.turn, "campaign_end")
    return state.with_sub(leader), (), ()


_KINDS: Final[tuple[tuple[str, type, Callable[..., Outcome]], ...]] = (
    ("set_lifestyle", SetLifestyle, set_lifestyle),
    ("set_protection", SetProtection, set_protection),
    ("set_family_time", SetFamilyTime, set_family_time),
    ("bring_in_heir", BringInHeir, bring_in_heir),
    ("rest", Rest, rest),
    ("push_on", PushOn, push_on),
    ("go_to_ground", GoToGround, go_to_ground),
    ("continue_dynasty", ContinueDynasty, continue_dynasty),
    ("end_campaign", EndCampaign, end_campaign),
)

type Handler = Callable[..., Outcome]


def _registry() -> ActionRegistry[Handler]:
    reg: ActionRegistry[Handler] = ActionRegistry()
    for kind, cls, fn in _KINDS:
        reg.register({kind: cls}, fn)
    return reg


REGISTRY: Final = _registry()
LEADER_ACTION_TYPES: Final = (
    SetLifestyle,
    SetProtection,
    SetFamilyTime,
    BringInHeir,
    Rest,
    PushOn,
    GoToGround,
    ContinueDynasty,
    EndCampaign,
)
# Actions open when the campaign is complete (the choice at its end).
AT_CAMPAIGN_END: Final = (ContinueDynasty, EndCampaign)


def apply_action(state: CoreState, action: LeaderAction, data: GameData) -> Outcome:
    """Apply one action at once, or raise a `SimError` and change nothing."""
    return REGISTRY.handler(action)(state, action, data)

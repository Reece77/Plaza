"""The player's territory actions (PL-M3a brief, sub-task 5; TST ADR-0014: immediate actions).

Each is a frozen dataclass with a `kind`, applied at once through sim-core's `ActionRegistry`,
logged in PL-M1b's action log and posted through `POST /actions`. Every rule an action could
break raises a `SimError` and changes nothing. Nothing here draws.

Assigning a crew or cell to an unaligned plaza next to a held one starts a claim (Reece's
amendment to question 1); taking the last unit off a claim lapses it at once, and the month's
territory phase lapses any claim left with no unit (a dissolved unit, say).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Final, Literal

from simcore.actions import ActionRegistry
from simcore.kernel.errors import InvalidActionError
from simcore.kernel.log import LogItem
from simcore.org.actions import find_active_unit
from simcore.org.models import OrgState
from simcore.state import CoreState

from plaza.sim.books_state import Books
from plaza.sim.data_models import GameData
from plaza.sim.errors import PlazaNotFoundError, TerritoryRuleError
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.supply_state import Supply
from plaza.sim.territory import (
    lapse_if_unworked,
    log_item,
    neighbour_ids,
    new_claim,
    plaza_by_id,
)
from plaza.sim.territory_state import Territory
from plaza.sim.world_data import Plaza


@dataclass(frozen=True, slots=True)
class AssignUnit:
    """A crew or cell works a plaza (None: back to the plaza of the unit above it, or home).
    An unaligned plaza next to a held one is claimed."""

    unit_id: int
    plaza_id: int | None
    kind: Literal["assign_unit"] = "assign_unit"


@dataclass(frozen=True, slots=True)
class ReleasePlaza:
    plaza_id: int
    kind: Literal["release_plaza"] = "release_plaza"


@dataclass(frozen=True, slots=True)
class SetPlazaSpending:
    plaza_id: int
    upkeep_cents: int
    patronage_cents: int
    kind: Literal["set_plaza_spending"] = "set_plaza_spending"


@dataclass(frozen=True, slots=True)
class SetTaxLevel:
    plaza_id: int
    level: str  # light, standard or heavy (balance territory.tax_levels)
    kind: Literal["set_tax_level"] = "set_tax_level"


@dataclass(frozen=True, slots=True)
class SetHomePlaza:
    plaza_id: int
    kind: Literal["set_home_plaza"] = "set_home_plaza"


type TerritoryAction = AssignUnit | ReleasePlaza | SetPlazaSpending | SetTaxLevel | SetHomePlaza
type Outcome = tuple[CoreState, tuple[LogItem, ...]]
type Handler = Callable[[CoreState, TerritoryAction, GameData], Outcome]


def _plaza(data: GameData, plaza_id: int) -> Plaza:
    plaza = plaza_by_id(data, plaza_id)
    if plaza is None:
        raise PlazaNotFoundError(f"no plaza {plaza_id}")
    return plaza


def _zone_of_unit(state: CoreState, unit_id: int, data: GameData) -> str | None:
    """The zone of the region the unit sits in, if any."""
    org = state.sub(OrgState)
    units = {u.id: u for u in org.entity_units(PLAYER_ORG_ID)}
    seen: set[int] = set()
    current: int | None = unit_id
    while current is not None and current in units and current not in seen:
        seen.add(current)
        unit = units[current]
        if data.org.kind(unit.kind).zone:
            return unit.area
        current = unit.parent_id
    return None


def assign_unit(state: CoreState, action: AssignUnit, data: GameData) -> Outcome:
    unit = find_active_unit(state.sub(OrgState), PLAYER_ORG_ID, action.unit_id)
    kind = data.org.kind(unit.kind)
    if kind.zone:
        raise TerritoryRuleError(f"a {kind.label.lower()} covers its zone and works no one plaza")
    terr = state.sub(Territory)
    before = terr.plaza_of_unit(unit.id)
    logs: list[LogItem] = []
    if action.plaza_id is None:
        state = state.with_sub(terr.assign(unit.id, None))
        state, lapsed = lapse_if_unworked(state, data, before)
        return state, lapsed
    plaza = _plaza(data, action.plaza_id)
    zone = _zone_of_unit(state, unit.id, data)
    if zone is not None and plaza.zone != zone:
        raise TerritoryRuleError(
            f"{unit.name} sits in a region and works only that region's plazas"
        )
    if terr.hold(plaza.id) is None:
        held = set(terr.held_ids())
        if not held.intersection(neighbour_ids(data, plaza.id)):
            raise TerritoryRuleError("a claim needs a plaza you hold next to it")
        rival_id, _holds = _rival_on(state, plaza.id)
        if rival_id is not None:  # PL-M7b: a war over a rival's plaza or claim
            state, war_log = _attack(state, data, rival_id, plaza.id, plaza.name)
            logs.append(war_log)
            terr = state.sub(Territory)
        else:  # PL-M10c: a claim meeting a rival's waits for the war (`settle_waiting`)
            terr = terr.put(new_claim(data, plaza.id, state.turn))
            logs.append(log_item(state.turn, "claim_started", plaza, unit=unit.name))
    state = state.with_sub(terr.assign(unit.id, plaza.id))
    state, lapsed = lapse_if_unworked(state, data, before if before != plaza.id else None)
    return state, (*logs, *lapsed)


def _rival_on(state: CoreState, plaza_id: int) -> tuple[int | None, bool]:
    """The rival holding or claiming a plaza, and whether it holds it."""
    from plaza.sim.rivals_state import Rivals

    rivals = state.sub(Rivals)
    holder = rivals.holder_of(plaza_id)
    if holder is not None:
        return holder, True
    return rivals.claimant_of(plaza_id), False


def _attack(
    state: CoreState, data: GameData, rival_id: int, plaza_id: int, name: str
) -> tuple[CoreState, LogItem]:
    """PL-M7b (question 14): a unit sent to a rival's plaza, or a claim that meets a rival's
    claim, opens a war at pressure (or adds the plaza to the player's war on that rival)."""
    from plaza.sim.conflict import may_attack, open_war
    from plaza.sim.rivals_state import Rivals

    rival = state.sub(Rivals).rival(rival_id)
    assert rival is not None
    if not data.balance.conflict.enabled:
        raise TerritoryRuleError(f"{name} is held or claimed by {rival.name}")
    why = may_attack(state, PLAYER_ORG_ID, rival_id)
    if why is not None:
        raise TerritoryRuleError(f"{name} cannot be contested: {WHY_NOT[why]} {rival.name}")
    state, _war, item = open_war(state, data, PLAYER_ORG_ID, rival_id, plaza_id)
    return state, item


def can_attack(state: CoreState, data: GameData, plaza_id: int) -> bool:
    """PL-M7b: whether a unit sent to this plaza would open a war (a rival holds or claims it,
    and conflict allows it); the caller checks that a held plaza is next to it."""
    from plaza.sim.conflict import may_attack

    rival_id, _holds = _rival_on(state, plaza_id)
    if rival_id is None or not data.balance.conflict.enabled:
        return False
    return may_attack(state, PLAYER_ORG_ID, rival_id) is None


WHY_NOT: Final = {
    "allied": "the organisation is allied with",
    "truce": "a truce holds with",
    "defending": "the organisation is already defending against",
}


def release_plaza(state: CoreState, action: ReleasePlaza, data: GameData) -> Outcome:
    plaza = _plaza(data, action.plaza_id)
    terr = state.sub(Territory)
    if terr.hold(plaza.id) is None:
        raise TerritoryRuleError(f"{plaza.name} is not yours to release")
    if plaza.id == terr.home_plaza_id:
        raise TerritoryRuleError("the home plaza cannot be released: move home first")
    if state.sub(Supply).sites_at(plaza.id):  # PL-M3b (Reece's decision 10)
        raise TerritoryRuleError(f"{plaza.name} has a site: close it before releasing the plaza")
    if state.sub(Books).fronts_at(plaza.id):  # PL-M4: as a site
        raise TerritoryRuleError(f"{plaza.name} has a front: sell it before releasing the plaza")
    item = log_item(state.turn, "plaza_released", plaza)
    return state.with_sub(terr.drop(plaza.id)), (item,)


def set_plaza_spending(state: CoreState, action: SetPlazaSpending, data: GameData) -> Outcome:
    plaza = _plaza(data, action.plaza_id)
    terms = data.balance.territory
    terr = state.sub(Territory)
    hold = terr.hold(plaza.id)
    if hold is None:
        raise TerritoryRuleError(f"{plaza.name} is neither held nor claimed")
    if not 0 <= action.upkeep_cents <= terms.max_upkeep_cents:
        raise InvalidActionError(f"upkeep must be 0 to {terms.max_upkeep_cents} cents a month")
    if not 0 <= action.patronage_cents <= terms.max_patronage_cents:
        raise InvalidActionError(
            f"patronage must be 0 to {terms.max_patronage_cents} cents a month"
        )
    new = replace(hold, upkeep_cents=action.upkeep_cents, patronage_cents=action.patronage_cents)
    return state.with_sub(terr.put(new)), ()


def _held(state: CoreState, data: GameData, plaza_id: int) -> tuple[Plaza, Territory]:
    plaza = _plaza(data, plaza_id)
    terr = state.sub(Territory)
    hold = terr.hold(plaza.id)
    if hold is None or hold.claim:
        raise TerritoryRuleError(f"{plaza.name} is not held")
    return plaza, terr


def set_tax_level(state: CoreState, action: SetTaxLevel, data: GameData) -> Outcome:
    plaza, terr = _held(state, data, action.plaza_id)
    if action.level not in data.balance.territory.tax_levels:
        raise InvalidActionError(f"no tax level {action.level!r}")
    hold = terr.hold(plaza.id)
    assert hold is not None
    return state.with_sub(terr.put(replace(hold, tax_level=action.level))), ()


def set_home_plaza(state: CoreState, action: SetHomePlaza, data: GameData) -> Outcome:
    plaza, terr = _held(state, data, action.plaza_id)
    return state.with_sub(replace(terr, home_plaza_id=plaza.id)), ()


# --- the registry --------------------------------------------------------------------------

_KINDS: Final[tuple[tuple[str, type[TerritoryAction], Callable[..., Outcome]], ...]] = (
    ("assign_unit", AssignUnit, assign_unit),
    ("release_plaza", ReleasePlaza, release_plaza),
    ("set_plaza_spending", SetPlazaSpending, set_plaza_spending),
    ("set_tax_level", SetTaxLevel, set_tax_level),
    ("set_home_plaza", SetHomePlaza, set_home_plaza),
)


def _registry() -> ActionRegistry[Handler]:
    reg: ActionRegistry[Handler] = ActionRegistry()
    for kind, cls, fn in _KINDS:
        reg.register({kind: cls}, fn)
    return reg


REGISTRY: Final = _registry()
TERRITORY_ACTION_TYPES: Final = tuple(cls for _, cls, _ in _KINDS)


def apply_action(state: CoreState, action: TerritoryAction, data: GameData) -> Outcome:
    """Apply one action at once, or raise a `SimError` and change nothing."""
    return REGISTRY.handler(action)(state, action, data)

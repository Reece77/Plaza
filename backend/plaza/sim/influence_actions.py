"""The player's reach action (PL-M16 sub-task 3; TST ADR-0014: immediate actions).

`set_reach(plaza_id, institution, level)` sets the level of reach the organisation buys in one
institution type of one plaza, 0-5. Nothing is paid now: the cost posts in the month's
`influence_costs` phase, and the line builds toward its target from there. It is refused,
changing nothing, if the plaza does not qualify (held or claimed, on an open route's path, or
the arrival plaza of an import), if the plaza has no such institution type, if the level is
outside 0-5, or if the line is cooling down after an exposure. Setting 0 stops buying; the
line decays. Draws nothing.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Final, Literal

from simcore.actions import ActionRegistry
from simcore.kernel.ledger import LedgerEntry
from simcore.kernel.log import LogItem
from simcore.state import CoreState

from plaza.sim.data_models import GameData
from plaza.sim.errors import InfluenceRuleError
from plaza.sim.influence import eligible_plazas, institutions_at, plaza_of
from plaza.sim.influence_state import Influence, ReachLine
from plaza.sim.supply import log_item


@dataclass(frozen=True, slots=True)
class SetReach:
    plaza_id: int
    institution: str
    level: int
    kind: Literal["set_reach"] = "set_reach"


type InfluenceAction = SetReach
type Outcome = tuple[CoreState, tuple[LedgerEntry, ...], tuple[LogItem, ...]]
type Handler = Callable[[CoreState, InfluenceAction, GameData], Outcome]


def check_reach(state: CoreState, action: SetReach, data: GameData) -> ReachLine:
    """Every rule, drawing nothing: the line as it would be set."""
    terms = data.balance.influence
    plaza = plaza_of(data, action.plaza_id)
    if plaza is None or action.plaza_id not in eligible_plazas(state, data):
        raise InfluenceRuleError("reach is bought only where the organisation is present")
    inst = data.influence.institution(action.institution)
    if inst is None or action.institution not in institutions_at(data, plaza):
        raise InfluenceRuleError(f"{plaza.name} has no such institution type")
    if not 0 <= action.level <= terms.max_level:
        raise InfluenceRuleError(f"a level of reach lies in 0-{terms.max_level}")
    line = state.sub(Influence).line(plaza.id, inst.key) or ReachLine(plaza.id, inst.key)
    if line.cooling(state.turn):
        raise InfluenceRuleError(f"{inst.label} reach in {plaza.name} is lost for now")
    return replace(line, target=action.level, since_turn=state.turn)


def set_reach(state: CoreState, action: InfluenceAction, data: GameData) -> Outcome:
    line = check_reach(state, action, data)
    before = state.sub(Influence).line(line.plaza_id, line.institution)
    if before is not None and before.target == line.target:
        return state, (), ()
    plaza = plaza_of(data, line.plaza_id)
    inst = data.influence.institution(line.institution)
    assert plaza is not None and inst is not None
    item = log_item(
        state.turn,
        "reach_set",
        "influence",
        plaza.id,
        institution=inst.label,
        plaza=plaza.name,
        level=line.target,
    )
    return state.with_sub(state.sub(Influence).put(line)), (), (item,)


# --- the registry --------------------------------------------------------------------------

_KINDS: Final[tuple[tuple[str, type[InfluenceAction], Handler], ...]] = (
    ("set_reach", SetReach, set_reach),
)


def _registry() -> ActionRegistry[Handler]:
    reg: ActionRegistry[Handler] = ActionRegistry()
    for kind, cls, fn in _KINDS:
        reg.register({kind: cls}, fn)
    return reg


REGISTRY: Final = _registry()
INFLUENCE_ACTION_TYPES: Final = tuple(cls for _, cls, _ in _KINDS)


def apply_action(state: CoreState, action: InfluenceAction, data: GameData) -> Outcome:
    """Apply one action at once, or raise a `SimError` and change nothing."""
    return REGISTRY.handler(action)(state, action, data)

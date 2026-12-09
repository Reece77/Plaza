"""The player's answer to an event (PL-M8 sub-task 11; TST ADR-0014: an immediate action).

`answer_event(event_id, choice)` applies one choice of an open, written event at once through
sim-core's `Resolver.choose`, with Plaza's handlers (`plaza.sim.events_effects`): costs come
out of the dirty cash the dispatcher passes in, and an expel draws on its own stream key as
in the answers phase. It is refused with sim-core's `UnknownEventError` (no such event) or
`EventActionError` (already answered, or no such choice), and nothing changes. A deposed
player may still answer (`council_actions.HOLDER_KINDS`).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Final, Literal

from simcore.actions import ActionRegistry
from simcore.kernel.ledger import LedgerEntry
from simcore.kernel.log import LogItem
from simcore.kernel.rng import RngFactory
from simcore.state import CoreState

from plaza.sim.data_models import GameData
from plaza.sim.events_effects import EventEffects
from plaza.sim.events_month import CONTENT, resolver
from plaza.sim.state import PLAYER_ORG_ID


@dataclass(frozen=True, slots=True)
class AnswerEvent:
    event_id: int
    choice: str  # the choice's key: A, B or C
    kind: Literal["answer_event"] = "answer_event"


type EventsAction = AnswerEvent
type Outcome = tuple[CoreState, tuple[LedgerEntry, ...], tuple[LogItem, ...]]
type Handler = Callable[[CoreState, EventsAction, GameData, RngFactory, int], Outcome]


def answer(
    state: CoreState, action: EventsAction, data: GameData, rng: RngFactory, cash: int
) -> Outcome:
    effects = EventEffects(data, rng, cash)
    return resolver(data, effects).choose(
        state,
        PLAYER_ORG_ID,
        action.event_id,
        action.choice,
        state.turn,
        content=CONTENT.bind(state),
    )


_KINDS: Final[tuple[tuple[str, type[EventsAction], Handler], ...]] = (
    ("answer_event", AnswerEvent, answer),
)


def _registry() -> ActionRegistry[Handler]:
    reg: ActionRegistry[Handler] = ActionRegistry()
    for kind, cls, fn in _KINDS:
        reg.register({kind: cls}, fn)
    return reg


REGISTRY: Final = _registry()
EVENTS_ACTION_TYPES: Final = tuple(cls for _, cls, _ in _KINDS)


def apply_action(
    state: CoreState, action: EventsAction, data: GameData, rng: RngFactory, cash: int
) -> Outcome:
    """Apply one answer at once, or raise a `SimError` and change nothing."""
    return REGISTRY.handler(action)(state, action, data, rng, cash)

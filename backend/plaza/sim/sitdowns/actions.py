"""The leader's sit-down actions (PL-M15; TST ADR-0014: immediate). `open_sitdown` draws once;
the rounds and the close draw nothing. A refusal changes nothing, energy included."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, Literal

from simcore.kernel.log import LogItem
from simcore.kernel.rng import RngFactory
from simcore.state import CoreState

from plaza.sim.data_models import GameData
from plaza.sim.sitdowns.engine import close, open_sitdown, play_round


@dataclass(frozen=True, slots=True)
class OpenSitdown:
    about: str  # truce, supplier, producer, toll or council
    subject_id: int  # a rival, supplier, producer or motion
    member_id: int = 0  # the council member, for a motion
    kind: Literal["open_sitdown"] = "open_sitdown"


@dataclass(frozen=True, slots=True)
class SitdownRound:
    moves: tuple[str, ...]
    fact: int | None = None  # the fact a `reason` names, by index
    ask: int | None = None  # the step asked for, by index
    kind: Literal["sitdown_round"] = "sitdown_round"


@dataclass(frozen=True, slots=True)
class CloseSitdown:
    kind: Literal["close_sitdown"] = "close_sitdown"


type SitdownAction = OpenSitdown | SitdownRound | CloseSitdown

SITDOWN_ACTION_TYPES: Final = (OpenSitdown, SitdownRound, CloseSitdown)
SITDOWN_KINDS: Final = ("open_sitdown", "sitdown_round", "close_sitdown")


def apply_action(
    state: CoreState, action: SitdownAction, data: GameData, rng: RngFactory
) -> tuple[CoreState, tuple[LogItem, ...]]:
    match action:
        case OpenSitdown():
            return open_sitdown(state, data, rng, action.about, action.subject_id, action.member_id)
        case SitdownRound():
            return play_round(state, data, tuple(action.moves), action.fact, action.ask)
        case CloseSitdown():
            return close(state, data)

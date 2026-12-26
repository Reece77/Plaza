"""PL-M15's test helpers: a state with someone to sit down with, and an open sit-down whose
hidden draws are set, so a test chooses the zone and the patience."""

from __future__ import annotations

from dataclasses import replace

from simcore.kernel.log import LogItem
from simcore.state import CoreState

from plaza.sim.actions import apply_action
from plaza.sim.data_models import GameData
from plaza.sim.imports_state import Imports
from plaza.sim.logistics_actions import OpenRouteAction
from plaza.sim.rivals_state import Rivals
from plaza.sim.sitdowns.actions import CloseSitdown, OpenSitdown, SitdownRound
from plaza.sim.sitdowns.state import Sitdown, Sitdowns
from plaza.sim.sitdowns.table import tolling_rivals
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.streams import rng_factory
from plaza.sim.supply import available
from plaza.sim.supply_state import Supply

CASH = 10**9  # tunable-exempt: enough dirty cash for any test
ANY = 0  # a bar every step with a chance above 0 passes
NONE = 9_999  # a bar only certain steps pass


def act(
    state: CoreState, data: GameData, action: object, seed: int = 7
) -> tuple[CoreState, tuple[LogItem, ...]]:
    out = apply_action(state, action, data, rng_factory(seed), 1, CASH, {})  # type: ignore[arg-type]
    assert out.entries == ()  # no money at the table
    return out.state, out.log


def sit(state: CoreState, data: GameData, about: str, subject: int, member: int = 0) -> CoreState:
    return act(state, data, OpenSitdown(about, subject, member))[0]


def talk(
    state: CoreState,
    data: GameData,
    *moves: str,
    ask: int | None = None,
    fact: int | None = None,
) -> CoreState:
    return act(state, data, SitdownRound(moves, fact, ask))[0]


def leave(state: CoreState, data: GameData) -> CoreState:
    return act(state, data, CloseSitdown())[0]


def current(state: CoreState) -> Sitdown:
    s = state.sub(Sitdowns).current
    assert s is not None
    return s


def rig(state: CoreState, **hidden: object) -> CoreState:
    """The open sit-down with its hidden bar, patience or chances set."""
    s = replace(current(state), **hidden)  # type: ignore[arg-type]
    return state.with_sub(replace(state.sub(Sitdowns), current=s))


def first_supplier(state: CoreState) -> int:
    return next(s.id for s in state.sub(Supply).suppliers if available(s, state.turn))


def first_producer(state: CoreState) -> int:
    return state.sub(Imports).producers[0].id


def with_toll(state: CoreState, data: GameData) -> tuple[CoreState, int]:
    """Every catalogue route open that will open, and the first rival whose toll they meet."""
    from simcore.kernel.errors import SimError

    for route in data.catalogue.routes:
        try:
            state = act(state, data, OpenRouteAction(route.id))[0]
        except SimError:
            continue
        found = tolling_rivals(state, data)
        if found:
            return state, found[0]
    raise AssertionError("no route meets a rival's toll")


def relation(state: CoreState, rival_id: int) -> int:
    rival = state.sub(Rivals).rival(rival_id)
    assert rival is not None
    return rival.relation(PLAYER_ORG_ID)

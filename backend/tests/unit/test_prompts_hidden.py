"""PL-M8 sub-task 7: no prompt carries a hidden value (ADR-0023; SC-0008).

For a played game, every hidden field (sim-core's `hidden_field()`: members' hidden traits and
potential and true tags, informant status, rivals' figures, heat and intel, suppliers'
reliability, cases' true odds and feeds, the agency's budget, points and utilities) is re-drawn,
and every event and text prompt the state gives is byte-identical. The player's own heat
records are the one exception: their bands are shown (Heat screen), so a band moved by a
re-drawn figure is a shown value, not a leak; they are left as they are.
"""

from __future__ import annotations

import dataclasses
from pathlib import Path
from typing import Any

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from simcore.events.models import EventsState
from simcore.kernel.hidden import hidden_names
from simcore.people.models import AttrSet
from simcore.state import CoreState

from plaza.events.context import NO_LEDGER, event_prompt, text_prompt
from plaza.loader import load_game_data
from plaza.sim.data_models import GameData
from plaza.sim.events_state import EventNotes, TextNote
from plaza.sim.heat_state import Heat
from plaza.sim.sitdowns.state import Sitdowns
from plaza.sim.state import REGISTRY
from tests.sitdown_support import first_producer, first_supplier, leave, sit, talk
from tests.support import Game, started

DATA_DIR = Path(__file__).resolve().parents[2] / "plaza" / "data"
SHOWN_BANDS = (Heat,)  # sub-states whose hidden figures are shown as bands


def _redraw_value(value: Any, salt: int) -> Any:
    if isinstance(value, bool):
        return not value
    if isinstance(value, int):
        return value * 3 + 7 + salt
    if isinstance(value, float):
        return 21.0 - value if 1.0 <= value <= 20.0 else value * 1.37 + 0.5 + salt
    if isinstance(value, AttrSet):
        return type(value)(tuple((k, 21.0 - v) for k, v in value.items))
    if isinstance(value, tuple):
        return tuple(reversed(value)) + ((salt,) if value and isinstance(value[0], int) else ())
    return value


def redraw(value: Any, salt: int) -> Any:
    """`value` with every hidden field re-drawn, recursively."""
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        hidden = hidden_names(type(value))
        changes = {}
        for f in dataclasses.fields(value):
            if not f.init:
                continue
            current = getattr(value, f.name)
            changes[f.name] = (
                _redraw_value(current, salt) if f.name in hidden else redraw(current, salt)
            )
        return dataclasses.replace(value, **changes)
    if isinstance(value, tuple):
        return tuple(redraw(v, salt) for v in value)
    return value


def redraw_state(state: CoreState, salt: int) -> CoreState:
    for spec in REGISTRY.specs:
        if spec.type in SHOWN_BANDS:
            continue
        state = state.with_sub(redraw(state.sub(spec.type), salt))
    return state


def prompts(state: CoreState, data: GameData) -> list[str]:
    out: list[str] = []
    for event in state.sub(EventsState).events:
        p = event_prompt(state, data, event).prompt
        out += [p.system, p.user, repr(p.fallback)]
    for note in state.sub(EventNotes).texts:
        built = text_prompt(note, state, data, (), NO_LEDGER)
        out += [built.prompt.user, built.prompt.fallback, built.title]
    return out


@pytest.fixture(scope="module")
def data() -> GameData:
    return load_game_data(DATA_DIR)


@pytest.fixture(scope="module")
def played(data: GameData) -> CoreState:
    game = Game(data, seed=1)
    game.advance(30)
    return game.state


def test_the_redraw_moves_hidden_values(played: CoreState) -> None:
    assert redraw_state(played, 1) != played


def test_no_sit_down_report_changes_when_hidden_values_change(data: GameData) -> None:
    """PL-M15: the report of a sit-down, and one still open, against re-drawn hidden values."""
    state = started(data)
    sid = first_supplier(state)
    state = leave(talk(sit(state, data, "supplier", sid), data, "respect", ask=0), data)
    state = sit(state, data, "producer", first_producer(state))
    note = TextNote(1, "sitdown_report", state.turn + 1, 1)
    for salt in (1, 7):
        other = redraw_state(state, salt)
        assert other.sub(Sitdowns) != state.sub(Sitdowns)
        a, b = (text_prompt(note, s, data, (), NO_LEDGER) for s in (state, other))
        assert (a.prompt, a.title, a.names) == (b.prompt, b.title, b.names)


@settings(max_examples=5, deadline=None)
@given(st.integers(0, 1_000))
def test_no_prompt_changes_when_hidden_values_change(
    data: GameData, played: CoreState, salt: int
) -> None:
    assert prompts(redraw_state(played, salt), data) == prompts(played, data)

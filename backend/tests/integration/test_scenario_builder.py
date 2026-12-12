"""PL-M9d sub-task 9: the scenario builder plays through the save path, deterministically, and
reads no hidden value: re-drawing every hidden field after each of its steps leaves its moves,
and so the save, unchanged."""

from __future__ import annotations

from pathlib import Path

from simcore.state import CoreState

from plaza.db import saves
from plaza.presentation import starts
from plaza.presentation.data import Start
from plaza.sim.actions import Action
from plaza.sim.data_models import GameData
from tests.unit.test_prompts_hidden import redraw_state

MONTHS = 24
SHORT = Start(
    id="test_2008",
    name="Test, January 2008",
    description="A test start.",
    handover_ym=(2008, 1),
    stage=2,
    recruit_to=30,
    seed_tries=1,
    seed_step=1000,
)


class Recording(starts.Builder):
    def __init__(self, path: Path, data: GameData, start: Start, salt: int | None) -> None:
        super().__init__(path, data, start)
        self.salt = salt
        self.moves: list[tuple[int, Action, bool]] = []
        self._hide()

    def _hide(self) -> None:
        if self.salt is not None:
            self.state = redraw_state(self.state, self.salt + self.state.turn)

    def act(self, action: Action) -> bool:
        ok = super().act(action)
        self.moves.append((self.state.turn, action, ok))
        self._hide()
        return ok

    def month(self) -> None:
        super().month()
        self._hide()


def _play(folder: Path, data: GameData, slug: str, salt: int | None) -> tuple[list, CoreState]:
    path = saves.create_save(
        folder, slug, org_name="O", leader_name="L", background="accountant", data=data, seed=1
    )
    path = saves.open_save(folder, slug)
    b = Recording(path, data, SHORT, salt)
    while b.state.turn < MONTHS:
        b.month()
    state, _ = saves.read_state(path)
    return b.moves, state


def test_the_builder_is_deterministic_and_reads_no_hidden_value(
    save_dir: Path, data: GameData
) -> None:
    moves, state = _play(save_dir, data, "a", None)
    again, state2 = _play(save_dir, data, "b", None)
    hidden, state3 = _play(save_dir, data, "c", 7)
    assert moves and any(ok for _t, _a, ok in moves)
    assert again == moves
    assert hidden == moves
    snaps = [saves.snapshots(saves.open_save(save_dir, s)) for s in ("a", "b", "c")]
    assert snaps[0] == snaps[1] == snaps[2]
    assert state.turn == state2.turn == state3.turn == MONTHS


def test_handover_turns(data: GameData) -> None:
    assert starts.handover_turn(data, SHORT) == MONTHS

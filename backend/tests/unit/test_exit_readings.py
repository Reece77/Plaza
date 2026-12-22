"""PL-M19 sub-task 10: the exit readings' runner. A plain strategy never declares; the overlay
founds a group from its start; the table adds up over the games it is given."""

from __future__ import annotations

from dataclasses import asdict

from plaza.balance.exit_readings import PLAYERS, play, render
from plaza.balance.exit_reference import EXIT_PLAYERS, LaundererToExit
from plaza.balance.strategies import STRATEGIES
from plaza.sim.data_models import GameData
from plaza.sim.legitimacy.state import Legitimacy


def test_every_player_exists() -> None:
    assert all(p in STRATEGIES or p in EXIT_PLAYERS for p in PLAYERS) and len(PLAYERS) == 11


def test_the_plain_strategy_founds_nothing_and_the_exit_player_does(data: GameData) -> None:
    plain = play(data, "launderer", 1, 24)
    assert plain.declared == 0 and plain.group_cents == 0 and plain.status == "active"
    game = LaundererToExit(data, 1)
    game.START_TURN = 12  # type: ignore[misc]  # the overlay's moves, without years of play
    for _ in range(24):
        game.month()
    group = game.state.sub(Legitimacy)
    assert group.founded and group.businesses
    text = render([asdict(plain)])
    assert "| launderer | 1 | 0 | - |" in text

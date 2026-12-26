"""PL-M15 sub-task 10: the sit-down players and the readings' runner, on short games."""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

import pytest

from plaza.balance.sitdown_readings import PLAYERS, main, play
from plaza.balance.sitdown_reference import SAT, SITDOWN_PLAYERS, WORD
from plaza.sim.data_models import GameData


def test_every_player_is_known_and_the_overlays_sit_down(data: GameData) -> None:
    assert set(SITDOWN_PLAYERS) < set(PLAYERS) and {WORD, SAT} <= set(PLAYERS)
    eager = play(data, "cautious/sitdowns", 1, months=14)
    sparing = play(data, "cautious/sparing", 1, months=14)
    assert sum(eager.held.values()) > sum(sparing.held.values()) > 0
    assert sum(sparing.held.values()) <= 5  # one a quarter
    assert play(data, "cautious", 1, months=14).held == {}


def test_the_runner_keeps_a_game_already_played(
    data: GameData, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "cautious-01.json"
    path.write_text(json.dumps(asdict(play(data, "cautious", 1, months=2))), "utf-8")
    stamp = path.stat().st_mtime_ns
    args = ["--players", "cautious", "--seeds", "1", "--jobs", "1", "--out", str(tmp_path)]
    assert main(args) == 0 and path.stat().st_mtime_ns == stamp
    assert "| cautious | 1 |" in capsys.readouterr().out

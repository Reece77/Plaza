"""PL-M5c: practice saves (`tools/practice_save.py`, `tests/practice.py`).

In `check`: `pt-start` builds through the tool, opens and plays a month through the API; a
name in use is refused unless `--replace`; the printout reads only what the screens show. In
`nightly`: every scenario builds from its pinned seed (not a fallback), meets its position,
opens and plays a month through the API, in under three minutes (timed without the cache
check, as the tool runs)."""

from __future__ import annotations

import importlib.util
import time
from dataclasses import replace
from pathlib import Path
from types import ModuleType

import pytest
from fastapi.testclient import TestClient

from plaza.api.app import create_app
from plaza.db import saves
from plaza.sim.agency_state import Enforcement
from plaza.sim.data_models import GameData
from plaza.sim.members import Members
from tests.integration.test_api_people import HIDDEN_WORDS
from tests.practice import SCENARIOS, build, describe, play, turned

TOOL = Path(__file__).resolve().parents[3] / "tools" / "practice_save.py"
BUDGET_S = 180.0  # tunable-exempt: Reece's "under three minutes" a save


def _tool() -> ModuleType:
    spec = importlib.util.spec_from_file_location("practice_save", TOOL)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _plays_a_month(name: str) -> None:
    client = TestClient(create_app())
    before = client.get(f"/api/saves/{name}/state")
    assert before.status_code == 200, before.text
    waiting = before.json()["critical_event_id"]  # PL-M8: a capture's critical event waits
    if waiting is not None:
        answered = client.post(f"/api/saves/{name}/events/{waiting}/answer", json={"choice": "A"})
        assert answered.status_code == 200, answered.text
    after = client.post(f"/api/saves/{name}/advance")
    assert after.status_code == 200, after.text
    assert after.json()["turn"] == before.json()["turn"] + 1


def test_pt_start_builds_opens_and_plays(
    save_dir: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _tool().main(["pt-start", "pt-start", "--save-dir", str(save_dir)]) == 0
    out = capsys.readouterr().out.splitlines()
    path = saves.save_path(save_dir, "pt-start")
    assert out[0] == str(path.resolve()) and path.exists()
    assert out[1].startswith("pt-start (seed 1,")
    state, _ = saves.read_state(path)
    assert state.turn == 0 and state.meta.start_ym == (2006, 1)
    assert state.sub(Members).people[0].is_founder
    _plays_a_month("pt-start")


def test_a_name_in_use_is_refused_unless_replaced(
    save_dir: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    tool = _tool()
    assert tool.main(["pt-start", "mine", "--save-dir", str(save_dir)]) == 0
    _plays_a_month("mine")
    assert tool.main(["pt-start", "mine", "--save-dir", str(save_dir)]) == 1
    assert "--replace" in capsys.readouterr().out
    state, _ = saves.read_state(saves.save_path(save_dir, "mine"))
    assert state.turn == 1  # the game in progress is untouched
    assert tool.main(["pt-start", "mine", "--save-dir", str(save_dir), "--replace"]) == 0
    state, _ = saves.read_state(saves.save_path(save_dir, "mine"))
    assert state.turn == 0


def test_list_and_unknown_scenarios(capsys: pytest.CaptureFixture[str]) -> None:
    tool = _tool()
    assert tool.main(["--list"]) == 0
    assert [line.split()[0] for line in capsys.readouterr().out.splitlines()] == list(SCENARIOS)
    assert tool.main(["pt-nothing", "x"]) == 2


def test_the_printout_reads_no_hidden_value(
    save_dir: Path, data: GameData, monkeypatch: pytest.MonkeyPatch
) -> None:
    """pt-heat's position is decided by a hidden fact (one member has turned): the printout
    is the same whoever has turned, and names nothing hidden. Built without the cache check
    (6 s, not 90 s); `test_pt_heat_builds_under_the_cache_check` runs it in `nightly`."""
    monkeypatch.setenv("PLAZA_STATE_CACHE_CHECK", "0")
    path, _seed = build("pt-heat", data, save_dir, "heat")
    state, balances = saves.read_state(path)
    assert turned(state) == 1
    lines = describe(state, data, balances)
    enf = state.sub(Enforcement)
    nobody = state.with_sub(replace(enf, informants=()))
    assert describe(nobody, data, balances) == lines
    lowered = "\n".join(lines).lower()
    for word in HIDDEN_WORDS:
        assert word not in lowered, word


@pytest.mark.nightly
@pytest.mark.parametrize("key", list(SCENARIOS))
def test_every_scenario_reaches_its_position_on_its_pinned_seed(
    key: str, save_dir: Path, data: GameData, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Timed as the tool runs: without the suite's cache check, which reads the whole save
    again after every action and month (`pt-council` takes about 165 s with it, 10 s
    without). `pt-heat` is built under the check in `check`, above."""
    monkeypatch.setenv("PLAZA_STATE_CACHE_CHECK", "0")
    scenario = SCENARIOS[key]
    started = time.perf_counter()
    path, seed = build(key, data, save_dir, key)
    took = time.perf_counter() - started
    print(f"{key}: seed {seed}, {took:.1f} s")
    assert seed == scenario.seeds[0], "the pinned seed missed: re-pin it (tests/practice.py)"
    assert took < BUDGET_S
    state, balances = saves.read_state(path)
    assert scenario.ready(state, data, balances)
    _plays_a_month(key)


@pytest.mark.nightly
def test_pt_heat_builds_under_the_cache_check(save_dir: Path, data: GameData) -> None:
    """Every month of the aggressive player through the save, the kept state equals the save
    read back (`PLAZA_STATE_CACHE_CHECK=1`, the suite's default). This found shipment results
    kept out of id order (brief decision 11)."""
    _path, seed = build("pt-heat", data, save_dir, "heat")
    assert seed == SCENARIOS["pt-heat"].seeds[0]


def test_play_stops_at_once_when_the_position_holds(save_dir: Path, data: GameData) -> None:
    from tests.practice import driven

    scenario = SCENARIOS["pt-start"]
    game = driven(scenario.player, save_dir, "x", scenario.background)(data, 1)
    assert play(scenario, game) and game.state.turn == 0

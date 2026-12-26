"""PL-M5c: practice saves (`tools/practice_save.py`, `tests/practice.py`). PL-M9a adds `pt-war`
and `pt-import` (their printouts read no hidden value; a truce may be proposed in `pt-war`'s
save through the API).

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
from plaza.sim.conflict_state import Conflict
from plaza.sim.data_models import GameData
from plaza.sim.imports_state import Imports
from plaza.sim.members import Members
from plaza.sim.research.state import Research
from plaza.sim.rivals_state import Rivals
from tests.integration.test_api_people import HIDDEN_WORDS
from tests.practice import SCENARIOS, build, describe, play, player_wars, turned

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


def _scrambled(obj: object) -> object:
    """`obj` with every hidden field (SC-0008) changed, through nested dataclasses and tuples."""
    import dataclasses

    from simcore.kernel.hidden import hidden_names

    if isinstance(obj, tuple):
        return tuple(_scrambled(x) for x in obj)
    if not dataclasses.is_dataclass(obj) or isinstance(obj, type):
        return obj
    hidden = hidden_names(type(obj))
    changes: dict[str, object] = {}
    for f in dataclasses.fields(obj):
        value = getattr(obj, f.name)
        if f.name not in hidden:
            new = _scrambled(value)
            if new is not value:
                changes[f.name] = new
        elif isinstance(value, bool):
            changes[f.name] = not value
        elif isinstance(value, int):
            changes[f.name] = value + 7_777
        elif isinstance(value, float):
            changes[f.name] = value + 3.3
        elif isinstance(value, str):
            changes[f.name] = value + "?"
    return dataclasses.replace(obj, **changes) if changes else obj  # type: ignore[type-var]


@pytest.mark.parametrize(
    ("key", "subs"),
    [
        ("pt-war", (Conflict, Rivals)),
        ("pt-import", (Imports, Rivals)),
        ("pt-research", (Research, Members, Rivals)),  # PL-M11
    ],
)
def test_the_new_printouts_read_no_hidden_value(
    key: str,
    subs: tuple[type, ...],
    save_dir: Path,
    data: GameData,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """PL-M9a: `pt-war`'s printout carries no rival strength, noise or control, and
    `pt-import`'s no producer reliability, price factor or drawn outcome, and (PL-M11)
    `pt-research`'s no member's skill or rival's research: each is the same with every hidden
    value of those sub-states changed."""
    monkeypatch.setenv("PLAZA_STATE_CACHE_CHECK", "0")
    path, _seed = build(key, data, save_dir, key)
    state, balances = saves.read_state(path)
    lines = describe(state, data, balances)
    other = state
    for sub in subs:
        changed = _scrambled(state.sub(sub))
        # the position has hidden values (a rival's or a project's may all be tuples)
        assert changed != state.sub(sub) or sub in (Rivals, Research)
        other = other.with_sub(changed)
    assert describe(other, data, balances) == lines
    text = "\n".join(lines).lower()
    for word in (*HIDDEN_WORDS, "reliability", "strength", "noise", "control", "outcome"):
        assert word not in text, word
    assert ("war with" in text) == (key == "pt-war")
    assert ("in transit:" in text) == (key == "pt-import")
    assert ("research:" in text) == (key == "pt-research")


def test_sixteen_scenarios_each_with_a_pin_and_three_fallbacks() -> None:
    assert list(SCENARIOS) == [
        "pt-start", "pt-growth", "pt-heat", "pt-council", "pt-captured", "pt-war", "pt-import",
        "pt-auto",  # PL-M17
        "pt-family",  # PL-M18
        "pt-research",  # PL-M11
        "pt-substitution",  # PL-M12
        "pt-coast",  # PL-M14
        "exit-ready",  # PL-M19
        "exit-fails",
        "pt-europe",  # PL-M14b
        "pt-sitdown",  # PL-M15
    ]  # fmt: skip
    assert all(len(s.seeds) == 4 for s in SCENARIOS.values() if s.key != "pt-start")


@pytest.mark.nightly
def test_a_truce_may_be_proposed_in_pt_war(
    save_dir: Path, data: GameData, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The truce sit-down is available (question 1): the API accepts `propose_truce` in the
    save's war, whatever the rival answers."""
    monkeypatch.setenv("PLAZA_STATE_CACHE_CHECK", "0")
    path, _seed = build("pt-war", data, save_dir, "war")
    state, _ = saves.read_state(path)
    (war, *_rest) = player_wars(state)
    client = TestClient(create_app())
    out = client.post("/api/saves/war/actions", json={"kind": "propose_truce", "war_id": war.id})
    assert out.status_code == 200, out.text
    assert out.json()["messages"]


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

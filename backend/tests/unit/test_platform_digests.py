"""PL-M9b sub-task 7: `tools/platform_digests.py`, which the determinism workflow runs on Linux and
Windows and compares. A differing month is named with its game, turn and sub-states; identical
files pass; `--quick` plays every game and writes a file that compares equal to itself."""

from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[3] / "tools"
spec = importlib.util.spec_from_file_location(
    "plaza_platform_digests", TOOLS / "platform_digests.py"
)
assert spec is not None and spec.loader is not None
digests = importlib.util.module_from_spec(spec)
spec.loader.exec_module(digests)


def _month(turn: int, state: str, subs: dict[str, str]) -> dict[str, object]:
    return {"turn": turn, "state": state, "books": "b", "subs": subs}


SAMPLE = {
    "empty/1": [_month(1, "s1", {"a": "1", "b": "1"}), _month(2, "s2", {"a": "2", "b": "2"})],
    "imports/1": [_month(1, "t1", {"a": "1"})],
}


def test_identical_files_agree() -> None:
    assert digests.first_difference(SAMPLE, copy.deepcopy(SAMPLE)) == []


def test_the_first_differing_month_is_named_with_its_sub_states() -> None:
    other = copy.deepcopy(SAMPLE)
    other["empty/1"][1] = _month(2, "x2", {"a": "2", "b": "changed"})
    assert digests.first_difference(SAMPLE, other) == [
        "empty/1: month 2 (turn 2) differs in state, sub-state b"
    ]


def test_a_game_that_ends_apart_or_is_missing_is_named() -> None:
    shorter = copy.deepcopy(SAMPLE)
    shorter["empty/1"] = shorter["empty/1"][:1]
    del shorter["imports/1"]
    assert digests.first_difference(SAMPLE, shorter) == [
        "empty/1: 2 months against 1 (the game ended apart)",
        "imports/1: played on one platform only",
    ]


def test_quick_run_writes_every_game_and_compares_equal(tmp_path: Path) -> None:
    out = tmp_path / "quick.json"
    assert digests.main(["run", str(out), "--quick"]) == 0
    played = json.loads(out.read_text(encoding="utf-8"))
    assert sorted(played) == ["agency_aggressive/1", "empty/1", "imports/1", "warlord_7b/1"]
    assert all(len(months) == 12 for months in played.values())
    assert played["empty/1"][0]["subs"], "each month carries its sub-state digests"
    assert digests.main(["compare", str(out), str(out)]) == 0
    changed = json.loads(out.read_text(encoding="utf-8"))
    changed["warlord_7b/1"][5]["books"] = "0"
    (tmp_path / "other.json").write_text(json.dumps(changed), encoding="utf-8")
    assert digests.main(["compare", str(out), str(tmp_path / "other.json")]) == 1

"""PL-M9c sub-task 12: the calibration runner on seeds 1-2 for one year, every run, events off
and on. Both files are written; the JSON has a verdict for every target id in
`docs/balance-targets.md`; two runs with different `--jobs` give the same files (the timing
line aside). PL-M19c: so do merged shards, and shards that are not one whole run are refused."""

from __future__ import annotations

import json
import re
from dataclasses import replace
from pathlib import Path

import pytest

from plaza.balance.calibrate import jobs_for, main
from plaza.balance.shards import Shard, ShardError, merge, shard_jobs
from plaza.balance.targets import TARGETS

DOC = Path(__file__).resolve().parents[3] / "docs" / "balance-targets.md"


SHORT = ["--seeds", "1-2", "--years", "1"]


def _run(out: Path, jobs: int) -> tuple[str, dict[str, object]]:
    assert main([*SHORT, "--jobs", str(jobs), "--out", str(out)]) == 0
    return _files(out)


def _files(out: Path) -> tuple[str, dict[str, object]]:
    md = (out / "calibration.md").read_text(encoding="utf-8")
    js = json.loads((out / "calibration.json").read_text(encoding="utf-8"))
    md = "\n".join(line for line in md.splitlines() if not line.startswith("timing:"))
    js.pop("timing")
    return md, js


def test_the_runner_writes_every_verdict_the_same_for_any_jobs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    one = _run(tmp_path / "one", 1)
    two = _run(tmp_path / "two", 2)
    assert one == two
    md, js = one
    verdicts = js["targets"]
    assert isinstance(verdicts, dict)
    documented = set(re.findall(r"^\| (T-[A-Za-z0-9]+-\d+) \|", DOC.read_text(), re.M))
    assert documented == {t.id for t in TARGETS}
    for tid in documented:
        assert verdicts[tid]["verdict"] in ("met", "miss", "reading", "not read"), tid
        assert f"| {tid} |" in md
    assert js["errors"] == []

    shards = tmp_path / "shards"
    for k in (1, 2, 3):  # each in a folder of its own, as the workflow downloads them
        out = ["--out", str(shards / str(k)), "--jobs", "2"]
        assert main([*SHORT, "--shard", f"{k}/3", *out]) == 0
    page = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(page))
    assert main(["--merge", str(shards), "--out", str(tmp_path / "merged")]) == 0
    assert _files(tmp_path / "merged") == one
    table = [line for line in page.read_text().splitlines() if line.startswith("| T-")]
    assert len(table) == len(TARGETS)

    (shards / "2" / "shard-2-of-3.pickle").unlink()
    assert main(["--merge", str(shards), "--out", str(tmp_path / "partial")]) == 1
    assert "found [1, 3]" in page.read_text()
    assert not (tmp_path / "partial").exists()


def _shards(count: int = 2) -> list[Shard]:
    """A whole run of seeds 1-2 in `count` shards, with a placeholder for each game's result."""
    work = jobs_for((1, 2), 1)
    return [
        Shard(
            k, count, "abc", (1, 2), 1, [(key, s, "") for key, s, _ in shard_jobs(work, k, count)],
            1.0, 1,
        )
        for k in range(1, count + 1)
    ]  # fmt: skip


def test_the_shards_are_the_whole_job_list_once() -> None:
    work = jobs_for(tuple(range(1, 41)), 11)
    for count in (1, 5, 7):
        split = [j for k in range(1, count + 1) for j in shard_jobs(work, k, count)]
        assert sorted(split) == sorted(work) and len(set(split)) == len(work)
    # Each of the nightly's five shards plays seeds of every run.
    for k in range(1, 6):
        assert {j[0] for j in shard_jobs(work, k, 5)} == {j[0] for j in work}
    assert [r[:2] for r in merge(_shards(3), jobs_for)] == [j[:2] for j in jobs_for((1, 2), 1)]


def test_shards_that_are_not_one_whole_run_are_refused() -> None:
    a, b = _shards()
    with pytest.raises(ShardError, match="no shards"):
        merge([], jobs_for)
    with pytest.raises(ShardError, match=r"found \[1\]"):
        merge([a], jobs_for)
    with pytest.raises(ShardError, match="differ in commit"):
        merge([a, replace(b, commit="def")], jobs_for)
    with pytest.raises(ShardError, match="differ in seeds"):
        merge([a, replace(b, seeds=(1,))], jobs_for)
    with pytest.raises(ShardError, match="played twice"):
        merge([a, replace(b, results=[*b.results, a.results[0]])], jobs_for)
    with pytest.raises(ShardError, match="1 games missing"):
        merge([a, replace(b, results=b.results[1:])], jobs_for)


def test_the_guard_needs_every_game() -> None:
    with pytest.raises(SystemExit):
        main([*SHORT, "--shard", "1/2", "--guard"])
    with pytest.raises(SystemExit):
        main([*SHORT, "--shard", "3/2"])

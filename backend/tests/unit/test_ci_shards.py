"""PL-M19c: CI's parallel jobs together run everything `make check` and `make calibrate` run
(docs/ci.md). The required check is a summary job, so a job it forgot could fail unseen."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest
import yaml

from tests.conftest import SELECTED, split

ROOT = Path(__file__).resolve().parents[3]
WORKFLOWS = ROOT / ".github" / "workflows"
MAKEFILE = (ROOT / "Makefile").read_text(encoding="utf-8")


def _jobs(name: str) -> dict[str, Any]:
    text = (WORKFLOWS / name).read_text(encoding="utf-8")
    jobs: dict[str, Any] = yaml.safe_load(text)["jobs"]
    return jobs


def _commands(job: dict[str, Any]) -> str:
    return "\n".join(step.get("run", "") for step in job["steps"])


def test_the_shards_hold_every_selected_test_once(request: pytest.FixtureRequest) -> None:
    selected = request.config.stash[SELECTED]
    shards = len(_jobs("check.yml")["tests"]["strategy"]["matrix"]["shard"])
    parts = split(selected, {}, shards)
    assert request.node.nodeid in selected
    assert sorted(n for part in parts for n in part) == sorted(selected)
    assert len(selected) == len(set(selected))


def test_the_split_is_by_time_and_places_an_unmeasured_test() -> None:
    parts = split(["a", "b", "c", "d", "new"], {"a": 60.0, "b": 20.0, "c": 20.0, "d": 20.0}, 2)
    assert parts == [["a", "d"], ["new", "b", "c"]]
    assert split(["b", "a"], {}, 3) == [["a"], ["b"], []]


def test_check_runs_what_make_check_runs() -> None:
    jobs = _jobs("check.yml")
    shards = jobs["tests"]["strategy"]["matrix"]["shard"]
    assert shards == list(range(1, len(shards) + 1))
    run = re.search(r"^check-backend: check-lint\n\tcd backend && (.*)$", MAKEFILE, re.M)
    assert run is not None
    assert f"{run[1]} --shard ${{{{ matrix.shard }}}}/{len(shards)}" in _commands(jobs["tests"])
    targets = re.search(r"^check: (.*)$", MAKEFILE, re.M)
    assert targets is not None
    others = set(targets[1].split()) - {"check-backend"} | {"check-lint"}
    made = re.findall(r"^make (.*)$", _commands(jobs["static"]) + "\n", re.M)
    made += re.findall(r"^make (.*)$", _commands(jobs["timing"]) + "\n", re.M)
    assert {t for line in made for t in line.split()} == others


def test_the_summary_job_needs_every_other_job() -> None:
    jobs = _jobs("check.yml")
    summary = jobs["check"]
    assert summary["name"] == "check"  # the name branch protection requires
    assert summary["if"] == "always()"  # a skipped required check counts as passed
    assert set(summary["needs"]) == set(jobs) - {"check"}
    for job in summary["needs"]:
        assert f"needs.{job}.result" in str(summary["steps"])


@pytest.mark.parametrize("name", ["calibration", "thirty"])
def test_the_nightly_merges_every_calibration_shard(name: str) -> None:
    jobs = _jobs("nightly.yml")
    play = jobs[f"{name}-shard"]
    shards = play["strategy"]["matrix"]["shard"]
    assert shards == list(range(1, len(shards) + 1))
    assert f"--shard ${{{{ matrix.shard }}}}/{len(shards)}" in _commands(play)
    assert ("--years 30" in _commands(play)) == (name == "thirty")
    assert f"{name}-shard" in jobs[name]["needs"]
    merge = _commands(jobs[name])
    assert "--merge" in merge and "--guard" in merge

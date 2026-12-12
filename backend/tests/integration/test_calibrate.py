"""PL-M9c sub-task 12: the calibration runner on seeds 1-2 for one year, every run, events off
and on. Both files are written; the JSON has a verdict for every target id in
`docs/balance-targets.md`; two runs with different `--jobs` give the same files (the timing
line aside)."""

from __future__ import annotations

import json
import re
from pathlib import Path

from plaza.balance.calibrate import main
from plaza.balance.targets import TARGETS

DOC = Path(__file__).resolve().parents[3] / "docs" / "balance-targets.md"


def _run(out: Path, jobs: int) -> tuple[str, dict[str, object]]:
    assert main(["--seeds", "1-2", "--years", "1", "--jobs", str(jobs), "--out", str(out)]) == 0
    md = (out / "calibration.md").read_text(encoding="utf-8")
    js = json.loads((out / "calibration.json").read_text(encoding="utf-8"))
    md = "\n".join(line for line in md.splitlines() if not line.startswith("timing:"))
    js.pop("timing")
    return md, js


def test_the_runner_writes_every_verdict_the_same_for_any_jobs(tmp_path: Path) -> None:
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

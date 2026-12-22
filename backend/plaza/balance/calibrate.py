"""PL-M9c: the calibration runner (brief sub-tasks 10-12).

    uv run python -m plaza.balance.calibrate [--seeds 1-40] [--years 11] [--jobs N] [--out DIR]
        [--guard]

Plays every run in `targets.RUNS` (each strategy, events off and on, and each instrument
player its targets need, on the switches its row names) over the seeds, in parallel
processes. Each game is a pure function of (run, seed), and results are gathered in job order,
so the output is the same for any `--jobs`. Writes `calibration.md` (each target's reading and
verdict, then a table per strategy) and `calibration.json` (the same by target id and run).
Both carry the commit, the seeds and the years; only the `timing` line varies by machine.

Exits 0 when every game ran, whatever the verdicts (a miss is a reading, brief question 9);
exits 1 when a game raised. With `--guard` (the nightly job, PL-M10 sub-task 18) it also exits 1
when a row in `targets.GUARDED`, met at PL-M10's merge, misses.

`--years 30` (PL-M13 sub-task 9) is the 30-year mode: it plays only `targets.THIRTY_RUNS`, the
five strategies to December 2035 with events on, and `targets.WORLD_RUNS` (PL-M14b), and reads
only the T-M13, T-M11 30-year and T-M14 rows, readings for PL-M20. It is a manual run
(`make calibrate-30`), not the nightly job's.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from pathlib import Path

from plaza.balance.readings import GameReading, play
from plaza.balance.targets import (
    RUNS,
    STRATEGY_RUNS,
    TARGETS,
    THIRTY_RUNS,
    THIRTY_TARGETS,
    THIRTY_YEARS,
    WORLD_RUNS,
    Run,
    Target,
    guard_failures,
    strategy_table,
)

ALL_RUNS: dict[str, Run] = {**RUNS, **THIRTY_RUNS, **WORLD_RUNS}


def thirty(years: int) -> bool:
    """The 30-year mode (PL-M13): `--years 30` or more."""
    return years >= THIRTY_YEARS


def runs_for(years: int) -> dict[str, Run]:
    return {**THIRTY_RUNS, **WORLD_RUNS} if thirty(years) else RUNS


def targets_for(years: int) -> tuple[Target, ...]:
    return THIRTY_TARGETS if thirty(years) else TARGETS


def _seeds(text: str) -> tuple[int, ...]:
    lo, _, hi = text.partition("-")
    return tuple(range(int(lo), int(hi or lo) + 1))


def _game(job: tuple[str, int, int]) -> tuple[str, int, GameReading | str]:
    """One game: (run key, seed, reading), or the error's traceback in place of a reading."""
    from plaza.loader import game_data

    key, seed, years = job
    run = ALL_RUNS[key]
    try:
        data = run.data(game_data())
        return key, seed, play(run.player, data, seed, run.years_of(years), key)
    except Exception:
        return key, seed, traceback.format_exc()


def jobs_for(seeds: tuple[int, ...], years: int) -> list[tuple[str, int, int]]:
    out = []
    for key, run in runs_for(years).items():
        for seed in run.seeds_of(seeds):
            out.append((key, seed, years))
    return out


def _commit() -> str:
    try:
        root = Path(__file__).resolve().parents[3]
        out = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"], cwd=root, capture_output=True, text=True
        )
        return out.stdout.strip() or "unknown"
    except OSError:
        return "unknown"


def _plain(obj: object) -> object:
    """JSON-ready: mapping keys as strings, tuples as lists."""
    if isinstance(obj, dict):
        return {str(k): _plain(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_plain(x) for x in obj]
    return obj


def run_all(
    seeds: tuple[int, ...], years: int, jobs: int
) -> tuple[dict[str, list[GameReading]], list[str]]:
    work = jobs_for(seeds, years)
    if jobs <= 1:
        results = [_game(j) for j in work]
    else:
        with ProcessPoolExecutor(jobs) as ex:
            results = list(ex.map(_game, work, chunksize=1))
    readings: dict[str, list[GameReading]] = {k: [] for k in runs_for(years)}
    errors: list[str] = []
    for key, seed, r in results:
        if isinstance(r, str):
            errors.append(f"{key} seed {seed}:\n{r}")
        elif r.unbalanced or r.stopped:
            errors.append(f"{key} seed {seed}: a book out of balance or a refused month")
            readings[key].append(r)
        else:
            readings[key].append(r)
    return readings, errors


def render(
    readings: dict[str, list[GameReading]], seeds: tuple[int, ...], years: int, commit: str
) -> tuple[str, dict[str, object]]:
    lines = [
        "# Calibration readings",
        "",
        f"commit {commit}; seeds {seeds[0]}-{seeds[-1]}; {years} years (a run that names its own"
        " horizon or seeds says so)",
        "",
        "## Targets",
        "",
        "| Id | Target | Run | Reading | Verdict |",
        "| --- | --- | --- | --- | --- |",
    ]
    out: dict[str, object] = {"commit": commit, "seeds": list(seeds), "years": years}
    verdicts: dict[str, object] = {}
    for t in targets_for(years):
        reading, verdict = t.read(readings)
        verdicts[t.id] = {"target": t.text, "run": t.runs, "reading": reading, "verdict": verdict}
        lines.append(f"| {t.id} | {t.text} | {', '.join(t.runs)} | {reading} | {verdict} |")
    out["targets"] = verdicts
    tables: dict[str, object] = {}
    for key in tuple(runs_for(years)) if thirty(years) else STRATEGY_RUNS:
        rows = readings.get(key, [])
        if not rows:
            continue
        head, body, summary = strategy_table(rows)
        tables[key] = summary
        lines += ["", f"## {key}", "", head, *body]
    out["strategies"] = tables
    out["games"] = {k: [_plain(asdict(r)) for r in v] for k, v in readings.items()}
    return "\n".join(lines) + "\n", out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seeds", default="1-40")
    ap.add_argument("--years", type=int, default=11)  # PL-M10: to December 2016 (spec §18)
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    ap.add_argument("--out", default="calibration")
    # PL-M10 sub-task 18: fail when a row met at PL-M10's merge misses (the nightly job)
    ap.add_argument("--guard", action="store_true")
    args = ap.parse_args(argv)
    seeds, years = _seeds(args.seeds), args.years
    start = time.perf_counter()
    readings, errors = run_all(seeds, years, args.jobs)
    md, js = render(readings, seeds, years, _commit())
    elapsed = time.perf_counter() - start
    timing = f"timing: {len(jobs_for(seeds, years))} games in {elapsed:.0f} s on {args.jobs} jobs"
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "calibration.md").write_text(md + f"\n{timing}\n", encoding="utf-8")
    js["timing"] = timing
    js["errors"] = errors
    (out / "calibration.json").write_text(json.dumps(js, indent=1, sort_keys=True) + "\n")
    sys.stdout.write(timing + "\n")
    for e in errors:
        sys.stderr.write(e + "\n")
    guarded = args.guard and not thirty(years)  # the guard reads the 11-year rows only
    failed = guard_failures(js["targets"]) if guarded else []  # type: ignore[arg-type]
    for line in failed:
        sys.stderr.write(f"guard: {line}\n")
    return 1 if errors or failed else 0


__all__ = ["Run", "main", "render", "run_all"]

if __name__ == "__main__":
    raise SystemExit(main())

"""PL-M9c: the calibration runner (brief sub-tasks 10-12).

    uv run python -m plaza.balance.calibrate [--seeds 1-40] [--years 11] [--jobs N] [--out DIR]
        [--guard] [--shard K/N | --merge DIR]

Plays every run in `targets.RUNS` (each strategy, events off and on, and each instrument
player its targets need, on the switches its row names) over the seeds, in parallel
processes. Each game is a pure function of (run, seed), and results are gathered in job order,
so the output is the same for any `--jobs`. Writes `calibration.md` (each target's reading and
verdict, then a table per strategy) and `calibration.json` (the same by target id and run).
Both carry the commit, the seeds and the years; only the `timing` line varies by machine.

Exits 0 when every game ran, whatever the verdicts (a miss is a reading, brief question 9);
exits 1 when a game raised. With `--guard` (the nightly job, PL-M10 sub-task 18) it also exits 1
when a row in `targets.GUARDED`, met at PL-M10's merge, misses.

`--years 30` is the 30-year mode (PL-M13; PL-M20): it plays only runs to December 2035 and reads
only `targets.THIRTY_TARGETS`. `--scope headline` plays `v2.HEADLINE`, the players the headline
targets read, with events on (the nightly job); `--scope full`, the default, adds events off and
the players shown beside them (the weekly run, `make calibrate-30`). `--guard` then reads
`v2.GUARDED_30`.

`--shard K/N` (PL-M19c, the nightly's parallel jobs) plays every Nth game of the same job list,
starting at the Kth, and writes only `shard-K-of-N.pickle`: each shard gets some seeds of every
run, so their costs match, and the games are exactly the unsharded run's. `--merge DIR` plays
nothing: it reads the shards there and writes, guards and exits as one run of every game would.
It refuses a set that is not every shard and every game once, from one commit.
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
from plaza.balance.shards import (
    Job,
    Result,
    Shard,
    ShardError,
    load_shards,
    merge,
    shard_jobs,
    shard_of,
)
from plaza.balance.shards import save as save_shard
from plaza.balance.targets import (
    GUARDED,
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
from plaza.balance.v2 import FULL, GUARDED_30, HEADLINE

SCOPES = ("full", "headline")
FULL_30: dict[str, Run] = {**FULL, **THIRTY_RUNS, **WORLD_RUNS}
ALL_RUNS: dict[str, Run] = {**RUNS, **FULL_30}


def thirty(years: int) -> bool:
    """The 30-year mode (PL-M13): `--years 30` or more."""
    return years >= THIRTY_YEARS


def runs_for(years: int, scope: str = "full") -> dict[str, Run]:
    if not thirty(years):
        return RUNS
    return HEADLINE if scope == "headline" else FULL_30


def targets_for(years: int) -> tuple[Target, ...]:
    return THIRTY_TARGETS if thirty(years) else TARGETS


def _seeds(text: str) -> tuple[int, ...]:
    lo, _, hi = text.partition("-")
    return tuple(range(int(lo), int(hi or lo) + 1))


def _game(job: Job) -> Result:
    """One game: (run key, seed, reading), or the error's traceback in place of a reading."""
    from plaza.loader import game_data

    key, seed, years = job
    run = ALL_RUNS[key]
    try:
        data = run.data(game_data())
        return key, seed, play(run.player, data, seed, run.years_of(years), key)
    except Exception:
        return key, seed, traceback.format_exc()


def jobs_for(seeds: tuple[int, ...], years: int, scope: str = "full") -> list[Job]:
    out = []
    for key, run in runs_for(years, scope).items():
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


def play_jobs(work: list[Job], jobs: int) -> list[Result]:
    """The games' results in job order, whatever the number of processes."""
    if jobs <= 1:
        return [_game(j) for j in work]
    with ProcessPoolExecutor(jobs) as ex:
        return list(ex.map(_game, work, chunksize=1))


def gather(results: list[Result], years: int) -> tuple[dict[str, list[GameReading]], list[str]]:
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


def run_all(
    seeds: tuple[int, ...], years: int, jobs: int
) -> tuple[dict[str, list[GameReading]], list[str]]:
    return gather(play_jobs(jobs_for(seeds, years), jobs), years)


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
    ap.add_argument("--scope", choices=SCOPES, default="full")  # the 30-year mode's runs
    which = ap.add_mutually_exclusive_group()
    which.add_argument("--shard", type=shard_of, metavar="K/N")
    which.add_argument("--merge", type=Path, metavar="DIR")
    args = ap.parse_args(argv)
    if args.shard and args.guard:
        ap.error("--guard reads every game: use it with --merge")
    out = Path(args.out)
    if args.merge is not None:
        try:
            shards = load_shards(args.merge)
            scope = shards[0].scope if shards else "full"
            results = merge(shards, lambda s, y: jobs_for(s, y, scope))
        except ShardError as refused:
            sys.stderr.write(f"merge: {refused}\n")
            _step_summary(f"**The calibration did not merge:** {refused}\n")
            return 1
        seeds, years, commit = shards[0].seeds, shards[0].years, shards[0].commit
        slowest = max(shards, key=lambda s: s.seconds)
        timing = (
            f"timing: {len(results)} games in {len(shards)} shards; the slowest, "
            f"{slowest.index}, took {slowest.seconds:.0f} s on {slowest.jobs} jobs"
        )
        return _finish(results, seeds, years, commit, timing, out, args.guard)
    seeds, years = _seeds(args.seeds), args.years
    work = jobs_for(seeds, years, args.scope)
    if args.shard:
        work = shard_jobs(work, *args.shard)
    start = time.perf_counter()
    results = play_jobs(work, args.jobs)
    elapsed = time.perf_counter() - start
    timing = f"timing: {len(work)} games in {elapsed:.0f} s on {args.jobs} jobs"
    if not args.shard:
        return _finish(results, seeds, years, _commit(), timing, out, args.guard)
    index, count = args.shard
    shard = Shard(index, count, _commit(), seeds, years, results, elapsed, args.jobs, args.scope)
    save_shard(shard, out)
    sys.stdout.write(f"shard {index}/{count}, {timing}\n")
    errors = gather(results, years)[1]
    for e in errors:
        sys.stderr.write(e + "\n")
    return 1 if errors else 0


def _step_summary(text: str) -> None:
    """Add to the GitHub job's summary page, when there is one."""
    page = os.environ.get("GITHUB_STEP_SUMMARY")
    if page:
        with open(page, "a", encoding="utf-8") as fh:
            fh.write(text + "\n")


def _finish(
    results: list[Result],
    seeds: tuple[int, ...],
    years: int,
    commit: str,
    timing: str,
    out: Path,
    guard: bool,
) -> int:
    """Write the two files and the job's summary from every game's result; the exit code."""
    readings, errors = gather(results, years)
    md, js = render(readings, seeds, years, commit)
    out.mkdir(parents=True, exist_ok=True)
    (out / "calibration.md").write_text(md + f"\n{timing}\n", encoding="utf-8")
    js["timing"] = timing
    js["errors"] = errors
    (out / "calibration.json").write_text(json.dumps(js, indent=1, sort_keys=True) + "\n")
    sys.stdout.write(timing + "\n")
    for e in errors:
        sys.stderr.write(e + "\n")
    rows = GUARDED_30 if thirty(years) else GUARDED
    failed = guard_failures(js["targets"], rows) if guard else []  # type: ignore[arg-type]
    for line in failed:
        sys.stderr.write(f"guard: {line}\n")
    # The heading and the one table of targets; the tables per strategy stay in the file.
    page = [md.partition("\n## Targets\n")[0], _targets_table(md), timing]
    page += [f"- error: {e.splitlines()[0]}" for e in errors]
    page += [f"- guard: {line}" for line in failed]
    if guard:
        page.append(f"**Guard: {'failed' if failed or errors else 'passed'}**")
    _step_summary("\n\n".join(page))
    return 1 if errors or failed else 0


def _targets_table(md: str) -> str:
    return md.partition("\n## Targets\n")[2].partition("\n## ")[0].strip()


__all__ = ["Run", "main", "render", "run_all"]

if __name__ == "__main__":
    raise SystemExit(main())

"""PL-M19c: the calibration in shards, for the nightly's parallel jobs (`calibrate --shard K/N`
and `--merge DIR`). A module of its own, so that a shard pickles under one name however the
runner was started."""

from __future__ import annotations

import argparse
import pickle
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from plaza.balance.readings import GameReading

type Job = tuple[str, int, int]  # run key, seed, years
type Result = tuple[str, int, GameReading | str]  # run key, seed, reading or traceback


@dataclass(frozen=True, slots=True)
class Shard:
    """One `--shard K/N` run: the games it played and what they belong to."""

    index: int  # 1 to `count`
    count: int
    commit: str
    seeds: tuple[int, ...]
    years: int
    results: list[Result]
    seconds: float
    jobs: int
    scope: str = "full"  # PL-M20: the 30-year mode's run list


class ShardError(ValueError):
    """The shards to merge are not one whole run."""


def shard_of(text: str) -> tuple[int, int]:
    m = re.fullmatch(r"(\d+)/(\d+)", text)
    if m is None or not 1 <= int(m[1]) <= int(m[2]):
        raise argparse.ArgumentTypeError(f"a shard is K/N with 1 <= K <= N, not {text!r}")
    return int(m[1]), int(m[2])


def shard_jobs(work: list[Job], index: int, count: int) -> list[Job]:
    return work[index - 1 :: count]


def save(shard: Shard, folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    name = f"shard-{shard.index}-of-{shard.count}.pickle"
    (folder / name).write_bytes(pickle.dumps(shard))


def load_shards(folder: Path) -> list[Shard]:
    """The shards under `folder`. They are this workflow run's own artifacts (pickles are only
    ever read from there), one `GameReading` per game, exactly as its process made it."""
    out = []
    for path in sorted(folder.rglob("shard-*.pickle")):
        shard = pickle.loads(path.read_bytes())
        if not isinstance(shard, Shard):
            raise ShardError(f"{path.name} is not a calibration shard")
        out.append(shard)
    return sorted(out, key=lambda s: s.index)


def merge(
    shards: list[Shard], jobs_for: Callable[[tuple[int, ...], int], list[Job]]
) -> list[Result]:
    """Every game's result in job order (`calibrate.jobs_for`), as one run gives them;
    ShardError if the shards are not one whole run."""
    if not shards:
        raise ShardError("no shards to merge")
    first = shards[0]
    for what in ("count", "commit", "seeds", "years", "scope"):
        values = {getattr(s, what) for s in shards}
        if len(values) > 1:
            raise ShardError(f"the shards differ in {what}: {sorted(map(str, values))}")
    indices = [s.index for s in shards]
    if indices != list(range(1, first.count + 1)):
        raise ShardError(f"expected shards 1-{first.count}, found {indices}")
    found: dict[tuple[str, int], Result] = {}
    for shard in shards:
        for result in shard.results:
            if result[:2] in found:
                raise ShardError(f"{result[0]} seed {result[1]} was played twice")
            found[result[:2]] = result
    wanted = [(key, seed) for key, seed, _years in jobs_for(first.seeds, first.years)]
    missing = [job for job in wanted if job not in found]
    extra = sorted(set(found) - set(wanted))
    if missing or extra:
        raise ShardError(f"{len(missing)} games missing {missing[:5]}, {len(extra)} extra")
    return [found[job] for job in wanted]

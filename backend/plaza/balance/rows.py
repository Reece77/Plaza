"""The runs' and targets' shapes, and the counting every target's reading shares (PL-M20: taken
out of `targets.py` unchanged, so the 30-year rows can be a module of their own)."""

from __future__ import annotations

import statistics
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Final

from plaza.balance.game import Game
from plaza.balance.readings import MONTHS_PER_YEAR, GameReading
from plaza.sim.data_models import GameData

FULL_YEARS: Final = 10  # tunable-exempt: the v1 horizon (brief question 7)
TEN: Final = tuple(range(1, 11))  # tunable-exempt: the seeds a target names
THIRTY_YEARS: Final = 30  # tunable-exempt: the campaign's length (spec §18)
SEEDS: Final = 40  # tunable-exempt: the seeds a band is written on
V1_YEAR: Final = 11  # tunable-exempt: December 2016, spec §18's horizon (brief question 5)
type Readings = dict[str, list[GameReading]]
NOT_THIRTY: Final = "not in this run (uv run python -m plaza.balance.calibrate --years 30)"


@dataclass(frozen=True, slots=True)
class Run:
    player: Callable[[GameData, int], Game]
    off: tuple[str, ...] = ()  # switches off: agency, rivals, conflict, events
    years: int | None = None  # None: the runner's --years
    seeds: tuple[int, ...] | None = None  # None: the runner's --seeds (these, when given,
    # are cut to the runner's seeds' range so a short run stays short)

    def data(self, base: GameData) -> GameData:
        from plaza.balance.switches import switched_off

        return switched_off(base, self.off)

    def years_of(self, years: int) -> int:
        """The run's own horizon for a full run (`--years` 10 or more); a shorter run (a check)
        plays every game to `--years`."""
        if self.years is None or years < FULL_YEARS:
            return years
        return self.years

    def seeds_of(self, seeds: tuple[int, ...]) -> tuple[int, ...]:
        if self.seeds is None:
            return seeds
        return tuple(s for s in self.seeds if s in seeds) or seeds[:1]


@dataclass(frozen=True, slots=True)
class Target:
    id: str
    text: str
    runs: tuple[str, ...]
    read: Callable[[Readings], tuple[str, str]]


def of(rs: Readings, key: str, seeds: Sequence[int] | None = None) -> list[GameReading]:
    out = rs.get(key, [])
    return [r for r in out if seeds is None or r.seed in seeds]


def count(rows: list[GameReading], ok: Callable[[GameReading], bool]) -> tuple[int, int]:
    return sum(1 for r in rows if ok(r)), len(rows)


def median(rows: list[GameReading], f: Callable[[GameReading], int]) -> float:
    return statistics.median(f(r) for r in rows) if rows else 0


def need(of40: int, n: int) -> int:
    """`of40` of 40 seeds, scaled to a shorter run (rounded up)."""
    return -(-of40 * n // SEEDS)


def paired(
    rs: Readings, a: str, b: str, ok: Callable[[GameReading, GameReading], bool]
) -> tuple[int, int]:
    """Seeds where `ok(a's game, b's game)` holds, of the seeds both runs played."""
    left = {r.seed: r for r in of(rs, a)}
    right = {r.seed: r for r in of(rs, b)}
    seeds = sorted(set(left) & set(right))
    return sum(1 for s in seeds if ok(left[s], right[s])), len(seeds)


def to_date(r: GameReading) -> int:
    """Revenue to date: every year's sales, in cents."""
    return sum(r.revenue)


def net(r: GameReading) -> int:
    """Revenue to date less what research cost."""
    return sum(r.revenue) - r.research_spent


def survived_to(r: GameReading, year: int) -> bool:
    """Reached December of `year` (1 = 2006) neither convicted nor deposed."""
    return r.months >= year * MONTHS_PER_YEAR and not r.lost_by(year)


def survives(r: GameReading, year: int = THIRTY_YEARS) -> bool:
    """An active organisation in December of `year` (Reece, 2026-12-27): at least one active
    member and revenue earned that year, successors included."""
    if r.months < year * MONTHS_PER_YEAR or len(r.members) < year:
        return False
    return r.members[year - 1] > 0 and r.revenue[year - 1] > 0


def in_office(r: GameReading, year: int = THIRTY_YEARS) -> bool:
    """The first leader still in office in December of `year`: not convicted, deposed or dead."""
    return survived_to(r, year) and (r.died is None or r.died > year)

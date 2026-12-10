"""PL-M7d sub-task 12: the cut calibration (brief question 10).

PL-M7c's imports reference player (`tests.imports_reference.ImportsGame`: PL-M3c's logistics
player with cocaine imports and the heroin and fentanyl labs) plays each seed twice: once with
every cut at none and once with every cut at heavy from January 2006. The agency and conflict
are disabled, as PL-M7c's reference ran, and events are off; rivals are on with their own cuts.
Each run's dirty-book sales are summed by year.

Target: heavy's sales are above none's in year 1, and below none's in year 4 and in every year
after it, to year 10.

Run `uv run python -m tests.quality_reference [years] [first-seed] [last-seed] > file`.
"""

from __future__ import annotations

import contextlib
import sys
from dataclasses import dataclass

from simcore.kernel.errors import SimError

from plaza.loader import game_data
from plaza.sim.data_models import GameData
from plaza.sim.quality_data import CutLevel
from plaza.sim.supply_actions import SetCut
from plaza.sim.supply_state import Supply
from tests.imports_reference import ImportsGame
from tests.support import agency_disabled, conflict_disabled, events_disabled

YEARS = 10  # tunable-exempt: the calibration's span
MONTHS_A_YEAR = 12  # tunable-exempt
FALL_BY = 4  # tunable-exempt: heavy is below none from year 4 (the brief's target)
CENTS = 100  # tunable-exempt


def calibration_data() -> GameData:
    return events_disabled(conflict_disabled(agency_disabled(game_data())))


def sales_by_year(data: GameData, seed: int, level: CutLevel, years: int = YEARS) -> list[int]:
    """The player's sales (dollars) in each year, every cut at `level` from the first month."""
    game = ImportsGame(data, seed)
    out: list[int] = []
    for _year in range(years):
        total = 0
        for _ in range(MONTHS_A_YEAR):
            for p in data.products.products:
                for m in data.markets.markets:
                    with contextlib.suppress(SimError):  # a product not traded yet
                        game.state = game._act(game.state, SetCut(m.key, p.key, level))
            game.month()
            total += sum(
                mm.revenue_cents
                for mm in game.state.sub(Supply).markets
                if mm.turn == game.state.turn - 1
            )
        out.append(total // CENTS)
    return out


@dataclass(frozen=True, slots=True)
class Reading:
    seed: int
    none: list[int]
    heavy: list[int]

    @property
    def first_below(self) -> int | None:
        return next(
            (y + 1 for y, (n, h) in enumerate(zip(self.none, self.heavy, strict=True)) if h < n),
            None,
        )

    @property
    def met(self) -> bool:
        up = self.heavy[0] > self.none[0]
        down = all(
            h < n for n, h in zip(self.none[FALL_BY - 1 :], self.heavy[FALL_BY - 1 :], strict=True)
        )
        return up and down


def reading(data: GameData, seed: int, years: int = YEARS) -> Reading:
    return Reading(
        seed, sales_by_year(data, seed, "none", years), sales_by_year(data, seed, "heavy", years)
    )


def main(years: int = YEARS, seeds: range = range(1, 41)) -> None:
    data = calibration_data()
    met = 0
    for seed in seeds:
        r = reading(data, seed, years)
        met += r.met
        ratio = " ".join(f"{h / n:.2f}" if n else "-" for n, h in zip(r.none, r.heavy, strict=True))
        print(
            f"seed {seed:2}: {'met ' if r.met else 'MISS'} first below {r.first_below}"
            f" heavy/none {ratio}",
            flush=True,
        )
    print(f"met {met}/{len(seeds)}")


if __name__ == "__main__":
    args = [int(a) for a in sys.argv[1:]]
    y = args[0] if args else YEARS
    lo = args[1] if len(args) > 1 else 1
    hi = args[2] if len(args) > 2 else 40
    main(y, range(lo, hi + 1))

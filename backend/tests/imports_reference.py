"""PL-M7c sub-task 13: the imports reference player, for the calibration targets (brief
question 12).

PL-M3c's logistics reference player (`tests.logistics_reference`), which also:

- each month buys the cheapest cocaine offer, delivered to the plaza with the lowest toll
  among those its lots can move on from (Mazatlán, whose lots join the home stock, or a
  crossing one of its open routes passes), when its budget covers the toll and the bill;
- runs cash home on every open route (PL-M3c's reference keeps two routes cargo-only, which
  leaves cocaine's takings away from home, where the producers cannot be paid from them);
- spends through PL-M9c's budget planner (pay, then bills, then reserves for a due lab, then
  growth), which replaced PL-M7c's hiring holds and lab reserve;
- from January 2007 runs a heroin small lab in its home plaza (held, in the producing region),
  worked by a crew of two, trying each month until it can pay the setup;
- from January 2013 runs a fentanyl small lab in its home plaza, worked by a crew of two, on
  the same terms.

For each seed it records each product's market revenue by year (1 = 2006), from the markets'
monthly records. The targets (Decisions made): cocaine is the largest revenue line over
2006-2009, and heroin's share of revenue is lower in 2014-2016 than in 2010-2012.

Run `uv run python -m tests.imports_reference [seeds] > file` (CLAUDE.md rule 7).
"""

from __future__ import annotations

import sys
from collections import defaultdict

from plaza.balance.players import ImportsPlayer
from plaza.loader import game_data
from plaza.sim.data_models import GameData
from plaza.sim.imports_state import Imports
from plaza.sim.logistics_state import Logistics
from plaza.sim.supply_state import Supply

HEROIN_TURN = 12  # tunable-exempt: January 2007
FENTANYL_TURN = 84  # tunable-exempt: January 2013
YEARS = 11  # tunable-exempt: 2006-2016
MONTHS_PER_YEAR = 12  # tunable-exempt: the calendar
PRODUCTS = ("cannabis", "methamphetamine", "fentanyl", "heroin", "cocaine")


# PL-M9c: rebuilt on the budget planner (`plaza.balance.players.ImportsPlayer`). Its hiring
# holds and the lab reserve are gone: the planner pays members and bills first, holds a lab due
# within its reserve months back from growth, and grants a lot only when the toll and the
# producer's whole bill fit in what is left.
ImportsGame = ImportsPlayer


def revenue_by_year(
    data: GameData, seed: int, years: int = YEARS
) -> tuple[dict[int, dict[str, int]], dict[str, int]]:
    """Each year's market revenue by product (cents), and the seizure readings: lots shipped
    and lost by cocaine imports and by methamphetamine on routes."""
    game = ImportsGame(data, seed)
    out: dict[int, dict[str, int]] = defaultdict(lambda: dict.fromkeys(PRODUCTS, 0))
    seized: dict[str, int] = defaultdict(int)
    for _ in range(years * MONTHS_PER_YEAR):
        if game.state.meta.status != "active":
            break
        turn = game.state.turn
        game.month()
        for m in game.state.sub(Supply).markets:
            if m.turn == turn:
                out[turn // MONTHS_PER_YEAR + 1][m.product] += m.revenue_cents
        imp = game.state.sub(Imports).month
        seized["cocaine_bought"] += imp.lots_bought
        seized["cocaine_lost"] += imp.lots_lost
        lg = game.state.sub(Logistics)
        for r in lg.results:
            if r.resolved_turn == turn and r.product == "methamphetamine":
                seized["meth_named"] += r.lots
                seized["meth_named_lost"] += r.lost_lots
        meth, _cost = lg.month.shipped("methamphetamine")
        seized["meth_shipped"] += meth
    for r in game.state.sub(Imports).results:
        seized["cocaine_resolved"] += r.lots
        seized["cocaine_arrived"] += r.arrived_lots
    return dict(out), dict(seized)


def reference_data() -> GameData:
    """Measured with the agency and conflict disabled (`agency.enabled`, `conflict.enabled`:
    false), as PL-M3c's and PL-M7a's references run without the agency and PL-M4's books play
    without wars: these targets calibrate revenue by product, and raids or a war that takes the
    home plaza would measure those systems instead. Rivals trade and share demand as in play."""
    from tests.support import agency_disabled, conflict_disabled

    return conflict_disabled(agency_disabled(game_data()))


def displacement(years: dict[int, dict[str, int]]) -> str:
    """The calibration's second target (Decisions made 10): fentanyl's revenue over heroin's,
    in 2013 (year 8) and over 2014-2016 (years 9-11), on a seed where fentanyl opens."""
    if not any(years.get(y, {}).get("fentanyl", 0) for y in range(8, 12)):
        return "fentanyl never opens"
    if any(y not in years for y in range(8, 12)):
        return "the game ended before 2016"  # from PL-M5b, a leader captured with no successor
    f13, h13 = years[8]["fentanyl"], years[8]["heroin"]
    f = sum(years[y]["fentanyl"] for y in (9, 10, 11))
    h = sum(years[y]["heroin"] for y in (9, 10, 11))
    if not h13:
        return "no heroin sold in 2013: miss"
    before, after = f13 / h13, (f / h if h else float("inf"))
    return f"2013 {before:.2f}, 2014-2016 {after:.2f}: {'rises' if after > before else 'miss'}"


def main(seeds: range = range(1, 11)) -> None:
    data = reference_data()
    w = sys.stdout.write
    w("| seed | year | " + " | ".join(PRODUCTS) + " | largest |\n")
    w("|---|---|" + "---|" * len(PRODUCTS) + "---|\n")
    for seed in seeds:
        years, seized = revenue_by_year(data, seed)
        for year in sorted(years):
            row = years[year]
            top = max(row, key=lambda k: row[k]) if any(row.values()) else "-"
            vals = " | ".join(str(row[p] // 100) for p in PRODUCTS)
            w(f"| {seed} | {year} | {vals} | {top} |\n")
        w(f"| {seed} | seizures | {seized} |\n")
        w(f"| {seed} | fentanyl to heroin | {displacement(years)} |\n")


if __name__ == "__main__":
    args = sys.argv[1:]
    # `N` runs seeds 1 to N; `A B` runs seeds A to B
    first = int(args[0]) if len(args) > 1 else 1
    last = int(args[-1]) if args else 10
    main(range(first, last + 1))

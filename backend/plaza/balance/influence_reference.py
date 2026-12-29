"""PL-M16 sub-task 10: the influence reference player and its readings (T-M16-1 to T-M16-4).

`ReachAggressive` is the aggressive strategy plus reach at level 3: police and courts in every
plaza it holds, and customs in every port or crossing where it may buy reach (its routes'
paths, its imports' arrivals). The brief's player buys police and courts wherever it crosses
too; that player bought some 37 lines from its first year, paid none in full, built nothing
and went under by year 7, so the reference player is narrowed (Decisions made, sub-task 10).
PL-M20 gives it a budget: its bill never passes `SPEND_SHARE_BP` of last month's costs. Without
one it put a twelfth of its cash into reach whatever reach cost, so no price moved T-M16-1.

`python -m plaza.balance.influence_reference --seeds 1-40 --years 10 --out <dir>` plays each seed
with and without reach and writes `influence.json` and `influence.md`, with PL-M20's bands
(Reece, 2026-12-27) judged under the table. The player's level and choices are tunable-exempt:
they describe a player, not the game.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Final

from simcore.state import CoreState

from plaza.balance.strategies import Aggressive
from plaza.sim.agency_data import STAGES
from plaza.sim.agency_state import Enforcement
from plaza.sim.books import DIRTY_CASH, cash
from plaza.sim.books_state import Books
from plaza.sim.cases import CONVICTED, PLEA
from plaza.sim.data_models import GameData
from plaza.sim.influence import (
    PROTECTION,
    cost_cents,
    eligible_plazas,
    institutions_at,
    plaza_of,
)
from plaza.sim.influence_actions import SetReach
from plaza.sim.influence_state import Influence
from plaza.sim.logistics_state import Logistics
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.territory_state import Territory

LEVEL: Final = 3  # tunable-exempt: the reference player's level on every line it buys
HELD_ONLY: Final = ("police", "courts")  # tunable-exempt: bought only where it holds
AFFORD_MONTHS: Final = 12  # tunable-exempt: dirty cash it keeps against its whole reach bill
SPEND_SHARE_BP: Final = 800  # tunable-exempt: the most of last month's costs its bill may be
SEIZED: Final = ("seized", "partly_seized")
ACTION: Final = STAGES.index("action")


class ReachAggressive(Aggressive):
    """The aggressive strategy, buying reach at `LEVEL` as the module docstring says, a line at
    a time while its dirty cash covers `AFFORD_MONTHS` of the whole reach bill with the new
    line in it; after a month with reach unpaid it drops its dearest line."""

    def before_turn(self) -> None:
        super().before_turn()
        reach = self.state.sub(Influence)
        if any(ln.unpaid_cents for ln in reach.lines):
            self._drop_dearest(reach)
            return
        held = {h.plaza_id for h in self.state.sub(Territory).holds if h.held}
        bill = self._bill(reach)
        budget = self.state.sub(Books).last_month_costs_cents * SPEND_SHARE_BP // 10_000
        for pid in sorted(eligible_plazas(self.state, self.data)):
            plaza = plaza_of(self.data, pid)
            if plaza is None:
                continue
            for institution in institutions_at(self.data, plaza):
                if institution == "politics":
                    continue
                if institution in HELD_ONLY and pid not in held:
                    continue
                line = reach.line(pid, institution)
                if line is not None and (line.target == LEVEL or line.cooling(self.state.turn)):
                    continue
                added = cost_cents(self.data, plaza, institution, LEVEL)
                if bill + added > budget or self._dirty() < AFFORD_MONTHS * (bill + added):
                    continue
                if self.attempt(SetReach(pid, institution, LEVEL)):
                    bill += added

    def _dirty(self) -> int:
        return cash(self.balances, PLAYER_ORG_ID)[0]

    def _bill(self, reach: Influence) -> int:
        total = 0
        for ln in reach.lines:
            plaza = plaza_of(self.data, ln.plaza_id)
            if plaza is not None:
                total += cost_cents(self.data, plaza, ln.institution, ln.target)
        return total

    def _drop_dearest(self, reach: Influence) -> None:
        priced = []
        for ln in reach.lines:
            plaza = plaza_of(self.data, ln.plaza_id)
            if plaza is not None and ln.target > 0:
                priced.append((cost_cents(self.data, plaza, ln.institution, ln.target), ln.key))
        if priced:
            _cost, (pid, institution) = max(priced)
            self.attempt(SetReach(pid, institution, 0))


@dataclass
class InfluenceReading:
    player: str
    seed: int
    months: int = 0
    status: str = "active"
    dirty_spent: int = 0  # cents credited out of the player's dirty cash
    protection: int = 0  # cents posted to reach
    named: int = 0  # named shipments resolved
    seized: int = 0  # named shipments seized or partly seized
    cases_to_action: int = 0  # player cases that reached the action stage
    convictions: int = 0  # player cases closed convicted or by plea
    turned: int = 0  # lines that turned, counted once each
    exposed: int = 0  # lines lost to exposure
    lines_held: int = 0  # lines with points at the end


def _turned_keys(state: CoreState) -> set[tuple[int, str]]:
    return {ln.key for ln in state.sub(Influence).lines if ln.turned}


def play(data: GameData, player: str, seed: int, years: int) -> InfluenceReading:
    game = (ReachAggressive if player == "reach" else Aggressive)(data, seed)
    r = InfluenceReading(player, seed)
    seen: set[tuple[int, str]] = set()
    resolved: set[int] = set()
    for _ in range(years * 12):
        if not game.active:
            break
        result = game.month()
        r.months += 1
        for entry in result.ledger_entries:
            if entry.entity_id != PLAYER_ORG_ID:
                continue
            for line in entry.lines:
                if line.account == DIRTY_CASH and line.amount < 0:
                    r.dirty_spent -= line.amount
                if line.account == PROTECTION:
                    r.protection += line.amount
        for res in game.state.sub(Logistics).results:
            if res.id not in resolved:
                resolved.add(res.id)
                r.named += 1
                r.seized += res.outcome in SEIZED
        now = _turned_keys(game.state)
        r.turned += len(now - seen)
        seen |= now
        r.exposed += sum(1 for i in result.log_items if i.template == "reach_exposed")
    # The action stage counts actions taken, which the stage index alone misses once closed.
    enf = game.state.sub(Enforcement)
    r.cases_to_action = sum(
        1 for c in enf.cases if c.action_turn >= 0 or c.case.stage_index >= ACTION
    )
    r.convictions = sum(1 for c in enf.cases if c.case.outcome in (CONVICTED, PLEA))
    r.lines_held = sum(1 for ln in game.state.sub(Influence).lines if ln.points > 0)
    r.status = game.state.meta.status
    return r


def _job(job: tuple[str, int, int]) -> InfluenceReading:
    from plaza.loader import game_data

    player, seed, years = job
    return play(game_data(), player, seed, years)


def _seeds(text: str) -> tuple[int, ...]:
    lo, _, hi = text.partition("-")
    return tuple(range(int(lo), int(hi or lo) + 1))


def _mean(values: list[int]) -> float:
    return sum(values) / len(values) if values else 0.0


COST_BAND: Final = (5.0, 12.0)  # tunable-exempt: % of dirty spending (T-M16-1)
RUNNING_BELOW: Final = 2  # tunable-exempt: games active below plain play, of 40 (T-M16-1)
SEIZED_LOWER: Final = 28  # tunable-exempt: paired seeds of 40 (T-M16-2)
CONVICTED_LOWER: Final = 24  # tunable-exempt: paired seeds of 40 (T-M16-3)
EXPOSED_BAND: Final = (1.0, 4.0)  # tunable-exempt: lines a game (T-M16-4)


def _share(r: InfluenceReading) -> float:
    return r.seized / r.named if r.named else 0.0


def judge(readings: list[InfluenceReading]) -> list[tuple[str, str, str]]:
    """(target, reading, verdict) of T-M16-1 to T-M16-4 over the seeds played both ways."""
    plain = {r.seed: r for r in readings if r.player == "aggressive"}
    reach = {r.seed: r for r in readings if r.player == "reach" and r.seed in plain}
    n = len(reach)
    if not n:
        return []

    def need(of_40: int) -> int:
        return -(-of_40 * n // 40)

    spent = sum(r.dirty_spent for r in reach.values())
    cost = 100 * sum(r.protection for r in reach.values()) / spent if spent else 0.0
    active = sum(r.status == "active" for r in reach.values())
    before = sum(plain[s].status == "active" for s in reach)
    seized = sum(_share(r) < _share(plain[s]) for s, r in reach.items())
    convicted = sum(r.convictions < plain[s].convictions for s, r in reach.items())
    exposed = _mean([r.exposed for r in reach.values()])
    ok = (
        COST_BAND[0] <= cost <= COST_BAND[1] and active >= before - RUNNING_BELOW * n // 40,
        seized >= need(SEIZED_LOWER),
        convicted >= need(CONVICTED_LOWER),
        EXPOSED_BAND[0] <= exposed <= EXPOSED_BAND[1],
    )
    text = (
        f"reach {cost:.1f}% of dirty spending (band 5-12%); active {active} against {before}"
        " (at most 2 of 40 below)",
        f"seized share lower on {seized}/{n} (band 28/40)",
        f"convictions lower on {convicted}/{n} (band 24/40)",
        f"{exposed:.2f} lines exposed a game (band 1-4)",
    )
    return [
        (f"T-M16-{i}", t, "met" if good else "miss")
        for i, (t, good) in enumerate(zip(text, ok, strict=True), 1)
    ]


def render(readings: list[InfluenceReading], years: int) -> str:
    by = {p: [r for r in readings if r.player == p] for p in ("aggressive", "reach")}
    rows = []
    for p, rs in by.items():
        spent, prot = sum(r.dirty_spent for r in rs), sum(r.protection for r in rs)
        months = sum(r.months for r in rs) or 1
        rows.append(
            f"| {p} | {len(rs)} | {sum(r.status == 'active' for r in rs)} | "
            f"{100 * prot / spent if spent else 0:.1f}% | "
            f"{sum(r.seized for r in rs) / months:.3f} | "
            f"{_mean([r.seized for r in rs]):.1f} / {_mean([r.named for r in rs]):.1f} | "
            f"{_mean([r.cases_to_action for r in rs]):.2f} | "
            f"{_mean([r.convictions for r in rs]):.2f} | "
            f"{_mean([r.turned for r in rs]):.2f} | {_mean([r.exposed for r in rs]):.2f} | "
            f"{_mean([r.lines_held for r in rs]):.1f} |"
        )
    return "\n".join(
        [
            f"# PL-M16 influence readings ({years} years)",
            "",
            "| player | games | active at the end | T-M16-1 reach / dirty spending | "
            "T-M16-2 seized a month | seized / named a game | T-M16-3 to action a game | "
            "convictions a game | T-M16-4 turned a game | exposed a game | lines held at the end |",
            "|---|---|---|---|---|---|---|---|---|---|---|",
            *rows,
            "",
            "| target | reading | verdict |",
            "|---|---|---|",
            *(f"| {t} | {text} | {v} |" for t, text, v in judge(readings)),
            "",
        ]
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seeds", default="1-40")
    ap.add_argument("--years", type=int, default=10)
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    ap.add_argument("--out", default="influence-readings")
    args = ap.parse_args(argv)
    jobs = [(p, s, args.years) for s in _seeds(args.seeds) for p in ("aggressive", "reach")]
    with ProcessPoolExecutor(args.jobs) as pool:
        readings = sorted(pool.map(_job, jobs), key=lambda r: (r.player, r.seed))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "influence.json").write_text(json.dumps([asdict(r) for r in readings], indent=1))
    text = render(readings, args.years)
    (out / "influence.md").write_text(text)
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

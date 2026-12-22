"""PL-M19's exit readings (T-M19-1 to T-M19-4): how often each reference strategy, plain and
with the exit overlay, and `launderer-to-exit` make a lawful exit by December 2035.

Readings for PL-M20, not targets. Each game is written as its own file under `--out`, so the
run may be split into parts and stopped; a game already there is not played again.

    uv run python -m plaza.balance.exit_readings --players launderer-to-exit --seeds 1-20
    uv run python -m plaza.balance.exit_readings --render
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass
from pathlib import Path
from statistics import median
from typing import Any, Final

from plaza.balance.exit_reference import EXIT_PLAYERS
from plaza.balance.strategies import STRATEGIES
from plaza.sim.data_models import GameData
from plaza.sim.legitimacy.factors import year_of
from plaza.sim.legitimacy.rules import conditions, group_value_cents
from plaza.sim.legitimacy.score import score, wealth_retained_cents
from plaza.sim.legitimacy.state import Legitimacy
from plaza.sim.state import LAWFUL_EXIT

MONTHS: Final = 360  # tunable-exempt: the standard campaign
PLAIN: Final = ("cautious", "aggressive", "launderer", "warlord", "importer")
PLAYERS: Final = (*PLAIN, *(f"{p}/exit" for p in PLAIN), "launderer-to-exit")


@dataclass(frozen=True, slots=True)
class ExitReading:
    player: str
    seed: int
    status: str
    end_year: int
    declared: int
    causes: tuple[str, ...]  # of the failed reviews, one entry a broken condition
    unmet: tuple[str, ...]  # conditions unmet when the campaign ended without an exit
    traces: int
    retained_cents: int
    group_cents: int
    points: dict[str, int]


def play(data: GameData, player: str, seed: int, months: int = MONTHS) -> ExitReading:
    make: Any = EXIT_PLAYERS.get(player) or STRATEGIES[player]
    game = make(data, seed)
    for _ in range(months):
        if not game.active:
            break
        game.month()
    state, group = game.state, game.state.sub(Legitimacy)
    exited = state.meta.status == LAWFUL_EXIT
    return ExitReading(
        player=player,
        seed=seed,
        status=state.meta.status,
        end_year=year_of(state) if exited or state.turn < months else 2035,
        declared=len(group.attempts) + int(group.in_review),
        causes=tuple(c for a in group.attempts if a.outcome == "failed" for c in a.causes),
        unmet=() if exited else tuple(c.key for c in conditions(state, data) if not c.met),
        traces=sum(1 for i in game.log if i.template == "business_traced"),
        retained_cents=wealth_retained_cents(state, game.balances),
        group_cents=group_value_cents(state),
        points={x.key: x.points for x in score(state, data, game.balances).lines},
    )


def _job(job: tuple[str, int, str]) -> None:
    from plaza.loader import game_data

    player, seed, out = job
    path = _path(Path(out), player, seed)
    part = path.with_suffix(".part")
    part.write_text(json.dumps(asdict(play(game_data(), player, seed)), indent=1), "utf-8")
    part.rename(path)


def _path(out: Path, player: str, seed: int) -> Path:
    return out / f"{player.replace('/', '+')}-{seed:02d}.json"


def _counts(items: list[str]) -> str:
    return ", ".join(f"{k} {n}" for k, n in Counter(items).most_common()) or "-"


def _money(cents: float) -> str:
    return f"${cents / 100:,.0f}"


def render(readings: list[dict[str, Any]]) -> str:
    rows, parts = [], []
    for p in PLAYERS:
        rs = [r for r in readings if r["player"] == p]
        if not rs:
            continue
        out = [r for r in rs if r["status"] == LAWFUL_EXIT]
        years = sorted(r["end_year"] for r in out)
        rows.append(
            f"| {p} | {len(rs)} | {len(out)} | "
            f"{f'{median(years):.0f} ({years[0]}-{years[-1]})' if years else '-'} | "
            f"{sum(r['declared'] for r in rs)} | {_counts([c for r in rs for c in r['causes']])} | "
            f"{_counts([c for r in rs for c in r['unmet']])} | "
            f"{sum(r['traces'] for r in rs) / len(rs):.2f} | "
            f"{_money(median(r['retained_cents'] for r in rs))} | "
            f"{_money(median(r['retained_cents'] for r in out)) if out else '-'} | "
            f"{_counts([r['status'] for r in rs])} |"
        )
        keys = list(rs[0]["points"])
        cells = " | ".join(f"{median(r['points'][k] for r in rs):.0f}" for k in keys)
        total = median(sum(r["points"].values()) for r in rs)
        parts.append((keys, f"| {p} | {total:.0f} | {cells} |"))
    keys = parts[0][0] if parts else []
    return "\n".join(
        [
            "| player | games | lawful exits | median year (range) | declared | "
            "failed reviews, by condition | unmet at the end | traces a game | "
            "median retained, all | median retained, exits | ends |",
            "|" + "---|" * 11,
            *rows,
            "",
            f"| player | median score | {' | '.join(keys)} |",
            "|" + "---|" * (2 + len(keys)),
            *(row for _k, row in parts),
            "",
        ]
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("--players", default=",".join(PLAYERS))
    ap.add_argument("--seeds", default="1-40")
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    ap.add_argument("--out", default="../calibration/exit")
    ap.add_argument("--render", action="store_true", help="only write the table")
    args = ap.parse_args(argv)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    if not args.render:
        lo, _, hi = args.seeds.partition("-")
        jobs = [
            (p, s, str(out))
            for s in range(int(lo), int(hi or lo) + 1)
            for p in args.players.split(",")
            if not _path(out, p, s).exists()
        ]
        with ProcessPoolExecutor(args.jobs) as pool:
            list(pool.map(_job, jobs))
    readings = [json.loads(f.read_text("utf-8")) for f in sorted(out.glob("*.json"))]
    sys.stdout.write(render(readings))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""PL-M15's readings (T-M15-1 to T-M15-5): each reference strategy plain, with the eager
sit-down overlay and with the sparing one, and the council lobbied by word and at sit-downs,
to December 2035.

Readings for PL-M20, not targets. Each game is written as its own file under `--out`, so the
run may be split into parts and stopped; a game already there is not played again.

    uv run python -m plaza.balance.sitdown_readings --seeds 1-10
    uv run python -m plaza.balance.sitdown_readings --render
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass, field
from pathlib import Path
from statistics import mean, median
from typing import Any, Final

from plaza.balance.sitdown_reference import PLAIN, SAT, SITDOWN_PLAYERS, WORD
from plaza.balance.strategies import STRATEGIES
from plaza.sim.conflict_state import Conflict
from plaza.sim.data_models import GameData
from plaza.sim.heat_state import Heat
from plaza.sim.imports_state import Imports
from plaza.sim.logistics import route_terms
from plaza.sim.logistics_state import Logistics
from plaza.sim.sitdowns.state import ABOUT, TRUCE
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.structure import player_person
from plaza.sim.supply_state import Supply

MONTHS: Final = 360  # tunable-exempt: the standard campaign
AT: Final = (240, 360)  # tunable-exempt: December 2025 and December 2035, in months played
BP: Final = 10_000  # tunable-exempt: basis points in one
ENDS: Final = ("agreed", "closed", "walked")
PLAYERS: Final = (*(q for p in PLAIN for q in (p, f"{p}/sitdowns", f"{p}/sparing")), WORD, SAT)


@dataclass(slots=True)
class SitdownReading:
    player: str
    seed: int
    status: str = "active"
    months: int = 0
    held: dict[str, int] = field(default_factory=dict)  # "supplier.agreed" and so on
    truce_months: list[int] = field(default_factory=list)  # agreed at sit-downs
    war_months: int = 0
    supply_cents: int = 0
    supply_lots: int = 0
    import_cents: int = 0
    import_lots: int = 0
    toll_bp: int = 0  # rivals' tolls, summed over the open routes that meet one
    toll_routes: int = 0
    motions_passed: int = 0
    motions_decided: int = 0
    alive: dict[str, bool] = field(default_factory=dict)
    leader_heat_bp: int = 0  # summed over the months played


def _month(r: SitdownReading, game: Any) -> None:
    """One month: the player's moves, what the month opens on, then the month."""
    before = {p.id: p.lots_bought for p in game.state.sub(Imports).producers}
    offers = {o.producer_id: o.price_cents for o in game.state.sub(Imports).offers}
    game.before_turn()
    state, data = game.state, game.data
    for p in state.sub(Imports).producers:
        bought = p.lots_bought - before.get(p.id, 0)
        if bought > 0 and p.id in offers:
            r.import_lots += bought
            r.import_cents += bought * offers[p.id]
    for route in state.sub(Logistics).routes:
        tolls = route_terms(state, data, route.route_id).rival_tolls
        if tolls:
            r.toll_routes += 1
            r.toll_bp += sum(data.balance.logistics.toll_bp * f // BP for _k, _r, f in tolls)
    r.war_months += bool(state.sub(Conflict).wars_of(PLAYER_ORG_ID))
    turn = state.turn
    game.advance()
    state = game.state
    r.months += 1
    for site in state.sub(Supply).sites:
        if site.last_turn == turn:
            r.supply_cents += site.last_supply_cents
            r.supply_lots += site.last_output_lots
    r.leader_heat_bp += state.sub(Heat).value("person", player_person(state))


def play(data: GameData, player: str, seed: int, months: int = MONTHS) -> SitdownReading:
    make: Any = SITDOWN_PLAYERS.get(player) or STRATEGIES[player]
    game = make(data, seed)
    r = SitdownReading(player, seed)
    for n in range(1, months + 1):
        if game.active:
            _month(r, game)
        if n in AT:
            r.alive[str(n)] = game.active or r.months >= n
    r.status = game.state.meta.status
    held: Counter[str] = Counter()
    for item in game.log:
        params, template = dict(item.params), item.template or ""
        end = template.removeprefix("sitdown_")
        if template.startswith("sitdown_") and end in ENDS:
            held[f"{params['about']}.{end}"] += 1
            if params["about"] == TRUCE and end == "agreed":
                r.truce_months.append(int(params["value"]))
        if template.startswith(("council_tribute_", "council_expansion_")):
            r.motions_decided += 1
            r.motions_passed += template.endswith("_passed")
    r.held = dict(sorted(held.items()))
    return r


def _path(out: Path, player: str, seed: int) -> Path:
    return out / f"{player.replace('/', '+')}-{seed:02d}.json"


def _job(job: tuple[str, int, str]) -> None:
    from plaza.loader import game_data

    player, seed, out = job
    path = _path(Path(out), player, seed)
    part = path.with_suffix(".part")
    part.write_text(json.dumps(asdict(play(game_data(), player, seed)), indent=1), "utf-8")
    part.rename(path)


def _per(rs: list[dict[str, Any]], top: str, under: str, scale: float = 1.0) -> float | None:
    """The ratio over every game's months together; None where nothing was counted."""
    n = sum(r[under] for r in rs)
    return sum(r[top] for r in rs) / n * scale if n else None


def _dollars(v: float | None) -> str:
    return "-" if v is None else f"${v:,.0f}"


def render(readings: list[dict[str, Any]]) -> str:
    held, rows = [], []
    for p in PLAYERS:
        rs = [r for r in readings if r["player"] == p]
        if not rs:
            continue
        n = len(rs)
        cells = []
        for about in ABOUT:
            ends = [sum(r["held"].get(f"{about}.{e}", 0) for r in rs) for e in ENDS]
            cells.append("-" if not sum(ends) else f"{sum(ends)}: " + " / ".join(map(str, ends)))
        if any(c != "-" for c in cells):
            held.append(f"| {p} | {' | '.join(cells)} |")
        truces = [m for r in rs for m in r["truce_months"]]
        toll = _per(rs, "toll_bp", "toll_routes", 0.01)
        passed, decided = (sum(r[k] for r in rs) for k in ("motions_passed", "motions_decided"))
        rows.append(
            f"| {p} | {n} | {mean(r['war_months'] for r in rs):.1f} | "
            f"{f'{median(truces):.0f} ({len(truces)})' if truces else '-'} | "
            f"{_dollars(_per(rs, 'supply_cents', 'supply_lots', 0.01))} | "
            f"{_dollars(_per(rs, 'import_cents', 'import_lots', 0.01))} | "
            f"{'-' if toll is None else f'{toll:.2f}%'} | "
            f"{f'{passed}/{decided} ({passed / decided:.0%})' if decided else '-'} | "
            f"{' / '.join(str(sum(r['alive'].get(str(t), False) for r in rs)) for t in AT)} | "
            f"{(_per(rs, 'leader_heat_bp', 'months', 0.01) or 0):.1f} |"
        )
    return "\n".join(
        [
            f"| player | {' | '.join(f'{a}, held: agreed / closed / walked' for a in ABOUT)} |",
            "|" + "---|" * (1 + len(ABOUT)),
            *held,
            "",
            "| player | games | months at war a game | median truce at a sit-down (number) | "
            "supply cost a lot | import price a lot | rivals' toll, of cargo | "
            "December motions passed | alive 2025 / 2035 | leader heat, mean |",
            "|" + "---|" * 10,
            *rows,
            "",
        ]
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("--players", default=",".join(PLAYERS))
    ap.add_argument("--seeds", default="1-40")
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    ap.add_argument("--out", default="../calibration/sitdowns")
    ap.add_argument("--render", action="store_true", help="only write the tables")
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

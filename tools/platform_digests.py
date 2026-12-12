"""Linux and Windows play the same game (PL-M9b; TST M35a's `platform_digests.py`, rewritten for
Plaza: its games, its digests and its sub-states).

`run OUT` plays, in memory on the pure sim, every game in `GAMES` and writes each month's digests
to OUT as JSON: the state's `state_digest`, a digest of the books' balances, and each registered
sub-state's digest (`sub_digests`), so a difference can be named down to the sub-state.
`compare A B` reads two such files (one per platform) and exits 1 at the first month that
differs in any game, naming the game, the turn and what differs; 0 when every month agrees.

    uv run --project backend python tools/platform_digests.py run digests-Linux.json
    uv run --project backend python tools/platform_digests.py run quick.json --quick
    python tools/platform_digests.py compare digests-Linux.json digests-Windows.json

The games (brief PL-M9b, sub-task 7): seeds 1-3 for 360 empty months, the state cache's games;
and three reference players on seeds 1-3 for 120 months with every system on, the players that
draw the most: PL-M5b's aggressive player, PL-M7b's warlord and PL-M7c's imports player. A game
that ends early (a leader captured with no successor) stops there on both platforms, and its
months are compared as far as they go. `--quick` plays seed 1 for 12 months of each, for
`make check`. `compare` needs only the standard library.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

BACKEND = Path(__file__).resolve().parent.parent / "backend"
SEEDS = (1, 2, 3)  # tunable-exempt: the golden seeds
EMPTY_MONTHS = 360  # tunable-exempt: the campaign, as the state cache plays it
PLAYER_MONTHS = 120  # tunable-exempt: ten years, the v1 horizon
QUICK = (1, 12)  # tunable-exempt: seed and months for --quick

Month = dict[str, Any]


def _books_digest(balances: dict[Any, int]) -> str:
    rows = sorted([list(k), v] for k, v in balances.items())
    return hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()


def _empty(data: Any, seed: int, months: int) -> Iterator[tuple[Any, dict[Any, int]]]:
    """The state cache's game (`tests.support.play`): a new game, then empty months."""
    from simcore.kernel.ledger import apply_entries

    from plaza.sim.books import chart
    from plaza.sim.decisions import Decisions
    from plaza.sim.setup import new_game
    from plaza.sim.streams import rng_factory
    from plaza.sim.turn import advance_turn

    game = new_game(
        name=f"s{seed}",
        master_seed=seed,
        org_name="The Organisation",
        leader_name="The Leader",
        background="smuggler",
        scenario_id=data.scenarios.default_scenario,
        difficulty=data.scenarios.default_difficulty,
        ironman=False,
        data=data,
    )
    state, rng = game.state, rng_factory(seed)
    balances = apply_entries({}, game.ledger_entries, chart(data))
    for _ in range(months):
        if state.meta.status != "active":
            return
        result = advance_turn(state, Decisions(), rng, data, balances)
        state, balances = result.new_state, dict(result.balances)
        yield state, balances


def _player(make: Callable[[Any, int], Any]) -> Callable[[Any, int, int], Iterator[Any]]:
    def months_of(data: Any, seed: int, months: int) -> Iterator[tuple[Any, dict[Any, int]]]:
        game = make(data, seed)
        for _ in range(months):
            if game.state.meta.status != "active":
                return
            game.month()
            yield game.state, game.balances

    return months_of


def games() -> dict[str, tuple[Callable[[Any, int, int], Iterator[Any]], int]]:
    """Each game's name, how to play it and its months."""
    from tests.agency_reference import AggressiveGame
    from tests.imports_reference import ImportsGame
    from tests.rivals_reference import WarlordGame

    return {
        "empty": (_empty, EMPTY_MONTHS),
        "agency_aggressive": (_player(AggressiveGame), PLAYER_MONTHS),
        "warlord_7b": (_player(WarlordGame), PLAYER_MONTHS),
        "imports": (_player(ImportsGame), PLAYER_MONTHS),
    }


def play_all(quick: bool = False) -> dict[str, list[Month]]:
    from simcore.state import state_digest, sub_digests

    from plaza.loader import game_data

    data = game_data()
    out: dict[str, list[Month]] = {}
    seeds = (QUICK[0],) if quick else SEEDS
    for name, (play, months) in games().items():
        for seed in seeds:
            rows = []
            for state, balances in play(data, seed, QUICK[1] if quick else months):
                rows.append(
                    {
                        "turn": state.turn,
                        "state": state_digest(state),
                        "books": _books_digest(balances),
                        "subs": sub_digests(state),
                    }
                )
            out[f"{name}/{seed}"] = rows
    return out


def first_difference(a: dict[str, list[Month]], b: dict[str, list[Month]]) -> list[str]:
    """One line per game that differs, at its first differing month; empty when all agree."""
    out = []
    for game in sorted(set(a) | set(b)):
        if game not in a or game not in b:
            out.append(f"{game}: played on one platform only")
            continue
        ma, mb = a[game], b[game]
        for i, (x, y) in enumerate(zip(ma, mb, strict=False)):
            if x == y:
                continue
            what = [k for k in ("turn", "state", "books") if x.get(k) != y.get(k)]
            subs_a, subs_b = x.get("subs", {}), y.get("subs", {})
            subs = sorted(k for k in set(subs_a) | set(subs_b) if subs_a.get(k) != subs_b.get(k))
            out.append(
                f"{game}: month {i + 1} (turn {x.get('turn')}) differs in "
                + ", ".join(what + [f"sub-state {s}" for s in subs])
            )
            break
        else:
            if len(ma) != len(mb):
                out.append(f"{game}: {len(ma)} months against {len(mb)} (the game ended apart)")
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="play every game and write its digests")
    run.add_argument("out", type=Path)
    run.add_argument("--quick", action="store_true", help="seed 1, 12 months of each game")
    cmp = sub.add_parser("compare", help="compare two platforms' digests")
    cmp.add_argument("a", type=Path)
    cmp.add_argument("b", type=Path)
    args = parser.parse_args(argv)

    if args.command == "run":
        os.environ.setdefault("PLAZA_LLM_ADAPTER", "templates")
        sys.path.insert(0, str(BACKEND))
        played = play_all(quick=args.quick)
        args.out.write_text(json.dumps(played, sort_keys=True) + "\n", encoding="utf-8")
        months = sum(len(m) for m in played.values())
        print(f"{len(played)} games, {months} months written to {args.out}")
        return 0

    a = json.loads(args.a.read_text(encoding="utf-8"))
    b = json.loads(args.b.read_text(encoding="utf-8"))
    found = first_difference(a, b)
    for line in found:
        print(line)
    months = sum(len(m) for m in a.values())
    print(
        f"{args.a.name} and {args.b.name}: every month of {len(a)} games agrees ({months} months)"
        if not found
        else f"{len(found)} of {len(set(a) | set(b))} games differ"
    )
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())

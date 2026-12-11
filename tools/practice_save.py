"""Practice saves for Reece's playtests (PL-M5c; a tool, not a game feature).

Plays a scenario's reference player forward through the real save path (every action through
`saves.run_action`, every month through `saves.run_turn`), stops at the scenario's position
and leaves an ordinary save in the save folder, shown in the game's Load screen. The players
and positions live in `backend/tests/practice.py`; `docs/playtest.md` describes each one.

    uv run --project backend python tools/practice_save.py <scenario> <name> [--replace]
    uv run --project backend python tools/practice_save.py --list
    uv run --project backend python tools/practice_save.py --all [--replace]
    make practice-saves          # every scenario, named after itself, replacing old ones

`--all` (PL-M9a) builds every scenario in order, each under its own key, and stops at the first
failure; it replaces the Makefile's shell loop, which Windows' make ran through cmd.exe.

An existing save of the same name is refused unless `--replace` (Reece, question 5). The save
folder is the API's (`PLAZA_SAVE_DIR`, default `saves/`) unless `--save-dir` is given. No LLM
call is made (`PLAZA_LLM_ADAPTER=templates`). The printout shows only what the game's screens
show.
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent / "backend"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("scenario", nargs="?", help="pt-start, pt-growth, pt-heat, ...")
    parser.add_argument("name", nargs="?", help="the save's name (its slug)")
    parser.add_argument("--save-dir", type=Path, default=None, help="default: the API's")
    parser.add_argument("--replace", action="store_true", help="replace a save of that name")
    parser.add_argument("--list", action="store_true", help="name the scenarios")
    parser.add_argument(
        "--all", action="store_true", help="build every scenario under its own name"
    )
    args = parser.parse_args(argv)
    os.environ.setdefault("PLAZA_LLM_ADAPTER", "templates")
    sys.path.insert(0, str(BACKEND))

    from plaza.config import Settings
    from tests.practice import SCENARIOS

    if args.all:
        if args.scenario is not None or args.name is not None or args.list:
            print("--all builds every scenario under its own name: give no scenario or name")
            return 2
        save_dir = (args.save_dir or Settings().resolved_save_dir()).resolve()
        for key in SCENARIOS:
            code = build_one(key, key, save_dir, replace=args.replace)
            if code != 0:
                print(f"stopped at {key}: the scenarios after it were not built")
                return code
        return 0
    if args.list or args.scenario is None:
        for scenario in SCENARIOS.values():
            print(f"{scenario.key:12} {scenario.summary}")
        return 0 if args.list else 2
    if args.scenario not in SCENARIOS:
        print(f"no scenario {args.scenario!r}; scenarios: {', '.join(SCENARIOS)}")
        return 2
    if args.name is None:
        print("give the save a name, for example the scenario's own")
        return 2
    save_dir = (args.save_dir or Settings().resolved_save_dir()).resolve()
    return build_one(args.scenario, args.name, save_dir, replace=args.replace)


def build_one(key: str, name: str, save_dir: Path, *, replace: bool) -> int:
    """Build scenario `key` as the save `name`, print its path and position; 0, or 1 when the
    name is in use or the position is not reached."""
    from plaza.db import saves
    from plaza.loader import game_data
    from tests.practice import PositionNotReachedError, build, describe

    started = time.perf_counter()
    try:
        path, seed = build(key, game_data(), save_dir, name, replace=replace)
    except saves.SaveExistsError as exc:
        print(f"{exc}; pass --replace to replace it")
        return 1
    except PositionNotReachedError as exc:
        print(exc)
        return 1
    state, balances = saves.read_state(path)
    print(path)
    print(f"{key} (seed {seed}, {time.perf_counter() - started:.0f} s)")
    for line in describe(state, game_data(), balances):
        print(f"  {line}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

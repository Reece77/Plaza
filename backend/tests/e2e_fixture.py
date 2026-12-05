"""PL-M3c: the e2e fixture save at stage 2 with a named result (`e2e/m3c.spec.ts`).

PL-M3a.1's load player in the pure sim, played until the first month that ends with a named
shipment's result, then written into a new save by the reference writer, as the timing
fixture is. Run `uv run python -m tests.e2e_fixture <save dir> <slug>`.
"""

from __future__ import annotations

import sys
from pathlib import Path

from simcore_db.turns import run_in_transaction
from sqlalchemy.orm import Session

from plaza.db import saves
from plaza.db.state_io import insert_new, write_log
from plaza.loader import game_data
from plaza.sim.logistics_state import Logistics
from tests.load import PureGame

SEED = 1  # tunable-exempt: the fixture's seed
LIMIT = 240  # tunable-exempt: months to look for a named result before giving up


def build(save_dir: Path, slug: str) -> Path:
    data = game_data()
    game = PureGame(data, SEED)
    for _ in range(LIMIT):
        game.month()
        if game.state.sub(Logistics).results:
            break
    else:
        raise SystemExit("no named result within the limit")
    path = saves.save_path(save_dir, slug)
    save_dir.mkdir(parents=True, exist_ok=True)
    saves.MIGRATOR.upgrade_new(path)

    def persist(session: Session) -> None:
        insert_new(session, game.state, game.entries)
        write_log(session, game.log)

    run_in_transaction(saves._sessions(path), persist)
    return path


if __name__ == "__main__":
    out = build(Path(sys.argv[1]), sys.argv[2])
    sys.stdout.write(f"{out}\n")

"""PL-M3c: the e2e fixture save at stage 2 with a named result (`e2e/m3c.spec.ts`).

PL-M3a.1's load player in the pure sim, played until the first month that ends with a named
shipment's result, then written into a new save by the reference writer, as the timing
fixture is. Run `uv run python -m tests.e2e_fixture <save dir> <slug>`.

PL-M5b: the slug `cases` builds instead PL-M5b's aggressive reference player (seed 1) with a
head of security seated from the first month, played until a discovered case is open and a
suspicion reading has been taken (`e2e/m5b.spec.ts`).
"""

from __future__ import annotations

import sys
from pathlib import Path

from simcore_db.turns import run_in_transaction
from sqlalchemy.orm import Session

from plaza.db import saves
from plaza.db.state_io import insert_new, write_log
from plaza.loader import game_data
from plaza.sim.data_models import GameData
from plaza.sim.logistics_state import Logistics
from plaza.sim.structure import seat_score
from tests.load import PureGame

SEED = 1  # tunable-exempt: the fixture's seed
LIMIT = 240  # tunable-exempt: months to look for a named result before giving up
CASE_LIMIT = 120  # tunable-exempt: months to look for a discovered case (PL-M5b)


def _named(data: GameData) -> PureGame:
    """PL-M3c's fixture, played with the agency disabled (PL-M5b, as PL-M3c's calibration:
    the agency raids the load player's only site by year 6, so no named result would come).
    The save's agency starts on its next month."""
    from tests.support import agency_disabled

    game = PureGame(agency_disabled(data), SEED)
    for _ in range(LIMIT):
        game.month()
        if game.state.sub(Logistics).results:
            return game
    raise SystemExit("no named result within the limit")


def _cases(data: GameData) -> PureGame:
    """PL-M5b: a discovered open case and a suspicion reading."""
    from plaza.sim.agency_state import Enforcement
    from plaza.sim.members import Members
    from plaza.sim.org_actions import AppointSeat
    from plaza.sim.state import PLAYER_ORG_ID
    from plaza.sim.structure import HEAD_OF_SECURITY, root_leader
    from tests.agency_reference import AggressiveGame

    game = AggressiveGame(data, SEED)
    for _ in range(CASE_LIMIT):
        if seat_score(game.state, data, HEAD_OF_SECURITY) is None:
            leader = root_leader(game.state)
            for pid in game.state.sub(Members).active_ids(PLAYER_ORG_ID):
                if pid != leader:
                    before = game.state
                    game.state = game._try(game.state, AppointSeat(HEAD_OF_SECURITY, pid))
                    if game.state is not before:
                        break
        game.month()
        enf = game.state.sub(Enforcement)
        if any(c.open and c.discovered for c in enf.cases) and enf.suspicions:
            return game
    raise SystemExit("no discovered case within the limit")


def build(save_dir: Path, slug: str) -> Path:
    data = game_data()
    game = _cases(data) if slug == "cases" else _named(data)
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

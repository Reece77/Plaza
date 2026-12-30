"""PL-M9d: the game-over fixture save for "what brought us down" (`e2e/m9d.spec.ts`).

The scenario builder's moves (`plaza.presentation.starts.Builder`, through the ordinary save
path) with heavy tax in every held plaza each January (PL-M5b's aggressive player,
`tests/agency_reference.py` at `dd9abc6`, copied rather than imported: PL-M9c is rebuilding the
reference players), no successor named, and a headcount of 90. On seed `SEED` the agency's cases
take the leader into custody and no successor can be found in October 2013 (month 93): the
game ends. About a minute and a half. PL-M10 re-pinned the seed from 3 (which
ended in August 2017 before PL-M10's balance and no longer ends within `LIMIT`); PL-M10c's rule
fixes moved seed 9's end from October 2013 to August 2014, and PL-M20a's balance moved it back. Run
`uv run python -m tests.presentation_fixture <save dir> <slug>`.
"""

from __future__ import annotations

import sys
from pathlib import Path

from plaza.config import get_settings
from plaza.db import saves
from plaza.loader import game_data
from plaza.presentation.data import Start
from plaza.presentation.starts import Builder, remove_save
from plaza.sim.data_models import GameData
from plaza.sim.state import is_active
from plaza.sim.territory_actions import SetTaxLevel
from plaza.sim.territory_state import Territory

SEED = 9  # tunable-exempt: the fixture's seed (its game ends in month 93; 3 before PL-M10)
LIMIT = 240  # tunable-exempt: months to play before giving up
HEADCOUNT = 90  # tunable-exempt: the builder's recruiting target
TAX_MONTH = 12  # tunable-exempt: heavy tax each January (tests/agency_reference.py)

# The builder reads only what the start names for recruiting; the rest is unused here.
PLAY = Start(
    id="fixture",
    name="Fixture",
    description="The game-over fixture.",
    handover_ym=(2036, 1),
    stage=2,
    recruit_to=HEADCOUNT,
    seed_tries=1,
    seed_step=1,
)


class AggressiveBuilder(Builder):
    """Heavy tax each January; no successor is named."""

    def lieutenant(self) -> None:
        return None

    def month(self) -> None:
        if self.state.turn % TAX_MONTH == 0:
            for hold in self.state.sub(Territory).holds:
                if hold.held:
                    self.act(SetTaxLevel(hold.plaza_id, "heavy"))
        super().month()


def build(save_dir: Path, slug: str, data: GameData | None = None) -> Path:
    data = data or game_data()
    remove_save(save_dir, slug)
    saves.create_save(
        save_dir,
        slug,
        org_name="The Organisation",
        leader_name="The Leader",
        background="smuggler",
        data=data,
        seed=SEED,
    )
    path = saves.open_save(save_dir, slug)
    builder = AggressiveBuilder(path, data, PLAY)
    while builder.state.turn < LIMIT and is_active(builder.state):
        builder.month()
    if builder.state.meta.status != "game_over":
        raise SystemExit(f"no game over within {LIMIT} months")
    return path


if __name__ == "__main__":
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else get_settings().resolved_save_dir()
    out = build(folder, sys.argv[2] if len(sys.argv) > 2 else "ended")
    sys.stdout.write(f"{out}\n")

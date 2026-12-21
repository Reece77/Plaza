"""PL-M18: the campaign-end fixture save for `e2e/m18.spec.ts` (d).

A new standard game on a quiet seed played month by month, through the ordinary save path, to
the end of the standard campaign (December 2035), where the Leader screen offers the dynasty.
About half a minute. Run `uv run python -m tests.leader_fixture <save dir> <slug>`.
"""

from __future__ import annotations

import sys
from pathlib import Path

from plaza.db import saves
from plaza.loader import game_data
from plaza.sim.state import is_active

SEED = 3  # tunable-exempt: a quiet seed (m17.spec.ts (e)); its leader lives to the end
LIMIT = 361  # tunable-exempt: the standard campaign's 360 months, and one to spare


def build(save_dir: Path, slug: str) -> None:
    """Create the save and play it until the standard campaign is complete."""
    data = game_data()
    save_dir.mkdir(parents=True, exist_ok=True)
    path = saves.save_path(save_dir, slug)
    if path.exists():
        path.unlink()
    saves.create_save(
        save_dir,
        slug,
        org_name="Dynasty Org",
        leader_name="Marta Ruiz",
        background="smuggler",
        data=data,
        seed=SEED,
    )
    for _ in range(LIMIT):
        state, _balances = saves.read_state(path)
        if not is_active(state):
            break
        saves.run_turn(path, data)
    state, _balances = saves.read_state(path)
    if is_active(state):
        raise SystemExit(f"the fixture's campaign did not end within {LIMIT} months")


if __name__ == "__main__":
    build(Path(sys.argv[1]), sys.argv[2])

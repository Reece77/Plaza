"""PL-M14: every reader of a loaded save uses its live map (`loader.data_for`), never the base
map by accident. A module of `plaza.api` that reads `game_data()` must be listed here with why."""

from __future__ import annotations

import re
from pathlib import Path

API = Path(__file__).resolve().parents[2] / "plaza" / "api"
# Files allowed to read `game_data()`, and how often: actions, turns and new games (which go
# through `live_data` themselves), and data that names no plaza.
ALLOWED = {
    "agency_routes.py": 1,  # a policy shock's text
    "app.py": 2,  # /api/meta, a new game
    "events_routes.py": 1,  # answering an event (an action)
    "presentation_routes.py": 7,  # starts and recaps: new games, record rows
    "recruitment_api.py": 1,  # an action
}


def test_views_read_the_live_map() -> None:
    found = {}
    for path in sorted(API.glob("*.py")):
        count = len(re.findall(r"\bgame_data\(\)", path.read_text(encoding="utf-8")))
        if count:
            found[path.name] = count
    assert found == ALLOWED

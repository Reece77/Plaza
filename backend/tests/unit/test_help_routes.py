"""PL-M9d sub-task 11: every screen has help. Each route in `frontend/src/App.tsx` (the game's
nested routes under `/game/:slug`, its index the Overview) has an entry in `help.yaml`, and
every entry's path is a route."""

from __future__ import annotations

import re

from plaza.config import REPO_DIR
from plaza.presentation.data import load_presentation
from tests.conftest import DATA_DIR

APP = REPO_DIR / "frontend" / "src" / "App.tsx"
GAME = "/game/:slug"


def routes() -> set[str]:
    out: set[str] = set()
    for line in APP.read_text(encoding="utf-8").splitlines():
        if "<Route" not in line:
            continue
        m = re.search(r'path="([^"]+)"', line)
        if m is None:
            if " index " in f" {line} ":
                out.add(GAME)
            continue
        path = m.group(1)
        out.add(path if path.startswith("/") else f"{GAME}/{path}")
    return out


def test_app_routes_are_read() -> None:
    found = routes()
    assert {"/", "/new", GAME, f"{GAME}/statistics", f"{GAME}/people/:personId"} <= found


def test_every_route_has_help_and_every_entry_is_a_route() -> None:
    helped = {h.path for h in load_presentation(DATA_DIR).help}
    assert routes() - helped == set(), "routes without a help entry"
    assert helped - routes() == set(), "help entries for no route"

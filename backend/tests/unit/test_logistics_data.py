"""PL-M3c sub-task 1: the route catalogue loads, follows the map, keeps to categories with
abstract ratings, and fails at load when it is invalid (TST ADR-0008; ADR PL-0008)."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
import yaml
from simcore.kernel.errors import InvalidDataError

from plaza.loader import load_game_data
from plaza.sim.data_models import GameData

DATA = Path(__file__).resolve().parents[2] / "plaza" / "data"


def test_the_catalogue_follows_the_map(data: GameData) -> None:
    neighbours = data.plazas.neighbours()
    market = set(data.markets.markets[0].plazas)
    assert [r.id for r in data.routes.routes] == list(range(1, 10))
    for route in data.routes.routes:
        head = data.plazas.plaza(route.path[0])
        assert head is not None and head.zone == "producing_region"
        assert route.path[-1] in market
        if not route.direct:
            for a, b in zip(route.path, route.path[1:], strict=False):
                assert b in neighbours[a], (route.key, a, b)


def test_methods_in_v1(data: GameData) -> None:
    """Reece's decision 2: no maritime or semi-submersible route; air is direct; cash only on
    a method that carries it; the start route carries cash home."""
    used = {r.method for r in data.routes.routes}
    assert not used & {"maritime", "semi_submersible"}
    for route in data.routes.routes:
        method = data.routes.method(route.method)
        assert method is not None
        assert route.direct == (route.method == "air")
        assert not route.cash or "cash" in method.carries
    start = data.routes.route(data.balance.logistics.start_route)
    assert start is not None and start.cash and start.method == "cross_border_trucking"


def test_a_route_row_carries_no_free_text() -> None:
    """ADR PL-0008: a route is its name, method, path and flags; nothing describes how."""
    raw = yaml.safe_load((DATA / "routes.yaml").read_text(encoding="utf-8"))
    allowed = {"id", "key", "name", "method", "path", "cash", "direct"}
    for row in raw["routes"]:
        assert set(row) <= allowed, row


def test_stage_follows_headcount(data: GameData) -> None:
    lb = data.balance.logistics
    assert [lb.stage_of(n) for n in (1, 19, 20, 59, 60, 199, 200)] == [1, 1, 2, 2, 3, 3, 4]
    assert lb.named_threshold.cargo_cents[0] is None


@pytest.mark.parametrize(
    ("file", "old", "new"),
    [
        (
            "routes.yaml",
            "path: [sierra_sinaloa, sierra_chihuahua, chihuahua",
            "path: [sierra_sinaloa, chihuahua, sierra_chihuahua",
        ),  # no edge
        ("routes.yaml", "path: [culiacan, phoenix_west]", "path: [culiacan, hermosillo]"),
        (
            "routes.yaml",
            "path: [sierra_sinaloa, sierra_chihuahua, chihuahua, ciudad_juarez",
            "path: [chihuahua, ciudad_juarez",
        ),  # the head is not in the producing region
        ("routes.yaml", "method: tunnel, path: [sierra", "method: rowing, path: [sierra"),
        (
            "routes.yaml",
            "cash: false, direct: false }  # [A]\n  - { id: 7",
            "cash: true, direct: false }  # [A]\n  - { id: 7",
        ),  # tunnel carries no cash
        ("routes.yaml", "cash: false, direct: true", "cash: false, direct: false"),
        ("routes.yaml", "{ id: 9, key: cash_run_tucson", "{ id: 8, key: cash_run_tucson"),
        ("balance.yaml", "  start_route: 1 #", "  start_route: 2 #"),  # a tunnel: no cash
        ("balance.yaml", "    courier: 1.0", "    smuggler_pilot: 1.0"),
        ("balance.yaml", "    cash_smuggling: 2\n", ""),
        (
            "balance.yaml",
            "capacity_lots: [20, 60, 150, 300, 600]",
            "capacity_lots: [20, 60, 15, 300, 600]",
        ),
        ("balance.yaml", "stage_members: [20, 60, 200]", "stage_members: [60, 20, 200]"),
        ("balance.yaml", "    delayed_bp: 800", "    delayed_bp: 9000"),
    ],
)
def test_invalid_logistics_data_fails_at_load(
    tmp_path: Path, file: str, old: str, new: str
) -> None:
    folder = tmp_path / "data"
    shutil.copytree(DATA, folder)
    text = (folder / file).read_text(encoding="utf-8")
    assert old in text
    (folder / file).write_text(text.replace(old, new, 1), encoding="utf-8")
    with pytest.raises(InvalidDataError):
        load_game_data(folder)

"""PL-M14b: the markets abroad through the API, a sales cap in one of them, the European agency
beside the FND, and no hidden figure of either market or agency in a response (SC-0008)."""

from __future__ import annotations

import json
import re
from dataclasses import replace
from pathlib import Path

from fastapi.testclient import TestClient
from simcore.state import CoreState

from plaza.api.app import create_app
from plaza.db import saves
from plaza.sim.abroad_state import Abroad
from plaza.sim.data_models import GameData
from tests.unit.test_abroad import EUROPE, everywhere, stocked

NEW = {
    "slug": "ab",
    "org_name": "Org",
    "leader_name": "Ana Reyes",
    "background": "smuggler",
    "seed": 11,
}
HOME = "/api/saves/ab"


def _client() -> TestClient:
    client = TestClient(create_app())
    assert client.post("/api/saves", json=NEW).status_code == 200
    return client


def _sell_everywhere(save_dir: Path) -> Path:
    path = saves.open_save(save_dir, "ab")

    def go(_s: object, state: CoreState) -> CoreState:
        return stocked(everywhere(state), {EUROPE: 300, 2: 300, 3: 300})

    saves.update_state(path, go)
    return path


def test_one_market_until_another_opens(save_dir: Path, data: GameData) -> None:
    client = _client()
    assert len(client.get(f"{HOME}/markets").json()) == 1
    assert client.get(f"{HOME}/agency").json()["abroad"] is None
    cap = {"kind": "set_sell_cap", "product": "cocaine", "lots": 5, "market": "europe"}
    assert client.post(f"{HOME}/actions", json=cap).status_code == 400

    _sell_everywhere(save_dir)
    assert client.post(f"{HOME}/advance").status_code == 200
    markets = {m["key"]: m for m in client.get(f"{HOME}/markets").json()}
    assert len(markets) == 4 and "europe" in markets
    office = client.get(f"{HOME}/agency").json()["abroad"]
    assert office["name"] == "Continental Narcotics Office"
    waiting = client.get(f"{HOME}/shipments").json()["cash_by_market"]
    assert len(waiting) == 4 and sum(w["cents"] > 0 for w in waiting) >= 3

    assert client.post(f"{HOME}/actions", json=cap).status_code == 200
    state, _ = saves.read_state(saves.open_save(save_dir, "ab"))
    assert state.sub(Abroad).sell_caps == ((EUROPE, "cocaine", 5),)


def test_no_hidden_figure_abroad_in_any_response(save_dir: Path, data: GameData) -> None:
    client = _client()
    path = _sell_everywhere(save_dir)
    assert client.post(f"{HOME}/advance").status_code == 200

    def odd(_s: object, state: CoreState) -> CoreState:
        abroad = state.sub(Abroad)
        assert abroad.agency is not None
        agency = replace(abroad.agency, budget_c=8_917, pressure_bp=2_953)
        return state.with_sub(replace(abroad, agency=agency))

    saves.update_state(path, odd)
    keys = ("supplied_bp", "budget_c", "pressure_bp", "utility_bp", "true_odds")
    for url in ("agency", "cases", "markets", "shipments", "world", "map", "rivals", "state"):
        text = client.get(f"{HOME}/{url}").text
        numbers = set(re.findall(r"-?\d+", text))
        assert not {"8917", "2953"} & numbers, url
        assert not [k for k in keys if k in text.lower()], url
    for market in client.get(f"{HOME}/markets").json():
        for row in market["products"]:  # what no named seller meets has no name or share
            assert "background" not in json.dumps(row).lower()

"""PL-M5a: heat through the API and the save. A save played a year through the API serves the
Heat screen, every Explain, the Overview's bands, the map's plaza and route bands and the
Person band; refusals are 404 or 422. No response carries an exact heat value: every number a
heat response serves is an id or a share in 5% steps, and no record's or the organisation's
true value appears, in basis points or in points, in any response (SC-0008)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from plaza.api.app import create_app
from plaza.db import saves
from plaza.sim.data_models import GameData
from plaza.sim.heat_state import Heat
from tests.integration.test_api_people import HIDDEN_WORDS
from tests.support import make_save

SLUG = "ht"
BANDS = {"low", "raised", "high", "severe", "extreme"}
ID_KEYS = {"id", "plaza_id"}


def _played(save_dir: Path, data: GameData, months: int = 12) -> TestClient:
    make_save(save_dir, data, slug=SLUG, seed=3)
    client = TestClient(create_app())
    for _ in range(months):
        assert client.post(f"/api/saves/{SLUG}/advance").status_code == 200
    return client


def _numbers(node: Any, key: str = "") -> list[tuple[str, float]]:
    if isinstance(node, dict):
        return [x for k, v in node.items() for x in _numbers(v, k)]
    if isinstance(node, list):
        return [x for v in node for x in _numbers(v, key)]
    if isinstance(node, bool) or not isinstance(node, int | float):
        return []
    return [(key, node)]


def test_heat_through_the_api(save_dir: Path, data: GameData) -> None:
    client = _played(save_dir, data)
    heat = client.get(f"/api/saves/{SLUG}/heat").json()
    assert heat["organisation"]["band"] in BANDS
    assert heat["sites"] and heat["routes"] and heat["people"] and heat["plazas"]
    for row in heat["people"] + heat["sites"] + heat["routes"]:
        assert row["band"] in BANDS and row["month"] in {"rising", "steady", "falling"}
        ex = client.get(f"/api/saves/{SLUG}/heat/explain/{row['level']}/{row['id']}").json()
        assert ex == row
        if ex["shares"]:
            assert 90 <= sum(s["pct"] for s in ex["shares"]) <= 110
    org = client.get(f"/api/saves/{SLUG}/heat/explain/organisation").json()
    assert org["band"] == heat["organisation"]["band"] and org["hottest"]
    press = client.get(f"/api/saves/{SLUG}/heat/explain/press").json()
    assert press["level"] == "press"
    plaza = heat["plazas"][0]
    assert client.get(f"/api/saves/{SLUG}/heat/explain/plaza/{plaza['plaza_id']}").json() == plaza

    state = client.get(f"/api/saves/{SLUG}/state").json()
    assert state["heat_band"] == heat["organisation"]["band"]
    assert state["press_band"] == heat["press"]["band"]
    world = client.get(f"/api/saves/{SLUG}/map").json()
    banded = {p["id"]: p["heat_band"] for p in world["plazas"] if p["heat_band"]}
    assert banded == {p["plaza_id"]: p["band"] for p in heat["plazas"]}
    assert [r["heat_band"] for r in world["routes"] if r["open"]] == [
        r["band"] for r in heat["routes"]
    ]
    person = client.get(f"/api/saves/{SLUG}/people/{heat['people'][0]['id']}").json()
    assert person["heat_band"] == heat["people"][0]["band"]

    for url, status in (
        (f"/api/saves/{SLUG}/heat/explain/site/99", 404),
        (f"/api/saves/{SLUG}/heat/explain/plaza/999", 404),
        (f"/api/saves/{SLUG}/heat/explain/planet/1", 422),
    ):
        assert client.get(url).status_code == status, url


def test_no_exact_heat_value_in_any_response(save_dir: Path, data: GameData) -> None:
    client = _played(save_dir, data)
    heat = client.get(f"/api/saves/{SLUG}/heat").json()
    served = [json.dumps(heat)]
    rows = heat["people"] + heat["sites"] + heat["routes"]
    served += [
        client.get(f"/api/saves/{SLUG}/heat/explain/{r['level']}/{r['id']}").text for r in rows
    ]
    served += [
        client.get(f"/api/saves/{SLUG}/heat/explain/organisation").text,
        client.get(f"/api/saves/{SLUG}/heat/explain/press").text,
        *(
            client.get(f"/api/saves/{SLUG}/heat/explain/plaza/{p['plaza_id']}").text
            for p in heat["plazas"]
        ),
    ]
    # Every number a heat response serves is an id or a share in 5% steps.
    for text in served:
        for key, value in _numbers(json.loads(text)):
            assert key in ID_KEYS or (key == "pct" and value % 5 == 0), (key, value)
    others = [
        client.get(f"/api/saves/{SLUG}/state").text,
        client.get(f"/api/saves/{SLUG}/map").text,
        client.get(f"/api/saves/{SLUG}/routes").text,
        client.get(f"/api/saves/{SLUG}/events").text,
        *(client.get(f"/api/saves/{SLUG}/people/{r['id']}").text for r in heat["people"]),
    ]
    lowered = "\n".join(served + others).lower()
    for word in (*HIDDEN_WORDS, "org_bp", "mean_bp", "prev_bp", "added_bp"):
        assert word not in lowered, word
    # No true value, in basis points or in points, appears in a heat response or a heat field.
    state, _ = saves.read_state(saves.open_save(save_dir, SLUG))
    h = state.sub(Heat)
    values = [r.value() for r in h.records] + [h.org_bp]
    heat_text = "\n".join(served)
    numbers = set(re.findall(r"-?\d+(?:\.\d+)?", heat_text))
    for v in values:
        if v % 5 == 0 and v <= 100:
            continue  # indistinguishable from a share or an id
        for shown in (str(v), f"{v / 100:.1f}", f"{v / 100:.2f}"):
            assert shown not in numbers, (v, shown)

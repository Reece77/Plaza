"""PL-M7a: rivals through the API and the save. A save played thirteen months (through one
December) serves the Rivals table, each organisation's page, World news (filtered), History,
the map's holders and the Markets' rivals' share; an unknown rival is 404. No response
carries a rival's hidden values: true strength, cash, heat, morale, intel, personality
weights, a figure's leadership or confidence, nor a member's poachability (SC-0008)."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from plaza.api.app import create_app
from plaza.db import saves
from plaza.sim.data_models import GameData
from plaza.sim.rivals_state import Rivals
from plaza.sim.state import PLAYER_ORG_ID
from tests.support import make_save

SLUG = "rv"
BANDS = {"weak", "fair", "strong", "dominant"}
HIDDEN_KEYS = (
    "heat_bp",
    "morale",
    "intel",
    "confidence",
    "weights",
    "poachability",
    "last_profit",
    "last_costs",
    "pending",
    "offered",
    "last_sold",
    "security",
)


def _played(save_dir: Path, data: GameData, months: int = 13) -> TestClient:
    make_save(save_dir, data, slug=SLUG, seed=3)
    client = TestClient(create_app())
    for _ in range(months):
        assert client.post(f"/api/saves/{SLUG}/advance").status_code == 200
    return client


def test_rivals_through_the_api(save_dir: Path, data: GameData) -> None:
    client = _played(save_dir, data)
    rivals = client.get(f"/api/saves/{SLUG}/rivals").json()["rivals"]
    assert len(rivals) >= 5
    for r in rivals:
        assert r["strength"]["low"] in BANDS and r["strength"]["high"] in BANDS
        assert r["leader"] and r["products"]
    first = rivals[0]
    page = client.get(f"/api/saves/{SLUG}/rivals/{first['id']}").json()
    assert page["rival"]["name"] == first["name"]
    assert page["figures"][0]["role"] == "leader"
    assert {p["plaza_id"] for p in page["territory"] if not p["claim"]} == set(first["plazas"])
    assert client.get(f"/api/saves/{SLUG}/rivals/999").status_code == 404
    # The map names each rival's plazas.
    world = client.get(f"/api/saves/{SLUG}/map").json()
    by_id = {p["id"]: p for p in world["plazas"]}
    for pid in first["plazas"]:
        assert by_id[pid]["org_kind"] == "rival" and by_id[pid]["org_name"] == first["name"]
    home = by_id[world["home_plaza_id"]]
    assert home["org_kind"] == "player" and home["org_id"] == PLAYER_ORG_ID
    # December's moves in World news, newest first, and filtered.
    news = client.get(f"/api/saves/{SLUG}/news").json()["news"]
    assert news and [n["id"] for n in news] == sorted((n["id"] for n in news), reverse=True)
    one = client.get(f"/api/saves/{SLUG}/news", params={"org_id": news[0]["rival_id"]}).json()
    assert {n["rival_id"] for n in one["news"]} == {news[0]["rival_id"]}
    kind = client.get(f"/api/saves/{SLUG}/news", params={"action": news[0]["action"]}).json()
    assert {n["action"] for n in kind["news"]} == {news[0]["action"]}
    # History: December 2006, the player and every rival.
    history = client.get(f"/api/saves/{SLUG}/history").json()["history"]
    orgs = {h["org_id"] for h in history if h["year"] == 2006}
    assert PLAYER_ORG_ID in orgs and {r["id"] for r in rivals} <= orgs
    # Markets: the rivals' share in 5% steps.
    markets = client.get(f"/api/saves/{SLUG}/markets").json()
    shares = [p["rivals_share_bp"] for m in markets for p in m["products"]]
    assert all(s % 500 == 0 and 0 <= s <= 10_000 for s in shares)
    assert any(s > 0 for s in shares)


def test_no_hidden_rival_value_in_any_response(save_dir: Path, data: GameData) -> None:
    client = _played(save_dir, data)
    rivals = client.get(f"/api/saves/{SLUG}/rivals").json()["rivals"]
    served = [json.dumps(rivals)]
    served += [client.get(f"/api/saves/{SLUG}/rivals/{r['id']}").text for r in rivals]
    served += [
        client.get(f"/api/saves/{SLUG}/news").text,
        client.get(f"/api/saves/{SLUG}/history").text,
    ]
    lowered = "\n".join(served).lower()
    for word in HIDDEN_KEYS:  # as a key: a surname such as Morales is no leak
        assert f'"{word}' not in lowered, word
    saved, _balances = saves.read_state(saves.open_save(save_dir, SLUG))
    served += [
        client.get(f"/api/saves/{SLUG}/map").text,
        client.get(f"/api/saves/{SLUG}/markets").text,
        client.get(f"/api/saves/{SLUG}/state").text,
    ]
    text = "\n".join(served)
    for r in saved.sub(Rivals).rivals:
        # No member count, heat, intel or true holding control is served.
        exact = [r.members, r.heat_bp, *(v for _o, v in r.intel)]
        exact += [h.control_bp for h in r.holdings] + [h.loyalty_bp for h in r.holdings]
        for v in exact:
            if v > 100:  # small numbers are indistinguishable from ids and shares
                assert f": {v}," not in text and f": {v}}}" not in text, v
        for f in r.figures:
            assert f"{f.leadership:.3f}" not in text

"""PL-M18: the Leader and Family API. New game with a lean and a family, the Leader screen's
settings, the family lines, the campaign's length, the owner's temper column, and no hidden
value (an heir's potential or traits, a chance of death) in any response (SC-0008)."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from plaza.api.app import create_app
from plaza.db import saves
from plaza.sim.data_models import GameData
from plaza.sim.family.state import Family
from tests.integration.test_api_people import HIDDEN_WORDS

SLUG = "life"
NEW = {
    "slug": SLUG,
    "org_name": "Org",
    "leader_name": "Ana Reyes",
    "background": "smuggler",
    "seed": 5,
    "lean": "discreet",
    "family": "partner_children",
}
WORDS = (*HIDDEN_WORDS, "chance", "risk_bp", "mult", "potential")


def _client(**changes: object) -> TestClient:
    client = TestClient(create_app())
    out = client.post("/api/saves", json={**NEW, **changes})
    assert out.status_code == 200, out.text
    return client


def _act(client: TestClient, body: dict[str, object], status: int = 200) -> dict[str, object]:
    out = client.post(f"/api/saves/{SLUG}/actions", json=body)
    assert out.status_code == status, out.text
    result: dict[str, object] = out.json()
    return result


def test_new_game_with_a_lean_and_a_family(save_dir: Path, data: GameData) -> None:
    client = _client()
    leader = client.get(f"/api/saves/{SLUG}/leader").json()
    discreet = next(t for t in leader["traits"] if t["key"] == "discreet")
    assert leader["lean"] == "discreet" and discreet["value"] == 40
    assert leader["length"] == "standard" and not leader["at_end"]
    assert leader["energy_left"] == leader["energy_budget"] - leader["family_time"]
    family = client.get(f"/api/saves/{SLUG}/family").json()
    assert family["active"] and family["partner"] is not None
    assert all(h["age"] >= data.balance.family.adult_age for h in family["heirs"])
    bad = TestClient(create_app()).post("/api/saves", json={**NEW, "slug": "x", "lean": "loud"})
    assert bad.status_code == 422


def test_settings_actions_and_refusals(save_dir: Path, data: GameData) -> None:
    client = _client()
    _act(client, {"kind": "set_lifestyle", "level": "modest"})
    _act(client, {"kind": "set_protection", "level": "some"})
    _act(client, {"kind": "set_family_time", "points": 20})
    leader = client.get(f"/api/saves/{SLUG}/leader").json()
    assert (leader["lifestyle"], leader["protection"], leader["family_time"]) == (
        "modest",
        "some",
        20,
    )
    _act(client, {"kind": "rest"}, status=400)
    _act(client, {"kind": "go_to_ground"}, status=400)
    _act(client, {"kind": "end_campaign"}, status=400)
    _act(client, {"kind": "set_family_time", "points": 99}, status=400)
    assert client.post(f"/api/saves/{SLUG}/advance").status_code == 200
    family = client.get(f"/api/saves/{SLUG}/family").json()
    assert family["family_time"] == 20


def test_dynasty_at_new_game_or_before_the_end(save_dir: Path, data: GameData) -> None:
    client = _client(dynasty=True)
    assert client.get(f"/api/saves/{SLUG}/leader").json()["length"] == "dynasty"
    other = TestClient(create_app())
    assert other.post("/api/saves", json={**NEW, "slug": "std"}).status_code == 200
    out = other.post("/api/saves/std/actions", json={"kind": "continue_dynasty"})
    assert out.status_code == 200, out.text
    leader = other.get("/api/saves/std/leader").json()
    assert leader["length"] == "dynasty" and leader["last_month"].endswith("2065")


def test_no_hidden_value_in_any_leader_or_family_response(save_dir: Path, data: GameData) -> None:
    client = _client()
    path = saves.open_save(save_dir, SLUG)
    for _ in range(3):
        assert client.post(f"/api/saves/{SLUG}/advance").status_code == 200
    parts = [
        client.get("/openapi.json").text,
        client.get(f"/api/saves/{SLUG}/leader").text,
        client.get(f"/api/saves/{SLUG}/family").text,
        client.get(f"/api/saves/{SLUG}/state").text,
    ]
    lowered = "\n".join(parts[1:]).lower()
    for word in WORDS:
        assert word not in lowered, word
    state, _ = saves.read_state(path)
    text = " ".join(parts[1:])
    for rel in state.sub(Family).relatives:
        if rel.heir is None:
            continue
        secrets = [*(v for _, v in rel.heir.hidden.items), rel.heir.potential_ability]
        for value in (v for v in secrets if v != round(v, 1)):
            assert repr(value) not in text and f"{value:.2f}" not in text
    assert "relation" not in json.loads(parts[2])  # relatives are never listed raw


def test_the_succession_panel_lists_what_the_council_would_weigh(
    save_dir: Path, data: GameData
) -> None:
    client = _client()
    view = client.get(f"/api/saves/{SLUG}/succession").json()
    assert view["basis"] in ("holders", "rank")
    ratings = [c["rating"] for c in view["candidates"]]
    assert ratings == sorted(ratings, reverse=True)
    assert not any(c["heir"] for c in view["candidates"])  # no heir has joined yet

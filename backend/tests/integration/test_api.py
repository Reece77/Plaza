"""The API: new game, advance, state, saves, Explain and the LLM settings (TestClient)."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from plaza.api.app import create_app
from plaza.sim.data_models import GameData

NEW = {"slug": "api", "org_name": "Org", "leader_name": "Leader", "background": "fixer", "seed": 5}


def test_new_game_advance_state_and_saves(save_dir: Path, data: GameData) -> None:
    client = TestClient(create_app())
    meta = client.get("/api/meta").json()
    assert [d["id"] for d in meta["difficulties"]] == ["lieutenant", "boss", "kingpin"]
    assert len(meta["backgrounds"]) == 5 and meta["default_difficulty"] == "boss"
    created = client.post("/api/saves", json=NEW)
    assert created.status_code == 200, created.text
    body = created.json()
    assert body["date_label"] == "Jan 2006" and body["last_date_label"] == "Dec 2035"
    assert body["dirty_cash_cents"] == data.balance.start.dirty_stake_cents
    assert body["clean_cash_cents"] == 0 and body["ironman"] is False
    assert body["difficulty"] == "boss"
    after = client.post("/api/saves/api/advance").json()
    assert after["turn"] == 1 and after["date_label"] == "Feb 2006"
    assert client.get("/api/saves/api/state").json() == after
    (summary,) = client.get("/api/saves").json()
    assert summary["slug"] == "api" and summary["org_name"] == "Org"


def test_explain_breaks_a_cash_kpi_into_lines(save_dir: Path, data: GameData) -> None:
    client = TestClient(create_app())
    client.post("/api/saves", json=NEW)
    explain = client.get("/api/saves/api/explain/dirty_cash_cents").json()
    assert explain["total_cents"] == data.balance.start.dirty_stake_cents
    assert [ln["memo"] for ln in explain["lines"]] == ["Starting stake"]
    assert client.get("/api/saves/api/explain/clean_cash_cents").json()["lines"] == []
    assert client.get("/api/saves/api/explain/heat").status_code == 404


def test_errors_map_to_statuses(save_dir: Path) -> None:
    client = TestClient(create_app())
    assert client.get("/api/saves/nope/state").status_code == 404
    assert client.post("/api/saves", json={**NEW, "slug": "Bad Name"}).status_code == 400
    assert client.post("/api/saves", json={**NEW, "background": "astronaut"}).status_code == 400
    client.post("/api/saves", json=NEW)
    clash = client.post("/api/saves", json=NEW)
    assert clash.status_code == 409 and clash.json()["code"] == "save_exists"


def test_llm_settings_default_to_templates_and_save(save_dir: Path) -> None:
    client = TestClient(create_app())
    first = client.get("/api/settings/llm").json()
    assert first["adapter"] == "templates" and first["has_key"] is False
    assert first["spent_cents"] == 0 and first["monthly_budget_cents"] == 1000
    saved = client.put(
        "/api/settings/llm", json={"adapter": "claude", "monthly_budget_cents": 500}
    ).json()
    assert saved["adapter"] == "claude" and saved["monthly_budget_cents"] == 500


def test_the_map_serves_plazas_yaml(save_dir: Path, data: GameData) -> None:
    """PL-M0b: the territory map reads plazas.yaml; it is read-only and per save."""
    client = TestClient(create_app())
    assert client.get("/api/saves/api/map").status_code == 404
    client.post("/api/saves", json=NEW)
    body = client.get("/api/saves/api/map").json()
    assert len(body["plazas"]) == len(data.world.plazas) == 56  # PL-M14
    here = [p for p in body["plazas"] if p["region_id"] == 1]
    assert [p["id"] for p in here] == [p.id for p in data.plazas.plazas]  # v1's map
    assert all(p["entered"] == (p["region_id"] == 1) for p in body["plazas"])
    assert len(body["edges"]) == len(data.world.edges)
    assert [z["id"] for z in body["zones"]] == [z.id for z in data.plazas.zones]
    ids = {p["id"] for p in body["plazas"]}
    for edge in body["edges"]:
        assert {edge["a"], edge["b"]} <= ids
    by_id = {p["id"]: p for p in body["plazas"]}
    for edge in body["edges"]:
        assert edge["b"] in by_id[edge["a"]]["neighbours"]
        assert edge["a"] in by_id[edge["b"]]["neighbours"]
    # PL-M3a: each plaza's holder and public values; the start plaza is the only one held.
    assert set(body["plazas"][0]) == {
        "id", "key", "name", "state", "country", "zone", "kind", "lat", "lon", "neighbours",
        "holder", "claim", "contested", "control_bp", "control_target_bp", "loyalty_bp",
        "tax_level", "yield_cents", "upkeep_cents", "patronage_cents", "unit_ids", "members",
        "can_claim", "months_to_held_lo", "months_to_held_hi",
        "site_ids",  # PL-M3b
        "fronts",  # PL-M4
        "holder_id", "holder_name", "no_holder_penalty", "splinter_name",  # PL-M6
        "heat_band",  # PL-M5a
        "org_id", "org_name", "org_kind", "rival_claim_id", "rival_claim_name",  # PL-M7a
        "can_attack",  # PL-M7b
        "region_id", "entered",  # PL-M14
        "zone_name",  # PL-M14b
    }  # fmt: skip
    start = data.plazas.plaza(data.balance.territory.start_plaza)
    assert start is not None and body["home_plaza_id"] == start.id
    held = [p for p in body["plazas"] if p["holder"] == "player"]
    assert [p["id"] for p in held] == [start.id]
    assert held[0]["site_ids"] == [1]  # PL-M3b: the start site
    assert held[0]["control_bp"] == data.balance.territory.start_control_bp
    others = [p for p in here if p["holder"] == "unaligned"]
    assert len(others) == 23 and all(p["control_bp"] is None for p in others)
    assert {p["id"] for p in others if p["can_claim"]} == set(by_id[start.id]["neighbours"])

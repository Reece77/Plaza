"""PL-M3a: the territory API. The live map, a claim through the actions endpoint, Explain,
refusals as HTTP errors with their codes, and the CLI's territory lines."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from plaza.api.app import create_app
from plaza.sim.data_models import GameData
from plaza.sim.territory_data import BP

NEW = {
    "slug": "terr",
    "org_name": "Org",
    "leader_name": "Ana Reyes",
    "background": "enforcer",
    "seed": 9,
}
HOME, CULIACAN, NOGALES = 4, 1, 13


def _act(client: TestClient, body: dict[str, object]) -> dict[str, object]:
    out = client.post("/api/saves/terr/actions", json=body)
    assert out.status_code == 200, out.text
    return out.json()  # type: ignore[no-any-return]


def test_claim_explain_and_refusals_through_the_api(save_dir: Path, data: GameData) -> None:
    client = TestClient(create_app())
    assert client.post("/api/saves", json=NEW).status_code == 200
    _act(client, {"kind": "create_unit", "unit_kind": "crew", "name": "North"})
    for pid in (8, 9, 2):
        _act(client, {"kind": "move_member", "person_id": pid, "unit_id": 1})
    said = _act(client, {"kind": "assign_unit", "unit_id": 1, "plaza_id": CULIACAN})
    assert said["messages"] == ["North has started a claim on Culiacán."]
    plazas = {p["id"]: p for p in client.get("/api/saves/terr/map").json()["plazas"]}
    claim = plazas[CULIACAN]
    assert claim["holder"] == "player" and claim["claim"] and claim["contested"]
    assert claim["control_bp"] == data.balance.territory.claim_control_bp
    assert claim["unit_ids"] == [1] and claim["members"] == 3
    assert claim["months_to_held_lo"] is not None
    assert plazas[HOME]["members"] == 6

    ex = client.get(f"/api/saves/terr/plazas/{CULIACAN}/explain/control").json()
    assert sum(line["value"] for line in ex["lines"]) == ex["total"] == claim["control_target_bp"]
    assert any(n["label"].startswith("Months to held") for n in ex["notes"])
    ey = client.get(f"/api/saves/terr/plazas/{HOME}/explain/yield").json()
    base, level, control, contested = (line["value"] for line in ey["lines"])
    assert ey["total"] == base * level * control * contested // BP**3

    bad = client.post(
        "/api/saves/terr/actions", json={"kind": "assign_unit", "unit_id": 1, "plaza_id": NOGALES}
    )
    assert bad.status_code == 400 and bad.json()["code"] == "territory_rule"
    missing = client.get(f"/api/saves/terr/plazas/{NOGALES}/explain/control")
    assert missing.status_code == 404 and missing.json()["code"] == "plaza_not_found"

    _act(
        client,
        {
            "kind": "set_plaza_spending",
            "plaza_id": HOME,
            "upkeep_cents": 20_000,
            "patronage_cents": 0,
        },
    )
    _act(client, {"kind": "set_tax_level", "plaza_id": HOME, "level": "light"})
    client.post("/api/saves/terr/advance")
    home = {p["id"]: p for p in client.get("/api/saves/terr/map").json()["plazas"]}[HOME]
    assert home["tax_level"] == "light" and home["upkeep_cents"] == 20_000
    assert home["yield_cents"] > 0
    state = client.get("/api/saves/terr/state").json()
    assert state["turn"] == 1

    person = client.get("/api/saves/terr/people/8").json()
    fam = {r["key"]: r for r in person["familiarity"]}
    assert len(fam) == 24 and fam["culiacan"]["label"] == "Culiacán"

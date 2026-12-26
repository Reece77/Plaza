"""The People and Person API (PL-M1a sub-task 8) and the hidden-value guarantee over a full
API dump (sub-task 6; SC-0008; questions 10): informant risk, potential, the other hidden
traits and unrevealed tags appear in no response."""

from __future__ import annotations

import json
import warnings
from pathlib import Path

from fastapi.testclient import TestClient

from plaza.api.app import create_app
from plaza.db import saves
from plaza.sim.data_models import GameData
from plaza.sim.members import Members

NEW = {
    "slug": "ppl",
    "org_name": "Org",
    "leader_name": "Ana Reyes",
    "background": "accountant",
    "seed": 8,
    "leader_age": 40,
}
HIDDEN_WORDS = (
    "informant",
    "hidden",
    "potential_ability",
    "poachability",
    "burnout_risk",
    "big_moments",
    "consistency",
    "portability",
)


def test_people_and_person(save_dir: Path, data: GameData) -> None:
    client = TestClient(create_app())
    state = client.post("/api/saves", json=NEW).json()
    crew = len(data.balance.members.start_crew)
    assert state["members"] == 1 + crew
    roster = client.get("/api/saves/ppl/people").json()
    assert len(roster) == 1 + crew
    leader = roster[0]
    assert leader["is_leader"] and leader["first_name"] == "Ana" and leader["age"] == 40
    assert leader["role_label"] == "Leader" and leader["start_date_label"] == "Jan 2006"
    assert leader["loyalty"]["lo"] == leader["loyalty"]["hi"]
    member = client.get(f"/api/saves/ppl/people/{roster[1]['id']}").json()
    assert member["summary"] == roster[1]
    assert [s["key"] for s in member["skills"]] == [s.key for s in data.skills.skills]
    assert all(1 <= r["lo"] <= r["hi"] <= 20 for r in member["skills"] + member["personality"])
    assert member["interests"] == [] and member["work_style"] is None  # profile not revealed
    leader_detail = client.get(f"/api/saves/ppl/people/{leader['id']}").json()
    assert leader_detail["interests"] and leader_detail["work_style"]
    finance = next(s for s in leader_detail["skills"] if s["key"] == "finance")
    assert finance["lo"] == finance["hi"]


def test_people_errors(save_dir: Path) -> None:
    client = TestClient(create_app())
    assert client.get("/api/saves/nope/people").status_code == 404
    bad_age = client.post("/api/saves", json={**NEW, "leader_age": 60})
    assert bad_age.status_code == 400 and bad_age.json()["code"] == "invalid_leader_age"
    client.post("/api/saves", json=NEW)
    missing = client.get("/api/saves/ppl/people/999")
    assert missing.status_code == 404 and missing.json()["code"] == "person_not_found"


def test_no_hidden_value_in_any_response(save_dir: Path, data: GameData) -> None:
    client = TestClient(create_app())
    client.post("/api/saves", json=NEW)
    for _ in range(24):
        client.post("/api/saves/ppl/advance")
    dump_parts = [
        client.get("/openapi.json").text,
        client.get("/api/meta").text,
        client.get("/api/saves").text,
        client.get("/api/saves/ppl/state").text,
        client.get("/api/saves/ppl/people").text,
        client.get("/api/saves/ppl/organisation").text,  # PL-M2
        client.get("/api/saves/ppl/seats").text,
        client.get("/api/saves/ppl/map").text,  # PL-M3a
        client.get("/api/saves/ppl/plazas/4/explain/control").text,
        client.get("/api/saves/ppl/plazas/4/explain/yield").text,
    ]
    roster = client.get("/api/saves/ppl/people").json()
    dump_parts += [client.get(f"/api/saves/ppl/people/{m['id']}").text for m in roster]
    dump = "\n".join(dump_parts)
    lowered = dump.lower()
    for word in HIDDEN_WORDS:
        assert word not in lowered, word
    state, _ = saves.read_state(saves.open_save(save_dir, "ppl"))
    text = " ".join(json.dumps(json.loads(p)) for p in dump_parts[1:])
    for person in state.sub(Members).people:
        secrets = [*(v for _, v in person.hidden.items), person.potential_ability]
        # a clamped or whole value (1.0, 20.0) is indistinguishable from a shown one
        for value in (v for v in secrets if v != round(v, 1)):
            assert repr(value) not in text
            assert f"{value:.6f}" not in text
        assert not person.tags  # no tags yet; any would be checked as unrevealed here


def test_every_operation_id_is_served_once_however_many_apps_are_made() -> None:
    """PL-M19c: org_routes shared one router between apps, so each app after the first served
    its two routes twice and the schema's export warned of duplicate operation ids."""
    create_app()
    app = create_app()
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        schema = app.openapi()
    ids = [
        op["operationId"]
        for path in schema["paths"].values()
        for op in path.values()
        if "operationId" in op
    ]
    assert len(ids) == len(set(ids)) > 90

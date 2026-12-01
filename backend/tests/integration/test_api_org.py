"""The Organisation API (PL-M2 sub-task 11): the structure, the seats and the actions, with
their errors, and no seat score, effect or mistake flag in any response (SC-0008)."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from plaza.api.app import create_app
from plaza.db import saves
from plaza.sim.data_models import GameData
from plaza.sim.structure import seat_effect, seat_score

NEW = {
    "slug": "org",
    "org_name": "Org",
    "leader_name": "Ana Reyes",
    "background": "fixer",
    "seed": 3,
}


def act(client: TestClient, **body: object) -> dict:  # type: ignore[type-arg]
    """One action through PL-M1b's shared endpoint, then the organisation as it stands."""
    r = client.post("/api/saves/org/actions", json=body)
    assert r.status_code == 200, r.json()
    return client.get("/api/saves/org/organisation").json()  # type: ignore[no-any-return]


def test_structure_through_the_api(save_dir: Path, data: GameData) -> None:
    client = TestClient(create_app())
    client.post("/api/saves", json=NEW)
    org = client.get("/api/saves/org/organisation").json()
    assert org["units"] == [] and org["members"] == 9 and not org["cells_unlocked"]
    assert [k["open"] for k in org["kinds"]] == [True, False, False]
    assert [lv["key"] for lv in org["levels"]] == ["open", "standard", "tight"]
    lead = org["leaders"][0]
    assert lead["person_id"] == 1 and lead["reports"] == 8
    org = act(client, kind="create_unit", unit_kind="crew", name="Crew A")
    org = act(client, kind="move_member", person_id=3, unit_id=1)
    org = act(client, kind="set_unit_leader", unit_id=1, person_id=3)
    unit = org["units"][0]
    assert unit["leader_id"] == 3 and unit["member_ids"] == [3] and unit["level"] is None
    placed = next(p for p in org["people"] if p["person_id"] == 3)
    assert placed["unit_id"] == 1 and placed["supervisor_id"] == 1


def test_action_errors(save_dir: Path) -> None:
    client = TestClient(create_app())
    client.post("/api/saves", json=NEW)
    early = client.post(
        "/api/saves/org/actions", json={"kind": "create_unit", "unit_kind": "cell", "name": "C"}
    )
    assert early.status_code == 400 and early.json()["code"] == "org_rule"
    missing = client.post("/api/saves/org/actions", json={"kind": "dissolve_unit", "unit_id": 4})
    assert missing.status_code == 404 and missing.json()["code"] == "unknown_unit"
    seat = client.post("/api/saves/org/actions", json={"kind": "vacate_seat", "seat": "nope"})
    assert seat.status_code == 404 and seat.json()["code"] == "unknown_seat"
    bad = client.post("/api/saves/org/actions", json={"kind": "teleport", "person_id": 3})
    assert bad.status_code == 422


def test_seats_show_fit_bands_only(save_dir: Path, data: GameData) -> None:
    client = TestClient(create_app())
    client.post("/api/saves", json=NEW)
    seats = client.get("/api/saves/org/seats").json()
    assert [s["key"] for s in seats] == [s.key for s in data.seats.seats]
    second = seats[0]
    assert second["holder"] is None and 1 <= len(second["candidates"]) <= 5
    assert all(c["fit"] in ("weak", "fair", "good", "strong") for c in second["candidates"])
    act(client, kind="create_unit", unit_kind="crew", name="Crew A")
    act(client, kind="move_member", person_id=5, unit_id=1)
    act(client, kind="move_member", person_id=6, unit_id=1)
    act(client, kind="appoint_seat", seat="second_in_command", person_id=2)
    act(
        client,
        kind="set_authority",
        seat="second_in_command",
        enabled=True,
        guardrails=[{"key": "appointments_per_month", "value": 2}],
    )
    for _ in range(3):
        client.post("/api/saves/org/advance")
    seats = client.get("/api/saves/org/seats").json()
    second = seats[0]
    assert second["holder"]["person_id"] == 2 and second["enabled"]
    assert second["guardrails"][0]["value"] == 2
    assert len(second["decisions"]) == 1 and second["decisions"][0]["date_label"] == "Jan 2006"
    accountant = seats[2]
    assert accountant["does"] == "" and accountant["milestone"] == "PL-M4"

    text = client.get("/api/saves/org/seats").text + client.get("/api/saves/org/organisation").text
    assert "mistake" not in text and "score" not in text and "effect_e" not in text
    state, _ = saves.read_state(saves.open_save(save_dir, "org"))
    s = seat_score(state, data, "second_in_command")
    e = seat_effect(state, data, "second_in_command")
    assert s is not None
    for value in (s, e):
        assert repr(value) not in text and f"{value:.4f}" not in text


def test_plans_through_the_api(save_dir: Path) -> None:
    client = TestClient(create_app())
    client.post("/api/saves", json=NEW)
    act(client, kind="create_unit", unit_kind="crew", name="Crew A")
    act(client, kind="move_member", person_id=2, unit_id=1)
    org = act(client, kind="set_unit_leader", unit_id=1, person_id=2)
    assert org["plan_owners"] == [2]
    assert "courier" in [r["key"] for r in org["plan_roles"]]
    assert "lieutenant" not in [r["key"] for r in org["plan_roles"]]
    org = act(client, kind="open_plan", owner_id=2, role="courier", target=2, ratio_bp=12000)
    plan = org["plans"][0]
    assert (plan["owner_name"], plan["unit_id"], plan["hired"], plan["last_activity"]) == (
        org["people"][1]["name"],
        1,
        0,
        None,
    )
    client.post("/api/saves/org/advance")
    plan = client.get("/api/saves/org/organisation").json()["plans"][0]
    assert plan["last_activity"] and "opened a new search" in plan["last_activity"]
    org = act(client, kind="close_plan", plan_id=1)
    assert org["plans"] == []

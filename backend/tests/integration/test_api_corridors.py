"""PL-M14: the world view through the API, a region entered by an action, and no hidden flow
figure in a response (SC-0008)."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient
from simcore.org.models import OrgState
from simcore.state import CoreState

from plaza.api.app import create_app
from plaza.db import saves
from plaza.sim.corridors_state import Corridors
from plaza.sim.data_models import GameData
from plaza.sim.members import LEADER_ID, Members
from plaza.sim.state import PLAYER_ORG_ID
from tests.unit.test_corridors import PACIFIC, holding

NEW = {
    "slug": "co",
    "org_name": "Org",
    "leader_name": "Ana Reyes",
    "background": "smuggler",
    "seed": 11,
}


def _client() -> TestClient:
    client = TestClient(create_app())
    assert client.post("/api/saves", json=NEW).status_code == 200
    return client


def _act(client: TestClient, body: dict[str, object]) -> list[str]:
    out = client.post("/api/saves/co/actions", json=body)
    assert out.status_code == 200, out.text
    return list(out.json()["messages"])


def test_the_world_view_and_entry(save_dir: Path, data: GameData) -> None:
    client = _client()
    world = client.get("/api/saves/co/world").json()
    assert [r["key"] for r in world["regions"]] == [r.key for r in data.corridors.regions]
    assert [r["status"] for r in world["regions"]] == ["entered"] + ["unentered"] * 6
    assert len(world["joins"]) == len(data.corridors.joins) and world["offers"] == []
    for r in world["regions"][1:]:
        assert r["estimated"] and r["traffic"] is not None
        assert all(h["share_high_bp"] - h["share_low_bp"] == 1000 for h in r["holders"])

    path = saves.open_save(save_dir, "co")
    saves.update_state(path, lambda _s, state: holding(state, data, "mazatlan"))
    _act(client, {"kind": "create_unit", "unit_kind": "crew", "name": "Coast"})
    state, _ = saves.read_state(path)
    unit = max(u.id for u in state.sub(OrgState).entity_units(PLAYER_ORG_ID))
    crew = [p for p in state.sub(Members).active_ids(PLAYER_ORG_ID) if p != LEADER_ID]
    _act(client, {"kind": "move_member", "person_id": crew[-1], "unit_id": unit})
    plazas = {p["key"]: p for p in client.get("/api/saves/co/map").json()["plazas"]}
    port = plazas["manzanillo"]
    assert not port["entered"] and port["region_id"] == PACIFIC and port["can_claim"]
    said = _act(client, {"kind": "assign_unit", "unit_id": unit, "plaza_id": port["id"]})
    assert "The organisation is now present in the Pacific corridor." in said

    region = client.get("/api/saves/co/world").json()["regions"][2]
    assert region["status"] == "entered" and region["entered_label"] == "Jan 2006"
    assert not region["estimated"] and region["traffic"] is None and region["wars"] == 1
    port = next(
        p for p in client.get("/api/saves/co/map").json()["plazas"] if p["id"] == port["id"]
    )
    assert port["entered"] and port["org_kind"] == "rival"
    assert client.post("/api/saves/co/advance").status_code == 200


def test_a_market_plaza_abroad_names_its_own_market(save_dir: Path) -> None:
    named = {p["key"]: p["zone_name"] for p in _client().get("/api/saves/co/map").json()["plazas"]}
    assert named["algeciras"] == "Europe market" and named["chicago"] == "US Midwest market"
    assert named["tucson"] == "US Southwest market" and named["callao"] == "Producing region"


def test_no_true_flow_figure_in_any_response(save_dir: Path, data: GameData) -> None:
    client = _client()
    path = saves.open_save(save_dir, "co")

    def odd(_s: object, state: CoreState) -> CoreState:
        from dataclasses import replace

        c = state.sub(Corridors)
        flows = tuple(
            replace(
                f,
                traffic_bp=9_973,
                holders=tuple(replace(h, share_bp=2_957) for h in f.holders),
            )
            for f in c.flows
        )
        return state.with_sub(replace(c, flows=flows))

    saves.update_state(path, odd)
    for url in ("world", "map", "routes", "imports", "rivals", "alliances"):
        text = json.dumps(client.get(f"/api/saves/co/{url}").json())
        assert "9973" not in text and "2957" not in text, url
        assert "traffic_bp" not in text and "share_bp" not in text, url

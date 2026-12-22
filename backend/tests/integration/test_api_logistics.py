"""PL-M3c sub-task 8: the logistics API. The route catalogue with its terms, the route actions
through the actions endpoint, Explain on cost, transit time, risk and capacity, Shipments, the
map's routes, refusals as HTTP errors with their codes, and no named shipment's outcome served
before it is due."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from plaza.api.app import create_app
from plaza.db import saves
from plaza.sim.data_models import GameData
from plaza.sim.logistics_state import Logistics
from plaza.sim.supply_data import BP
from tests.integration.test_api_people import HIDDEN_WORDS

NEW = {
    "slug": "lg",
    "org_name": "Org",
    "leader_name": "Ana Reyes",
    "background": "smuggler",
    "seed": 11,
}


def _act(client: TestClient, body: dict[str, object]) -> dict[str, object]:
    out = client.post("/api/saves/lg/actions", json=body)
    assert out.status_code == 200, out.text
    return out.json()  # type: ignore[no-any-return]


def _refused(client: TestClient, body: dict[str, object], code: str) -> None:
    out = client.post("/api/saves/lg/actions", json=body)
    assert out.status_code in (400, 404), out.text
    assert out.json()["code"] == code


def test_routes_shipments_and_explain_through_the_api(save_dir: Path, data: GameData) -> None:
    client = TestClient(create_app())
    assert client.post("/api/saves", json=NEW).status_code == 200

    routes = client.get("/api/saves/lg/routes").json()
    assert [r["id"] for r in routes] == [r.id for r in data.catalogue.routes]
    start = routes[0]
    assert start["open"] and start["cash"] and start["crew_unit_id"] is None
    assert [s["key"] for s in start["path"]] == list(data.routes.routes[0].path)
    statuses = {"held", "neutral", "unaligned", "rival"}  # PL-M7a: a rival's plaza
    assert {s["status"] for s in start["path"]} <= statuses
    assert [r["id"] for r in routes if r["open"]] == [1]
    assert client.get("/api/saves/lg/routes/1").json() == start
    missing = client.get("/api/saves/lg/routes/99")
    assert missing.status_code == 404 and missing.json()["code"] == "route_not_found"

    mapped = client.get("/api/saves/lg/map").json()
    ids = {p["key"]: p["id"] for p in mapped["plazas"]}
    by_id = {r["id"]: r for r in mapped["routes"]}
    assert by_id[1]["path"] == [ids[k] for k in data.routes.routes[0].path]
    assert by_id[1]["open"] and not by_id[5]["open"] and by_id[8]["direct"]

    # Explain: the parts sum (or multiply) to the figure the route shows
    cost = client.get("/api/saves/lg/routes/1/explain/cost").json()
    assert cost["how"] == "add" and sum(x["value"] for x in cost["lines"]) == cost["total"]
    assert cost["total"] == start["haul_cents_per_lot"]
    transit = client.get("/api/saves/lg/routes/1/explain/transit").json()
    assert sum(x["value"] for x in transit["lines"]) == transit["total"]
    assert transit["total"] == start["transit_months"] and transit["unit"] == "months"
    risk = client.get("/api/saves/lg/routes/1/explain/risk").json()
    assert sum(x["value"] for x in risk["lines"]) == risk["total"] == start["risk_bp"]
    assert any("PL-M5" in n["label"] for n in risk["notes"])
    capacity = client.get("/api/saves/lg/routes/1/explain/capacity").json()
    base, crew, coordination = (x["value"] for x in capacity["lines"])
    assert capacity["how"] == "multiply"
    assert capacity["total"] == base * crew * coordination // BP**2 == start["capacity_lots"]
    assert client.get("/api/saves/lg/routes/1/explain/heat").status_code == 422

    # actions and refusals
    said = _act(client, {"kind": "open_route", "route_id": 5})
    assert said["messages"] == ["Sierra to Juárez is open."]
    _act(client, {"kind": "set_route_load", "route_id": 5, "product": "cannabis", "lots": 10})
    _act(client, {"kind": "set_route_cash", "route_id": 5, "cash": True})
    _refused(client, {"kind": "open_route", "route_id": 5}, "logistics_rule")
    _refused(client, {"kind": "open_route", "route_id": 99}, "route_not_found")
    _refused(client, {"kind": "set_route_cash", "route_id": 2, "cash": True}, "route_not_found")
    _act(client, {"kind": "open_route", "route_id": 2})
    _refused(client, {"kind": "set_route_cash", "route_id": 2, "cash": True}, "logistics_rule")
    _refused(
        client,
        {"kind": "set_route_load", "route_id": 9, "product": "cannabis", "lots": 1},
        "route_not_found",
    )
    _refused(
        client,
        {"kind": "set_route_load", "route_id": 5, "product": "cannabis", "lots": -1},
        "invalid_action",
    )
    one = client.get("/api/saves/lg/routes/5").json()
    assert one["loads"][0] == {"product": "cannabis", "lots": 10} and one["cash"]

    for _ in range(4):
        assert client.post("/api/saves/lg/advance").status_code == 200

    shipments = client.get("/api/saves/lg/shipments").json()
    assert shipments["turn"] == 4 and shipments["stage"] == 1
    assert shipments["cargo_threshold_cents"] is None  # nothing is named at stage 1
    assert shipments["flat_seizure_bp"] == data.balance.logistics.outcomes.seizure_bp
    assert shipments["lots_shipped"] > 0
    assert shipments["cash_home_cents"] > 0
    assert shipments["cash_away_cents"] >= shipments["cash_in_transit_cents"] >= 0
    assert {f["route_id"] for f in shipments["flow"]} <= {1, 2, 5}
    state = client.get("/api/saves/lg/state").json()
    assert state["margin_cents"] <= state["sales_cents"]

    _refused(client, {"kind": "close_route", "route_id": 1}, "logistics_rule")  # in transit
    _act(client, {"kind": "close_route", "route_id": 2})
    assert [r["id"] for r in client.get("/api/saves/lg/routes").json() if r["open"]] == [1, 5]


def test_no_outcome_before_it_is_due(save_dir: Path, data: GameData) -> None:
    """A named shipment's outcome is drawn when it leaves and is served only once it is due:
    no consignment in transit carries it, and no hidden word appears in any response."""
    client = TestClient(create_app())
    client.post("/api/saves", json=NEW)
    for _ in range(6):
        client.post("/api/saves/lg/advance")
    parts = [
        client.get("/openapi.json").text,
        client.get("/api/saves/lg/routes").text,
        client.get("/api/saves/lg/routes/1").text,
        client.get("/api/saves/lg/shipments").text,
        client.get("/api/saves/lg/map").text,
        client.get("/api/saves/lg/state").text,
        *(client.get(f"/api/saves/lg/routes/1/explain/{w}").text for w in ("cost", "risk")),
    ]
    lowered = "\n".join(parts).lower()
    for word in (*HIDDEN_WORDS, "loss_share"):
        assert word not in lowered, word
    shipments = json.loads(parts[3])
    assert shipments["in_transit"]
    for item in shipments["in_transit"]:
        assert "outcome" not in item
    schema = json.loads(parts[0])["components"]["schemas"]["ConsignmentOut"]["properties"]
    assert "outcome" not in schema
    state, _ = saves.read_state(saves.open_save(save_dir, "lg"))
    assert state.sub(Logistics).in_transit

"""PL-M7c: the imports API. The producers panel (records, offers, lanes), a purchase through
the actions endpoint, Explain landed cost, refusals as HTTP errors with their codes, the
supply chain's imported product, and no producer reliability or price level in any
response."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from plaza.api.app import create_app
from plaza.db import saves
from plaza.sim.data_models import GameData
from plaza.sim.imports_state import Imports
from tests.integration.test_api_people import HIDDEN_WORDS

NEW = {
    "slug": "imp",
    "org_name": "Org",
    "leader_name": "Ana Reyes",
    "background": "smuggler",
    "seed": 11,
}
MAZATLAN = 2


def _client() -> TestClient:
    client = TestClient(create_app())
    assert client.post("/api/saves", json=NEW).status_code == 200
    return client


def test_producers_offers_and_a_purchase(save_dir: Path, data: GameData) -> None:
    client = _client()
    imports = client.get("/api/saves/imp/imports").json()
    assert imports["enabled"] and imports["product"] == "cocaine"
    producers = imports["producers"]
    assert len(producers) == data.balance.imports.producers.count
    assert {p["region"] for p in producers} <= set(data.balance.imports.producers.regions)
    assert all(p["offer"] is not None for p in producers)  # each offers in the first month
    assert {lane["key"] for lane in imports["lanes"]} == {
        lane.key for lane in data.catalogue.import_lanes
    }
    pid = producers[0]["id"]

    landed = client.get(
        f"/api/saves/imp/imports/offers/{pid}/explain/landed-cost",
        params={"lane": "pacific_maritime", "plaza": MAZATLAN},
    )
    assert landed.status_code == 200, landed.text
    cost = landed.json()
    assert cost["lots"] == producers[0]["offer"]["lots"]
    assert cost["loss_low_bp"] <= cost["loss_high_bp"]
    assert cost["per_lot_cents"] >= producers[0]["offer"]["price_cents"]

    body = {"kind": "buy_import", "producer_id": pid, "lane": "pacific_maritime"}
    out = client.post("/api/saves/imp/actions", json={**body, "plaza_id": MAZATLAN})
    assert out.status_code == 200, out.text
    after = client.get("/api/saves/imp/imports").json()
    bought = next(p for p in after["producers"] if p["id"] == pid)
    assert bought["lots_bought"] == producers[0]["offer"]["lots"]
    assert bought["offer"] is None  # the offer is taken

    # refusals: the offer is gone, an unknown producer, a lane that does not serve the plaza
    again = client.post("/api/saves/imp/actions", json={**body, "plaza_id": MAZATLAN})
    assert again.status_code == 400 and again.json()["code"] == "import_rule"
    other = producers[1]["id"]
    wrong = client.post(
        "/api/saves/imp/actions",
        json={"kind": "buy_import", "producer_id": other, "lane": "overland_south", "plaza_id": 2},
    )
    assert wrong.status_code == 400 and wrong.json()["code"] == "import_rule"
    missing = client.post(
        "/api/saves/imp/actions",
        json={"kind": "buy_import", "producer_id": 999, "lane": "pacific_maritime", "plaza_id": 2},
    )
    assert missing.status_code == 404 and missing.json()["code"] == "producer_not_found"
    unknown = client.get(
        "/api/saves/imp/imports/offers/999/explain/landed-cost",
        params={"lane": "pacific_maritime", "plaza": MAZATLAN},
    )
    assert unknown.status_code == 404

    # the month resolves the purchase: delivered or lost, and money owed for what arrived
    assert client.post("/api/saves/imp/advance").status_code == 200
    month = client.get("/api/saves/imp/imports").json()
    assert month["results"] or month["in_transit"]
    if month["results"]:
        arrived = month["results"][0]["arrived_lots"]
        assert (month["owed_cents"] > 0) == (arrived > 0)


def test_no_producer_reliability_or_price_level_in_any_response(
    save_dir: Path, data: GameData
) -> None:
    client = _client()
    for _ in range(3):
        client.post("/api/saves/imp/advance")
    parts = [
        client.get("/openapi.json").text,
        client.get("/api/saves/imp/imports").text,
        client.get("/api/saves/imp/supply-chain").text,
        client.get("/api/saves/imp/state").text,
    ]
    imports = json.loads(parts[1])
    for p in imports["producers"]:
        if p["offer"]:
            parts.append(
                client.get(
                    f"/api/saves/imp/imports/offers/{p['id']}/explain/landed-cost",
                    params={"lane": "pacific_maritime", "plaza": MAZATLAN},
                ).text
            )
    lowered = "\n".join(parts).lower()
    for word in (*HIDDEN_WORDS, "reliab"):
        assert word not in lowered, word
    keys = {k for p in imports["producers"] for k in p}
    assert "price_bp" not in keys and "reliability_bp" not in keys
    state, _ = saves.read_state(saves.open_save(save_dir, "imp"))
    assert state.sub(Imports).producers  # the hidden values exist, and none was served

"""PL-M3b: the supply API. The supply chain, sites and markets, the site actions through the
actions endpoint, Explain, refusals as HTTP errors with their codes, the Overview fields, the
map's site list, and no supplier reliability in any response."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from plaza.api.app import create_app
from plaza.db import saves
from plaza.sim.data_models import GameData
from plaza.sim.supply_data import BP
from plaza.sim.supply_state import Supply
from tests.integration.test_api_people import HIDDEN_WORDS

NEW = {
    "slug": "sup",
    "org_name": "Org",
    "leader_name": "Ana Reyes",
    "background": "smuggler",
    "seed": 11,
}
HOME, CULIACAN = 4, 1


def _act(client: TestClient, body: dict[str, object]) -> dict[str, object]:
    out = client.post("/api/saves/sup/actions", json=body)
    assert out.status_code == 200, out.text
    return out.json()  # type: ignore[no-any-return]


def _refused(client: TestClient, body: dict[str, object], code: str) -> None:
    out = client.post("/api/saves/sup/actions", json=body)
    assert out.status_code in (400, 404), out.text
    assert out.json()["code"] == code


def test_sites_markets_and_explain_through_the_api(save_dir: Path, data: GameData) -> None:
    client = TestClient(create_app())
    assert client.post("/api/saves", json=NEW).status_code == 200

    chain = client.get("/api/saves/sup/supply-chain").json()
    assert {p["key"] for p in chain["products"]} == {
        "cannabis",
        "methamphetamine",
        "fentanyl",
        "heroin",
        "cocaine",
    }
    supply = {p["key"]: p["supply"] for p in chain["products"]}
    assert supply["cocaine"] == "imported" and supply["heroin"] == "produced"
    assert {e["kind"] for e in chain["edges"]} == {"requires", "accepts"}
    precursors = [n for n in chain["nodes"] if n["node_kind"] == "precursor"]
    assert precursors and all(n["control_list"] for n in precursors)
    assert all(n["suppliers"] for n in chain["nodes"])

    sites = client.get("/api/saves/sup/sites").json()
    (start,) = sites["sites"]
    assert start["plaza_id"] == HOME and start["product"] == "cannabis"
    assert start["tier"] == "makeshift" and start["crew_unit_id"] == 0
    assert not start["produced"]
    assert client.get("/api/saves/sup/sites/1/explain/output").status_code == 400

    said = _act(
        client,
        {
            "kind": "open_site",
            "plaza_id": HOME,
            "site_kind": "field",
            "tier": "makeshift",
            "product": "cannabis",
            "family": "greenhouse_cultivation",
        },
    )
    assert said["messages"] == ["Site 2 is open (Makeshift)."]
    _act(client, {"kind": "assign_site_crew", "site_id": 2, "unit_id": None})
    _act(client, {"kind": "set_site_plan", "site_id": 1, "plan_pct": 80})
    _act(client, {"kind": "set_sell_cap", "product": "cannabis", "lots": 500})

    _refused(client, {"kind": "close_site", "site_id": 99}, "site_not_found")
    _refused(client, {"kind": "set_site_plan", "site_id": 1, "plan_pct": 101}, "invalid_action")
    _refused(
        client,
        {
            "kind": "open_site",
            "plaza_id": CULIACAN,
            "site_kind": "field",
            "tier": "makeshift",
            "product": "cannabis",
            "family": "field_cultivation",
        },
        "supply_rule",
    )

    for _ in range(3):
        assert client.post("/api/saves/sup/advance").status_code == 200

    one = client.get("/api/saves/sup/sites/1").json()
    assert one["produced"] and one["plan_pct"] == 80 and one["output_lots"] > 0
    out = client.get("/api/saves/sup/sites/1/explain/output").json()
    assert out["how"] == "multiply"
    capacity, plan, crew, coord, supplied, local = (line["value"] for line in out["lines"])
    wanted = capacity * plan * crew * coord // BP**3
    assert wanted == one["wanted_lots"]
    assert out["total"] == min(wanted * supplied // BP * local // BP, capacity)
    quality = client.get("/api/saves/sup/sites/1/explain/quality").json()
    assert sum(line["value"] for line in quality["lines"]) == quality["total"] == one["quality_bp"]
    assert client.get("/api/saves/sup/sites/7/explain/output").status_code == 404

    (market,) = client.get("/api/saves/sup/markets").json()
    cannabis = {p["product"]: p for p in market["products"]}["cannabis"]
    assert cannabis["sold_lots"] > 0 and cannabis["sell_cap"] == 500
    assert len(cannabis["history"]) == 3
    margin = client.get(
        f"/api/saves/sup/markets/{market['key']}/products/cannabis/explain/margin"
    ).json()
    first, *rest = (line["value"] for line in margin["lines"])
    assert margin["total"] == first - sum(rest)
    assert first == cannabis["price_cents"]
    missing = client.get(f"/api/saves/sup/markets/{market['key']}/products/fentanyl/explain/margin")
    assert missing.status_code == 400 and missing.json()["code"] == "supply_rule"

    state = client.get("/api/saves/sup/state").json()
    assert state["sites"] == 2 and state["sales_cents"] == cannabis["revenue_cents"]
    assert state["lots_sold"] == cannabis["sold_lots"]
    home = {p["id"]: p for p in client.get("/api/saves/sup/map").json()["plazas"]}[HOME]
    assert home["site_ids"] == [1, 2]
    people = client.get("/api/saves/sup/organisation").json()["people"]
    assert all(p["site_id"] == 1 for p in people)
    # site 2 has no crew: members name site 1 alone; the leader names both (ADR PL-0013)
    assert sorted({p["site_exposure_bp"] for p in people}) == [BP // 2, BP]

    _act(client, {"kind": "close_site", "site_id": 2})
    assert [s["id"] for s in client.get("/api/saves/sup/sites").json()["sites"]] == [1]


def test_no_supplier_reliability_in_any_response(save_dir: Path, data: GameData) -> None:
    client = TestClient(create_app())
    client.post("/api/saves", json=NEW)
    for _ in range(6):
        client.post("/api/saves/sup/advance")
    parts = [
        client.get("/openapi.json").text,
        client.get("/api/saves/sup/supply-chain").text,
        client.get("/api/saves/sup/sites").text,
        client.get("/api/saves/sup/sites/1").text,
        client.get("/api/saves/sup/markets").text,
        client.get("/api/saves/sup/sites/1/explain/output").text,
        client.get("/api/saves/sup/sites/1/explain/quality").text,
        client.get("/api/saves/sup/organisation").text,
        client.get("/api/saves/sup/state").text,
    ]
    lowered = "\n".join(parts).lower()
    for word in (*HIDDEN_WORDS, "reliab"):
        assert word not in lowered, word
    chain = json.loads(parts[1])
    supplier_keys = {k for n in chain["nodes"] for s in n["suppliers"] for k in s}
    state, _ = saves.read_state(saves.open_save(save_dir, "sup"))
    assert state.sub(Supply).suppliers
    assert "reliability_bp" not in supplier_keys

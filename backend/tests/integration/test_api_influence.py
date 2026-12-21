"""PL-M16: the influence API. Reach by plaza and institution type, `set_reach` through the
actions endpoint, refusals as HTTP errors with their code, Explain on a line, reach on the case
and route Explains, and the full hidden-value dump: no response, Explain, KPI or log line
carries `turned`, a turn or exposure chance, a namer count or intel."""

from __future__ import annotations

import json
import re
from pathlib import Path

from fastapi.testclient import TestClient

from plaza.api.app import create_app
from plaza.db import saves
from plaza.sim.data_models import GameData
from plaza.sim.influence_state import Influence, ReachLine
from tests.integration.test_api_people import HIDDEN_WORDS

NEW = {
    "slug": "inf",
    "org_name": "Org",
    "leader_name": "Ana Reyes",
    "background": "smuggler",
    "seed": 11,
}
HOME, JUAREZ, ALBUQUERQUE = 4, 16, 24
SIERRA_JUAREZ = 5


def _client() -> TestClient:
    client = TestClient(create_app())
    assert client.post("/api/saves", json=NEW).status_code == 200
    out = client.post("/api/saves/inf/actions", json={"kind": "open_route", "route_id": 5})
    assert out.status_code == 200, out.text
    return client


def _act(client: TestClient, plaza_id: int, institution: str, level: int) -> object:
    return client.post(
        "/api/saves/inf/actions",
        json={
            "kind": "set_reach",
            "plaza_id": plaza_id,
            "institution": institution,
            "level": level,
        },
    )


def test_reach_by_plaza_and_a_target_set(save_dir: Path, data: GameData) -> None:
    client = _client()
    view = client.get("/api/saves/inf/influence").json()
    plazas = {p["plaza_id"]: p for p in view["plazas"]}
    assert HOME in plazas and JUAREZ in plazas and ALBUQUERQUE not in plazas
    assert [ln["institution"] for ln in plazas[HOME]["lines"]] == ["police", "courts", "politics"]
    assert "customs" in [ln["institution"] for ln in plazas[JUAREZ]["lines"]]
    for p in view["plazas"]:
        kind = data.plazas.plaza(next(x.key for x in data.plazas.plazas if x.id == p["plaza_id"]))
        has_customs = any(ln["institution"] == "customs" for ln in p["lines"])
        assert has_customs == (kind is not None and kind.kind in ("port", "crossing"))
    assert view["monthly_cost_cents"] == 0 and view["level_labels"][0] == "none"

    out = _act(client, JUAREZ, "customs", 3)
    assert out.status_code == 200, out.text  # type: ignore[attr-defined]
    assert out.json()["messages"] == ["Reach set: Customs in Ciudad Juárez crossing, level 3."]  # type: ignore[attr-defined]
    view = client.get("/api/saves/inf/influence").json()
    juarez = next(p for p in view["plazas"] if p["plaza_id"] == JUAREZ)
    customs = next(ln for ln in juarez["lines"] if ln["institution"] == "customs")
    assert (customs["target"], customs["level"], customs["cost_cents"]) == (3, 0, 4_500_000)
    assert customs["months_to_target"] == 12
    assert view["monthly_cost_cents"] == 4_500_000

    explain = client.get(f"/api/saves/inf/influence/explain/{JUAREZ}/customs")
    assert explain.status_code == 200, explain.text
    body = explain.json()
    assert body["cost"][-3]["value"] == 4_500_000
    assert any("Seizure odds" in ln["label"] for ln in body["relief"])
    assert any(ln["label"] == "Lost in an enforcement shock's month" for ln in body["resets"])


def test_refusals_carry_their_code(save_dir: Path) -> None:
    client = _client()
    for plaza_id, inst, level in (
        (ALBUQUERQUE, "police", 1),
        (HOME, "customs", 1),
        (HOME, "police", 9),
    ):
        out = _act(client, plaza_id, inst, level)
        assert out.status_code == 400, out.text  # type: ignore[attr-defined]
        assert out.json()["code"] == "influence_rule"  # type: ignore[attr-defined]
    bad = client.get(f"/api/saves/inf/influence/explain/{HOME}/customs")
    assert bad.status_code == 400 and bad.json()["code"] == "influence_rule"


def test_reach_shows_on_the_route_explain(save_dir: Path) -> None:
    client = _client()
    path = saves.open_save(save_dir, "inf")

    def change(session, state):  # type: ignore[no-untyped-def]
        inf = Influence().put(ReachLine(JUAREZ, "customs", points=6000, target=3))
        return state.with_sub(inf)

    saves.update_state(path, change)
    client.post("/api/saves/inf/advance")
    risk = client.get(f"/api/saves/inf/routes/{SIERRA_JUAREZ}/explain/risk").json()
    assert any(n["label"].startswith("Customs reach") for n in risk["notes"])


def test_no_hidden_value_in_any_response(save_dir: Path, data: GameData) -> None:
    client = _client()
    path = saves.open_save(save_dir, "inf")

    def change(session, state):  # type: ignore[no-untyped-def]
        inf = state.sub(Influence)
        for line in (
            ReachLine(HOME, "police", points=8000, target=4, turned=True),
            ReachLine(JUAREZ, "customs", points=6000, target=3, turned=True),
        ):
            inf = inf.put(line)
        return state.with_sub(inf)

    saves.update_state(path, change)
    for _ in range(3):
        client.post("/api/saves/inf/advance")
    state, _ = saves.read_state(path)
    still_turned = [ln for ln in state.sub(Influence).lines if ln.turned]
    parts = [
        client.get("/openapi.json").text,
        client.get("/api/saves/inf/influence").text,
        client.get("/api/saves/inf/state").text,
        client.get("/api/saves/inf/inbox").text,
        client.get("/api/saves/inf/cases").text,
        client.get("/api/saves/inf/heat").text,
        client.get("/api/saves/inf/statistics").text,
        client.get(f"/api/saves/inf/routes/{SIERRA_JUAREZ}/explain/risk").text,
    ]
    for p in client.get("/api/saves/inf/influence").json()["plazas"]:
        for ln in p["lines"]:
            parts.append(
                client.get(
                    f"/api/saves/inf/influence/explain/{p['plaza_id']}/{ln['institution']}"
                ).text
            )
    for case in client.get("/api/saves/inf/cases").json().get("cases", []):
        parts.append(client.get(f"/api/saves/inf/cases/{case['id']}/explain").text)
    text = "\n".join(parts).lower()
    assert still_turned  # the hidden fact exists and is kept
    for word in ("turned", "feeding", "namer", "intel"):
        assert word not in text, word
    influence = "\n".join(p for p in parts if p.startswith('{"turn"') or '"risk":[' in p).lower()
    assert "chance" not in influence and "programmes" in influence
    assert not re.search(r'"(turn|expose)_?chance', text)
    assert "informant" not in parts[0].lower()  # the OpenAPI document (HIDDEN_WORDS)
    for word in HIDDEN_WORDS:
        if word != "informant":  # the shown programmes level and the risk band's name
            assert word not in text, word
    keys = {k for p in json.loads(parts[1])["plazas"] for ln in p["lines"] for k in ln}
    assert not keys & {"turned", "points", "chance_bp", "namers"}
    del data

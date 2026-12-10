"""PL-M5b: the agency and cases through the API and the save. PL-M5b's e2e fixture save (a
discovered open case and a suspicion reading) serves the Agency page, every warning's
Explain, Investigations, every discovered case's Explain, the Overview's case counts and the
Person screen's suspicion range; the four actions go through `/actions` and are refused with
400 or 404; and no response carries a hidden value: no true odds, utility, budget,
pressure, intel, or which members have flipped (SC-0008)."""

from __future__ import annotations

import json
import re
from pathlib import Path

from fastapi.testclient import TestClient

from plaza.api.app import create_app
from plaza.db import saves
from plaza.sim.agency_state import AgencyState, Enforcement
from plaza.sim.cases import arrestable
from plaza.sim.data_models import GameData
from tests.e2e_fixture import build

SLUG = "cases"
TERM_BANDS = {"none", "low", "moderate", "high"}
SUSPICION = {"none", "slight", "some", "strong", "grave"}
HIDDEN_KEYS = (
    "true_odds",
    "utility",
    "budget_c",
    "pressure_bp",
    "intel_bp",
    '"intel"',
    "fed_by",
    "flipped",
    "informants",
    "shown_low_bp",
    "shown_high_bp",
)


def _client(save_dir: Path, data: GameData) -> TestClient:
    del data
    build(save_dir, SLUG)
    return TestClient(create_app())


def _act(client: TestClient, body: dict[str, object]) -> int:
    return client.post(f"/api/saves/{SLUG}/actions", json=body).status_code


def test_the_agency_and_cases_through_the_api(save_dir: Path, data: GameData) -> None:
    client = _client(save_dir, data)
    agency = client.get(f"/api/saves/{SLUG}/agency").json()
    assert agency["budget"] in {"lean", "steady", "growing", "lavish"}
    assert agency["pressure"] in {"low", "moderate", "high", "intense"}
    assert all(p["level"] % 5 == 0 and 0 <= p["level"] <= 100 for p in agency["priorities"])
    assert {c["key"] for c in agency["capabilities"]} >= {"surveillance", "interdiction"}
    assert agency["death_note"]
    for w in agency["warnings"]:
        url = f"/api/saves/{SLUG}/agency/explain/{w['kind']}/{w['target_id']}"
        assert client.get(url).json() == w
        assert {t["band"] for t in w["terms"]} <= TERM_BANDS

    cases = client.get(f"/api/saves/{SLUG}/cases").json()
    assert cases["summary"]["open"] >= 1 and cases["cases"]
    for c in cases["cases"]:
        assert 0 <= c["odds_low_pct"] <= c["odds_high_pct"] <= 100
        ex = client.get(f"/api/saves/{SLUG}/cases/{c['id']}/explain").json()
        assert ex["case"] == c
        assert {t["band"] for t in ex["terms"]} <= TERM_BANDS
        assert "intel" not in {t["key"] for t in ex["terms"]}
    state = client.get(f"/api/saves/{SLUG}/state").json()
    assert state["cases_open"] == cases["summary"]["open"]
    assert state["cases_furthest"] == cases["summary"]["furthest"]

    saved, _ = saves.read_state(saves.open_save(save_dir, SLUG))
    for s in saved.sub(Enforcement).suspicions:
        person = client.get(f"/api/saves/{SLUG}/people/{s.person_id}").json()
        assert person["suspicion"]["low"] in SUSPICION
        assert person["suspicion"]["high"] in SUSPICION
        assert person["suspicion"]["low"] != person["suspicion"]["high"]

    for url, status in (
        (f"/api/saves/{SLUG}/cases/999/explain", 404),
        (f"/api/saves/{SLUG}/agency/explain/site/999", 404),
        (f"/api/saves/{SLUG}/agency/explain/planet/1", 422),
    ):
        assert client.get(url).status_code == status, url


def test_the_actions_through_the_api(save_dir: Path, data: GameData) -> None:
    client = _client(save_dir, data)
    saved, _ = saves.read_state(saves.open_save(save_dir, SLUG))
    assert saved.sub(AgencyState).started
    case = client.get(f"/api/saves/{SLUG}/cases").json()["cases"][0]
    assert _act(client, {"kind": "respond_case", "case_id": 999, "response": "plead"}) == 404
    if "plead" not in case["responses"]:
        body = {"kind": "respond_case", "case_id": case["id"], "response": "plead"}
        assert _act(client, body) == 400
    # the first suspect still active (one serving notice cannot be cut out; PL-M7a)
    suspect = next(
        s.person_id for s in saved.sub(Enforcement).suspicions if arrestable(saved, s.person_id)
    )
    assert _act(client, {"kind": "cut_out", "person_id": 1}) == 400  # the leader
    done = client.post(f"/api/saves/{SLUG}/actions", json={"kind": "cut_out", "person_id": suspect})
    assert done.status_code == 200
    assert any("cut out of the loop" in m for m in done.json()["messages"])
    assert _act(client, {"kind": "cut_out", "person_id": suspect}) == 400  # already
    person = client.get(f"/api/saves/{SLUG}/people/{suspect}").json()
    assert person["suspicion"]["cut_out"] is True
    assert _act(client, {"kind": "expel", "person_id": suspect}) == 200
    after = client.get(f"/api/saves/{SLUG}/people/{suspect}").json()["suspicion"]
    assert after is None or after["revealed"] is True  # shown only if the expulsion revealed them


def test_no_hidden_agency_value_in_any_response(save_dir: Path, data: GameData) -> None:
    client = _client(save_dir, data)
    agency = client.get(f"/api/saves/{SLUG}/agency").json()
    cases = client.get(f"/api/saves/{SLUG}/cases").json()
    served = [json.dumps(agency), json.dumps(cases)]
    served += [
        client.get(f"/api/saves/{SLUG}/agency/explain/{w['kind']}/{w['target_id']}").text
        for w in agency["warnings"]
    ]
    served += [
        client.get(f"/api/saves/{SLUG}/cases/{c['id']}/explain").text for c in cases["cases"]
    ]
    saved, _ = saves.read_state(saves.open_save(save_dir, SLUG))
    enf = saved.sub(Enforcement)
    served += [client.get(f"/api/saves/{SLUG}/people/{s.person_id}").text for s in enf.suspicions]
    served += [
        client.get(f"/api/saves/{SLUG}/state").text,
        client.get(f"/api/saves/{SLUG}/map").text,
    ]
    lowered = "\n".join(served).lower()
    for word in HIDDEN_KEYS:
        assert word not in lowered, word
    # No exact budget, pressure, utility or true odds appears as a number in an agency or case
    # response (a value that could be a percentage or an id is indistinguishable and skipped).
    ag = saved.sub(AgencyState)
    hidden = [ag.budget_c, ag.pressure_bp, *(t.utility_bp for t in ag.targets)]
    hidden += [pc.case.true_odds_bp for pc in enf.cases]
    # The dated shocks' titles are fixed data text, the same in every game, so they cannot
    # carry a hidden value; their years and figures are taken out before the numbers are read
    # (PL-M7d: an organisation utility of 2016 met "by 2016" in a PL-M7c shock title).
    text = "\n".join(served[: 2 + len(agency["warnings"])])
    for shock in data.policy_shocks.shocks:
        text = text.replace(json.dumps(shock.title)[1:-1], "")
    numbers = set(re.findall(r"-?\d+", text))
    for v in hidden:
        if 0 <= v <= 100:
            continue
        assert str(v) not in numbers, v

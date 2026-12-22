"""PL-M9d: the presentation API.

A game started from New game through the API is recorded in the profile (the guide on for the
profile's first game), earns achievements as months are played (each once, shown in the advance
response for the toast), and serves the Chronicle, statistics, the guide, help and the glossary.
The downfall page waits for the game's end (409). A save not started from New game earns none.
No response carries a hidden value (PL-M5b's forbidden keys)."""

from __future__ import annotations

import time
from pathlib import Path

from fastapi.testclient import TestClient

from plaza.api.app import create_app
from plaza.presentation import profile
from plaza.sim.data_models import GameData
from tests.support import make_save

SLUG = "pres"
# PL-M5b's, PL-M7a's and PL-M2's hidden keys (tests/integration/test_api_agency.py,
# test_api_rivals.py, test_api_people.py), checked as JSON keys: the glossary's prose names
# shown things such as confidence.
FORBIDDEN = (
    "true_odds", "utility", "budget_c", "pressure_bp", "intel_bp", "intel", "fed_by",
    "flipped", "informants", "shown_low_bp", "shown_high_bp", "heat_bp", "morale",
    "confidence", "weights", "poachability", "last_profit", "last_costs", "pending",
    "offered", "last_sold", "security", "informant", "hidden", "potential_ability",
    "burnout_risk", "big_moments", "consistency", "portability", "strength", "cash_cents",
)  # fmt: skip


def _clean(text: str) -> None:
    for key in FORBIDDEN:
        assert f'"{key}":' not in text, key


def _new_game(client: TestClient, slug: str = SLUG, guide: bool | None = None) -> None:
    body: dict[str, object] = {
        "slug": slug,
        "org_name": "The Organisation",
        "leader_name": "The Leader",
        "background": "accountant",
        "seed": 3,
    }
    if guide is not None:
        body["guide"] = guide
    r = client.post("/api/saves", json=body)
    assert r.status_code == 200, r.text


def test_new_game_profile_achievements_and_the_chronicle(save_dir: Path, data: GameData) -> None:
    client = TestClient(create_app())
    assert client.get("/api/profile").json()["games_started"] == 0
    assert client.get("/api/starts").json()["guide_default"] is True
    _new_game(client)
    prof = client.get("/api/profile").json()
    assert prof["games_started"] == 1
    assert prof["earned"] == 0
    assert prof["total"] == 27  # PL-M19: lawful_exit
    assert client.get("/api/starts").json()["guide_default"] is False

    earned: list[str] = []
    for _ in range(14):
        r = client.post(f"/api/saves/{SLUG}/advance")
        assert r.status_code == 200
        earned += [e["key"] for e in r.json()["achievements_earned"]]
    assert "first_sale" in earned
    assert len(earned) == len(set(earned)), "each achievement once"

    rows = client.get("/api/profile/achievements")
    _clean(rows.text)
    by_key = {a["key"]: a for a in rows.json()["achievements"]}
    first = by_key["first_sale"]
    assert first["earned"] and first["save"] == SLUG and first["start"] == "standard"
    assert first["date_label"] and not first["seen"]
    assert by_key["cartel_stage"]["title"] == "???"  # hidden until earned
    seen = client.post("/api/profile/achievements/seen", json={"keys": ["first_sale"]}).json()
    assert {a["key"]: a for a in seen["achievements"]}["first_sale"]["seen"] is True
    assert client.get("/api/profile").json()["earned"] == len(earned)

    # A replayed check awards nothing again.
    from plaza.api.presentation_routes import earned_now
    from plaza.db import saves

    assert earned_now(saves.open_save(save_dir, SLUG), SLUG) == []

    chron = client.get(f"/api/saves/{SLUG}/history/chronicle")
    assert chron.status_code == 200
    _clean(chron.text)
    c = chron.json()
    assert c["entries"], "a year of play has turning points"
    assert c["handover_turn"] == 0
    assert not any(e["before_handover"] for e in c["entries"])
    assert [e["turn"] for e in c["entries"]] == sorted(e["turn"] for e in c["entries"])
    assert {e["category"] for e in c["entries"]} <= {k["key"] for k in c["categories"]}
    cat = c["entries"][0]["category"]
    only = client.get(f"/api/saves/{SLUG}/history/chronicle", params={"category": cat}).json()
    assert only["entries"] and {e["category"] for e in only["entries"]} == {cat}
    major = client.get(f"/api/saves/{SLUG}/history/chronicle", params={"major": True}).json()
    assert all(e["major"] for e in major["entries"])
    year = client.get(f"/api/saves/{SLUG}/history/chronicle", params={"year": 2007}).json()
    assert all(e["year"] == 2007 for e in year["entries"])

    down = client.get(f"/api/saves/{SLUG}/downfall")
    assert down.status_code == 409
    assert down.json()["code"] == "not_game_over"


def test_statistics(save_dir: Path, data: GameData) -> None:
    client = TestClient(create_app())
    _new_game(client)
    for _ in range(13):
        assert client.post(f"/api/saves/{SLUG}/advance").status_code == 200
    raw = client.get(f"/api/saves/{SLUG}/statistics")
    assert raw.status_code == 200
    _clean(raw.text)
    s = raw.json()
    assert [m["turn"] for m in s["months"]] == list(range(13))
    assert s["heat_bands"] == ["low", "raised", "high", "severe", "extreme"]
    assert s["strength_bands"] == ["weak", "fair", "strong", "dominant"]
    assert all(0 <= m["heat_band"] < 5 for m in s["months"])
    assert {r["product"] for m in s["months"] for r in m["revenue"]} <= {
        p["key"] for p in s["products"]
    }
    assert s["rivals"], "rivals are recorded every month"
    for series in s["rivals"]:
        for p in series["points"]:
            assert p["strength_low"] in s["strength_bands"]
            assert p["size_band"] in s["size_bands"]
    assert [y["year"] for y in s["comparison"]] == [2006, 2007]
    part = client.get(f"/api/saves/{SLUG}/statistics", params={"from_turn": 3, "to_turn": 5}).json()
    assert [m["turn"] for m in part["months"]] == [3, 4, 5]


def test_guide_help_and_glossary(save_dir: Path, data: GameData) -> None:
    client = TestClient(create_app())
    _new_game(client, guide=True)
    url = f"/api/saves/{SLUG}/guide"
    g = client.get(url).json()
    assert g["eligible"] and g["on"] and not g["skipped"]
    assert len(g["steps"]) == 12
    assert g["current"] == 0
    assert g["steps"][0]["state"] == "open" and g["steps"][1]["state"] == "later"
    g = client.put(url, json={"done": 0}).json()
    assert g["steps"][0]["state"] == "done"
    for _ in range(2):
        assert client.post(f"/api/saves/{SLUG}/advance").status_code == 200
    g = client.get(url).json()
    # Month 1's step checks for an open search; the new game has none yet.
    assert g["steps"][1]["state"] == "open"
    g = client.put(url, json={"skip": 1}).json()
    assert g["steps"][1]["state"] == "skipped"
    assert g["current"] == 2
    g = client.put(url, json={"off_for_good": True}).json()
    assert not g["on"] and g["skipped"]
    assert g["steps"] == []  # no panel: answered from the profile, without reading the save
    g = client.put(url, json={"restart": True}).json()
    assert g["on"] and all(s["state"] in ("open", "later", "checked") for s in g["steps"])

    help_ = client.get("/api/help").json()["screens"]
    assert {"menu", "new", "overview", "history", "statistics"} <= {h["key"] for h in help_}
    terms = client.get("/api/glossary").json()["terms"]
    assert len(terms) >= 60
    assert [t["term"].lower() for t in terms] == sorted(t["term"].lower() for t in terms)


def test_a_save_not_started_from_new_game_earns_nothing(save_dir: Path, data: GameData) -> None:
    make_save(save_dir, data, slug="practice", seed=3)
    client = TestClient(create_app())
    for _ in range(14):
        r = client.post("/api/saves/practice/advance")
        assert r.json()["achievements_earned"] == []
    assert client.get("/api/profile").json()["earned"] == 0
    g = client.get("/api/saves/practice/guide").json()
    assert not g["eligible"] and not g["on"] and g["steps"] == []
    # The guide's switches do nothing for it.
    assert not client.put("/api/saves/practice/guide", json={"on": True}).json()["on"]


def test_a_deleted_save_keeps_its_achievements(save_dir: Path, data: GameData) -> None:
    client = TestClient(create_app())
    _new_game(client)
    for _ in range(3):
        client.post(f"/api/saves/{SLUG}/advance")
    before = client.get("/api/profile").json()["earned"]
    assert before >= 1
    (save_dir / f"{SLUG}.plaza.sqlite").unlink()
    assert client.get("/api/profile").json()["earned"] == before
    assert profile.load(save_dir).earned


def test_start_jobs_refuse_what_they_cannot_build(save_dir: Path, data: GameData) -> None:
    client = TestClient(create_app())
    _new_game(client)
    body = {
        "start": "network_2010",
        "slug": SLUG,
        "org_name": "The Organisation",
        "leader_name": "The Leader",
        "background": "accountant",
    }
    assert client.post("/api/saves/start", json=body).status_code == 409  # the slug is taken
    r = client.post("/api/saves/start", json={**body, "start": "nowhere", "slug": "x"})
    assert r.status_code == 400 and r.json()["code"] == "unknown_start"
    assert client.get("/api/jobs/999").status_code == 404
    starts = client.get("/api/starts").json()
    assert [s["id"] for s in starts["starts"]] == ["network_2010", "organisation_2013"]
    assert [s["date_label"] for s in starts["starts"]] == ["Jan 2010", "Jan 2013"]


def test_the_2010_start_is_built_as_a_job(save_dir: Path, data: GameData) -> None:
    client = TestClient(create_app())
    body = {
        "start": "network_2010",
        "slug": "net",
        "org_name": "The Organisation",
        "leader_name": "The Leader",
        "background": "accountant",
        "seed": 1,
    }
    r = client.post("/api/saves/start", json=body)
    assert r.status_code == 202, r.text
    job = r.json()
    assert job["status"] == "running" and job["months"] == 48
    deadline = time.monotonic() + 600
    while job["status"] == "running" and time.monotonic() < deadline:
        time.sleep(0.5)
        job = client.get(f"/api/jobs/{job['id']}").json()
        assert 0 <= job["month"] <= job["months"]
    assert job["status"] == "done", job
    state = client.get("/api/saves/net/state").json()
    assert state["date_label"] == "Jan 2010"
    assert 20 <= state["members"] < 60  # stage 2
    assert state["standing"] == "leader" and not state["leader_in_custody"]
    chron = client.get("/api/saves/net/history/chronicle").json()
    assert chron["handover_turn"] == 48
    assert any(e["before_handover"] for e in chron["entries"])
    assert client.get("/api/saves/net/guide").json()["eligible"]
    # The builder's years earn nothing; the first month played from the handover can.
    assert client.get("/api/profile").json()["earned"] == 0
    waiting = state["critical_event_id"]  # PL-M10: a rival's war may wait at the handover
    if waiting is not None:
        answered = client.post(f"/api/saves/net/events/{waiting}/answer", json={"choice": "A"})
        assert answered.status_code == 200, answered.text
    r = client.post("/api/saves/net/advance")
    assert r.status_code == 200, r.text
    stamped = {a["key"]: a for a in client.get("/api/profile/achievements").json()["achievements"]}
    assert all(a["start"] == "network_2010" for a in stamped.values() if a["earned"])

"""PL-M17: the Automation API. Areas and owners, Automate everything, the digest after three
months, proposals, taking an area back, "Can't automate yet", Holiday to its end month and
its stops, the inbox's owners' lines, and no hidden value in any response."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from plaza.api.app import create_app
from plaza.sim.data_models import GameData
from tests.integration.test_api_people import HIDDEN_WORDS

NEW = {
    "slug": "auto",
    "org_name": "Org",
    "leader_name": "Ana Reyes",
    "background": "smuggler",
    "seed": 11,
}
SEATS = (
    ("second_in_command", 2),
    ("head_of_security", 8),
    ("head_of_logistics", 5),
    ("chief_accountant", 6),
)
WORDS = (*HIDDEN_WORDS, "quality", "right_from", "spread", "true_score", "mistake")


def _client(seats: bool = True) -> TestClient:
    client = TestClient(create_app())
    assert client.post("/api/saves", json=NEW).status_code == 200
    if seats:
        for seat, pid in SEATS:
            out = client.post(
                "/api/saves/auto/actions",
                json={"kind": "appoint_seat", "seat": seat, "person_id": pid},
            )
            assert out.status_code == 200, out.text
    return client


def _act(client: TestClient, body: dict[str, object]) -> dict[str, object]:
    out = client.post("/api/saves/auto/actions", json=body)
    assert out.status_code == 200, out.text
    result: dict[str, object] = out.json()
    return result


def _no_hidden(payload: object) -> None:
    text = json.dumps(payload).lower()
    for word in WORDS:
        assert word not in text, word


def test_automate_everything_and_read_the_digest(save_dir: Path, data: GameData) -> None:
    client = _client()
    view = client.get("/api/saves/auto/automation").json()
    assert [a["key"] for a in view["areas"]] == [a.key for a in data.automation.areas]
    assert all(a["status"] == "manual" for a in view["areas"])
    assert all(a["candidates"] for a in view["areas"])
    out = _act(client, {"kind": "automate_all"})
    assert out["messages"]
    view = client.get("/api/saves/auto/automation").json()
    assert all(a["status"] == "automated" for a in view["areas"])
    assert all(a["owner"]["id"] != 1 for a in view["areas"])
    for _ in range(3):
        assert client.post("/api/saves/auto/advance").status_code == 200
    digest = client.get("/api/saves/auto/digest").json()
    assert digest is not None and digest["title"].startswith("Your month:")
    assert digest["opening"]  # the template's words without a key
    assert {a["key"] for a in digest["areas"]} == {a.key for a in data.automation.areas}
    inbox = client.get("/api/saves/auto/inbox").json()
    assert inbox["has_digest"]
    assert not any(line["in_digest"] for line in inbox["lines"])
    _no_hidden(client.get("/api/saves/auto/automation").json())
    _no_hidden(digest)


def test_limits_guardrails_and_take_back(save_dir: Path) -> None:
    client = _client()
    _act(client, {"kind": "set_area_owner", "area": "security", "owner_id": 8})
    _act(client, {"kind": "set_area_limit", "area": "security", "limit_cents": 1_000_000})
    _act(
        client,
        {"kind": "set_guardrail", "area": "security", "key": "changes_per_month", "value": 2},
    )
    area = next(
        a
        for a in client.get("/api/saves/auto/automation").json()["areas"]
        if a["key"] == "security"
    )
    assert area["owner"]["id"] == 8 and area["owner"]["owner_kind"] == "seat"
    assert area["limit_cents"] == 1_000_000
    assert next(g for g in area["guardrails"] if g["key"] == "changes_per_month")["value"] == 2
    bad = client.post(
        "/api/saves/auto/actions",
        json={"kind": "set_area_owner", "area": "laundering", "owner_id": 3},
    )
    assert bad.status_code == 400 and bad.json()["code"] == "automation_rule"
    _act(client, {"kind": "set_area_owner", "area": "security", "owner_id": None})
    area = next(
        a
        for a in client.get("/api/saves/auto/automation").json()["areas"]
        if a["key"] == "security"
    )
    assert area["status"] == "manual" and area["owner"] is None


def test_cannot_automate_names_the_fix(save_dir: Path) -> None:
    client = _client(seats=False)
    area = next(
        a
        for a in client.get("/api/saves/auto/automation").json()["areas"]
        if a["key"] == "laundering"
    )
    assert area["status"] == "cannot"
    assert "chief accountant" in area["cannot_reason"]


def test_holiday_runs_to_its_end_month(save_dir: Path) -> None:
    client = _client(seats=False)
    state = client.get("/api/saves/auto/state").json()
    start = state["turn"]
    out = client.post(
        "/api/saves/auto/holiday",
        json={"until": "2006-03", "stop_for_approvals": True, "stop_for_council": True},
    )
    assert out.status_code == 200, out.text
    assert out.json()["active"]
    steps = []
    for _ in range(6):
        step = client.post("/api/saves/auto/holiday/step").json()
        steps.append(step)
        if not step["go_on"]:
            break
    last = steps[-1]
    assert not last["go_on"] and last["reason"] in {"end", "event", "cash", "proposal"}
    if last["reason"] == "end":
        assert client.get("/api/saves/auto/state").json()["turn"] == start + 3
    summary = last["summary"]
    assert summary is not None and summary["months"] == len(steps)
    assert not client.get("/api/saves/auto/holiday").json()["active"]


def test_holiday_stop_plays_no_month(save_dir: Path) -> None:
    client = _client(seats=False)
    turn = client.get("/api/saves/auto/state").json()["turn"]
    client.post("/api/saves/auto/holiday", json={"until": "2006-06"})
    client.post("/api/saves/auto/holiday/stop")
    step = client.post("/api/saves/auto/holiday/step").json()
    assert step["reason"] == "stopped" and not step["go_on"]
    assert client.get("/api/saves/auto/state").json()["turn"] == turn


def test_a_holiday_past_its_limit_is_refused(save_dir: Path) -> None:
    client = _client(seats=False)
    out = client.post("/api/saves/auto/holiday", json={"until": "2009-01"})
    assert out.status_code == 400


def test_n_months_of_holiday_give_the_same_save_as_n_continues(save_dir: Path) -> None:
    """Each Holiday month is one Continue: the same state, books, log and texts."""
    from simcore.state import encode_state

    from plaza.db import saves
    from plaza.db.models import EventTextRow

    client = _client()
    other = {**NEW, "slug": "auto2"}
    assert client.post("/api/saves", json=other).status_code == 200
    for seat, pid in SEATS:
        body = {"kind": "appoint_seat", "seat": seat, "person_id": pid}
        assert client.post("/api/saves/auto2/actions", json=body).status_code == 200
    for slug in ("auto", "auto2"):
        out = client.post(f"/api/saves/{slug}/actions", json={"kind": "automate_all"})
        assert out.status_code == 200, out.text

    start = client.post(
        "/api/saves/auto/holiday",
        json={"until": "2006-08", "stop_for_approvals": False, "stop_for_council": False},
    )
    assert start.status_code == 200, start.text
    months = 0
    while True:
        step = client.post("/api/saves/auto/holiday/step").json()
        months += step["reason"] != "stopped"
        if not step["go_on"]:
            break
    assert months >= 1
    for _ in range(months):
        assert client.post("/api/saves/auto2/advance").status_code == 200

    def read(slug: str) -> tuple[str, str, list[tuple[str, int, str]]]:
        path = saves.open_save(save_dir, slug)
        state, balances = saves.read_state(path)
        with saves.session_for(path) as session:
            texts = sorted((r.kind, r.turn, r.body) for r in session.query(EventTextRow))
        encoded = encode_state(state)
        subs = encoded.get("subs", encoded)  # the game's state, without the save's own meta
        return (
            json.dumps(subs, sort_keys=True, default=str),
            json.dumps(sorted(balances.items()), default=str),
            texts,
        )

    assert read("auto") == read("auto2")

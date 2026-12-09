"""PL-M8 sub-task 11: events through the API.

A save played through the API serves the Inbox (events with described choices, last month's
log lines), takes an answer once (a closed event, an unknown choice and an unknown event are
refused), serves texts (the January year-end report), storylines and History by year. A
critical event blocks Continue with 409 and its id until it is answered; `StateOut` carries
it and the unread count. No response carries a trigger's strength, a cap's base or a hidden
value (SC-0008)."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from fastapi.testclient import TestClient
from simcore.events.models import EventsState, with_event
from simcore.state import CoreState
from sqlalchemy.orm import Session

from plaza.api.app import create_app
from plaza.db import saves
from plaza.sim.data_models import GameData
from tests.support import make_save

SLUG = "ev"
HIDDEN_KEYS = ("strength", "cash_base", "trigger", "hidden", "potential_true", "informant")


def _played(save_dir: Path, data: GameData, months: int) -> TestClient:
    make_save(save_dir, data, slug=SLUG, seed=3)
    client = TestClient(create_app())
    for _ in range(months):
        assert client.post(f"/api/saves/{SLUG}/advance").status_code == 200
    return client


def _no_hidden(text: str) -> None:
    for key in HIDDEN_KEYS:
        assert f'"{key}' not in text, key


def test_inbox_answer_texts_storylines_history(save_dir: Path, data: GameData) -> None:
    client = _played(save_dir, data, 17)
    url = f"/api/saves/{SLUG}"
    raw = client.get(f"{url}/inbox")
    assert raw.status_code == 200
    _no_hidden(raw.text)
    inbox = raw.json()
    assert inbox["date_label"] == "Jun 2007"
    assert inbox["critical_event_id"] is None
    assert inbox["lines"], "last month's log lines"
    # Continue until an event waits.
    for _ in range(6):
        if inbox["unread"]:
            break
        assert client.post(f"{url}/advance").status_code == 200
        inbox = client.get(f"{url}/inbox").json()
    assert inbox["unread"] >= 1
    state = client.get(f"{url}/state").json()
    assert state["inbox_unread"] == inbox["unread"]
    event = next(e for e in inbox["events"] if e["status"] == "open")
    assert len(event["choices"]) >= 2 and event["title"] and event["body"]
    assert all(c["effects"] for c in event["choices"])
    assert event["choices"][0]["do_nothing"] or event["choices"][0]["effects"]
    key = event["choices"][-1]["key"]
    answered = client.post(f"{url}/events/{event['id']}/answer", json={"choice": key})
    assert answered.status_code == 200
    assert answered.json()["event"]["status"] == "answered"
    assert answered.json()["event"]["chosen"] == key
    again = client.post(f"{url}/events/{event['id']}/answer", json={"choice": "A"})
    assert again.status_code == 400 and again.json()["code"] == "invalid_event_action"
    assert client.post(f"{url}/events/999/answer", json={"choice": "A"}).status_code == 404
    after = client.get(f"{url}/inbox").json()
    assert after["unread"] == inbox["unread"] - 1
    # Texts: the January year-end report, written by the adapter in use (the mock in tests).
    texts = client.get(f"{url}/texts", params={"kind": "year_end_report"}).json()["texts"]
    assert texts and texts[0]["date_label"].startswith("Jan 2007")
    assert texts[0]["source"] in ("template", "mock") and texts[0]["body"]  # tests: the mock
    one = client.get(f"{url}/texts/{texts[0]['id']}").json()
    assert one == texts[0]
    assert client.get(f"{url}/texts/99999").status_code == 404
    assert client.get(f"{url}/texts", params={"kind": "nonsense"}).status_code == 422
    # Storylines and History.
    stories = client.get(f"{url}/storylines")
    _no_hidden(stories.text)
    for s in stories.json()["storylines"]:
        assert s["title"] and s["started_label"] and s["events"]
    history = client.get(f"{url}/history/events").json()
    assert history["years"] and history["year"] == history["years"][-1]
    first = client.get(f"{url}/history/events", params={"year": history["years"][0]}).json()
    assert first["events"] or first["texts"]
    assert all(e["status"] in ("answered", "auto", "open") for e in first["events"])


def _make_critical(path: Path) -> int:
    """Turn the newest open event into a waiting critical one (a capture's place)."""
    out: list[int] = []

    def change(_session: Session, state: CoreState) -> CoreState:
        es = state.sub(EventsState)
        event = es.events[-1]
        out.append(event.id)
        return state.with_sub(with_event(es, replace(event, severity="critical", status="open")))

    saves.update_state(path, change)
    return out[0]


def test_a_critical_event_blocks_continue(save_dir: Path, data: GameData) -> None:
    client = _played(save_dir, data, 9)
    url = f"/api/saves/{SLUG}"
    path = saves.open_save(save_dir, SLUG)
    event_id = _make_critical(path)
    before = client.get(f"{url}/state").json()
    assert before["critical_event_id"] == event_id
    refused = client.post(f"{url}/advance")
    assert refused.status_code == 409
    assert refused.json()["code"] == "critical_event_open"
    assert refused.json()["event_id"] == event_id
    assert client.get(f"{url}/state").json()["turn"] == before["turn"]
    assert client.get(f"{url}/inbox").json()["events"][0]["id"] == event_id
    answered = client.post(f"{url}/events/{event_id}/answer", json={"choice": "A"})
    assert answered.status_code == 200
    assert client.get(f"{url}/state").json()["critical_event_id"] is None
    assert client.post(f"{url}/advance").status_code == 200

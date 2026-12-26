"""PL-M15: sit-downs over a save: the screen, a sit-down played, the refusals, the round trip
and the month, the report's words, and the hidden values that never leave."""

from __future__ import annotations

import json
import re
from dataclasses import replace
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient
from simcore_llm.offline import MockLLMAdapter, TemplateAdapter
from simcore_llm.settings import LLMSettings
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from plaza.api.app import create_app
from plaza.db import saves
from plaza.db.models import EventTextRow, LlmCallRow, SitdownsRow
from plaza.db.sitdowns_io import load_sitdowns, write_sitdowns
from plaza.events.service import Meter, write_month
from plaza.sim.data_models import GameData
from plaza.sim.sitdowns.state import Result, Sitdowns, Term, Wait
from tests.support import make_save

SLUG = "x"
HIDDEN = re.compile(r"bar_bp|patience|chance|goodwill|receptive|hidden|factor|zone", re.IGNORECASE)


def _new(save_dir: Path, data: GameData) -> tuple[TestClient, Path]:
    path = make_save(save_dir, data, seed=7, slug=SLUG)
    return TestClient(create_app()), path


def _act(client: TestClient, **body: Any) -> Any:
    return client.post(f"/api/saves/{SLUG}/actions", json=body)


def _view(client: TestClient) -> Any:
    out = client.get(f"/api/saves/{SLUG}/sitdowns")
    assert out.status_code == 200, out.text
    return out.json()


def _supplier(view: Any) -> Any:
    return next(c for c in view["counterparts"] if c["about"] == "supplier" and c["open"])


def _open(client: TestClient) -> Any:
    c = _supplier(_view(client))
    out = _act(client, kind="open_sitdown", about="supplier", subject_id=c["subject_id"])
    assert out.json()["messages"] == [f"The leader sat down with {c['name']}."], out.text
    return c


def test_a_sit_down_over_the_api(save_dir: Path, data: GameData) -> None:
    client, path = _new(save_dir, data)
    c = _open(client)
    view = _view(client)
    assert view["energy_left"] == data.balance.leader.energy.per_month - c["energy"]
    now = view["current"]
    assert now["name"] == c["name"] and now["round_no"] == 1 and now["mood"] == "At ease"
    assert now["steps"][0]["label"] == "3% off the price"
    refused = _act(client, kind="sitdown_round", moves=["common_ground"])
    assert refused.status_code == 400 and refused.json()["code"] == "sitdown_rule"
    assert _act(client, kind="open_sitdown", about="supplier", subject_id=999).status_code == 400
    assert _act(client, kind="open_sitdown", about="bribe", subject_id=1).status_code == 422
    assert _view(client) == view  # a refusal changed nothing
    assert _act(client, kind="sitdown_round", moves=["reason"], fact=0, ask=0).status_code == 200
    state, _ = saves.read_state(path)  # the open sit-down is in the save, draws included
    kept = state.sub(Sitdowns).current
    if kept is not None:
        assert len(kept.rounds) == 1
        assert _act(client, kind="close_sitdown").json()["messages"]
    view = _view(client)
    assert view["current"] is None and view["results"][0]["name"] == c["name"]
    assert len(view["terms"]) == (view["results"][0]["end"] == "agreed")


def test_the_whole_record_round_trips(save_dir: Path, data: GameData) -> None:
    client, path = _new(save_dir, data)
    _open(client)
    kept = saves.read_state(path)[0].sub(Sitdowns)
    assert kept.current is not None  # its hidden draws are compared too
    whole = replace(
        kept,
        terms=(Term("toll", 2, 0, 1, 3000, 5, 16),),
        waits=(Wait("rival", 2, 11),),
        results=(Result(1, "truce", 2, 0, "A Rival", 4, 3, "walked"),),
        proposed_turn=4,
        proposed_wars=(1, 3),
    )
    engine = create_engine("sqlite://")
    SitdownsRow.metadata.create_all(engine, tables=[SitdownsRow.metadata.tables["sitdowns"]])
    with Session(engine) as session:
        assert load_sitdowns(session) == Sitdowns()  # a save from before PL-M15 has no row
        for record in (kept, whole):
            write_sitdowns(session, record)
            session.commit()
            session.expire_all()
            assert load_sitdowns(session) == record


def test_the_month_writes_the_report_through_the_templates(save_dir: Path, data: GameData) -> None:
    client, path = _new(save_dir, data)
    c = _open(client)
    saves.run_turn(path, data)
    write_month(path, data, TemplateAdapter(), Meter(LLMSettings(), save_dir))
    texts = client.get(f"/api/saves/{SLUG}/texts?kind=sitdown_report").json()["texts"]
    assert [t["title"] for t in texts] == [f"A sit-down with {c['name']}"]
    assert texts[0]["source"] == "template" and "nothing agreed" in texts[0]["body"]


def test_a_hostile_draft_is_refused_and_changes_no_state(save_dir: Path, data: GameData) -> None:
    client, path = _new(save_dir, data)
    _open(client)
    saves.run_turn(path, data)
    before, _ = saves.read_state(path)
    prompts: list[str] = []

    def hostile(user: str) -> str:
        prompts.append(user)
        return "They left blood on the table and agreed to 60% off for ever."

    mock = MockLLMAdapter(text={"sitdown_report": hostile})
    write_month(path, data, mock, Meter(LLMSettings(adapter="mock"), save_dir))
    after, _ = saves.read_state(path)
    assert after.sub(Sitdowns) == before.sub(Sitdowns)
    with saves.session_for(path) as s:
        report = s.scalars(select(EventTextRow).where(EventTextRow.kind == "sitdown_report")).one()
        calls = [c for c in s.scalars(select(LlmCallRow)) if c.purpose == "sitdown_report"]
    assert report.source == "template" and "blood" not in report.body
    assert calls and all(c.outcome != "ok" for c in calls)
    assert prompts and not any(HIDDEN.search(p) for p in prompts)


def test_nothing_hidden_leaves(save_dir: Path, data: GameData) -> None:
    client, _path = _new(save_dir, data)
    _open(client)
    assert not HIDDEN.search(json.dumps(_view(client)))
    _act(client, kind="sitdown_round", moves=["respect", "press"], ask=1)
    assert not HIDDEN.search(json.dumps(_view(client)))
    schema = client.get("/openapi.json").json()["components"]["schemas"]
    names = [k for k in schema if k.startswith(("Sitdown", "Counterpart"))]
    assert names and not any(HIDDEN.search(p) for n in names for p in schema[n]["properties"])

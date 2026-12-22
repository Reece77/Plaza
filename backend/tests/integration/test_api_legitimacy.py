"""PL-M19: the legitimacy API over a save: the screen, the actions and their refusals, Explain,
the result and the score, the record's round trip, and the hidden values that never leave."""

from __future__ import annotations

import json
import re
from dataclasses import replace
from pathlib import Path

from fastapi.testclient import TestClient
from simcore_db.turns import run_in_transaction

from plaza.api.app import create_app
from plaza.db import saves
from plaza.db.state_io import insert_new, write_log
from plaza.sim.books_state import Books
from plaza.sim.corridors import enter_region, live_data
from plaza.sim.data_models import GameData
from plaza.sim.legitimacy.state import Attempt, Legitimacy
from tests.exit_support import group_game, leader_case, restoring_entries
from tests.unit.test_corridors import PACIFIC

HIDDEN = re.compile(r"chance|discovered|undiscovered_case|true_odds|draw", re.IGNORECASE)


def _save(save_dir: Path, game: object, slug: str = "x") -> TestClient:
    path = saves.save_path(save_dir, slug)
    save_dir.mkdir(parents=True, exist_ok=True)
    saves.MIGRATOR.upgrade_new(path)
    entries = restoring_entries(game.data, game.balances)  # type: ignore[attr-defined]

    def persist(session: object) -> None:
        insert_new(session, game.state, entries)  # type: ignore[arg-type,attr-defined]
        write_log(session, game.log)  # type: ignore[arg-type,attr-defined]

    run_in_transaction(saves._sessions(path), persist)
    return TestClient(create_app())


def _act(client: TestClient, **body: object) -> object:
    return client.post("/api/saves/x/actions", json=body)


def test_the_screen_the_actions_and_a_refusal(save_dir: Path, data: GameData) -> None:
    client = _save(save_dir, group_game(data))
    view = client.get("/api/saves/x/legitimacy").json()
    assert view["status"] == "ready" and view["can_declare"]
    assert [c["key"] for c in view["conditions"]] == ["wealth", "clean_years", "heat", "case"]
    assert all(c["met"] and c["progress_pct"] == 100 for c in view["conditions"])
    out = _act(client, kind="expand_business", front_id=1)
    assert out.status_code == 200, out.text  # type: ignore[attr-defined]
    assert out.json()["messages"] == ["Retail is building level 3."]  # type: ignore[attr-defined]
    out = _act(client, kind="set_laundering", front_id=1, amount_cents=100)
    assert out.status_code == 400  # type: ignore[attr-defined]
    out = _act(client, kind="declare_exit")
    assert out.json()["messages"] == ["The exit is declared. The review has begun."]  # type: ignore[attr-defined]
    view = client.get("/api/saves/x/legitimacy").json()
    assert view["in_review"] and view["review_months_done"] == 0 and view["nearness_pct"] == 100
    refused = _act(client, kind="declare_exit")
    assert refused.status_code == 400  # type: ignore[attr-defined]
    assert client.get("/api/saves/x/exit").status_code == 409
    assert client.get("/api/saves/x/score").status_code == 409
    assert client.get("/api/saves/x/legitimacy/explain/nothing").status_code == 400


def test_nothing_hidden_leaves(save_dir: Path, data: GameData) -> None:
    game = group_game(data)
    leader_case(game, discovered=False)
    client = _save(save_dir, game)
    plain = _save(save_dir, group_game(data), "y")
    paths = ["legitimacy"] + [
        f"legitimacy/explain/{s}"
        for s in ("wealth", "clean_years", "heat", "case", "scrutiny", "trace")
    ]
    for path in paths:
        got = client.get(f"/api/saves/x/{path}")
        assert got.status_code == 200, got.text
        assert got.json() == plain.get(f"/api/saves/y/{path}").json()
        keys = re.findall(r'"([a-z_]+)":', json.dumps(got.json()))
        assert not [k for k in keys if HIDDEN.search(k)], path


def test_the_exit_shows_its_result_and_score(save_dir: Path, data: GameData) -> None:
    from dataclasses import replace

    from plaza.sim.state import LAWFUL_EXIT, SaveInfo

    game = group_game(data)
    group = replace(game.state.sub(Legitimacy), exit_turn=0, attempts=(Attempt(0, 0, "complete"),))
    info = replace(game.state.sub(SaveInfo), ended_turn=0)
    game.state = game.state.with_sub(group).with_sub(info).with_meta(status=LAWFUL_EXIT)
    client = _save(save_dir, game)
    assert client.get("/api/saves/x/state").json()["status"] == "lawful_exit"
    result = client.get("/api/saves/x/exit").json()
    assert result["score"] == client.get("/api/saves/x/score").json()
    assert result["score"]["total"] == sum(x["points"] for x in result["score"]["lines"])
    assert result["wealth_retained_cents"] >= result["group_value_cents"] > 0


def test_the_record_round_trips(save_dir: Path, data: GameData) -> None:
    game = group_game(data, fronts=1)
    _save(save_dir, game)
    state, _ = saves.read_state(saves.save_path(save_dir, "x"))
    assert state.sub(Legitimacy) == game.state.sub(Legitimacy)


def test_a_business_in_an_entered_region_reads_from_the_live_map(
    save_dir: Path, data: GameData
) -> None:
    """PL-M14a: a region's plazas are in the data only once it is entered, so every read here
    goes through the save's live map."""
    game = group_game(data)
    state, _entries, _log = enter_region(game.state, game.rng, data, PACIFIC)
    live = live_data(state, data)
    base = {p.id for p in data.plazas.plazas}
    plaza = next(p for p in live.plazas.plazas if p.id not in base)
    books = state.sub(Books)
    game.state = state.with_sub(books.put_front(replace(books.fronts[0], plaza_id=plaza.id)))
    client = _save(save_dir, game)
    out = client.get("/api/saves/x/legitimacy")
    assert out.status_code == 200, out.text
    assert plaza.name in [b["plaza"] for b in out.json()["businesses"]]

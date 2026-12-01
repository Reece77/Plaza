"""The Recruitment API and actions (PL-M1b sub-tasks 12-15): a member recruited end to end
through the API, actions in their own transactions with an action log, the mapper with
recruitment state, and the hidden-value guarantee over a full API dump (SC-0008)."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from fastapi.testclient import TestClient
from simcore.state import encode_state, state_digest

from plaza.api.app import create_app
from plaza.db import saves, state_io
from plaza.sim.actions import MakeOffer, Meet, OpenSearch, Promote, SetPayPolicy
from plaza.sim.data_models import GameData
from plaza.sim.members import Members
from plaza.sim.recruitment import Recruitment
from tests.integration.test_api_people import HIDDEN_WORDS
from tests.support import Game

NEW = {
    "slug": "rec",
    "org_name": "Org",
    "leader_name": "Ana Reyes",
    "background": "fixer",
    "seed": 21,
}
SPONSOR = 2  # the cell leader


def _act(client: TestClient, body: dict[str, object]) -> dict[str, object]:
    response = client.post("/api/saves/rec/actions", json=body)
    assert response.status_code == 200, response.text
    return response.json()  # type: ignore[no-any-return]


def _recruit_one(client: TestClient) -> int:
    _act(
        client,
        {
            "kind": "open_search",
            "sponsor_id": SPONSOR,
            "region": "producing_region",
            "role": "courier",
            "channel": "vouched",
        },
    )
    client.post("/api/saves/rec/advance")
    rec = client.get("/api/saves/rec/recruitment").json()
    recruit = rec["recruits"][0]
    _act(client, {"kind": "meet", "candidate_id": recruit["id"]})
    pay = recruit["ask_monthly_cents"] * 2
    hint = client.get(
        "/api/saves/rec/recruitment/offer-hint",
        params={"candidate_id": recruit["id"], "monthly_cents": pay},
    ).json()
    assert hint["hint"] == "likely" and hint["ask_monthly_cents"] == recruit["ask_monthly_cents"]
    _act(client, {"kind": "make_offer", "candidate_id": recruit["id"], "monthly_cents": pay})
    client.post("/api/saves/rec/advance")
    return int(recruit["id"])


def test_a_member_is_recruited_end_to_end(save_dir: Path, data: GameData) -> None:
    client = TestClient(create_app())
    client.post("/api/saves", json=NEW)
    rec = client.get("/api/saves/rec/recruitment").json()
    assert [r["zone"] for r in rec["regions"]] == [z.zone for z in data.balance.regions.zones]
    assert rec["policy_mode"] == "match" and rec["pools"] == [] and rec["recruits"] == []
    assert "lieutenant" not in {r["key"] for r in rec["roles"]}
    pid = _recruit_one(client)
    roster = client.get("/api/saves/rec/people").json()
    joined = next(m for m in roster if m["id"] == pid)
    assert joined["sponsor_id"] == SPONSOR and joined["region"] == "producing_region"
    assert joined["pay_monthly_cents"] > 0 and joined["morale_band"] is not None
    after = client.get("/api/saves/rec/recruitment").json()
    assert after["offers"][0]["status"] == "accepted"
    assert any("joined" in e["text"] for e in after["recent"])
    leader = roster[0]
    assert leader["pay_monthly_cents"] == 0 and leader["morale_band"] is None


def test_actions_errors_and_the_action_log(save_dir: Path) -> None:
    client = TestClient(create_app())
    client.post("/api/saves", json=NEW)
    bad = client.post(
        "/api/saves/rec/actions",
        json={"kind": "open_search", "sponsor_id": 2, "region": "mars", "role": "courier",
              "channel": "vouched"},
    )  # fmt: skip
    assert bad.status_code == 400 and bad.json()["code"]
    missing = client.post("/api/saves/rec/actions", json={"kind": "meet", "candidate_id": 999})
    assert missing.status_code == 404
    out = _act(client, {"kind": "promote", "person_id": 9})
    assert out["messages"] and "promoted" in out["messages"][0]
    _act(client, {"kind": "set_pay_policy", "mode": "lag", "pct_bp": 8000})
    _act(client, {"kind": "change_role", "person_id": 9, "role": "courier"})
    path = saves.open_save(save_dir, "rec")
    with sqlite3.connect(path) as db:
        rows = db.execute("SELECT seq, turn, kind, payload_json FROM action_log").fetchall()
    assert [(r[0], r[2]) for r in rows] == [
        (1, "promote"),
        (2, "set_pay_policy"),
        (3, "change_role"),
    ]
    assert json.loads(rows[1][3]) == {"mode": "lag", "pct_bp": 8000}
    roster = client.get("/api/saves/rec/people").json()
    nine = next(m for m in roster if m["id"] == 9)
    assert nine["rank"] == "member" and nine["role"] == "courier"


def test_a_save_plays_like_the_pure_sim(save_dir: Path, data: GameData) -> None:
    """Actions and months through the save give the same state as in memory."""
    client = TestClient(create_app())
    client.post("/api/saves", json=NEW)
    _recruit_one(client)
    _act(client, {"kind": "set_pay_policy", "mode": "lag", "pct_bp": 8000})
    for _ in range(6):
        client.post("/api/saves/rec/advance")
    saved, saved_balances = saves.read_state(saves.open_save(save_dir, "rec"))

    game = Game(data, seed=21, background="fixer", leader_name="Ana Reyes")
    game.act(OpenSearch(SPONSOR, "producing_region", "courier", "vouched"))
    game.advance()
    rec = game.state.sub(Recruitment)
    pid = rec.candidates[0].person_id
    game.act(Meet(pid))
    game.act(MakeOffer(pid, rec.candidates[0].ask_cents // 12 * 2))
    game.advance()
    game.act(SetPayPolicy("lag", 8000))
    game.advance(6)
    # the save's name is its slug, so compare the sub-states rather than the whole state
    assert saved.sub(Members) == game.state.sub(Members)
    assert saved.sub(Recruitment) == game.state.sub(Recruitment)
    assert {k: v for k, v in saved_balances.items() if v} == {
        k: v for k, v in game.balances.items() if v
    }


def test_the_mapper_round_trips_recruitment(save_dir: Path, data: GameData) -> None:
    game = Game(data, seed=4)
    game.act(OpenSearch(SPONSOR, "transit_corridor", "producer", "vouched"))
    game.advance()
    pid = game.state.sub(Recruitment).candidates[0].person_id
    game.act(Meet(pid))
    game.act(MakeOffer(pid, 999_00))
    game.act(Promote(9))
    game.advance(3)
    path = save_dir / "m.plaza.sqlite"
    save_dir.mkdir(parents=True, exist_ok=True)
    saves.MIGRATOR.upgrade_new(path)
    with saves.session_for(path) as session:
        state_io.insert_new(session, game.state, ())
        session.commit()
    again, _ = saves.read_state(path)
    assert encode_state(again) == encode_state(game.state)
    assert state_digest(again) == state_digest(game.state)


def test_no_hidden_value_in_any_response_with_recruitment(save_dir: Path, data: GameData) -> None:
    client = TestClient(create_app())
    client.post("/api/saves", json=NEW)
    _recruit_one(client)
    _act(client, {"kind": "promote", "person_id": 9})
    _act(client, {"kind": "set_pay_policy", "mode": "lag", "pct_bp": 7000})  # underpaid
    _act(
        client,
        {"kind": "open_search", "sponsor_id": 1, "region": "consumer_market", "role": "fixer",
         "channel": "vouched"},
    )  # fmt: skip
    for _ in range(24):
        client.post("/api/saves/rec/advance")
    rec = client.get("/api/saves/rec/recruitment").json()
    parts = [
        client.get("/openapi.json").text,
        client.get("/api/saves/rec/state").text,
        client.get("/api/saves/rec/people").text,
        json.dumps(rec),
    ]
    parts += [
        client.get(f"/api/saves/rec/people/{m['id']}").text
        for m in client.get("/api/saves/rec/people").json()
    ]
    for r in rec["recruits"]:
        parts.append(client.get(f"/api/saves/rec/recruitment/recruits/{r['id']}").text)
        parts.append(
            client.get(
                "/api/saves/rec/recruitment/offer-hint",
                params={"candidate_id": r["id"], "monthly_cents": r["ask_monthly_cents"]},
            ).text
        )
        met = client.post("/api/saves/rec/actions", json={"kind": "meet", "candidate_id": r["id"]})
        parts.append(met.text)
    assert rec["recruits"], "the dump must include recruits"
    lowered = "\n".join(parts).lower()
    for word in HIDDEN_WORDS:
        assert word not in lowered, word
    state, _ = saves.read_state(saves.open_save(save_dir, "rec"))
    text = " ".join(parts[1:])
    for person in state.sub(Members).people:
        secrets = [*(v for _, v in person.hidden.items), person.potential_ability]
        for value in (v for v in secrets if v != round(v, 1)):
            assert repr(value) not in text
            assert f"{value:.6f}" not in text
            assert f"{value:.2f}" not in text

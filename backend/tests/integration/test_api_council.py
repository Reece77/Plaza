"""PL-M6: the council through the API and the save. A game holding two plazas with a
lieutenant appointed to each, played to the December agenda in memory, is written to a save;
the API then serves the council and its Explain, takes proposals, lobbying and refusals, plays
the meeting, and keeps the save equal to the pure sim. No response carries ambition, informant
risk or another hidden value (SC-0008)."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient
from simcore.kernel.ledger import LedgerEntry

from plaza.api.app import create_app
from plaza.db import saves, state_io
from plaza.sim.books import DIRTY_CASH
from plaza.sim.council import AMBITION
from plaza.sim.council_actions import AppointHolder
from plaza.sim.council_state import Council
from plaza.sim.data_models import GameData
from plaza.sim.members import Members
from plaza.sim.setup import new_game
from tests.integration.test_api_people import HIDDEN_WORDS
from tests.support import Game
from tests.unit.test_council import MEETING_TURN, act, bal, hold, lieutenants, plazas_to_hold

SLUG = "cn"
SEED = 7


def council_save(save_dir: Path, data: GameData) -> tuple[Path, Game, list[int]]:
    """Two held plazas with a lieutenant each, played to December (the agenda open)."""
    game = Game(data, SEED)
    entries: list[LedgerEntry] = list(
        new_game(
            name=f"g{SEED}",
            master_seed=SEED,
            org_name="The Organisation",
            leader_name="The Leader",
            background="smuggler",
            scenario_id=data.scenarios.default_scenario,
            difficulty=data.scenarios.default_difficulty,
            ironman=False,
            data=data,
        ).ledger_entries
    )
    plazas = plazas_to_hold(data, 2)
    game.state = hold(game.state, data, plazas)
    game.state, people = lieutenants(game.state, 2)
    for plaza_id, person_id in zip(plazas, people, strict=True):
        out = act(game, AppointHolder(plaza_id, person_id))
        entries += out.entries  # type: ignore[attr-defined]
    while game.state.turn < MEETING_TURN:
        entries += game.advance().ledger_entries
    path = save_dir / f"{SLUG}.plaza.sqlite"
    save_dir.mkdir(parents=True, exist_ok=True)
    saves.MIGRATOR.upgrade_new(path)
    with saves.session_for(path) as session:
        state_io.insert_new(session, game.state, entries)
        session.commit()
    return path, game, people


def _act(client: TestClient, body: dict[str, object]) -> object:
    return client.post(f"/api/saves/{SLUG}/actions", json=body)


def test_the_council_through_the_api(save_dir: Path, data: GameData) -> None:
    path, game, (a, b) = council_save(save_dir, data)
    client = TestClient(create_app())
    council = client.get(f"/api/saves/{SLUG}/council").json()
    assert council["standing"] == "leader" and council["rate_bp"] == 2000
    assert [m["person_id"] for m in council["members"]] == [a, b]
    assert council["seats_filled"] == 2 and council["date_label"] == "Dec 2006"
    tribute, expansion = council["agenda"]
    assert (tribute["kind"], expansion["kind"]) == ("tribute", "expansion")
    assert 0 <= tribute["low_bp"] <= tribute["high_bp"] <= 10_000
    state = client.get(f"/api/saves/{SLUG}/state").json()
    assert state["council_seats"] == 2 and state["next_meeting_label"] == "Dec 2006"

    for m in council["members"]:
        ex = client.get(f"/api/saves/{SLUG}/council/explain/confidence/{m['person_id']}").json()
        assert abs(sum(line["value"] for line in ex["lines"]) - m["confidence"]) < 1e-6
        tr = client.get(f"/api/saves/{SLUG}/council/explain/tribute/{m['plaza_id']}").json()
        assert sum(line["value"] for line in tr["lines"]) == tr["total"] == m["earnings_cents"]
    motion = client.get(f"/api/saves/{SLUG}/council/motions/{tribute['id']}/explain").json()
    assert motion["total"] == tribute["pass_bp"] and len(motion["lines"]) == 2

    # Proposals and lobbying; refusals are 400 or 404 and change nothing.
    assert _act(client, {"kind": "propose", "motion_id": 1, "value": 1500}).status_code == 200
    r = _act(client, {"kind": "lobby", "motion_id": 1, "person_id": a, "method": "payment"})
    assert r.status_code == 200
    before = client.get(f"/api/saves/{SLUG}/council").json()
    for body, status in (
        ({"kind": "propose", "motion_id": 1, "value": 2250}, 400),
        ({"kind": "propose", "motion_id": 99, "value": 1500}, 404),
        ({"kind": "lobby", "motion_id": 1, "person_id": a, "method": "payment"}, 400),
        ({"kind": "cast_vote", "motion_id": 1, "yes": True}, 400),
        ({"kind": "appoint_holder", "plaza_id": 4, "person_id": a}, 400),
    ):
        r = _act(client, body)
        assert r.status_code == status, (body, r.text)
    assert client.get(f"/api/saves/{SLUG}/council").json() == before
    assert before["agenda"][0]["proposal"] == 1500
    assert client.get(f"/api/saves/{SLUG}/council/motions/1/explain").status_code == 200

    # The meeting: the minutes, and the save plays like the pure sim.
    client.post(f"/api/saves/{SLUG}/advance")
    after = client.get(f"/api/saves/{SLUG}/council").json()
    assert after["agenda"] == [] and {m["id"] for m in after["past"]} == {1, 2}
    assert all(m["status"] in ("passed", "failed") for m in after["past"])
    assert client.get(f"/api/saves/{SLUG}/council/motions/1/explain").status_code == 400

    from plaza.sim.council_actions import Lobby, Propose

    act(game, Propose(1, 1500))
    act(game, Lobby(1, a, "payment"))
    game.advance()
    saved, balances = saves.read_state(path)
    assert saved.sub(Council) == game.state.sub(Council)
    assert saved.sub(Members) == game.state.sub(Members)
    assert balances.get((1, DIRTY_CASH, "USD"), 0) == bal(game, DIRTY_CASH)


def test_no_hidden_value_in_any_council_response(save_dir: Path, data: GameData) -> None:
    path, _game, people = council_save(save_dir, data)
    client = TestClient(create_app())
    council = client.get(f"/api/saves/{SLUG}/council").json()
    parts = [
        client.get("/openapi.json").text,
        json.dumps(council),
        client.get(f"/api/saves/{SLUG}/state").text,
        client.get(f"/api/saves/{SLUG}/map").text,
    ]
    for m in council["members"]:
        parts.append(
            client.get(f"/api/saves/{SLUG}/council/explain/confidence/{m['person_id']}").text
        )
        parts.append(client.get(f"/api/saves/{SLUG}/council/explain/tribute/{m['plaza_id']}").text)
        parts.append(client.get(f"/api/saves/{SLUG}/people/{m['person_id']}").text)
    for motion in council["agenda"]:
        parts.append(client.get(f"/api/saves/{SLUG}/council/motions/{motion['id']}/explain").text)
    parts.append(_act(client, {"kind": "lobby", "motion_id": 1, "person_id": people[0],
                               "method": "sitdown"}).text)  # fmt: skip
    lowered = "\n".join(parts).lower()
    for word in HIDDEN_WORDS:
        assert word not in lowered, word
    # Ambition is shown on Person as a revealed range; the council's own responses never
    # name it (it only breaks a challenger tie, inside the engine).
    council_only = [p for p in parts[1:] if '"subject"' in p or '"agenda"' in p]
    assert len(council_only) >= 3 and "ambition" not in "\n".join(council_only).lower()
    state, _ = saves.read_state(path)
    text = " ".join(parts[1:])
    for person in state.sub(Members).people:
        secrets = [
            *(v for _, v in person.hidden.items),
            person.potential_ability,
            float(person.personality[AMBITION]),
        ]
        for value in (v for v in secrets if v != round(v, 1)):
            assert repr(value) not in text
            assert f"{value:.6f}" not in text
            assert f"{value:.2f}" not in text

"""PL-M7b: wars and alliances through the API and the save (sub-task 24). On the war fixture
(the warlord reference player with its war crew formed next to a rival's plaza): sending the
crew opens a war; intensity, spending and a truce go through `POST /actions`; the wars, one
war, Explain on strength and shift and the alliances are served; no response carries a
front's noise or a rival's control, cost, heat or spending (SC-0008); and a month at war
round-trips through the save (schema v13)."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient
from simcore.state import encode_state

from plaza.api.app import create_app
from plaza.db import saves
from plaza.sim.data_models import GameData
from plaza.sim.state import PLAYER_ORG_ID
from tests.e2e_fixture import build, war_ready

SLUG = "war"
HIDDEN_KEYS = ("noise_bp", "personality", "truce_bp", "relation_weight")


def _act(client: TestClient, body: dict[str, object]) -> dict[str, object]:
    out = client.post(f"/api/saves/{SLUG}/actions", json=body)
    assert out.status_code == 200, out.text
    return out.json()  # type: ignore[no-any-return]


def test_a_war_through_the_api_and_the_save(save_dir: Path, data: GameData) -> None:
    _game, unit_id, plaza = war_ready(data)
    path = build(save_dir, SLUG)
    client = TestClient(create_app())
    before = client.get(f"/api/saves/{SLUG}/wars").json()["wars"]
    assert all(w["player_role"] == "none" for w in before)  # rivals' wars only

    said = _act(client, {"kind": "assign_unit", "unit_id": unit_id, "plaza_id": plaza})
    assert said["messages"]
    wars = client.get(f"/api/saves/{SLUG}/wars").json()["wars"]
    mine = [w for w in wars if PLAYER_ORG_ID in (w["attacker"]["org_id"], w["defender"]["org_id"])]
    assert len(mine) == 1
    war = mine[0]
    wid = war["id"]

    _act(client, {"kind": "set_war_intensity", "war_id": wid, "level": "all_out"})
    _act(client, {"kind": "set_war_spending", "war_id": wid, "monthly_cents": 400_000})
    bad = client.post(
        f"/api/saves/{SLUG}/actions",
        json={"kind": "set_war_intensity", "war_id": 999, "level": "pressure"},
    )
    assert bad.status_code == 404
    one = client.get(f"/api/saves/{SLUG}/wars/{wid}").json()
    assert one["attacker"]["intensity"] == "all_out"
    assert one["attacker"]["spending_cents"] == 400_000
    assert one["defender"]["cost_cents"] is None and one["defender"]["heat_bp"] is None
    assert client.get(f"/api/saves/{SLUG}/wars/999").status_code == 404

    mine_ex = client.get(f"/api/saves/{SLUG}/wars/{wid}/explain/strength/{plaza}").json()
    assert mine_ex["exact"] and sum(line["value"] for line in mine_ex["lines"]) == mine_ex["base"]
    rival = one["defender"]["org_id"]
    theirs = client.get(
        f"/api/saves/{SLUG}/wars/{wid}/explain/strength/{plaza}", params={"org_id": rival}
    ).json()
    assert not theirs["exact"] and theirs["low"] <= theirs["high"]

    assert client.post(f"/api/saves/{SLUG}/advance").status_code == 200
    shift = client.get(f"/api/saves/{SLUG}/wars/{wid}/explain/shift/{plaza}").json()
    assert sum(line["value"] for line in shift["lines"]) == shift["total"]
    month = client.get(f"/api/saves/{SLUG}/wars/{wid}").json()
    assert month["months"] == 1 and month["attacker"]["cost_cents"] > 0

    served = [
        client.get(f"/api/saves/{SLUG}/wars").text,
        client.get(f"/api/saves/{SLUG}/wars/{wid}").text,
        client.get(f"/api/saves/{SLUG}/alliances").text,
        json.dumps(theirs),
        json.dumps(shift),
    ]
    for text in served:
        for key in HIDDEN_KEYS:
            assert f'"{key}"' not in text, key
    after = client.get(f"/api/saves/{SLUG}/wars/{wid}").json()
    if after["status"] == "active":
        rival_fronts = [f for f in after["fronts"] if f["holder"] == after["defender"]["name"]]
        assert all(f["control_bp"] is None for f in rival_fronts)
        _act(client, {"kind": "propose_truce", "war_id": wid})

    result = saves.run_turn(path, data)
    assert encode_state(saves.read_state(path)[0]) == encode_state(result.new_state)
    assert client.get(f"/api/saves/{SLUG}/alliances").status_code == 200

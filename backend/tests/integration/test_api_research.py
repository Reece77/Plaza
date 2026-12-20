"""PL-M11 sub-task 8: research through the API. The Research screen, the three actions through
`/actions` (a refusal is 400), a node's Explain, and the Rival page's bands. No response carries
a project's exact progress or a rival's nodes (SC-0008)."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from plaza.api.app import create_app
from plaza.sim.data_models import GameData
from tests.support import make_save

SLUG = "rs"


def _client(save_dir: Path, data: GameData) -> TestClient:
    make_save(save_dir, data, slug=SLUG, seed=3)
    return TestClient(create_app())


def _act(client: TestClient, body: dict[str, object]) -> int:
    return client.post(f"/api/saves/{SLUG}/actions", json=body).status_code


def test_research_through_the_api(save_dir: Path, data: GameData) -> None:
    client = _client(save_dir, data)
    screen = client.get(f"/api/saves/{SLUG}/research").json()
    assert [b["key"] for b in screen["branches"]] == [b.key for b in data.research.branches]
    nodes = {n["key"]: n for b in screen["branches"] for n in b["nodes"]}
    assert nodes["routing_1"]["status"] == "available"
    assert nodes["routing_2"]["status"] == "locked" and "first" in nodes["routing_2"]["reason"]
    assert nodes["tier_makeshift"]["status"] == "known"
    member = screen["members"][0]["id"]
    assert _act(client, {"kind": "start_research", "node": "routing_1"}) == 200
    assert _act(client, {"kind": "start_research", "node": "reliable_crews_1"}) == 400
    body = {"kind": "assign_researcher", "branch": "logistics", "person_id": member}
    assert _act(client, body) == 200
    assert client.post(f"/api/saves/{SLUG}/advance").status_code == 200
    screen = client.get(f"/api/saves/{SLUG}/research").json()
    (project,) = screen["projects"]
    assert project["node"] == "routing_1" and project["researcher_id"] == member
    assert 0 <= project["progress_tenths"] <= 9
    assert project["months_left_lo"] <= project["months_left_hi"]
    assert (
        project["paid_cents"] + project["to_pay_cents"]
        == data.research.by_key("routing_1").project_cost()[0]
    )  # type: ignore[union-attr]
    assert screen["spent_cents"] == project["paid_cents"]
    assert "progress_bp" not in json.dumps(screen)
    assert _act(client, {"kind": "stop_research", "branch": "logistics"}) == 200
    explain = client.get(f"/api/saves/{SLUG}/research/concealment_1/explain").json()
    assert explain["title"] == "Concealment I"
    units = {line["unit"] for line in explain["notes"]}
    assert "level" in units  # the agency's level against the rating, as levels
    assert client.get(f"/api/saves/{SLUG}/research/nothing/explain").status_code == 400


def test_a_rivals_research_shows_as_bands_only(save_dir: Path, data: GameData) -> None:
    client = _client(save_dir, data)
    for _ in range(13):
        assert client.post(f"/api/saves/{SLUG}/advance").status_code == 200
    rivals = client.get(f"/api/saves/{SLUG}/rivals").json()["rivals"]
    node_keys = {n.key for n in data.research.nodes}
    for r in rivals:
        page = client.get(f"/api/saves/{SLUG}/rivals/{r['id']}").json()
        assert page["research"]
        assert {b["band"] for b in page["research"]} <= {"none", "some", "much"}
        text = json.dumps(page)
        assert not any(f'"{k}"' in text for k in node_keys)
        assert "progress" not in text
    screen = json.dumps(client.get(f"/api/saves/{SLUG}/research").json())
    assert "rival" not in screen

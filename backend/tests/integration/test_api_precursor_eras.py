"""PL-M12 sub-task 5: precursor eras and the race through the API and `plaza inspect`, on the
e2e fixture save in November 2017. No unlisted precursor's name, unprompted family or rival's
research reaches a response (SC-0008, ADR PL-0008)."""

from __future__ import annotations

import re
from pathlib import Path

from fastapi.testclient import TestClient
from typer.testing import CliRunner

from plaza.api.app import create_app
from plaza.cli import app
from plaza.db import saves
from plaza.sim.data_models import GameData
from plaza.sim.research.state import Known, Research
from plaza.sim.rivals_state import Rivals
from tests.e2e_fixture import build
from tests.support import make_save

HIDDEN = re.compile(r"reliability|rival_known|rival_projects|progress_bp", re.I)
UNLISTED = re.compile(r"norfentanyl|4-AP\b|piperidone|APAA|MAPA", re.I)
BASE = "/api/saves/race"


def test_a_new_game_shows_no_race_and_todays_values(save_dir: Path, data: GameData) -> None:
    make_save(save_dir, data, slug="new", seed=3)
    client = TestClient(create_app())
    chain = client.get("/api/saves/new/supply-chain").json()
    assert chain["race"] == []
    keys = {f["key"] for f in chain["families"]}
    eras = {f.family for f in data.precursor_eras.families}
    assert keys == {f.key for f in data.process_families.families} - eras
    for n in chain["nodes"]:
        assert (n["era"] is not None) == (n["node_kind"] == "precursor")
        if n["era"]:
            assert n["cost_cents"] == n["era"]["base_cost_cents"]
            assert n["era"]["era"] == "listed" and n["era"]["named"]
    out = client.get("/api/saves/new/supply-chain/fentanyl_2a/explain")
    assert out.status_code == 400 and out.json()["code"]


def test_the_race_through_the_api_and_the_cli(save_dir: Path, data: GameData) -> None:
    path = build(save_dir, "race")
    client = TestClient(create_app())
    text = client.get(f"{BASE}/supply-chain").text
    assert not HIDDEN.search(text) and not UNLISTED.search(text)
    chain = client.get(f"{BASE}/supply-chain").json()
    nodes = {n["key"]: n for n in chain["nodes"]}
    npp = nodes["npp"]
    assert npp["cost_cents"] == npp["era"]["base_cost_cents"] * 3 // 2
    (control, *_rest) = [c for c in npp["era"]["controls"] if c["kind"] == "listing"]
    assert control["in_force"] and control["lands_label"] == "Oct 2017"
    assert (control["cost_bp"], control["risk_bp"], control["tracking"]) == (5000, 3000, 1)
    second = nodes["fentanyl_2a"]
    assert second["name"] == "Unlisted fentanyl precursor 1" and second["control_list"] is None
    assert second["era"]["era"] == "unlisted" and second["era"]["controls"] == []
    assert second["suppliers"] and "fentanyl_3a" not in nodes and "meth_3a" not in nodes
    (race,) = chain["race"]
    row = {r["family"]: r for r in race["rows"]}["fentanyl_era_2"]
    assert (row["state"], row["opens_label"]) == ("can_start", "Oct 2019")

    kinds = client.get(f"{BASE}/supply-chain/npp/explain").json()
    assert [x["kind"] for x in kinds] == ["cost", "risk", "tracking"]
    assert all(sum(x["value"] for x in k["lines"]) == k["total"] for k in kinds)
    assert kinds[0]["total"] == npp["cost_cents"]
    (lead,) = client.get(f"{BASE}/supply-chain/fentanyl_era_2/explain").json()
    assert (lead["kind"], lead["total"]) == ("lead", 10_000)
    for hidden in ("fentanyl_3a", "fentanyl_era_3", "nothing"):  # one answer for all three
        out = client.get(f"{BASE}/supply-chain/{hidden}/explain")
        assert out.status_code == 400 and "nothing to explain" in out.text
    research = client.get(f"{BASE}/research").text
    assert "family_fentanyl_era_2" in research and "family_fentanyl_era_3" not in research

    # a rival's project shows nowhere until it is first through, and then only its name
    def through(_session: object, state: object) -> object:
        research = state.sub(Research)  # type: ignore[attr-defined]
        rival = state.sub(Rivals).active()[0]  # type: ignore[attr-defined]
        row = Known(rival.id, "family_fentanyl_era_2", state.turn - 1)  # type: ignore[attr-defined]
        return state.with_sub(research.with_known(row, True))  # type: ignore[attr-defined]

    saves.update_state(path, through)  # type: ignore[arg-type]
    state, _ = saves.read_state(path)
    (race,) = client.get(f"{BASE}/supply-chain").json()["race"]
    row = {r["family"]: r for r in race["rows"]}["fentanyl_era_2"]
    name = state.sub(Rivals).active()[0].name
    assert row["first"] == {"name": name, "you": False, "date_label": "Oct 2017"}
    assert row["state"] == "can_start" and row["lead_months"] == 0

    out = CliRunner().invoke(app, ["inspect", "--save", "race"])
    assert out.exit_code == 0, out.output
    assert "Precursor: NPP (listed;" in out.output
    assert "Precursor: Unlisted fentanyl precursor 1 (unlisted;" in out.output
    assert f"open to all Oct 2019; first through {name}, Oct 2017)" in out.output
    assert not UNLISTED.search(out.output)

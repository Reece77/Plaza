"""PL-M7d: cut and quality through the API and the save. The cut through the actions endpoint
and its refusals, the market-quality list, both Explains, no exact reputation or harm value in
any response, and the market-quality mapper (schema v15): it round-trips, writes only rows
that change, and a save plays like the pure sim."""

from __future__ import annotations

import json
import re
from pathlib import Path

from fastapi.testclient import TestClient

from plaza.api.app import create_app
from plaza.db import saves
from plaza.db.quality_io import load_quality, write_quality
from plaza.sim.data_models import GameData
from plaza.sim.quality_state import MarketQuality
from tests.integration.test_api_people import HIDDEN_WORDS
from tests.support import make_save, play

NEW = {
    "slug": "q",
    "org_name": "Org",
    "leader_name": "Ana Reyes",
    "background": "smuggler",
    "seed": 11,
}
BANDS = {"poor", "weak", "fair", "good", "strong"}
HARM_BANDS = {"low", "raised", "high", "severe", "extreme"}
QUALITY_FIELDS = ("value_bp", "prev_bp", "mean_bp", "parts", "rivals", "agency_parts")


def _refused(client: TestClient, body: dict[str, object], code: str) -> None:
    out = client.post("/api/saves/q/actions", json=body)
    assert out.status_code in (400, 404), out.text
    assert out.json()["code"] == code


def test_cut_and_explain_through_the_api(save_dir: Path, data: GameData) -> None:
    client = TestClient(create_app())
    assert client.post("/api/saves", json=NEW).status_code == 200
    market = data.markets.markets[0].key

    listed = client.get("/api/saves/q/market-quality").json()
    assert {m["market"] for m in listed} == {m.key for m in data.markets.markets}
    assert all(m["cut_levels"] == ["none", "light", "standard", "heavy"] for m in listed)
    assert all(m["harm_band"] in HARM_BANDS for m in listed)

    for _ in range(2):
        assert client.post("/api/saves/q/advance").status_code == 200
    listed = client.get("/api/saves/q/market-quality").json()
    traded = [(m["market"], p["product"]) for m in listed for p in m["products"] if p["traded"]]
    assert traded
    where, product = traded[0]

    said = client.post(
        "/api/saves/q/actions",
        json={"kind": "set_cut", "market": where, "product": product, "level": "heavy"},
    )
    assert said.status_code == 200, said.text
    _refused(
        client,
        {"kind": "set_cut", "market": "nowhere", "product": product, "level": "heavy"},
        "invalid_action",
    )
    bad = client.post(
        "/api/saves/q/actions",
        json={"kind": "set_cut", "market": where, "product": product, "level": "extreme"},
    )
    assert bad.status_code == 422

    for _ in range(12):
        assert client.post("/api/saves/q/advance").status_code == 200
    listed = client.get("/api/saves/q/market-quality").json()
    row = next(
        p for m in listed if m["market"] == where for p in m["products"] if p["product"] == product
    )
    assert row["cut_level"] == "heavy" and row["band"] in BANDS

    rep = client.get(f"/api/saves/q/markets/{where}/products/{product}/explain/reputation")
    assert rep.status_code == 200, rep.text
    assert rep.json()["band"] in BANDS and rep.json()["lines"]
    harm = client.get(f"/api/saves/q/markets/{market}/explain/harm")
    assert harm.status_code == 200, harm.text
    assert harm.json()["band"] in HARM_BANDS
    assert client.get("/api/saves/q/markets/nowhere/explain/harm").status_code in (400, 404)

    text = json.dumps([listed, rep.json(), harm.json()])
    for word in (*HIDDEN_WORDS, *QUALITY_FIELDS):
        assert word not in text
    for m in listed:  # bands and trends only: no number in any band
        assert not re.search(r"\d", m["harm_band"])
        assert all(not re.search(r"\d", p["band"]) for p in m["products"])


def test_quality_round_trips_and_writes_only_changes(save_dir: Path, data: GameData) -> None:
    path = make_save(save_dir, data)
    for _ in range(14):
        saves.run_turn(path, data)
    state, _ = saves.read_state(path)
    mq = state.sub(MarketQuality)
    assert mq.started and mq.brands and mq.sales
    with saves.session_for(path) as session:
        assert load_quality(session) == mq
        assert write_quality(session, mq) == 0  # unchanged: nothing written
    assert play(data, 7, 14).state.sub(MarketQuality) == mq  # a save plays like the pure sim

    saves.run_turn(path, data)
    after = saves.read_state(path)[0].sub(MarketQuality)
    assert after != mq
    with saves.session_for(path) as session:
        assert write_quality(session, mq) > 0  # back again: only the rows that moved
        session.rollback()

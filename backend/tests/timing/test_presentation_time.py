"""PL-M9d sub-task 7: Statistics answers a 30-year save in under 200 ms.

The 360-month save is a played year whose rows (KPI snapshots, turn log, the monthly rival
record) are copied forward month by month to December 2035: the request reads every row, so
its time is the time of 360 months' rows. The fastest of three requests is read."""

from __future__ import annotations

import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from plaza.api.app import create_app
from plaza.db import live, saves
from plaza.db.models import RivalShownRow, TurnLogRow, TurnSnapshotRow
from plaza.sim.data_models import GameData
from tests.support import make_save

BUDGET_S = 0.2  # tunable-exempt: the brief's budget for Statistics on a 360-month save
PLAYED = 12  # tunable-exempt: months played before the copy
MONTHS = 360  # tunable-exempt: the campaign
RUNS = 3  # tunable-exempt: requests; the fastest is read


def _thirty_years(save_dir: Path, data: GameData) -> Path:
    path = make_save(save_dir, data, slug="long", seed=3)
    for _ in range(PLAYED):
        saves.run_turn(path, data)
    with saves.session_for(path) as s:
        snaps = list(s.scalars(select(TurnSnapshotRow)))
        logs = list(s.scalars(select(TurnLogRow).where(TurnLogRow.turn >= 0)))
        rivals = list(s.scalars(select(RivalShownRow).where(RivalShownRow.turn < PLAYED)))
        for turn in range(PLAYED, MONTHS):
            src = turn % PLAYED
            s.add_all(
                TurnSnapshotRow(turn=turn, entity_id=r.entity_id, kpis_json=r.kpis_json)
                for r in snaps
                if r.turn == src
            )
            s.add_all(
                TurnLogRow(
                    turn=turn,
                    entity_id=r.entity_id,
                    kind=r.kind,
                    message=r.message,
                    template=r.template,
                    params_json=r.params_json,
                    link_kind=r.link_kind,
                    link_id=r.link_id,
                )
                for r in logs
                if r.turn == src
            )
            s.add_all(
                RivalShownRow(
                    turn=turn,
                    rival_id=r.rival_id,
                    name=r.name,
                    status=r.status,
                    size_band=r.size_band,
                    strength_low=r.strength_low,
                    strength_high=r.strength_high,
                    plazas=r.plazas,
                )
                for r in rivals
                if r.turn == src and turn > PLAYED  # month 12's record is written
            )
        s.commit()
    live.forget(path)
    return path


@pytest.mark.timing
def test_statistics_on_a_thirty_year_save(save_dir: Path, data: GameData) -> None:
    _thirty_years(save_dir, data)
    client = TestClient(create_app())
    times = []
    for _ in range(RUNS):
        start = time.perf_counter()
        r = client.get("/api/saves/long/statistics")
        times.append(time.perf_counter() - start)
        assert r.status_code == 200
    assert len(r.json()["months"]) == MONTHS
    print(f"\nstatistics, 360 months: {', '.join(f'{t * 1000:.0f}' for t in times)} ms")
    assert min(times) < BUDGET_S

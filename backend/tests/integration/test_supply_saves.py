"""PL-M3b: the supply mapper (schema v6). It round-trips the supply sub-state, and writes
only rows that change (Reece, PL-M3b): writing the same state again writes nothing, and a
month writes only the sites, suppliers, stock and market months that moved."""

from __future__ import annotations

from pathlib import Path

from plaza.db import saves
from plaza.db.supply_io import load_supply, write_supply
from plaza.sim.data_models import GameData
from plaza.sim.supply_state import Supply
from tests.support import make_save, play


def test_supply_round_trips_and_writes_only_changes(save_dir: Path, data: GameData) -> None:
    path = make_save(save_dir, data)
    for _ in range(14):
        saves.run_turn(path, data)
    state, _ = saves.read_state(path)
    supply = state.sub(Supply)
    assert supply.suppliers and supply.markets and supply.sites[0].last_turn == 13
    with saves.session_for(path) as session:
        assert load_supply(session) == supply
        assert write_supply(session, supply) == 0  # unchanged: nothing written
    played = play(data, 7, 14).state
    assert state.sub(Supply) == played.sub(Supply)  # a save plays like the pure sim

    before = supply
    saves.run_turn(path, data)
    after = saves.read_state(path)[0].sub(Supply)
    moved = (
        sum(a != b for a, b in zip(after.sites, before.sites, strict=True))
        + sum(a != b for a, b in zip(after.suppliers, before.suppliers, strict=True))
        + sum(a != b for a, b in zip(after.stock, before.stock, strict=False))
        + sum(a != b for a, b in zip(after.markets, before.markets, strict=True))
    )
    assert 0 < moved < len(after.suppliers)  # most suppliers are not ordered from
    with saves.session_for(path) as session:
        assert write_supply(session, before) == moved  # back again: only the rows that moved
        session.rollback()

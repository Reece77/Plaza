"""PL-M7c: the imports mapper (schema v14). It round-trips the imports sub-state, hidden
values included, and writes only rows that change: writing the same state again writes
nothing, and a month writes only the producers, imports and rows that moved."""

from __future__ import annotations

from pathlib import Path

from simcore.kernel.ledger import apply_entries

from plaza.db import saves
from plaza.db.imports_io import load_imports, write_imports
from plaza.sim.actions import apply_action
from plaza.sim.books import chart
from plaza.sim.books_month import dirty_cash_of
from plaza.sim.data_models import GameData
from plaza.sim.imports import lane_terms
from plaza.sim.imports_actions import BuyImport
from plaza.sim.imports_state import Imports
from tests.support import Game, make_save, play


def test_imports_round_trip_and_write_only_changes(save_dir: Path, data: GameData) -> None:
    path = make_save(save_dir, data)
    for _ in range(3):
        saves.run_turn(path, data)
    state, _ = saves.read_state(path)
    imports = state.sub(Imports)
    assert imports.started and imports.producers and imports.offers
    with saves.session_for(path) as session:
        assert load_imports(session) == imports
        assert write_imports(session, imports) == 0  # unchanged: nothing written
    played = play(data, 7, 3).state
    assert state.sub(Imports) == played.sub(Imports)  # a save plays like the pure sim

    before = imports
    saves.run_turn(path, data)
    after = saves.read_state(path)[0].sub(Imports)
    assert after != before  # new offers at least
    with saves.session_for(path) as session:
        written = write_imports(session, before)
        session.rollback()
    assert 0 < written <= 1 + len(after.producers)  # the meta row, and producers that moved


def test_an_import_in_transit_and_its_result_round_trip(save_dir: Path, data: GameData) -> None:
    """Every record kind (producer, consignment with its hidden outcome, result, money owed,
    stock) survives a write and a load unchanged."""
    game = Game(data)
    offer = sorted(game.state.sub(Imports).offers, key=lambda o: o.producer_id)[0]
    lane, plaza = min(
        ((lane, data.plazas.plaza(k)) for lane in data.routes.import_lanes for k in lane.plazas),
        key=lambda c: lane_terms(game.state, data, c[0], c[1].key).toll_bp,  # type: ignore[union-attr]
    )
    buy = BuyImport(offer.producer_id, lane.key, plaza.id)  # type: ignore[union-attr]
    out = apply_action(game.state, buy, data, game.rng, 1, dirty_cash_of(game.balances))
    game.state = out.state
    game.balances = apply_entries(game.balances, out.entries, chart(data))
    assert game.state.sub(Imports).in_transit
    in_transit = game.state.sub(Imports)
    game.advance(2)
    resolved = game.state.sub(Imports)
    assert resolved.results
    path = make_save(save_dir, data)
    for imports in (in_transit, resolved):
        with saves.session_for(path) as session:
            assert write_imports(session, imports) > 0
            session.flush()
            assert load_imports(session) == imports
            session.rollback()

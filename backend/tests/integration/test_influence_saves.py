"""PL-M16: the influence mapper (schema v20). It round-trips the `influence` sub-state, the
hidden `turned` flag included, and a save with reach bought plays like the pure sim."""

from __future__ import annotations

from pathlib import Path

from plaza.db import saves
from plaza.db.influence_io import load_influence, write_influence
from plaza.sim.data_models import GameData
from plaza.sim.influence_actions import SetReach
from plaza.sim.influence_state import Exposure, Influence, ReachLine, Relief
from plaza.sim.logistics_actions import OpenRouteAction
from tests.support import Game, make_save

HOME, JUAREZ = 4, 16


def test_influence_round_trips_with_its_hidden_flag(save_dir: Path, data: GameData) -> None:
    inf = Influence(
        lines=(
            ReachLine(HOME, "police", points=4500, target=3, since_turn=2, paid_cents=150_000),
            ReachLine(JUAREZ, "customs", points=2000, target=1, turned=True, unpaid_cents=7),
            ReachLine(JUAREZ, "courts", cooldown_until=20),
        ),
        relief=(Relief(HOME, "case_discovery", 600), Relief(JUAREZ, "seizure", 800)),
        exposures=(Exposure(8, JUAREZ, "courts", 2, True),),
    )
    path = make_save(save_dir, data)
    with saves.session_for(path) as session:
        assert load_influence(session) == Influence()  # a save before any reach: empty
        write_influence(session, inf)
        session.flush()
        loaded = load_influence(session)
        assert loaded == inf
        assert loaded.line(JUAREZ, "customs").turned is True  # type: ignore[union-attr]
        session.rollback()


def test_a_save_with_reach_plays_like_the_pure_sim(save_dir: Path, data: GameData) -> None:
    path = make_save(save_dir, data)
    actions = (OpenRouteAction(5), SetReach(HOME, "police", 2), SetReach(JUAREZ, "customs", 1))
    for action in actions:
        saves.run_action(path, data, action)  # type: ignore[arg-type]
    for _ in range(6):
        saves.run_turn(path, data)
    state, _ = saves.read_state(path)
    game = Game(data)
    for action in actions:
        game.act(action)
    game.advance(6)
    assert state.sub(Influence) == game.state.sub(Influence)
    assert state.sub(Influence).line(HOME, "police").points > 0  # type: ignore[union-attr]

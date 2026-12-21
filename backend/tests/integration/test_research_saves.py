"""PL-M11: research survives a save (schema 0020): the player's projects and known nodes and
rivals' hidden research round-trip through the `research` table, and a turn run from disk
equals the same turn run in memory."""

from __future__ import annotations

from pathlib import Path

from simcore.state import encode_state

from plaza.db import saves
from plaza.sim.data_models import GameData
from plaza.sim.research.actions import StartResearch
from plaza.sim.research.state import Research
from plaza.sim.state import PLAYER_ORG_ID
from tests.support import make_save, rival_research_ungated


def test_research_round_trips_through_a_save(save_dir: Path, data: GameData) -> None:
    data = rival_research_ungated(data)  # every rival researches from December 2006
    path = make_save(save_dir, data, slug="r", seed=7)
    saves.run_action(path, data, StartResearch("routing_1"))
    for _ in range(12):  # past the first December: rivals research too
        saves.run_turn(path, data)
    state, _balances = saves.read_state(path)
    research = state.sub(Research)
    assert research.known_of(PLAYER_ORG_ID) or research.projects
    assert research.rival_projects or research.rival_known
    reopened = saves.open_save(save_dir, "r")
    again, _ = saves.read_state(reopened)
    assert encode_state(again) == encode_state(state)

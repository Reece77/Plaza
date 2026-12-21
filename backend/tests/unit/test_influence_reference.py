"""PL-M16 sub-task 10: the influence reference player buys reach and its readings add up; the
plain strategy buys none (seed 1, three years)."""

from __future__ import annotations

from plaza.balance.influence_reference import play, render
from plaza.sim.data_models import GameData

YEARS = 3  # tunable-exempt: long enough for the player to afford its first line


def test_the_reference_player_buys_reach_and_the_plain_one_none(data: GameData) -> None:
    plain = play(data, "aggressive", 1, YEARS)
    reach = play(data, "reach", 1, YEARS)
    assert plain.protection == 0 and plain.lines_held == 0 and plain.exposed == 0
    assert reach.protection > 0
    assert 0 < reach.protection < reach.dirty_spent
    assert reach.seized <= reach.named and plain.seized <= plain.named
    text = render([plain, reach], YEARS)
    assert "| aggressive | 1 |" in text and "| reach | 1 |" in text

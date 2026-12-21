"""PL-M18 nightly: dynasty runs (brief sub-task 18; targets T-M18-4 and T-M18-6).

Seeds 1-10, the family player (`plaza.balance.life.DynastyFamily`: the cautious strategy with a
partner and children, each adult heir brought in, dynasty chosen at New game) in the pure sim
to December 2065. T-M18-6 is asserted: each run reaches December 2065 or ends by a recorded
game over, with both books balanced every month. T-M18-4 (an heir succeeds) is printed for
PL-M20, a reading and not a pass mark (the brief's decision 12)."""

from __future__ import annotations

import pytest

from plaza.balance.life import DynastyFamily
from plaza.balance.readings import play
from plaza.sim.data_models import GameData

YEARS = 60  # tunable-exempt: January 2006 to December 2065, the dynasty campaign


@pytest.mark.nightly
@pytest.mark.parametrize("seed", range(1, 11))
def test_dynasty_run(seed: int, data: GameData, capsys: pytest.CaptureFixture[str]) -> None:
    r = play(DynastyFamily, data, seed, YEARS)
    assert not r.stopped, "the dynasty player raised a rule error"
    assert r.unbalanced == 0
    assert r.months == YEARS * 12 or r.game_over, f"stopped after {r.months} months, no game over"
    with capsys.disabled():
        print(
            f"\nT-M18-4/6 seed {seed}: {r.months} months, game over {r.game_over or 'none'},"
            f" leader died {r.died or 'never'}, heir successions {r.heir_successions}"
        )

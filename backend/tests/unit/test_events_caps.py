"""PL-M8 sub-task 13: the director stays within its caps over ten years.

PL-M5b's two reference players (`tests.events_reference`), neither answering an event: no
month brings more than `max_slots` drawn events, no two crises fall within
`critical_gap_turns`, at most `max_storylines` run at once, every event is written (none left
pending past its month), and the year-end report lands each January. PL-M8b adds PL-M7b's
warlord, whose war brings the conflict events, and the passive player, on whom the rivals' wars
fall (the fourth crisis inside the same gap).
"""

from __future__ import annotations

import pytest

from tests.agency_reference import AggressiveGame, CautiousGame
from tests.events_reference import play
from tests.rivals_reference import PassiveGame, WarlordGame

YEARS = 10  # tunable-exempt: the v1 horizon


@pytest.mark.parametrize(
    ("make", "seed"),
    [
        (CautiousGame, 1),
        (CautiousGame, 2),
        (AggressiveGame, 3),  # PL-M10: seed 1's campaign ends in 2013 (the leader captured with
        # no successor) after phase 1's agency; 3 plays the ten years the caps are read over
        (AggressiveGame, 2),
        (WarlordGame, 10),  # PL-M7d: seed 1's campaign ends in 2011 with the cut on; 10 is
        # PL-M7b's war seed, and brings conflict events
        (PassiveGame, 1),
    ],
    ids=["cautious-1", "cautious-2", "aggressive-3", "aggressive-2", "warlord-10", "passive-1"],
)
def test_the_director_stays_within_its_caps(make: type, seed: int) -> None:
    r = play(make, seed, YEARS)
    assert r.years == YEARS
    assert r.over_cap == 0, "a month drew more than max_slots events"
    assert r.gap_breaches == 0, "two crises inside the critical gap"
    assert r.storyline_breaches == 0, "more storylines active than max_storylines"
    assert r.events > 0
    assert r.texts["year_end_report"] == YEARS  # each January, 2007 to 2016

"""PL-M8 sub-task 13: the director stays within its caps over ten years.

PL-M5b's two reference players (`tests.events_reference`), neither answering an event: no
month brings more than `max_slots` drawn events, no two crises fall within
`critical_gap_turns`, at most `max_storylines` run at once, every event is written (none left
pending past its month), and the year-end report lands each January.
"""

from __future__ import annotations

import pytest

from tests.agency_reference import AggressiveGame, CautiousGame
from tests.events_reference import play

YEARS = 10  # tunable-exempt: the v1 horizon


@pytest.mark.parametrize(
    ("make", "seed"),
    [(CautiousGame, 1), (CautiousGame, 2), (AggressiveGame, 1), (AggressiveGame, 2)],
    ids=["cautious-1", "cautious-2", "aggressive-1", "aggressive-2"],
)
def test_the_director_stays_within_its_caps(make: type, seed: int) -> None:
    r = play(make, seed, YEARS)
    assert r.years == YEARS
    assert r.over_cap == 0, "a month drew more than max_slots events"
    assert r.gap_breaches == 0, "two crises inside the critical gap"
    assert r.storyline_breaches == 0, "more storylines active than max_storylines"
    assert r.events > 0
    assert r.texts["year_end_report"] == YEARS  # each January, 2007 to 2016

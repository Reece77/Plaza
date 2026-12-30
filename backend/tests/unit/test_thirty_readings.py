"""PL-M13 sub-task 9: the 30-year readings for PL-M20 (T-M13-1 to T-M13-5).

The reading functions run on made-up `GameReading`s; the runner's 30-year mode plays only its
30-year runs and reads only their rows; the 11-year run leaves them
`not read`; and a short game fills the new fields as the readings expect."""

from __future__ import annotations

import pytest

from plaza.balance.calibrate import jobs_for, runs_for, targets_for
from plaza.balance.readings import GameReading, play
from plaza.balance.strategies import STRATEGIES
from plaza.balance.targets import (
    RUNS,
    TARGETS,
    THIRTY_RUNS,
    THIRTY_TARGETS,
    WORLD_RUNS,
    Target,
    survived_to,
)
from plaza.balance.v2 import FULL, GUARDED_30, HEADLINE, V2_TARGETS
from plaza.balance.world_players import WORLD_PLAYERS
from plaza.sim.data_models import GameData

FENT_HEROIN = {"fentanyl": 300, "heroin": 100}


def _reading(seed: int, months: int, **kw: object) -> GameReading:
    r = GameReading("cautious/30y", seed, 30, months=months)
    for k, v in kw.items():
        setattr(r, k, v)
    return r


def _by_id(tid: str) -> Target:
    return next(t for t in THIRTY_TARGETS if t.id == tid)


def test_the_thirty_year_mode_plays_its_scope_and_reads_only_its_rows() -> None:
    five = {f"{name}/30y" for name in STRATEGIES}
    world = {f"{name}/30y" for name in WORLD_PLAYERS}
    full = runs_for(30)
    assert set(full) == {*FULL, *THIRTY_RUNS, *WORLD_RUNS}
    assert set(THIRTY_RUNS) == five | {"substituter/30y"} and set(WORLD_RUNS) == world
    assert runs_for(30, "headline") == HEADLINE and five | world <= set(HEADLINE)
    assert all(run.years_of(30) == 30 for run in full.values())
    assert all(run.off == () for run in HEADLINE.values())
    # the full set plays every headline run with events off too
    assert {k for k, run in full.items() if run.off == ("events",)} == {
        f"{k}/off" for k in HEADLINE
    }
    assert [t.id for t in targets_for(30)] == [
        *(f"T-M20-{n}" for n in range(1, 9)),  # PL-M20: the headline targets
        *(f"T-M14-{n}" for n in range(1, 4)),
        *(f"T-M13-{n}" for n in range(1, 6)),
        "T-M11-2",  # PL-M11: concealment decay by 2020
        "T-M11-3",  # PL-M11: rivals' nodes at 2016 and 2035
        *(f"T-M12-{n}" for n in range(1, 5)),  # PL-M12: the substitution race
    ]
    assert runs_for(11) is RUNS and targets_for(11) is TARGETS
    assert not set(full) & {key for key, _s, _y in jobs_for((1, 2), 11)}
    assert {key for key, _s, _y in jobs_for((1, 2), 30)} == set(full)


def test_every_headline_row_reads_runs_the_nightly_plays() -> None:
    for t in V2_TARGETS:
        assert set(t.runs) <= set(HEADLINE)
    rows = {t.id: t for t in THIRTY_TARGETS}
    assert set(rows) >= GUARDED_30
    for tid in GUARDED_30 - {"T-M13-1"}:  # T-M13-1 reads whichever of its runs were played
        assert set(rows[tid].runs) <= set(HEADLINE), tid


def test_the_eleven_year_run_leaves_the_thirty_year_rows_not_read() -> None:
    for t in THIRTY_TARGETS:
        assert t in TARGETS
        assert t.read({})[1] == "not read"


def test_survival_counts_the_december_reached_and_no_loss_by_then() -> None:
    org: dict[str, object] = {"members": [4] * 30, "revenue": [9] * 30}
    whole = _reading(1, 360, **org)
    deposed = _reading(2, 360, deposed=22, **org)
    ended = _reading(3, 250, members=[4] * 20, revenue=[9] * 20)
    assert survived_to(whole, 30) and survived_to(deposed, 20) and survived_to(ended, 20)
    assert not survived_to(deposed, 30) and not survived_to(ended, 30)
    reading, verdict = _by_id("T-M13-2").read({"cautious/30y": [whole, deposed, ended]})
    assert verdict == "reading"
    assert reading == "cautious 3/3 at 2025, 2/3 at 2035 (first leader 3, 1; deposed 1)"


def test_the_calendar_reading_is_a_mean_and_range_by_kind() -> None:
    rows = [
        _reading(1, 360, world_kinds={"enforcement_surge": 2, "analytics_era": 1}),
        _reading(2, 360, world_kinds={"enforcement_surge": 4}),
    ]
    reading, verdict = _by_id("T-M13-1").read({"cautious/30y": rows})
    assert verdict == "miss"  # under 7 entries
    assert "analytics_era 0.5 (0-1)" in reading
    assert "enforcement_surge 3.0 (2-4)" in reading
    assert "all 3.5 (3-4)" in reading


def test_the_calendar_is_met_only_when_every_seed_is_in_its_band() -> None:
    def read(*totals: int) -> str:
        rows = [
            _reading(i, 360, world_kinds={"enforcement_surge": n}) for i, n in enumerate(totals, 1)
        ]
        return _by_id("T-M13-1").read({"cautious/30y": rows})[1]

    assert read(7, 12) == "met"
    assert read(7, 13) == "miss"


def test_revenue_shares_split_the_history_from_the_generated_years() -> None:
    by_year: list[dict[str, int]] = (
        [{} for _ in range(11)] + [FENT_HEROIN] * 9 + [{"cannabis": 100}] * 10
    )
    rows = [_reading(1, 360, revenue_by_product=by_year)]
    reading, _v = _by_id("T-M13-3").read({"cautious/30y": rows})
    assert "2017-2025 fentanyl 75%, heroin 25%; fentanyl/heroin 3.0" in reading
    assert "2026-2035 cannabis 100%; fentanyl/heroin -" in reading


def test_the_bands_are_lower_medians_over_the_games_running_that_december() -> None:
    bands = [("steady", "low")] * 30
    rows = [
        _reading(1, 360, agency_bands=[("lean", "low")] * 19 + [("lavish", "high")] * 11),
        _reading(2, 360, agency_bands=bands),
        _reading(3, 240, agency_bands=bands[:20]),
    ]
    reading, _v = _by_id("T-M13-4").read({"cautious/30y": rows})
    assert "2025 budget steady, pressure low (3 games)" in reading
    assert "2035 budget steady, pressure low (2 games)" in reading


def test_events_a_year_read_2017_on_over_the_years_played() -> None:
    rows = [
        _reading(1, 360, events_by_year=[9] * 11 + [4] * 19, criticals_by_year=[0] * 29 + [19]),
        _reading(2, 144, events_by_year=[9] * 11 + [6], criticals_by_year=[0] * 12),
    ]
    reading, verdict = _by_id("T-M13-5").read({"cautious/30y": rows})
    assert reading == "cautious 4.1/yr (band 4-9), 0.95 critical/yr" and verdict == "met"
    assert _by_id("T-M13-5").read({"aggressive/30y": rows})[1] == "miss"  # its band is 7-14


@pytest.mark.parametrize("name", ["cautious"])
def test_a_game_fills_the_thirty_year_fields(name: str, data: GameData) -> None:
    run = THIRTY_RUNS[f"{name}/30y"]
    r = play(run.player, run.data(data), 1, 2, f"{name}/30y")
    assert len(r.agency_bands) == 2
    assert len(r.events_by_year) == len(r.criticals_by_year) == 2
    assert sum(r.events_by_year) == r.events
    assert sum(r.criticals_by_year) == r.criticals
    assert r.world_kinds and all(n > 0 for n in r.world_kinds.values())

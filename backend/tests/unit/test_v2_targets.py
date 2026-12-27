"""PL-M20 sub-tasks 1 and 2: the headline rows (T-M20-1 to T-M20-8) on made-up readings, and
the reference players they read."""

from __future__ import annotations

import pytest
from simcore.org.models import OrgState

from plaza.balance.readings import GameReading, play
from plaza.balance.research import Researcher
from plaza.balance.rows import Readings, Target
from plaza.balance.strategies import STRATEGIES, Strategy
from plaza.balance.v2 import PLAIN, V2_TARGETS, in_office, running
from plaza.balance.v2_players import V2_PLAYERS
from plaza.sim.data_models import GameData
from plaza.sim.sitdowns.state import SUPPLIER


def _r(seed: int, months: int = 360, **kw: object) -> GameReading:
    r = GameReading("x", seed, 30, months=months)
    r.revenue = [100] * 30
    for k, v in kw.items():
        setattr(r, k, v)
    return r


def _forty(**kw: object) -> list[GameReading]:
    return [_r(s, **kw) for s in range(1, 41)]


def _row(tid: str) -> Target:
    return next(t for t in V2_TARGETS if t.id == tid)


def _verdict(tid: str, rs: Readings) -> str:
    return _row(tid).read(rs)[1]


def test_in_office_is_the_first_leader_and_running_is_the_campaign() -> None:
    assert in_office(_r(1)) and running(_r(1))
    for lost in ({"captured": 14}, {"deposed": 14}, {"died": 14}):
        assert running(_r(1, **lost)) and not in_office(_r(1, **lost))
        assert in_office(_r(1, **lost), 13)
    out = _r(1, months=250, exit_year=21)
    assert in_office(out) and running(out)
    assert not in_office(_r(1, months=250)) and not running(_r(1, months=250))


def test_cautious_needs_28_of_40_leaders_in_office() -> None:
    lost = [_r(s, captured=20) for s in range(1, 13)]
    kept = [_r(s) for s in range(13, 41)]
    assert _verdict("T-M20-1", {"cautious/30y": lost + kept}) == "met"
    assert _verdict("T-M20-1", {"cautious/30y": [*lost, _r(13, died=9), *kept[1:]]}) == "miss"
    text, _v = _row("T-M20-1").read({"cautious/30y": kept, "cautious/30y/off": lost})
    assert "28/28" in text and "events off: 0/12" in text


@pytest.mark.parametrize(
    ("lost", "verdict"), [(11, "miss"), (12, "met"), (34, "met"), (35, "miss")]
)
def test_aggressive_falls_more_often_but_not_always(lost: int, verdict: str) -> None:
    bold = [_r(s, revenue=[200] * 30, captured=12 if s <= lost else None) for s in range(1, 41)]
    assert _verdict("T-M20-2", {"cautious/30y": _forty(), "aggressive/30y": bold}) == verdict


def test_exits_have_a_floor_a_ceiling_and_a_reason_for_failing() -> None:
    def rows(out: int, causes: list[str]) -> Readings:
        games = [_r(s, exit_year=20 if s <= out else None) for s in range(1, 41)]
        games[0].exit_failures = causes
        return {"launderer-to-exit/30y": games}

    mostly = ["heat", "clean_years", "hidden_case", "wealth", "leader"]
    assert _verdict("T-M20-3", rows(10, mostly)) == "met"
    assert _verdict("T-M20-3", rows(25, [])) == "met"
    assert _verdict("T-M20-3", rows(9, mostly)) == "miss"
    assert _verdict("T-M20-3", rows(26, mostly)) == "miss"
    assert _verdict("T-M20-3", rows(20, ["heat", "wealth"])) == "miss"


def test_research_is_read_net_of_its_cost() -> None:
    rs: Readings = {f"{n}/30y": _forty() for n in PLAIN}
    rs |= {f"{n}/research/30y": _forty(revenue=[120] * 30, research_spent=300) for n in PLAIN}
    assert _verdict("T-M20-4", rs) == "met"
    rs["warlord/research/30y"] = _forty(revenue=[120] * 30, research_spent=700)
    assert _verdict("T-M20-4", rs) == "miss"


def test_corridors_need_every_region_and_market_and_a_plaza_by_force() -> None:
    regions, markets = {2: 5, 3: 5, 4: 5}, {2: 5, 3: 5, 4: 5}
    whole = _forty(
        regions_entered=regions, markets_opened=markets, held_abroad=(100, True), campaign_turn=60
    )
    rs: Readings = {
        "corridors/30y": whole,
        "caribbean/30y": _forty(),
        "exporter/30y": _forty(),
        "us_exporter/30y": _forty(),
    }
    assert _verdict("T-M20-5", rs) == "met"
    for change in (
        {"held_abroad": (100, False)},
        {"held_abroad": (132, True)},
        {"campaign_turn": 39},
        {"markets_opened": {2: 5, 3: 5}},
    ):
        for r in whole:
            for k, v in change.items():
                setattr(r, k, v)
        assert _verdict("T-M20-5", rs) == "miss"
        for r in whole:
            r.held_abroad, r.campaign_turn, r.markets_opened = (100, True), 60, markets


@pytest.mark.parametrize(("agreed", "verdict"), [(9, "met"), (4, "met"), (10, "miss"), (3, "miss")])
def test_no_counterpart_nearly_always_agrees(agreed: int, verdict: str) -> None:
    rs: Readings = {f"{n}/30y": _forty() for n in PLAIN}
    held = {f"{SUPPLIER}.agreed": agreed, f"{SUPPLIER}.closed": 10 - agreed}
    rs |= {f"{n}/sparing/30y": _forty(sitdowns=held) for n in PLAIN}
    assert _verdict("T-M20-6", rs) == verdict


def test_delegation_is_judged_at_2016() -> None:
    late = [100] * 11 + [900] * 19
    rs: Readings = {
        "cautious/30y": _forty(),
        "delegator/30y": _forty(revenue=late),
        "delegator/one/30y": _forty(revenue=[85] * 30),
    }
    assert _verdict("T-M20-7", rs) == "met"
    rs["delegator/one/30y"] = _forty(revenue=[95] * 30)
    assert _verdict("T-M20-7", rs) == "miss"


def test_the_v1_window_plays_as_before_and_the_long_game_begins_in_2017(data: GameData) -> None:
    """Every rebuild rule is behind `long_game`, so no v1 row reads one."""
    game: Strategy = STRATEGIES["aggressive"](data, 1)
    game.LONG_GAME = 3  # type: ignore[misc]
    assert not game.long_game() and game.unit_name("Route") == "Route"
    for _ in range(3):
        game.month()
    assert game.long_game() and game.rebuilding()
    assert game.unit_name("Route") == f"Route {game.state.sub(OrgState).next_unit_id}"
    first = game.wants()[0][0].key
    assert first.startswith(("successor:", "hire:")) or not any(
        w.key.startswith(("successor:", "hire:")) for w, _ in game.wants()
    )


@pytest.mark.parametrize("name", [*V2_PLAYERS])
def test_each_new_player_plays(name: str, data: GameData) -> None:
    r = play(V2_PLAYERS[name], data, 1, 3, name)
    assert r.months == 36 and not r.stopped and not r.unbalanced


def test_the_researcher_is_the_overlay_on_cautious(data: GameData) -> None:
    assert issubclass(Researcher, STRATEGIES["cautious"])
    a = play(Researcher, data, 1, 2, "x")
    b = play(Researcher, data, 1, 2, "x")
    assert a == b

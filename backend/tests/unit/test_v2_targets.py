"""PL-M20 sub-tasks 1 and 2: the headline rows (T-M20-1 to T-M20-8) on made-up readings, and
the reference players they read."""

from __future__ import annotations

from dataclasses import replace

import pytest
from simcore.org.models import OrgState

from plaza.balance.readings import GameReading, play
from plaza.balance.research import Researcher
from plaza.balance.rows import Readings, Target, in_office, survives
from plaza.balance.strategies import STRATEGIES, Aggressive, Strategy
from plaza.balance.v2 import PLAIN, V2_TARGETS
from plaza.balance.v2_players import V2_PLAYERS
from plaza.sim.cases import repoint_root
from plaza.sim.council import leader_lost, rank_at_least
from plaza.sim.council_state import Council
from plaza.sim.data_models import GameData
from plaza.sim.members import LEADER_ID, Members
from plaza.sim.sitdowns.state import SUPPLIER
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.structure import player_person
from plaza.sim.territory_state import Territory


def _r(seed: int, months: int = 360, **kw: object) -> GameReading:
    r = GameReading("x", seed, 30, months=months)
    r.revenue = [100] * 30
    r.members = [5] * 30
    for k, v in kw.items():
        setattr(r, k, v)
    return r


def _forty(**kw: object) -> list[GameReading]:
    return [_r(s, **kw) for s in range(1, 41)]


def _row(tid: str) -> Target:
    return next(t for t in V2_TARGETS if t.id == tid)


def _verdict(tid: str, rs: Readings) -> str:
    return _row(tid).read(rs)[1]


def test_survives_is_an_active_organisation_and_in_office_the_first_leader() -> None:
    assert in_office(_r(1)) and survives(_r(1))
    for lost in ({"captured": 14}, {"deposed": 14}, {"died": 14}):
        assert survives(_r(1, **lost)) and not in_office(_r(1, **lost))
        assert in_office(_r(1, **lost), 13)
    assert not survives(_r(1, members=[5] * 29 + [0]))  # running, with no one left
    assert not survives(_r(1, revenue=[100] * 29 + [0]))  # or earning nothing
    assert not survives(_r(1, months=250)) and not in_office(_r(1, months=250))
    assert survives(_r(1, months=250), 20)


GONE = [5] * 29 + [0]


def test_cautious_needs_28_of_40_organisations_active() -> None:
    fell = [_r(s, members=GONE) for s in range(1, 13)]
    kept = [_r(s, captured=20) for s in range(13, 41)]
    assert _verdict("T-M20-1", {"cautious/30y": fell + kept}) == "met"
    assert _verdict("T-M20-1", {"cautious/30y": [*fell, _r(13, members=GONE), *kept[1:]]}) == "miss"
    text, _v = _row("T-M20-1").read({"cautious/30y": kept, "cautious/30y/off": fell})
    assert "28/28" in text and "first leader in office 0" in text and "events off: 0/12" in text


@pytest.mark.parametrize(
    ("fell", "verdict"), [(11, "miss"), (12, "met"), (34, "met"), (35, "miss")]
)
def test_aggressive_falls_more_often_but_not_always(fell: int, verdict: str) -> None:
    bold = [
        _r(s, revenue=[200] * 30, members=GONE if s <= fell else [5] * 30) for s in range(1, 41)
    ]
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
        "us_corridors/30y": _forty(),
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


def test_a_strategy_appoints_a_holder_where_one_is_wanted(data: GameData) -> None:
    """Reece, 2026-12-27: holders are appointed as a sensible player would, to each plaza that
    loses control for want of one, so the council sits."""
    game = STRATEGIES["warlord"](data, 1)
    seen = 0
    for _ in range(60):
        game.month()
        council = game.state.sub(Council)
        seen = max(seen, len(council.holders))
        for h in council.holders:
            assert h.plaza_id != game.state.sub(Territory).home_plaza_id
    assert seen > 0
    off = STRATEGIES["warlord"](data, 1)
    off.HOLDERS_FROM = 60  # type: ignore[misc]
    for _ in range(60):
        off.month()
    assert not off.state.sub(Council).holders


def test_a_strategy_names_a_successor_again_after_a_succession(data: GameData) -> None:
    """PL-M20: a successor who leads was counted as their own successor, so nobody else was
    ever promoted and the next conviction ended the campaign."""
    game: Strategy = STRATEGIES["aggressive"](data, 1)
    while game.state.turn < 24:
        game.month()
    lost, _log = leader_lost(game.state, data, "capture")
    game.state = repoint_root(lost)
    leader = player_person(game.state)
    assert leader != LEADER_ID and game.state.meta.status == "active"
    members = game.state.sub(Members)
    rank = data.balance.council.holder_min_rank
    others = [
        p
        for i in members.active_ids(PLAYER_ORG_ID)
        if i != leader and (p := members.person(i)) is not None
    ]
    assert others and not any(rank_at_least(data, p.level, rank) for p in others)
    ((want, promote),) = game.successor_moves()
    assert want.key.startswith("successor:")
    promote()
    members = game.state.sub(Members)
    named = members.person(int(want.key.split(":")[1]))
    assert named is not None and named.id != leader and rank_at_least(data, named.level, rank)


def test_a_strategy_answers_its_holders_falling_confidence(data: GameData) -> None:
    """Below the shown level it proposes a lower tribute rule and has a word with each holder;
    three months below the line, it takes the least confident holder's plaza back and never
    appoints that member again."""
    game: Strategy = STRATEGIES["warlord"](data, 1)
    while not game.state.sub(Council).holders or not game.state.sub(Council).open_motions():
        game.month()
        assert game.state.turn < 120
    council = game.state.sub(Council)
    motion = next(m for m in council.open_motions() if m.kind == "tribute")
    (holder, *_) = council.holders
    low = replace(council.put_holder(replace(holder, confidence=20.0)), months_low=0)
    game.state = game.state.with_sub(low)
    game.keep_council()
    council = game.state.sub(Council)
    now = council.motion(motion.id)
    assert (
        now is not None and now.proposal == council.rate_bp - data.balance.council.tribute.step_bp
    )
    assert any(s.sitdown for s in council.seats_of(motion.id))
    assert council.holder(holder.person_id) is not None  # not yet below the line for long

    game.state = game.state.with_sub(replace(council, months_low=game.TAKE_BACK_AFTER))
    game.keep_council()
    assert game.state.sub(Council).holder(holder.person_id) is None
    game.appoint_holders()
    assert game.state.sub(Council).holder(holder.person_id) is None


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


def test_a_strategy_hires_nobody_on_a_part_months_costs(data: GameData) -> None:
    """PL-M20: seed 23's bold player hired in its second month and was insolvent by its fourth."""
    game = Aggressive(data, 23)
    first: dict[str, int] = {}
    for _ in range(5):
        for want, _move in game.hires():
            first.setdefault(want.key, game.state.turn)
        game.month()
    assert first and min(first.values()) >= game.FIRST_HIRE
    assert not [t for t, key in game.granted if key.startswith("hire:") and t < game.FIRST_HIRE]

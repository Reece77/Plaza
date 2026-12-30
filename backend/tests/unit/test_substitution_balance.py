"""PL-M12 sub-task 6: the `substituter` balance player and T-M12-1 to T-M12-4's readings."""

from __future__ import annotations

from collections import Counter
from dataclasses import replace

from plaza.balance.readings import GameReading
from plaza.balance.substitution import RaceLog, Substituter
from plaza.balance.targets import FIVE_30, SUBSTITUTER, THIRTY_RUNS, THIRTY_TARGETS, Target
from plaza.sim.data_models import GameData
from plaza.sim.research.state import Known, Research
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.supply import default_suppliers
from plaza.sim.supply_state import Supply
from tests.unit.test_precursor_eras import NODE_2, joined, knowing


def _target(tid: str) -> Target:
    return next(t for t in THIRTY_TARGETS if t.id == tid)


def _player(data: GameData, year: int, month: int) -> Substituter:
    """The player with one fentanyl lab, moved to a month."""
    game = Substituter(data, 1)
    state = joined(data, year, month, 1)
    supply = state.sub(Supply)
    (start,) = supply.sites
    family = "synthetic_opioid_era"
    site = replace(
        start,
        kind="small_lab",
        tier="small_lab",
        product="fentanyl",
        family=family,
        suppliers=default_suppliers(data, supply, "fentanyl", family, state.turn),
    )
    game.state = state.with_sub(supply.put_site(site))
    return game


def test_the_substituter_wants_the_race_last_and_reserves_it(data: GameData) -> None:
    assert _player(data, 2017, 2).substitution_moves() == []
    game = _player(data, 2017, 6)
    ((want, start),) = game.substitution_moves()
    assert want.key == f"research:{NODE_2}" and want.one_off_cents == 6_000_000
    assert game.wants()[-1][0].key == want.key
    start()
    (project,) = game.state.sub(Research).projects_of(PLAYER_ORG_ID)
    assert project.node == NODE_2 and project.active
    assert any(w.key == want.key and w.one_off_cents == 6_000_000 for w in game.reserves())


def test_the_substituter_moves_its_lab_when_the_family_opens(data: GameData) -> None:
    game = _player(data, 2018, 1)
    game.switch_families()
    assert game.state.sub(Supply).sites[0].family == "synthetic_opioid_era"
    game.state = knowing(game.state, PLAYER_ORG_ID, NODE_2, game.state.turn - 1)
    game.switch_families()
    assert game.state.sub(Supply).sites[0].family == "fentanyl_era_2"


def test_the_race_log_reads_the_first_its_margin_and_its_share(data: GameData) -> None:
    log = RaceLog(data)
    log.opens = {"fentanyl_era_2": 165}
    log.through = {("fentanyl_era_2", 5): 140, ("fentanyl_era_2", 6): 144,
                   ("fentanyl_era_2", 7): 170}  # fmt: skip
    for t in range(129, 141):
        log.sold[("fentanyl", t)] = Counter({5: 10, 6: 30})
    for t in range(141, 153):
        log.sold[("fentanyl", t)] = Counter({5: 20, 6: 20})
    (race,) = log.races()
    assert (race["turn"], race["rivals_through"], race["margin_months"]) == (140, 2, 4)
    assert (race["share_before_bp"], race["share_after_bp"]) == (2500, 5000)
    assert race["first_is_player"] is False

    log.lands = {141: {"synthetic_opioid_era"}}
    log.made = {("synthetic_opioid_era", t): (9 if t < 141 else 6, 10) for t in range(129, 153)}
    (control,) = log.controls()
    assert (control["made_before"], control["made_after"]) == (108, 72)
    log.made.pop(("synthetic_opioid_era", 150))
    assert log.controls() == []  # a lab that stopped tells nothing of the control


def test_the_race_log_sees_a_rival_that_later_collapsed(data: GameData) -> None:
    log = RaceLog(data)
    state = joined(data, 2017, 12)
    known = state.with_sub(state.sub(Research).with_known(Known(9, NODE_2, 142), True))
    log.watch(known)
    log.watch(replace(state, turn=state.turn + 1))
    assert log.through == {("fentanyl_era_2", 9): 142} and log.announced() == ["fentanyl_era_2"]


def test_the_readings_compute(data: GameData) -> None:
    del data
    assert SUBSTITUTER in THIRTY_RUNS and SUBSTITUTER not in FIVE_30
    for tid in ("T-M12-1", "T-M12-2", "T-M12-3", "T-M12-4"):
        assert _target(tid).read({})[1] == "not read"

    def game(name: str, cents: int, races: list[dict[str, object]]) -> GameReading:
        r = GameReading(name, 1, 30)
        r.revenue_by_product = [{"fentanyl": 999}] * 11 + [{"fentanyl": cents, "cannabis": 7}] * 3
        r.races_opened, r.races = ["fentanyl_era_2"], races
        r.controls = [
            {"turn": 141, "family": "synthetic_opioid_era", "made_before": 100,
             "wanted_before": 125, "made_after": 60, "wanted_after": 120}
        ]  # fmt: skip
        return r

    race: dict[str, object] = {
        "family": "fentanyl_era_2", "first_is_player": False, "turn": 143, "rivals_through": 2,
        "margin_months": 3, "share_before_bp": 2000, "share_after_bp": 2600,
    }  # fmt: skip
    mine = {**race, "first_is_player": True, "share_after_bp": 1900}
    rs = {
        "aggressive/30y": [game("a", 200, [race])],
        SUBSTITUTER: [game("s", 300, [mine])],
    }
    text, verdict = _target("T-M12-1").read(rs)
    assert verdict == "met" and text.startswith("pooled 1.50x ($9 against $6) over 3")
    level = {**rs, SUBSTITUTER: [game("s", 208, [mine])]}  # 1.04x, a hundredth under the band
    assert _target("T-M12-1").read(level)[1] == "miss"
    text, verdict = _target("T-M12-2").read(rs)
    assert verdict == "met" and text.endswith("a rival's share rose in 100% (band 80%)")
    fell = {**rs, "aggressive/30y": [game("a", 200, [race] * 3 + [{**race, "share_after_bp": 1}])]}
    assert _target("T-M12-2").read(fell)[1] == "miss"  # three of four
    assert "a rival first: 20.0% before, 26.0% after (medians of 1 races; rose in 1)" in text
    assert (
        "the substituter first: 20.0% before, 19.0% after (medians of 1 races; rose in 0)" in text
    )
    text, _ = _target("T-M12-3").read(rs)
    assert text == ("fentanyl_era_2: through early in 1/1 games, rivals through 2, margin 3 months")
    text, _ = _target("T-M12-4").read(rs)
    assert text == (
        "2017-10 synthetic_opioid_era: 100 to 60 lots, 80% to 50% of those set out to make"
        " (1 games)"
    )

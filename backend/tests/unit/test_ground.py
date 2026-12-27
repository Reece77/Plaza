"""PL-M20 sub-task 4 (question 6): influence and informants read the agency whose ground they
stand on. Europe's agency (`Abroad.agency`) counts on Europe's plazas; the FND everywhere else."""

from __future__ import annotations

from dataclasses import replace

import pytest
from simcore.state import CoreState

from plaza.loader import game_data
from plaza.sim import influence, informants
from plaza.sim.abroad import on_ground
from plaza.sim.abroad_state import Abroad
from plaza.sim.agency_state import AgencyState, CapabilityState
from plaza.sim.corridors import enter_region, live_data
from plaza.sim.data_models import GameData
from plaza.sim.influence import _expose, resets, shock_this_month, turn_chance_bp
from plaza.sim.influence_state import Influence, ReachLine
from plaza.sim.influence_views import explain_line
from plaza.sim.informants import ApproachTerms, approach_bp, informants_month
from plaza.sim.logistics_actions import OpenRouteAction
from plaza.sim.members import Members
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.streams import rng_factory
from tests.support import Game

HOME = 4
TO_ANTWERP = 15


def _programmes(agency: AgencyState, level: int) -> AgencyState:
    rest = [c for c in agency.capabilities if c.key != "informant_programmes"]
    caps = tuple(
        sorted([*rest, CapabilityState("informant_programmes", level)], key=lambda c: c.key)
    )
    return replace(agency, capabilities=caps)


@pytest.fixture(scope="module")
def base() -> GameData:
    return game_data()


@pytest.fixture
def data(base: GameData, both: CoreState) -> GameData:
    """The data a month reads once Europe is entered."""
    return live_data(both, base)


@pytest.fixture
def both(base: GameData) -> CoreState:
    """Both agencies running: the FND's informant programmes at 1, Europe's at 4."""
    g = Game(base)
    g.act(OpenRouteAction(TO_ANTWERP))
    g.advance(2)
    for region in (4, 7):  # Europe is reached from the Caribbean
        g.state, _entries, _log = enter_region(g.state, g.rng, base, region)
    office = g.state.sub(Abroad).agency
    assert office is not None
    state = g.state.with_sub(_programmes(g.state.sub(AgencyState), 1))
    return state.with_sub(replace(state.sub(Abroad), agency=_programmes(office, 4)))


@pytest.fixture
def antwerp(data: GameData) -> int:
    plaza = data.world.plaza("antwerp")
    assert plaza is not None
    return plaza.id


def _with(state: CoreState, *lines: ReachLine) -> CoreState:
    inf = state.sub(Influence)
    for ln in lines:
        inf = inf.put(ln)
    return state.with_sub(inf)


def test_the_ground_names_the_agency(data: GameData, both: CoreState, antwerp: int) -> None:
    office = both.sub(Abroad).agency
    assert on_ground(both, data, antwerp) == (office, data.abroad)
    assert on_ground(both, data, HOME) == (both.sub(AgencyState), data)
    before = both.with_sub(replace(both.sub(Abroad), agency=None))
    assert on_ground(before, data, antwerp) == (both.sub(AgencyState), data)


def test_a_line_turns_by_its_own_agencys_programmes(
    data: GameData, both: CoreState, antwerp: int
) -> None:
    there = turn_chance_bp(both, data, antwerp, "police", 2)
    here = turn_chance_bp(both, data, HOME, "police", 2)
    assert there == min(data.balance.influence.turn.max_bp, 4 * here) and there > here


def test_the_explain_shows_that_agencys_programmes(
    data: GameData, both: CoreState, antwerp: int
) -> None:
    def shown(plaza_id: int, institution: str) -> int:
        ex = explain_line(both, data, plaza_id, institution)
        return next(x.value for x in ex.risk if "informant programmes" in x.label)

    port = next(k for k in influence.institutions_at(data, influence.plaza_of(data, antwerp)))  # type: ignore[arg-type]
    assert shown(antwerp, port) == 4 and shown(HOME, "police") == 1


def test_an_exposure_presses_the_agency_whose_ground_it_was(
    data: GameData, both: CoreState, antwerp: int
) -> None:
    gain = data.balance.influence.exposed.pressure_bp
    for plaza_id, abroad in ((antwerp, True), (HOME, False)):
        line = ReachLine(plaza_id, "police", points=4000)
        out, _log = _expose(_with(both, line), data, line, 2)
        home = out.sub(AgencyState).pressure_bp - both.sub(AgencyState).pressure_bp
        office = out.sub(Abroad).agency.pressure_bp - both.sub(Abroad).agency.pressure_bp  # type: ignore[union-attr]
        assert (home, office) == ((0, gain) if abroad else (gain, 0))


def test_each_ground_resets_with_its_own_cycle(
    data: GameData, both: CoreState, antwerp: int
) -> None:
    """The FND's cycle turns in January 2009, Europe's in January 2010."""
    lines = (ReachLine(HOME, "politics", points=6000), ReachLine(antwerp, "politics", points=6000))
    for turn, moved, kept in ((36, HOME, antwerp), (48, antwerp, HOME)):
        out, log = resets(_with(both, *lines).with_turn(turn), data, rng_factory(1))
        points = {ln.plaza_id: ln.points for ln in out.sub(Influence).lines}
        assert points[moved] < 6000 and points[kept] == 6000
        assert dict(log[0].params) == {"politics": 1, "courts": 0}


def test_the_fnds_shocks_leave_reach_in_europe(
    data: GameData, both: CoreState, antwerp: int
) -> None:
    lines = (ReachLine(HOME, "police", points=4000), ReachLine(antwerp, "police", points=4000))
    for turn in (11, (2027 - 2006) * 12 + 7):  # a dated escalation; seed 1's generated surge
        state = _with(both, *lines).with_turn(turn)
        assert shock_this_month(state, data, rng_factory(1))
        assert not shock_this_month(state, data.abroad, rng_factory(1))
        out, _log = resets(state, data, rng_factory(1))
        points = {ln.plaza_id: ln.points for ln in out.sub(Influence).lines}
        assert points == {HOME: 2000, antwerp: 4000}


def test_a_member_is_approached_by_the_agency_where_they_are_posted(
    data: GameData, both: CoreState, monkeypatch: pytest.MonkeyPatch
) -> None:
    terms = ApproachTerms(500, 0, 0, 0)
    office = both.sub(Abroad).agency
    assert office is not None
    assert approach_bp(both, data, terms, office) > approach_bp(
        both, data, terms, both.sub(AgencyState)
    )
    posted = both.sub(Members).active_ids(PLAYER_ORG_ID)[-1]
    seen: dict[int, int] = {}

    def watched(state: CoreState, d: GameData, t: ApproachTerms, agency: AgencyState) -> int:
        seen[len(seen)] = agency.agency_id
        return 0

    monkeypatch.setattr(informants, "targets_abroad", lambda s, d: frozenset({("person", posted)}))
    monkeypatch.setattr(informants, "approach_bp", watched)
    informants_month(both, rng_factory(1), data)
    assert sorted(seen.values()) == [1] * (len(seen) - 1) + [office.agency_id]

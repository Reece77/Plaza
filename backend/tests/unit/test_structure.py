"""PL-M2: the organisation's structure, its actions, exposure, coordination, span and seats.

The starting crew (balance members.start_crew): 1 the leader, 2 a cell leader, 3 a producer
(member), 4 a producer (associate), 5 a courier (member), 6 a distributor (member), 7 a
distributor (associate), 8 an enforcer (member), 9 a lookout (associate)."""

from __future__ import annotations

from dataclasses import replace

import pytest
from simcore.kernel.errors import InvalidActionError, OrgRuleError, SimError, UnknownSeatError
from simcore.org.models import OrgState
from simcore.org.seat_models import LeadershipState
from simcore.state import CoreState, state_digest

from plaza.sim.data_models import GameData
from plaza.sim.errors import PersonNotFoundError
from plaza.sim.members import Members, work_month
from plaza.sim.org_actions import (
    AppointSeat,
    CreateUnit,
    DissolveUnit,
    MoveMember,
    OrgAction,
    RenameUnit,
    SetAuthority,
    SetCompartment,
    SetUnitLeader,
    VacateSeat,
    apply_action,
)
from plaza.sim.state import CellLevels
from plaza.sim.structure import (
    cell_exposure_bp,
    cells_unlocked,
    coordination_bp,
    exposure_bp,
    leader_span_bonus,
    manager_terms,
    org_view,
    overhead_bp,
    seat_effect,
    seat_score,
    span_of,
)
from tests.support import play_from, started, with_extra_members


def run(state: CoreState, data: GameData, *actions: OrgAction) -> CoreState:
    for a in actions:
        state = apply_action(state, a, data)
    return state


def big(data: GameData) -> CoreState:
    """A 21-member organisation (cells unlocked); ids 10-21 are copies of the crew."""
    return with_extra_members(started(data), 12)


# --- data --------------------------------------------------------------------------------


def test_org_data_loads(data: GameData) -> None:
    assert [k.key for k in data.org.unit_kinds] == ["crew", "cell", "region"]
    assert data.org.level_keys() == ("open", "standard", "tight")
    assert [s.key for s in data.seats.seats] == [
        "second_in_command",
        "head_of_security",
        "chief_accountant",
        "head_of_logistics",
    ]
    assert data.balance.org.cells_unlock_members == 20  # spec 3 (Reece's decision 1)
    assert data.balance.org.manager_keys == ("leadership", "charisma", "management")


def test_inert_seats_name_their_milestone(data: GameData) -> None:
    for key, milestone in (("chief_accountant", "PL-M4"), ("head_of_logistics", "PL-M3c")):
        seat = data.seats.seat(key)
        assert not seat.has_authority and seat.milestone == milestone


# --- the start -----------------------------------------------------------------------------


def test_a_new_game_has_no_units_or_seats(data: GameData) -> None:
    state = started(data)
    assert state.sub(OrgState) == OrgState()
    assert state.sub(LeadershipState) == LeadershipState()
    view = org_view(state)
    assert view.root_leader_id == 1
    assert view.reports[1] == tuple(range(2, 10))


# --- units ---------------------------------------------------------------------------------


def test_crews_from_the_start_cells_and_regions_at_twenty(data: GameData) -> None:
    state = started(data)
    assert not cells_unlocked(state, data)
    state = run(state, data, CreateUnit("crew", "North crew"))
    assert state.sub(OrgState).units[0].kind == "crew"
    with pytest.raises(OrgRuleError, match="20 members"):
        run(state, data, CreateUnit("cell", "A cell"))
    with pytest.raises(OrgRuleError, match="20 members"):
        run(state, data, CreateUnit("region", "South", zone="producing_region"))
    bigger = big(data)
    assert cells_unlocked(bigger, data)
    bigger = run(bigger, data, CreateUnit("cell", "A cell"))
    assert bigger.sub(CellLevels).of(1, "x") == "standard"  # the default level


def test_where_units_may_sit(data: GameData) -> None:
    state = run(
        big(data),
        data,
        CreateUnit("region", "Sierra", zone="producing_region"),  # 1
        CreateUnit("cell", "Cell A", parent_id=1),  # 2
        CreateUnit("crew", "Crew A", parent_id=2),  # 3
    )
    for bad in (
        CreateUnit("crew", "x", parent_id=1),  # crews sit at the root or in a cell
        CreateUnit("cell", "x", parent_id=2),  # cells sit at the root or in a region
        CreateUnit("region", "x", parent_id=1, zone="transit_corridor"),
        CreateUnit("region", "x", zone="producing_region"),  # one region per zone
        CreateUnit("region", "x", zone="nowhere"),
        CreateUnit("crew", "x", zone="producing_region"),
        CreateUnit("squad", "x"),
        CreateUnit("crew", "Cell A"),  # names are unique
    ):
        with pytest.raises(OrgRuleError):
            apply_action(state, bad, data)


def test_leaders_need_rank_and_membership(data: GameData) -> None:
    state = run(started(data), data, CreateUnit("crew", "Crew"), MoveMember(4, 1))
    with pytest.raises(OrgRuleError, match="member or above"):
        apply_action(state, SetUnitLeader(1, 4), data)  # an associate
    with pytest.raises(OrgRuleError, match="member of the unit"):
        apply_action(state, SetUnitLeader(1, 3), data)
    with pytest.raises(OrgRuleError):
        apply_action(state, SetUnitLeader(1, 1), data)  # the leader
    with pytest.raises(PersonNotFoundError):
        apply_action(state, SetUnitLeader(1, 99), data)
    state = run(state, data, MoveMember(3, 1), SetUnitLeader(1, 3))
    assert state.sub(OrgState).unit(1).leader_id == 3  # type: ignore[union-attr]
    with pytest.raises(OrgRuleError, match="remove them as its leader"):
        apply_action(state, MoveMember(3, None), data)
    big_state = run(big(data), data, CreateUnit("cell", "Cell"), MoveMember(3, 1))
    with pytest.raises(OrgRuleError, match="cell leader or above"):
        apply_action(big_state, SetUnitLeader(1, 3), data)


def test_reorganising_records_morale_nudges(data: GameData) -> None:
    state = run(
        started(data),
        data,
        CreateUnit("crew", "Crew"),
        MoveMember(3, 1),
        MoveMember(5, 1),
        SetUnitLeader(1, 3),
    )
    nudges = [(n.person_id, n.points) for n in state.sub(OrgState).nudges]
    move, new_leader = data.balance.org.reorg.move, data.balance.org.reorg.new_leader_members
    assert nudges == [(3, move), (5, move), (5, new_leader)]


def test_rename_and_dissolve(data: GameData) -> None:
    state = run(
        big(data),
        data,
        CreateUnit("region", "Sierra", zone="producing_region"),  # 1
        CreateUnit("cell", "Cell A", parent_id=1),  # 2
        CreateUnit("crew", "Crew A", parent_id=2),  # 3
        MoveMember(5, 3),
        RenameUnit(3, "  Crew   B "),
    )
    assert state.sub(OrgState).unit(3).name == "Crew B"  # type: ignore[union-attr]
    with pytest.raises(OrgRuleError, match="cannot move up"):
        apply_action(state, DissolveUnit(2), data)  # its crew cannot sit in a region
    state = run(state, data, DissolveUnit(3))
    assert state.sub(OrgState).unit_of(5) == 2
    state = run(state, data, DissolveUnit(1))  # the cell moves to the root
    assert state.sub(OrgState).unit(2).parent_id is None  # type: ignore[union-attr]
    state = run(state, data, DissolveUnit(2))
    assert state.sub(CellLevels).levels == ()
    assert org_view(state).unit_of[5] is None


def test_a_refused_action_changes_nothing(data: GameData) -> None:
    state = run(started(data), data, CreateUnit("crew", "Crew"))
    before = state_digest(state)
    for bad in (
        MoveMember(3, 7),
        DissolveUnit(9),
        SetCompartment(1, "tight"),  # a crew has no level
        AppointSeat("second_in_command", 4),  # an associate
        VacateSeat("head_of_security"),
        SetAuthority("chief_accountant", True),
    ):
        with pytest.raises(SimError):
            apply_action(state, bad, data)
    assert state_digest(state) == before


# --- compartmentalisation and coordination ------------------------------------------------


def two_cells(data: GameData, level: str) -> CoreState:
    """Cells 1 and 2 at the root: 2 leads cell 1 with 3 and 4; 10 leads cell 2 with 5 and 6."""
    state = run(
        big(data),
        data,
        CreateUnit("cell", "Cell A"),
        CreateUnit("cell", "Cell B"),
        MoveMember(2, 1),
        MoveMember(3, 1),
        MoveMember(4, 1),
        SetUnitLeader(1, 2),
        MoveMember(10, 2),
        MoveMember(5, 2),
        MoveMember(6, 2),
        SetUnitLeader(2, 10),
    )
    if level != "standard":
        state = run(state, data, SetCompartment(1, level))
    return state


def test_exposure_by_level(data: GameData) -> None:
    others = 20
    tight = exposure_bp(two_cells(data, "tight"), data)
    standard = exposure_bp(two_cells(data, "standard"), data)
    open_ = exposure_bp(two_cells(data, "open"), data)
    # member 3 of cell A knows 2 and 4, and the leader; standard adds B's leader 10; open, B
    assert tight[3] == 10_000 * 3 // others
    assert standard[3] == 10_000 * 4 // others
    assert open_[3] == 10_000 * 6 // others
    assert tight[1] == standard[1] == 10_000  # the leader knows everyone
    # the open core (15 members outside cells) knows itself and every unit leader
    assert tight[7] == 10_000 * (14 + 2) // others
    view = org_view(two_cells(data, "tight"))
    assert cell_exposure_bp(view, tight) == {1: tight[3], 2: standard[5]}


def test_tightening_raises_overhead_and_lowers_coordination(data: GameData) -> None:
    levels = ("open", "standard", "tight")
    over = [overhead_bp(two_cells(data, lv), data)[3] for lv in levels]
    layer = data.balance.org.layer_overhead_bp
    assert over == [data.balance.compartments.of(lv).overhead_bp + layer for lv in levels]
    coord = [coordination_bp(overhead_bp(two_cells(data, lv), data), 1) for lv in levels]
    assert coord[0] > coord[1] > coord[2]


def test_layers_of_command(data: GameData) -> None:
    """A crew member is one layer below the leader; the crew's own leader is not."""
    state = run(
        started(data),
        data,
        CreateUnit("crew", "Crew"),
        MoveMember(3, 1),
        MoveMember(5, 1),
        SetUnitLeader(1, 3),
    )
    over = overhead_bp(state, data)
    assert manager_terms(state, data)[3].reports <= manager_terms(state, data)[3].span_limit
    assert (over[1], over[3], over[5]) == (0, 0, data.balance.org.layer_overhead_bp)


def test_overhead_takes_learning_and_adds_hours(data: GameData) -> None:
    person = started(data).sub(Members).person(3)
    assert person is not None
    plain, heavy = work_month(person, data), work_month(person, data, 1000)
    assert heavy.other_tenths > plain.other_tenths
    assert heavy.substantive_tenths < plain.substantive_tenths


# --- span and manager quality -------------------------------------------------------------


def test_the_leader_supervises_the_crew_with_sim_cores_formulas(data: GameData) -> None:
    state = started(data)
    terms = manager_terms(state, data)
    assert set(terms) == set(range(2, 10))
    leader = state.sub(Members).person(1)
    assert leader is not None
    reports, limit = span_of(state, data, org_view(state), 1)
    assert reports == 8
    assert limit == 5 + int(leader.skills["leadership"] // 4)
    assert all(t.manager_id == 1 and t.reports == 8 for t in terms.values())


def test_an_overstretched_leader_costs_coordination(data: GameData) -> None:
    state = big(data)  # 20 reports
    terms = manager_terms(state, data)
    t = terms[2]
    assert t.reports == 20 and t.span < 1.0
    over = overhead_bp(state, data)
    assert over[2] == min(
        data.balance.org.max_overhead_bp,
        data.balance.org.overspan_overhead_bp * (t.reports - t.span_limit),
    )


def test_supervision_moves_growth(data: GameData) -> None:
    """The same game with the crew under another supervisor grows differently (M_growth)."""
    plain = started(data)
    moves = [MoveMember(p, 1) for p in range(2, 10)]
    led = run(plain, data, CreateUnit("crew", "Crew"), *moves, SetUnitLeader(1, 2))
    a, b = manager_terms(plain, data)[5], manager_terms(led, data)[5]
    assert (a.manager_id, b.manager_id) == (1, 2)
    assert a.growth != b.growth
    # members with room to grow grow at their supervisor's pace (at potential, base is 0)
    grown_a = play_from(plain, data, 12).sub(Members).people
    grown_b = play_from(led, data, 12).sub(Members).people
    assert [p.skills for p in grown_a] != [p.skills for p in grown_b]


# --- seats ---------------------------------------------------------------------------------


def test_appointing_and_vacating(data: GameData) -> None:
    state = run(started(data), data, AppointSeat("second_in_command", 2))
    assert state.sub(LeadershipState).holder(1, "second_in_command").person_id == 2  # type: ignore[union-attr]
    with pytest.raises(OrgRuleError, match="at most one seat"):
        apply_action(state, AppointSeat("head_of_security", 2), data)
    with pytest.raises(UnknownSeatError):
        apply_action(state, AppointSeat("treasurer", 3), data)
    state = run(state, data, AppointSeat("second_in_command", 3))  # replaces 2
    assert state.sub(LeadershipState).seats_of(2) == ()
    state = run(state, data, VacateSeat("second_in_command"))
    assert state.sub(LeadershipState).holders == ()


def test_seat_effect_and_the_leaders_span(data: GameData) -> None:
    state = started(data)
    assert seat_score(state, data, "second_in_command") is None
    assert seat_effect(state, data, "second_in_command") == data.balance.seats.vacant_effect
    assert leader_span_bonus(state, data) == 0
    state = run(state, data, AppointSeat("second_in_command", 2))
    e = seat_effect(state, data, "second_in_command")
    lo, hi = data.balance.seats.effect_range
    assert lo <= e <= hi
    assert leader_span_bonus(state, data) == int(data.balance.seats.effects.second_span * e // 1)


def test_authority_guardrails(data: GameData) -> None:
    state = run(started(data), data, AppointSeat("head_of_security", 3))
    state = run(state, data, SetAuthority("head_of_security", True, (("changes_per_month", 2),)))
    grant = state.sub(LeadershipState).authority(1, "head_of_security")
    assert grant is not None and grant.enabled and grant.value("changes_per_month", 0) == 2
    with pytest.raises(InvalidActionError):
        apply_action(
            state, SetAuthority("head_of_security", True, (("changes_per_month", 9),)), data
        )
    with pytest.raises(InvalidActionError, match="PL-M4"):
        apply_action(state, SetAuthority("chief_accountant", True), data)


def test_the_tidy_drops_people_who_left(data: GameData) -> None:
    from plaza.sim.structure import tidy

    state = run(
        started(data),
        data,
        CreateUnit("crew", "Crew"),
        MoveMember(3, 1),
        SetUnitLeader(1, 3),
        AppointSeat("head_of_security", 3),
    )
    m = state.sub(Members)
    jobs = tuple(
        replace(e, end_turn=0, status="ended") if e.person_id == 3 else e for e in m.employments
    )
    gone = tidy(state.with_sub(replace(m, employments=jobs)))
    assert gone.sub(OrgState).unit(1).leader_id is None  # type: ignore[union-attr]
    assert gone.sub(OrgState).unit_of(3) is None
    assert gone.sub(LeadershipState).holders == ()

"""PL-M2 sub-task 7: seat holders acting under authority on stream `seat_act` (seeded)."""

from __future__ import annotations

from simcore.org.models import OrgState
from simcore.org.seat_models import LeadershipState
from simcore.state import CoreState

from plaza.sim.data_models import GameData
from plaza.sim.org_actions import (
    AppointSeat,
    CreateUnit,
    MoveMember,
    OrgAction,
    SetAuthority,
    SetCompartment,
    apply_action,
)
from plaza.sim.seat_rules import leader_fit, run_seats
from plaza.sim.state import CellLevels
from plaza.sim.streams import rng_factory
from tests.support import play_from, started, with_extra_members


def _run(state: CoreState, data: GameData, *actions: OrgAction) -> CoreState:
    for a in actions:
        state = apply_action(state, a, data)
    return state


def leaderless_crews(data: GameData, enabled: bool = True) -> CoreState:
    state = _run(
        started(data),
        data,
        CreateUnit("crew", "Crew A"),
        CreateUnit("crew", "Crew B"),
        MoveMember(3, 1),
        MoveMember(5, 1),
        MoveMember(6, 2),
        MoveMember(8, 2),
        AppointSeat("second_in_command", 2),
    )
    return _run(
        state, data, SetAuthority("second_in_command", enabled, (("appointments_per_month", 1),))
    )


def test_without_authority_nothing_happens(data: GameData) -> None:
    state = leaderless_crews(data, enabled=False)
    out = run_seats(state, rng_factory(1), data)
    assert out.acted == 0 and out.state == state


def test_the_second_in_command_fills_one_crew_a_month(data: GameData) -> None:
    state = leaderless_crews(data)
    month1 = run_seats(state, rng_factory(1), data)
    assert month1.acted == 1
    org = month1.state.sub(OrgState)
    crew_a = org.unit(1)
    assert crew_a is not None and crew_a.leader_id in (3, 5)
    assert org.unit(2).leader_id is None  # type: ignore[union-attr]
    decision = month1.state.sub(LeadershipState).decisions[0]
    assert decision.seat == "second_in_command" and decision.action == "set_unit_leader"
    best = max((3, 5), key=lambda p: (leader_fit(state, data, p), -p))
    assert decision.mistake == (crew_a.leader_id != best)
    month2 = run_seats(month1.state.with_turn(1), rng_factory(1), data)
    assert month2.state.sub(OrgState).unit(2).leader_id in (6, 8)  # type: ignore[union-attr]


def test_same_seed_same_decisions(data: GameData) -> None:
    a = play_from(leaderless_crews(data), data, 3).sub(LeadershipState).decisions
    b = play_from(leaderless_crews(data), data, 3).sub(LeadershipState).decisions
    assert a == b and len(a) == 2


def test_mistakes_follow_the_draw(data: GameData) -> None:
    """Over many seeds some months go wrong (a worse pick) and most go right."""
    state = leaderless_crews(data)
    flags = [
        run_seats(state, rng_factory(seed), data).state.sub(LeadershipState).decisions[0].mistake
        for seed in range(60)
    ]
    assert 0 < sum(flags) < 30


def test_the_head_of_security_tightens_an_exposed_cell(data: GameData) -> None:
    state = with_extra_members(started(data), 12)
    state = _run(
        state,
        data,
        CreateUnit("cell", "Cell A"),
        CreateUnit("cell", "Cell B"),
        MoveMember(3, 1),
        MoveMember(5, 1),
        MoveMember(6, 2),
        SetCompartment(1, "open"),
        SetCompartment(2, "open"),
        AppointSeat("head_of_security", 8),
        SetAuthority(
            "head_of_security", True, (("exposure_limit_bp", 1000), ("changes_per_month", 5))
        ),
    )
    # Both cells are over the limit, so a wrong month (no cell under it) does nothing.
    outs = [run_seats(state, rng_factory(seed), data) for seed in range(10)]
    assert {o.acted for o in outs} == {0, 2}
    out = next(o for o in outs if o.acted)
    levels = out.state.sub(CellLevels)
    assert {levels.of(1, ""), levels.of(2, "")} == {"standard"}
    assert not any(d.mistake for d in out.state.sub(LeadershipState).decisions)


def test_decisions_are_kept_a_year(data: GameData) -> None:
    keep = data.balance.authority.keep_decision_turns
    state = play_from(leaderless_crews(data), data, keep + 3)
    assert all(d.turn >= state.turn - keep for d in state.sub(LeadershipState).decisions)

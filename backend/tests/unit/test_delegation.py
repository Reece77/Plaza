"""PL-M2 sub-task 9: delegated recruitment through a cell leader, over PL-M1b's recruitment
(seeded; sim-core's `work_plans` with Plaza's `Delegation`)."""

from __future__ import annotations

import pytest
from simcore.kernel.errors import InvalidActionError, OrgRuleError, SimError
from simcore.org.models import OrgState

from plaza.sim.data_models import GameData
from plaza.sim.delegation import PLAN_ACTIVITY, may_own_plan, plan_region
from plaza.sim.members import Members
from plaza.sim.org_actions import (
    AppointSeat,
    ClosePlan,
    CreateUnit,
    MoveMember,
    OpenPlan,
    SetUnitLeader,
)
from plaza.sim.recruitment import Recruitment
from tests.support import Game


def crew_with_leader(data: GameData, seed: int = 7) -> Game:
    """Member 2 (the cell leader) leads Crew A, with member 5 in it."""
    g = Game(data, seed=seed)
    for a in (
        CreateUnit("crew", "Crew A"),
        MoveMember(2, 1),
        MoveMember(5, 1),
        SetUnitLeader(1, 2),
    ):
        g.act(a)
    return g


def test_who_may_run_a_plan(data: GameData) -> None:
    g = crew_with_leader(data)
    assert may_own_plan(g.state, 2)
    assert not may_own_plan(g.state, 5)  # a member, not a leader
    assert not may_own_plan(g.state, 1)  # the leader never delegates to themselves
    with pytest.raises(OrgRuleError, match="crew or cell leader"):
        g.act(OpenPlan(owner_id=5, role="courier", target=2))
    g.act(AppointSeat("second_in_command", 3))
    assert may_own_plan(g.state, 3)


def test_plan_rules(data: GameData) -> None:
    g = crew_with_leader(data)
    for bad in (
        OpenPlan(owner_id=2, role="lieutenant", target=1),  # promoted, not recruited
        OpenPlan(owner_id=2, role="courier", target=0),
        OpenPlan(owner_id=2, role="courier", target=1, ratio_bp=5000),
        OpenPlan(owner_id=2, role="courier", target=1, channel="recruiter"),  # not a recruiter
        OpenPlan(owner_id=2, role="courier", target=1, channel="nope"),
    ):
        with pytest.raises((OrgRuleError, InvalidActionError)):
            g.act(bad)
    g.act(OpenPlan(owner_id=2, role="courier", target=2))
    plan = g.state.sub(OrgState).plan(1)
    assert plan is not None and plan.unit_id == 1 and plan.status == "active"
    assert plan_region(g.state, data, plan) == data.balance.regions.home
    g.act(ClosePlan(1))
    with pytest.raises(SimError):
        g.act(ClosePlan(1))


def test_a_crew_leader_recruits_into_the_crew(data: GameData) -> None:
    g = crew_with_leader(data)
    g.act(OpenPlan(owner_id=2, role="courier", target=2, ratio_bp=12000))
    g.advance(1)
    rec = g.state.sub(Recruitment)
    assert [(s.actor_id, s.plan_id, s.role) for s in rec.searches] == [(2, 1, "courier")]
    acted = [i for r in g.results for i in r.log_items if i.kind == PLAN_ACTIVITY]
    assert acted and "opened a new search" in acted[0].message
    g.advance(11)
    org = g.state.sub(OrgState)
    plan = org.plan(1)
    assert plan is not None and plan.hired >= 1
    members = g.state.sub(Members)
    for pid in plan.hires:
        assert org.unit_of(pid) == 1  # hires join the plan's unit
        assert members.person(pid).role == "courier"  # type: ignore[union-attr]
        assert pid in members.active_ids(1) or org.unit_of(pid) == 1


def test_same_seed_same_delegation(data: GameData) -> None:
    runs = []
    for _ in range(2):
        g = crew_with_leader(data, seed=11)
        g.act(OpenPlan(owner_id=2, role="courier", target=2, ratio_bp=12000))
        g.advance(6)
        runs.append(
            (
                g.state.sub(OrgState).plans,
                [(i.kind, i.message) for r in g.results for i in r.log_items],
            )
        )
    assert runs[0] == runs[1]


def test_a_plan_pauses_when_its_owner_stops_leading(data: GameData) -> None:
    g = crew_with_leader(data)
    g.act(OpenPlan(owner_id=2, role="courier", target=2))
    g.act(SetUnitLeader(1, None))
    g.advance(1)
    plan = g.state.sub(OrgState).plan(1)
    assert plan is not None and plan.status == "paused"

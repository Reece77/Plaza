"""The members (PL-M1a sub-tasks 4-5): the leader's build, the starting crew, the standard
work month and the people phase."""

from __future__ import annotations

import pytest
from simcore.kernel.calendar import MONTHS_PER_YEAR
from simcore.kernel.fastcopy import replace
from simcore.people.models import Person, current_ability

from plaza.sim.data_models import GameData
from plaza.sim.errors import InvalidLeaderAgeError
from plaza.sim.members import (
    LEADER_ID,
    Members,
    build_crew,
    build_leader,
    starting_members,
    work_month,
)
from plaza.sim.setup import new_game
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.streams import rng_factory
from tests.support import play

BACKGROUNDS = ("smuggler", "producer", "enforcer", "accountant", "fixer")


def _leader(data: GameData, background: str = "smuggler", age: int = 35, seed: int = 7) -> Person:
    return build_leader(
        rng=rng_factory(seed), turn=0, data=data, leader_name="Ana Maria Reyes",
        background=background, age=age,
    )  # fmt: skip


def _start(data: GameData, seed: int = 7) -> Members:
    return starting_members(
        rng=rng_factory(seed), turn=0, data=data, entity_id=PLAYER_ORG_ID,
        leader_name="Ana Reyes", background="fixer", leader_age=35,
    )  # fmt: skip


def test_the_leader_takes_the_players_name_age_and_background(data: GameData) -> None:
    leader = _leader(data, age=41)
    assert leader.id == LEADER_ID
    assert (leader.first_name, leader.last_name) == ("Ana Maria", "Reyes")
    assert leader.age(0) == 41
    assert leader.is_founder and leader.founding_member
    assert leader.background == "smuggler"
    assert (leader.role, leader.level) == ("leader", "leader")
    assert leader.strain == data.balance.strain.founder_start


@pytest.mark.parametrize("background", BACKGROUNDS)
def test_the_background_lean_adds_to_its_skills(data: GameData, background: str) -> None:
    lean = _leader(data, background=background)
    # the same draws with no bonus: another background's bonus touches other skills
    other = "producer" if background != "producer" else "smuggler"
    base = _leader(data, background=other)
    bonus = data.balance.members.background_bonus[background]
    for skill, points in bonus.items():
        expected = min(20.0, base.skills[skill] + points)
        if skill not in data.balance.members.background_bonus[other]:
            assert lean.skills[skill] == pytest.approx(expected)
    assert lean.potential_ability >= current_ability(lean, data.people)


def test_the_chosen_age_moves_no_draw(data: GameData) -> None:
    young, old = _leader(data, age=28), _leader(data, age=45)
    assert young.skills == old.skills
    assert young.hidden == old.hidden
    assert (old.birth_turn - young.birth_turn) == -17 * MONTHS_PER_YEAR


@pytest.mark.parametrize("age", [27, 46])
def test_the_leaders_age_is_28_to_45(data: GameData, age: int) -> None:
    with pytest.raises(InvalidLeaderAgeError):
        _leader(data, age=age)


def test_the_crew_follows_the_balance_file(data: GameData) -> None:
    crew = build_crew(rng=rng_factory(3), turn=0, data=data, first_id=2)
    slots = data.balance.members.start_crew
    assert [(p.role, p.level) for p in crew] == [(s.role, s.rank) for s in slots]
    assert [p.id for p in crew] == list(range(2, 2 + len(slots)))
    lo, hi = data.balance.people.initial_strain.lo, data.balance.people.initial_strain.hi
    assert all(lo <= p.strain <= hi for p in crew)
    assert all(p.age(0) >= 18 for p in crew)
    assert all("informant_risk" in p.hidden for p in crew)


def test_same_seed_same_crew_and_another_seed_differs(data: GameData) -> None:
    assert _start(data, seed=11) == _start(data, seed=11)
    assert _start(data, seed=11).people != _start(data, seed=12).people


def test_the_organisation_knows_its_leader_exactly_and_its_crew_as_ranges(
    data: GameData,
) -> None:
    members = _start(data)
    assert members.active_ids(PLAYER_ORG_ID) == tuple(p.id for p in members.people)
    leader_view = members.reveal(PLAYER_ORG_ID, LEADER_ID)
    assert leader_view is not None
    assert all(rec.hw == 0 for key, rec in leader_view.attributes if key != "potential_ability")
    crew_view = members.reveal(PLAYER_ORG_ID, LEADER_ID + 1)
    assert crew_view is not None
    assert crew_view.record("production").hw == data.balance.reveal.initial_hw.skill
    assert crew_view.record("loyalty").hw == data.balance.reveal.initial_hw.personality
    keys = {k for k, _ in crew_view.attributes}
    assert not keys & set(data.people.hidden_keys)  # hidden traits have no reveal record


def test_a_standard_work_month(data: GameData) -> None:
    members = _start(data)
    courier = next(p for p in members.people if p.role == "courier")
    producer = next(p for p in members.people if p.role == "producer")
    m = data.balance.members
    month_c, month_p = work_month(courier, data), work_month(producer, data)
    assert month_c.total_tenths == round(2400 * 10 / 12 * m.work_share.of("courier"))
    assert month_p.total_tenths == round(2400 * 10 / 12 * m.work_share.default)
    burnt = replace(courier, burnout_since=0, last_burnout_turn=0)
    assert work_month(burnt, data).total_tenths == round(
        2400 * 10 / 12 * data.balance.strain.burnout_capacity * m.work_share.of("courier")
    )
    assert month_c.substantive_tenths == round(month_c.total_tenths * m.substantive_share)
    assert month_c.area_tenths == ()


def test_new_game_holds_the_leader_and_the_crew(data: GameData) -> None:
    game = new_game(
        name="t", master_seed=5, org_name="O", leader_name="L", background="enforcer",
        scenario_id="standard", difficulty="boss", ironman=False, data=data,
    )  # fmt: skip
    members = game.state.sub(Members)
    assert len(members.people) == 1 + len(data.balance.members.start_crew)
    assert members.people[0].is_founder
    assert members.people[0].age(0) == data.balance.members.leader_default_age


def test_the_people_phase_grows_narrows_and_strains(data: GameData) -> None:
    start = play(data, seed=4, turns=0).state.sub(Members)
    later = play(data, seed=4, turns=12).state.sub(Members)
    assert [p.id for p in later.people] == [p.id for p in start.people]
    crew_id = LEADER_ID + 1
    before, after = start.reveal(PLAYER_ORG_ID, crew_id), later.reveal(PLAYER_ORG_ID, crew_id)
    assert before is not None and after is not None
    assert after.record("production").hw < before.record("production").hw
    assert any(a.skills != b.skills for a, b in zip(start.people, later.people, strict=True))
    assert any(a.strain != b.strain for a, b in zip(start.people, later.people, strict=True))
    assert play(data, seed=4, turns=12).state == play(data, seed=4, turns=12).state

"""The people data (PL-M1a sub-task 2): skills, personality, interests, names, roles and ranks,
and the people balance sections, loaded through sim-core's DataRegistry and checked across
sections. Invalid data fails at load."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from simcore.kernel.errors import InvalidDataError

from plaza.loader import load_game_data
from plaza.sim.data_models import GameData

DATA = Path(__file__).resolve().parents[2] / "plaza" / "data"


def test_skills_follow_the_spec_and_reece_s_decision(data: GameData) -> None:
    groups: dict[str, list[str]] = {}
    for s in data.skills.skills:
        groups.setdefault(s.group, []).append(s.key)
    assert groups == {
        "operations": ["production", "logistics", "negotiation", "finance", "security", "stamina"],
        "discretion": ["discretion", "counter_surveillance", "composure"],
        "leadership": ["leadership", "management", "judgement", "charisma", "judgment_of_talent"],
    }


def test_personality_and_hidden_traits(data: GameData) -> None:
    people = data.people
    assert {"loyalty", "ambition", "greed", "professionalism"} <= set(people.personality_keys)
    assert people.hidden_keys == (
        "consistency",
        "burnout_risk",
        "big_moments",
        "poachability",
        "informant_risk",
    )
    assert not set(people.hidden_keys) & set(people.personality_keys)


def test_roles_and_ranks_follow_spec_5_2(data: GameData) -> None:
    roles = data.roles
    crew_roles = [r.key for r in roles.roles if not r.leader_only]
    assert crew_roles == [
        "lieutenant",
        "cell_leader",
        "producer",
        "courier",
        "distributor",
        "accountant",
        "fixer",
        "enforcer",
        "lookout",
        "recruiter",
    ]
    assert [r.key for r in roles.ranks if not r.leader_only] == [
        "associate",
        "member",
        "cell_leader",
        "lieutenant",
        "council",
    ]
    assert tuple(data.balance.people.levels) == roles.rank_keys()
    assert roles.holds(roles.role("lieutenant"), "lieutenant")
    assert not roles.holds(roles.role("lieutenant"), "member")
    assert roles.holds(roles.role("producer"), "associate")


def test_the_areas_are_the_plazas_appended_and_no_tags_yet(data: GameData) -> None:
    """PL-M3a (PL-M1a decision 2): the plazas are the areas, in id order, all drawn from the
    jumped sub-stream (none from the main generator), so no earlier draw moves."""
    people = data.people
    assert people.area_keys == tuple(p.key for p in data.plazas.plazas)
    assert people.tags == ()
    assert people.familiarity_main_draws == 0
    assert all(level.home_familiarity is not None for level in data.balance.people.levels.values())


def test_every_member_is_an_adult(data: GameData) -> None:
    assert all(level.age.lo >= 18 for level in data.balance.people.levels.values())


def test_start_crew_is_within_spec_2_1(data: GameData) -> None:
    assert 6 <= len(data.balance.members.start_crew) <= 10


@pytest.mark.parametrize(
    ("file", "old", "new"),
    [
        # sim-core reads these by name
        ("skills.yaml", "key: stamina,", "key: endurance,"),
        ("skills.yaml", "key: judgment_of_talent,", "key: talent_eye,"),
        ("personality.yaml", "key: professionalism,", "key: discipline,"),
        ("personality.yaml", "- { key: burnout_risk }", "- { key: fatigue }"),
        ("personality.yaml", "- { key: informant_risk }", "- { key: other_risk }"),
        # across sections
        ("roles.yaml", "primary: [production]", "primary: [chemistry]"),
        ("roles.yaml", "min_rank: lieutenant", "min_rank: captain"),
        ("roles.yaml", "{ key: council, label: Council }", "{ key: elder, label: Elder }"),
        (
            "balance.yaml",
            "- { role: lookout, rank: associate }",
            "- { role: lieutenant, rank: member }",
        ),
        (
            "balance.yaml",
            "- { role: lookout, rank: associate }",
            "- { role: leader, rank: leader }",
        ),
        ("balance.yaml", "smuggler: { logistics: 4 }", "smuggler: { sailing: 4 }"),
        ("balance.yaml", "name_pool: latin_america", "name_pool: atlantis"),
        ("balance.yaml", "courier: 0.85", "postman: 0.85"),
        ("balance.yaml", "leader_default_age: 35", "leader_default_age: 50"),
        ("balance.yaml", "initial_strain: [5, 25]", "initial_strain: [5, 125]"),
    ],
)
def test_invalid_people_data_fails_at_load(tmp_path: Path, file: str, old: str, new: str) -> None:
    folder = tmp_path / "data"
    shutil.copytree(DATA, folder)
    text = (folder / file).read_text(encoding="utf-8")
    assert old in text
    (folder / file).write_text(text.replace(old, new, 1), encoding="utf-8")
    with pytest.raises(InvalidDataError):
        load_game_data(folder)

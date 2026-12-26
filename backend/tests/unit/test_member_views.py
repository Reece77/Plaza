"""Hidden values never leave the engine (PL-M1a sub-task 6; SC-0008; questions 10).

Informant risk, the other hidden traits, potential ability and unrevealed tags live in
`Person` only; the views the API and prompts read are registered, carry none of them, and
show attributes as the ranges the organisation has revealed."""

from __future__ import annotations

import dataclasses

import pytest
from simcore.kernel.errors import HiddenValueError, UnknownPersonError
from simcore.kernel.hidden import check_public, hidden_names, registered_views
from simcore.people.models import Person
from simcore.people.reveal import revealed_range
from simcore_llm.prompts import PublicFacts

from plaza.llm.facts import member_facts
from plaza.sim.actions import Promote, apply_action
from plaza.sim.data_models import GameData
from plaza.sim.errors import PersonNotFoundError
from plaza.sim.member_views import (
    AttrRangeView,
    MemberDetailView,
    MemberSummaryView,
    detail_view,
    roster_view,
)
from plaza.sim.members import LEADER_ID, Members
from plaza.sim.recruitment_views import (
    OfferHintView,
    OfferView,
    OptionView,
    PoolView,
    RecruitmentView,
    RecruitView,
    RegionView,
)
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.streams import rng_factory
from tests.support import play

VIEWS = (
    AttrRangeView,
    MemberSummaryView,
    MemberDetailView,
    # PL-M1b
    RecruitView,
    PoolView,
    OfferView,
    RegionView,
    OptionView,
    RecruitmentView,
    OfferHintView,
)


def test_informant_risk_is_a_hidden_true_value(data: GameData) -> None:
    assert {"hidden", "potential_ability", "tags", "portability_bp"} <= hidden_names(Person)
    members = play(data, seed=1, turns=0).state.sub(Members)
    assert all("informant_risk" in p.hidden for p in members.people)


def test_the_views_are_registered_and_hold_no_hidden_field() -> None:
    hidden = hidden_names(Person)
    for cls in VIEWS:
        assert registered_views()[cls] is Person
        assert not {f.name for f in dataclasses.fields(cls)} & hidden


def test_a_view_repeating_a_hidden_field_is_refused() -> None:
    from simcore.kernel.hidden import view

    with pytest.raises(HiddenValueError):

        @view(source=Person)
        @dataclasses.dataclass(frozen=True)
        class Leaky:
            potential_ability: float


def test_views_show_revealed_ranges_only(data: GameData) -> None:
    state = play(data, seed=2, turns=6).state
    members = state.sub(Members)
    roster = roster_view(members, PLAYER_ORG_ID, state.turn, data)
    assert [m.id for m in roster] == [p.id for p in members.people]
    for member in roster:
        check_public(member)
        detail = detail_view(members, PLAYER_ORG_ID, member.id, state.turn, data)
        check_public(detail)
        person, reveal = members.person(member.id), members.reveal(PLAYER_ORG_ID, member.id)
        assert person is not None and reveal is not None
        for r in detail.skills + detail.personality:
            assert 1 <= r.lo <= r.hi <= 20
            assert (r.lo, r.hi) == revealed_range(person, reveal, r.key)
        keys = {r.key for r in detail.skills + detail.personality}
        assert not keys & set(data.people.hidden_keys)
        assert detail.potential and not any(c.isdigit() for c in detail.potential)
    leader = roster[0]
    assert leader.is_leader and leader.id == LEADER_ID
    assert leader.loyalty.lo == leader.loyalty.hi  # the leader is known exactly


@pytest.mark.parametrize("seed", [10, 18])
def test_the_roster_lists_only_members_an_action_may_name(seed: int, data: GameData) -> None:
    """PL-M19c: in March 2006 a deserter on these seeds is in their last month, on notice. The
    engine still counts them (`active_ids`); the People list does not, and every associate it
    does list can be promoted."""
    state = play(data, seed=seed, turns=2).state
    members = state.sub(Members)
    status = {e.person_id: e.status for e in members.employments if e.entity_id == PLAYER_ORG_ID}
    leaving = {pid for pid, s in status.items() if s == "notice"}
    assert leaving and leaving <= set(members.active_ids(PLAYER_ORG_ID))
    roster = roster_view(members, PLAYER_ORG_ID, state.turn, data)
    assert [m.id for m in roster] == sorted(pid for pid, s in status.items() if s == "active")
    rng = rng_factory(state.meta.master_seed)
    associates = [m.id for m in roster if m.rank == "associate"]
    assert associates
    for pid in associates:
        after = apply_action(state, Promote(pid), data, rng, 1, 0).state
        person = after.sub(Members).person(pid)
        assert person is not None and person.level != "associate"
    for pid in leaving:
        with pytest.raises(UnknownPersonError):
            apply_action(state, Promote(pid), data, rng, 1, 0)


def test_an_unknown_member_is_not_found(data: GameData) -> None:
    members = play(data, seed=2, turns=0).state.sub(Members)
    with pytest.raises(PersonNotFoundError):
        detail_view(members, PLAYER_ORG_ID, 999, 0, data)
    with pytest.raises(PersonNotFoundError):
        detail_view(members, PLAYER_ORG_ID + 1, LEADER_ID, 0, data)


def test_prompt_facts_take_views_never_people(data: GameData) -> None:
    state = play(data, seed=3, turns=0).state
    members = state.sub(Members)
    summary = roster_view(members, PLAYER_ORG_ID, 0, data)[1]
    text = member_facts(summary).render()
    person = members.person(summary.id)
    assert person is not None
    assert summary.role_label in text
    assert "informant" not in text
    assert repr(person.hidden["informant_risk"]) not in text
    with pytest.raises(HiddenValueError):
        PublicFacts().add("member", person)

"""What the organisation may show of its members (SC-0008; TST ADR-0007, ADR-0023).

A member's true values stay in `Person`. Everything the API returns or a prompt may read is a
registered view built here from the organisation's `RevealState`: attributes as the ranges it
has revealed, potential as a phrase, interests and work style once the profile is revealed,
and only revealed tags. Hidden traits (informant risk among them), potential ability and
portability have no field in any view (`view()` refuses one at declaration).
"""

from __future__ import annotations

from dataclasses import dataclass

from simcore.kernel.hidden import view
from simcore.people.formulas import potential_phrase
from simcore.people.models import PA_KEY, Person, RevealState
from simcore.people.reveal import revealed_range, shown_rating

from plaza.sim.data_models import GameData
from plaza.sim.errors import PersonNotFoundError
from plaza.sim.members import Members


@view(source=Person)
@dataclass(frozen=True, slots=True)
class AttrRangeView:
    """One attribute as the organisation sees it: an integer range on 1-20."""

    key: str
    label: str
    group: str
    lo: int
    hi: int


@view(source=Person)
@dataclass(frozen=True, slots=True)
class MemberSummaryView:
    id: int
    first_name: str
    last_name: str
    age: int
    role: str
    role_label: str
    rank: str
    rank_label: str
    is_leader: bool
    rating: float  # the mean midpoint of the role's primary skills as shown (1-20)
    loyalty: AttrRangeView
    ambition: AttrRangeView
    strain: int  # 0-100, rounded
    burnt_out: bool
    start_turn: int


@view(source=Person)
@dataclass(frozen=True, slots=True)
class MemberDetailView:
    summary: MemberSummaryView
    skills: tuple[AttrRangeView, ...]  # in skills.yaml order
    personality: tuple[AttrRangeView, ...]  # in personality.yaml order
    potential: str  # a phrase ("good", "decent to excellent"), never a number
    interests: tuple[str, ...]  # labels; empty until the profile is revealed
    work_style: str | None  # label; None until the profile is revealed
    revealed_tags: tuple[str, ...]  # revealed tags' labels only


def _range(person: Person, reveal: RevealState, key: str, label: str, group: str) -> AttrRangeView:
    lo, hi = revealed_range(person, reveal, key)
    return AttrRangeView(key=key, label=label, group=group, lo=lo, hi=hi)


def _personality(person: Person, reveal: RevealState, data: GameData) -> tuple[AttrRangeView, ...]:
    return tuple(
        _range(person, reveal, p.key, p.label, "personality") for p in data.personality.personality
    )


def _pick(ranges: tuple[AttrRangeView, ...], key: str) -> AttrRangeView:
    return next(r for r in ranges if r.key == key)


def _known(members: Members, observer_id: int, person_id: int) -> tuple[Person, RevealState]:
    person = members.person(person_id)
    reveal = members.reveal(observer_id, person_id)
    if person is None or reveal is None:
        raise PersonNotFoundError(f"no member {person_id} known to {observer_id}")
    return person, reveal


def summary_view(
    members: Members, observer_id: int, person_id: int, turn: int, data: GameData
) -> MemberSummaryView:
    person, reveal = _known(members, observer_id, person_id)
    roles = data.roles
    role = roles.role(person.role)
    rank = next(r for r in roles.ranks if r.key == person.level)
    personality = _personality(person, reveal, data)
    start = next(e.start_turn for e in members.employments if e.person_id == person.id)
    return MemberSummaryView(
        id=person.id,
        first_name=person.first_name,
        last_name=person.last_name,
        age=person.age(turn),
        role=role.key,
        role_label=role.label,
        rank=rank.key,
        rank_label=rank.label,
        is_leader=person.is_founder,
        rating=round(shown_rating(person, reveal, role.primary), 1),
        loyalty=_pick(personality, "loyalty"),
        ambition=_pick(personality, "ambition"),
        strain=round(person.strain),
        burnt_out=person.burnt_out,
        start_turn=start,
    )


def roster_view(
    members: Members, observer_id: int, turn: int, data: GameData
) -> tuple[MemberSummaryView, ...]:
    """Every member on the observer's books, in id order."""
    return tuple(
        summary_view(members, observer_id, pid, turn, data)
        for pid in members.active_ids(observer_id)
    )


def detail_view(
    members: Members, observer_id: int, person_id: int, turn: int, data: GameData
) -> MemberDetailView:
    person, reveal = _known(members, observer_id, person_id)
    skills = tuple(_range(person, reveal, s.key, s.label, s.group) for s in data.skills.skills)
    lo, hi = revealed_range(person, reveal, PA_KEY)
    profile = reveal.profile_revealed_turn is not None
    interest_labels = {i.key: i.label for i in data.interests.interests}
    style_labels = {w.key: w.label for w in data.personality.work_styles}
    tag_labels = {t.key: t.label for t in data.people.tags}
    return MemberDetailView(
        summary=summary_view(members, observer_id, person_id, turn, data),
        skills=skills,
        personality=_personality(person, reveal, data),
        potential=potential_phrase(lo, hi, data.balance.reveal.pa_phrase_bounds),
        interests=tuple(interest_labels[k] for k in person.interests) if profile else (),
        work_style=style_labels[person.work_style] if profile else None,
        revealed_tags=tuple(tag_labels.get(tag, tag) for tag, _turn in reveal.revealed_tags),
    )

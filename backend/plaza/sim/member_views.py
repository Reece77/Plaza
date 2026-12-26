"""What the organisation may show of its members (SC-0008; TST ADR-0007, ADR-0023).

A member's true values stay in `Person`. Everything the API returns or a prompt may read is a
registered view built here from the organisation's `RevealState`: attributes as the ranges it
has revealed, potential as a phrase, interests and work style once the profile is revealed,
and only revealed tags. From PL-M1b a member's pay (exactly: the organisation pays it), morale
as a band, region and sponsor are shown too. Hidden traits (informant risk among them),
potential ability and portability have no field in any view (`view()` refuses one at declaration).
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from simcore.kernel.calendar import MONTHS_PER_YEAR
from simcore.kernel.hidden import view
from simcore.people.formulas import potential_phrase
from simcore.people.models import PA_KEY, Person, RevealState, fam_key
from simcore.people.reveal import revealed_range, shown_rating

from plaza.sim.data_models import GameData
from plaza.sim.errors import PersonNotFoundError
from plaza.sim.members import Members
from plaza.sim.recruitment import Recruitment

NO_RECRUITMENT = Recruitment()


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
    # PL-M1b: pay (exact: the organisation pays it), morale as a band, region and sponsor
    pay_monthly_cents: int  # 0 for the leader
    morale_band: str | None  # very low, low, steady, high; None for the leader
    region: str  # a zone key
    region_label: str
    sponsor_id: int | None
    sponsor_name: str | None


@view(source=Person)
@dataclass(frozen=True, slots=True)
class MemberDetailView:
    summary: MemberSummaryView
    skills: tuple[AttrRangeView, ...]  # in skills.yaml order
    personality: tuple[AttrRangeView, ...]  # in personality.yaml order
    familiarity: tuple[AttrRangeView, ...]  # PL-M3a: each plaza, in id order (key: the plaza's)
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


def morale_band(morale: float | None, data: GameData) -> str | None:
    """Morale as the player sees it: a band, never the number."""
    if morale is None:
        return None
    low, steady, high = data.balance.morale.band_edges
    if morale >= high:
        return "high"
    if morale >= steady:
        return "steady"
    return "low" if morale >= low else "very low"


def zone_label(zone: str, data: GameData) -> str:
    return next((z.name for z in data.plazas.zones if z.id == zone), zone)


def full_name(person: Person) -> str:
    return f"{person.first_name} {person.last_name}".strip()


def summary_view(
    members: Members,
    observer_id: int,
    person_id: int,
    turn: int,
    data: GameData,
    recruitment: Recruitment = NO_RECRUITMENT,
) -> MemberSummaryView:
    person, reveal = _known(members, observer_id, person_id)
    employment = next(
        (e for e in members.employments if e.person_id == person.id and e.entity_id == observer_id),
        None,
    )
    if employment is None:
        raise PersonNotFoundError(f"person {person_id} is not a member of {observer_id}")
    roles = data.roles
    role = roles.role(person.role)
    rank = next(r for r in roles.ranks if r.key == person.level)
    personality = _personality(person, reveal, data)
    state = next((ps for ps in recruitment.person_states if ps.person_id == person.id), None)
    sponsor_id = next(
        (sp.sponsor_id for sp in recruitment.sponsors if sp.person_id == person.id), None
    )
    sponsor = None if sponsor_id is None else members.person(sponsor_id)
    zone = person.city or data.balance.regions.home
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
        start_turn=employment.start_turn,
        pay_monthly_cents=employment.salary_cents // MONTHS_PER_YEAR,
        morale_band=morale_band(None if state is None else state.morale, data),
        region=zone,
        region_label=zone_label(zone, data),
        sponsor_id=sponsor_id,
        sponsor_name=None if sponsor is None else full_name(sponsor),
    )


def roster_view(
    members: Members,
    observer_id: int,
    turn: int,
    data: GameData,
    recruitment: Recruitment = NO_RECRUITMENT,
) -> tuple[MemberSummaryView, ...]:
    """The observer's active members, in id order. PL-M19c: a member on notice (a deserter in
    their last month) is on the books until it ends, so `active_ids` counts them, but no action
    may name them, so they are not listed."""
    active = sorted(
        e.person_id
        for e in members.employments
        if e.entity_id == observer_id and e.status == "active"
    )
    return tuple(summary_view(members, observer_id, pid, turn, data, recruitment) for pid in active)


def detail_view(
    members: Members,
    observer_id: int,
    person_id: int,
    turn: int,
    data: GameData,
    recruitment: Recruitment = NO_RECRUITMENT,
) -> MemberDetailView:
    person, reveal = _known(members, observer_id, person_id)
    skills = tuple(_range(person, reveal, s.key, s.label, s.group) for s in data.skills.skills)
    lo, hi = revealed_range(person, reveal, PA_KEY)
    profile = reveal.profile_revealed_turn is not None
    interest_labels = {i.key: i.label for i in data.interests.interests}
    style_labels = {w.key: w.label for w in data.personality.work_styles}
    tag_labels = {t.key: t.label for t in data.people.tags}
    return MemberDetailView(
        summary=summary_view(members, observer_id, person_id, turn, data, recruitment),
        skills=skills,
        personality=_personality(person, reveal, data),
        familiarity=tuple(
            replace(_range(person, reveal, fam_key(p.key), p.name, "familiarity"), key=p.key)
            for p in data.plazas.plazas
        ),
        potential=potential_phrase(lo, hi, data.balance.reveal.pa_phrase_bounds),
        interests=tuple(interest_labels[k] for k in person.interests) if profile else (),
        work_style=style_labels[person.work_style] if profile else None,
        revealed_tags=tuple(tag_labels.get(tag, tag) for tag, _turn in reveal.revealed_tags),
    )

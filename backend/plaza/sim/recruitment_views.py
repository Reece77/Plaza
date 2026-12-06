"""What the organisation may show of recruitment (PL-M1b sub-task 13; SC-0008).

A recruit is a `Person` the organisation does not employ yet: it is shown only through
`RecruitView`, built from the organisation's `RevealState` (ranges, the potential phrase) and
the candidate record (the ask, shown exactly, as TST 7 does). Pools, offers, regions and the
pay policy are plain records with no hidden values. No view has a field for informant risk,
potential ability or any other hidden trait (`view()` refuses one at declaration).
"""

from __future__ import annotations

from dataclasses import dataclass

from simcore.hiring.rules import offer_preview
from simcore.kernel.calendar import MONTHS_PER_YEAR
from simcore.kernel.errors import UnknownCandidateError
from simcore.kernel.hidden import view
from simcore.people.formulas import potential_phrase
from simcore.people.models import PA_KEY, Person
from simcore.people.reveal import revealed_range, shown_rating
from simcore.state import CoreState

from plaza.sim.data_models import GameData
from plaza.sim.member_views import AttrRangeView, _personality, _range, full_name, zone_label
from plaza.sim.members import Members
from plaza.sim.recruitment import (
    PlazaRecruiting,
    Recruitment,
    holder_of,
    recruit_rank_mix,
)


@view(source=Person)
@dataclass(frozen=True, slots=True)
class RecruitView:
    id: int  # the person id
    first_name: str
    last_name: str
    age: int
    role: str
    role_label: str
    rank: str
    rank_label: str
    region: str
    region_label: str
    search_id: int
    channel: str
    sponsor_id: int
    sponsor_name: str
    ask_monthly_cents: int  # the pay they expect, shown exactly
    status: str  # open, hired, declined, expired
    expires_turn: int
    met: bool  # an offer needs a meeting first
    pending_offer_id: int | None
    rating: float
    skills: tuple[AttrRangeView, ...]
    personality: tuple[AttrRangeView, ...]
    potential: str


@view(source=Person)
@dataclass(frozen=True, slots=True)
class PoolView:
    """A search: one region's pool, worked by a sponsor through a channel."""

    id: int
    role: str
    role_label: str
    region: str
    region_label: str
    channel: str
    sponsor_id: int
    sponsor_name: str
    opened_turn: int
    status: str
    open_recruits: int


@view(source=Person)
@dataclass(frozen=True, slots=True)
class OfferView:
    id: int
    candidate_id: int
    candidate_name: str
    monthly_cents: int
    made_turn: int
    status: str
    resolved_turn: int | None


@view(source=Person)
@dataclass(frozen=True, slots=True)
class RegionView:
    zone: str
    label: str
    pay_index_bp: int
    is_home: bool


@view(source=Person)
@dataclass(frozen=True, slots=True)
class OptionView:
    key: str
    label: str
    role: str | None  # a channel's required sponsor role; None for roles and any channel


@view(source=Person)
@dataclass(frozen=True, slots=True)
class RecruitmentView:
    regions: tuple[RegionView, ...]
    roles: tuple[OptionView, ...]  # roles that can be recruited (the rest are promotions)
    member_roles: tuple[OptionView, ...]  # every role a member may be given (role: min rank)
    channels: tuple[OptionView, ...]
    policy_mode: str
    policy_pct_bp: int
    policy_min_bp: int
    policy_max_bp: int
    pools: tuple[PoolView, ...]  # newest first
    recruits: tuple[RecruitView, ...]  # open first, then by id
    offers: tuple[OfferView, ...]  # newest first


@view(source=Person)
@dataclass(frozen=True, slots=True)
class OfferHintView:
    hint: str  # likely, uncertain, unlikely
    floor_monthly_cents: int  # below this the recruit always declines
    ask_monthly_cents: int


def _name(members: Members, person_id: int) -> str:
    person = members.person(person_id)
    return "" if person is None else full_name(person)


def recruit_view(state: CoreState, person_id: int, data: GameData) -> RecruitView:
    members, rec = state.sub(Members), state.sub(Recruitment)
    candidate = next((c for c in rec.candidates if c.person_id == person_id), None)
    person = members.person(person_id)
    reveal = members.reveal(candidate.entity_id, person_id) if candidate is not None else None
    if candidate is None or person is None or reveal is None:
        raise UnknownCandidateError(f"no recruit {person_id}")
    search = next(s for s in rec.searches if s.id == candidate.search_id)
    role = data.roles.role(person.role)
    rank = next(r for r in data.roles.ranks if r.key == person.level)
    zone = person.city
    lo, hi = revealed_range(person, reveal, PA_KEY)
    pending = next(
        (o.id for o in rec.offers if o.candidate_id == person_id and o.status == "pending"), None
    )
    return RecruitView(
        id=person.id,
        first_name=person.first_name,
        last_name=person.last_name,
        age=person.age(state.turn),
        role=role.key,
        role_label=role.label,
        rank=rank.key,
        rank_label=rank.label,
        region=zone,
        region_label=zone_label(zone, data),
        search_id=search.id,
        channel=search.channel,
        sponsor_id=search.actor_id,
        sponsor_name=_name(members, search.actor_id),
        ask_monthly_cents=candidate.ask_cents // MONTHS_PER_YEAR,
        status=candidate.status,
        expires_turn=candidate.expires_turn,
        met=candidate.interviewed_turn is not None,
        pending_offer_id=pending,
        rating=round(shown_rating(person, reveal, role.primary), 1),
        skills=tuple(_range(person, reveal, s.key, s.label, s.group) for s in data.skills.skills),
        personality=_personality(person, reveal, data),
        potential=potential_phrase(lo, hi, data.balance.reveal.pa_phrase_bounds),
    )


def recruitment_view(state: CoreState, data: GameData) -> RecruitmentView:
    members, rec = state.sub(Members), state.sub(Recruitment)
    regions = data.balance.regions
    roles = tuple(
        OptionView(key=r.key, label=r.label, role=None)
        for r in data.roles.roles
        if recruit_rank_mix(data, r.key)
    )
    member_roles = tuple(
        OptionView(key=r.key, label=r.label, role=r.min_rank)
        for r in data.roles.roles
        if not r.leader_only
    )
    channels = tuple(
        OptionView(key=k, label=k.capitalize(), role=c.role)
        for k, c in data.balance.channels.items()
    )
    regions_out = tuple(
        RegionView(
            zone=r.zone,
            label=zone_label(r.zone, data),
            pay_index_bp=r.pay_index_bp,
            is_home=r.zone == regions.home,
        )
        for r in regions.zones
    )
    zone_of = {r.search_id: r.zone for r in rec.search_regions}
    pools = tuple(
        PoolView(
            id=s.id,
            role=s.role,
            role_label=data.roles.role(s.role).label,
            region=zone_of[s.id],
            region_label=zone_label(zone_of[s.id], data),
            channel=s.channel,
            sponsor_id=s.actor_id,
            sponsor_name=_name(members, s.actor_id),
            opened_turn=s.opened_turn,
            status=s.status,
            open_recruits=sum(
                1 for c in rec.candidates if c.search_id == s.id and c.status == "open"
            ),
        )
        for s in sorted(rec.searches, key=lambda s: -s.id)
    )
    shown = [c for c in rec.candidates if c.status == "open"]
    recruits = tuple(recruit_view(state, c.person_id, data) for c in shown)
    offers = tuple(
        OfferView(
            id=o.id,
            candidate_id=o.candidate_id,
            candidate_name=_name(members, o.candidate_id),
            monthly_cents=o.salary_cents // MONTHS_PER_YEAR,
            made_turn=o.made_turn,
            status=o.status,
            resolved_turn=o.resolved_turn,
        )
        for o in sorted(rec.offers, key=lambda o: -o.id)
    )
    lo, hi = data.balance.pay.policy_limits_bp
    return RecruitmentView(
        regions=regions_out,
        roles=roles,
        member_roles=member_roles,
        channels=channels,
        policy_mode=rec.pay_policy.mode,
        policy_pct_bp=rec.pay_policy.pct_bp,
        policy_min_bp=lo,
        policy_max_bp=hi,
        pools=pools,
        recruits=recruits,
        offers=offers,
    )


def offer_hint(
    state: CoreState, candidate_id: int, monthly_cents: int, data: GameData
) -> OfferHintView:
    """sim-core's offer preview, from what the organisation knows: nothing is drawn or saved.
    The pitch is the sponsor's while they are a member, else the leader's."""
    h = holder_of(state)
    candidate = h.candidate(candidate_id)
    if candidate is None or candidate.status != "open":
        raise UnknownCandidateError(f"no open recruit {candidate_id}")
    search = h.search(candidate.search_id)
    from plaza.sim.structure import player_person

    sponsor = search is not None and h.is_member(search.actor_id)
    actor = search.actor_id if search is not None and sponsor else player_person(state)
    preview = offer_preview(
        h, PlazaRecruiting(data), candidate, monthly_cents * MONTHS_PER_YEAR, actor
    )
    return OfferHintView(
        hint=preview.hint,
        floor_monthly_cents=-(-preview.floor_cents // MONTHS_PER_YEAR),
        ask_monthly_cents=preview.ask_cents // MONTHS_PER_YEAR,
    )

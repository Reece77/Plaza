"""The organisation's members (PL-M1a; spec 5.1-5.3, 2.1): sim-core's people with Plaza's
roles, ranks and attributes as data.

Each member is a `simcore.people` `Person`: `role` is a Plaza role and `level` its rank
(roles.yaml). Informant risk is a hidden trait in `Person.hidden`, a sim-core hidden field
(SC-0008): it is drawn and kept here and never leaves the engine (questions 10: it is
revealed only by an event, from PL-M5). What the organisation knows of each member is a
`RevealState` with the organisation as observer.

Draws (TST ADR-0013; ADR PL-0009), at one call site each:

- the leader: stream `founder`, key `(0,)`, through sim-core's generator;
- the starting crew: stream `people_gen`, key `(0, n)` (search 0, the n-th crew slot);
- each crew member's starting strain: Plaza's row 37 `strain`, key `(person_id,)`;
- reveal offsets: stream `reveal`, key `(observer, person)`, inside sim-core;
- monthly growth: stream `growth`, key `(person_id,)`, inside sim-core.

A member's `city` is their region (PL-M1b, `plaza.sim.recruitment`): the leader and the crew
start in the home region.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Final

from simcore.kernel.calendar import MONTHS_PER_YEAR
from simcore.kernel.fastcopy import replace
from simcore.kernel.rng import RngFactory
from simcore.kernel.scale import clamp_ability
from simcore.people.generator import generate_person, people_gen_stream
from simcore.people.models import Employment, Person, RevealState, WorkMonth, current_ability
from simcore.people.phase import people_month
from simcore.people.reveal import new_reveal_state
from simcore.people.strain import initial_strain, monthly_capacity_tenths
from simcore.state import CoreState

from plaza.sim.data_models import GameData
from plaza.sim.errors import InvalidLeaderAgeError
from plaza.sim.streams import STRAIN_STREAM

LEADER_ROLE: Final = "leader"
LEADER_RANK: Final = "leader"
LEADER_ID: Final = 1  # the leader is the organisation's first person
BP: Final = 10_000  # tunable-exempt: basis points in one
STARTING_CREW: Final = 0  # people_gen search id of the starting crew (sim-core: search 0)


@dataclass(frozen=True, slots=True)
class Members:
    """The members sub-state: sim-core's people tuples, each sorted by id (person, employment
    and (observer, person))."""

    people: tuple[Person, ...] = ()
    employments: tuple[Employment, ...] = ()
    reveals: tuple[RevealState, ...] = ()

    def person(self, person_id: int) -> Person | None:
        return next((p for p in self.people if p.id == person_id), None)

    def reveal(self, observer_id: int, person_id: int) -> RevealState | None:
        return next(
            (r for r in self.reveals if r.observer_id == observer_id and r.person_id == person_id),
            None,
        )

    def active_ids(self, entity_id: int) -> tuple[int, ...]:
        return tuple(
            sorted(
                e.person_id
                for e in self.employments
                if e.entity_id == entity_id and e.counts_as_staff
            )
        )


@dataclass(frozen=True, slots=True)
class _Holder:
    """sim-core's `PeopleHolder` over the members sub-state for one month."""

    turn: int
    people: tuple[Person, ...]
    employments: tuple[Employment, ...]
    reveals: tuple[RevealState, ...]


def _split_name(full: str) -> tuple[str, str]:
    parts = full.strip().rsplit(" ", 1)
    return (parts[0], parts[1]) if len(parts) == 2 else (parts[0], "")


def build_leader(
    *,
    rng: RngFactory,
    turn: int,
    data: GameData,
    leader_name: str,
    background: str,
    age: int,
) -> Person:
    """The leader (spec 2.1; Reece's decision 4): drawn on `founder` as the leader's role and
    rank, then given the player's name and age (over the drawn ones, so no draw moves) and the
    background's skill bonus (clamped to 1-20). Potential is at least the new ability."""
    members = data.balance.members
    lo, hi = members.leader_age_range
    if not lo <= age <= hi:
        raise InvalidLeaderAgeError(f"the leader's age must be {lo}-{hi}, not {age}")
    people = data.people
    drawn = generate_person(
        rng.stream(turn, "founder", 0),
        people,
        data.balance,
        turn,
        people.role(LEADER_ROLE),
        LEADER_RANK,
        person_id=LEADER_ID,
        city=data.balance.regions.home,
        name_pool=members.name_pool,
        home_area=data.balance.territory.start_plaza,  # PL-M3a: the start plaza
    )
    birth_month = (turn - drawn.birth_turn) % MONTHS_PER_YEAR
    bonus = members.background_bonus.get(background, {})
    skills = drawn.skills.updated({k: drawn.skills[k] + v for k, v in bonus.items()})
    with_skills = replace(drawn, skills=skills)
    ability = current_ability(with_skills, people)
    first, last = _split_name(leader_name)
    return replace(
        with_skills,
        first_name=first,
        last_name=last,
        birth_turn=turn - MONTHS_PER_YEAR * age - birth_month,
        potential_ability=clamp_ability(max(drawn.potential_ability, ability)),
        strain=data.balance.strain.founder_start,
        is_founder=True,
        founding_member=True,
        background=background,
    )


def build_crew(*, rng: RngFactory, turn: int, data: GameData, first_id: int) -> tuple[Person, ...]:
    """The breakaway crew (spec 2.1): `members.start_crew` in order, ids from `first_id`."""
    people = data.people
    crew = []
    for n, slot in enumerate(data.balance.members.start_crew):
        person_id = first_id + n
        person = generate_person(
            people_gen_stream(rng, turn, STARTING_CREW, n),
            people,
            data.balance,
            turn,
            people.role(slot.role),
            slot.rank,
            person_id=person_id,
            city=data.balance.regions.home,
            name_pool=data.balance.members.name_pool,
            home_area=data.balance.territory.start_plaza,  # PL-M3a: the start plaza
        )
        strain = initial_strain(rng, turn, person_id, data.balance, STRAIN_STREAM)
        crew.append(replace(person, strain=strain))
    return tuple(crew)


def starting_members(
    *,
    rng: RngFactory,
    turn: int,
    data: GameData,
    entity_id: int,
    leader_name: str,
    background: str,
    leader_age: int,
) -> Members:
    """Turn 0's members: the leader (known exactly) and the crew (at the initial ranges)."""
    leader = build_leader(
        rng=rng, turn=turn, data=data, leader_name=leader_name, background=background,
        age=leader_age,
    )  # fmt: skip
    crew = build_crew(rng=rng, turn=turn, data=data, first_id=LEADER_ID + 1)
    people = (leader, *crew)
    employments = tuple(
        Employment(id=p.id, person_id=p.id, entity_id=entity_id, start_turn=turn) for p in people
    )
    reveals = tuple(
        new_reveal_state(
            observer_id=entity_id,
            person=p,
            turn=turn,
            rng=rng,
            data=data.people,
            balance=data.balance,
            knows_exactly=p.is_founder,
        )
        for p in people
    )
    return Members(people=people, employments=employments, reveals=reveals)


def work_month(
    person: Person, data: GameData, overhead_bp: int = 0, area: str | None = None
) -> WorkMonth:
    """A member's standard month (PL-M1a brief, sub-task 5): the month's capacity (the rank's
    yearly hours over twelve, less in burnout, as sim-core reckons it) times the role's work
    share, of which `members.substantive_share` is substantive work in the role (the learning
    term, spec 5.3). From PL-M3a the hours fall in the plaza the member works (`area`, a plaza
    key), where their familiarity grows; with no area they fall outside any.

    From PL-M2 a member's coordination overhead (`overhead_bp` of those hours; ADR PL-0013)
    is added to the month's hours (strain) and taken from its substantive hours (learning)."""
    members = data.balance.members
    capacity = monthly_capacity_tenths(person, data.balance)
    total = round(capacity * members.work_share.of(person.role))
    extra = total * overhead_bp // BP
    substantive = max(0, round(total * members.substantive_share) - extra)
    if area is None:
        return WorkMonth(
            person_id=person.id, other_tenths=total + extra, substantive_tenths=substantive
        )
    return WorkMonth(
        person_id=person.id, area_tenths=((area, total + extra),), substantive_tenths=substantive
    )


def members_month(
    state: CoreState,
    rng: RngFactory,
    data: GameData,
    mentoring: Mapping[int, float] | None = None,
    overhead: Mapping[int, int] | None = None,
) -> CoreState:
    """The people phase's body: growth with learning, strain and the reveal (sim-core's
    `people_month`), on every member on the organisation's books, in id order. The strain
    factor is 1.0 until heat scales it (PL-M5). From PL-M2 each member's supervisor sets
    their growth multiplier (`mentoring`, TST 13.5) and coordination adds to their month
    (`overhead`, basis points)."""
    members = state.sub(Members)
    if not members.people:
        return state
    holder = _Holder(
        turn=state.turn,
        people=members.people,
        employments=members.employments,
        reveals=members.reveals,
    )
    extra = overhead or {}
    work = {p.id: work_month(p, data, extra.get(p.id, 0)) for p in members.people}
    out = people_month(holder, state.meta.start_ym, rng, data.people, data.balance, work, mentoring)
    return state.with_sub(Members(out.people, out.employments, out.reveals))

"""The members mapper (PL-M1a, schema v2): sim-core's people tuples <-> Plaza's tables.

The members are current state. `write_members` replaces every row: it writes a new save and
is the reference that PL-M3a.1's turns (which write only changed rows, `plaza.db.rows`) are
compared with.
Order is kept explicitly (attribute and reveal-record positions) because an attribute set's
order is the order of draws. A state read back encodes exactly as the one written (SC-0003's
mapper contract; tests/integration/test_saves.py).
"""

from __future__ import annotations

import json
from collections import defaultdict
from typing import Final

from simcore.people.models import (
    AttrSet,
    Employment,
    Familiarity,
    HiddenTraits,
    Person,
    Personality,
    RevealRecord,
    RevealState,
    Skills,
)
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from plaza.db.models import (
    EmploymentRow,
    PersonAttributeRow,
    PersonRow,
    RevealRecordRow,
    RevealStateRow,
)
from plaza.sim.members import Members

ATTR_SETS: Final = (  # (kind, Person field)
    ("skill", "skills"),
    ("personality", "personality"),
    ("hidden", "hidden"),
    ("familiarity", "familiarity"),
    ("familiarity_peak", "familiarity_peak"),
)


def write_members(session: Session, members: Members) -> None:
    """Replace every member row with `members`."""
    for table in (RevealRecordRow, RevealStateRow, EmploymentRow, PersonAttributeRow, PersonRow):
        session.execute(delete(table))
    session.add_all(_person_row(p) for p in members.people)
    session.flush()
    session.add_all(
        PersonAttributeRow(person_id=p.id, kind=kind, key=key, position=n, value=value)
        for p in members.people
        for kind, field in ATTR_SETS
        for n, (key, value) in enumerate(getattr(p, field).items)
    )
    session.add_all(
        EmploymentRow(
            id=e.id,
            person_id=e.person_id,
            entity_id=e.entity_id,
            start_turn=e.start_turn,
            end_turn=e.end_turn,
            status=e.status,
            end_reason=e.end_reason,
            salary_cents=e.salary_cents,
        )
        for e in members.employments
    )
    for rv in members.reveals:
        session.add(
            RevealStateRow(
                observer_id=rv.observer_id,
                person_id=rv.person_id,
                profile_revealed_turn=rv.profile_revealed_turn,
                revealed_tags_json=json.dumps([list(t) for t in rv.revealed_tags]),
            )
        )
        session.add_all(
            RevealRecordRow(
                observer_id=rv.observer_id,
                person_id=rv.person_id,
                key=key,
                position=n,
                hw=rec.hw,
                offset=rec.offset,
                last_updated_turn=rec.last_updated_turn,
            )
            for n, (key, rec) in enumerate(rv.attributes)
        )
    session.flush()


def _person_row(p: Person) -> PersonRow:
    return PersonRow(
        id=p.id,
        first_name=p.first_name,
        last_name=p.last_name,
        birth_turn=p.birth_turn,
        role=p.role,
        level=p.level,
        potential_ability=p.potential_ability,
        interests_json=json.dumps(list(p.interests)),
        work_style=p.work_style,
        tags_json=json.dumps(list(p.tags)),
        tier=p.tier,
        admissions_json=json.dumps(list(p.admissions)),
        city=p.city,
        strain=p.strain,
        burnout_since=p.burnout_since,
        last_burnout_turn=p.last_burnout_turn,
        book_cents=p.book_cents,
        portability_bp=p.portability_bp,
        is_founder=p.is_founder,
        founding_member=p.founding_member,
        background=p.background,
        real=p.real,
    )


def _attr_set[A: AttrSet](cls: type[A], rows: list[PersonAttributeRow]) -> A:
    ordered = sorted(rows, key=lambda r: r.position)
    return cls(tuple((r.key, float(r.value)) for r in ordered))


def load_members(session: Session) -> Members:
    attrs: dict[tuple[int, str], list[PersonAttributeRow]] = defaultdict(list)
    for a in session.scalars(select(PersonAttributeRow)):
        attrs[(a.person_id, a.kind)].append(a)
    people = []
    for row in session.scalars(select(PersonRow).order_by(PersonRow.id)):

        def rows(kind: str, pid: int = row.id) -> list[PersonAttributeRow]:
            return attrs.get((pid, kind), [])

        people.append(
            Person(
                id=row.id,
                first_name=row.first_name,
                last_name=row.last_name,
                birth_turn=row.birth_turn,
                role=row.role,
                level=row.level,
                skills=_attr_set(Skills, rows("skill")),
                personality=_attr_set(Personality, rows("personality")),
                hidden=_attr_set(HiddenTraits, rows("hidden")),
                potential_ability=float(row.potential_ability),
                familiarity=_attr_set(Familiarity, rows("familiarity")),
                familiarity_peak=_attr_set(Familiarity, rows("familiarity_peak")),
                interests=tuple(json.loads(row.interests_json)),
                work_style=row.work_style,
                tags=tuple(json.loads(row.tags_json)),
                tier=row.tier,
                admissions=tuple(json.loads(row.admissions_json)),
                city=row.city,
                strain=float(row.strain),
                burnout_since=row.burnout_since,
                last_burnout_turn=row.last_burnout_turn,
                book_cents=row.book_cents,
                portability_bp=row.portability_bp,
                is_founder=row.is_founder,
                founding_member=row.founding_member,
                background=row.background,
                real=row.real,
            )
        )
    employments = tuple(
        Employment(
            id=e.id,
            person_id=e.person_id,
            entity_id=e.entity_id,
            start_turn=e.start_turn,
            end_turn=e.end_turn,
            status=e.status,  # type: ignore[arg-type]
            end_reason=e.end_reason,
            salary_cents=e.salary_cents,
        )
        for e in session.scalars(select(EmploymentRow).order_by(EmploymentRow.id))
    )
    records: dict[tuple[int, int], list[RevealRecordRow]] = defaultdict(list)
    for r in session.scalars(select(RevealRecordRow)):
        records[(r.observer_id, r.person_id)].append(r)
    reveals = tuple(
        RevealState(
            observer_id=s.observer_id,
            person_id=s.person_id,
            attributes=tuple(
                (
                    r.key,
                    RevealRecord(
                        hw=float(r.hw),
                        offset=float(r.offset),
                        last_updated_turn=r.last_updated_turn,
                    ),
                )
                for r in sorted(records[(s.observer_id, s.person_id)], key=lambda r: r.position)
            ),
            profile_revealed_turn=s.profile_revealed_turn,
            revealed_tags=tuple((str(t), int(n)) for t, n in json.loads(s.revealed_tags_json)),
        )
        for s in session.scalars(
            select(RevealStateRow).order_by(RevealStateRow.observer_id, RevealStateRow.person_id)
        )
    )
    return Members(people=tuple(people), employments=employments, reveals=reveals)

"""The `family` sub-state (PL-M18; ADR PL-0021). Ported as PATTERN from Partner Track
`backend/ptk/sim/family/models.py` at `0bf57f6` (`Family`, `FamilyMember`), cut to adults.

A child is an engine record (birth month and index) until `family.adult_age`: no name, no
person, nothing any view shows (PL-M18 content rule 3). In the month they come of age they
are generated as a person outside the organisation (`heir`, with its own reveal record and a
negative id that collides with no member's) and shown as an adult heir. Brought into the
organisation they become a member with a member id. The heir's potential and hidden traits are
sim-core hidden fields on that person (SC-0008)."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Final, Literal

from simcore.people.models import Person, RevealState

NEVER: Final = -1  # tunable-exempt: a turn that has not happened

type Relation = Literal["partner", "child", "former_partner", "late_partner"]


@dataclass(frozen=True, slots=True)
class Relative:
    """One member of the leader's family. `parent_id` is the head (a person id) they were born
    to; `person_id` is their member id once an adult heir joins the organisation."""

    index: int
    relation: Relation
    birth_turn: int
    parent_id: int = 0
    first_name: str = ""
    last_name: str = ""
    since_turn: int = NEVER  # a partner: since when
    came_of_age_turn: int = NEVER
    heir: Person | None = None  # the generated adult, before they join
    reveal: RevealState | None = None  # what the organisation knows of them, before they join
    person_id: int = 0
    joined_turn: int = NEVER
    own_way_turn: int = NEVER
    left_turn: int = NEVER  # a partner who left

    @property
    def adult(self) -> bool:
        return self.came_of_age_turn != NEVER

    @property
    def shown(self) -> bool:
        """Whether any view may show this relative: never a minor (content rule 3)."""
        return self.relation != "child" or self.adult

    @property
    def placeholder_id(self) -> int:
        """The negative id an heir carries before joining (collides with no member's)."""
        return -(self.index + 1)


@dataclass(frozen=True, slots=True)
class Family:
    """The family of the player's leader: its setting at New game, its head (the leader whose
    family it is), the bond, and its relatives by index. `ended_turn` is set when the head's
    term ends and no heir succeeds: the family leaves play (PT-M17 decision 9)."""

    setting: str = "none"
    head_id: int = 0
    relationship: float = 0.0
    low_months: int = 0
    relatives: tuple[Relative, ...] = ()
    next_index: int = 0
    pressure_months: int = 0  # months rivals have pressed the family
    traced_turn: int = NEVER  # the last month the agency traced family accounts
    ended_turn: int = NEVER

    @property
    def active(self) -> bool:
        return self.setting != "none" and self.ended_turn == NEVER

    def partner(self) -> Relative | None:
        return next((r for r in self.relatives if r.relation == "partner"), None)

    def relative(self, index: int) -> Relative | None:
        return next((r for r in self.relatives if r.index == index), None)

    def by_person(self, person_id: int) -> Relative | None:
        return next((r for r in self.relatives if r.person_id == person_id and person_id), None)

    def children(self) -> tuple[Relative, ...]:
        return tuple(r for r in self.relatives if r.relation == "child")

    def adult_heirs(self) -> tuple[Relative, ...]:
        return tuple(
            r
            for r in self.children()
            if r.adult and r.own_way_turn == NEVER and r.left_turn == NEVER
        )

    def put(self, relative: Relative) -> Family:
        rest = [r for r in self.relatives if r.index != relative.index]
        return replace(self, relatives=tuple(sorted([*rest, relative], key=lambda r: r.index)))

    def add(self, relative: Relative) -> Family:
        made = replace(relative, index=self.next_index)
        return replace(self.put(made), next_index=self.next_index + 1)

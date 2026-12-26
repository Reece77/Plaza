"""The `sitdowns` sub-state (PL-M15; ADR PL-0023): the open sit-down, the terms that run, the
waits, past results and the months a truce was proposed in.

Hidden (SC-0008): the counterpart's bar, patience and chances, and sim-core's own draws inside
the conversation. Everything else is what the player did and was told.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Final, Literal

from simcore.kernel.hidden import hidden_field
from simcore.talks.models import Talk

NEVER: Final = -999  # tunable-exempt: before any turn
NO_STEP: Final = -1  # tunable-exempt: no step asked for or agreed

TRUCE: Final = "truce"
SUPPLIER: Final = "supplier"
PRODUCER: Final = "producer"
TOLL: Final = "toll"
COUNCIL: Final = "council"
# What a sit-down is about, in the order of its code in row 61's key (append-only).
ABOUT: Final = (TRUCE, SUPPLIER, PRODUCER, TOLL, COUNCIL)

AGREED: Final = "agreed"
CLOSED: Final = "closed"
WALKED: Final = "walked"

type AnswerWord = Literal["none", "agreed", "short", "far"]
type EndWord = Literal["agreed", "closed", "walked"]


@dataclass(frozen=True, slots=True)
class Round:
    """One round as played: its topic, the moves, the step asked for (or none) and the answer."""

    topic: str
    moves: tuple[str, ...]
    ask: int = NO_STEP
    answer: AnswerWord = "none"


@dataclass(frozen=True, slots=True)
class Sitdown:
    """An open sit-down. `subject_id` is a rival, supplier, producer or motion; `member_id` the
    council member of a motion's."""

    id: int
    about: str
    subject_id: int
    member_id: int
    name: str
    opened_turn: int
    talk: Talk = hidden_field()  # noqa: RUF009 - a field specifier
    bar_bp: int = hidden_field()
    patience: int = hidden_field()
    chances_bp: tuple[int, ...] = hidden_field()
    rounds: tuple[Round, ...] = ()
    cited: tuple[int, ...] = ()  # facts already named, by index
    agreed: int = NO_STEP


@dataclass(frozen=True, slots=True)
class Term:
    """An agreement that runs, from `from_turn` to `until_turn` inclusive. `value` is the step's:
    a price or toll cut in basis points, or a council member's support in hundredths."""

    about: str
    subject_id: int
    member_id: int
    step: int
    value: int
    from_turn: int
    until_turn: int

    def runs(self, turn: int) -> bool:
        return self.from_turn <= turn <= self.until_turn

    def left_bp(self) -> int:
        """What a price or toll cut leaves to pay, in basis points."""
        return 10_000 - self.value  # tunable-exempt: basis points in one


@dataclass(frozen=True, slots=True)
class Wait:
    """A counterpart (`who`: rival, supplier, producer or member) that will not sit down again
    before `until_turn`."""

    who: str
    target_id: int
    until_turn: int


@dataclass(frozen=True, slots=True)
class Result:
    """A sit-down that ended: how, on which step, and in how many rounds."""

    id: int
    about: str
    subject_id: int
    member_id: int
    name: str
    turn: int
    rounds: int
    end: EndWord
    step: int = NO_STEP
    value: int = 0


@dataclass(frozen=True, slots=True)
class Sitdowns:
    current: Sitdown | None = None
    terms: tuple[Term, ...] = ()  # sorted by (about, subject, member)
    waits: tuple[Wait, ...] = ()  # sorted by (who, target)
    results: tuple[Result, ...] = ()  # oldest first, the last `results_kept`
    next_id: int = 1
    proposed_turn: int = NEVER  # the last month a truce was proposed by word (question 1)
    proposed_wars: tuple[int, ...] = ()  # and the wars it was proposed in that month

    def term(self, about: str, subject_id: int, turn: int, member_id: int = 0) -> Term | None:
        key = (about, subject_id, member_id)
        return next(
            (t for t in self.terms if (t.about, t.subject_id, t.member_id) == key and t.runs(turn)),
            None,
        )

    def put_term(self, term: Term) -> Sitdowns:
        """A new agreement replaces the one that ran on the same subject."""
        key = (term.about, term.subject_id, term.member_id)
        rest = [t for t in self.terms if (t.about, t.subject_id, t.member_id) != key]
        rest.append(term)
        order = tuple(sorted(rest, key=lambda t: (t.about, t.subject_id, t.member_id)))
        return replace(self, terms=order)

    def drop_term(self, about: str, subject_id: int) -> Sitdowns:
        kept = tuple(t for t in self.terms if (t.about, t.subject_id) != (about, subject_id))
        return self if len(kept) == len(self.terms) else replace(self, terms=kept)

    def wait(self, who: str, target_id: int) -> int:
        """The first month the counterpart will sit down again (`NEVER` if it would now)."""
        return next(
            (w.until_turn for w in self.waits if (w.who, w.target_id) == (who, target_id)), NEVER
        )

    def put_wait(self, wait: Wait) -> Sitdowns:
        rest = [w for w in self.waits if (w.who, w.target_id) != (wait.who, wait.target_id)]
        rest.append(wait)
        return replace(self, waits=tuple(sorted(rest, key=lambda w: (w.who, w.target_id))))

    def proposed_in(self, war_id: int, turn: int) -> bool:
        """Whether a truce was already proposed by word in the war this month."""
        return self.proposed_turn == turn and war_id in self.proposed_wars

    def held_on(self, motion_id: int, member_id: int) -> bool:
        """Whether the leader sat, or is sitting, with the member over the motion."""
        s = self.current
        if s is not None and (s.about, s.subject_id, s.member_id) == (
            COUNCIL,
            motion_id,
            member_id,
        ):
            return True
        return any(
            (r.about, r.subject_id, r.member_id) == (COUNCIL, motion_id, member_id)
            for r in self.results
        )

    def opened_in(self, turn: int) -> int:
        """Sit-downs held in the month, a council member's aside (the heat phase counts those
        from the council's own count)."""
        ended = sum(1 for r in self.results if r.turn == turn and r.about != COUNCIL)
        s = self.current
        return ended + (s is not None and s.opened_turn == turn and s.about != COUNCIL)

"""The legitimacy sub-state (PL-M19; ADR PL-0018): the lawful group's businesses with their
clean clocks and levels, the exit's review and past attempts, and the yearly marks the
traceable share is read from. Rules live in `plaza.sim.legitimacy.rules`, `month` and
`actions`; this module only holds the records, so `plaza.sim.state` can register it.

`trace_chance_bp` is a hidden value (SC-0008): views show a band and its terms only.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Final, Literal

from simcore.kernel.hidden import hidden_field

NEVER: Final = -1  # tunable-exempt: a turn field that has not happened

type Outcome = Literal["complete", "failed", "withdrawn"]
type ResetCause = Literal["", "audit", "case", "frozen", "trace"]


@dataclass(frozen=True, slots=True)
class BuiltLevel:
    """A level above the first: what it cost (less anything seized) and the turn from which
    it earns; in building while `turn < done_turn`."""

    done_turn: int
    cost_cents: int


@dataclass(frozen=True, slots=True)
class Business:
    """A front in the group. Its price stays in the front's book value (`C1100_fronts`); its
    levels are held in `C1200_legitimate_assets`."""

    front_id: int
    joined_turn: int
    clean_months: int = 0
    levels: tuple[BuiltLevel, ...] = ()
    reset_turn: int = NEVER  # the last month the clock went back to 0
    reset_cause: ResetCause = ""

    def level(self, turn: int) -> int:
        return 1 + sum(1 for lv in self.levels if lv.done_turn <= turn)

    def building(self, turn: int) -> BuiltLevel | None:
        return next((lv for lv in self.levels if lv.done_turn > turn), None)

    @property
    def built_cents(self) -> int:
        return sum(lv.cost_cents for lv in self.levels)


@dataclass(frozen=True, slots=True)
class Attempt:
    """One declared exit: when it began and ended, how, and the conditions that broke."""

    started_turn: int
    ended_turn: int
    outcome: Outcome
    causes: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Mark:
    """A December's running totals in the clean book: received from the dirty book, and the
    fronts' lawful income less costs."""

    turn: int
    laundered_cents: int
    lawful_cents: int


@dataclass(frozen=True, slots=True)
class Legitimacy:
    founded_turn: int = NEVER
    businesses: tuple[Business, ...] = ()  # sorted by front id
    review_turn: int = NEVER  # the review's first month; NEVER with none running
    review_leader: int = 0  # who declared it
    wait_until: int = NEVER  # no declaration before this turn
    attempts: tuple[Attempt, ...] = ()
    marks: tuple[Mark, ...] = ()  # oldest first
    nearness_bp: int = 0
    traceable_bp: int = 0
    trace_turn: int = NEVER  # the last trace that landed
    trace_front: int = 0
    trace_cents: int = 0
    exit_turn: int = NEVER
    trace_chance_bp: int = hidden_field(default=0)

    @property
    def founded(self) -> bool:
        return self.founded_turn != NEVER

    @property
    def in_review(self) -> bool:
        return self.review_turn != NEVER

    def business(self, front_id: int) -> Business | None:
        return next((b for b in self.businesses if b.front_id == front_id), None)

    def put(self, business: Business) -> Legitimacy:
        rest = [b for b in self.businesses if b.front_id != business.front_id]
        rest.append(business)
        return replace(self, businesses=tuple(sorted(rest, key=lambda b: b.front_id)))

    def drop(self, front_id: int) -> Legitimacy:
        return replace(self, businesses=tuple(b for b in self.businesses if b.front_id != front_id))

    def end_review(
        self, turn: int, outcome: Outcome, causes: tuple[str, ...] = (), wait_until: int = NEVER
    ) -> Legitimacy:
        done = Attempt(self.review_turn, turn, outcome, causes)
        return replace(
            self,
            review_turn=NEVER,
            review_leader=0,
            wait_until=wait_until,
            attempts=(*self.attempts, done),
        )

"""The `leader` sub-state (PL-M18; ADR PL-0021): one `LeaderLife` per person the player has
played, the generations for dynasty mode, and the campaign's length. Ported as PATTERN from
Partner Track `backend/ptk/sim/founder/models.py` at `0bf57f6` (`FounderLife`) and Tech Startup
Tycoon `backend/tst/sim/dynasty/models.py` (`Generation`).

Nothing here is hidden: the persona, stress causes, energy, lifestyle and protection are the
player's own and shown (TST formulas.md 32.8). The chances of death are computed each month
from shown values and the leader's age and are never stored (SC-0008)."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Final, Literal

NEVER: Final = -1  # tunable-exempt: a turn that has not happened
STANDARD: Final = "standard"
DYNASTY: Final = "dynasty"

type Length = Literal["standard", "dynasty"]
# How a leader's term ended (ADR PL-0007 section 5; PL-M18 sub-task 12).
type Ending = Literal["", "death", "capture", "deposed", "campaign_end"]


@dataclass(frozen=True, slots=True)
class Cause:
    """Points a persona source added to a trait in one month (TST formulas.md 32.4)."""

    turn: int
    trait: str
    source: str
    points: float


@dataclass(frozen=True, slots=True)
class StressPart:
    """One of the last month's stress sources or reliefs, for Explain (points; minus a relief)."""

    key: str
    points: float


@dataclass(frozen=True, slots=True)
class LeaderLife:
    """One leader's life while the player plays them, kept after their term for the History."""

    person_id: int
    since_turn: int
    feared: float = 0.0
    respected: float = 0.0
    reckless: float = 0.0
    discreet: float = 0.0
    lean: str = ""
    causes: tuple[Cause, ...] = ()  # the latest, newest last
    year: int = NEVER  # the calendar year the source totals count in
    year_points: tuple[tuple[str, float], ...] = ()  # (source, points this year), sorted
    energy_left: int = 0
    family_time: int = 0  # energy points a month given to the family (0 without a partner)
    lifestyle: str = "comfortable"
    protection: str = "none"
    stress_parts: tuple[StressPart, ...] = ()  # last month's
    stress_before: float = 0.0  # the leader's strain before last month's leader phase
    stress_after: float = 0.0
    burnout_seen: int = NEVER  # the burnout (its start turn) the player has been told of
    burnout_answered: bool = False
    rest_turn: int = NEVER  # the month the leader rested
    warning_months: int = 0  # months in a row the leader has been warned
    answered_turn: int = NEVER  # the month the player last answered a warning
    ground_until: int = NEVER  # the leader is gone to ground until this turn (exclusive)
    until_turn: int = NEVER
    ended: Ending = ""

    def trait(self, key: str) -> float:
        return float(getattr(self, key))

    def with_trait(self, key: str, value: float) -> LeaderLife:
        if key == "feared":
            return replace(self, feared=value)
        if key == "respected":
            return replace(self, respected=value)
        if key == "reckless":
            return replace(self, reckless=value)
        if key == "discreet":
            return replace(self, discreet=value)
        raise KeyError(key)

    def year_total(self, source: str) -> float:
        return next((p for s, p in self.year_points if s == source), 0.0)

    @property
    def active(self) -> bool:
        return self.until_turn == NEVER


@dataclass(frozen=True, slots=True)
class Generation:
    """One leader's term (TST formulas.md 45.7's generations): who, from and to, and how it
    ended; `heir` marks a successor who was the late leader's heir."""

    person_id: int
    from_turn: int
    to_turn: int = NEVER
    how: Ending = ""
    heir: bool = False


@dataclass(frozen=True, slots=True)
class Leader:
    """The sub-state: lives and generations by person id and start; the campaign's length
    (TST formulas.md 52: standard to December 2035, dynasty to December 2065); and whether the
    player chose to end the campaign rather than continue."""

    lives: tuple[LeaderLife, ...] = ()
    generations: tuple[Generation, ...] = ()
    length: Length = "standard"
    declined: bool = False
    started: bool = False

    def life(self, person_id: int) -> LeaderLife | None:
        return next((x for x in self.lives if x.person_id == person_id), None)

    def put_life(self, life: LeaderLife) -> Leader:
        rest = [x for x in self.lives if x.person_id != life.person_id]
        return replace(self, lives=tuple(sorted([*rest, life], key=lambda x: x.person_id)))

    def current_generation(self) -> Generation | None:
        return next((g for g in reversed(self.generations) if g.to_turn == NEVER), None)

    def close_generation(self, turn: int, how: Ending) -> Leader:
        current = self.current_generation()
        if current is None:
            return self
        done = replace(current, to_turn=turn, how=how)
        gens = tuple(done if g is current else g for g in self.generations)
        return replace(self, generations=gens)

    def open_generation(self, person_id: int, turn: int, heir: bool = False) -> Leader:
        gen = Generation(person_id=person_id, from_turn=turn, heir=heir)
        return replace(self, generations=(*self.generations, gen))

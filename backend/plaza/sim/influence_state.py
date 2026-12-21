"""The `influence` sub-state (PL-M16; ADR PL-0016; spec 13.5).

- `lines`: one `ReachLine` per (plaza, institution) the player has bought or set, sorted by
  (plaza id, institution key). A line with no points, no target, no cooldown and nothing
  turned is dropped, so a game that never buys reach keeps the sub-state empty.
- `relief`: the month's relief in force, one row per (plaza, odds key) with a value, sorted;
  set by the `influence` phase through `INFLUENCE_EFFECTS` and read by the odds it lowers.
- `exposures`: every line lost to exposure, in order (the Influence screen's history).

`ReachLine.turned` is a hidden fact (SC-0008): it never leaves the engine until an exposure
reveals it, and then only as the exposure's `revealed` flag.

The empty sub-state is the game without PL-M16: nothing bought, nothing drawn, nothing
lowered.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Final

from simcore.kernel.hidden import hidden_field

NEVER: Final = -1  # tunable-exempt: a turn field that has not happened


@dataclass(frozen=True, slots=True)
class ReachLine:
    """The organisation's reach in one institution type of one plaza."""

    plaza_id: int
    institution: str
    points: int = 0  # 0-10,000; the level is points // points_per_level
    target: int = 0  # the level the player buys, 0-5
    cooldown_until: int = NEVER  # after an exposure: buying refused before this turn
    paid_cents: int = 0  # last month's payment
    unpaid_cents: int = 0  # last month's cost that cash did not cover
    since_turn: int = NEVER  # the month the current target was set
    turned: bool = hidden_field(default=False)

    @property
    def key(self) -> tuple[int, str]:
        return (self.plaza_id, self.institution)

    def cooling(self, turn: int) -> bool:
        return turn < self.cooldown_until

    @property
    def idle(self) -> bool:
        """Nothing to keep: no points, no target, no cooldown, nothing turned."""
        return (
            self.points == 0
            and self.target == 0
            and self.cooldown_until == NEVER
            and not self.turned
            and self.unpaid_cents == 0
            and self.paid_cents == 0
        )


@dataclass(frozen=True, slots=True)
class Relief:
    """One odds key's relief in one plaza this month (bp; `raid_arrests` a count)."""

    plaza_id: int
    key: str
    bp: int


@dataclass(frozen=True, slots=True)
class Exposure:
    """A line lost to exposure: when, where, and whether it had turned (revealed then)."""

    turn: int
    plaza_id: int
    institution: str
    level: int
    revealed: bool


@dataclass(frozen=True, slots=True)
class Influence:
    lines: tuple[ReachLine, ...] = ()
    relief: tuple[Relief, ...] = ()
    exposures: tuple[Exposure, ...] = ()

    def line(self, plaza_id: int, institution: str) -> ReachLine | None:
        return next((ln for ln in self.lines if ln.key == (plaza_id, institution)), None)

    def put(self, line: ReachLine) -> Influence:
        rest = [ln for ln in self.lines if ln.key != line.key]
        if not line.idle:
            rest.append(line)
        return replace(self, lines=tuple(sorted(rest, key=lambda ln: ln.key)))

    def relief_on(self, plaza_id: int, key: str) -> int:
        return next((r.bp for r in self.relief if r.plaza_id == plaza_id and r.key == key), 0)

    @property
    def any_reach(self) -> bool:
        """Whether any line holds points or has turned (the phases' fast path)."""
        return any(ln.points > 0 or ln.turned for ln in self.lines)

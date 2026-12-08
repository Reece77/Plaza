"""The conflict sub-state (PL-M7b; ADR PL-0010): wars, alliances and the memory of betrayal.
Rules live in `plaza.sim.conflict`; this module only holds the records, so `plaza.sim.state`
can register it without importing the rules.

A war is between two organisations (the player is id 1; rivals from 100) over one or more
contested plazas, each held or claimed by the defender. Each side has its intensity and its
monthly spending; the war keeps its running totals for both sides and last month's figures for
Explain and the war report. A rival's true strength and the intelligence behind it are hidden
(SC-0008): views show ranges.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Final

from simcore.kernel.hidden import hidden_field

ACTIVE: Final = "active"
ENDED: Final = "ended"

# Why a war ended (sub-task 20).
TRUCE: Final = "truce"
EXHAUSTION: Final = "exhaustion"
COLLAPSE: Final = "collapse"
AGENCY: Final = "agency"
TAKEN: Final = "taken"  # every contested plaza changed hands or was won
WITHDRAWN: Final = "withdrawn"  # the player attacked and took every unit off the plazas
END_REASONS: Final = (TRUCE, EXHAUSTION, COLLAPSE, AGENCY, TAKEN, WITHDRAWN)

ATTACKER: Final = "attacker"
DEFENDER: Final = "defender"
SIDES: Final = (ATTACKER, DEFENDER)


@dataclass(frozen=True, slots=True)
class SideTotals:
    """One side's running totals over a war, and its months under an exhaustion line."""

    cost_cents: int = 0
    members_lost: int = 0
    heat_bp: int = 0
    press_bp: int = 0
    starting_members: int = 0
    exhausted_months: int = 0


@dataclass(frozen=True, slots=True)
class Front:
    """Last month's figures for one contested plaza: both strengths, the noise ("local
    events") and the shift applied to the holder's control (positive: toward the attacker)."""

    plaza_id: int
    attacker_strength: float = hidden_field(default=0.0)
    defender_strength: float = hidden_field(default=0.0)
    noise_bp: int = hidden_field(default=0)  # with the shift it would give the rival's strength
    shift_bp: int = 0
    control_bp: int = hidden_field(default=0)  # the holder's control after the shift
    changed_hands: bool = False


@dataclass(frozen=True, slots=True)
class War:
    """A war over `plazas` (sorted ids). `fronts` holds last month's figures by plaza id."""

    id: int
    attacker: int
    defender: int
    plazas: tuple[int, ...]
    opened_turn: int
    attacker_intensity: str
    defender_intensity: str
    attacker_spending_cents: int = 0
    defender_spending_cents: int = 0
    status: str = ACTIVE
    end_reason: str = ""
    ended_turn: int = -1
    months: int = 0
    attacker_totals: SideTotals = SideTotals()
    defender_totals: SideTotals = SideTotals()
    fronts: tuple[Front, ...] = ()
    taken: tuple[tuple[int, int], ...] = ()  # (plaza id, the organisation that took it)

    @property
    def active(self) -> bool:
        return self.status == ACTIVE

    def side_of(self, org_id: int) -> str | None:
        if org_id == self.attacker:
            return ATTACKER
        if org_id == self.defender:
            return DEFENDER
        return None

    def other(self, org_id: int) -> int:
        return self.defender if org_id == self.attacker else self.attacker

    def intensity(self, side: str) -> str:
        return self.attacker_intensity if side == ATTACKER else self.defender_intensity

    def spending(self, side: str) -> int:
        return self.attacker_spending_cents if side == ATTACKER else self.defender_spending_cents

    def totals(self, side: str) -> SideTotals:
        return self.attacker_totals if side == ATTACKER else self.defender_totals

    def with_intensity(self, side: str, level: str) -> War:
        if side == ATTACKER:
            return replace(self, attacker_intensity=level)
        return replace(self, defender_intensity=level)

    def with_spending(self, side: str, cents: int) -> War:
        if side == ATTACKER:
            return replace(self, attacker_spending_cents=cents)
        return replace(self, defender_spending_cents=cents)

    def with_totals(self, side: str, totals: SideTotals) -> War:
        if side == ATTACKER:
            return replace(self, attacker_totals=totals)
        return replace(self, defender_totals=totals)

    def front(self, plaza_id: int) -> Front | None:
        return next((f for f in self.fronts if f.plaza_id == plaza_id), None)


@dataclass(frozen=True, slots=True)
class Alliance:
    """Two organisations (`a` < `b`) allied since a turn."""

    id: int
    a: int
    b: int
    since_turn: int

    def has(self, org_id: int) -> bool:
        return org_id in (self.a, self.b)

    def partner(self, org_id: int) -> int:
        return self.b if org_id == self.a else self.a


@dataclass(frozen=True, slots=True)
class Betrayal:
    """`betrayer` broke its alliance with `betrayed` on `turn`."""

    betrayer: int
    betrayed: int
    turn: int


@dataclass(frozen=True, slots=True)
class TruceRecord:
    """No war between `a` and `b` (`a` < `b`) until `until_turn` (inclusive)."""

    a: int
    b: int
    until_turn: int


@dataclass(frozen=True, slots=True)
class PendingTruce:
    """A rival's offer of a truce to the player, answered with `answer_truce`."""

    war_id: int
    turn: int


@dataclass(frozen=True, slots=True)
class Conflict:
    """The conflict sub-state: wars and alliances sorted by id, betrayals in order, truces
    sorted by pair, and a rival's pending truce offers to the player."""

    wars: tuple[War, ...] = ()
    alliances: tuple[Alliance, ...] = ()
    betrayals: tuple[Betrayal, ...] = ()
    truces: tuple[TruceRecord, ...] = ()
    offers: tuple[PendingTruce, ...] = ()
    next_war_id: int = 1
    next_alliance_id: int = 1

    def war(self, war_id: int) -> War | None:
        return next((w for w in self.wars if w.id == war_id), None)

    def active_wars(self) -> tuple[War, ...]:
        return tuple(w for w in self.wars if w.active)

    def contested_ids(self) -> frozenset[int]:
        """Every plaza an active war is fought over: a claim on one does not complete."""
        return frozenset(p for w in self.active_wars() for p in w.plazas)

    def wars_of(self, org_id: int) -> tuple[War, ...]:
        return tuple(w for w in self.active_wars() if w.side_of(org_id) is not None)

    def war_over(self, plaza_id: int) -> War | None:
        return next((w for w in self.active_wars() if plaza_id in w.plazas), None)

    def at_war(self, a: int, b: int) -> War | None:
        return next((w for w in self.active_wars() if {w.attacker, w.defender} == {a, b}), None)

    def put_war(self, war: War) -> Conflict:
        rest = [w for w in self.wars if w.id != war.id]
        return replace(self, wars=tuple(sorted((*rest, war), key=lambda w: w.id)))

    def alliance(self, alliance_id: int) -> Alliance | None:
        return next((a for a in self.alliances if a.id == alliance_id), None)

    def allied(self, a: int, b: int) -> Alliance | None:
        return next((x for x in self.alliances if x.has(a) and x.has(b)), None)

    def allies_of(self, org_id: int) -> tuple[int, ...]:
        return tuple(sorted(x.partner(org_id) for x in self.alliances if x.has(org_id)))

    def put_alliance(self, alliance: Alliance) -> Conflict:
        rest = [x for x in self.alliances if x.id != alliance.id]
        return replace(self, alliances=tuple(sorted((*rest, alliance), key=lambda x: x.id)))

    def drop_alliance(self, alliance_id: int) -> Conflict:
        return replace(self, alliances=tuple(x for x in self.alliances if x.id != alliance_id))

    def truce_between(self, a: int, b: int, turn: int) -> TruceRecord | None:
        lo, hi = min(a, b), max(a, b)
        return next(
            (t for t in self.truces if (t.a, t.b) == (lo, hi) and t.until_turn >= turn), None
        )

    def betrayed_since(self, betrayed: int, betrayer: int, turn: int) -> bool:
        return any(
            b.betrayed == betrayed and b.betrayer == betrayer and b.turn >= turn
            for b in self.betrayals
        )

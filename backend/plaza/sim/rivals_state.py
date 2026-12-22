"""The rivals sub-state (PL-M7a; spec 12.1-12.2; ADR PL-0011 question 2): the rival
organisations at lower fidelity, World news and History. Rules live in `plaza.sim.rivals`
and `plaza.sim.rivals_gen`; this module only holds the records, so `plaza.sim.state` can
register it without importing the rules.

A rival is a set of aggregates, not people: pools of members by role, capacity by product,
the routes it runs and the plazas it holds. Its leader and lieutenants are named figures (not
`Person` records), held as a sim-core `Body` for its council. Its cash is real: the ledger
holds it under the rival's entity id. Values the player does not see (security, morale, heat,
intel, confidence, leadership) are hidden (SC-0008); views show bands.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Final

from simcore.governance import Body
from simcore.kernel.hidden import hidden_field

NEVER: Final = -1  # tunable-exempt: a turn field that has not happened

GENERATED: Final = "generated"
SPLINTER: Final = "splinter"
REGIONAL: Final = "regional"  # PL-M14: of a region beyond the northern corridor
PRODUCER: Final = "producer"  # PL-M14: one of PL-M7c's producers, on the map
# The first part of a rival's stream key.
KIND_CODE: Final = {GENERATED: 0, SPLINTER: 1, REGIONAL: 2, PRODUCER: 3}

ACTIVE: Final = "active"
COLLAPSED: Final = "collapsed"

LEADER: Final = "leader"
LIEUTENANT: Final = "lieutenant"

# Id ranges of their own, so no player record's id or draw moves (brief sub-tasks 2 and 5).
FIGURE_ID_BASE: Final = 10_000_000  # tunable-exempt: figure ids, rival id x 100 + n above it
MOTION_ID_BASE: Final = 1_000_000  # tunable-exempt: rivals' council motions, by sequence
RELATION_MIN: Final = -100  # tunable-exempt: the relation scale (ADR PL-0010 section 5)
RELATION_MAX: Final = 100  # tunable-exempt


def figure_id(rival_id: int, n: int) -> int:
    return FIGURE_ID_BASE + rival_id * 100 + n


@dataclass(frozen=True, slots=True)
class Figure:
    """A named leader or lieutenant. Leadership (1-20) is hidden and shown as a band; their
    confidence in the leader is the council `Body`'s."""

    person_id: int
    name: str
    role: str
    leadership: float = hidden_field(default=10.0)


@dataclass(frozen=True, slots=True)
class Pool:
    """Members in one role, with their mean security skill (1-20)."""

    role: str
    members: int
    security: float = hidden_field(default=8.0)


@dataclass(frozen=True, slots=True)
class Holding:
    """A plaza a rival holds, or claims (`claim`): run through sim-core's `run_areas` with
    the `RivalHolding` rule. The figure who holds it is the area's owner."""

    plaza_id: int
    figure_id: int
    since_turn: int
    claim: bool = False
    control_bp: int = hidden_field(default=0)
    loyalty_bp: int = hidden_field(default=0)
    last_change_bp: int = hidden_field(default=0)


@dataclass(frozen=True, slots=True)
class Rival:
    """One rival organisation. `pools`, `capacity`, `routes`, `holdings`, `relations`,
    `intel` and `cooldowns` are sorted by their first field."""

    id: int
    kind: str  # generated or splinter
    ordinal: int  # within its kind: the second part of its stream key
    name: str
    personality: str
    size: str  # its size template at founding
    status: str
    founded_turn: int
    home_plaza_id: int
    figures: tuple[Figure, ...]
    body: Body
    pools: tuple[Pool, ...]
    capacity: tuple[tuple[str, int], ...]  # (product, lots a month)
    routes: tuple[int, ...]
    holdings: tuple[Holding, ...] = ()
    relations: tuple[tuple[int, int], ...] = ()  # (organisation id, -100..100)
    cooldowns: tuple[tuple[str, int], ...] = ()  # (action, first turn it may run again)
    heat_bp: int = hidden_field(default=0)
    morale: float = hidden_field(default=50.0)
    intel: tuple[tuple[int, int], ...] = hidden_field(default=())  # (organisation id, bp)
    quiet_until: int = NEVER  # the last turn of a go_quiet
    launder_until: int = NEVER  # the last turn of a launder push
    lost_this_year: int = 0  # members lost since January, for the council's term
    last_profit_cents: int = hidden_field(default=0)  # last month's, for the council's term
    last_costs_cents: int = hidden_field(default=0)
    collapsed_turn: int = NEVER
    recruiting_turn: int = NEVER  # the last month its pools grew (the market's pull)
    # This month's working figures: lots offered to the market (set by the rivals phase,
    # sold by the markets phase) and the amounts its summary entry posts (account, cents).
    offered: tuple[tuple[str, int], ...] = hidden_field(default=())
    pending: tuple[tuple[str, int], ...] = hidden_field(default=())
    last_sold: tuple[tuple[str, int], ...] = hidden_field(default=())  # (product, lots)

    @property
    def rival_key(self) -> tuple[int, int]:
        """The key of its streams: (kind, ordinal), so no rival's draws depend on another's."""
        return (KIND_CODE[self.kind], self.ordinal)

    @property
    def active(self) -> bool:
        return self.status == ACTIVE

    @property
    def members(self) -> int:
        return sum(p.members for p in self.pools)

    def held_ids(self) -> tuple[int, ...]:
        return tuple(h.plaza_id for h in self.holdings if not h.claim)

    def holding(self, plaza_id: int) -> Holding | None:
        return next((h for h in self.holdings if h.plaza_id == plaza_id), None)

    def put_holding(self, holding: Holding) -> Rival:
        rest = [h for h in self.holdings if h.plaza_id != holding.plaza_id]
        return replace(self, holdings=tuple(sorted((*rest, holding), key=lambda h: h.plaza_id)))

    def drop_holding(self, plaza_id: int) -> Rival:
        return replace(self, holdings=tuple(h for h in self.holdings if h.plaza_id != plaza_id))

    def relation(self, org_id: int) -> int:
        return next((v for o, v in self.relations if o == org_id), 0)

    def with_relation(self, org_id: int, value: int) -> Rival:
        """PL-M7b: the relation with an organisation, clamped to -100..100."""
        value = max(-100, min(100, value))  # tunable-exempt: the relation scale
        rest = [(o, v) for o, v in self.relations if o != org_id]
        return replace(self, relations=tuple(sorted((*rest, (org_id, value)))))

    def intel_on(self, org_id: int) -> int:
        return next((v for o, v in self.intel if o == org_id), 0)

    def with_intel(self, org_id: int, bp: int) -> Rival:
        rest = [(o, v) for o, v in self.intel if o != org_id]
        return replace(self, intel=tuple(sorted((*rest, (org_id, max(bp, 0))))))

    def cooldown(self, action: str) -> int:
        return next((t for a, t in self.cooldowns if a == action), NEVER)

    def with_cooldown(self, action: str, turn: int) -> Rival:
        rest = [(a, t) for a, t in self.cooldowns if a != action]
        return replace(self, cooldowns=tuple(sorted((*rest, (action, turn)))))

    def add_pending(self, account: str, cents: int) -> Rival:
        if cents == 0:
            return self
        have = dict(self.pending)
        have[account] = have.get(account, 0) + cents
        return replace(self, pending=tuple(sorted(have.items())))

    def capacity_of(self, product: str) -> int:
        return next((n for p, n in self.capacity if p == product), 0)


@dataclass(frozen=True, slots=True)
class RivalMove:
    """One line of World news: an organisation's decision or what happened to it."""

    id: int
    turn: int
    rival_id: int
    action: str  # expand, poach, inform, go_quiet, launder, split, founded, collapsed, case
    target_kind: str  # plaza, organisation, member or ""
    target_id: int
    line: str  # the outcome, in words (outcomes only, ADR PL-0008)


@dataclass(frozen=True, slots=True)
class HistoryRow:
    """An organisation's December: what it held and did that year (the player's too)."""

    org_id: int
    year: int
    name: str
    plazas: int
    members_band: str
    products: tuple[str, ...]
    wars: int = 0  # PL-M7b
    alliances: int = 0  # PL-M7b


@dataclass(frozen=True, slots=True)
class Rivals:
    """The rivals sub-state: rival organisations sorted by id, World news (newest last, the
    last `news_kept` items) and History sorted by (year, org id). `generated` is False until
    the five are generated: at New game, or at the next month of a save made before PL-M7a."""

    rivals: tuple[Rival, ...] = ()
    news: tuple[RivalMove, ...] = ()
    history: tuple[HistoryRow, ...] = ()
    generated: bool = False
    next_id: int = 0  # the next rival id; 0 until generated
    next_splinter: int = 0  # the next splinter ordinal
    next_move_id: int = 1
    next_motion_id: int = MOTION_ID_BASE
    last_splinter_id: int = 0  # the last PL-M6 splinter record made a rival

    def rival(self, rival_id: int) -> Rival | None:
        return next((r for r in self.rivals if r.id == rival_id), None)

    def active(self) -> tuple[Rival, ...]:
        return tuple(r for r in self.rivals if r.active)

    def put(self, rival: Rival) -> Rivals:
        rest = [r for r in self.rivals if r.id != rival.id]
        return replace(self, rivals=tuple(sorted((*rest, rival), key=lambda r: r.id)))

    def holder_of(self, plaza_id: int) -> int | None:
        """The active rival holding (not claiming) a plaza, if any."""
        for r in self.rivals:
            if r.active:
                h = r.holding(plaza_id)
                if h is not None and not h.claim:
                    return r.id
        return None

    def claimant_of(self, plaza_id: int) -> int | None:
        """The active rival claiming a plaza, if any."""
        for r in self.rivals:
            if r.active:
                h = r.holding(plaza_id)
                if h is not None and h.claim:
                    return r.id
        return None

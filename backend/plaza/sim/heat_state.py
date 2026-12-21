"""The heat sub-state (PL-M5a; ADR PL-0005): heat held at person, site and route level, and
the press attention index (spec 14). Rules live in `plaza.sim.heat`; this module only holds
the records, so `plaza.sim.state` can register it without importing the rules.

A record's heat is the sum of its parts, one per source, each in basis points 0-10,000; every
part decays at the record's rate, so each source's share of the present heat is what Explain
shows (Reece, question 2). The organisation's heat is computed from these records each month
and never stored (question 3). The values are hidden (SC-0008): only views built from bands
and rounded shares leave the engine.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Final, Literal

from simcore.kernel.hidden import hidden_field

NEVER: Final = -1  # tunable-exempt: a turn field that has not happened
PRESS_ID: Final = 0  # tunable-exempt: the press index is one record, id 0

type Level = Literal["person", "site", "route", "press"]
LEVELS: Final[tuple[Level, ...]] = ("person", "site", "route", "press")

# Each level's sources, in the order the heat phase adds them (and Explain names them).
SITE_SOURCES: Final = ("standing", "volume", "supply", "harm")  # harm: PL-M7d
ROUTE_SOURCES: Final = ("standing", "volume", "flow_losses", "seizures", "delays")
PERSON_SOURCES: Final = (
    "site_work",
    "route_work",
    "plaza",
    "contested",
    "heavy_tax",
    "low_loyalty",
    "holder",
    "pay",
    "spending",
    "purchases",
    "sitdowns",
    "conflict",  # PL-M7b: working a plaza at war, and the leader of a side
)
PRESS_SOURCES: Final = (
    "seizures",
    "audits",
    "contested",
    "splits",
    "cases",  # PL-M5b
    "conflict",  # PL-M7b: a war at all-out
    "harm",  # PL-M7d: the market harm index
    "influence",  # PL-M16: reach exposed
)
ENFORCEMENT_SOURCE: Final = "enforcement"  # PL-M5b: heat added by an enforcement action
RELIEF_SOURCES: Final = ("concealment", "corruption")  # PL-M11, PL-M16 (question 13)
EVENTS_SOURCE: Final = "events"  # PL-M8: heat an answer to an event adds or lifts

SOURCES: Final[dict[Level, tuple[str, ...]]] = {
    "site": (*SITE_SOURCES, ENFORCEMENT_SOURCE, *RELIEF_SOURCES),
    "route": (*ROUTE_SOURCES, ENFORCEMENT_SOURCE, *RELIEF_SOURCES),
    "person": (*PERSON_SOURCES, ENFORCEMENT_SOURCE, *RELIEF_SOURCES, EVENTS_SOURCE),
    "press": (*PRESS_SOURCES, EVENTS_SOURCE),
}


@dataclass(frozen=True, slots=True)
class HeatPart:
    """One source's part of a record: its present heat and what it added last month."""

    source: str
    bp: int = hidden_field(default=0)
    added_bp: int = hidden_field(default=0)


@dataclass(frozen=True, slots=True)
class HeatRecord:
    """The heat of one person, site or open route, or of the press. `prev_bp` is the value
    before the last heat phase and `mean_bp` a moving mean over `trend_months`, for the
    trend."""

    level: Level
    target_id: int
    parts: tuple[HeatPart, ...] = ()  # sorted by source
    prev_bp: int = hidden_field(default=0)
    mean_bp: int = hidden_field(default=0)
    last_turn: int = NEVER

    @property
    def key(self) -> tuple[str, int]:
        return (self.level, self.target_id)

    def value(self) -> int:
        return sum(p.bp for p in self.parts)

    def part(self, source: str) -> int:
        return next((p.bp for p in self.parts if p.source == source), 0)

    def added(self) -> int:
        return sum(p.added_bp for p in self.parts)


@dataclass(frozen=True, slots=True)
class Heat:
    """The heat sub-state: records sorted by (level, id); the organisation's heat as the last
    heat phase computed it, with the figures its trend needs (kept, not a record: question 3);
    and the marks the heat phase keeps to see what changed since its last month (the leader's
    account, the sit-downs the council counted, the plazas seen contested)."""

    records: tuple[HeatRecord, ...] = ()
    org_bp: int = hidden_field(default=0)
    org_prev_bp: int = hidden_field(default=0)
    org_mean_bp: int = hidden_field(default=0)
    leader_mark_cents: int = 0
    sitdowns_seen: int = 0
    contested_seen: tuple[int, ...] = ()
    last_turn: int = NEVER
    started: bool = False

    def record(self, level: str, target_id: int) -> HeatRecord | None:
        return next(
            (r for r in self.records if r.level == level and r.target_id == target_id), None
        )

    def of_level(self, level: str) -> tuple[HeatRecord, ...]:
        return tuple(r for r in self.records if r.level == level)

    def value(self, level: str, target_id: int) -> int:
        r = self.record(level, target_id)
        return 0 if r is None else r.value()

    def put(self, record: HeatRecord) -> Heat:
        rest = [r for r in self.records if r.key != record.key]
        rest.append(record)
        return replace(self, records=tuple(sorted(rest, key=lambda r: r.key)))

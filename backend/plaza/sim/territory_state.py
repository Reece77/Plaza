"""The territory sub-state (PL-M3a; ADR PL-0004): the player's holds and claims, each unit's
plaza and the home plaza. Rules live in `plaza.sim.territory`; this module only holds the
records, so `plaza.sim.state` can register it without importing the rules."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Final

UNALIGNED: Final = 0  # the holder of every plaza no organisation holds (until PL-M7)


@dataclass(frozen=True, slots=True)
class PlazaHold:
    """A plaza the player holds, or claims (`claim`): contested from the start, not yet held.

    `yield_cents`, `last_change_bp` and `last_noise_bp` record the last month, for display
    and Explain."""

    plaza_id: int
    holder: int
    claim: bool
    control_bp: int
    loyalty_bp: int
    contested: bool
    tax_level: str
    since_turn: int
    upkeep_cents: int = 0
    patronage_cents: int = 0
    yield_cents: int = 0
    last_change_bp: int = 0
    last_noise_bp: int = 0

    @property
    def held(self) -> bool:
        return not self.claim


@dataclass(frozen=True, slots=True)
class Territory:
    """The territory sub-state: the player's holds and claims (sorted by plaza id), each
    unit's plaza ((unit id, plaza id), sorted by unit id) and the home plaza."""

    holds: tuple[PlazaHold, ...] = ()
    assignments: tuple[tuple[int, int], ...] = ()
    home_plaza_id: int = 0

    def hold(self, plaza_id: int) -> PlazaHold | None:
        return next((h for h in self.holds if h.plaza_id == plaza_id), None)

    def holder_of(self, plaza_id: int) -> int:
        h = self.hold(plaza_id)
        return UNALIGNED if h is None else h.holder

    def held_ids(self) -> tuple[int, ...]:
        return tuple(h.plaza_id for h in self.holds if h.held)

    def put(self, hold: PlazaHold) -> Territory:
        rest = [h for h in self.holds if h.plaza_id != hold.plaza_id]
        rest.append(hold)
        return replace(self, holds=tuple(sorted(rest, key=lambda h: h.plaza_id)))

    def drop(self, plaza_id: int) -> Territory:
        return replace(
            self,
            holds=tuple(h for h in self.holds if h.plaza_id != plaza_id),
            assignments=tuple(a for a in self.assignments if a[1] != plaza_id),
        )

    def plaza_of_unit(self, unit_id: int) -> int | None:
        return next((p for u, p in self.assignments if u == unit_id), None)

    def units_at(self, plaza_id: int) -> tuple[int, ...]:
        return tuple(u for u, p in self.assignments if p == plaza_id)

    def assign(self, unit_id: int, plaza_id: int | None) -> Territory:
        rest = [a for a in self.assignments if a[0] != unit_id]
        if plaza_id is not None:
            rest.append((unit_id, plaza_id))
        return replace(self, assignments=tuple(sorted(rest)))

"""The `abroad` sub-state (PL-M14b; ADR PL-0015): the export markets the player has opened,
the cash waiting in each, their sell caps, every market's price after 2025, and Europe's
agency.

- `opened`: (market id, turn), in the order opened. One-way. The US Southwest is always open
  and never listed.
- `cash`: (market id, cents) of the player's sales waiting in each export market. The ledger's
  `D1050_cash_away` is the total over every market and what is in transit; the home market's
  share is what is left of it.
- `sell_caps`: (market id, product, lots). The home market's stay in `Supply.sell_caps`.
- `prices`: (market id, product, factor in basis points), from January 2026.
- `agency`: the Continental Narcotics Office's `AgencyState`, None until Europe is open. The
  cases it opens sit in `Enforcement` with the others.

The empty sub-state is a save made before PL-M14b.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from plaza.sim.agency_state import AgencyState


@dataclass(frozen=True, slots=True)
class Abroad:
    opened: tuple[tuple[int, int], ...] = ()
    cash: tuple[tuple[int, int], ...] = ()
    sell_caps: tuple[tuple[int, str, int], ...] = ()
    prices: tuple[tuple[int, str, int], ...] = ()
    agency: AgencyState | None = None

    def opened_ids(self) -> frozenset[int]:
        return frozenset(m for m, _turn in self.opened)

    def cash_in(self, market_id: int) -> int:
        return next((c for m, c in self.cash if m == market_id), 0)

    def with_cash(self, market_id: int, cents: int) -> Abroad:
        rest = [(m, c) for m, c in self.cash if m != market_id]
        if cents:
            rest.append((market_id, cents))
        return replace(self, cash=tuple(sorted(rest)))

    def sell_cap(self, market_id: int, product: str) -> int | None:
        return next((n for m, p, n in self.sell_caps if (m, p) == (market_id, product)), None)

    def with_sell_cap(self, market_id: int, product: str, lots: int | None) -> Abroad:
        rest = [x for x in self.sell_caps if x[:2] != (market_id, product)]
        if lots is not None:
            rest.append((market_id, product, lots))
        return replace(self, sell_caps=tuple(sorted(rest)))

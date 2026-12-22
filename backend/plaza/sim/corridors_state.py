"""The `corridors` sub-state (PL-M14; ADR PL-0015): which regions the player has entered, and
the flow record of every region not entered.

- `entered`: (region id, turn), in the order entered. One-way. The base region (the northern
  corridor) is always live and never listed.
- `flows`: one `Flow` per region not entered, by region id: a traffic index and each holder's
  share of the ground. No plaza, rival or member of such a region is simulated. A flow leaves
  the list when its region is entered.
- `offers`: alliance offers rivals have made the player and the player has not answered.

A flow's figures are hidden (SC-0008): views show rounded estimates. The empty sub-state is a
save made before PL-M14; its next month starts the flows.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Final

from simcore.kernel.hidden import hidden_field

REGIONAL_HOLDER: Final = "regional"  # a rival organisation of the region
PRODUCER_HOLDER: Final = "producer"  # one of PL-M7c's producers, in its own country


@dataclass(frozen=True, slots=True)
class FlowHolder:
    """An organisation of a region not entered: who it is, and its share of the ground."""

    kind: str
    ordinal: int  # regional: its index over all regions; producer: the producer's id
    name: str
    share_bp: int = hidden_field(default=0)


@dataclass(frozen=True, slots=True)
class Flow:
    region_id: int
    holders: tuple[FlowHolder, ...]
    traffic_bp: int = hidden_field(default=10_000)  # against the region's norm


@dataclass(frozen=True, slots=True)
class AllianceOffer:
    """A rival's offer of an alliance, open until `until_turn` (inclusive)."""

    rival_id: int
    turn: int
    until_turn: int


@dataclass(frozen=True, slots=True)
class Corridors:
    entered: tuple[tuple[int, int], ...] = ()
    flows: tuple[Flow, ...] = ()
    offers: tuple[AllianceOffer, ...] = ()
    started: bool = False

    def entered_ids(self) -> frozenset[int]:
        return frozenset(r for r, _turn in self.entered)

    def flow(self, region_id: int) -> Flow | None:
        return next((f for f in self.flows if f.region_id == region_id), None)

    def offer_from(self, rival_id: int) -> AllianceOffer | None:
        return next((o for o in self.offers if o.rival_id == rival_id), None)

    def drop_offer(self, rival_id: int) -> Corridors:
        return replace(self, offers=tuple(o for o in self.offers if o.rival_id != rival_id))

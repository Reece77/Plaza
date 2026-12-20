"""What research does to a key (PL-M11; ADR PL-0014 sections 2 and 5).

`factor_bp(state, data, org_id, key)` is the one function every read site calls: 10,000 plus
the sum of the organisation's known nodes' modifiers on the key, each concealment node scaled by
its decay against the agency's current level, the sum bounded by `research.caps_bp[key]`. With
nothing known it is exactly 10,000, and `scale` and `scale_float` return the value untouched, so
a game without research computes exactly what v1 computed. Nothing here draws.
"""

from __future__ import annotations

from dataclasses import dataclass

from simcore.state import CoreState

from plaza.sim.agency_state import AgencyState
from plaza.sim.data_models import GameData
from plaza.sim.research.config import Node
from plaza.sim.research.state import BP, Research
from plaza.sim.state import PLAYER_ORG_ID


def decay_share_bp(state: CoreState, data: GameData, node: Node) -> int:
    """The share of a node's effect left (10,000 for a node that does not decay)."""
    if node.decay is None:
        return BP
    level = state.sub(AgencyState).level(node.decay.capability)
    above = max(0, level - node.decay.rated_level)
    return max(0, BP - data.balance.research.decay_bp * above)


@dataclass(frozen=True, slots=True)
class Contribution:
    """One node's part of a key's factor, for Explain."""

    node: str
    name: str
    base_bp: int
    share_bp: int  # decay's share left (10,000 without decay)

    @property
    def bp(self) -> int:
        return _toward_zero(self.base_bp * self.share_bp, BP)


def _toward_zero(num: int, den: int) -> int:
    """Integer division rounded toward zero (a decayed modifier never overshoots its base)."""
    q = abs(num) // den
    return q if num >= 0 else -q


def contributions(
    state: CoreState, data: GameData, org_id: int, key: str, *, rival: bool = False
) -> tuple[Contribution, ...]:
    research = state.sub(Research)
    known = research.known_of(org_id, rival)
    if not known:
        return ()
    out: list[Contribution] = []
    tree = data.research
    for k in known:
        node = tree.by_key(k.node)
        if node is None or k.turn >= state.turn:  # known from the month after it completed
            continue
        for m in node.modifiers:
            if m.key == key:
                out.append(
                    Contribution(node.key, node.name, m.bp, decay_share_bp(state, data, node))
                )
    return tuple(out)


def factor_bp(
    state: CoreState, data: GameData, org_id: int, key: str, *, rival: bool = False
) -> int:
    """10,000 + the bounded sum of the organisation's modifiers on `key`."""
    parts = contributions(state, data, org_id, key, rival=rival)
    if not parts:
        return BP
    cap = data.balance.research.caps_bp[key]
    total = sum(c.bp for c in parts)
    return BP + max(-cap, min(cap, total))


def player_factor_bp(state: CoreState, data: GameData, key: str) -> int:
    """The player's organisation's factor (the common case at a read site)."""
    if not state.sub(Research).known:
        return BP
    return factor_bp(state, data, PLAYER_ORG_ID, key)


def scale(value: int, factor: int) -> int:
    """`value` x factor, in whole units; untouched at 10,000."""
    return value if factor == BP else value * factor // BP


def scale_float(value: float, factor: int) -> float:
    return value if factor == BP else value * factor / BP


def research_parts(state: CoreState, data: GameData, key: str) -> tuple[tuple[str, int], ...]:
    """Explain's "Research" lines for the player: each known node's signed bp on `key`, after
    decay (an empty tuple with nothing known, so v1's breakdowns are unchanged)."""
    if not state.sub(Research).known:
        return ()
    return tuple(
        (f"Research: {c.name}", c.bp)
        for c in contributions(state, data, PLAYER_ORG_ID, key)
        if c.bp
    )

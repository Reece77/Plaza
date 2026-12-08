"""Who holds a plaza (PL-M7a sub-task 3): the player, a rival or no one.

The player's holds live in PL-M3a's `Territory`; rivals' holdings in the rivals sub-state;
PL-M6's splinter records hold their plaza until they become rivals. A claim is not a hold.
"""

from __future__ import annotations

from simcore.state import CoreState

from plaza.sim.council_state import Council
from plaza.sim.rivals_state import Rivals
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.territory_state import UNALIGNED, Territory

SPLINTER_HOLDER = -1  # tunable-exempt: a PL-M6 splinter not yet a rival (rivals disabled)


def holder_of(state: CoreState, plaza_id: int) -> int:
    """PLAYER_ORG_ID, a rival's id, SPLINTER_HOLDER or UNALIGNED."""
    hold = state.sub(Territory).hold(plaza_id)
    if hold is not None and hold.held:
        return PLAYER_ORG_ID
    rival = state.sub(Rivals).holder_of(plaza_id)
    if rival is not None:
        return rival
    splinter = state.sub(Council).splinter_at(plaza_id)
    if splinter is not None and splinter.id > state.sub(Rivals).last_splinter_id:
        return SPLINTER_HOLDER  # not yet a rival: rivals off, or split since the rivals phase
    return UNALIGNED


def claimant_of(state: CoreState, plaza_id: int) -> int:
    """The organisation claiming a plaza (the player first), or UNALIGNED."""
    hold = state.sub(Territory).hold(plaza_id)
    if hold is not None and hold.claim:
        return PLAYER_ORG_ID
    rival = state.sub(Rivals).claimant_of(plaza_id)
    return UNALIGNED if rival is None else rival


def holders(state: CoreState) -> dict[int, int]:
    """Every held plaza's holder, by plaza id (unaligned plazas are left out)."""
    out = {pid: PLAYER_ORG_ID for pid in state.sub(Territory).held_ids()}
    for r in state.sub(Rivals).active():
        for pid in r.held_ids():
            out.setdefault(pid, r.id)
    last = state.sub(Rivals).last_splinter_id
    for s in state.sub(Council).splinters:
        if s.id > last:
            out.setdefault(s.plaza_id, SPLINTER_HOLDER)
    return out

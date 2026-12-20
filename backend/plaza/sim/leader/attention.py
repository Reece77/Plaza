"""Two hooks the action dispatcher calls (PL-M18; ADR PL-0021 sections 4 and 7).

- `charge_energy`: a lobbying sit-down (PL-M6) takes `leader.energy.sitdown` of the leader's
  energy this month; with too little left it is refused, naming the energy needed.
- `nepotism`: promoting an adult heir whose shown leadership is below the median of the
  members at the rank they left costs each seated holder `family.heir.nepotism_shock`
  confidence, and says so in one line.

Neither draws.
"""

from __future__ import annotations

from dataclasses import replace
from statistics import median
from typing import Any

from simcore.kernel.ledger import LedgerEntry
from simcore.kernel.log import LogItem
from simcore.state import CoreState

from plaza.sim.council import (
    LEADERSHIP,
    active_member_ids,
    clamp_confidence,
    log_item,
    revealed_mid,
)
from plaza.sim.council_state import Council
from plaza.sim.data_models import GameData
from plaza.sim.family.heirs import heir_ids
from plaza.sim.leader.actions import life_now, put_life, spend
from plaza.sim.members import Members


def charge_energy(state: CoreState, action: Any, data: GameData) -> CoreState:
    if getattr(action, "kind", "") != "lobby" or getattr(action, "method", "") != "sitdown":
        return state
    state, life = life_now(state, data)
    return put_life(state, spend(life, data.balance.leader.energy.sitdown, "A sit-down"))


def _shown(state: CoreState, person_id: int) -> float:
    person = state.sub(Members).person(person_id)
    if person is None:
        return 0.0
    lo, hi = revealed_mid(state, person, LEADERSHIP)
    return (lo + hi) / 2


def nepotism(
    before: CoreState,
    after: CoreState,
    action: Any,
    data: GameData,
    entries: tuple[LedgerEntry, ...],
    log: tuple[LogItem, ...],
) -> tuple[CoreState, tuple[LedgerEntry, ...], tuple[LogItem, ...]]:
    if getattr(action, "kind", "") != "promote":
        return after, entries, log
    pid = int(action.person_id)
    if pid not in heir_ids(after):
        return after, entries, log
    was = before.sub(Members).person(pid)
    if was is None:
        return after, entries, log
    members = before.sub(Members)
    passed = [
        _shown(before, p.id)
        for p in members.people
        if p.id != pid and p.id in active_member_ids(before) and p.level == was.level
    ]
    if not passed or _shown(before, pid) >= median(passed):
        return after, entries, log
    shock = data.balance.family.heir.nepotism_shock
    council = after.sub(Council)
    holders = tuple(
        replace(h, confidence=clamp_confidence(h.confidence - shock)) if h.seated else h
        for h in council.holders
    )
    after = after.with_sub(replace(council, holders=holders))
    item = log_item(after.turn, "heir_promoted_over_others", "person", pid)
    return after, entries, (*log, item)

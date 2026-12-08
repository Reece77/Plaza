"""The agency's cases against rivals (PL-M7a sub-task 11): outcomes only, as World news.

A rival is an aggregate, so a case's action takes members from its pools (the largest
first), halves its largest product's capacity when equipment is seized, and its verdict
seizes a share of the rival's own cash in its own books. The player never sees the case;
World news reports the raid and the verdict.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Final

from simcore.kernel.ledger import LedgerBalances, LedgerEntry, LedgerLine, account_balance
from simcore.state import CoreState

from plaza.sim.books import CLEAN, CLEAN_CASH, DIRTY, DIRTY_CASH
from plaza.sim.data_models import GameData
from plaza.sim.rivals_ai import _news
from plaza.sim.rivals_data import BP
from plaza.sim.rivals_state import Rival, Rivals

DIRTY_LOSSES: Final = "D5500_losses"
CLEAN_LOSSES: Final = "C5500_losses"
CONVICTED: Final = "convicted"
PLEA: Final = "plea"
ACQUITTED: Final = "acquitted"


def _arrest(rival: Rival, count: int) -> tuple[Rival, int]:
    """Take up to `count` members, one at a time from the largest pool (ties to role)."""
    pools = {p.role: p for p in rival.pools}
    taken = 0
    for _ in range(count):
        live = [p for p in pools.values() if p.members > 0]
        if not live:
            break
        top = min(live, key=lambda p: (-p.members, p.role))
        pools[top.role] = replace(top, members=top.members - 1)
        taken += 1
    return replace(rival, pools=tuple(sorted(pools.values(), key=lambda p: p.role))), taken


def _seize_capacity(rival: Rival) -> tuple[Rival, str | None]:
    if not rival.capacity:
        return rival, None
    product, _lots = min(rival.capacity, key=lambda c: (-c[1], c[0]))
    capacity = tuple((p, n // 2 if p == product else n) for p, n in rival.capacity)
    return replace(rival, capacity=capacity), product


def rival_action(
    state: CoreState, data: GameData, balances: LedgerBalances, rival_id: int, equipment: bool
) -> tuple[CoreState, tuple[LedgerEntry, ...]]:
    """The case's action stage against a rival: arrests, and equipment when seized."""
    rivals = state.sub(Rivals)
    rival = rivals.rival(rival_id)
    if rival is None or not rival.active:
        return state, ()
    rival, taken = _arrest(rival, data.balance.agency.outcomes.org_arrests)
    product = None
    if equipment:
        rival, product = _seize_capacity(rival)
    state = state.with_sub(rivals.put(rival))
    line = f"The authorities raided {{name}}: {taken} arrested"
    line += f", {product} production seized." if product else "."
    return _news(state, rival_id, "raided", "rival", rival_id, line), ()


def _seizure(
    state: CoreState, rival_id: int, book: str, cash: str, losses: str, cents: int
) -> LedgerEntry | None:
    if cents <= 0:
        return None
    return LedgerEntry(
        turn=state.turn,
        entity_id=rival_id,
        memo="Seized by the authorities",
        lines=(LedgerLine(losses, cents), LedgerLine(cash, -cents)),
        book=book,
    )


def rival_outcome(
    state: CoreState, data: GameData, balances: LedgerBalances, rival_id: int, outcome: str
) -> tuple[CoreState, tuple[LedgerEntry, ...]]:
    """A case's verdict against a rival: a share of its cash seized, and World news."""
    rival = state.sub(Rivals).rival(rival_id)
    if rival is None:
        return state, ()
    o = data.balance.agency.outcomes
    entries: list[LedgerEntry] = []
    if outcome in (CONVICTED, PLEA):
        dirty_bp = o.conviction_dirty_bp if outcome == CONVICTED else o.plea_bp
        clean_bp = o.conviction_clean_bp if outcome == CONVICTED else o.plea_bp
        dirty = max(account_balance(balances, rival_id, DIRTY_CASH), 0) * dirty_bp // BP
        clean = max(account_balance(balances, rival_id, CLEAN_CASH), 0) * clean_bp // BP
        for e in (
            _seizure(state, rival_id, DIRTY, DIRTY_CASH, DIRTY_LOSSES, dirty),
            _seizure(state, rival_id, CLEAN, CLEAN_CASH, CLEAN_LOSSES, clean),
        ):
            if e is not None:
                entries.append(e)
    lines = {
        CONVICTED: "A court convicted {name}; its assets were seized.",
        PLEA: "{name} settled a case with the authorities; assets were forfeited.",
        ACQUITTED: "A court acquitted {name}.",
    }
    line = lines.get(outcome, "The case against {name} was dropped.")
    return _news(state, rival_id, outcome, "rival", rival_id, line), tuple(entries)

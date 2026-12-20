"""The leader's personal clean wealth (PL-M18 sub-task 7; ADR PL-0021 section 5; PL-0003).

The leader's account (`C1300_leader_account`, PL-M4) pays the month's lifestyle
(`C5600_leader_lifestyle`) and protection (`C5610_family_protection`), in that order. A cost the
account cannot meet steps that level down (one level a month, to the free level) and is logged;
the account never goes negative. A partner who leaves takes a share (`C5620_separation`); an
estate that leaves the game is closed to `C3100_estate_out` (equity). Every entry is in the clean
book. Nothing here draws.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Final

from simcore.kernel.ledger import LedgerBalances, LedgerEntry
from simcore.kernel.log import LogItem

from plaza.sim.books import CLEAN
from plaza.sim.council import log_item
from plaza.sim.data_models import GameData
from plaza.sim.fronts import LEADER_ACCOUNT, balance_of, entry
from plaza.sim.leader.config import LIFESTYLES, PROTECTIONS
from plaza.sim.leader.state import LeaderLife

LIFESTYLE_COST: Final = "C5600_leader_lifestyle"
PROTECTION_COST: Final = "C5610_family_protection"
SEPARATION: Final = "C5620_separation"
ESTATE_OUT: Final = "C3100_estate_out"
BP: Final = 10_000  # tunable-exempt: basis points in one


@dataclass(frozen=True, slots=True)
class Paid:
    life: LeaderLife
    entries: tuple[LedgerEntry, ...]
    log: tuple[LogItem, ...]


def _step_down(levels: tuple[str, ...], key: str, free: str) -> str:
    """One level toward `free` (lifestyle: comfortable; protection: none)."""
    here, target = levels.index(key), levels.index(free)
    if here == target:
        return key
    return levels[here - 1] if here > target else levels[here + 1]


def pay_costs(turn: int, data: GameData, life: LeaderLife, balances: LedgerBalances) -> Paid:
    """The month's lifestyle and protection from the leader's account."""
    account = max(0, balance_of(balances, LEADER_ACCOUNT))
    entries: list[LedgerEntry] = []
    items: list[LogItem] = []
    style = data.leader.lifestyle(life.lifestyle)
    if style.cost_cents:
        if style.cost_cents <= account:
            account -= style.cost_cents
            entries.append(
                entry(
                    turn,
                    "Leader's lifestyle",
                    LIFESTYLE_COST,
                    LEADER_ACCOUNT,
                    style.cost_cents,
                    CLEAN,
                )
            )
        else:
            lower = _step_down(LIFESTYLES, life.lifestyle, "comfortable")
            life = replace(life, lifestyle=lower)
            items.append(log_item(turn, "leader_lifestyle_down", None, None, level=lower))
    guard = data.leader.protection(life.protection)
    if guard.cost_cents:
        if guard.cost_cents <= account:
            account -= guard.cost_cents
            entries.append(
                entry(
                    turn,
                    "Family protection",
                    PROTECTION_COST,
                    LEADER_ACCOUNT,
                    guard.cost_cents,
                    CLEAN,
                )
            )
        else:
            lower = _step_down(PROTECTIONS, life.protection, "none")
            life = replace(life, protection=lower)
            items.append(log_item(turn, "leader_protection_down", None, None, level=lower))
    return Paid(life, tuple(entries), tuple(items))


def separation_entry(
    turn: int, data: GameData, balances: LedgerBalances
) -> tuple[LedgerEntry, ...]:
    """The share of the leader's account a partner who leaves takes."""
    share = data.balance.family.separation.share_bp
    amount = max(0, balance_of(balances, LEADER_ACCOUNT)) * share // BP
    if amount <= 0:
        return ()
    return (entry(turn, "Separation", SEPARATION, LEADER_ACCOUNT, amount, CLEAN),)


def estate_out_entry(turn: int, balances: LedgerBalances) -> tuple[LedgerEntry, ...]:
    """The late leader's account leaves the game (a successor who is not their heir)."""
    amount = max(0, balance_of(balances, LEADER_ACCOUNT))
    if amount <= 0:
        return ()
    return (entry(turn, "Estate of the late leader", ESTATE_OUT, LEADER_ACCOUNT, amount, CLEAN),)

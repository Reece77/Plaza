"""The campaign's score (PL-M19 sub-task 6; ADR PL-0018 section 5; spec 3): spec 3's five
parts, clean wealth retained and years since the last case. A pure reading of a state and its
ledger balances, made for the result screens; nothing in the simulation reads it. Every part
uses shown facts: a case the player never discovered does not lower it."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from simcore.kernel.ledger import LedgerBalances, account_balance
from simcore.state import CoreState

from plaza.sim.agency_state import Enforcement
from plaza.sim.books import CLEAN_CASH
from plaza.sim.data_models import GameData
from plaza.sim.fronts import LEADER_ACCOUNT
from plaza.sim.leader.state import Leader
from plaza.sim.legitimacy.config import ScorePart
from plaza.sim.legitimacy.rules import group_value_cents, running_mark
from plaza.sim.state import PLAYER_ORG_ID, SaveInfo
from plaza.sim.territory_state import Territory

SALES: Final = "D4000_sales"
PLAZA_TAX: Final = "D4100_plaza_tax"

type Unit = str  # "cents", "count" or "months"


@dataclass(frozen=True, slots=True)
class ScoreLine:
    key: str
    label: str
    value: int
    unit: Unit
    points: int
    cap: int


@dataclass(frozen=True, slots=True)
class Score:
    total: int
    lines: tuple[ScoreLine, ...]


def part_points(part: ScorePart, value: int) -> int:
    return min(part.cap, max(0, value) * part.points // part.per)


def wealth_retained_cents(state: CoreState, balances: LedgerBalances) -> int:
    """The group's book value, clean cash and the leader's account."""
    cash = account_balance(balances, PLAYER_ORG_ID, CLEAN_CASH)
    account = account_balance(balances, PLAYER_ORG_ID, LEADER_ACCOUNT)
    return max(0, cash) + max(0, account) + group_value_cents(state)


def _played(state: CoreState) -> int:
    """The last month played."""
    ended = state.sub(SaveInfo).ended_turn
    return state.turn - 1 if ended is None else ended


def months_since_last_case(state: CoreState) -> int:
    """Months since the last case the player knew of closed; 0 while one is open; the whole
    campaign when there was none. Rivals' cases are news, not the player's."""
    end, last = _played(state), state.meta.start_turn - 1
    for pc in state.sub(Enforcement).cases:
        if pc.kind == "rival" or not pc.discovered:
            continue
        closed = pc.case.closed_turn
        last = max(last, end if closed is None else closed)
    return max(0, end - last)


def respect(state: CoreState) -> int:
    lives = state.sub(Leader).lives
    if not lives:
        return 0
    return round(max(lives, key=lambda x: (x.since_turn, x.person_id)).respected)


def score(state: CoreState, data: GameData, balances: LedgerBalances) -> Score:
    terms = data.balance.legitimacy.score
    revenue = -sum(account_balance(balances, PLAYER_ORG_ID, c) for c in (SALES, PLAZA_TAX))
    held = sum(1 for h in state.sub(Territory).holds if not h.claim)
    income = running_mark(state.turn, balances)
    rows: tuple[tuple[str, str, int, Unit, ScorePart], ...] = (
        ("revenue", "Revenue, all time", revenue, "cents", terms.revenue),
        ("territory", "Plazas held at the end", held, "count", terms.territory),
        (
            "survival",
            "Months played",
            _played(state) - state.meta.start_turn + 1,
            "months",
            terms.survival,
        ),
        (
            "clean_wealth",
            "Clean income, all time",
            max(0, income.laundered_cents) + max(0, income.lawful_cents),
            "cents",
            terms.clean_wealth,
        ),
        ("legacy", "The leader's respect", respect(state), "count", terms.legacy),
        (
            "wealth_retained",
            "Clean wealth retained",
            wealth_retained_cents(state, balances),
            "cents",
            terms.wealth_retained,
        ),
        (
            "since_last_case",
            "Since the last case",
            months_since_last_case(state),
            "months",
            terms.since_last_case,
        ),
    )
    lines = tuple(
        ScoreLine(key, label, value, unit, part_points(part, value), part.cap)
        for key, label, value, unit, part in rows
    )
    return Score(sum(line.points for line in lines), lines)

"""Holiday: Continue until a date or an interruption (PL-M17; ADR PL-0017 section 9; TST
formulas.md 17.1, PATTERN from TST `backend/tst/sim/holiday.py` at `47e366d9`).

A holiday plays one ordinary Continue a month: the same turn, in its own transaction, as a
press of Continue. After each month, `stop_reason` compares the state before and after it and
names the first interruption, in this order (the brief's question 5):

1. ``game_over``: the campaign ended;
2. ``event``: a critical event, or one at or above the stop severity, arrived;
3. ``proposal``: an owner made a proposal (when `stop_for_approvals`);
4. ``cash``: dirty cash at home fell below `holiday.stop_cash_months` of last month's costs,
   the first time in this holiday;
5. ``case``: a case against the leader or a seat holder moved a stage;
6. ``war``: a war was declared on the organisation;
7. ``council``: the December council opens (when `stop_for_council`);
8. ``end``: the end month was played;
9. ``stopped``: the player pressed Stop.

Pure: it reads two states and the closing balances, and draws nothing.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, Literal

from simcore.events.models import EventsState
from simcore.kernel.calendar import turn_to_ym
from simcore.kernel.ledger import LedgerBalances
from simcore.org.seat_models import LeadershipState
from simcore.state import CoreState

from plaza.sim.agency_state import Enforcement
from plaza.sim.automation.state import Automation
from plaza.sim.books import cash
from plaza.sim.books_state import Books
from plaza.sim.conflict_state import Conflict
from plaza.sim.data_models import GameData
from plaza.sim.state import PLAYER_ORG_ID, is_active
from plaza.sim.structure import root_leader

type StopReason = Literal[
    "game_over", "event", "proposal", "cash", "case", "war", "council", "end", "stopped"
]
SEVERITIES: Final = ("minor", "major", "critical")
DECEMBER: Final = 12  # tunable-exempt: the council's voting month
PERSON: Final = "person"  # a case's kind when it concerns a member


@dataclass(frozen=True, slots=True)
class HolidayPlan:
    """What the player chose, and what the holiday has seen so far."""

    until_turn: int  # the last month it may play
    stop_severity: str = "major"
    stop_for_approvals: bool = True
    stop_for_council: bool = True
    stop_requested: bool = False
    cash_warned: bool = False


def _event(before: CoreState, after: CoreState, plan: HolidayPlan) -> bool:
    seen = {e.id for e in before.sub(EventsState).events}
    floor = SEVERITIES.index(plan.stop_severity)
    for e in after.sub(EventsState).open_events(PLAYER_ORG_ID):
        if e.id in seen:
            continue
        if e.severity == "critical" or SEVERITIES.index(e.severity) >= floor:
            return True
    return False


def _proposal(before: CoreState, after: CoreState) -> bool:
    seen = {p.id for p in before.sub(Automation).proposals}
    return any(p.id not in seen for p in after.sub(Automation).waiting())


def low_cash(after: CoreState, balances: LedgerBalances, data: GameData) -> bool:
    dirty, _clean = cash(balances, PLAYER_ORG_ID)
    costs = after.sub(Books).last_month_costs_cents
    return costs > 0 and dirty < data.balance.holiday.stop_cash_months * costs


def _watched(state: CoreState) -> set[int]:
    """The leader and every seat holder of the organisation."""
    held = {h.person_id for h in state.sub(LeadershipState).holders if h.entity_id == PLAYER_ORG_ID}
    leader = root_leader(state)
    return held if leader is None else held | {leader}


def _case(before: CoreState, after: CoreState) -> bool:
    stages = {c.id: c.case.stage_index for c in before.sub(Enforcement).cases}
    watched = _watched(before) | _watched(after)
    for c in after.sub(Enforcement).cases:
        if not c.discovered or c.kind != PERSON or c.target_id not in watched:
            continue
        if c.case.stage_index != stages.get(c.id, c.case.stage_index):
            return True
    return False


def _war(before: CoreState, after: CoreState) -> bool:
    seen = {w.id for w in before.sub(Conflict).wars}
    return any(w.id not in seen and w.defender == PLAYER_ORG_ID for w in after.sub(Conflict).wars)


def _council(after: CoreState) -> bool:
    _year, month = turn_to_ym(after.turn, after.meta.start_ym)
    return month == DECEMBER


def stop_reason(
    before: CoreState,
    after: CoreState,
    balances: LedgerBalances,
    data: GameData,
    plan: HolidayPlan,
) -> StopReason | None:
    """The first interruption after the month just played, or None to go on."""
    if not is_active(after):
        return "game_over"
    if _event(before, after, plan):
        return "event"
    if plan.stop_for_approvals and _proposal(before, after):
        return "proposal"
    if not plan.cash_warned and low_cash(after, balances, data):
        return "cash"
    if _case(before, after):
        return "case"
    if _war(before, after):
        return "war"
    if plan.stop_for_council and _council(after):
        return "council"
    if after.turn > plan.until_turn:
        return "end"
    if plan.stop_requested:
        return "stopped"
    return None

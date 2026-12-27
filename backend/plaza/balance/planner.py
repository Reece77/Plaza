"""PL-M9c: the budget planner every reference player spends through.

Each month, before the player acts, `plan` splits the dirty cash at home into four tiers, in
order:

1. **pay**: pay owed, then the month's pay bill (members' pay and offers pending);
2. **bills and debts**: loan instalments and producers' bills falling due, then the other
   running costs (last month's dirty costs less its pay);
3. **reserves**: the one-off cost of every site, front or war the player plans to start
   within its reserve horizon;
4. **growth**: what is left above a buffer of `buffer_months` of the monthly costs.

A want (a hire, a site, a front, an import, war spending) is granted only if the growth left
covers its one-off cost plus `buffer_months` of its monthly cost; both are then taken from the
growth left. When the cash at home cannot cover tiers 1 and 2, nothing is granted and the
planner names the spending to shed, in `SHED_ORDER`.

`position_of` reads only shown values: the Books screen's cash, pay owed, loans and the
months-of-cash cost base, the People screen's pay, the recruitment offers and the Imports
panel's bills. Cash away from home (proceeds still in the market) is not counted: payroll
cannot use it until it comes home.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, Literal

from simcore.kernel.ledger import LedgerBalances
from simcore.state import CoreState

from plaza.sim.books import cash
from plaza.sim.books_state import Books
from plaza.sim.data_models import GameData
from plaza.sim.financiers import instalment
from plaza.sim.imports_state import Imports
from plaza.sim.members import Members
from plaza.sim.recruitment import Recruitment
from plaza.sim.state import PLAYER_ORG_ID

MONTHS_PER_YEAR: Final = 12  # tunable-exempt: the calendar

type Shed = Literal["war_spending", "plaza_spending", "laundering", "offers"]

# What a player gives up, in order, when tiers 1 and 2 are more than its cash at home. The
# game has no action that lets a member go (only expulsion of a suspect), so shedding stops at
# withdrawing pending offers. Laundering is paused because it moves dirty cash out of
# payroll's reach.
SHED_ORDER: Final[tuple[Shed, ...]] = ("war_spending", "plaza_spending", "laundering", "offers")


@dataclass(frozen=True, slots=True)
class Policy:
    """A player's settings: how many months of costs it keeps in hand, how far ahead it
    reserves for planned starts. Tunable-exempt: they describe a player, not the game."""

    buffer_months: int
    reserve_months: int
    war_months: int = 0  # months of a planned war's cost held before it starts


@dataclass(frozen=True, slots=True)
class Want:
    """Something a player would spend on. `key` names it for the player; costs in cents."""

    key: str
    one_off_cents: int = 0
    monthly_cents: int = 0


@dataclass(frozen=True, slots=True)
class Position:
    """What the screens show about the organisation's money this month (cents)."""

    dirty_cash: int  # cash at home (D1000), the cash payroll and bills are paid from
    pay_owed: int
    pay_bill: int  # a month: members' pay plus offers pending
    bills_due: int  # loan instalments due and producers' bills owed
    other_costs: int  # a month: last month's dirty costs other than pay


@dataclass(frozen=True, slots=True)
class Budget:
    pay: int  # tier 1
    bills: int  # tier 2
    reserves: int  # tier 3
    buffer: int
    growth: int  # tier 4 before any want
    granted: tuple[str, ...]
    shed: tuple[Shed, ...]

    def grants(self, key: str) -> bool:
        return key in self.granted


def plan(
    position: Position,
    wants: tuple[Want, ...],
    policy: Policy,
    reserves: tuple[Want, ...] = (),
) -> Budget:
    """Grant `wants` in order from what is left after pay, bills, reserves and the buffer.

    A want that does not fit is skipped and later, cheaper wants may still be granted (a
    player lists its wants in its own order of preference)."""
    pay = position.pay_owed + position.pay_bill
    bills = position.bills_due + position.other_costs
    reserve = sum(r.one_off_cents + policy.buffer_months * r.monthly_cents for r in reserves)
    monthly = position.pay_bill + position.other_costs
    buffer = max(0, policy.buffer_months - 1) * monthly  # this month's costs are tiers 1-2
    if position.dirty_cash < pay + bills:
        return Budget(pay, bills, reserve, buffer, 0, (), SHED_ORDER)
    growth = position.dirty_cash - pay - bills - reserve - buffer
    left = growth
    granted: list[str] = []
    for want in wants:
        need = want.one_off_cents + policy.buffer_months * want.monthly_cents
        if need <= left:
            granted.append(want.key)
            left -= need
    return Budget(pay, bills, reserve, buffer, max(growth, 0), tuple(granted), ())


def pay_bill(state: CoreState) -> int:
    """Members' pay a month (the People screen's pay; the leader is not paid) plus the pay of
    offers still pending (Recruitment screen)."""
    members = state.sub(Members)
    total = 0
    for e in members.employments:
        if e.entity_id != PLAYER_ORG_ID or not e.counts_as_staff:
            continue
        person = members.person(e.person_id)
        if person is not None and not person.founding_member:
            total += e.salary_cents
    rec = state.sub(Recruitment)
    total += sum(
        o.salary_cents for o in rec.offers if o.status == "pending" and o.entity_id == PLAYER_ORG_ID
    )
    return total // MONTHS_PER_YEAR


def bills_due(state: CoreState) -> int:
    """Loan instalments due this month (Books screen) and each producer's bill due this month or
    next (Imports panel): a bill is paid whole or not at all, so a player keeps all of it in
    hand a month ahead."""
    books = state.sub(Books)
    rates = {f.id: f.rate_bp for f in books.financiers}
    loans = sum(
        sum(instalment(loan, rates[loan.financier_id]))
        for loan in books.loans
        if loan.status == "open"
    )
    imports = state.sub(Imports)
    producers = sum(p.cents for p in imports.payables if p.due_turn <= state.turn + 1)
    return loans + producers


def interest_added(state: CoreState) -> int:
    """Interest put onto loans last month instead of being paid (the Books screen's missed
    instalments): last month's costs count it, and it took no cash."""
    last = state.turn - 1
    return sum(
        loan.last_interest_cents
        for loan in state.sub(Books).loans
        if loan.last_missed and loan.last_turn == last
    )


def position_of(state: CoreState, balances: LedgerBalances, data: GameData) -> Position:
    """The month's position, from shown values only."""
    del data  # every figure here is read from the state and the books
    books = state.sub(Books)
    dirty, _clean = cash(balances, PLAYER_ORG_ID)
    bill = pay_bill(state)
    return Position(
        dirty_cash=dirty,
        pay_owed=books.pay_owed_cents,
        pay_bill=bill,
        bills_due=bills_due(state),
        other_costs=max(0, books.last_month_costs_cents - bill),
    )

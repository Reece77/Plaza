"""Fronts and laundering (PL-M4; ADR PL-0003; spec 10.2; ADR PL-0008).

**Fronts** are clean-book businesses in held plazas. Each month a front earns its lawful
revenue (its type's revenue with noise) and pays its lawful costs, in the clean book; its
**plausible** capacity is a share of that revenue and its **ceiling** a share of plausible.

**Laundering** (ADR PL-0003 section 2: clean = dirty x (1 - fee) - leakage): a front takes the
dirty cash the player planned for it, up to its ceiling and the dirty cash held. Its fee posts
in the dirty book (`D5910_laundering_fees`), and the rest crosses its type's bridge, arriving
in clean cash less the type's leakage. Nothing here says how; laundering is a verb with numbers.

**Exposure** (0-10,000, stored for PL-M5's heat): laundering above plausible raises it by
`exposure_gain_bp` per plausible's worth of excess; a month at or below plausible lowers it by
`exposure_decay_bp`. **Audits**: the month's chance is the type's `audit_bp` x (1 + exposure);
an audited front pays a penalty in the clean book and takes nothing for some months.

**Theft** (ADR PL-0003 section 5): dirty cash above a floor can be stolen; a share of the
excess is lost.

Draws: each front draws on row 28 `laundering`, key (front_id,), every month whether or not it
launders (revenue noise, then the audit uniform); theft draws on row 39 `theft`, key
(entity_id,), every month whether or not cash is above the floor. No draw depends on play.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace
from typing import Final

from simcore.interfaces import KpiValue
from simcore.kernel.ledger import (
    Chart,
    LedgerBalances,
    LedgerEntry,
    LedgerLine,
    account_balance,
    bridge_transfer,
)
from simcore.kernel.log import LogItem
from simcore.kernel.money import pct_of
from simcore.kernel.rng import RngFactory
from simcore.state import CoreState

from plaza.sim.books import CLEAN, CLEAN_CASH, DIRTY, DIRTY_CASH
from plaza.sim.books_data import BP, FrontType
from plaza.sim.books_state import Books, Front
from plaza.sim.data_models import GameData
from plaza.sim.legitimacy.factors import front_factors
from plaza.sim.research.modifiers import player_factor_bp, scale
from plaza.sim.state import PLAYER_ORG_ID, Organisation
from plaza.sim.supply import log_item

FRONTS: Final = "C1100_fronts"
FRONT_REVENUE: Final = "C4000_front_revenue"
FRONT_COSTS: Final = "C5000_front_costs"
AUDIT_PENALTIES: Final = "C5100_audit_penalties"
LEADER_ACCOUNT: Final = "C1300_leader_account"
LAUNDERING_FEES: Final = "D5910_laundering_fees"
DIRTY_LOSSES: Final = "D5500_losses"
CLEAN_LOSSES: Final = "C5500_losses"
FRONT_DIM: Final = "front"
HUNDRED_K_CENTS: Final = 10_000_000  # tunable-exempt: theft's chance is quoted per $100,000


# --- lookups ------------------------------------------------------------------------------------


def front_type(data: GameData, key: str) -> FrontType:
    found = data.front_types.by_key(key)
    assert found is not None, key
    return found


def fee_bp(data: GameData, state: CoreState, ftype: FrontType) -> int:
    """The front's fee for this organisation: the Accountant pays `accountant_fee_bp` of it
    (spec 2.1; Reece's decision 4). PL-M11: the player's `front.fee` factor scales it."""
    base = ftype.fee_bp
    if state.sub(Organisation).background == "accountant":
        base = ftype.fee_bp * data.balance.books.accountant_fee_bp // BP
    return scale(base, player_factor_bp(state, data, "front.fee"))


def _dims(front_id: int) -> tuple[tuple[str, str], ...]:
    return ((FRONT_DIM, str(front_id)),)


def entry(
    turn: int,
    memo: str,
    debit: str,
    credit: str,
    amount: int,
    book: str,
    dims: tuple[tuple[str, str], ...] = (),
) -> LedgerEntry:
    return LedgerEntry(
        turn,
        PLAYER_ORG_ID,
        memo,
        (LedgerLine(debit, amount, dims=dims), LedgerLine(credit, -amount, dims=dims)),
        book=book,
    )


# --- the transfer ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Transfer:
    """One laundering transfer: dirty cash `taken`, its `fee`, the `sent` amount that crosses
    the bridge, the `leaked` part, and what `arrived` in clean cash (taken - fee - leaked)."""

    taken: int
    fee: int
    sent: int
    leaked: int
    entries: tuple[LedgerEntry, ...]

    @property
    def arrived(self) -> int:
        return self.sent - self.leaked


NO_TRANSFER: Final = Transfer(0, 0, 0, 0, ())


def launder(
    chart: Chart, turn: int, ftype: FrontType, taken: int, fee: int, memo: str, link: str, fid: int
) -> Transfer:
    """Dirty cash `taken` through the type's bridge, the fee first (dirty book), the rest across
    (sim-core's `bridge_transfer`, its leakage the type's)."""
    if taken <= 0:
        return NO_TRANSFER
    sent = taken - fee
    entries: list[LedgerEntry] = []
    if fee > 0:
        entries.append(entry(turn, memo, LAUNDERING_FEES, DIRTY_CASH, fee, DIRTY, _dims(fid)))
    leaked = 0
    if sent > 0:
        t = bridge_transfer(
            chart,
            ftype.bridge,
            turn=turn,
            entity_id=PLAYER_ORG_ID,
            memo=memo,
            amount=sent,
            link=link,
        )
        entries += [t.sent, t.received]
        leaked = t.leaked
    return Transfer(taken, fee, max(0, sent), leaked, tuple(entries))


def arrives(sent: int, leakage_bp: int) -> int:
    """What crosses a bridge of this leakage when `sent` is sent (sim-core's rounding)."""
    return sent - pct_of(sent, leakage_bp)


def dirty_for_clean(needed: int, fee: int, leakage_bp: int) -> tuple[int, int]:
    """The least dirty cash, and the amount sent across, so that at least `needed` arrives:
    `sent` is the least whose arrival covers `needed`, and the dirty cash is the least whose
    fee leaves `sent`."""
    if needed <= 0:
        return 0, 0
    sent = -(-needed * BP // (BP - leakage_bp))
    while arrives(sent, leakage_bp) < needed:
        sent += 1
    while sent > 1 and arrives(sent - 1, leakage_bp) >= needed:
        sent -= 1
    dirty = -(-sent * BP // (BP - fee))
    while dirty - dirty * fee // BP < sent:
        dirty += 1
    return dirty, sent


# --- New game ---------------------------------------------------------------------------------


def background_front(state: CoreState, data: GameData, home_plaza_id: int) -> tuple[Front, ...]:
    """The front a background starts with, free (spec 2.1; Reece's decision 4)."""
    key = data.balance.books.background_front.get(state.sub(Organisation).background)
    if key is None:
        return ()
    return (
        Front(id=1, type=key, plaza_id=home_plaza_id, opened_turn=state.turn, book_value_cents=0),
    )


# --- the laundering month ---------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class BooksMonth:
    state: CoreState
    entries: tuple[LedgerEntry, ...]
    log: tuple[LogItem, ...]
    dirty_cash: int  # what is left after the step


def plausible_cents(ftype: FrontType, revenue: int) -> int:
    return revenue * ftype.plausible_bp // BP


def ceiling_cents(ftype: FrontType, plausible: int) -> int:
    return plausible * ftype.ceiling_bp // BP


def exposure_delta_bp(data: GameData, taken: int, plausible: int, research_bp: int = BP) -> int:
    """Gain per plausible's worth above plausible; decay at or below it. `research_bp`
    (PL-M11): the player's `front.exposure_gain` factor on a gain, untouched at 10,000."""
    terms = data.balance.books
    excess = taken - plausible
    if excess <= 0:
        return -terms.exposure_decay_bp
    if plausible <= 0:
        return scale(terms.exposure_gain_bp, research_bp)
    return scale(terms.exposure_gain_bp * excess // plausible, research_bp)


def audit_chance_bp(ftype: FrontType, exposure_bp: int) -> int:
    return min(BP, ftype.audit_bp * (BP + exposure_bp) // BP)


def fronts_month(
    state: CoreState, rng: RngFactory, data: GameData, chart: Chart, dirty_cash: int
) -> BooksMonth:
    """Each front in id order: revenue and costs, the transfer, exposure, the audit."""
    terms = data.balance.books
    books = state.sub(Books)
    turn = state.turn
    entries: list[LedgerEntry] = []
    logs: list[LogItem] = []
    cash = dirty_cash
    r_exposure = player_factor_bp(state, data, "front.exposure_gain")  # PL-M11
    for front in books.fronts:
        ftype = front_type(data, front.type)
        gen = rng.stream(turn, "laundering", front.id)
        noise = round(float(gen.normal(0.0, ftype.revenue_noise_sd_bp)))
        u = float(gen.random())
        dims = _dims(front.id)
        group = front_factors(state, data.balance.legitimacy, front.id)  # PL-M19
        revenue = max(0, scale(ftype.revenue_cents, group.revenue_bp) * (BP + noise) // BP)
        costs = revenue * ftype.cost_bp // BP
        if revenue > 0:
            entries.append(
                entry(turn, "Front revenue", CLEAN_CASH, FRONT_REVENUE, revenue, CLEAN, dims)
            )
        if costs > 0:
            entries.append(entry(turn, "Front costs", FRONT_COSTS, CLEAN_CASH, costs, CLEAN, dims))
        plausible = plausible_cents(ftype, revenue)
        ceiling = ceiling_cents(ftype, plausible)
        frozen = turn < front.frozen_until
        available = max(0, cash)
        taken = 0 if frozen else min(front.planned_cents, ceiling, available)
        fee = taken * fee_bp(data, state, ftype) // BP
        t = launder(
            chart, turn, ftype, taken, fee, "Laundering", f"launder-{turn}-{front.id}", front.id
        )
        entries += t.entries
        cash -= t.taken
        delta = exposure_delta_bp(data, taken, plausible, r_exposure)
        exposure = min(BP, max(0, front.exposure_bp + delta))
        chance = min(BP, scale(audit_chance_bp(ftype, exposure), group.audit_bp))
        examined = u * BP < chance
        audited = u * BP < chance * group.finding_bp / BP  # PL-M19: a clean record finds less
        if examined and not audited:
            logs.append(log_item(turn, "front_audit_clear", "front", front.id, front=front.id))
        penalty = 0
        frozen_until = front.frozen_until
        if audited:
            penalty = revenue * terms.audit_penalty_bp // BP
            if penalty > 0:
                entries.append(
                    entry(turn, "Audit penalty", AUDIT_PENALTIES, CLEAN_CASH, penalty, CLEAN, dims)
                )
            frozen_until = turn + 1 + terms.audit_frozen_months
            logs.append(
                log_item(turn, "front_audited", "front", front.id, front=front.id, penalty=penalty)
            )
        books = books.put_front(
            replace(
                front,
                exposure_bp=exposure,
                frozen_until=frozen_until,
                last_turn=turn,
                last_revenue_cents=revenue,
                last_revenue_noise_bp=noise,
                last_costs_cents=costs,
                last_plausible_cents=plausible,
                last_ceiling_cents=ceiling,
                last_available_cents=0 if frozen else available,
                last_taken_cents=t.taken,
                last_fee_cents=t.fee,
                last_leakage_cents=t.leaked,
                last_arrived_cents=t.arrived,
                last_exposure_delta_bp=exposure - front.exposure_bp,
                last_audit_chance_bp=chance,
                last_audited=audited,
                last_penalty_cents=penalty,
            )
        )
    return BooksMonth(state.with_sub(books), tuple(entries), tuple(logs), cash)


def theft_chance_bp(data: GameData, dirty_cash: int, research_bp: int = BP) -> int:
    """`research_bp` (PL-M11): the player's `books.theft` factor, untouched at 10,000."""
    terms = data.balance.books.theft
    excess = max(0, dirty_cash - terms.floor_cents)
    return min(terms.cap_bp, scale(terms.bp_per_100k * excess // HUNDRED_K_CENTS, research_bp))


def theft_month(state: CoreState, rng: RngFactory, data: GameData, dirty_cash: int) -> BooksMonth:
    """One draw a month (row 39 `theft`): with the month's chance, a share of the dirty cash
    above the floor is lost (`D5500_losses`), logged as an outcome."""
    terms = data.balance.books.theft
    turn = state.turn
    u = float(rng.stream(turn, "theft", PLAYER_ORG_ID).random())
    chance = theft_chance_bp(data, dirty_cash, player_factor_bp(state, data, "books.theft"))
    excess = max(0, dirty_cash - terms.floor_cents)
    stolen = excess * terms.share_bp // BP if u * BP < chance else 0
    books = state.sub(Books)
    entries: tuple[LedgerEntry, ...] = ()
    logs: tuple[LogItem, ...] = ()
    if stolen > 0:
        entries = (entry(turn, "Dirty cash lost", DIRTY_LOSSES, DIRTY_CASH, stolen, DIRTY),)
        logs = (log_item(turn, "cash_stolen", "books", PLAYER_ORG_ID, amount=stolen),)
    books = replace(
        books, last_theft_turn=turn, last_theft_chance_bp=chance, last_theft_cents=stolen
    )
    return BooksMonth(state.with_sub(books), entries, logs, dirty_cash - stolen)


# --- seizure, a hook for PL-M5 (ADR PL-0003 section 4) -------------------------------------------


def balance_of(balances: LedgerBalances, code: str) -> int:
    return account_balance(balances, PLAYER_ORG_ID, code)


# --- KPIs ---------------------------------------------------------------------------------------

LAUNDERED_KPI: Final = "laundered_cents"
CAPACITY_KPI: Final = "laundering_capacity_cents"
CAPACITY_USED_KPI: Final = "capacity_used_bp"
FEES_LEAKAGE_KPI: Final = "fees_and_leakage_cents"
FRONT_REVENUE_KPI: Final = "front_revenue_cents"
DEBT_KPI: Final = "debt_cents"
PAY_OWED_KPI: Final = "pay_owed_cents"
LEADER_WEALTH_KPI: Final = "leader_wealth_cents"
THEFT_KPI: Final = "theft_cents"
FRONTS_KPI: Final = "fronts"
MONTHS_OF_CASH_KPI: Final = "months_of_cash_tenths"
TENTHS: Final = 10  # tunable-exempt: months of cash are shown to one decimal


def months_of_cash_tenths(dirty_cash: int, month_costs: int) -> int | None:
    """Dirty cash over the last month's dirty costs, in tenths of a month (rounded down);
    None with no costs."""
    if month_costs <= 0:
        return None
    return max(0, dirty_cash) * TENTHS // month_costs


def capacity_used_bp(laundered: int, capacity: int) -> int:
    return laundered * BP // capacity if capacity > 0 else 0


class BooksKpis:
    """A `LedgerKpiProvider` (sim-core 0.4): the month's laundering, capacity and its use, fees
    and leakage, front revenue, debt, pay owed, the leader's account and theft."""

    key = "books"

    def ledger_kpis(
        self, state: CoreState, entity_id: int, balances: LedgerBalances
    ) -> Mapping[str, KpiValue]:
        books = state.sub(Books)
        turn = state.turn
        this = [f for f in books.fronts if f.last_turn == turn]
        laundered = sum(f.last_taken_cents for f in this)
        capacity = sum(f.last_ceiling_cents for f in this)
        return {
            LAUNDERED_KPI: laundered,
            CAPACITY_KPI: capacity,
            CAPACITY_USED_KPI: capacity_used_bp(laundered, capacity),
            FEES_LEAKAGE_KPI: sum(f.last_fee_cents + f.last_leakage_cents for f in this),
            FRONT_REVENUE_KPI: sum(f.last_revenue_cents for f in this),
            DEBT_KPI: books.debt_cents,
            PAY_OWED_KPI: books.pay_owed_cents,
            LEADER_WEALTH_KPI: account_balance(balances, entity_id, LEADER_ACCOUNT),
            THEFT_KPI: books.last_theft_cents if books.last_theft_turn == turn else 0,
            FRONTS_KPI: len(books.fronts),
            MONTHS_OF_CASH_KPI: months_of_cash_tenths(
                account_balance(balances, entity_id, DIRTY_CASH), books.last_month_costs_cents
            ),
        }

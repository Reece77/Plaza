"""What the player sees of the two books (PL-M4 sub-tasks 12 and 14; spec 10, 17; SC-0008).

Both books are the organisation's own and are shown exactly: every declared account's balance,
by book and type. Fronts, loans and pay owed are shown exactly too. A financier is shown by its
name, rate, limit, term and its record (loans made and repaid, instalments missed, defaults)
and whether it will lend; its patience is a hidden value and no view carries it (each
financier view is declared with `@view(source=Financier)`).

Explain is built from the numbers the books phase records, and every term is a displayed value
(the front type's published rates, last month's revenue, the amounts taken, fee, leakage and
arrived), so it reveals nothing hidden. Values are cents or basis points.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, Literal

from simcore.kernel.hidden import view
from simcore.kernel.ledger import LedgerBalances, account_balance
from simcore.state import CoreState

from plaza.sim.books import CLEAN_CASH, DIRTY_CASH
from plaza.sim.books_actions import standard_ceiling_cents
from plaza.sim.books_state import NEVER, Books, Financier, Front, Loan, LoanStatus
from plaza.sim.data_models import GameData
from plaza.sim.errors import BooksRuleError, FrontNotFoundError, LoanNotFoundError
from plaza.sim.financiers import instalment, owed_to, rate_bp_of, refuses
from plaza.sim.fronts import (
    LEADER_ACCOUNT,
    capacity_used_bp,
    fee_bp,
    front_type,
    months_of_cash_tenths,
    theft_chance_bp,
)
from plaza.sim.inventory import holdings, money_text
from plaza.sim.member_views import full_name
from plaza.sim.members import Members
from plaza.sim.research.modifiers import player_factor_bp, research_parts
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.territory import plaza_by_id
from plaza.sim.territory_state import Territory

type Unit = Literal["bp", "cents", "count"]
type ExposureBand = Literal["low", "raised", "high", "severe"]
# The exposure bands' lower bounds in basis points: they only name the stored value (PL-M5's
# input) for the screen.
EXPOSURE_BANDS: Final[tuple[tuple[int, ExposureBand], ...]] = (
    (7_500, "severe"),
    (5_000, "high"),
    (2_500, "raised"),
    (0, "low"),
)
ACCOUNT_TYPES: Final = ("asset", "liability", "equity", "income", "cost")


def exposure_band(exposure_bp: int) -> ExposureBand:
    return next(band for floor, band in EXPOSURE_BANDS if exposure_bp >= floor)


# --- the books -------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class AccountView:
    code: str
    name: str
    type: str
    book: str
    balance_cents: int  # debit positive, as posted


@dataclass(frozen=True, slots=True)
class BookView:
    book: Literal["dirty", "clean"]
    accounts: tuple[AccountView, ...]  # in the chart's order, grouped by type
    cash_cents: int
    type_totals: tuple[tuple[str, int], ...]  # each account type present, with its total


@dataclass(frozen=True, slots=True)
class FrontView:
    id: int
    type: str
    type_name: str
    plaza_id: int
    plaza_name: str
    opened_turn: int
    book_value_cents: int
    planned_cents: int
    max_planned_cents: int  # what `set_laundering` may plan (the ceiling at standard revenue)
    fee_bp: int  # the fee this organisation pays (after any discount)
    leakage_bp: int
    frozen: bool
    frozen_until: int | None
    exposure_bp: int
    exposure_band: ExposureBand
    worked: bool  # whether the last month played ran this front
    revenue_cents: int
    costs_cents: int
    plausible_cents: int
    ceiling_cents: int
    taken_cents: int
    fee_cents: int
    leakage_cents: int
    arrived_cents: int
    capacity_used_bp: int
    exposure_delta_bp: int
    audit_chance_bp: int
    audited: bool
    penalty_cents: int


@dataclass(frozen=True, slots=True)
class FrontTypeView:
    key: str
    name: str
    description: str
    price_cents: int
    revenue_cents: int
    plausible_bp: int
    ceiling_bp: int
    fee_bp: int  # what this organisation would pay
    leakage_bp: int
    audit_bp: int
    max_planned_cents: int
    zones: tuple[str, ...]
    plaza_ids: tuple[int, ...]  # held plazas (not claims) where one may open


@view(source=Financier)
@dataclass(frozen=True, slots=True)
class FinancierView:
    id: int
    name: str
    rate_bp: int
    limit_cents: int
    term_months: int
    owed_cents: int
    room_cents: int  # what it would still lend, 0 when it refuses
    will_lend: bool
    loans_made: int
    loans_repaid: int
    missed: int
    defaults: int
    last_default_turn: int | None


@dataclass(frozen=True, slots=True)
class LoanView:
    id: int
    financier_id: int
    financier_name: str
    opened_turn: int
    principal_cents: int
    outstanding_cents: int
    principal_share_cents: int
    months_left: int
    status: LoanStatus
    missed_in_row: int
    rate_bp: int
    next_principal_cents: int  # the next instalment, if the rate holds
    next_interest_cents: int
    last_turn: int | None
    last_principal_cents: int
    last_interest_cents: int
    last_missed: bool


@dataclass(frozen=True, slots=True)
class PayOwedView:
    person_id: int
    name: str
    owed_cents: int
    months_owed: int


@dataclass(frozen=True, slots=True)
class CourtRecordView:
    id: int
    turn: int
    kind: str
    target: int
    amount_cents: int


@dataclass(frozen=True, slots=True)
class BooksView:
    dirty: BookView
    clean: BookView
    leader_account_cents: int
    fronts: tuple[FrontView, ...]
    front_types: tuple[FrontTypeView, ...]
    laundered_cents: int
    capacity_cents: int
    capacity_used_bp: int
    fees_and_leakage_cents: int
    financiers: tuple[FinancierView, ...]
    loans: tuple[LoanView, ...]
    debt_cents: int
    pay_owed: tuple[PayOwedView, ...]
    pay_owed_cents: int
    theft_chance_bp: int  # this month's chance on the dirty cash now held
    last_theft_cents: int
    last_theft_turn: int | None
    months_of_cash_tenths: int | None
    court_records: tuple[CourtRecordView, ...]


def _turn_or_none(turn: int) -> int | None:
    return None if turn == NEVER else turn


def _book(data: GameData, balances: LedgerBalances, book: Literal["dirty", "clean"]) -> BookView:
    accounts = sorted(
        (a for a in data.accounts.accounts if a.book == book),
        key=lambda a: (ACCOUNT_TYPES.index(a.type), a.code),
    )
    cash = DIRTY_CASH if book == "dirty" else CLEAN_CASH
    views = tuple(
        AccountView(
            a.code, a.name, a.type, a.book, account_balance(balances, PLAYER_ORG_ID, a.code)
        )
        for a in accounts
    )
    totals = tuple(
        (t, sum(v.balance_cents for v in views if v.type == t))
        for t in ACCOUNT_TYPES
        if any(v.type == t for v in views)
    )
    return BookView(book, views, account_balance(balances, PLAYER_ORG_ID, cash), totals)


def front_view(state: CoreState, data: GameData, front: Front, shown_turn: int) -> FrontView:
    ftype = front_type(data, front.type)
    plaza = plaza_by_id(data, front.plaza_id)
    worked = front.last_turn == shown_turn and front.last_turn != NEVER
    frozen = state.turn < front.frozen_until
    return FrontView(
        id=front.id,
        type=ftype.key,
        type_name=ftype.name,
        plaza_id=front.plaza_id,
        plaza_name=plaza.name if plaza else str(front.plaza_id),
        opened_turn=front.opened_turn,
        book_value_cents=front.book_value_cents,
        planned_cents=front.planned_cents,
        max_planned_cents=standard_ceiling_cents(ftype),
        fee_bp=fee_bp(data, state, ftype),
        leakage_bp=ftype.leakage_bp,
        frozen=frozen,
        frozen_until=front.frozen_until if frozen else None,
        exposure_bp=front.exposure_bp,
        exposure_band=exposure_band(front.exposure_bp),
        worked=worked,
        revenue_cents=front.last_revenue_cents if worked else 0,
        costs_cents=front.last_costs_cents if worked else 0,
        plausible_cents=front.last_plausible_cents if worked else 0,
        ceiling_cents=front.last_ceiling_cents if worked else 0,
        taken_cents=front.last_taken_cents if worked else 0,
        fee_cents=front.last_fee_cents if worked else 0,
        leakage_cents=front.last_leakage_cents if worked else 0,
        arrived_cents=front.last_arrived_cents if worked else 0,
        capacity_used_bp=(
            capacity_used_bp(front.last_taken_cents, front.last_ceiling_cents) if worked else 0
        ),
        exposure_delta_bp=front.last_exposure_delta_bp if worked else 0,
        audit_chance_bp=front.last_audit_chance_bp if worked else 0,
        audited=front.last_audited if worked else False,
        penalty_cents=front.last_penalty_cents if worked else 0,
    )


def front_type_views(state: CoreState, data: GameData) -> tuple[FrontTypeView, ...]:
    territory = state.sub(Territory)
    open_now = {(f.type, f.plaza_id) for f in state.sub(Books).fronts}  # PL-M19: one a plaza
    held = [
        p for p in data.plazas.plazas if (h := territory.hold(p.id)) is not None and not h.claim
    ]
    return tuple(
        FrontTypeView(
            key=t.key,
            name=t.name,
            description=t.description,
            price_cents=t.price_cents,
            revenue_cents=t.revenue_cents,
            plausible_bp=t.plausible_bp,
            ceiling_bp=t.ceiling_bp,
            fee_bp=fee_bp(data, state, t),
            leakage_bp=t.leakage_bp,
            audit_bp=t.audit_bp,
            max_planned_cents=standard_ceiling_cents(t),
            zones=tuple(t.zones),
            plaza_ids=tuple(
                p.id for p in held if p.zone in t.zones and (t.key, p.id) not in open_now
            ),
        )
        for t in data.front_types.types
    )


def financier_view(data: GameData, books: Books, f: Financier, turn: int) -> FinancierView:
    owed = owed_to(books, f.id)
    lends = not refuses(data, f, turn)
    return FinancierView(
        id=f.id,
        name=f.name,
        rate_bp=f.rate_bp,
        limit_cents=f.limit_cents,
        term_months=f.term_months,
        owed_cents=owed,
        room_cents=max(0, f.limit_cents - owed) if lends else 0,
        will_lend=lends,
        loans_made=f.loans_made,
        loans_repaid=f.loans_repaid,
        missed=f.missed,
        defaults=f.defaults,
        last_default_turn=_turn_or_none(f.last_default_turn),
    )


def loan_view(state: CoreState, data: GameData, books: Books, loan: Loan) -> LoanView:
    financier = books.financier(loan.financier_id)
    rate = rate_bp_of(state, data, financier.rate_bp) if financier else 0
    principal, interest = (0, 0) if loan.status == "repaid" else instalment(loan, rate)
    return LoanView(
        id=loan.id,
        financier_id=loan.financier_id,
        financier_name=financier.name if financier else str(loan.financier_id),
        opened_turn=loan.opened_turn,
        principal_cents=loan.principal_cents,
        outstanding_cents=loan.outstanding_cents,
        principal_share_cents=loan.principal_share_cents,
        months_left=loan.months_left,
        status=loan.status,
        missed_in_row=loan.missed_in_row,
        rate_bp=rate,
        next_principal_cents=principal,
        next_interest_cents=interest,
        last_turn=_turn_or_none(loan.last_turn),
        last_principal_cents=loan.last_principal_cents,
        last_interest_cents=loan.last_interest_cents,
        last_missed=loan.last_missed,
    )


def books_view(
    state: CoreState, data: GameData, balances: LedgerBalances, shown_turn: int
) -> BooksView:
    """Both books side by side and everything the Books screen lists. `shown_turn` is the
    last month played (the fronts' `last_*` values belong to it)."""
    books = state.sub(Books)
    members = state.sub(Members)
    fronts = tuple(front_view(state, data, f, shown_turn) for f in books.fronts)
    worked = [f for f in fronts if f.worked]
    laundered = sum(f.taken_cents for f in worked)
    capacity = sum(f.ceiling_cents for f in worked)
    dirty_cash = account_balance(balances, PLAYER_ORG_ID, DIRTY_CASH)
    owed = []
    for o in books.owed:
        person = members.person(o.person_id)
        owed.append(
            PayOwedView(
                o.person_id,
                full_name(person) if person else str(o.person_id),
                o.owed_cents,
                o.months_owed,
            )
        )
    return BooksView(
        dirty=_book(data, balances, "dirty"),
        clean=_book(data, balances, "clean"),
        leader_account_cents=account_balance(balances, PLAYER_ORG_ID, LEADER_ACCOUNT),
        fronts=fronts,
        front_types=front_type_views(state, data),
        laundered_cents=laundered,
        capacity_cents=capacity,
        capacity_used_bp=capacity_used_bp(laundered, capacity),
        fees_and_leakage_cents=sum(f.fee_cents + f.leakage_cents for f in worked),
        financiers=tuple(financier_view(data, books, f, state.turn) for f in books.financiers),
        loans=tuple(loan_view(state, data, books, ln) for ln in books.loans),
        debt_cents=books.debt_cents,
        pay_owed=tuple(owed),
        pay_owed_cents=books.pay_owed_cents,
        theft_chance_bp=theft_chance_bp(
            data, dirty_cash, player_factor_bp(state, data, "books.theft")
        ),
        last_theft_cents=books.last_theft_cents,
        last_theft_turn=_turn_or_none(books.last_theft_turn),
        months_of_cash_tenths=months_of_cash_tenths(dirty_cash, books.last_month_costs_cents),
        court_records=tuple(
            CourtRecordView(r.id, r.turn, r.kind, r.target, r.amount_cents)
            for r in books.court_records
        ),
    )


# --- Explain -----------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class BooksExplainLine:
    label: str
    value: int
    unit: Unit


@dataclass(frozen=True, slots=True)
class BooksExplain:
    """`how` says how `lines` give `total`: `add` (they sum to it) or `subtract` (the first
    line less the others). `notes` are shown beside them and are not part of the sum."""

    subject: str
    kind: Literal["laundering", "exposure", "instalment", "pay_owed", "inventory"]
    total: int
    unit: Unit
    how: Literal["add", "subtract"]
    lines: tuple[BooksExplainLine, ...]
    notes: tuple[BooksExplainLine, ...]


def _front(state: CoreState, front_id: int) -> Front:
    front = state.sub(Books).front(front_id)
    if front is None:
        raise FrontNotFoundError(f"no front {front_id}")
    return front


def _subject(data: GameData, front: Front) -> str:
    plaza = plaza_by_id(data, front.plaza_id)
    name = front_type(data, front.type).name
    return f"{name} front in {plaza.name if plaza else front.plaza_id}"


def explain_laundering(state: CoreState, data: GameData, front_id: int) -> BooksExplain:
    """Last month's transfer: the dirty cash taken, less the fee and the leakage, is what
    arrived in clean cash. The notes say why the amount taken was what it was."""
    front = _front(state, front_id)
    ftype = front_type(data, front.type)
    lines = (
        BooksExplainLine("Dirty cash taken", front.last_taken_cents, "cents"),
        BooksExplainLine("Laundering fee (stays in the dirty book)", front.last_fee_cents, "cents"),
        BooksExplainLine("Leakage", front.last_leakage_cents, "cents"),
    )
    notes = (
        BooksExplainLine("Planned a month", front.planned_cents, "cents"),
        BooksExplainLine("Lawful revenue last month", front.last_revenue_cents, "cents"),
        BooksExplainLine("Plausible share of revenue", ftype.plausible_bp, "bp"),
        BooksExplainLine("Plausible amount", front.last_plausible_cents, "cents"),
        BooksExplainLine("Ceiling, as a share of plausible", ftype.ceiling_bp, "bp"),
        BooksExplainLine("Ceiling", front.last_ceiling_cents, "cents"),
        BooksExplainLine("Dirty cash available", front.last_available_cents, "cents"),
        BooksExplainLine("Fee rate", fee_bp(data, state, ftype), "bp"),
        *(  # PL-M11
            BooksExplainLine(label, bp, "bp")
            for label, bp in research_parts(state, data, "front.fee")
        ),
        BooksExplainLine("Leakage rate", ftype.leakage_bp, "bp"),
        BooksExplainLine(
            "Capacity used",
            capacity_used_bp(front.last_taken_cents, front.last_ceiling_cents),
            "bp",
        ),
    )
    return BooksExplain(
        _subject(data, front),
        "laundering",
        front.last_arrived_cents,
        "cents",
        "subtract",
        lines,
        notes,
    )


def explain_exposure(state: CoreState, data: GameData, front_id: int) -> BooksExplain:
    """The front's exposure: where it stood before last month, and last month's change (a
    gain for each plausible amount's worth taken above plausible, else the decay)."""
    front = _front(state, front_id)
    ftype = front_type(data, front.type)
    terms = data.balance.books
    before = front.exposure_bp - front.last_exposure_delta_bp
    excess = max(0, front.last_taken_cents - front.last_plausible_cents)
    lines = (
        BooksExplainLine("Exposure before last month", before, "bp"),
        BooksExplainLine(
            "Gain above plausible" if excess > 0 else "Decay at or below plausible",
            front.last_exposure_delta_bp,
            "bp",
        ),
    )
    notes = (
        BooksExplainLine("Dirty cash taken", front.last_taken_cents, "cents"),
        BooksExplainLine("Plausible amount", front.last_plausible_cents, "cents"),
        BooksExplainLine("Taken above plausible", excess, "cents"),
        BooksExplainLine("Gain per plausible amount above it", terms.exposure_gain_bp, "bp"),
        BooksExplainLine("Decay a month", terms.exposure_decay_bp, "bp"),
        BooksExplainLine("Audit chance a month at no exposure", ftype.audit_bp, "bp"),
        BooksExplainLine("Audit chance last month", front.last_audit_chance_bp, "bp"),
    )
    return BooksExplain(
        _subject(data, front), "exposure", front.exposure_bp, "bp", "add", lines, notes
    )


def explain_instalment(state: CoreState, data: GameData, loan_id: int) -> BooksExplain:
    """A loan's last instalment: the principal and interest paid, or, when missed, the
    interest added to what is owed. The notes carry the loan and its financier's record."""
    books = state.sub(Books)
    loan = books.loan(loan_id)
    if loan is None:
        raise LoanNotFoundError(f"no loan {loan_id}")
    financier = books.financier(loan.financier_id)
    if financier is None:  # pragma: no cover - a loan always has its financier
        raise BooksRuleError(f"loan {loan_id} has no financier")
    lines: tuple[BooksExplainLine, ...]
    if loan.last_missed:
        lines = (
            BooksExplainLine(
                "Interest added to the loan (missed)", loan.last_interest_cents, "cents"
            ),
        )
    else:
        lines = (
            BooksExplainLine("Principal paid", loan.last_principal_cents, "cents"),
            BooksExplainLine("Interest paid", loan.last_interest_cents, "cents"),
        )
    notes = (
        BooksExplainLine("Borrowed", loan.principal_cents, "cents"),
        BooksExplainLine("Outstanding", loan.outstanding_cents, "cents"),
        BooksExplainLine("Principal share a month", loan.principal_share_cents, "cents"),
        BooksExplainLine("Rate a month", rate_bp_of(state, data, financier.rate_bp), "bp"),
        *(  # PL-M11
            BooksExplainLine(label, bp, "bp")
            for label, bp in research_parts(state, data, "financier.rate")
        ),
        BooksExplainLine("Months left", loan.months_left, "count"),
        BooksExplainLine("Missed in a row", loan.missed_in_row, "count"),
        BooksExplainLine(f"{financier.name}: loans made", financier.loans_made, "count"),
        BooksExplainLine(f"{financier.name}: loans repaid", financier.loans_repaid, "count"),
        BooksExplainLine(f"{financier.name}: instalments missed", financier.missed, "count"),
        BooksExplainLine(f"{financier.name}: defaults", financier.defaults, "count"),
    )
    return BooksExplain(
        f"Loan {loan.id} from {financier.name}",
        "instalment",
        sum(x.value for x in lines),
        "cents",
        "add",
        lines,
        notes,
    )


def explain_pay_owed(state: CoreState) -> BooksExplain:
    """Pay owed, by member."""
    books = state.sub(Books)
    members = state.sub(Members)
    lines = []
    for o in books.owed:
        person = members.person(o.person_id)
        name = full_name(person) if person else str(o.person_id)
        lines.append(BooksExplainLine(f"{name} ({o.months_owed} months)", o.owed_cents, "cents"))
    return BooksExplain(
        "Pay owed to members",
        "pay_owed",
        books.pay_owed_cents,
        "cents",
        "add",
        tuple(lines),
        (),
    )


def explain_inventory(state: CoreState, data: GameData) -> BooksExplain:
    """PL-M10c: product inventory, by product: the lots owned at their mean cost a lot, which
    sum to `D1100_product_inventory` as the month's end set it."""
    lines = []
    for h in holdings(state):
        product = data.products.product(h.product)
        name = product.name if product else h.product
        label = f"{name}: {h.lots:,} lots at {money_text(h.cost_cents)} a lot"
        lines.append(BooksExplainLine(label, h.value_cents, "cents"))
    return BooksExplain(
        "Product inventory at mean cost",
        "inventory",
        sum(x.value for x in lines),
        "cents",
        "add",
        tuple(lines),
        (),
    )

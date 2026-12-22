"""The books API (PL-M4 sub-task 14): both books side by side, fronts, laundering capacity and
its use, financiers and loans, pay owed and the leader's account; Explain on any declared
account, a front's laundering and exposure, a loan's instalment and pay owed; the books
actions' request bodies, and the inbox lines the books write.

Responses are built only from `plaza.sim.books_views` (SC-0008): a financier's patience is
hidden and appears in no response.
"""

from __future__ import annotations

from typing import Any, Final, Literal

from fastapi import APIRouter
from pydantic import BaseModel
from simcore.kernel.calendar import format_turn

from plaza import loader
from plaza.config import get_settings
from plaza.db import saves
from plaza.sim import books_actions as acts
from plaza.sim.books_views import (
    BooksExplain,
    BookView,
    FrontView,
    books_view,
    explain_exposure,
    explain_instalment,
    explain_inventory,
    explain_laundering,
    explain_pay_owed,
)
from plaza.sim.errors import UnknownKpiError

# The inbox lines the books write, in Plaza's words: outcomes only (ADR PL-0008 section 4).
TEMPLATES: Final[dict[str, str]] = {
    "front_bought": "A {front} front opened in {plaza}.",
    "front_sold": "Front {front} was sold.",
    "front_audited": "Front {front} was audited: a penalty was paid and its laundering is frozen.",
    "cash_stolen": "Dirty cash held in quantity was lost to theft.",
    "loan_taken": "{financier} advanced a loan.",
    "instalment_missed": "An instalment to {financier} was missed.",
    "loan_defaulted": "The loan from {financier} is in default.",
    "pay_missed": "{members} member(s) were not paid in full this month.",
    "cash_seized": "Dirty cash was seized.",
    "clean_cash_seized": "Clean cash was seized by court order.",
    "front_seized": "Front {front} was seized by court order.",
    "product_seized": "Product was seized: {lots} lots{worth}.",
    "costs_unpaid": "Dirty cash ran out: {items} {what} cost(s) went unpaid this month.",
    "pay_settled_on_leaving": "Members who left: {paid} paid what they were owed, {written_off}"
    " written off for want of dirty cash.",
}

type Unit = Literal["bp", "cents", "count"]


class AccountOut(BaseModel):
    code: str
    name: str
    type: str
    balance_cents: int


class TypeTotalOut(BaseModel):
    type: str
    total_cents: int


class BookOut(BaseModel):
    book: Literal["dirty", "clean"]
    accounts: list[AccountOut]
    cash_cents: int
    type_totals: list[TypeTotalOut]  # each account type present, in the chart's order


class FrontOut(BaseModel):
    id: int
    type: str
    type_name: str
    plaza_id: int
    plaza_name: str
    opened_turn: int
    opened_label: str
    book_value_cents: int
    planned_cents: int
    max_planned_cents: int
    fee_bp: int
    leakage_bp: int
    frozen: bool
    frozen_until_label: str | None
    exposure_bp: int
    exposure_band: Literal["low", "raised", "high", "severe"]
    worked: bool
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


class FrontTypeOut(BaseModel):
    key: str
    name: str
    description: str
    price_cents: int
    revenue_cents: int
    plausible_bp: int
    ceiling_bp: int
    fee_bp: int
    leakage_bp: int
    audit_bp: int
    max_planned_cents: int
    zones: list[str]
    plaza_ids: list[int]


class FinancierOut(BaseModel):
    id: int
    name: str
    rate_bp: int
    limit_cents: int
    term_months: int
    owed_cents: int
    room_cents: int
    will_lend: bool
    loans_made: int
    loans_repaid: int
    missed: int
    defaults: int
    last_default_label: str | None


class LoanOut(BaseModel):
    id: int
    financier_id: int
    financier_name: str
    opened_label: str
    principal_cents: int
    outstanding_cents: int
    principal_share_cents: int
    months_left: int
    status: Literal["open", "repaid", "defaulted"]
    missed_in_row: int
    rate_bp: int
    next_principal_cents: int
    next_interest_cents: int
    last_principal_cents: int
    last_interest_cents: int
    last_missed: bool


class PayOwedOut(BaseModel):
    person_id: int
    name: str
    owed_cents: int
    months_owed: int


class CourtRecordOut(BaseModel):
    id: int
    date_label: str
    kind: str
    target: int
    amount_cents: int


class BooksOut(BaseModel):
    date_label: str  # the month the figures belong to (the last played)
    dirty: BookOut
    clean: BookOut
    leader_account_cents: int
    fronts: list[FrontOut]
    front_types: list[FrontTypeOut]
    laundered_cents: int
    capacity_cents: int
    capacity_used_bp: int
    fees_and_leakage_cents: int
    financiers: list[FinancierOut]
    loans: list[LoanOut]
    debt_cents: int
    pay_owed: list[PayOwedOut]
    pay_owed_cents: int
    theft_chance_bp: int
    last_theft_cents: int
    months_of_cash_tenths: int | None
    court_records: list[CourtRecordOut]


class BooksExplainLineOut(BaseModel):
    label: str
    value: int
    unit: Unit


class BooksExplainOut(BaseModel):
    subject: str
    kind: Literal["laundering", "exposure", "instalment", "pay_owed", "inventory"]
    total: int
    unit: Unit
    how: Literal["add", "subtract"]
    lines: list[BooksExplainLineOut]
    notes: list[BooksExplainLineOut]


class AccountLineOut(BaseModel):
    turn: int
    date_label: str
    memo: str
    amount_cents: int


class AccountExplainOut(BaseModel):
    code: str
    name: str
    book: str
    total_cents: int
    lines: list[AccountLineOut]


# --- actions (one body per kind) -----------------------------------------------------------


class BuyFrontIn(BaseModel):
    kind: Literal["buy_front"]
    front_type: str
    plaza_id: int


class SellFrontIn(BaseModel):
    kind: Literal["sell_front"]
    front_id: int


class SetLaunderingIn(BaseModel):
    kind: Literal["set_laundering"]
    front_id: int
    amount_cents: int


class PayLeaderIn(BaseModel):
    kind: Literal["pay_leader"]
    amount_cents: int


class PayBackIn(BaseModel):
    kind: Literal["pay_back"]
    amount_cents: int


class BorrowIn(BaseModel):
    kind: Literal["borrow"]
    financier_id: int
    amount_cents: int


class RepayIn(BaseModel):
    kind: Literal["repay"]
    loan_id: int
    amount_cents: int


BOOKS_BODIES: Final = (
    BuyFrontIn,
    SellFrontIn,
    SetLaunderingIn,
    PayLeaderIn,
    PayBackIn,
    BorrowIn,
    RepayIn,
)


def to_action(body: Any) -> acts.BooksAction:
    fields = body.model_dump(exclude={"kind"})
    match body.kind:
        case "buy_front":
            return acts.BuyFront(**fields)
        case "sell_front":
            return acts.SellFront(**fields)
        case "set_laundering":
            return acts.SetLaundering(**fields)
        case "pay_leader":
            return acts.PayLeader(**fields)
        case "pay_back":
            return acts.PayBack(**fields)
        case "borrow":
            return acts.Borrow(**fields)
        case _:
            return acts.Repay(**fields)


# --- converters ------------------------------------------------------------------------------


def _book(v: BookView) -> BookOut:
    return BookOut(
        book=v.book,
        accounts=[
            AccountOut(code=a.code, name=a.name, type=a.type, balance_cents=a.balance_cents)
            for a in v.accounts
        ],
        cash_cents=v.cash_cents,
        type_totals=[TypeTotalOut(type=t, total_cents=n) for t, n in v.type_totals],
    )


def _label(turn: int | None, start: tuple[int, int]) -> str | None:
    return None if turn is None else format_turn(turn, start)


def _front(v: FrontView, start: tuple[int, int]) -> FrontOut:
    return FrontOut(
        id=v.id,
        type=v.type,
        type_name=v.type_name,
        plaza_id=v.plaza_id,
        plaza_name=v.plaza_name,
        opened_turn=v.opened_turn,
        opened_label=format_turn(v.opened_turn, start),
        book_value_cents=v.book_value_cents,
        planned_cents=v.planned_cents,
        max_planned_cents=v.max_planned_cents,
        fee_bp=v.fee_bp,
        leakage_bp=v.leakage_bp,
        frozen=v.frozen,
        frozen_until_label=_label(v.frozen_until, start),
        exposure_bp=v.exposure_bp,
        exposure_band=v.exposure_band,
        worked=v.worked,
        revenue_cents=v.revenue_cents,
        costs_cents=v.costs_cents,
        plausible_cents=v.plausible_cents,
        ceiling_cents=v.ceiling_cents,
        taken_cents=v.taken_cents,
        fee_cents=v.fee_cents,
        leakage_cents=v.leakage_cents,
        arrived_cents=v.arrived_cents,
        capacity_used_bp=v.capacity_used_bp,
        exposure_delta_bp=v.exposure_delta_bp,
        audit_chance_bp=v.audit_chance_bp,
        audited=v.audited,
        penalty_cents=v.penalty_cents,
    )


def _explain(v: BooksExplain) -> BooksExplainOut:
    return BooksExplainOut(
        subject=v.subject,
        kind=v.kind,
        total=v.total,
        unit=v.unit,
        how=v.how,
        lines=[BooksExplainLineOut(label=x.label, value=x.value, unit=x.unit) for x in v.lines],
        notes=[BooksExplainLineOut(label=x.label, value=x.value, unit=x.unit) for x in v.notes],
    )


def register(errors: dict[int | str, dict[str, Any]]) -> APIRouter:
    router = APIRouter()

    def _read(slug: str) -> Any:
        path = saves.open_save(get_settings().resolved_save_dir(), slug)
        state, balances = saves.read_state(path)
        return path, state, balances, loader.data_for(state)

    @router.get(
        "/api/saves/{slug}/books",
        response_model=BooksOut,
        responses=errors,
        operation_id="getBooks",
    )
    def get_books(slug: str) -> BooksOut:
        """Both books side by side, fronts, laundering capacity and its use, financiers and
        their records, loans, pay owed and the leader's account."""
        _, state, balances, data = _read(slug)
        shown = state.turn - 1  # the fronts' figures belong to the last month played
        start = state.meta.start_ym
        v = books_view(state, data, balances, shown)
        return BooksOut(
            date_label=format_turn(max(shown, 0), start),
            dirty=_book(v.dirty),
            clean=_book(v.clean),
            leader_account_cents=v.leader_account_cents,
            fronts=[_front(f, start) for f in v.fronts],
            front_types=[
                FrontTypeOut(
                    key=t.key,
                    name=t.name,
                    description=t.description,
                    price_cents=t.price_cents,
                    revenue_cents=t.revenue_cents,
                    plausible_bp=t.plausible_bp,
                    ceiling_bp=t.ceiling_bp,
                    fee_bp=t.fee_bp,
                    leakage_bp=t.leakage_bp,
                    audit_bp=t.audit_bp,
                    max_planned_cents=t.max_planned_cents,
                    zones=list(t.zones),
                    plaza_ids=list(t.plaza_ids),
                )
                for t in v.front_types
            ],
            laundered_cents=v.laundered_cents,
            capacity_cents=v.capacity_cents,
            capacity_used_bp=v.capacity_used_bp,
            fees_and_leakage_cents=v.fees_and_leakage_cents,
            financiers=[
                FinancierOut(
                    id=f.id,
                    name=f.name,
                    rate_bp=f.rate_bp,
                    limit_cents=f.limit_cents,
                    term_months=f.term_months,
                    owed_cents=f.owed_cents,
                    room_cents=f.room_cents,
                    will_lend=f.will_lend,
                    loans_made=f.loans_made,
                    loans_repaid=f.loans_repaid,
                    missed=f.missed,
                    defaults=f.defaults,
                    last_default_label=_label(f.last_default_turn, start),
                )
                for f in v.financiers
            ],
            loans=[
                LoanOut(
                    id=ln.id,
                    financier_id=ln.financier_id,
                    financier_name=ln.financier_name,
                    opened_label=format_turn(ln.opened_turn, start),
                    principal_cents=ln.principal_cents,
                    outstanding_cents=ln.outstanding_cents,
                    principal_share_cents=ln.principal_share_cents,
                    months_left=ln.months_left,
                    status=ln.status,
                    missed_in_row=ln.missed_in_row,
                    rate_bp=ln.rate_bp,
                    next_principal_cents=ln.next_principal_cents,
                    next_interest_cents=ln.next_interest_cents,
                    last_principal_cents=ln.last_principal_cents,
                    last_interest_cents=ln.last_interest_cents,
                    last_missed=ln.last_missed,
                )
                for ln in v.loans
            ],
            debt_cents=v.debt_cents,
            pay_owed=[
                PayOwedOut(
                    person_id=o.person_id,
                    name=o.name,
                    owed_cents=o.owed_cents,
                    months_owed=o.months_owed,
                )
                for o in v.pay_owed
            ],
            pay_owed_cents=v.pay_owed_cents,
            theft_chance_bp=v.theft_chance_bp,
            last_theft_cents=v.last_theft_cents,
            months_of_cash_tenths=v.months_of_cash_tenths,
            court_records=[
                CourtRecordOut(
                    id=r.id,
                    date_label=format_turn(r.turn, start),
                    kind=r.kind,
                    target=r.target,
                    amount_cents=r.amount_cents,
                )
                for r in v.court_records
            ],
        )

    @router.get(
        "/api/saves/{slug}/books/explain/account/{code}",
        response_model=AccountExplainOut,
        responses=errors,
        operation_id="explainAccount",
    )
    def explain_account(slug: str, code: str) -> AccountExplainOut:
        """Any declared account's balance: every line posted to it, oldest first."""
        path, state, _, data = _read(slug)
        account = data.accounts.by_code().get(code)
        if account is None:
            raise UnknownKpiError(f"no account {code!r}")
        lines = saves.account_lines(path, code)
        return AccountExplainOut(
            code=code,
            name=account.name,
            book=account.book,
            total_cents=sum(ln.amount_cents for ln in lines),
            lines=[
                AccountLineOut(
                    turn=ln.turn,
                    date_label=format_turn(ln.turn, state.meta.start_ym),
                    memo=ln.memo,
                    amount_cents=ln.amount_cents,
                )
                for ln in lines
            ],
        )

    @router.get(
        "/api/saves/{slug}/books/fronts/{front_id}/explain/{what}",
        response_model=BooksExplainOut,
        responses=errors,
        operation_id="explainFront",
    )
    def explain_front(
        slug: str, front_id: int, what: Literal["laundering", "exposure"]
    ) -> BooksExplainOut:
        """Explain a front's last month: its laundering or its exposure."""
        _, state, _, data = _read(slug)
        fn = explain_laundering if what == "laundering" else explain_exposure
        return _explain(fn(state, data, front_id))

    @router.get(
        "/api/saves/{slug}/books/loans/{loan_id}/explain",
        response_model=BooksExplainOut,
        responses=errors,
        operation_id="explainLoan",
    )
    def explain_loan(slug: str, loan_id: int) -> BooksExplainOut:
        """Explain a loan's last instalment and its financier's record."""
        _, state, _, data = _read(slug)
        return _explain(explain_instalment(state, data, loan_id))

    @router.get(
        "/api/saves/{slug}/books/pay-owed/explain",
        response_model=BooksExplainOut,
        responses=errors,
        operation_id="explainPayOwed",
    )
    def explain_owed(slug: str) -> BooksExplainOut:
        """Pay owed, by member."""
        _, state, _, _ = _read(slug)
        return _explain(explain_pay_owed(state))

    @router.get(
        "/api/saves/{slug}/books/inventory/explain",
        response_model=BooksExplainOut,
        responses=errors,
        operation_id="explainInventory",
    )
    def explain_stock(slug: str) -> BooksExplainOut:
        """PL-M10c: product inventory at mean cost, by product."""
        _, state, _, data = _read(slug)
        return _explain(explain_inventory(state, data))

    return router

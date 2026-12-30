"""PL-M4: two books. Front types as data, the books actions and their refusals, the fronts'
month (revenue, the transfer, exposure, audits), theft, financiers and loans, missed pay,
the leader's account, the seizure hook, the KPIs, Explain and the hidden patience.

The start: dirty cash $100,000, an empty clean book, the home plaza Sierra Madre (Sinaloa),
plaza 4, in the producing region. The Accountant starts with a retail front there."""

from __future__ import annotations

from dataclasses import fields, replace

import pytest
from simcore.kernel.errors import InvalidActionError, SimError
from simcore.kernel.hidden import hidden_names
from simcore.kernel.ledger import apply_entries
from simcore.state import CoreState, state_digest

from plaza.sim.books import CLEAN, CLEAN_CASH, DIRTY, DIRTY_CASH, chart, is_laundering
from plaza.sim.books_actions import (
    Borrow,
    BuyFront,
    PayBack,
    PayLeader,
    Repay,
    SellFront,
    SetLaundering,
    standard_ceiling_cents,
)
from plaza.sim.books_data import BP
from plaza.sim.books_month import books_month, dirty_costs_of
from plaza.sim.books_state import NEVER, Books, Financier, Front, Loan, PayOwed
from plaza.sim.books_views import (
    FinancierView,
    books_view,
    explain_exposure,
    explain_instalment,
    explain_laundering,
    explain_pay_owed,
    exposure_band,
)
from plaza.sim.data_models import GameData
from plaza.sim.errors import (
    BooksRuleError,
    FinancierNotFoundError,
    FrontNotFoundError,
    LoanNotFoundError,
    PlazaNotFoundError,
)
from plaza.sim.financiers import (
    INTEREST,
    LOANS,
    generate_financiers,
    instalment,
    loans_month,
    refuses,
)
from plaza.sim.fronts import (
    AUDIT_PENALTIES,
    CLEAN_LOSSES,
    DIRTY_LOSSES,
    FRONT_COSTS,
    FRONT_REVENUE,
    FRONTS,
    LAUNDERING_FEES,
    LEADER_ACCOUNT,
    BooksKpis,
    arrives,
    audit_chance_bp,
    ceiling_cents,
    dirty_for_clean,
    exposure_delta_bp,
    fee_bp,
    front_type,
    fronts_month,
    months_of_cash_tenths,
    plausible_cents,
    theft_chance_bp,
    theft_month,
)
from plaza.sim.missed_pay import PAY_OWED, Due, gate_payroll, settle_owed
from plaza.sim.recruitment import Recruitment
from plaza.sim.seizure import seize
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.streams import rng_factory
from plaza.sim.territory_actions import ReleasePlaza
from tests.exit_support import post
from tests.support import Game, rivals_disabled

HOME = 4  # Sierra Madre (Sinaloa)
NOT_HELD = 1


def bal(game: Game, code: str) -> int:
    return sum(v for (e, c, *_), v in game.balances.items() if e == PLAYER_ORG_ID and c == code)


def _balanced(entries: object) -> None:
    for e in entries:  # type: ignore[attr-defined]
        assert sum(ln.amount for ln in e.lines) == 0
        books = {ln.account[0] for ln in e.lines}
        prefix = "D" if e.book == DIRTY else "C"
        assert books == {prefix}, (e.memo, books)


def _set_turn(state: CoreState, turn: int) -> CoreState:
    return replace(state, turn=turn)


# --- data ---------------------------------------------------------------------------------


def test_five_front_types_with_a_bridge_each(data: GameData) -> None:
    types = data.front_types.types
    assert [t.key for t in types] == [
        "retail",
        "hospitality",
        "transport",
        "construction",
        "property",
    ]
    declared = {b.code: b for b in chart(data).bridges}
    for t in types:
        assert t.bridge in declared and is_laundering(t.bridge)
        assert declared[t.bridge].leakage_bp == t.leakage_bp
        assert 0 < t.fee_bp + t.leakage_bp < BP and t.ceiling_bp >= BP
    # PL-M7a: one more, the rivals' own laundering bridge, with its flows' leakage
    assert set(declared) == {t.bridge for t in types} | {"launder.rival"}
    assert declared["launder.rival"].leakage_bp == data.balance.rivals.flows.launder_leakage_bp


def test_front_types_carry_no_free_text_beyond_a_one_line_description(data: GameData) -> None:
    model = type(data.front_types.types[0])
    text = {k for k, f in model.model_fields.items() if f.annotation is str}
    assert text == {"key", "name", "description"}
    for t in data.front_types.types:
        assert "\n" not in t.description and len(t.description) <= 160


# --- actions --------------------------------------------------------------------------------


def test_buy_front_from_dirty_cash_through_the_bridge(data: GameData) -> None:
    game = Game(data)
    dirty = bal(game, DIRTY_CASH)
    out = game.act(BuyFront("retail", HOME))
    _ = out
    ftype = front_type(data, "retail")
    fee = fee_bp(data, game.state, ftype) + data.balance.books.cash_purchase_premium_bp
    need, _sent = dirty_for_clean(ftype.price_cents, fee, ftype.leakage_bp)
    assert bal(game, DIRTY_CASH) == dirty - need
    assert 0 <= bal(game, CLEAN_CASH) < 100  # what arrived beyond the price
    assert bal(game, FRONTS) == ftype.price_cents
    books = game.state.sub(Books)
    (front,) = books.fronts
    assert (front.type, front.plaza_id, front.book_value_cents) == ("retail", HOME, 6_000_000)
    assert books.next_front_id == 2


def test_buy_front_refusals_change_nothing(data: GameData) -> None:
    game = Game(data)
    before = state_digest(game.state)
    for action, error in (
        (BuyFront("casino", HOME), InvalidActionError),
        (BuyFront("retail", 999), PlazaNotFoundError),
        (BuyFront("retail", NOT_HELD), BooksRuleError),
        (BuyFront("property", HOME), BooksRuleError),  # $800,000: not enough cash
    ):
        with pytest.raises(error):
            game.act(action)
        assert state_digest(game.state) == before


def test_set_sell_and_the_ceiling(data: GameData) -> None:
    game = Game(data)
    game.act(BuyFront("retail", HOME))
    most = standard_ceiling_cents(front_type(data, "retail"))
    assert most == 20_000_00 * 3_000 // BP * 20_000 // BP
    before = state_digest(game.state)
    with pytest.raises(BooksRuleError):
        game.act(SetLaundering(1, most + 1))
    with pytest.raises(BooksRuleError):
        game.act(SetLaundering(1, -1))
    with pytest.raises(FrontNotFoundError):
        game.act(SetLaundering(9, 0))
    assert state_digest(game.state) == before
    game.act(SetLaundering(1, most))
    assert game.state.sub(Books).front(1).planned_cents == most  # type: ignore[union-attr]
    clean = bal(game, CLEAN_CASH)
    game.act(SellFront(1))
    assert game.state.sub(Books).fronts == ()
    assert bal(game, CLEAN_CASH) == clean + 6_000_000 and bal(game, FRONTS) == 0


def test_a_plaza_with_a_front_cannot_be_released(data: GameData) -> None:
    game = Game(data)
    game.act(BuyFront("retail", HOME))
    with pytest.raises(SimError):
        game.act(ReleasePlaza(HOME))


def test_the_leader_account_moves_only_inside_the_clean_book(data: GameData) -> None:
    game = Game(data, background="accountant")
    game.advance(1)
    clean = bal(game, CLEAN_CASH)
    assert clean > 0
    before = state_digest(game.state)
    with pytest.raises(BooksRuleError):
        game.act(PayLeader(clean + 1))
    with pytest.raises(BooksRuleError):
        game.act(PayBack(1))
    assert state_digest(game.state) == before
    out = game.act(PayLeader(clean))
    _balanced(out.entries)  # type: ignore[attr-defined]
    assert all(e.book == CLEAN for e in out.entries)  # type: ignore[attr-defined]
    assert bal(game, LEADER_ACCOUNT) == clean and bal(game, CLEAN_CASH) == 0
    game.act(PayBack(clean // 2))
    assert bal(game, LEADER_ACCOUNT) == clean - clean // 2


# --- the fronts' month ----------------------------------------------------------------------


def test_the_accountant_starts_with_a_free_retail_front(data: GameData) -> None:
    game = Game(data, background="accountant")
    (front,) = game.state.sub(Books).fronts
    assert (front.type, front.plaza_id, front.book_value_cents) == ("retail", HOME, 0)
    assert Game(data).state.sub(Books).fronts == ()
    ftype = front_type(data, "retail")
    assert fee_bp(data, game.state, ftype) == ftype.fee_bp * 8_000 // BP
    assert fee_bp(data, Game(data).state, ftype) == ftype.fee_bp


def test_revenue_and_the_transfer_formula(data: GameData) -> None:
    game = Game(data, background="accountant")
    game.act(SetLaundering(1, 300_000))
    result = game.advance(1)
    _balanced(result.ledger_entries)
    front = game.state.sub(Books).front(1)
    assert front is not None and front.last_turn == 0
    ftype = front_type(data, "retail")
    assert (
        front.last_revenue_cents == ftype.revenue_cents * (BP + front.last_revenue_noise_bp) // BP
    )
    assert front.last_costs_cents == front.last_revenue_cents * ftype.cost_bp // BP
    assert front.last_plausible_cents == plausible_cents(ftype, front.last_revenue_cents)
    assert front.last_ceiling_cents == ceiling_cents(ftype, front.last_plausible_cents)
    assert front.last_taken_cents == 300_000
    assert front.last_fee_cents == 300_000 * fee_bp(data, game.state, ftype) // BP
    assert front.last_arrived_cents == arrives(300_000 - front.last_fee_cents, ftype.leakage_bp)
    assert front.last_arrived_cents == 300_000 - front.last_fee_cents - front.last_leakage_cents
    revenue = bal(game, FRONT_REVENUE)
    assert revenue == -front.last_revenue_cents
    assert bal(game, FRONT_COSTS) == front.last_costs_cents
    assert bal(game, LAUNDERING_FEES) == front.last_fee_cents
    assert bal(game, CLEAN_CASH) == (
        front.last_revenue_cents - front.last_costs_cents + front.last_arrived_cents
    )


def test_laundering_never_exceeds_the_ceiling_or_the_dirty_cash(data: GameData) -> None:
    game = Game(data, background="accountant")
    most = standard_ceiling_cents(front_type(data, "retail"))
    game.act(SetLaundering(1, most))
    game.advance(1)
    front = game.state.sub(Books).front(1)
    assert front is not None
    assert front.last_taken_cents == min(most, front.last_ceiling_cents)
    # With no dirty cash, nothing is taken.
    state = game.state
    out = fronts_month(state, rng_factory(7), data, chart(data), 0)
    assert out.state.sub(Books).front(1).last_taken_cents == 0  # type: ignore[union-attr]
    out = fronts_month(state, rng_factory(7), data, chart(data), 1_000)
    assert out.state.sub(Books).front(1).last_taken_cents == 1_000  # type: ignore[union-attr]


def test_exposure_rises_above_plausible_and_decays_below(data: GameData) -> None:
    terms = data.balance.books
    assert exposure_delta_bp(data, 100, 1_000) == -terms.exposure_decay_bp
    assert exposure_delta_bp(data, 1_000, 1_000) == -terms.exposure_decay_bp
    assert exposure_delta_bp(data, 2_000, 1_000) == terms.exposure_gain_bp
    assert exposure_delta_bp(data, 1_500, 1_000) == terms.exposure_gain_bp // 2
    game = Game(data, background="accountant")
    game.act(SetLaundering(1, standard_ceiling_cents(front_type(data, "retail"))))
    game.advance(3)
    front = game.state.sub(Books).front(1)
    assert front is not None and front.exposure_bp > 0
    assert front.last_audit_chance_bp == audit_chance_bp(
        front_type(data, "retail"), front.exposure_bp
    )
    game.act(SetLaundering(1, 0))
    game.advance(1)
    after = game.state.sub(Books).front(1)
    assert after is not None
    assert after.exposure_bp == max(0, front.exposure_bp - terms.exposure_decay_bp)


def test_an_audit_costs_a_penalty_and_freezes_the_front(data: GameData) -> None:
    game = Game(data, background="accountant")
    state = game.state.with_sub(
        game.state.sub(Books).put_front(
            replace(game.state.sub(Books).front(1), exposure_bp=BP, planned_cents=100_000)  # type: ignore[type-var]
        )
    )
    rng = rng_factory(7)
    for turn in range(2_000):
        out = fronts_month(_set_turn(state, turn), rng, data, chart(data), 10_000_000)
        front = out.state.sub(Books).front(1)
        assert front is not None
        if front.last_audited:
            break
    else:  # pragma: no cover
        pytest.fail("no audit in 2,000 months at full exposure")
    terms = data.balance.books
    assert front.last_penalty_cents == front.last_revenue_cents * terms.audit_penalty_bp // BP
    assert front.frozen_until == turn + 1 + terms.audit_frozen_months
    assert any(i.kind == "front_audited" for i in out.log)
    assert any(ln.account == AUDIT_PENALTIES for e in out.entries for ln in e.lines)
    frozen = fronts_month(_set_turn(out.state, turn + 1), rng, data, chart(data), 10_000_000)
    assert frozen.state.sub(Books).front(1).last_taken_cents == 0  # type: ignore[union-attr]


def test_one_fronts_draws_do_not_change_when_another_opens(data: GameData) -> None:
    alone = Game(data, background="accountant")
    alone.advance(2)
    two = Game(data, background="accountant")
    post(two, "C1000_cash", 100_000_000)  # type: ignore[arg-type]  # the dearer type's price
    two.act(BuyFront("hospitality", HOME))  # PL-M19: one front of a type in a plaza
    two.advance(2)
    a, b = alone.state.sub(Books).front(1), two.state.sub(Books).front(1)
    assert a is not None and b is not None
    assert (a.last_revenue_noise_bp, a.last_audit_chance_bp) == (
        b.last_revenue_noise_bp,
        b.last_audit_chance_bp,
    )


def test_the_books_are_seeded(data: GameData) -> None:
    def run() -> tuple[str, list[int]]:
        game = Game(data, seed=11, background="accountant")
        game.act(SetLaundering(1, 500_000))
        game.act(Borrow(1, 1_000_000))
        game.advance(12)
        return state_digest(game.state), [len(r.ledger_entries) for r in game.results]

    assert run() == run()


# --- theft ----------------------------------------------------------------------------------


def test_theft_chance_and_loss(data: GameData) -> None:
    terms = data.balance.books.theft
    assert theft_chance_bp(data, terms.floor_cents) == 0
    assert theft_chance_bp(data, terms.floor_cents + 10_000_000) == terms.bp_per_100k
    assert theft_chance_bp(data, 10**12) == terms.cap_bp
    state = Game(data).state
    rng = rng_factory(7)
    cash = terms.floor_cents + 400_000_000
    for turn in range(2_000):
        out = theft_month(_set_turn(state, turn), rng, data, cash)
        if out.entries:
            break
    else:  # pragma: no cover
        pytest.fail("no theft in 2,000 months at the cap")
    stolen = (cash - terms.floor_cents) * terms.share_bp // BP
    assert out.dirty_cash == cash - stolen
    (e,) = out.entries
    assert {(ln.account, ln.amount) for ln in e.lines} == {
        (DIRTY_LOSSES, stolen),
        (DIRTY_CASH, -stolen),
    }
    # Below the floor nothing is lost, on the same draw.
    low = theft_month(_set_turn(state, turn), rng, data, terms.floor_cents)
    assert low.entries == () and low.state.sub(Books).last_theft_chance_bp == 0


# --- financiers -----------------------------------------------------------------------------


def test_financiers_are_generated_with_a_hidden_patience(data: GameData) -> None:
    terms = data.balance.books.financiers
    fs = generate_financiers(rng_factory(7), data)
    assert fs == generate_financiers(rng_factory(7), data)
    assert len(fs) == terms.count == len({f.name for f in fs})
    for f in fs:
        assert terms.rate_bp[0] <= f.rate_bp <= terms.rate_bp[1]
        assert terms.limit_cents[0] <= f.limit_cents <= terms.limit_cents[1]
        assert terms.term_months[0] <= f.term_months <= terms.term_months[1]
        assert terms.patience[0] <= f.patience <= terms.patience[1]
    assert hidden_names(Financier) == {"patience"}
    assert "patience" not in {f.name for f in fields(FinancierView)}
    assert Game(data).state.sub(Books).financiers == fs


def test_borrow_repay_and_refusals(data: GameData) -> None:
    game = Game(data)
    f = game.state.sub(Books).financier(1)
    assert f is not None
    before = state_digest(game.state)
    for action, error in (
        (Borrow(9, 100), FinancierNotFoundError),
        (Borrow(1, 0), BooksRuleError),
        (Borrow(1, f.limit_cents + 1), BooksRuleError),
        (Repay(1, 100), LoanNotFoundError),
    ):
        with pytest.raises(error):
            game.act(action)
        assert state_digest(game.state) == before
    dirty = bal(game, DIRTY_CASH)
    game.act(Borrow(1, 1_000_000))
    assert bal(game, DIRTY_CASH) == dirty + 1_000_000 and bal(game, LOANS) == -1_000_000
    loan = game.state.sub(Books).loan(1)
    assert loan is not None and loan.principal_share_cents == -(-1_000_000 // f.term_months)
    with pytest.raises(BooksRuleError):
        game.act(Repay(1, 1_000_001))
    game.act(Repay(1, 1_000_000))
    done = game.state.sub(Books)
    assert done.loan(1).status == "repaid"  # type: ignore[union-attr]
    assert done.financier(1).loans_repaid == 1  # type: ignore[union-attr]
    assert bal(game, LOANS) == 0


def test_instalments_missed_default_and_refusal(data: GameData) -> None:
    game = Game(data)
    game.act(Borrow(1, 1_000_000))
    state = game.state
    f = state.sub(Books).financier(1)
    assert f is not None
    loan = state.sub(Books).loan(1)
    assert loan is not None
    principal, interest = instalment(loan, f.rate_bp)
    assert interest == 1_000_000 * f.rate_bp // BP
    paid = loans_month(state, data, 10_000_000)
    _balanced(paid.entries)
    (e,) = paid.entries
    assert {(ln.account, ln.amount) for ln in e.lines} == {
        (LOANS, principal),
        (INTEREST, interest),
        (DIRTY_CASH, -(principal + interest)),
    }
    assert paid.dirty_cash == 10_000_000 - principal - interest
    # No cash: missed, the interest is added; at the threshold, the loan defaults.
    terms = data.balance.books.financiers
    out = state
    for n in range(terms.default_after_missed):
        month = loans_month(_set_turn(out, n), data, 0)
        out = month.state
    books = out.sub(Books)
    loan = books.loan(1)
    f2 = books.financier(1)
    assert loan is not None and f2 is not None
    assert loan.status == "defaulted" and loan.outstanding_cents > 1_000_000
    assert f2.missed == terms.default_after_missed and f2.defaults == 1
    assert f2.rate_bp == f.rate_bp + terms.rate_step_bp
    assert refuses(data, f2, out.turn)
    assert not refuses(data, replace(f2, missed=0), out.turn + terms.memory_months)


def test_a_defaulted_loan_stays_owed_and_gains_no_interest(data: GameData) -> None:
    """PL-M20: interest added every month for ever took the shown costs into the billions."""
    game = Game(data)
    game.act(Borrow(1, 1_000_000))
    state = game.state
    owed = []
    for n in range(24):
        month = loans_month(_set_turn(state, n), data, 0)
        state = month.state
        loan = state.sub(Books).loan(1)
        assert loan is not None
        owed.append(loan.outstanding_cents)
    last = data.balance.books.financiers.default_after_missed - 1
    assert owed[0] < owed[last] == owed[-1]
    assert loan.status == "defaulted" and loan.last_interest_cents == 0 and month.entries == ()
    # it can still be paid off, for what it came to at the default
    paid = loans_month(state, data, 10_000_000)
    _balanced(paid.entries)
    assert paid.dirty_cash == 10_000_000 - instalment(loan, 500)[0]
    assert instalment(loan, 500)[1] == 0


def test_a_financier_past_its_patience_lends_no_more(data: GameData) -> None:
    f = Game(data).state.sub(Books).financier(1)
    assert f is not None
    assert not refuses(data, replace(f, missed=f.patience), 0)
    assert refuses(data, replace(f, missed=f.patience + 1), 0)


# --- missed pay -----------------------------------------------------------------------------


def test_gate_payroll_owes_whom_the_cash_does_not_cover() -> None:
    dues = [Due(3, "a", 300), Due(1, "a", 100), Due(2, "b", 200)]
    out = gate_payroll(Books(), 5, 1, dues, 250)
    assert dict(out.unpaid) == {2: 200, 3: 300}
    assert out.cash == 150
    _balanced(out.entries)
    lines = {(ln.account, ln.dims, ln.amount) for ln in out.entries[0].lines}
    assert (PAY_OWED, (("region", "a"),), -300) in lines
    assert out.books.owed == (PayOwed(2, 200, 1), PayOwed(3, 300, 1))
    again = gate_payroll(out.books, 6, 1, [Due(2, "b", 200)], 0)
    assert again.books.owed_to(2) == PayOwed(2, 400, 2)
    # Owed pay is paid first, in person id order, while the cash covers each member's debt.
    books, entries, cash = settle_owed(again.books, 7, 1, 450)
    assert books.owed == (PayOwed(3, 300, 1),) and cash == 50
    _balanced(entries)


def test_missed_pay_is_owed_and_shocks_morale(data: GameData) -> None:
    # Without rivals: from PL-M7c their cocaine and heroin pay the player tolls in its plazas
    # that cover a month's pay on their own, so an emptied till would not miss it.
    data = rivals_disabled(data)
    game = Game(data)
    out = seize(game.state, game.balances, "dirty_cash", 0, bal(game, DIRTY_CASH), data)
    game.state = out.state
    game.balances = apply_entries(game.balances, out.entries, chart(data))
    assert bal(game, DIRTY_CASH) == 0
    result = game.advance(1)
    books = game.state.sub(Books)
    assert books.owed and books.pay_owed_cents > 0
    assert bal(game, PAY_OWED) == -books.pay_owed_cents
    assert any(i.kind == "pay_missed" for i in result.log_items)
    # Each owed member's morale is the unshocked game's less `missed_pay_morale` (the nudge is
    # applied after the month and cleared; the cash itself moves no other morale term).
    control = Game(data)
    control.advance(1)
    points = data.balance.books.missed_pay_morale
    morale = {ps.person_id: ps.morale for ps in game.state.sub(Recruitment).person_states}
    base = {ps.person_id: ps.morale for ps in control.state.sub(Recruitment).person_states}
    for o in books.owed:
        assert morale[o.person_id] == pytest.approx(base[o.person_id] - points)
    # Cash returns: owed pay is paid first.
    game.act(Borrow(1, 5_000_000))
    game.advance(1)
    assert game.state.sub(Books).owed == ()
    assert bal(game, PAY_OWED) == 0


# --- seizure --------------------------------------------------------------------------------


def test_seizure_of_each_kind(data: GameData) -> None:
    game = Game(data, background="accountant")
    game.advance(1)
    state, balances = game.state, game.balances
    out = seize(state, balances, "dirty_cash", 0, 1_000, data)
    _balanced(out.entries)
    assert out.seized == 1_000 and out.entries[0].lines[0].account == DIRTY_LOSSES
    clean = bal(game, CLEAN_CASH)
    out = seize(state, balances, "clean_cash", 0, clean * 2, data)
    assert out.seized == clean and out.state.sub(Books).court_records[0].kind == "clean_cash"
    assert out.entries[0].book == CLEAN and out.entries[0].lines[0].account == CLEAN_LOSSES
    out = seize(state, balances, "front", 1, 0, data)
    assert out.state.sub(Books).fronts == () and out.entries == ()  # book value 0
    assert out.state.sub(Books).court_records[0].kind == "front"
    with pytest.raises(FrontNotFoundError):
        seize(state, balances, "front", 9, 0, data)
    cannabis = next(p.id for p in data.products.products if p.key == "cannabis")
    out = seize(state, balances, "product", cannabis, 10**6, data)
    assert (out.entries == () and out.log == ()) or out.log[0].kind == "product_seized"
    with pytest.raises(BooksRuleError):
        seize(state, balances, "dirty_cash", 0, -1, data)


# --- KPIs, views and Explain ----------------------------------------------------------------


def test_kpis_views_and_explain_sum_to_the_values_shown(data: GameData) -> None:
    game = Game(data, background="accountant")
    game.act(SetLaundering(1, standard_ceiling_cents(front_type(data, "retail"))))
    game.act(Borrow(2, 2_000_000))
    game.advance(2)
    state = game.state
    front = state.sub(Books).front(1)
    assert front is not None
    kpis = BooksKpis().ledger_kpis(_set_turn(state, state.turn - 1), 1, game.balances)
    assert kpis["laundered_cents"] == front.last_taken_cents
    assert kpis["laundering_capacity_cents"] == front.last_ceiling_cents
    assert kpis["debt_cents"] == state.sub(Books).debt_cents == -bal(game, LOANS)
    view = books_view(state, data, game.balances, state.turn - 1)
    assert view.laundered_cents == front.last_taken_cents
    assert view.dirty.cash_cents == bal(game, DIRTY_CASH)
    assert {a.code for a in view.dirty.accounts} | {a.code for a in view.clean.accounts} == {
        a.code for a in data.accounts.accounts
    }
    (fv,) = view.fronts
    assert fv.exposure_band == exposure_band(front.exposure_bp) and fv.worked
    e = explain_laundering(state, data, 1)
    assert e.total == fv.arrived_cents == e.lines[0].value - e.lines[1].value - e.lines[2].value
    x = explain_exposure(state, data, 1)
    assert x.total == fv.exposure_bp == sum(line.value for line in x.lines)
    i = explain_instalment(state, data, 1)
    assert i.total == sum(line.value for line in i.lines)
    assert explain_pay_owed(state).total == view.pay_owed_cents
    with pytest.raises(LoanNotFoundError):
        explain_instalment(state, data, 9)


def test_months_of_cash() -> None:
    assert months_of_cash_tenths(1_000, 0) is None
    assert months_of_cash_tenths(1_000, 400) == 25
    assert months_of_cash_tenths(-5, 400) == 0


def test_dirty_costs_leave_out_the_transfer(data: GameData) -> None:
    game = Game(data, background="accountant")
    game.act(SetLaundering(1, 300_000))
    game.advance(2)
    costs = dirty_costs_of(game.balances, data)
    assert costs > 0 and game.state.sub(Books).last_month_costs_cents > 0
    every = sum(
        bal(game, a.code) for a in data.accounts.accounts if a.book == "dirty" and a.type == "cost"
    )
    assert every - costs == bal(game, "D5900_laundered_out") > 0


def test_books_month_runs_loans_then_fronts_then_theft(data: GameData) -> None:
    game = Game(data, background="accountant")
    game.act(Borrow(1, 1_000_000))
    out = books_month(game.state, rng_factory(7), data, chart(data), 10_000_000, 0)
    memos = [e.memo for e in out.entries]
    assert memos.index("Instalment") < memos.index("Front revenue")


def test_records_default_to_never() -> None:
    assert Front(1, "retail", 4, 0, 0).last_turn == NEVER
    assert Loan(1, 1, 0, 1, 1, 1, 1).last_turn == NEVER

"""PL-M4's Hypothesis properties: after any sequence of books actions and books months, every
entry balances within its book and only a declared laundering bridge crosses books; what
arrives is exactly the amount taken less fee and leakage; a front never takes more than its
ceiling or the dirty cash held; exposure stays in 0-10,000; loans' outstanding never goes
negative and the financiers' memory adds up; pay owed is never negative; in each book
assets = liabilities + equity (with income less costs) after every month; and refused
actions change nothing. A 360-month game with three fronts and a loan holds the same."""

from __future__ import annotations

from dataclasses import replace

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from simcore.kernel.errors import SimError
from simcore.kernel.ledger import LedgerBalances, LedgerEntry, account_balance, apply_entries
from simcore.state import CoreState, state_digest

from plaza.loader import load_game_data
from plaza.sim.books import CLEAN, DIRTY, DIRTY_CASH, chart, totals_by_type
from plaza.sim.books_actions import (
    BooksAction,
    Borrow,
    BuyFront,
    Money,
    PayBack,
    PayLeader,
    Repay,
    SellFront,
    SetLaundering,
    apply_action,
)
from plaza.sim.books_data import BP
from plaza.sim.books_month import books_month, dirty_costs_of
from plaza.sim.books_state import Books
from plaza.sim.data_models import GameData
from plaza.sim.errors import BooksRuleError
from plaza.sim.members import Members
from plaza.sim.missed_pay import PAY_OWED
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.streams import rng_factory
from tests.conftest import DATA_DIR
from tests.support import Game, conflict_disabled

DATA: GameData = load_game_data(DATA_DIR)
CHART = chart(DATA)
HOME = 4
TYPES = tuple(t.key for t in DATA.front_types.types)


def _start() -> tuple[CoreState, LedgerBalances]:
    game = Game(DATA, background="accountant")
    return game.state, game.balances


START = _start()

actions = st.one_of(
    st.builds(BuyFront, st.sampled_from(TYPES), st.sampled_from((HOME, 1, 99))),
    st.builds(SellFront, st.integers(1, 4)),
    st.builds(SetLaundering, st.integers(1, 4), st.integers(-5, 6_000_000)),
    st.builds(PayLeader, st.integers(-5, 20_000_000)),
    st.builds(PayBack, st.integers(-5, 20_000_000)),
    st.builds(Borrow, st.integers(1, 5), st.integers(-5, 30_000_000)),
    st.builds(Repay, st.integers(1, 4), st.integers(-5, 30_000_000)),
)


def check_entries(entries: tuple[LedgerEntry, ...]) -> None:
    """Each entry balances within one book; entries that cross books come only in the linked
    pairs of a declared laundering bridge."""
    for e in entries:
        assert sum(ln.amount for ln in e.lines) == 0
        prefix = "D" if e.book == DIRTY else "C"
        assert all(ln.account.startswith(prefix) for ln in e.lines), e.memo
        CHART.check(e)
    linked: dict[str, set[str]] = {}
    for e in entries:
        if e.link:
            linked.setdefault(e.link, set()).add(e.book or CLEAN)
    assert all(books == {DIRTY, CLEAN} for books in linked.values())


def check_books(state: CoreState, balances: LedgerBalances) -> None:
    for book in (DIRTY, CLEAN):
        t = totals_by_type(balances, PLAYER_ORG_ID, DATA.accounts, book)
        assert t["asset"] == -(t["liability"] + t["equity"] + t["income"] + t["cost"])
    books = state.sub(Books)
    for f in books.fronts:
        assert 0 <= f.exposure_bp <= BP
        assert 0 <= f.last_taken_cents <= max(0, f.last_ceiling_cents)
        assert f.last_taken_cents <= max(0, f.last_available_cents) or f.last_taken_cents == 0
        assert f.last_arrived_cents == f.last_taken_cents - f.last_fee_cents - f.last_leakage_cents
        assert f.last_fee_cents >= 0 and f.last_leakage_cents >= 0
    for ln in books.loans:
        assert ln.outstanding_cents >= 0 and ln.months_left >= 0
    for fin in books.financiers:
        made = [ln for ln in books.loans if ln.financier_id == fin.id]
        assert fin.loans_made == len(made)
        assert fin.loans_repaid == sum(ln.status == "repaid" for ln in made)
        assert fin.defaults == sum(ln.status == "defaulted" for ln in made)
    assert all(o.owed_cents > 0 and o.months_owed > 0 for o in books.owed)
    assert -account_balance(balances, PLAYER_ORG_ID, PAY_OWED) == books.pay_owed_cents
    # PL-M10c: nobody who has left is owed; the people phase settles or writes off leavers, so
    # only a member who left after it (council or events, the month just played) may still be.
    late = state.turn - 1
    owed_ok = {
        e.person_id
        for e in state.sub(Members).employments
        if e.counts_as_staff or (e.end_turn is not None and e.end_turn >= late)
    }
    assert {o.person_id for o in books.owed} <= owed_ok


@settings(max_examples=40, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(
    steps=st.lists(st.tuples(actions, st.booleans()), min_size=1, max_size=40),
    seed=st.integers(0, 2**32),
)
def test_books_invariants(steps: list[tuple[BooksAction, bool]], seed: int) -> None:
    state, balances = START
    rng = rng_factory(seed)
    for action, month in steps:
        before = state_digest(state)
        try:
            state, entries, _ = apply_action(state, action, DATA, Money(balances, CHART))
        except SimError:
            assert state_digest(state) == before
        else:
            check_entries(entries)
            balances = apply_entries(balances, entries, CHART)
        if month:
            cash = account_balance(balances, PLAYER_ORG_ID, DIRTY_CASH)
            out = books_month(state, rng, DATA, CHART, cash, dirty_costs_of(balances, DATA))
            check_entries(out.entries)
            balances = apply_entries(balances, out.entries, CHART)
            assert out.dirty_cash == account_balance(balances, PLAYER_ORG_ID, DIRTY_CASH)
            for f in out.state.sub(Books).fronts:
                assert f.last_taken_cents <= max(0, cash)
            state = replace(out.state, turn=state.turn + 1)
        check_books(state, balances)


def test_a_campaign_with_three_fronts_and_a_loan() -> None:
    """360 months of the whole turn: the accountant's front and two more, laundering at their
    ceilings, and a loan; the books balance and every bridge entry is a laundering bridge.
    PL-M7b: with conflict off, so the home plaza the fronts stand in is never lost to a war (a
    lost plaza's fronts are written off by PL-M6's rule, tested there and in the conflict
    properties)."""
    game = Game(conflict_disabled(DATA), seed=5, background="accountant")
    game.act(Borrow(1, 5_000_000))
    game.act(SetLaundering(1, 500_000))
    for _ in range(360):
        books = game.state.sub(Books)
        if len(books.fronts) < 3:
            try:  # a second and third front, once the cash allows (PL-M19: one of a type)
                kind = "hospitality" if len(books.fronts) == 1 else "property"
                game.act(BuyFront(kind, HOME))
                game.act(SetLaundering(game.state.sub(Books).fronts[-1].id, 500_000))
            except BooksRuleError:
                pass
        result = game.advance(1)
        check_entries(result.ledger_entries)
        check_books(game.state, game.balances)
    assert len(game.state.sub(Books).fronts) == 3

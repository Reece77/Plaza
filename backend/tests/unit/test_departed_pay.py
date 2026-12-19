"""PL-M10c sub-task 5 (PL-M4 follow-up b; ADR PL-0020 section 3): pay owed to a member who
leaves is settled at once if dirty cash covers it, and otherwise written off; nobody who has
left is owed."""

from __future__ import annotations

from dataclasses import replace

from hypothesis import given
from hypothesis import strategies as st
from simcore.kernel.ledger import apply_entries

from plaza.sim.books import DIRTY_CASH, chart
from plaza.sim.books_state import Books, PayOwed
from plaza.sim.data_models import GameData
from plaza.sim.members import Members
from plaza.sim.missed_pay import PAY_OWED, PAY_WRITTEN_OFF, settle_departed
from plaza.sim.recruitment import DEPARTED_PAY_ITEM
from plaza.sim.seizure import seize
from plaza.sim.state import PLAYER_ORG_ID
from tests.support import Game, rivals_disabled


def _books(*owed: tuple[int, int]) -> Books:
    return Books().with_owed(tuple(PayOwed(p, c, 1) for p, c in owed))


def _lines(entries: object) -> dict[str, int]:
    out: dict[str, int] = {}
    for e in entries:  # type: ignore[attr-defined]
        assert sum(ln.amount for ln in e.lines) == 0
        for ln in e.lines:
            out[ln.account] = out.get(ln.account, 0) + ln.amount
    return out


def test_a_leaver_is_paid_when_cash_covers_the_debt() -> None:
    out = settle_departed(_books((3, 4_000)), 5, PLAYER_ORG_ID, 10_000, frozenset())
    assert out.books.owed == () and (out.paid, out.written_off) == (1, 0)
    assert out.cash == 6_000
    assert _lines(out.entries) == {PAY_OWED: 4_000, DIRTY_CASH: -4_000}


def test_a_leaver_is_written_off_when_cash_falls_short() -> None:
    out = settle_departed(_books((3, 4_000)), 5, PLAYER_ORG_ID, 3_999, frozenset())
    assert out.books.owed == () and (out.paid, out.written_off) == (0, 1)
    assert out.cash == 3_999
    assert _lines(out.entries) == {PAY_OWED: 4_000, PAY_WRITTEN_OFF: -4_000}


def test_staff_stay_owed_and_leavers_are_settled_in_id_order() -> None:
    books = _books((2, 3_000), (4, 3_000), (6, 500))
    out = settle_departed(books, 5, PLAYER_ORG_ID, 3_200, frozenset({6}))
    # Person 2 is paid; person 4's whole debt no longer fits and is written off.
    assert [o.person_id for o in out.books.owed] == [6]
    assert (out.paid, out.written_off, out.cash) == (1, 1, 200)
    assert _lines(out.entries) == {PAY_OWED: 6_000, DIRTY_CASH: -3_000, PAY_WRITTEN_OFF: -3_000}


def test_nothing_moves_when_every_owed_member_is_still_staff() -> None:
    books = _books((2, 3_000))
    out = settle_departed(books, 5, PLAYER_ORG_ID, 0, frozenset({2}))
    assert out.books is books and out.entries == () and out.cash == 0


@given(
    debts=st.lists(st.integers(1, 50_000), min_size=0, max_size=8),
    staying=st.sets(st.integers(0, 7)),
    cash=st.integers(0, 200_000),
)
def test_departure_sweep_invariants(debts: list[int], staying: set[int], cash: int) -> None:
    books = _books(*((i, c) for i, c in enumerate(debts)))
    staff = frozenset(staying)
    out = settle_departed(books, 5, PLAYER_ORG_ID, cash, staff)
    assert {o.person_id for o in out.books.owed} <= staff
    assert 0 <= out.cash <= cash
    lines = _lines(out.entries)
    left = sum(c for i, c in enumerate(debts) if i not in staff)
    assert lines.get(PAY_OWED, 0) == left
    assert -lines.get(DIRTY_CASH, 0) == cash - out.cash
    assert out.paid + out.written_off == sum(1 for i in range(len(debts)) if i not in staff)


def _bal(game: Game, code: str) -> int:
    return sum(v for (e, c, *_), v in game.balances.items() if e == PLAYER_ORG_ID and c == code)


def test_a_member_who_leaves_owed_is_settled_by_the_next_month(data: GameData) -> None:
    data = rivals_disabled(data)
    game = Game(data)
    out = seize(game.state, game.balances, "dirty_cash", 0, _bal(game, DIRTY_CASH), data)
    game.state = out.state
    game.balances = apply_entries(game.balances, out.entries, chart(data))
    game.advance(1)
    owed = game.state.sub(Books).owed
    assert owed
    leaver = owed[0].person_id
    members = game.state.sub(Members)
    ended = tuple(
        replace(e, status="ended", end_turn=game.state.turn, end_reason="fired")
        if e.person_id == leaver
        else e
        for e in members.employments
    )
    game.state = game.state.with_sub(replace(members, employments=ended))
    result = game.advance(1)
    books = game.state.sub(Books)
    assert leaver not in {o.person_id for o in books.owed}
    assert _bal(game, PAY_OWED) == -books.pay_owed_cents
    items = [i for i in result.log_items if i.kind == DEPARTED_PAY_ITEM]
    assert len(items) == 1
    params = dict(items[0].params)
    assert params["paid"] + params["written_off"] == 1

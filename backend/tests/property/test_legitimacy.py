"""PL-M19's invariants under any mix of the group's actions and months: the clean book holds
exactly the fronts and levels recorded, a clock never exceeds the months since joining, and
counted wealth never exceeds book value."""

from __future__ import annotations

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from plaza.balance.game import Game
from plaza.sim.books_actions import BuyFront, SellFront, SetLaundering
from plaza.sim.books_state import Books
from plaza.sim.data_models import GameData
from plaza.sim.legitimacy.actions import (
    ASSETS,
    DeclareExit,
    ExpandBusiness,
    FoundGroup,
    JoinGroup,
    LeaveGroup,
    WithdrawExit,
)
from plaza.sim.legitimacy.rules import counted_cents, value_cents
from plaza.sim.legitimacy.state import Legitimacy
from tests.exit_support import CLEAN_CASH, FRONTS, HOME, MILLION, post, value_of, with_legitimacy

FRONT = st.integers(1, 3)
MOVES = st.one_of(
    st.sampled_from(["retail", "hospitality", "property"]).map(lambda k: BuyFront(k, HOME)),
    st.just(FoundGroup()),
    FRONT.map(JoinGroup),
    FRONT.map(LeaveGroup),
    FRONT.map(ExpandBusiness),
    FRONT.map(SellFront),
    FRONT.map(lambda i: SetLaundering(i, 100_000)),
    st.just(DeclareExit()),
    st.just(WithdrawExit()),
    st.just("month"),
)


@settings(max_examples=25, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(seed=st.integers(1, 50), moves=st.lists(MOVES, max_size=25))
def test_the_books_clocks_and_counts_hold(data: GameData, seed: int, moves: list[object]) -> None:
    leg = data.balance.legitimacy
    fast = with_legitimacy(
        data, clean_months=3, trace=leg.trace.model_copy(update={"base_bp": 5000})
    )
    game = Game(fast, seed)
    post(game, CLEAN_CASH, 50 * MILLION)
    for move in [FoundGroup(), BuyFront("retail", HOME), FoundGroup(), *moves]:
        if move == "month":
            if game.active:
                game.month()
        else:
            game.attempt(move)  # type: ignore[arg-type]
        state = game.state
        books, group = state.sub(Books), state.sub(Legitimacy)
        assert value_of(game, FRONTS) == sum(f.book_value_cents for f in books.fronts)
        assert value_of(game, ASSETS) == sum(b.built_cents for b in group.businesses)
        for b in group.businesses:
            assert 0 <= b.clean_months <= state.turn - b.joined_turn
            assert 0 <= counted_cents(state, fast, b) <= value_cents(state, b)
            front = books.front(b.front_id)
            assert front is not None and front.planned_cents == 0

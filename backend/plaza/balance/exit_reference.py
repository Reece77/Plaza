"""The legitimacy exit's reference players (PL-M19 calibration; ADR PL-0018).

`ExitOverlay` adds the same exit behaviour to any strategy, from shown facts only: once it is
`START_TURN` it founds the group, moves every front in, brings the leader's account back, buys
the missing front types and expands, dearest first, until the group holds a fifth more than
the threshold, and declares whenever the screen shows every condition met.
A plain strategy never declares, so its exit rate is 0 by construction; each of the five is
read plain and with the overlay (Reece, question 8).

`LaundererToExit` is the Accountant with the overlay, started earlier, and a dirty side wound
down as the exit nears.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, ClassVar, Final

from plaza.balance.game import Game
from plaza.balance.strategies import (
    Aggressive,
    Cautious,
    Importer,
    Launderer,
    Warlord,
)
from plaza.sim.books import cash
from plaza.sim.books_actions import BuyFront, PayBack
from plaza.sim.books_state import Books
from plaza.sim.books_views import front_type_views
from plaza.sim.data_models import GameData
from plaza.sim.fronts import LEADER_ACCOUNT, balance_of
from plaza.sim.legitimacy.actions import DeclareExit, ExpandBusiness, FoundGroup, JoinGroup
from plaza.sim.legitimacy.rules import conditions, group_value_cents
from plaza.sim.legitimacy.state import Legitimacy
from plaza.sim.state import PLAYER_ORG_ID

BP: Final = 10_000  # tunable-exempt: basis points in one


class ExitOverlay(Game):
    """The exit behaviour, mixed in before a strategy."""

    START_TURN: ClassVar[int] = 120  # tunable-exempt: January 2016, ten years in
    SPARE_BP: ClassVar[int] = 12_000  # tunable-exempt: group value sought, over the threshold

    def before_turn(self) -> None:
        super().before_turn()
        if self.state.turn >= self.START_TURN:
            self.exit_moves()

    def exit_moves(self) -> None:
        state, bal = self.state, self.data.balance.legitimacy
        if not state.sub(Books).fronts:
            self._buy_business()
        if not state.sub(Legitimacy).founded and not self.attempt(FoundGroup()):
            return
        for front in self.state.sub(Books).fronts:
            if self.state.sub(Legitimacy).business(front.id) is None:
                self.attempt(JoinGroup(front.id))
        if group_value_cents(self.state) * BP < bal.threshold_cents * self.SPARE_BP:
            back = balance_of(self.balances, LEADER_ACCOUNT)
            if back > 0:
                self.attempt(PayBack(back))
            while self._buy_business() or self._expand():
                pass
        if all(c.met for c in conditions(self.state, self.data)):
            self.attempt(DeclareExit())

    def _clean(self) -> int:
        return cash(self.balances, PLAYER_ORG_ID)[1]

    def _buy_business(self) -> bool:
        """The dearest front type clean cash covers in a held plaza that lacks it."""
        clean = self._clean()
        for v in sorted(front_type_views(self.state, self.data), key=lambda v: -v.price_cents):
            if v.plaza_ids and v.price_cents <= clean:
                return self.attempt(BuyFront(v.key, min(v.plaza_ids)))
        return False

    def _expand(self) -> bool:
        """The next level, dearest type first."""
        books = self.state.sub(Books)

        def price(front_id: int) -> int:
            front = books.front(front_id)
            ftype = None if front is None else self.data.front_types.by_key(front.type)
            return 0 if ftype is None else ftype.price_cents

        ids = [b.front_id for b in self.state.sub(Legitimacy).businesses]
        return any(
            self.attempt(ExpandBusiness(i)) for i in sorted(ids, key=lambda i: (-price(i), i))
        )


class CautiousExit(ExitOverlay, Cautious):
    pass


class AggressiveExit(ExitOverlay, Aggressive):
    pass


class LaundererExit(ExitOverlay, Launderer):
    pass


class WarlordExit(ExitOverlay, Warlord):
    pass


class ImporterExit(ExitOverlay, Importer):
    pass


class LaundererToExit(ExitOverlay, Launderer):
    """The Accountant aiming at the exit: it founds the group two years earlier, and once a
    business's clock nears the bar it stops growing and lowers its plans, as `Cautious` does
    when heat is raised, until the exit is settled."""

    START_TURN: ClassVar[int] = 96  # tunable-exempt: January 2014
    WIND_DOWN_MONTHS: ClassVar[int] = 12  # tunable-exempt: before the clock fills

    def hot(self) -> bool:
        from_month = self.data.balance.legitimacy.clean_months - self.WIND_DOWN_MONTHS
        near = any(b.clean_months >= from_month for b in self.state.sub(Legitimacy).businesses)
        return near or super().hot()


EXIT_PLAYERS: Final[dict[str, Callable[[GameData, int], Any]]] = {
    "cautious/exit": CautiousExit,
    "aggressive/exit": AggressiveExit,
    "launderer/exit": LaundererExit,
    "warlord/exit": WarlordExit,
    "importer/exit": ImporterExit,
    "launderer-to-exit": LaundererToExit,
}

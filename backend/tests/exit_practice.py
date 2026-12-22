"""PL-M19's practice saves, `exit-ready` and `exit-fails`: `LaundererToExit` played up to the
first month in which every exit condition reads as met, with the exit left to Reece. What the
review then brings is the seed's: with no further move but Continue, it ends in a lawful exit
on `exit-ready`'s pinned seed and in a broken condition on `exit-fails`'."""

from __future__ import annotations

from typing import Any

from simcore.kernel.ledger import LedgerBalances, LedgerEntry, apply_entries
from simcore.state import CoreState
from simcore.turn import TurnResult

from plaza.balance.exit_reference import LaundererToExit
from plaza.db import saves
from plaza.sim.actions import Action, apply_action
from plaza.sim.books import cash, chart
from plaza.sim.data_models import GameData
from plaza.sim.legitimacy.actions import DeclareExit
from plaza.sim.legitimacy.rules import broken
from plaza.sim.legitimacy.state import Legitimacy
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.streams import rng_factory


class ReadyPlayer(LaundererToExit):
    """The player, which never declares. `driven` mixes `SaveDriven` in after it, which makes
    the save and holds its path."""

    path: Any

    def __init__(self, data: GameData, seed: int = 1) -> None:
        from tests.practice import SaveDriven

        SaveDriven.__init__(self, data, seed)  # type: ignore[arg-type]
        self.setup()

    def attempt(self, action: Action) -> bool:
        return False if isinstance(action, DeclareExit) else super().attempt(action)

    def _act(self, state: CoreState, action: Action) -> CoreState:
        # The player tries moves the game may refuse, and `run_action` drops the kept state on
        # a refusal, so that the next move reads the whole save again. A refusal is therefore
        # found in memory (it raises here); every move the game accepts goes through the save.
        dirty, _clean = cash(self.balances, PLAYER_ORG_ID)
        rng = rng_factory(state.meta.master_seed)
        seq = len(self.actions) + 1
        apply_action(state, action, self.data, rng, seq, dirty, balances=self.balances)
        out = saves.run_action(self.path, self.data, action)
        self.actions.append((state.turn, len(self.actions) + 1, action))
        self.log.extend(out.log)
        self.balances = apply_entries(self.balances, out.entries, chart(self.data))
        return out.state

    def advance(self) -> TurnResult:
        result = saves.run_turn(self.path, self.data)
        self.state, self.balances = result.new_state, dict(result.balances)
        self.log.extend(result.log_items)
        return result

    def month(self) -> TurnResult:
        self.before_turn()
        return self.advance()


class PureReadyPlayer(LaundererToExit):
    """The same player in memory, keeping its ledger entries for the e2e fixture's writer."""

    def __init__(self, data: GameData, seed: int = 1) -> None:
        from tests.exit_support import restoring_entries

        self.entries: list[LedgerEntry] = []
        super().__init__(data, seed)
        self.entries = restoring_entries(data, self.balances)

    def attempt(self, action: Action) -> bool:
        return False if isinstance(action, DeclareExit) else super().attempt(action)

    def _act(self, state: CoreState, action: Action) -> CoreState:
        dirty, _clean = cash(self.balances, PLAYER_ORG_ID)
        seq = len(self.actions) + 1
        out = apply_action(state, action, self.data, self.rng, seq, dirty, balances=self.balances)
        self.actions.append((state.turn, seq, action))
        self.entries.extend(out.entries)
        self.balances = apply_entries(self.balances, out.entries, chart(self.data))
        self.log.extend(out.log)
        return out.state

    def advance(self) -> TurnResult:
        result = super().advance()
        self.entries.extend(result.ledger_entries)
        return result


def exit_ready(state: CoreState, data: GameData, _balances: LedgerBalances) -> bool:
    """A founded group with every condition met, by the shown facts."""
    return state.sub(Legitimacy).founded and not broken(state, data)

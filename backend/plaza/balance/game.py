"""PL-M9c: the pure game a reference player drives, in memory.

`Game` holds the state, the ledger balances and the RNG factory, applies the player's actions
through the game's dispatcher and plays each month with `advance_turn`. A player overrides
`before_turn` (calling `super().before_turn()` so mixed-in behaviour still runs). The practice
tool runs the same players through a save by overriding `_act` and `advance`.

This is `tests/load.py`'s `PureGame`, owned here; `PureGame` stays for PL-M3a.1's load.
"""

from __future__ import annotations

from simcore.kernel.errors import SimError
from simcore.kernel.ledger import LedgerBalances, apply_entries
from simcore.kernel.log import LogItem
from simcore.kernel.rng import RngFactory
from simcore.state import CoreState
from simcore.turn import TurnResult

from plaza.sim.actions import Action, apply_action
from plaza.sim.books import cash, chart
from plaza.sim.data_models import GameData
from plaza.sim.decisions import Decisions
from plaza.sim.setup import new_game
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.streams import rng_factory
from plaza.sim.turn import advance_turn


class Game:
    """A pure game and its player. Subclasses are players."""

    background: str = "smuggler"
    lean: str = ""  # PL-M18: the persona lean, the family setting and the length at New game
    family: str = "none"
    dynasty: bool = False
    data: GameData
    rng: RngFactory
    state: CoreState
    balances: LedgerBalances

    def __init__(self, data: GameData, seed: int = 1) -> None:
        game = new_game(
            name=f"balance{seed}",
            master_seed=seed,
            org_name="The Organisation",
            leader_name="The Leader",
            background=self.background,
            scenario_id=data.scenarios.default_scenario,
            difficulty=data.scenarios.default_difficulty,
            ironman=False,
            data=data,
            lean=self.lean,
            family=self.family,
            dynasty=self.dynasty,
        )
        self.data, self.seed, self.rng, self.state = data, seed, rng_factory(seed), game.state
        self.balances = apply_entries({}, game.ledger_entries, chart(data))
        self.log: list[LogItem] = []
        self.actions: list[tuple[int, int, Action]] = []  # (turn, seq, action)
        self.setup()

    # --- the player's hooks ---------------------------------------------------------------

    def setup(self) -> None:
        """The player's moves at New game, before the first month."""

    def before_turn(self) -> None:
        """The player's moves for the month about to be played."""

    # --- the game ---------------------------------------------------------------------------

    @property
    def active(self) -> bool:
        return self.state.meta.status == "active"

    def _act(self, state: CoreState, action: Action) -> CoreState:
        seq = len(self.actions) + 1
        dirty_cash, _clean = cash(self.balances, PLAYER_ORG_ID)
        out = apply_action(
            state, action, self.data, self.rng, seq, dirty_cash, balances=self.balances
        )
        self.actions.append((state.turn, seq, action))
        self.balances = apply_entries(self.balances, out.entries, chart(self.data))
        self.log.extend(out.log)
        return out.state

    def _try(self, state: CoreState, action: Action) -> CoreState:
        """Apply `action` to `state`; a refusal (the game's rules) leaves it as it was."""
        try:
            return self._act(state, action)
        except SimError:
            return state

    def attempt(self, action: Action) -> bool:
        """Apply `action` to the game's state; False when the game refuses it."""
        try:
            self.state = self._act(self.state, action)
        except SimError:
            return False
        return True

    def advance(self) -> TurnResult:
        result = advance_turn(self.state, Decisions(), self.rng, self.data, self.balances)
        self.state, self.balances = result.new_state, dict(result.balances)
        self.log.extend(result.log_items)
        return result

    def month(self) -> TurnResult:
        self.before_turn()
        return self.advance()

"""Shared helpers for Plaza's tests: a new save, and playing the pure sim in memory."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from simcore.kernel.ledger import apply_entries
from simcore.state import CoreState
from simcore.turn import TurnResult

from plaza.db import saves
from plaza.sim.books import chart
from plaza.sim.data_models import GameData
from plaza.sim.decisions import Decisions
from plaza.sim.setup import new_game
from plaza.sim.streams import rng_factory
from plaza.sim.turn import advance_turn

BACKGROUNDS = ("smuggler", "producer", "enforcer", "accountant", "fixer")


def make_save(save_dir: Path, data: GameData, slug: str = "t", seed: int = 7, **kw: object) -> Path:
    args: dict[str, object] = {
        "org_name": "The Organisation",
        "leader_name": "The Leader",
        "background": "smuggler",
    }
    args.update(kw)
    saves.create_save(save_dir, slug, data=data, seed=seed, **args)  # type: ignore[arg-type]
    return saves.open_save(save_dir, slug)


@dataclass
class Played:
    results: list[TurnResult]
    state: CoreState


def play(data: GameData, seed: int, turns: int, background: str = "smuggler") -> Played:
    """The pure sim alone, in memory: new game then `turns` months."""
    game = new_game(
        name=f"s{seed}",
        master_seed=seed,
        org_name="The Organisation",
        leader_name="The Leader",
        background=background,
        scenario_id=data.scenarios.default_scenario,
        difficulty=data.scenarios.default_difficulty,
        ironman=False,
        data=data,
    )
    balances = apply_entries({}, game.ledger_entries, chart(data.balance))
    state, rng, results = game.state, rng_factory(seed), []
    for _ in range(turns):
        result = advance_turn(state, Decisions(), rng, data, balances)
        results.append(result)
        state, balances = result.new_state, dict(result.balances)
    return Played(results, state)


class Game:
    """The pure sim with the player's actions, in memory (PL-M1b): a new game, actions applied
    at once with their sequence numbers, and months played."""

    def __init__(
        self,
        data: GameData,
        seed: int = 7,
        background: str = "smuggler",
        leader_name: str = "The Leader",
    ) -> None:
        game = new_game(
            name=f"g{seed}",
            master_seed=seed,
            org_name="The Organisation",
            leader_name=leader_name,
            background=background,
            scenario_id=data.scenarios.default_scenario,
            difficulty=data.scenarios.default_difficulty,
            ironman=False,
            data=data,
        )
        self.data = data
        self.rng = rng_factory(seed)
        self.state = game.state
        self.balances = apply_entries({}, game.ledger_entries, chart(data.balance))
        self.seq = 0
        self.results: list[TurnResult] = []
        self.action_log: list[object] = []

    def act(self, action: object) -> object:
        from plaza.sim.actions import apply_action

        self.seq += 1
        out = apply_action(self.state, action, self.data, self.rng, self.seq)  # type: ignore[arg-type]
        self.state = out.state
        self.balances = apply_entries(self.balances, out.entries, chart(self.data.balance))
        self.action_log.append(out)
        return out

    def advance(self, turns: int = 1) -> TurnResult:
        result = None
        for _ in range(turns):
            result = advance_turn(self.state, Decisions(), self.rng, self.data, self.balances)
            self.results.append(result)
            self.state, self.balances = result.new_state, dict(result.balances)
        assert result is not None
        return result

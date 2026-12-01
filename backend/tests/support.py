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


def started(data: GameData, seed: int = 7) -> CoreState:
    """A new game's state (turn 0), no month played."""
    return new_game(
        name=f"s{seed}",
        master_seed=seed,
        org_name="The Organisation",
        leader_name="The Leader",
        background="smuggler",
        scenario_id=data.scenarios.default_scenario,
        difficulty=data.scenarios.default_difficulty,
        ironman=False,
        data=data,
    ).state


def with_extra_members(state: CoreState, count: int, rank: str | None = None) -> CoreState:
    """`count` more members, copies of the starting crew (not the leader) with new ids, for
    tests that need a larger organisation before recruitment exists. `rank` overrides their
    rank."""
    from dataclasses import replace

    from simcore.people.models import Employment

    from plaza.sim.members import Members

    m = state.sub(Members)
    crew = [p for p in m.people if not p.is_founder]
    next_id = max(p.id for p in m.people) + 1
    people, jobs, reveals = list(m.people), list(m.employments), list(m.reveals)
    for n in range(count):
        src = crew[n % len(crew)]
        pid = next_id + n
        people.append(replace(src, id=pid, level=rank or src.level))
        jobs.append(Employment(id=pid, person_id=pid, entity_id=1, start_turn=state.turn))
        rev = next(r for r in m.reveals if r.person_id == src.id)
        reveals.append(replace(rev, person_id=pid))
    reveals.sort(key=lambda r: (r.observer_id, r.person_id))
    return state.with_sub(Members(tuple(people), tuple(jobs), tuple(reveals)))


def play_from(state: CoreState, data: GameData, turns: int) -> CoreState:
    """The pure sim from a given state (empty balances; no ledger in play), `turns` months."""
    rng = rng_factory(state.meta.master_seed)
    balances: dict[tuple[int, str, str], int] = {}
    for _ in range(turns):
        result = advance_turn(state, Decisions(), rng, data, balances)
        state, balances = result.new_state, dict(result.balances)
    return state

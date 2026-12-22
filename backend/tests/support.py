"""Shared helpers for Plaza's tests: a new save, and playing the pure sim in memory."""

from __future__ import annotations

from collections.abc import Callable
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


def play(
    data: GameData,
    seed: int,
    turns: int,
    background: str = "smuggler",
    start: Callable[[CoreState], CoreState] | None = None,
    to_the_end: bool = False,
) -> Played:
    """The pure sim alone, in memory: new game then `turns` months. `start`, if given,
    changes the new game's state before the first month (PL-M3b: a game with no site).
    `to_the_end` stops early, without error, if the game ends first (PL-M5b: a leader captured
    with no successor ends a game, PL-0007 section 5)."""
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
    balances = apply_entries({}, game.ledger_entries, chart(data))
    state = game.state if start is None else start(game.state)
    rng, results = rng_factory(seed), []
    for _ in range(turns):
        if to_the_end and state.meta.status != "active":
            break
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


def opening_balances(data: GameData) -> dict[tuple[int, str, str], int]:
    """A new game's ledger: the dirty stake, its only opening entry."""
    stake = new_game(
        name="o",
        master_seed=0,
        org_name="The Organisation",
        leader_name="The Leader",
        background="smuggler",
        scenario_id=data.scenarios.default_scenario,
        difficulty=data.scenarios.default_difficulty,
        ironman=False,
        data=data,
    ).ledger_entries
    return dict(apply_entries({}, stake, chart(data)))


def play_from(state: CoreState, data: GameData, turns: int) -> CoreState:
    """The pure sim from a given state, `turns` months, from a new game's ledger (the dirty
    stake): since PL-M4 payroll is gated on dirty cash, so an empty ledger would miss pay."""
    rng = rng_factory(state.meta.master_seed)
    balances = opening_balances(data)
    for _ in range(turns):
        result = advance_turn(state, Decisions(), rng, data, balances)
        state, balances = result.new_state, dict(result.balances)
    return state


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
        self.balances = apply_entries({}, game.ledger_entries, chart(data))
        self.seq = 0
        self.results: list[TurnResult] = []
        self.action_log: list[object] = []

    def act(self, action: object) -> object:
        from plaza.sim.actions import apply_action

        self.seq += 1
        out = apply_action(
            self.state,
            action,
            self.data,
            self.rng,
            self.seq,
            balances=self.balances,  # type: ignore[arg-type]
        )
        self.state = out.state
        self.balances = apply_entries(self.balances, out.entries, chart(self.data))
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


def prices_still(data: GameData) -> GameData:
    """The same data with PL-M14b's price walk never starting (every price as before it)."""
    from simcore.data import DataSet

    abroad = data.balance.abroad
    walk = abroad.price_walk.model_copy(update={"from_year": 9999})
    sections = dict(data._set._sections)
    sections["balance"] = data.balance.model_copy(
        update={"abroad": abroad.model_copy(update={"price_walk": walk})}
    )
    return GameData(DataSet(sections))  # type: ignore[arg-type]


def agency_disabled(data: GameData) -> GameData:
    """The game's data with `agency.enabled: false` (PL-M5b's equivalence switch: no agency
    phase, PL-M3c's flat seizure rates, no informants or people feeds)."""
    from simcore.data import DataSet

    agency = data.balance.agency.model_copy(update={"enabled": False})
    balance = data.balance.model_copy(update={"agency": agency})
    sections = dict(data._set._sections)
    sections["balance"] = balance
    return GameData(DataSet(sections))  # type: ignore[arg-type]


def rival_research_disabled(data: GameData) -> GameData:
    """The game's data with `research.rivals_enabled: false` (PL-M11's equivalence switch: no
    rival researches, so with the player researching nothing every sub-state but `research`
    runs as on `main`)."""
    from simcore.data import DataSet

    research = data.balance.research.model_copy(update={"rivals_enabled": False})
    balance = data.balance.model_copy(update={"research": research})
    sections = dict(data._set._sections)
    sections["balance"] = balance
    return GameData(DataSet(sections))  # type: ignore[arg-type]


def rival_research_ungated(data: GameData) -> GameData:
    """The game's data with `research.rival_cash_months: 0`: a rival starts a project whatever
    its cash (PL-M11's tests of when rivals may research)."""
    from simcore.data import DataSet

    research = data.balance.research.model_copy(update={"rival_cash_months": 0})
    balance = data.balance.model_copy(update={"research": research})
    sections = dict(data._set._sections)
    sections["balance"] = balance
    return GameData(DataSet(sections))  # type: ignore[arg-type]


def with_eras(data: GameData, **update: object) -> GameData:
    """The game's data with PL-M12's `eras` keys changed (`enabled=False` is its equivalence
    switch: PL-M11's game exactly)."""
    from simcore.data import DataSet

    eras = data.balance.eras.model_copy(update=update)
    sections = dict(data._set._sections)
    sections["balance"] = data.balance.model_copy(update={"eras": eras})
    return GameData(DataSet(sections))  # type: ignore[arg-type]


def rivals_disabled(data: GameData) -> GameData:
    """The game's data with `rivals.enabled: false` (PL-M7a's equivalence switch: no rival is
    generated or acts, so every earlier sub-state runs as on `main`)."""
    from simcore.data import DataSet

    rivals = data.balance.rivals.model_copy(update={"enabled": False})
    balance = data.balance.model_copy(update={"rivals": rivals})
    sections = dict(data._set._sections)
    sections["balance"] = balance
    return GameData(DataSet(sections))  # type: ignore[arg-type]


def conflict_disabled(data: GameData) -> GameData:
    """The game's data with `conflict.enabled: false` (PL-M7b's equivalence switch: no war
    opens, so a plaza the player holds is never lost to a rival)."""
    from simcore.data import DataSet

    conflict = data.balance.conflict.model_copy(update={"enabled": False})
    balance = data.balance.model_copy(update={"conflict": conflict})
    sections = dict(data._set._sections)
    sections["balance"] = balance
    return GameData(DataSet(sections))  # type: ignore[arg-type]


def events_disabled(data: GameData) -> GameData:
    """The game's data with `events.enabled: false` (PL-M8's equivalence switch: no event is
    drawn or answered, so earlier milestones' calibration targets read as on `main`; Reece's
    decision on PL-M8 question 7)."""
    from simcore.data import DataSet

    events = data.balance.events.model_copy(update={"enabled": False})
    balance = data.balance.model_copy(update={"events": events})
    sections = dict(data._set._sections)
    sections["balance"] = balance
    return GameData(DataSet(sections))  # type: ignore[arg-type]


def quality_disabled(data: GameData) -> GameData:
    """The game's data with `market_quality.enabled: false` (PL-M7d's equivalence switch:
    cuts read as none, and reputation and harm feed nothing)."""
    from simcore.data import DataSet

    quality = data.balance.market_quality.model_copy(update={"enabled": False})
    balance = data.balance.model_copy(update={"market_quality": quality})
    sections = dict(data._set._sections)
    sections["balance"] = balance
    return GameData(DataSet(sections))  # type: ignore[arg-type]


def leader_disabled(data: GameData) -> GameData:
    """The game's data with every PL-M18 source off (PL-M18's equivalence switch, test-only):
    no stress source or relief, no persona effect, no death of age or at risk. The leader phase
    then posts, draws and moves nothing outside its own sub-states."""
    from simcore.data import DataSet

    lb = data.balance.leader
    zero = {k: 0.0 for k in lb.stress.model_fields if k != "comfort_share_bp"}
    zero |= {"heat_from_band": 4}
    stress = lb.stress.model_copy(update=zero)
    mortality = lb.mortality.model_copy(update={"mult": 0.0})
    risk = lb.risk.model_copy(update={"death_bp": 0})
    leader_bal = lb.model_copy(
        update={"stress": stress, "mortality": mortality, "risk": risk, "burnout_share_bp": 10_000}
    )
    balance = data.balance.model_copy(update={"leader": leader_bal})
    lifestyles = tuple(x.model_copy(update={"stress": 0.0}) for x in data.leader.lifestyles)
    leader_file = data.leader.model_copy(update={"effects": (), "lifestyles": lifestyles})
    sections = dict(data._set._sections)
    sections["balance"] = balance
    sections["leader"] = leader_file
    return GameData(DataSet(sections))  # type: ignore[arg-type]

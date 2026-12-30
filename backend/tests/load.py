"""PL-M3a decision 18's load (PL-M3a.1 sub-task 1): a deterministic player for turn-time
readings and the persistence equivalence tests.

Each month, before the turn: keep one recruitment search open all campaign (vouched, couriers,
in the home plaza's zone), so recruits keep arriving; meet every open recruit and offer their
ask while members and pending offers stay under `TARGET` (the rest are never hired); and each
January from the second year, form a crew of the `CREW` newest members directly under the leader and
assign it to the lowest-id unaligned plaza next to one held (a claim). The player draws
nothing of its own; the actions' draws are the game's.

`succession` (PL-M20; the turn-time loads only): the player also keeps a successor in rank, as a
player who means to reach 2035 does, and whoever leads opens the searches. Without it the load
ended whenever the leader was convicted, so each retune of the agency sent the gate to look for a
new seed, and by PL-M20 only one of 60 was left.

`act` applies one action and returns the new state: the pure dispatcher (`pure_act`) or the
save's `run_action`, so the same player drives both.
"""

from __future__ import annotations

import math
import statistics
import time
from collections.abc import Callable
from copy import copy
from pathlib import Path
from typing import Final

from simcore.kernel.errors import SimError
from simcore.kernel.ledger import apply_entries
from simcore.kernel.log import LogItem
from simcore.org.models import OrgState
from simcore.state import CoreState
from simcore.turn import TurnResult
from simcore_db.turns import run_in_transaction
from sqlalchemy.orm import Session

from plaza.db import saves
from plaza.db.state_io import insert_new, write_log
from plaza.sim.actions import Action, MakeOffer, Meet, OpenSearch, Promote, apply_action
from plaza.sim.books import cash, chart
from plaza.sim.council import rank_at_least
from plaza.sim.data_models import GameData
from plaza.sim.decisions import Decisions
from plaza.sim.members import LEADER_ID, Members
from plaza.sim.org_actions import CreateUnit, MoveMember
from plaza.sim.recruitment import Recruitment
from plaza.sim.rivals_state import Rivals
from plaza.sim.setup import new_game
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.streams import rng_factory
from plaza.sim.structure import player_person
from plaza.sim.territory import neighbour_ids
from plaza.sim.territory_actions import AssignUnit
from plaza.sim.territory_state import Territory
from plaza.sim.turn import advance_turn

TARGET = 60  # tunable-exempt: decision 18's headcount
CREW = 6  # tunable-exempt: members in each January's crew (decision 1 of PL-M3a.1)
FIRST_CREW_TURN = 12  # tunable-exempt: January of the second year

type Act = Callable[[CoreState, Action], CoreState]


def _home_zone(state: CoreState, data: GameData) -> str:
    home = state.sub(Territory).home_plaza_id
    return next(p.zone for p in data.plazas.plazas if p.id == home)


def _try(act: Act, state: CoreState, action: Action) -> CoreState:
    """Apply `action`; a refusal (the game's rules) leaves the state as it was."""
    try:
        return act(state, action)
    except SimError:
        return state


def _name_successor(state: CoreState, data: GameData, act: Act, leader: int) -> CoreState:
    """While nobody but the leader is of the council's holder rank, the longest-serving member
    who can be promoted to it is."""
    rank = data.balance.council.holder_min_rank
    members = state.sub(Members)
    staff = []
    for e in members.employments:
        person = members.person(e.person_id)
        if e.entity_id != PLAYER_ORG_ID or e.status != "active" or person is None:
            continue
        if person.id == leader or person.founding_member:
            continue
        if rank_at_least(data, person.level, rank):
            return state
        staff.append((e.start_turn, person.id))
    if not staff:
        return state
    _start, pid = min(staff)
    for _ in data.roles.ranks:  # one rank a step, never past `rank`
        person = state.sub(Members).person(pid)
        if person is None or rank_at_least(data, person.level, rank):
            break
        state = _try(act, state, Promote(pid))
    return state


def _recruit(
    state: CoreState, data: GameData, act: Act, target: int = TARGET, leader: int = LEADER_ID
) -> CoreState:
    rec, members = state.sub(Recruitment), state.sub(Members)
    count = len(members.active_ids(PLAYER_ORG_ID))
    if not any(s.status == "open" for s in rec.searches):
        state = _try(act, state, OpenSearch(leader, _home_zone(state, data), "courier", "vouched"))
    rec = state.sub(Recruitment)
    pending = {o.candidate_id for o in rec.offers if o.status == "pending"}
    for c in rec.candidates:
        if c.status != "open" or c.person_id in pending:
            continue
        if count + len(pending) >= target:
            break
        if c.interviewed_turn is None:
            state = _try(act, state, Meet(c.person_id))
        before = len(state.sub(Recruitment).offers)
        state = _try(act, state, MakeOffer(c.person_id, math.ceil(c.ask_cents / 12)))
        if len(state.sub(Recruitment).offers) > before:
            pending.add(c.person_id)
    return state


def _claim_target(state: CoreState, data: GameData) -> int | None:
    terr = state.sub(Territory)
    taken = {h.plaza_id for h in terr.holds}
    # PL-M7a: a rival's plaza or claim is not unaligned (the claim would be refused)
    taken |= {h.plaza_id for r in state.sub(Rivals).active() for h in r.holdings}
    near = {n for p in terr.held_ids() for n in neighbour_ids(data, p)}
    free = sorted(near - taken)
    return free[0] if free else None


def _crew(state: CoreState, data: GameData, act: Act, leader: int = LEADER_ID) -> CoreState:
    org = state.sub(OrgState)
    in_unit = {m.person_id for m in org.members}
    root = [
        pid
        for pid in state.sub(Members).active_ids(PLAYER_ORG_ID)
        if pid != leader and pid not in in_unit
    ]
    if len(root) < CREW:
        return state
    target = _claim_target(state, data)
    if target is None:
        return state
    unit_id = org.next_unit_id
    state = act(state, CreateUnit("crew", f"Crew {unit_id}"))
    for pid in sorted(root, reverse=True)[:CREW]:
        state = act(state, MoveMember(pid, unit_id))
    return _try(act, state, AssignUnit(unit_id, target))


def month_actions(
    state: CoreState,
    data: GameData,
    act: Act,
    target: int = TARGET,
    succession: bool = False,
) -> CoreState:
    """The player's actions for the month about to be played (`target`: the headcount the
    player recruits to; PL-M3c's logistics reference raises it to reach stage 3)."""
    leader = player_person(state) if succession else LEADER_ID
    state = _recruit(state, data, act, target, leader)
    if state.turn >= FIRST_CREW_TURN and state.turn % 12 == 0:
        state = _crew(state, data, act, leader)
    if succession and state.turn >= FIRST_CREW_TURN:
        state = _name_successor(state, data, act, leader)
    return state


class PureGame:
    """The pure sim in memory, driven by the player; the ledger entries and log are kept so
    the game can be written into a save (the timing gate's fixture)."""

    def __init__(self, data: GameData, seed: int = 1, succession: bool = False) -> None:
        self.succession = succession
        game = new_game(
            name=f"load{seed}",
            master_seed=seed,
            org_name="The Organisation",
            leader_name="The Leader",
            background="smuggler",
            scenario_id=data.scenarios.default_scenario,
            difficulty=data.scenarios.default_difficulty,
            ironman=False,
            data=data,
        )
        self.data, self.rng, self.state = data, rng_factory(seed), game.state
        self.balances = apply_entries({}, game.ledger_entries, chart(data))
        self.entries = list(game.ledger_entries)
        self.log: list[LogItem] = []
        self.actions: list[tuple[int, int, Action]] = []  # (turn, seq, action)

    def _act(self, state: CoreState, action: Action) -> CoreState:
        seq = len(self.actions) + 1
        dirty_cash, _clean = cash(self.balances, PLAYER_ORG_ID)
        out = apply_action(state, action, self.data, self.rng, seq, dirty_cash)
        self.actions.append((state.turn, seq, action))
        self.entries.extend(out.entries)
        self.balances = apply_entries(self.balances, out.entries, chart(self.data))
        self.log.extend(out.log)
        return out.state

    target = TARGET

    def month(self) -> TurnResult:
        self.state = month_actions(self.state, self.data, self._act, self.target, self.succession)
        result = advance_turn(self.state, Decisions(), self.rng, self.data, self.balances)
        self.state, self.balances = result.new_state, dict(result.balances)
        self.entries.extend(result.ledger_entries)
        self.log.extend(result.log_items)
        return result


def enter_all_regions(game: PureGame) -> None:
    """PL-M14: every region the player has not entered, entered now by the engine's own rule."""
    from plaza.sim.corridors import enter_region
    from plaza.sim.corridors_state import Corridors

    for region in game.data.corridors.regions:
        if region.flow is None or game.state.sub(Corridors).flow(region.id) is None:
            continue
        game.state, entries, log = enter_region(game.state, game.rng, game.data, region.id)
        game.balances = apply_entries(game.balances, entries, chart(game.data))
        game.entries.extend(entries)
        game.log.extend(log)


KEPT_EVERY: Final = 240  # tunable-exempt: months between the positions `played` keeps
_KEPT: dict[tuple[int, int, bool], tuple[GameData, dict[int, PureGame]]] = {}


def _copy_of(game: PureGame) -> PureGame:
    """The same position, to play on apart: states and entries are immutable, so only the
    game's own lists and balances are copied."""
    twin = copy(game)
    twin.balances = dict(game.balances)
    twin.entries, twin.log = list(game.entries), list(game.log)
    twin.actions = list(game.actions)
    return twin


def played(data: GameData, seed: int, months: int, succession: bool = False) -> PureGame:
    """The load played `months` months. PL-M14: the timing tests start from the same campaign,
    so its position is kept at `months` and every `KEPT_EVERY` months, and a later call plays
    on from the last one it can use (the same game: it is seeded and its randomness derived)."""
    _data, kept = _KEPT.setdefault((id(data), seed, succession), (data, {}))
    start = max((t for t in kept if t <= months), default=None)
    game = PureGame(data, seed, succession) if start is None else _copy_of(kept[start])
    for turn in range(start or 0, months):
        game.month()
        if (turn + 1) % KEPT_EVERY == 0:
            kept[turn + 1] = _copy_of(game)
    kept[months] = _copy_of(game)
    return game


def written_save(
    save_dir: Path,
    data: GameData,
    slug: str,
    months: int,
    seed: int = 1,
    switch: tuple[int, GameData] | None = None,
    enter_all: int | None = None,
    succession: bool = False,
) -> Path:
    """The load played `months` months in the pure sim, then written into a new save by the
    reference writer (the timing gate's fixture; the equivalence tests show the pure route
    and the save route give the same save). PL-M11: `switch` (turn, data) plays on from that
    turn with other data (the research timing gate's ungated rivals). PL-M14: `enter_all`, the
    turn at which every unentered region is entered (the corridors timing gate)."""
    turns = [months, *(t for t in (enter_all, switch and switch[0]) if t is not None)]
    game = played(data, seed, min(turns), succession)
    for turn in range(min(turns), months):
        if turn == enter_all:
            enter_all_regions(game)
        if switch is not None and turn == switch[0]:
            game.data = switch[1]
        game.month()
    path = saves.save_path(save_dir, slug)
    save_dir.mkdir(parents=True, exist_ok=True)
    saves.MIGRATOR.upgrade_new(path)

    def persist(session: Session) -> None:
        insert_new(session, game.state, game.entries)
        write_log(session, game.log)

    run_in_transaction(saves._sessions(path), persist)
    return path


def save_act(path: Path, data: GameData) -> Act:
    """`act` through the save: each action in its own transaction."""

    def act(_state: CoreState, action: Action) -> CoreState:
        return saves.run_action(path, data, action).state

    return act


def save_month(path: Path, data: GameData, succession: bool = False) -> CoreState:
    """The player's actions on the save for the coming month (not the turn itself)."""
    state, _ = saves.read_state(path)
    return month_actions(state, data, save_act(path, data), succession=succession)


def campaign_reading(
    path: Path, data: GameData, turns: int = 360, succession: bool = False
) -> list[float]:
    """Play `turns` months of the load through the save at `path`; return each month's
    `run_turn` time in seconds (only the turn is timed, as in decision 18)."""
    times: list[float] = []
    for _ in range(turns):
        save_month(path, data, succession)
        start = time.perf_counter()
        saves.run_turn(path, data)
        times.append(time.perf_counter() - start)
    return times


def reading_table(times: list[float]) -> str:
    """Decision 18's table: the mean turn by year, then the run's mean, p95, max and total."""
    lines = ["| Year | Mean turn |", "| --- | --- |"]
    for year in (1, 5, 10, 20, 30):
        months = times[(year - 1) * 12 : year * 12]
        if months:
            lines.append(f"| {year} | {statistics.mean(months) * 1000:.0f} ms |")
    p95 = sorted(times)[max(0, math.ceil(len(times) * 0.95) - 1)]
    lines.append(
        f"mean {statistics.mean(times) * 1000:.0f} ms, p95 {p95 * 1000:.0f} ms, "
        f"max {max(times) * 1000:.0f} ms, total {sum(times):.1f} s"
    )
    return "\n".join(lines)

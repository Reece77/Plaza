"""PL-M3c: the e2e fixture save at stage 2 with a named result (`e2e/m3c.spec.ts`).

PL-M3a.1's load player in the pure sim, played until the first month that ends with a named
shipment's result, then written into a new save by the reference writer, as the timing
fixture is. Run `uv run python -m tests.e2e_fixture <save dir> <slug>`.

PL-M5b: the slug `cases` builds instead PL-M5b's aggressive reference player (seed 1) with a
head of security seated from the first month, played until a discovered case is open and a
suspicion reading has been taken (`e2e/m5b.spec.ts`).

PL-M7b: the slug `war` builds the warlord reference player (seed `WAR_SEED`) played to the first
January from year 2 when a rival holds a plaza next to one it holds, with its war crew formed
but not yet sent (`e2e/m7b.spec.ts` sends it, and a war opens).

PL-M16: the slug `reach` builds PL-M5b's `cases` save, then buys reach in the plaza where its
route case begins (`e2e/m16.spec.ts`).

PL-M12: the slug `race` builds the load player in November 2017, the first fentanyl precursor
listing in force and its substitution race open (`e2e/m12.spec.ts`).

PL-M14: the slug `coast` is a new game that holds Mazatlán, next to the Pacific region's
Manzanillo, with a crew of one that works no plaza (`e2e/m14a.spec.ts` sends it).

PL-M19: the slugs `exit-ready` and `exit-fails` build those practice saves' positions in the
pure sim (`tests/exit_practice.py`; `e2e/m19.spec.ts`). PL-M15: the slug `sitdown` builds
`pt-sitdown`'s (`e2e/m15.spec.ts`).
"""

from __future__ import annotations

import sys
from pathlib import Path

from simcore_db.turns import run_in_transaction
from sqlalchemy.orm import Session

from plaza.db import saves
from plaza.db.state_io import insert_new, write_log
from plaza.loader import game_data
from plaza.sim.data_models import GameData
from plaza.sim.logistics_state import Logistics
from plaza.sim.structure import seat_score
from tests.load import PureGame

SEED = 1  # tunable-exempt: the fixture's seed
LIMIT = 240  # tunable-exempt: months to look for a named result before giving up
CASE_LIMIT = 120  # tunable-exempt: months to look for a discovered case (PL-M5b)
WAR_SEED = 10  # tunable-exempt: the war fixture's seed (its war opens in month 14)
WAR_LIMIT = 60  # tunable-exempt: months to look for a rival neighbour (PL-M7b)
RACE_TURN = 142  # tunable-exempt: November 2017 (PL-M12)
REACH_PLAZA = 1  # tunable-exempt: where the reach fixture buys reach (PL-M16)


def _named(data: GameData) -> PureGame:
    """PL-M3c's fixture, played with the agency disabled (PL-M5b, as PL-M3c's calibration:
    the agency raids the load player's only site by year 6, so no named result would come).
    The save's agency starts on its next month."""
    from tests.support import agency_disabled

    game = PureGame(agency_disabled(data), SEED)
    for _ in range(LIMIT):
        game.month()
        if game.state.sub(Logistics).results:
            return game
    raise SystemExit("no named result within the limit")


def _cases(data: GameData) -> PureGame:
    """PL-M5b: a discovered open case and a suspicion reading."""
    from plaza.sim.agency_state import Enforcement
    from plaza.sim.members import Members
    from plaza.sim.org_actions import AppointSeat
    from plaza.sim.state import PLAYER_ORG_ID
    from plaza.sim.structure import HEAD_OF_SECURITY, root_leader
    from tests.agency_reference import AggressiveGame

    game = AggressiveGame(data, SEED)
    for _ in range(CASE_LIMIT):
        if seat_score(game.state, data, HEAD_OF_SECURITY) is None:
            leader = root_leader(game.state)
            for pid in game.state.sub(Members).active_ids(PLAYER_ORG_ID):
                if pid != leader:
                    before = game.state
                    game.state = game._try(game.state, AppointSeat(HEAD_OF_SECURITY, pid))
                    if game.state is not before:
                        break
        game.month()
        enf = game.state.sub(Enforcement)
        if any(c.open and c.discovered for c in enf.cases) and enf.suspicions:
            return game
    raise SystemExit("no discovered case within the limit")


def war_ready(data: GameData, seed: int = WAR_SEED) -> tuple[PureGame, int, int]:
    """PL-M7b: the warlord with its war crew formed next to a rival's plaza:
    (game, unit id, plaza id)."""
    from tests.rivals_reference import WAR_TURN, WarlordGame

    game = WarlordGame(data, seed)
    for _ in range(WAR_LIMIT):
        if game.state.turn >= WAR_TURN:
            ready = game.form_crew()
            if ready is not None:
                return game, *ready
        super(WarlordGame, game).month()  # the aggressive player's month, no war yet
    raise SystemExit("no rival neighbour within the limit")


def _reach(data: GameData) -> PureGame:
    """PL-M16: the `cases` save with politics reach 2 and police reach 1 bought in plaza 1, the
    start of the open route case's path. The lines are set at their targets' points (the build
    would take months the case's stage does not last) and the police line is marked turned, so
    the spec checks that nothing on the page tells; then one month is played, which computes
    the relief, pays the cost and draws, with no exposure on seed 1."""
    import dataclasses

    from plaza.sim.influence_actions import SetReach, apply_action
    from plaza.sim.influence_state import Influence

    game = _cases(data)
    for institution, level in (("politics", 2), ("police", 1)):
        action = SetReach(REACH_PLAZA, institution, level)
        game.state, _, log = apply_action(game.state, action, data)
        game.log.extend(log)
    per = data.balance.influence.points_per_level
    reach = game.state.sub(Influence)
    for line in reach.lines:
        turned = line.institution == "police"
        reach = reach.put(dataclasses.replace(line, points=line.target * per, turned=turned))
    game.state = game.state.with_sub(reach)
    game.month()
    if game.state.sub(Influence).exposures or len(game.state.sub(Influence).lines) != 2:
        raise SystemExit("the reach fixture lost a line")
    return game


def _race(data: GameData) -> PureGame:
    """PL-M12: the load player in November 2017, after the first fentanyl precursor listing
    lands and while its substitution race is open (the agency off to that month, as `_named`)."""
    from tests.support import agency_disabled

    game = PureGame(agency_disabled(data), SEED)
    while game.state.turn < RACE_TURN:
        game.month()
    return game


def _coast(data: GameData) -> PureGame:
    """PL-M14: the hold is given, not won, so the spec starts at the region's edge."""
    from tests.unit.test_corridors import at_the_coast

    at_coast, _unit = at_the_coast(data, SEED)
    game = PureGame(data, SEED)
    game.state = at_coast.state
    return game


def _exit(data: GameData, slug: str) -> PureGame:
    """PL-M19: the practice scenario's position on its pinned seed, played in memory."""
    from tests.exit_practice import PureReadyPlayer, exit_ready
    from tests.practice import SCENARIOS

    scenario = SCENARIOS[slug]
    game = PureReadyPlayer(data, scenario.seeds[0])
    while game.active and game.state.turn < scenario.limit:
        game.month()
        if exit_ready(game.state, data, game.balances):
            return game  # type: ignore[return-value]
    raise SystemExit(f"{slug}: the position was not reached within the limit")


def _sitdown(data: GameData) -> PureGame:
    """PL-M15: the practice save `pt-sitdown`'s position, played on its pinned seed."""
    from tests.practice import SCENARIOS, play

    scenario = SCENARIOS["pt-sitdown"]
    game = scenario.player(data, scenario.seeds[0])
    if not play(scenario, game):
        raise SystemExit("no one to sit down with within the limit")
    return game


def _europe(data: GameData) -> PureGame:
    """PL-M14b: the practice save `pt-europe`'s position, played on its pinned seed."""
    from tests.imports_reference import ImportsGame
    from tests.practice import SCENARIOS, europe_ready, to_europe

    game = ImportsGame(data, SCENARIOS["pt-europe"].seeds[0])
    while not europe_ready(game.state, data):
        if game.state.turn >= SCENARIOS["pt-europe"].limit:
            raise SystemExit("nothing sold in Europe within the limit")
        to_europe(game)
        game.month()
    return game


def build(save_dir: Path, slug: str) -> Path:
    data = game_data()
    if slug == "war":
        game: PureGame = war_ready(data)[0]
    elif slug == "reach":
        game = _reach(data)  # PL-M16
    elif slug == "race":
        game = _race(data)  # PL-M12
    elif slug == "coast":
        game = _coast(data)  # PL-M14
    elif slug in ("exit-ready", "exit-fails"):
        game = _exit(data, slug)  # PL-M19
    elif slug == "sitdown":
        game = _sitdown(data)  # PL-M15
    elif slug == "europe":
        game = _europe(data)  # PL-M14b
    else:
        game = _cases(data) if slug == "cases" else _named(data)
    path = saves.save_path(save_dir, slug)
    save_dir.mkdir(parents=True, exist_ok=True)
    saves.MIGRATOR.upgrade_new(path)

    def persist(session: Session) -> None:
        insert_new(session, game.state, game.entries)
        write_log(session, game.log)

    run_in_transaction(saves._sessions(path), persist)
    return path


if __name__ == "__main__":
    out = build(Path(sys.argv[1]), sys.argv[2])
    sys.stdout.write(f"{out}\n")

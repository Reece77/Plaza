"""New game: the January 2006 state and the starting entry (spec 2.1; questions 16).

The organisation starts with a small dirty-cash stake (debit dirty cash, credit the leader's
equity, both in the dirty book), an empty clean book, and its members: the leader and the
breakaway crew (PL-M1a; `plaza.sim.members`), paid at the match policy with starting morale
(PL-M1b; `plaza.sim.recruitment`). It holds the start plaza; the other plazas are
unaligned (PL-M3a; `plaza.sim.territory`). Its suppliers are generated and a makeshift field
is open in the home plaza, worked by the root (PL-M3b; `plaza.sim.supply`). Its financiers
are generated, and the Accountant starts with a front (PL-M4; `plaza.sim.books_month`).
"""

from __future__ import annotations

from dataclasses import dataclass

from simcore.kernel.ledger import LedgerEntry
from simcore.kernel.rng import check_seed
from simcore.state import CoreState, SaveMeta

from plaza.sim.books import DIRTY, DIRTY_CASH, DIRTY_EQUITY, check_declared
from plaza.sim.books_month import start_books
from plaza.sim.corridors import start_corridors
from plaza.sim.council import start_council
from plaza.sim.data_models import GameData
from plaza.sim.errors import (
    UnknownBackgroundError,
    UnknownDifficultyError,
    UnknownScenarioError,
)
from plaza.sim.imports import start_imports
from plaza.sim.leader.setup import start_life
from plaza.sim.logistics import start_logistics
from plaza.sim.members import starting_members
from plaza.sim.recruitment import start_recruitment
from plaza.sim.rivals_gen import ensure_rivals
from plaza.sim.state import GAME, PLAYER_ORG_ID, Organisation, SaveInfo, new_state
from plaza.sim.streams import rng_factory
from plaza.sim.supply import start_supply
from plaza.sim.territory import start_territory


@dataclass(frozen=True, slots=True)
class NewGame:
    state: CoreState
    ledger_entries: tuple[LedgerEntry, ...]


def new_game(
    *,
    name: str,
    master_seed: int,
    org_name: str,
    leader_name: str,
    background: str,
    scenario_id: str,
    difficulty: str,
    ironman: bool,
    data: GameData,
    leader_age: int | None = None,
    lean: str = "",
    family: str = "none",
    dynasty: bool = False,
) -> NewGame:
    scenarios = data.scenarios
    scenario = scenarios.scenario(scenario_id)
    if scenario is None:
        raise UnknownScenarioError(f"unknown scenario {scenario_id!r}")
    if scenarios.difficulty(difficulty) is None:
        raise UnknownDifficultyError(f"unknown difficulty {difficulty!r}")
    if scenarios.background(background) is None:
        raise UnknownBackgroundError(f"unknown background {background!r}")
    start = scenario.start_ym
    meta = SaveMeta(
        name=name,
        master_seed=check_seed(master_seed),
        game=GAME,
        start_ym=start,
        start_turn=0,  # turn 0 is the scenario's first month (ADR PL-0002 section 1)
    )
    state = (
        new_state(meta)
        .with_sub(
            Organisation(
                id=PLAYER_ORG_ID, name=org_name, leader_name=leader_name, background=background
            )
        )
        .with_sub(
            SaveInfo(
                scenario_id=scenario.id,
                difficulty=difficulty,
                ironman=ironman,
                campaign_turns=scenario.campaign_turns,
            )
        )
    )
    age = data.balance.members.leader_default_age if leader_age is None else leader_age
    state = state.with_sub(
        starting_members(
            rng=rng_factory(meta.master_seed),
            turn=meta.start_turn,
            data=data,
            entity_id=PLAYER_ORG_ID,
            leader_name=leader_name,
            background=background,
            leader_age=age,
        )
    )
    state = start_recruitment(state, data)  # PL-M1b: the crew's pay and morale
    state = state.with_sub(start_territory(data, meta.start_turn))  # PL-M3a: the start plaza
    # PL-M3b: the suppliers and the starting site (Reece's decisions 3 and 7)
    state = state.with_sub(start_supply(state, rng_factory(meta.master_seed), data))
    # PL-M4: the financiers and the Accountant's front (Reece's decisions 4 and 8)
    state = state.with_sub(start_books(state, rng_factory(meta.master_seed), data))
    state = state.with_sub(start_logistics(data, meta.start_turn))  # PL-M3c: the start route
    state = state.with_sub(start_council(state, data))  # PL-M6: the 20% rule and the mandate
    # PL-M7a: the five rivals, after every other draw (org_gen, keyed by org index)
    state, rival_entries = ensure_rivals(state, rng_factory(meta.master_seed), data)
    # PL-M7c: the producers and their first offers (stream `producer`, keyed by producer)
    state = state.with_sub(start_imports(rng_factory(meta.master_seed), data, meta.start_turn))
    # PL-M14: the flows of the regions beyond the northern corridor (their own keyed draws)
    state = start_corridors(state, rng_factory(meta.master_seed), data)
    # PL-M18: the leader's life (lean), the family (setting none: no draw) and the length
    state = start_life(state, rng_factory(meta.master_seed), data, lean, family, dynasty)
    stake = LedgerEntry.transfer(
        turn=meta.start_turn,
        entity_id=PLAYER_ORG_ID,
        memo="Starting stake",
        debit=DIRTY_CASH,
        credit=DIRTY_EQUITY,
        amount=data.balance.start.dirty_stake_cents,
        book=DIRTY,
    )
    check_declared((stake, *rival_entries), data.accounts)
    return NewGame(state=state, ledger_entries=(stake, *rival_entries))

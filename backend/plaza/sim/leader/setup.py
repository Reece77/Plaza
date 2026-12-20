"""New game's leader and family (PL-M18 sub-tasks 4, 8 and 12; ADR PL-0021): the persona's
lean, the family setting (none, the default, draws nothing) and the campaign's length."""

from __future__ import annotations

from dataclasses import replace

from simcore.kernel.rng import RngFactory
from simcore.state import CoreState

from plaza.sim.data_models import GameData
from plaza.sim.errors import LeaderRuleError
from plaza.sim.family.config import SETTINGS
from plaza.sim.family.month import start_family
from plaza.sim.leader.config import TRAITS
from plaza.sim.leader.month import start_leader
from plaza.sim.leader.state import Leader
from plaza.sim.members import Members
from plaza.sim.state import SaveInfo
from plaza.sim.structure import player_person


def start_life(
    state: CoreState, rng: RngFactory, data: GameData, lean: str, family: str, dynasty: bool
) -> CoreState:
    if lean and lean not in TRAITS:
        raise LeaderRuleError(f"a lean is one of {', '.join(TRAITS)}")
    if family not in SETTINGS:
        raise LeaderRuleError(f"a family setting is one of {', '.join(SETTINGS)}")
    leader = state.sub(Members).person(player_person(state))
    if leader is None:  # pragma: no cover - new_game made the leader
        raise LeaderRuleError("the leader is missing")
    fam = start_family(rng, state.turn, data, leader, family)
    state = state.with_sub(fam)
    time = data.balance.leader.energy.family_time_default if fam.partner() is not None else 0
    if dynasty:
        state = state.with_sub(replace(state.sub(Leader), length="dynasty"))
        info = state.sub(SaveInfo)
        state = state.with_sub(replace(info, campaign_turns=data.balance.dynasty.campaign_turns))
    return start_leader(state, data, lean, time)

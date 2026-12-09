"""Conflict's effect types (PL-M7b sub-task 19; sim-core `EffectType`, `EffectRegistry`;
SC-0006): the third consumer of the interface, after PL-M5a's heat and PL-M5b's enforcement.
`CONFLICT_EFFECTS` holds PL-M5a's three types (`add_heat`, `plaza_control`, `plaza_loyalty`)
and two of its own:

- `war_shift` (target: a contested plaza's id; `holder`, the organisation holding or claiming
  it; `delta_bp`): moves the holder's control, clamped to `conflict.max_shift_bp` a month and
  to 0-10,000. A plaza at 0 changes hands in the engine, not here.
- `member_loss` (target: an organisation's id; `person_id` for the player, a member lost
  through PL-M1b's `lose_member(..., "conflict")`; `count` for a rival, taken from its largest
  pools one at a time, at most `conflict.max_member_losses`).

As PL-M5b decided, money stays outside `apply`: a war's costs post as ledger entries.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Final

from simcore.interfaces import Effect, EffectRegistry, clamp_param
from simcore.kernel.errors import InvalidEffectError
from simcore.state import CoreState

from plaza.sim.data_models import GameData
from plaza.sim.effects import AddHeat, PlazaControl, PlazaLoyalty, _int_param
from plaza.sim.heat_data import BP
from plaza.sim.rivals_state import Pool, Rivals
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.territory_state import Territory

WAR_SHIFT: Final = "war_shift"
MEMBER_LOSS: Final = "member_loss"
CONFLICT_REASON: Final = "conflict"  # PL-M1b's loss reason


class WarShift:
    name = WAR_SHIFT

    def __init__(self, bound_bp: int) -> None:
        self._bound = bound_bp

    def validate(self, effect: Effect) -> Effect:
        _int_param(effect, "holder")
        _int_param(effect, "delta_bp")
        return clamp_param(effect, "delta_bp", -self._bound, self._bound)

    def apply(self, state: CoreState, effect: Effect) -> CoreState:
        holder = _int_param(effect, "holder")
        delta = _int_param(effect, "delta_bp")
        if holder == PLAYER_ORG_ID:
            terr = state.sub(Territory)
            hold = terr.hold(effect.target)
            if hold is None:
                raise InvalidEffectError(f"war_shift: plaza {effect.target} is not the player's")
            after = min(BP, max(0, hold.control_bp + delta))
            return state.with_sub(terr.put(replace(hold, control_bp=after)))
        rivals = state.sub(Rivals)
        rival = rivals.rival(holder)
        holding = None if rival is None else rival.holding(effect.target)
        if rival is None or holding is None:
            raise InvalidEffectError(f"war_shift: plaza {effect.target} is not {holder}'s")
        after = min(BP, max(0, holding.control_bp + delta))
        return state.with_sub(rivals.put(rival.put_holding(replace(holding, control_bp=after))))


def take_members(pools: tuple[Pool, ...], count: int) -> tuple[Pool, ...]:
    """`count` members taken one at a time from the largest pool (ties: the first role)."""
    have = list(pools)
    for _ in range(count):
        i = max(range(len(have)), key=lambda j: (have[j].members, -j), default=None)
        if i is None or have[i].members <= 0:
            break
        have[i] = replace(have[i], members=have[i].members - 1)
    return tuple(have)


class MemberLoss:
    name = MEMBER_LOSS

    def __init__(self, bound: int) -> None:
        self._bound = bound

    def validate(self, effect: Effect) -> Effect:
        params = dict(effect.params)
        if effect.target == PLAYER_ORG_ID:
            _int_param(effect, "person_id")
            return effect
        if "count" not in params:
            raise InvalidEffectError("member_loss: a rival's loss needs a count")
        _int_param(effect, "count")
        return clamp_param(effect, "count", 0, self._bound)

    def apply(self, state: CoreState, effect: Effect) -> CoreState:
        if effect.target == PLAYER_ORG_ID:
            from plaza.sim.recruitment import commit, holder_of, lose_member
            from plaza.sim.structure import tidy

            h, _item = lose_member(
                holder_of(state), PLAYER_ORG_ID, _int_param(effect, "person_id"), CONFLICT_REASON
            )
            return tidy(commit(state, h))
        rivals = state.sub(Rivals)
        rival = rivals.rival(effect.target)
        if rival is None:
            raise InvalidEffectError(f"member_loss: no rival {effect.target}")
        count = _int_param(effect, "count")
        pools = take_members(rival.pools, count)
        lost = rival.members - sum(p.members for p in pools)
        rival = replace(rival, pools=pools, lost_this_year=rival.lost_this_year + lost)
        return state.with_sub(rivals.put(rival))


def conflict_effects(data: GameData) -> EffectRegistry:
    """`CONFLICT_EFFECTS`: PL-M5a's three types and conflict's two, bounds from the data."""
    heat, conflict = data.balance.heat, data.balance.conflict
    return EffectRegistry(
        (
            AddHeat(heat),
            PlazaControl(heat),
            PlazaLoyalty(heat),
            WarShift(conflict.max_shift_bp),
            MemberLoss(conflict.max_member_losses),
        )
    )

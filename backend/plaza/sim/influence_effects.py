"""Influence's effect types (PL-M16 sub-task 4; ADR PL-0016 section 2; sim-core `EffectType`,
SC-0006). Every change to a line's points and every relief in force passes through one of
them, validated and clamped here; neither moves money (the cost is posted by the phase).

- `reach_change` (target: the plaza id; `institution`, `delta_bp`): adds to a line's points,
  clamped to 0-10,000. Refused for an institution type the plaza does not have.
- `odds_relief` (target: the plaza id; `key`, `bp`): sets one odds key's relief in the plaza
  for the month, clamped to 0 and the key's cap.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Final

from simcore.interfaces import Effect, EffectRegistry, clamp_param
from simcore.kernel.errors import InvalidEffectError
from simcore.state import CoreState

from plaza.sim.data_models import GameData
from plaza.sim.influence_data import BP, RELIEF_KEYS
from plaza.sim.influence_state import Influence, ReachLine, Relief

REACH_CHANGE: Final = "reach_change"
ODDS_RELIEF: Final = "odds_relief"


def _str(effect: Effect, name: str) -> str:
    value = dict(effect.params).get(name)
    if not isinstance(value, str):
        raise InvalidEffectError(f"effect {effect.type}: {name} must be a string")
    return value


def _int(effect: Effect, name: str) -> int:
    value = dict(effect.params).get(name)
    if isinstance(value, bool) or not isinstance(value, int):
        raise InvalidEffectError(f"effect {effect.type}: {name} must be a whole number")
    return value


def has_institution(data: GameData, plaza_id: int, institution: str) -> bool:
    inst = data.influence.institution(institution)
    plaza = next((p for p in data.plazas.plazas if p.id == plaza_id), None)
    return inst is not None and plaza is not None and plaza.kind in inst.kinds


class ReachChange:
    name = REACH_CHANGE

    def __init__(self, data: GameData) -> None:
        self._data = data

    def validate(self, effect: Effect) -> Effect:
        institution = _str(effect, "institution")
        if not has_institution(self._data, effect.target, institution):
            raise InvalidEffectError(f"reach_change: no {institution!r} in plaza {effect.target}")
        _int(effect, "delta_bp")
        return clamp_param(effect, "delta_bp", -BP, BP)

    def apply(self, state: CoreState, effect: Effect) -> CoreState:
        inf = state.sub(Influence)
        institution = _str(effect, "institution")
        line = inf.line(effect.target, institution) or ReachLine(effect.target, institution)
        points = min(BP, max(0, line.points + _int(effect, "delta_bp")))
        return state.with_sub(inf.put(replace(line, points=points)))


class OddsRelief:
    name = ODDS_RELIEF

    def __init__(self, data: GameData) -> None:
        self._caps = {k: t.cap_bp for k, t in data.balance.influence.relief.items()}

    def validate(self, effect: Effect) -> Effect:
        key = _str(effect, "key")
        if key not in RELIEF_KEYS:
            raise InvalidEffectError(f"odds_relief: unknown odds key {key!r}")
        _int(effect, "bp")
        return clamp_param(effect, "bp", 0, self._caps[key])

    def apply(self, state: CoreState, effect: Effect) -> CoreState:
        inf = state.sub(Influence)
        key = _str(effect, "key")
        bp = _int(effect, "bp")
        rows = [r for r in inf.relief if (r.plaza_id, r.key) != (effect.target, key)]
        if bp > 0:
            rows.append(Relief(effect.target, key, bp))
        rows.sort(key=lambda r: (r.plaza_id, RELIEF_KEYS.index(r.key)))
        return state.with_sub(replace(inf, relief=tuple(rows)))


def influence_effects(data: GameData) -> EffectRegistry:
    """`INFLUENCE_EFFECTS` in the brief, built from the data so each bound is data."""
    return EffectRegistry((ReachChange(data), OddsRelief(data)))

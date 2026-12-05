"""Plaza's effect types (PL-M5a; sim-core `EffectType`, `EffectRegistry`; SC-0006; TST
ADR-0005: the engine disposes). Every change this milestone makes to heat, and the control and
loyalty a seizure costs, is an `Effect` validated, clamped and applied here, so nothing writes
those values except through one checked door. Plaza's first use of the interface; the notes for
sim-core's 1.0 freeze are in `docs/reports/PL-M5a-effects.md`.

- `add_heat` (target: the record's id; `level`, `source`, `points_bp`): adds to one source's
  part of a person's, site's, route's or the press record's heat. A positive change above the
  scale's top scales every part down in proportion; a negative one (relief, question 13)
  lowers every part in proportion and is kept as that source's month only.
- `plaza_control`, `plaza_loyalty` (target: a held or claimed plaza's id; `delta_bp`).
"""

from __future__ import annotations

from dataclasses import replace
from typing import Final

from simcore.interfaces import Effect, EffectRegistry, clamp_param
from simcore.kernel.errors import InvalidEffectError
from simcore.state import CoreState

from plaza.sim.heat_data import BP, HeatBalance
from plaza.sim.heat_state import LEVELS, SOURCES, Heat, HeatPart, HeatRecord
from plaza.sim.territory_state import Territory

ADD_HEAT: Final = "add_heat"
PLAZA_CONTROL: Final = "plaza_control"
PLAZA_LOYALTY: Final = "plaza_loyalty"


def _str_param(effect: Effect, name: str) -> str:
    value = dict(effect.params).get(name)
    if not isinstance(value, str):
        raise InvalidEffectError(f"effect {effect.type}: {name} must be a string")
    return value


def _int_param(effect: Effect, name: str) -> int:
    value = dict(effect.params).get(name)
    if isinstance(value, bool) or not isinstance(value, int):
        raise InvalidEffectError(f"effect {effect.type}: {name} must be a whole number")
    return value


def scale_parts(parts: tuple[HeatPart, ...], total: int) -> tuple[HeatPart, ...]:
    """The parts scaled in proportion so they sum to `total` (whole basis points, largest
    remainder; ties to the earlier source). Parts at 0 stay 0."""
    current = sum(p.bp for p in parts)
    if current <= 0 or total >= current:
        return parts
    total = max(0, total)
    floors = [p.bp * total // current for p in parts]
    rems = [(p.bp * total % current, -i) for i, p in enumerate(parts)]
    left = total - sum(floors)
    for _, neg_i in sorted(rems, reverse=True)[:left]:
        floors[-neg_i] += 1
    return tuple(replace(p, bp=b) for p, b in zip(parts, floors, strict=True))


def add_to_record(record: HeatRecord, source: str, points: int) -> HeatRecord:
    """A record with `points` added to `source` (see the module docstring), clamped 0-10,000."""
    parts = {p.source: p for p in record.parts}
    part = parts.get(source, HeatPart(source))
    if points >= 0:
        parts[source] = replace(part, bp=part.bp + points, added_bp=part.added_bp + points)
        ordered = tuple(parts[s] for s in sorted(parts))
        if sum(p.bp for p in ordered) > BP:
            ordered = scale_parts(ordered, BP)
        return replace(record, parts=ordered)
    value = record.value()
    lowered = min(value, -points)
    parts[source] = replace(part, added_bp=part.added_bp - lowered)
    ordered = tuple(parts[s] for s in sorted(parts))
    return replace(record, parts=scale_parts(ordered, value - lowered))


class AddHeat:
    name = ADD_HEAT

    def __init__(self, terms: HeatBalance) -> None:
        self._max = terms.effects.max_effect_bp

    def validate(self, effect: Effect) -> Effect:
        level = _str_param(effect, "level")
        if level not in LEVELS:
            raise InvalidEffectError(f"add_heat: unknown level {level!r}")
        source = _str_param(effect, "source")
        if source not in SOURCES[level]:
            raise InvalidEffectError(f"add_heat: unknown source {source!r} for {level}")
        _int_param(effect, "points_bp")
        return clamp_param(effect, "points_bp", -self._max, self._max)

    def apply(self, state: CoreState, effect: Effect) -> CoreState:
        heat = state.sub(Heat)
        level = _str_param(effect, "level")
        record = heat.record(level, effect.target)
        if record is None:
            raise InvalidEffectError(f"add_heat: no {level} record {effect.target}")
        source = _str_param(effect, "source")
        new = add_to_record(record, source, _int_param(effect, "points_bp"))
        return state.with_sub(heat.put(new))


class _PlazaValue:
    """A held or claimed plaza's control or local loyalty, moved by `delta_bp`."""

    name: str
    _field: str

    def __init__(self, bound_bp: int) -> None:
        self._bound = bound_bp

    def validate(self, effect: Effect) -> Effect:
        _int_param(effect, "delta_bp")
        return clamp_param(effect, "delta_bp", -self._bound, self._bound)

    def apply(self, state: CoreState, effect: Effect) -> CoreState:
        terr = state.sub(Territory)
        hold = terr.hold(effect.target)
        if hold is None:
            raise InvalidEffectError(f"{self.name}: plaza {effect.target} is not held or claimed")
        before: int = getattr(hold, self._field)
        after = min(BP, max(0, before + _int_param(effect, "delta_bp")))
        new = (
            replace(hold, control_bp=after)
            if self._field == "control_bp"
            else (replace(hold, loyalty_bp=after))
        )
        return state.with_sub(terr.put(new))


class PlazaControl(_PlazaValue):
    name = PLAZA_CONTROL
    _field = "control_bp"

    def __init__(self, terms: HeatBalance) -> None:
        super().__init__(terms.effects.seizure_control_bp)


class PlazaLoyalty(_PlazaValue):
    name = PLAZA_LOYALTY
    _field = "loyalty_bp"

    def __init__(self, terms: HeatBalance) -> None:
        super().__init__(terms.effects.seizure_loyalty_bp)


def heat_effects(terms: HeatBalance) -> EffectRegistry:
    """The registry of Plaza's effect types (`HEAT_EFFECTS` in the brief), built from the
    balance so each type's bounds are data."""
    return EffectRegistry((AddHeat(terms), PlazaControl(terms), PlazaLoyalty(terms)))


def heat_effect(level: str, target_id: int, source: str, points_bp: int) -> Effect:
    return Effect.of(ADD_HEAT, target_id, level=level, source=source, points_bp=points_bp)

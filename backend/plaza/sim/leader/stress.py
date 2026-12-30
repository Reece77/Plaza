"""The leader's stress and burnout (PL-M18 sub-task 5; ADR PL-0021 section 4). Ported as
PATTERN from Partner Track `backend/ptk/sim/founder/stress.py` at `0bf57f6` and Tech Startup
Tycoon `docs/formulas.md` 32.1.

Stress is the leader's sim-core strain (0-100), which the people phase has already stepped
this month (it recovers 8 a month at comfort). The leader phase then adds the leader's own
sources and reliefs, each kept as a `StressPart` for Explain, and applies sim-core's burnout
thresholds to the result: burnout starts at `strain.burnout_at` and ends below
`strain.burnout_exit`. Every term reads a shown value or the player's own settings. Nothing
here draws.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Final

from simcore.events.models import EventsState
from simcore.people.formulas import clamp_strain
from simcore.people.models import Person
from simcore.state import CoreState

from plaza.sim.agency_data import STAGES
from plaza.sim.agency_state import Enforcement
from plaza.sim.conflict_state import Conflict
from plaza.sim.council import mean_confidence
from plaza.sim.council_state import Council
from plaza.sim.data_models import GameData
from plaza.sim.heat import band_of
from plaza.sim.heat_state import Heat
from plaza.sim.leader.state import StressPart
from plaza.sim.state import PLAYER_ORG_ID

BP: Final = 10_000  # tunable-exempt: basis points in one
ACTION: Final = STAGES.index("action")  # a case past investigation
CRITICAL: Final = "critical"  # tunable-exempt: an event's top severity


@dataclass(frozen=True, slots=True)
class StressInputs:
    """What this month's terms read, gathered once."""

    energy_used: int
    energy_budget: int
    family_time: int
    has_partner: bool
    lifestyle_stress: float
    rested: bool
    extra: tuple[StressPart, ...] = ()  # family pressure, added by the family's month


def case_against(state: CoreState, person_id: int) -> bool:
    """A discovered open case against the leader past investigation, or the leader held."""
    enf = state.sub(Enforcement)
    if enf.in_custody:
        return True
    for pc in enf.open_cases():
        if not pc.discovered or pc.case.stage_index < ACTION:
            continue
        if pc.leader_named or (pc.kind == "person" and pc.target_id == person_id):
            return True
    return False


def in_war(state: CoreState) -> bool:
    return bool(state.sub(Conflict).wars_of(PLAYER_ORG_ID))


def critical_answered(state: CoreState) -> int:
    """Critical events resolved this month (PL-M8's answers run before this phase)."""
    events = state.sub(EventsState).events
    return sum(
        1
        for e in events
        if e.severity == CRITICAL and e.resolved_turn == state.turn and e.entity_id == PLAYER_ORG_ID
    )


def personal_band(state: CoreState, data: GameData, person_id: int) -> int:
    heat = state.sub(Heat)
    return band_of(data.balance.heat, heat.value("person", person_id)) if heat.started else 0


def organisation_band(state: CoreState, data: GameData) -> int:
    """The organisation's shown heat band, 0 (low) to 4 (extreme)."""
    heat = state.sub(Heat)
    return band_of(data.balance.heat, heat.org_bp) if heat.started else 0


def stress_parts(
    state: CoreState, data: GameData, person_id: int, inputs: StressInputs
) -> tuple[StressPart, ...]:
    """The month's sources (positive) and reliefs (negative), in a fixed order."""
    sb = data.balance.leader.stress
    eb = data.balance.leader.energy
    parts: list[StressPart] = []
    if inputs.energy_budget > 0:
        comfort = sb.comfort_share_bp / BP
        used = inputs.energy_used / inputs.energy_budget
        if used > comfort:
            over = (used - comfort) / max(1e-9, 1 - comfort)
            parts.append(StressPart("energy", sb.energy_load * over))
    band = personal_band(state, data, person_id)
    if band >= sb.heat_from_band:
        parts.append(StressPart("personal_heat", sb.heat_band * (band - sb.heat_from_band + 1)))
    band = organisation_band(state, data)  # PL-M20b
    if band >= sb.org_heat_from_band:
        points = sb.org_heat_band * (band - sb.org_heat_from_band + 1)
        parts.append(StressPart("organisation_heat", points))
    if case_against(state, person_id):
        parts.append(StressPart("case", sb.case))
    if in_war(state):
        parts.append(StressPart("war", sb.war))
    cb = data.balance.council
    council = state.sub(Council)
    if council.started:
        mean = mean_confidence(council, state.turn, cb, person_id)
        if mean is not None and mean < cb.confidence.low:
            parts.append(StressPart("low_confidence", sb.low_confidence))
    critical = critical_answered(state)
    if critical:
        parts.append(StressPart("critical_event", sb.critical_event * critical))
    parts.extend(inputs.extra)
    if inputs.has_partner and inputs.family_time > 0 and eb.family_time_max > 0:
        calm = sb.family_calm * min(1.0, inputs.family_time / eb.family_time_max)
        parts.append(StressPart("family_time", -calm))
    if inputs.lifestyle_stress:
        parts.append(StressPart("lifestyle", inputs.lifestyle_stress))
    if inputs.rested:
        parts.append(StressPart("rest", -sb.rest))
    return tuple(p for p in parts if p.points)


def apply_stress(
    person: Person, turn: int, data: GameData, parts: tuple[StressPart, ...]
) -> Person:
    """The leader with the month's parts added to their strain, then sim-core's thresholds."""
    cfg = data.balance.strain
    value = clamp_strain(person.strain + sum(p.points for p in parts))
    since, last = person.burnout_since, person.last_burnout_turn
    if since is None and value >= cfg.burnout_at:
        since = last = turn
    elif since is not None and value < cfg.burnout_exit:
        since = None
    return replace(person, strain=value, burnout_since=since, last_burnout_turn=last)

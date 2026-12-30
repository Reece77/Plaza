"""What the Influence screen and the API see of reach (PL-M16 sub-task 8; SC-0008).

Views are built only from the player's own choices and shown inputs: levels, targets, costs,
the relief each level gives, the cycle's calendar, and two bands. The exposure band reads a
line's level and its institution type. The informant-risk band reads the level, the agency's
shown informant-programmes level and the difficulty. Neither band reads a hidden value, and
no view carries `turned`, an exposure chance, a namer count or intel. A turned line becomes
known only through an exposure's `revealed` flag.
"""

from __future__ import annotations

from bisect import bisect_right
from dataclasses import dataclass
from typing import Final, Literal

from simcore.kernel.calendar import format_turn
from simcore.state import CoreState

from plaza.sim.data_models import GameData
from plaza.sim.errors import InfluenceRuleError
from plaza.sim.influence import (
    cost_cents,
    eligible_plazas,
    exposure_value_bp,
    institutions_at,
    plaza_of,
    turn_chance_bp,
)
from plaza.sim.influence_data import BP
from plaza.sim.influence_state import Influence, ReachLine

type Unit = Literal["cents", "bp", "count", "months", "level", "label"]

RELIEF_LABELS: Final[dict[str, str]] = {
    "case_discovery": "Odds a case here comes to light, a month",
    "raid_equipment": "Odds a raid here seizes equipment (against)",
    "raid_arrests": "Crew arrests spared in a raid here",
    "heat_relief": "Heat off each site and member here, a month",
    "seizure": "Seizure odds through or into this plaza (against)",
    "case_late": "Case odds at indictment and trial (against)",
    "case_early": "Case odds at surveillance and investigation (against)",
}
RELIEF_UNITS: Final[dict[str, Unit]] = {"raid_arrests": "count"}


def _band(labels: tuple[str, ...], thresholds: tuple[int, ...], value: int) -> str:
    return labels[bisect_right(thresholds, value)]


def exposure_band(data: GameData, institution: str, level: int) -> str:
    b = data.balance.influence.bands
    return _band(
        b.labels, b.exposure_bp, exposure_value_bp(data.balance.influence, institution, level)
    )


def risk_band(state: CoreState, data: GameData, plaza_id: int, institution: str, level: int) -> str:
    b = data.balance.influence.bands
    return _band(b.labels, b.risk_bp, turn_chance_bp(state, data, plaza_id, institution, level))


def months_to_target(data: GameData, line: ReachLine) -> int:
    """Months of full payment to reach the target from here (0 there or above it)."""
    terms = data.balance.influence
    goal = line.target * terms.points_per_level
    if line.points >= goal:
        return 0
    return -(-(goal - line.points) // terms.build_bp)


@dataclass(frozen=True, slots=True)
class LineView:
    institution: str
    label: str
    level: int
    level_label: str
    target: int
    target_label: str
    months_to_target: int
    cost_cents: int  # a month at the target, while the plaza qualifies
    paid_cents: int  # last month
    unpaid_cents: int  # last month
    exposure_band: str
    risk_band: str
    cooling: bool
    cooling_until: str | None  # the month buying is allowed again


@dataclass(frozen=True, slots=True)
class PlazaReachView:
    plaza_id: int
    name: str
    kind: str
    eligible: bool  # reach may be bought here now
    lines: tuple[LineView, ...]


@dataclass(frozen=True, slots=True)
class InstitutionView:
    key: str
    label: str
    summary: str


@dataclass(frozen=True, slots=True)
class ExposureView:
    month: str
    plaza: str
    institution: str
    level: int
    revealed: bool  # the line had been feeding the agency


@dataclass(frozen=True, slots=True)
class InfluenceView:
    turn: int
    max_level: int
    level_labels: tuple[str, ...]
    institutions: tuple[InstitutionView, ...]
    plazas: tuple[PlazaReachView, ...]
    monthly_cost_cents: int
    unpaid_cents: int  # last month
    lost_this_year: int
    exposures: tuple[ExposureView, ...]


def line_view(state: CoreState, data: GameData, line: ReachLine, eligible: bool) -> LineView:
    terms = data.balance.influence
    labels = data.influence.level_labels
    inst = data.influence.institution(line.institution)
    plaza = plaza_of(data, line.plaza_id)
    assert inst is not None and plaza is not None
    level = terms.level_of(line.points)
    cooling = line.cooling(state.turn)
    return LineView(
        institution=inst.key,
        label=inst.label,
        level=level,
        level_label=labels[level],
        target=line.target,
        target_label=labels[line.target],
        months_to_target=months_to_target(data, line),
        cost_cents=cost_cents(data, plaza, inst.key, line.target) if eligible else 0,
        paid_cents=line.paid_cents,
        unpaid_cents=line.unpaid_cents,
        exposure_band=exposure_band(data, inst.key, level),
        risk_band=risk_band(state, data, plaza.id, inst.key, level),
        cooling=cooling,
        cooling_until=format_turn(line.cooldown_until, state.meta.start_ym) if cooling else None,
    )


def influence_view(state: CoreState, data: GameData) -> InfluenceView:
    """Every plaza where reach may be bought, or where a line is held, with a line for each
    institution type it has."""
    inf = state.sub(Influence)
    eligible = eligible_plazas(state, data)
    shown = sorted(eligible | {ln.plaza_id for ln in inf.lines})
    plazas = []
    for pid in shown:
        plaza = plaza_of(data, pid)
        assert plaza is not None
        lines = tuple(
            line_view(state, data, inf.line(pid, k) or ReachLine(pid, k), pid in eligible)
            for k in institutions_at(data, plaza)
        )
        plazas.append(PlazaReachView(pid, plaza.name, plaza.kind, pid in eligible, lines))
    from plaza.sim.agency import ym_of

    year = ym_of(state)[0]
    exposures = tuple(
        ExposureView(
            format_turn(e.turn, state.meta.start_ym),
            plaza_of(data, e.plaza_id).name,  # type: ignore[union-attr]
            data.influence.institution(e.institution).label,  # type: ignore[union-attr]
            e.level,
            e.revealed,
        )
        for e in reversed(inf.exposures)
    )
    lost = sum(1 for e in inf.exposures if ym_of(state, e.turn)[0] == year)
    return InfluenceView(
        turn=state.turn,
        max_level=data.balance.influence.max_level,
        level_labels=data.influence.level_labels,
        institutions=tuple(
            InstitutionView(i.key, i.label, i.summary) for i in data.influence.institutions
        ),
        plazas=tuple(plazas),
        monthly_cost_cents=sum(ln.cost_cents for p in plazas for ln in p.lines),
        unpaid_cents=sum(ln.unpaid_cents for ln in inf.lines),
        lost_this_year=lost,
        exposures=exposures,
    )


# --- Explain ----------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class ExplainLine:
    label: str
    value: int
    unit: Unit
    text: str = ""  # a label value (a band, a month)


@dataclass(frozen=True, slots=True)
class InfluenceExplain:
    plaza: str
    institution: str
    level: int
    target: int
    cost: tuple[ExplainLine, ...]
    build: tuple[ExplainLine, ...]
    resets: tuple[ExplainLine, ...]
    relief: tuple[ExplainLine, ...]  # at the level held, and at the target
    exposure: tuple[ExplainLine, ...]
    risk: tuple[ExplainLine, ...]


def _next_cycle(state: CoreState, data: GameData) -> str:
    from plaza.sim.agency import cycle_year, ym_of

    year, _month = ym_of(state)
    nxt = year + 1
    while cycle_year(data, nxt) != 0:
        nxt += 1
    return f"Jan {nxt}"


def explain_line(
    state: CoreState, data: GameData, plaza_id: int, institution: str
) -> InfluenceExplain:
    """A line's numbers by term: the cost, build or decay, the resets, each relief in points
    with where it applies, and the two bands' terms. Never a chance read from a hidden fact."""
    from plaza.sim.abroad import on_ground
    from plaza.sim.agency import difficulty_terms

    plaza = plaza_of(data, plaza_id)
    inst = data.influence.institution(institution)
    if plaza is None or inst is None or institution not in institutions_at(data, plaza):
        raise InfluenceRuleError("no such line of reach")
    terms = data.balance.influence
    line = state.sub(Influence).line(plaza_id, institution) or ReachLine(plaza_id, institution)
    agency, theirs = on_ground(state, data, plaza_id)
    eligible = plaza_id in eligible_plazas(state, data)
    level = terms.level_of(line.points)
    base = terms.cost_cents[institution]
    cost = (
        ExplainLine("Target level", line.target, "level"),
        ExplainLine("A level a month, at ordinary trade", base, "cents"),
        ExplainLine(f"Trade in {plaza.name}", plaza.trade_bp, "bp"),
        ExplainLine(
            "Monthly cost" if eligible else "Monthly cost (not bought here now)",
            cost_cents(data, plaza, institution, line.target) if eligible else 0,
            "cents",
        ),
        ExplainLine("Paid last month", line.paid_cents, "cents"),
        ExplainLine("Unpaid last month", line.unpaid_cents, "cents"),
    )
    build = (
        ExplainLine("Reach held, of a full line", line.points, "bp"),
        ExplainLine("Reach a level, of a full line", terms.points_per_level, "bp"),
        ExplainLine("Built a month, paid in full, below the target", terms.build_bp, "bp"),
        ExplainLine("Lost a month, above the target or unpaid", terms.decay_bp, "bp"),
        ExplainLine("Months to the target", months_to_target(data, line), "months"),
    )
    resets: list[ExplainLine] = []
    if institution in terms.reset.cycle:
        resets.append(
            ExplainLine(
                "Lost when the political cycle turns over",
                terms.reset.cycle[institution],
                "bp",
                _next_cycle(state, theirs),
            )
        )
    if institution in terms.reset.shock:
        resets.append(
            ExplainLine(
                "Lost in an enforcement shock's month",
                terms.reset.shock[institution],
                "bp",
            )
        )
    if terms.cooldown_months:
        resets.append(ExplainLine("Months lost after an exposure", terms.cooldown_months, "months"))
    relief = []
    for key in inst.lowers:
        unit = RELIEF_UNITS.get(key, "bp")
        relief.append(ExplainLine(f"{RELIEF_LABELS[key]}: now", terms.relief[key].at(level), unit))
        relief.append(
            ExplainLine(
                f"{RELIEF_LABELS[key]}: at the target", terms.relief[key].at(line.target), unit
            )
        )
    if institution == "courts":
        relief.append(
            ExplainLine("Share kept in the extradition eras", terms.extradition_courts_bp, "bp")
        )
    exposure = (
        ExplainLine("Exposure a level", terms.exposure.per_level_bp.get(institution, 0), "bp"),
        ExplainLine("Level held", level, "level"),
        ExplainLine(
            "Exposure",
            exposure_value_bp(terms, institution, level),
            "bp",
            exposure_band(data, institution, level),
        ),
    )
    _budget, approach = difficulty_terms(state, data)
    risk = (
        ExplainLine("Weight a level", terms.turn.per_level_bp.get(institution, 0), "bp"),
        ExplainLine("Level held", level, "level"),
        ExplainLine(
            "The agency's informant programmes",
            agency.level("informant_programmes"),
            "level",
        ),
        ExplainLine("The difficulty's approach factor, per cent", approach * 100 // BP, "count"),
        ExplainLine(
            "Informant risk", 0, "label", risk_band(state, data, plaza_id, institution, level)
        ),
    )
    return InfluenceExplain(
        plaza.name,
        inst.label,
        level,
        line.target,
        cost,
        build,
        tuple(resets),
        tuple(relief),
        exposure,
        risk,
    )

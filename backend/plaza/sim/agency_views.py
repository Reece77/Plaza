"""The agency's and the cases' views and Explain (PL-M5b sub-task 13; spec 17; SC-0008).

Nothing here carries an exact hidden value. The agency shows its budget and pressure as bands,
its priority levels in 5-point steps of 100 (PL-M7c), its capabilities as levels, the era, past
shocks as dated lines, and the year's warnings (targets at or above the warn line) with Explain
by band. A case shows its kind, subject, stage, whether its stage ends soon, its odds as the
shown range, the responses open now, and its outcome. A member's suspicion is a range of steps
on a five-step scale. Informant intel is never shown, not even as a band: it would tell the
player that someone has flipped.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from simcore.cases import case_view
from simcore.kernel.hidden import view
from simcore.state import CoreState

from plaza.sim.abroad import as_abroad
from plaza.sim.abroad_state import Abroad
from plaza.sim.agency import KIND_ORDER, agency_def, target_name
from plaza.sim.agency_data import BP, STAGES
from plaza.sim.agency_state import (
    TARGETED,
    WATCHED,
    AgencyState,
    Enforcement,
    PlazaCase,
    Suspicion,
    TargetRow,
)
from plaza.sim.cases import kind_of
from plaza.sim.data_models import GameData
from plaza.sim.errors import CaseNotFoundError
from plaza.sim.heat_views import STEP
from plaza.sim.streams import rng_factory
from plaza.sim.world import WorldEntry, calendar, is_generated

SUSPICION_LABELS: Final = ("none", "slight", "some", "strong", "grave")
ATTENTION_LABELS: Final = {WATCHED: "watched", TARGETED: "targeted"}
TERM_LABELS: Final[dict[str, str]] = {
    "own_heat": "Its own heat",
    "org_heat": "The organisation's heat",
    "press": "Press attention",
    "size": "The organisation's size",
    "priority": "The agency's priority on its products",
    "political": "Political value",
    "war": "Its wars",  # PL-M7b
}
TERM_BANDS: Final = ((7000, "high"), (4000, "moderate"), (1500, "low"), (0, "none"))
PRESSURE_BANDS: Final = ((6000, "intense"), (3000, "high"), (1000, "moderate"), (0, "low"))
# Cut over the whole campaign (PL-M20): the budget starts near 11,000 and passes 100,000 by 2035;
# the first cuts (13,000 the highest) read "lavish" for every player from 2008.
BUDGET_BANDS: Final = ((60000, "lavish"), (20000, "growing"), (14000, "steady"), (0, "lean"))
CAPABILITY_LABELS: Final[dict[str, str]] = {
    "surveillance": "Surveillance",
    "informant_programmes": "Informant programmes",
    "financial_intelligence": "Financial intelligence",
    "interdiction": "Interdiction",
}
ERA_LABELS: Final[dict[str, str]] = {
    "": "Ordinary",
    "extradition": "Extraditions",
    "designation": "Designations",  # PL-M13: from the January 2025 order
}
RESPONSE_LABELS: Final[dict[str, str]] = {
    "retain_counsel": "Retain counsel",
    "plead": "Plead",
}
DEATH_NOTE: Final = "Leader death: not in v1"


def _band(value: int, bands: tuple[tuple[int, str], ...]) -> str:
    return next(label for line, label in bands if value >= line)


def agency_bands(state: CoreState, data: GameData) -> tuple[str, str]:
    """The budget and pressure bands the Agency screen shows (PL-M13's 30-year reading)."""
    from plaza.sim.agency import effective_budget_c, effective_pressure_bp

    return (
        _band(effective_budget_c(state, data), BUDGET_BANDS),
        _band(effective_pressure_bp(state, data), PRESSURE_BANDS),
    )


def _pct(bp: int) -> int:
    """A level on the 0-100 scale in 5-point steps, rounded."""
    return STEP * ((bp * 100 // BP + STEP // 2) // STEP)


@dataclass(frozen=True, slots=True)
class PriorityView:
    product: str
    name: str
    level: int  # 0-100, in 5-point steps (PL-M7c: a level, not a share)


@dataclass(frozen=True, slots=True)
class CapabilityView:
    key: str
    label: str
    level: int  # 0-5


@dataclass(frozen=True, slots=True)
class ShockLine:
    year: int
    month: int
    title: str
    generated: bool = False  # PL-M13: a generated entry, shown as Generated (ADR PL-0019)


@dataclass(frozen=True, slots=True)
class TermBand:
    key: str
    label: str
    band: str  # none, low, moderate, high


@view(source=TargetRow)
@dataclass(frozen=True, slots=True)
class WarningView:
    kind: str
    target_id: int
    name: str
    attention: str  # watched or targeted
    case_opened: bool  # the agency opened a case on it this December (shown once discovered)
    bands: tuple[TermBand, ...]  # each term by band (never its value)


@view(source=AgencyState)
@dataclass(frozen=True, slots=True)
class AgencyView:
    name: str
    budget: str  # a band
    budget_trend: str  # rising, steady, falling
    pressure: str  # a band
    priorities: tuple[PriorityView, ...]
    capabilities: tuple[CapabilityView, ...]
    era: str
    shocks: tuple[ShockLine, ...]
    warnings: tuple[WarningView, ...]
    warnings_year: int
    custody: bool
    death_note: str


def _terms(row: TargetRow) -> tuple[TermBand, ...]:
    return tuple(
        TermBand(k, TERM_LABELS[k], _band(v, TERM_BANDS)) for k, v in row.terms if k in TERM_LABELS
    )


def warning_view(state: CoreState, data: GameData, row: TargetRow) -> WarningView:
    enf = state.sub(Enforcement)
    case = None if row.case_id is None else enf.case(row.case_id)
    return WarningView(
        kind=row.kind,
        target_id=row.target_id,
        name=target_name(state, data, row.kind, row.target_id),
        attention=ATTENTION_LABELS[min(row.attention, TARGETED)],
        case_opened=case is not None and case.discovered,
        bands=_terms(row),
    )


def warnings(state: CoreState, data: GameData) -> tuple[WarningView, ...]:
    rows = [  # PL-M7a: a rival's attention is World news, never the player's warning
        r for r in state.sub(AgencyState).targets if r.attention >= WATCHED and r.kind != "rival"
    ]
    rows.sort(key=lambda r: (-r.attention, KIND_ORDER.index(r.kind), r.target_id))
    return tuple(warning_view(state, data, r) for r in rows)


def explain_warning(state: CoreState, data: GameData, kind: str, target_id: int) -> WarningView:
    row = state.sub(AgencyState).target(kind, target_id)
    office = state.sub(Abroad).agency
    if office is not None and (row is None or row.attention < WATCHED):  # PL-M14b
        row = office.target(kind, target_id)
    if row is None or row.attention < WATCHED or row.kind == "rival":
        raise CaseNotFoundError(f"no warning on {kind} {target_id}")
    return warning_view(state, data, row)


def agency_view(state: CoreState, data: GameData) -> AgencyView:
    from plaza.sim.agency import effective_budget_c, effective_pressure_bp

    ag = state.sub(AgencyState)
    budget = effective_budget_c(state, data)
    prev = ag.budget_prev_c
    trend = "steady" if prev <= 0 or budget == prev else ("rising" if budget > prev else "falling")
    products = {p.key: p.name for p in data.products.products}
    shocks = []
    made: dict[str, WorldEntry] = {}
    if any(is_generated(s.shock_id) for s in ag.shocks):  # PL-M13: recomputed, never stored
        rng = rng_factory(state.meta.master_seed)
        made = {e.id: e for e in calendar(rng, data, state.meta.start_ym)}
    for s in ag.shocks:
        shock = data.policy_shocks.shock(s.shock_id)
        if shock is not None:
            shocks.append(ShockLine(shock.ym[0], shock.ym[1], shock.title))
        elif s.shock_id in made:
            e = made[s.shock_id]
            shocks.append(ShockLine(e.ym[0], e.ym[1], e.title, generated=True))
    return AgencyView(
        name=agency_def(data).name,
        budget=_band(budget, BUDGET_BANDS),
        budget_trend=trend,
        pressure=_band(effective_pressure_bp(state, data), PRESSURE_BANDS),
        priorities=tuple(
            PriorityView(p, products.get(p, p), _pct(w)) for p, w in ag.priorities if w > 0
        ),
        capabilities=tuple(
            CapabilityView(c.key, CAPABILITY_LABELS.get(c.key, c.key), c.level)
            for c in ag.capabilities
        ),
        era=ERA_LABELS.get(ag.era, ag.era),
        shocks=tuple(shocks),
        warnings=warnings(state, data),
        warnings_year=ag.targets_year,
        custody=state.sub(Enforcement).in_custody,
        death_note=DEATH_NOTE,
    )


def agency_abroad_view(state: CoreState, data: GameData) -> AgencyView | None:
    """PL-M14b: Europe's agency beside the FND, by the same bands; None until it starts."""
    office = state.sub(Abroad).agency
    if office is None or not office.started:
        return None
    return agency_view(as_abroad(state), data.abroad)


# --- cases -----------------------------------------------------------------------------------


@view(source=PlazaCase)
@dataclass(frozen=True, slots=True)
class PlazaCaseView:
    id: int
    kind: str
    target_id: int
    subject: str
    stage: str
    stage_ends_soon: bool
    odds_low_pct: int
    odds_high_pct: int
    responses: tuple[str, ...]  # open now
    responses_made: tuple[str, ...]
    outcome: str | None
    discovered_turn: int
    closed_turn: int | None
    arrested: int  # members it has arrested
    holds_leader: bool


def plaza_case_view(state: CoreState, data: GameData, pc: PlazaCase) -> PlazaCaseView:
    cv = case_view(kind_of(state, data, pc.kind, pc.target_id), pc.case, state.turn)
    return PlazaCaseView(
        id=pc.id,
        kind=pc.kind,
        target_id=pc.target_id,
        subject=target_name(state, data, pc.kind, pc.target_id),
        stage=cv.stage,
        stage_ends_soon=cv.warned,
        odds_low_pct=cv.odds_low_bp * 100 // BP,
        odds_high_pct=(cv.odds_high_bp * 100 + BP - 1) // BP,
        responses=cv.responses,
        responses_made=tuple(name for _i, name in pc.case.responses),
        outcome=cv.outcome,
        discovered_turn=pc.discovered_turn,
        closed_turn=pc.case.closed_turn,
        arrested=len(pc.arrested),
        holds_leader=state.sub(Enforcement).custody_case == pc.id,
    )


def discovered_cases(state: CoreState, data: GameData) -> tuple[PlazaCaseView, ...]:
    """Discovered cases: open ones by stage (furthest first), then closed ones, newest first."""
    enf = state.sub(Enforcement)
    seen = [pc for pc in enf.cases if pc.discovered]
    live = sorted((pc for pc in seen if pc.open), key=lambda c: (-c.case.stage_index, c.id))
    done = sorted(
        (pc for pc in seen if not pc.open), key=lambda c: (-(c.case.closed_turn or 0), -c.id)
    )
    return tuple(plaza_case_view(state, data, pc) for pc in (*live, *done))


def case_detail(state: CoreState, data: GameData, case_id: int) -> PlazaCaseView:
    pc = state.sub(Enforcement).case(case_id)
    if pc is None or not pc.discovered:
        raise CaseNotFoundError(f"no discovered case {case_id}")
    return plaza_case_view(state, data, pc)


@dataclass(frozen=True, slots=True)
class CaseExplain:
    """A discovered case's odds by term, each as a band (intel is never shown)."""

    case: PlazaCaseView
    terms: tuple[TermBand, ...]


ODDS_LABELS: Final[dict[str, str]] = {
    "base": "The kind of case",
    "heat": "The target's heat",
    "capability": "The agency's capability",
    "counter": "Your head of security (against)",
    "gone": "The target is gone (against)",
    "responses": "Your responses",
    "reach": "Your reach at the venue (against)",  # PL-M16
}
RESEARCH_ODDS_LABEL: Final = "Your research (against)"  # PL-M11: shown only once it counts
ODDS_BANDS: Final = ((2500, "high"), (1000, "moderate"), (1, "low"), (0, "none"))


def explain_case(state: CoreState, data: GameData, case_id: int) -> CaseExplain:
    from plaza.sim.cases import odds_terms

    detail = case_detail(state, data, case_id)
    pc = state.sub(Enforcement).case(case_id)
    assert pc is not None
    t = odds_terms(state, data, pc.kind, pc.target_id, pc.case)
    values = {
        "base": t.base,
        "heat": t.heat,
        "capability": t.capability,
        "counter": t.counter,
        "gone": t.gone,
        "responses": abs(t.responses),
        "reach": t.reach,  # PL-M16: none where no reach is held
    }
    terms = tuple(TermBand(k, ODDS_LABELS[k], _band(v, ODDS_BANDS)) for k, v in values.items())
    if t.research:  # PL-M11
        terms += (TermBand("research", RESEARCH_ODDS_LABEL, _band(abs(t.research), ODDS_BANDS)),)
    return CaseExplain(detail, terms)


@dataclass(frozen=True, slots=True)
class CasesSummary:
    open: int  # discovered and open
    warned: int  # their stage ends soon
    furthest: str | None  # the furthest stage of a discovered open case
    custody: bool


def cases_summary(state: CoreState, data: GameData) -> CasesSummary:
    views = [v for v in discovered_cases(state, data) if v.outcome is None]
    furthest = max((STAGES.index(v.stage) for v in views), default=None)
    return CasesSummary(
        open=len(views),
        warned=sum(1 for v in views if v.stage_ends_soon),
        furthest=None if furthest is None else STAGES[furthest],
        custody=state.sub(Enforcement).in_custody,
    )


# --- suspicion -------------------------------------------------------------------------------


@view(source=Suspicion)
@dataclass(frozen=True, slots=True)
class SuspicionView:
    low: str
    high: str
    turn: int  # the month of the reading
    cut_out: bool
    revealed: bool  # an event has revealed them as an informant


def suspicion_view(state: CoreState, person_id: int) -> SuspicionView | None:
    enf = state.sub(Enforcement)
    s = enf.suspicion(person_id)
    revealed = person_id in enf.revealed
    cut = person_id in enf.cut_out
    if s is None:
        if not (revealed or cut):
            return None
        return SuspicionView("", "", -1, cut, revealed)
    return SuspicionView(SUSPICION_LABELS[s.low], SUSPICION_LABELS[s.high], s.turn, cut, revealed)

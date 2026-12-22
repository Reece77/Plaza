"""What the Legitimacy screen, its Explain and the result screens show (PL-M19 sub-tasks 6 and
7; ADR PL-0018; SC-0008). Built from shown facts only: a case the player has not discovered
appears in no view, and the trace's chance is a band. Explain names each term of the scrutiny
and of the trace, and never a draw or the chance itself."""

from __future__ import annotations

from bisect import bisect_right
from dataclasses import dataclass
from typing import Final

from simcore.kernel.calendar import format_turn
from simcore.kernel.errors import InvalidActionError
from simcore.kernel.ledger import LedgerBalances, account_balance
from simcore.state import CoreState

from plaza.sim.agency_state import AgencyState
from plaza.sim.books import cash
from plaza.sim.books_state import Books, Front
from plaza.sim.council_state import LEADER, Council
from plaza.sim.data_models import GameData
from plaza.sim.errors import ExitResultError
from plaza.sim.fronts import LEADER_ACCOUNT, front_type
from plaza.sim.legitimacy.config import BP
from plaza.sim.legitimacy.factors import finding_bp, scrutiny_bp, year_of
from plaza.sim.legitimacy.rules import (
    CAPABILITY,
    CONDITION_KEYS,
    Condition,
    broken,
    conditions,
    group_value_cents,
    seasoned_cents,
    value_cents,
)
from plaza.sim.legitimacy.score import Score, score, wealth_retained_cents
from plaza.sim.legitimacy.state import NEVER, Business, Legitimacy
from plaza.sim.logistics_state import Logistics
from plaza.sim.members import Members
from plaza.sim.state import ACTIVE, LAWFUL_EXIT, PLAYER_ORG_ID, SaveInfo
from plaza.sim.supply_state import Supply
from plaza.sim.territory_state import Territory

BANDS: Final = ("low", "raised", "high", "severe")
STEP_PCT: Final = 5  # tunable-exempt: shares are shown in 5% steps, as heat's are
PCT: Final = 100  # tunable-exempt: per cent

CONDITION_LABELS: Final[dict[str, str]] = {
    "wealth": "Clean wealth in lawful businesses",
    "clean_years": "Months run clean",
    "heat": "Organisation heat",
    "case": "Open cases on the leader",
}
UNITS: Final[dict[str, str]] = {
    "wealth": "cents",
    "clean_years": "months",
    "heat": "label",
    "case": "label",
}
CAUSES: Final[dict[str, str]] = {
    **CONDITION_LABELS,
    "leader": "The leader was lost or removed",
    "hidden_case": "A case on the leader came to light",
}
RESETS: Final[dict[str, str]] = {
    "audit": "an audit finding",
    "case": "an open case on the business",
    "frozen": "the business was frozen",
    "trace": "an asset trace",
}
SUBJECTS: Final = (*CONDITION_KEYS, "scrutiny", "trace")


def _pct5(bp: int) -> int:
    return STEP_PCT * round(bp * PCT / BP / STEP_PCT)


def _band(bands: tuple[int, ...], value: int) -> str:
    return BANDS[bisect_right(bands, value)]


def _plaza(data: GameData, plaza_id: int) -> str:
    return next((p.name for p in data.plazas.plazas if p.id == plaza_id), str(plaza_id))


@dataclass(frozen=True, slots=True)
class ConditionView:
    key: str
    label: str
    met: bool
    value: int
    needed: int
    unit: str
    text: str
    progress_pct: int


@dataclass(frozen=True, slots=True)
class BusinessView:
    front_id: int
    type_name: str
    plaza: str
    level: int
    max_level: int
    building_until: str | None
    value_cents: int
    seasoned_cents: int
    clean_months: int
    clean_needed: int
    revenue_cents: int
    costs_cents: int
    frozen: bool
    last_reset: str | None  # when and why the clock last went back to 0
    expand_cost_cents: int | None  # None at the highest level or while building


@dataclass(frozen=True, slots=True)
class CandidateView:
    """A front that could join."""

    front_id: int
    type_name: str
    plaza: str
    value_cents: int
    planned_cents: int
    frozen: bool


@dataclass(frozen=True, slots=True)
class AttemptView:
    started: str
    ended: str
    outcome: str
    causes: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class LegitimacyView:
    founded: bool
    founded_label: str | None
    can_act: bool  # the leader leads and the campaign runs
    can_found: bool
    status: str  # "none", "building", "ready", "waiting", "review" or "complete"
    in_review: bool
    review_months_done: int
    review_months: int
    can_declare: bool
    wait_until: str | None
    conditions: tuple[ConditionView, ...]
    businesses: tuple[BusinessView, ...]
    candidates: tuple[CandidateView, ...]
    group_value_cents: int
    clean_cash_cents: int
    leader_account_cents: int
    nearness_pct: int
    scrutiny_band: str
    trace_band: str
    last_trace: str | None
    last_trace_cents: int
    attempts: tuple[AttemptView, ...]


def condition_view(c: Condition) -> ConditionView:
    if UNITS[c.key] == "label":
        progress = PCT if c.met else 0
    else:
        progress = PCT if c.met else min(PCT - 1, max(0, c.value) * PCT // c.needed)
    return ConditionView(
        c.key, CONDITION_LABELS[c.key], c.met, c.value, c.needed, UNITS[c.key], c.text, progress
    )


def business_view(state: CoreState, data: GameData, b: Business, front: Front) -> BusinessView:
    bal, ftype = data.balance.legitimacy, front_type(data, front.type)
    building = b.building(state.turn)
    start = state.meta.start_ym
    top = 1 + len(b.levels) >= bal.max_level
    worked = front.last_turn == state.turn - 1
    return BusinessView(
        front_id=b.front_id,
        type_name=ftype.name,
        plaza=_plaza(data, front.plaza_id),
        level=b.level(state.turn),
        max_level=bal.max_level,
        building_until=None if building is None else format_turn(building.done_turn, start),
        value_cents=value_cents(state, b),
        seasoned_cents=seasoned_cents(state, data, b),
        clean_months=b.clean_months,
        clean_needed=bal.clean_months,
        revenue_cents=front.last_revenue_cents if worked else 0,
        costs_cents=front.last_costs_cents if worked else 0,
        frozen=state.turn < front.frozen_until,
        last_reset=(
            None
            if b.reset_turn == NEVER
            else f"{format_turn(b.reset_turn, start)}: {RESETS.get(b.reset_cause, '')}"
        ),
        expand_cost_cents=None if top or building is not None else ftype.price_cents,
    )


def _trace_band(state: CoreState, data: GameData) -> str:
    group = state.sub(Legitimacy)
    return _band(data.balance.legitimacy.trace.bands, group.trace_chance_bp)


def _scrutiny(state: CoreState, data: GameData) -> int:
    near = state.sub(Legitimacy).nearness_bp
    return scrutiny_bp(data.balance.legitimacy, near, year_of(state))


def _status(state: CoreState, data: GameData) -> str:
    group = state.sub(Legitimacy)
    if group.exit_turn != NEVER:
        return "complete"
    if not group.founded:
        return "none"
    if group.in_review:
        return "review"
    if state.turn < group.wait_until:
        return "waiting"
    return "building" if broken(state, data) else "ready"


def legitimacy_view(state: CoreState, data: GameData, balances: LedgerBalances) -> LegitimacyView:
    bal, group, books = data.balance.legitimacy, state.sub(Legitimacy), state.sub(Books)
    start = state.meta.start_ym
    can_act = state.meta.status == ACTIVE and state.sub(Council).standing == LEADER
    status = _status(state, data)
    fronts = {f.id: f for f in books.fronts}
    waiting = status == "waiting"
    return LegitimacyView(
        founded=group.founded,
        founded_label=format_turn(group.founded_turn, start) if group.founded else None,
        can_act=can_act,
        can_found=can_act
        and not group.founded
        and any(state.turn >= f.frozen_until for f in books.fronts),
        status=status,
        in_review=group.in_review,
        review_months_done=state.turn - group.review_turn if group.in_review else 0,
        review_months=bal.review_months,
        can_declare=can_act and status == "ready",
        wait_until=format_turn(group.wait_until, start) if waiting else None,
        conditions=tuple(condition_view(c) for c in conditions(state, data)),
        businesses=tuple(
            business_view(state, data, b, fronts[b.front_id])
            for b in group.businesses
            if b.front_id in fronts
        ),
        candidates=tuple(
            CandidateView(
                f.id,
                front_type(data, f.type).name,
                _plaza(data, f.plaza_id),
                f.book_value_cents,
                f.planned_cents,
                state.turn < f.frozen_until,
            )
            for f in books.fronts
            if group.business(f.id) is None
        ),
        group_value_cents=group_value_cents(state),
        clean_cash_cents=cash(balances, PLAYER_ORG_ID)[1],
        leader_account_cents=account_balance(balances, PLAYER_ORG_ID, LEADER_ACCOUNT),
        nearness_pct=_pct5(group.nearness_bp),
        scrutiny_band=_band(bal.scrutiny.bands, _scrutiny(state, data)),
        trace_band=_trace_band(state, data),
        last_trace=None if group.trace_turn == NEVER else format_turn(group.trace_turn, start),
        last_trace_cents=group.trace_cents,
        attempts=tuple(
            AttemptView(
                format_turn(a.started_turn, start),
                format_turn(a.ended_turn, start),
                a.outcome,
                tuple(CAUSES.get(c, c) for c in a.causes),
            )
            for a in reversed(group.attempts)
        ),
    )


# --- Explain -------------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class LegitimacyExplainLine:
    label: str
    value: int
    unit: str  # "cents", "months", "pct", "count" or "label"
    text: str = ""


@dataclass(frozen=True, slots=True)
class LegitimacyExplain:
    subject: str
    title: str
    met: bool | None  # None for scrutiny and tracing
    lines: tuple[LegitimacyExplainLine, ...]
    note: str


def _name(state: CoreState, data: GameData, b: Business) -> str:
    front = state.sub(Books).front(b.front_id)
    if front is None:
        return f"Front {b.front_id}"
    return f"{front_type(data, front.type).name}, {_plaza(data, front.plaza_id)}"


def explain(state: CoreState, data: GameData, subject: str) -> LegitimacyExplain:
    if subject not in SUBJECTS:
        raise InvalidActionError(f"nothing to explain about {subject!r}")
    bal, group = data.balance.legitimacy, state.sub(Legitimacy)
    line = LegitimacyExplainLine
    near = line("How near the exit is", _pct5(group.nearness_bp), "pct")
    if subject == "scrutiny":
        era = bal.scrutiny.era_bp(year_of(state))
        clocks = [
            line(
                f"Audits that would find something: {_name(state, data, b)}",
                _pct5(finding_bp(bal, b.clean_months)),
                "pct",
            )
            for b in group.businesses
        ]
        return LegitimacyExplain(
            subject,
            "Scrutiny of the group's businesses",
            None,
            (
                near,
                line(
                    "Added to a business's audits by nearness",
                    bal.scrutiny.nearness_extra_bp * group.nearness_bp // BP * PCT // BP,
                    "pct",
                ),
                line("Added by the era", (era - BP) * PCT // BP, "pct"),
                *clocks,
            ),
            "Scrutiny rises as the exit nears and peaks during the review. A longer clean record"
            " leaves an audit less to find.",
        )
    if subject == "trace":
        era = bal.scrutiny.era_bp(year_of(state))
        return LegitimacyExplain(
            subject,
            "Asset tracing",
            None,
            (
                line("Risk now", 0, "label", _trace_band(state, data)),
                near,
                line(
                    f"Clean inflow of the last {bal.trace.window_years} years that was laundered",
                    _pct5(group.traceable_bp),
                    "pct",
                ),
                line(
                    "The agency's financial intelligence",
                    state.sub(AgencyState).level(CAPABILITY),
                    "count",
                ),
                line("Added by the era", (era - BP) * PCT // BP, "pct"),
                line("Share of a business a trace takes", bal.trace.seized_bp * PCT // BP, "pct"),
            ),
            "The risk is the product of these terms: with none of the inflow laundered there is"
            " nothing to trace. A trace takes part of one business and sets its clock to 0.",
        )
    c = next(x for x in conditions(state, data) if x.key == subject)
    title = CONDITION_LABELS[subject]
    if subject == "wealth":
        rows = [
            line(_name(state, data, b), seasoned_cents(state, data, b), "cents")
            for b in group.businesses
        ]
        young = sum(
            value_cents(state, b) - seasoned_cents(state, data, b) for b in group.businesses
        )
        return LegitimacyExplain(
            subject,
            title,
            c.met,
            (
                *rows,
                line("Held now", c.value, "cents"),
                line("Needed", c.needed, "cents"),
                line("Levels too new to count", young, "cents"),
            ),
            f"A level counts once it has stood {bal.season_months} months. Clean cash and the"
            " leader's account do not count until they are in a business.",
        )
    if subject == "clean_years":
        return LegitimacyExplain(
            subject,
            title,
            c.met,
            (
                *(line(_name(state, data, b), b.clean_months, "months") for b in group.businesses),
                line("The clock that decides", c.value, "months"),
                line("Needed", c.needed, "months"),
            ),
            "The businesses with the longest clocks are taken first, until together they hold the"
            " wealth needed; the shortest clock among them decides. An audit finding, a freeze, an"
            " open case on the business or a trace sets its clock to 0.",
        )
    if subject == "heat":
        return LegitimacyExplain(
            subject,
            title,
            c.met,
            (line("Band now", 0, "label", c.text), line("Needed", 0, "label", "low")),
            "The Heat screen explains where it comes from.",
        )
    return LegitimacyExplain(
        subject,
        title,
        c.met,
        (line("What you know of", c.value, "count"), line("Standing", 0, "label", c.text)),
        "A case on the leader, one that names them, or one holding them breaks this. A case can"
        " stay undiscovered: one that is open when the review ends comes to light then, and the"
        " exit fails.",
    )


# --- the result ----------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class ResultLine:
    label: str
    value: int
    unit: str


@dataclass(frozen=True, slots=True)
class ExitResult:
    date_label: str
    founded_label: str
    years_from_founding: int
    businesses: tuple[BusinessView, ...]
    attempts: tuple[AttemptView, ...]
    wealth_retained_cents: int
    group_value_cents: int
    clean_cash_cents: int
    leader_account_cents: int
    left_behind: tuple[ResultLine, ...]
    score: Score


def left_behind(state: CoreState, balances: LedgerBalances) -> tuple[ResultLine, ...]:
    """What the leader walks away from (Reece, question 10): reported, never counted."""
    group = state.sub(Legitimacy)
    fronts = [f for f in state.sub(Books).fronts if group.business(f.id) is None]
    return (
        ResultLine("Dirty cash", max(0, cash(balances, PLAYER_ORG_ID)[0]), "cents"),
        ResultLine("Sites", len(state.sub(Supply).sites), "count"),
        ResultLine("Routes", len(state.sub(Logistics).routes), "count"),
        ResultLine("Plazas", sum(1 for h in state.sub(Territory).holds if not h.claim), "count"),
        ResultLine("Members", len(state.sub(Members).active_ids(PLAYER_ORG_ID)), "count"),
        ResultLine("Fronts outside the group", len(fronts), "count"),
        ResultLine("Debt to financiers", state.sub(Books).debt_cents, "cents"),
    )


def exit_result(state: CoreState, data: GameData, balances: LedgerBalances) -> ExitResult:
    if state.meta.status != LAWFUL_EXIT:
        raise ExitResultError("the organisation has not made a lawful exit")
    v, group = legitimacy_view(state, data, balances), state.sub(Legitimacy)
    start = state.meta.start_ym
    return ExitResult(
        date_label=format_turn(group.exit_turn, start),
        founded_label=format_turn(group.founded_turn, start),
        years_from_founding=(group.exit_turn - group.founded_turn) // 12,
        businesses=v.businesses,
        attempts=v.attempts,
        wealth_retained_cents=wealth_retained_cents(state, balances),
        group_value_cents=v.group_value_cents,
        clean_cash_cents=v.clean_cash_cents,
        leader_account_cents=v.leader_account_cents,
        left_behind=left_behind(state, balances),
        score=score(state, data, balances),
    )


def final_score(state: CoreState, data: GameData, balances: LedgerBalances) -> Score:
    """The score, once the campaign has ended."""
    if state.meta.status == ACTIVE or state.sub(SaveInfo).ended_turn is None:
        raise ExitResultError("the campaign has not ended")
    return score(state, data, balances)


__all__ = [
    "exit_result",
    "explain",
    "final_score",
    "legitimacy_view",
]

"""The Automation API (PL-M17 sub-tasks 10-12; ADR PL-0017): the Automation screen (areas,
owners, limits, guardrails, proposals, each owner's record), the monthly digest, Holiday, and
the Automation screen's bodies for `POST /actions`.

Responses are built from shown values only (SC-0008): an owner's displayed fit band, never
their area score, quality, the chance of a right month or whether a month was a mistake; the
area's KPIs from the month-end snapshots the dashboard shows.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Final, Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field
from simcore.kernel.calendar import format_turn, turn_to_ym, ym_to_turn
from simcore.kernel.errors import InvalidActionError
from simcore.state import CoreState
from sqlalchemy import select

from plaza import loader
from plaza.api.events_routes import critical_event_id
from plaza.config import get_settings
from plaza.db import saves
from plaza.db.models import EventTextRow, HolidayRow, HolidaySummaryRow
from plaza.sim.automation import actions as acts
from plaza.sim.automation import owners as own
from plaza.sim.automation.config import AreaDef
from plaza.sim.automation.holiday import HolidayPlan, stop_reason
from plaza.sim.automation.state import AreaMonth, Automation
from plaza.sim.books import cash
from plaza.sim.council import name_of
from plaza.sim.data_models import GameData
from plaza.sim.events_world import money_text
from plaza.sim.heat import BAND_NAMES
from plaza.sim.members import Members
from plaza.sim.state import PLAYER_ORG_ID, is_active, last_turn

TEMPLATES: Final[dict[str, str]] = {
    "automation_given": "{name} now runs {area}, with a limit of {limit} a decision.",
    "automation_taken_back": "You run {area} yourself again.",
    "automation_returned": "{area} is back with you: its owner can no longer run it.",
}

KPI_LABELS: Final[dict[str, str]] = {
    "output_lots": "Lots made",
    "supply_cents": "Supply bill",
    "lots_sold": "Lots sold",
    "lots_shipped": "Lots shipped",
    "lots_lost": "Lots lost",
    "cash_away_cents": "Cash away",
    "laundered_cents": "Laundered",
    "fees_and_leakage_cents": "Fees and leakage",
    "laundering_capacity_cents": "Laundering capacity",
    "hot_people": "Members drawing heat",
    "coordination_bp": "Coordination",
    "org_heat_band": "Heat",
    "members": "Members",
    "payroll_cents": "Payroll",
    "pay_owed_cents": "Pay owed",
}
REASONS: Final[dict[str, str]] = {
    "game_over": "The campaign has ended.",
    "event": "An event needs you.",
    "proposal": "A proposal waits for your approval.",
    "cash": "Dirty cash at home is running low.",
    "case": "A case against you or a seat holder moved on.",
    "war": "A war has been declared on the organisation.",
    "council": "The December council opens.",
    "end": "The holiday reached its end month.",
    "stopped": "You stopped the holiday.",
}
HOLIDAY_ID: Final = 1  # tunable-exempt: the one holiday row
MONEY_KPIS: Final = ("_cents",)


# --- the Automation screen's bodies -------------------------------------------------------------


def render_params(template: str | None, params: dict[str, Any]) -> dict[str, Any]:
    """A limit in dollars, as the player reads it."""
    if template == "automation_given" and "limit_cents" in params:
        return {**params, "limit": money_text(int(params["limit_cents"]))}
    return params


class SetAreaOwnerIn(BaseModel):
    kind: Literal["set_area_owner"]
    area: str
    owner_id: int | None


class AutomateAllIn(BaseModel):
    kind: Literal["automate_all"]


class SetAreaLimitIn(BaseModel):
    kind: Literal["set_area_limit"]
    area: str
    limit_cents: int


class SetAreaPriorityIn(BaseModel):
    kind: Literal["set_area_priority"]
    area: str
    priority: int


class SetAreaOptionsIn(BaseModel):
    kind: Literal["set_area_options"]
    area: str
    answer_events: bool


class SetGuardrailIn(BaseModel):
    kind: Literal["set_guardrail"]
    area: str
    key: str
    value: int


class AnswerProposalIn(BaseModel):
    kind: Literal["answer_proposal"]
    proposal_id: int
    approve: bool
    amount_cents: int | None = None


class SetOwnerTemperIn(BaseModel):  # PL-M18
    kind: Literal["set_owner_temper"]
    person_id: int
    temper: Literal["steady", "cautious"]


AUTOMATION_BODIES: Final = (
    SetAreaOwnerIn,
    AutomateAllIn,
    SetAreaLimitIn,
    SetAreaPriorityIn,
    SetAreaOptionsIn,
    SetGuardrailIn,
    AnswerProposalIn,
    SetOwnerTemperIn,  # PL-M18
)


def to_action(body: Any) -> acts.AutomationAction:
    fields = body.model_dump(exclude={"kind"})
    match body.kind:
        case "set_area_owner":
            return acts.SetAreaOwner(**fields)
        case "automate_all":
            return acts.AutomateAll()
        case "set_area_limit":
            return acts.SetAreaLimit(**fields)
        case "set_area_priority":
            return acts.SetAreaPriority(**fields)
        case "set_area_options":
            return acts.SetAreaOptions(**fields)
        case "set_guardrail":
            return acts.SetGuardrail(**fields)
        case "set_owner_temper":
            return acts.SetOwnerTemper(**fields)
        case _:
            return acts.AnswerProposal(**fields)


# --- responses ----------------------------------------------------------------------------------


class PersonOut(BaseModel):
    id: int
    name: str
    role: str  # the role's label
    seat: str | None  # the seat's label, if they hold one
    fit: str  # the displayed fit band for this area
    owner_kind: Literal["seat", "second_in_command", "lead"]
    energy_used: int  # of `owner_energy`, across the areas they own now
    temper: Literal["steady", "cautious"] = "steady"  # PL-M18: set by the player


class GuardrailOut(BaseModel):
    key: str
    label: str
    value: int
    default: int
    min: int
    max: int


class KpiOut(BaseModel):
    key: str
    label: str
    value: int
    previous: int | None  # the month before
    unit: Literal["money", "pct", "count", "band"]
    text: str  # the value in words (a band's name), or ""


class RecordOut(BaseModel):
    year: int  # the calendar year
    months: int
    decisions: int
    events_answered: int
    proposals: int
    approved: int
    declined: int
    expired: int


class AreaOut(BaseModel):
    key: str
    label: str
    does: str
    status: Literal["manual", "automated", "cannot"]
    cannot_reason: str | None
    owner: PersonOut | None
    candidates: list[PersonOut]
    limit_cents: int
    monthly_cap_cents: int
    priority: int
    answer_events: bool
    energy: int  # what the area takes of its owner's month
    guardrails: list[GuardrailOut]
    decisions_last_month: int
    committed_last_month_cents: int
    no_time_last_month: bool
    over_budget_last_month: bool
    proposals_waiting: int
    kpis: list[KpiOut]
    record: list[RecordOut]  # the owner's record, by year, newest first


class ProposalOut(BaseModel):
    id: int
    area: str
    area_label: str
    owner_id: int
    owner_name: str
    made_label: str
    expires_label: str
    text: str
    commitment_cents: int
    one_off: bool
    amount_cents: int | None  # the amount Modify may change, if the move has one


class AutomationOut(BaseModel):
    owner_energy: int
    free_areas: int  # areas one owner runs before every area they run suffers (PL-M20b)
    areas: list[AreaOut]
    proposals: list[ProposalOut]


class DigestAreaOut(BaseModel):
    key: str
    label: str
    owner_name: str
    decisions: int
    lines: list[str]
    more_lines: int
    committed_cents: int
    limit_cents: int
    events_answered: int
    proposals: list[ProposalOut]
    kpis: list[KpiOut]
    no_time: bool
    over_budget: bool


class DigestOut(BaseModel):
    turn: int
    title: str
    opening: str
    areas: list[DigestAreaOut]
    worth: list[str]  # "worth your attention"


class HolidayIn(BaseModel):
    until: str = Field(pattern=r"^\d{4}-\d{2}$")  # the end month, YYYY-MM
    stop_severity: Literal["minor", "major", "critical"] | None = None
    stop_for_approvals: bool = True
    stop_for_council: bool = True


class HolidayFiguresOut(BaseModel):
    dirty_cents: int
    clean_cents: int
    revenue_cents: int
    members: int
    heat_band: str


class HolidaySummaryOut(BaseModel):
    turn: int
    months: int
    start: HolidayFiguresOut
    end: HolidayFiguresOut
    events_answered: int
    proposals: int
    hires: int
    departures: int
    reason: str
    reason_text: str


class MonthOptionOut(BaseModel):
    value: str  # YYYY-MM, as HolidayIn takes it
    label: str


class HolidayOut(BaseModel):
    active: bool
    until_value: str  # YYYY-MM
    months: list[MonthOptionOut]  # every end month the Holiday may take, this month first
    until_label: str
    until_turn: int
    stop_severity: str
    stop_for_approvals: bool
    stop_for_council: bool
    max_label: str
    default_label: str
    summary: HolidaySummaryOut | None


class HolidayStepOut(BaseModel):
    played_label: str
    go_on: bool
    reason: str | None
    reason_text: str | None
    summary: HolidaySummaryOut | None


# --- views --------------------------------------------------------------------------------------


def _unit(key: str) -> Literal["money", "pct", "count", "band"]:
    if key.endswith("_cents"):
        return "money"
    if key.endswith("_bp"):
        return "pct"
    if key.endswith("_band"):
        return "band"
    return "count"


def _int(value: object) -> int:
    return int(value) if isinstance(value, (int, float)) else 0


def kpis(area: AreaDef, snaps: dict[int, dict[str, object]], turn: int) -> list[KpiOut]:
    now, before = snaps.get(turn, {}), snaps.get(turn - 1)
    out = []
    for key in area.kpis:
        value = _int(now.get(key))
        unit = _unit(key)
        text = BAND_NAMES[min(value, len(BAND_NAMES) - 1)] if unit == "band" else ""
        out.append(
            KpiOut(
                key=key,
                label=KPI_LABELS.get(key, key.replace("_", " ").capitalize()),
                value=value,
                previous=None if before is None else _int(before.get(key)),
                unit=unit,
                text=text,
            )
        )
    return out


def _person(state: CoreState, data: GameData, area: AreaDef, pid: int) -> PersonOut:
    person = state.sub(Members).person(pid)
    assert person is not None
    seat = own.seat_of(state, pid)
    kind = own.owner_kind(state, data, area, pid)
    return PersonOut(
        id=pid,
        name=name_of(state, pid),
        role=data.roles.role(person.role).label,
        seat=None if seat is None else data.seats.seat(seat).label,
        fit=str(own.shown_fit(state, data, area, pid)),
        owner_kind=kind or "lead",
        energy_used=own.energy_used(data, state.sub(Automation), pid),
        temper="cautious" if state.sub(Automation).temper_of(pid) == "cautious" else "steady",
    )


def _proposal_out(state: CoreState, data: GameData, p: Any) -> ProposalOut:
    amount = next((v for k, v in p.params if k == "amount_cents"), None)
    start = state.meta.start_ym
    return ProposalOut(
        id=p.id,
        area=p.area,
        area_label=data.automation.area(p.area).label,
        owner_id=p.owner_id,
        owner_name=name_of(state, p.owner_id),
        made_label=format_turn(p.turn, start),
        expires_label=format_turn(p.expires_turn, start),
        text=p.text,
        commitment_cents=p.commitment_cents,
        one_off=p.one_off,
        amount_cents=amount if isinstance(amount, int) else None,
    )


def automation_view(
    state: CoreState, data: GameData, snaps: dict[int, dict[str, object]]
) -> AutomationOut:
    auto = state.sub(Automation)
    bal = data.balance.automation
    last = state.turn - 1
    areas = []
    for area in data.automation.areas:
        setting = auto.setting(area.key)
        ranked = [
            (-own.shown_rank(state, data, area, p), p) for p in own.eligible(state, data, area)
        ]
        candidates = [p for _r, p in sorted(ranked)]
        reason = own.cannot_automate(state, data, area)
        month: AreaMonth | None = auto.month(last, area.key)
        owner = setting.owner_id
        status: Literal["manual", "automated", "cannot"] = (
            "automated" if owner is not None else "cannot" if reason else "manual"
        )
        records = sorted(
            (r for r in auto.records if r.person_id == owner and r.area == area.key),
            key=lambda r: -r.year,
        )
        areas.append(
            AreaOut(
                key=area.key,
                label=area.label,
                does=area.does,
                status=status,
                cannot_reason=reason,
                owner=None if owner is None else _person(state, data, area, owner),
                candidates=[_person(state, data, area, p) for p in candidates],
                limit_cents=setting.limit_cents,
                monthly_cap_cents=setting.limit_cents * bal.monthly_limit_mult,
                priority=setting.priority,
                answer_events=setting.answer_events,
                energy=area.energy,
                guardrails=[
                    GuardrailOut(
                        key=g.key,
                        label=g.label,
                        value=setting.rail(g.key, g.default),
                        default=g.default,
                        min=g.min,
                        max=g.max,
                    )
                    for g in area.guardrails
                ],
                decisions_last_month=0 if month is None else month.decisions,
                committed_last_month_cents=0 if month is None else month.committed_cents,
                no_time_last_month=month is not None and month.no_time,
                over_budget_last_month=month is not None and month.over_budget,
                proposals_waiting=sum(1 for p in auto.waiting() if p.area == area.key),
                kpis=kpis(area, snaps, last),
                record=[
                    RecordOut(
                        year=turn_to_ym(r.year, state.meta.start_ym)[0],
                        months=r.months,
                        decisions=r.decisions,
                        events_answered=r.events_answered,
                        proposals=r.proposals,
                        approved=r.approved,
                        declined=r.declined,
                        expired=r.expired,
                    )
                    for r in records
                ],
            )
        )
    return AutomationOut(
        owner_energy=bal.owner_energy,
        free_areas=bal.free_areas,
        areas=areas,
        proposals=[_proposal_out(state, data, p) for p in auto.waiting()],
    )


def digest_view(
    state: CoreState,
    data: GameData,
    snaps: dict[int, dict[str, object]],
    turn: int,
    opening: str,
) -> DigestOut | None:
    """The digest of `turn`'s automated areas, or None when nothing was automated."""
    auto = state.sub(Automation)
    months = auto.months_of(turn)
    if not months:
        return None
    bal = data.balance.automation
    worth: list[str] = []
    out = []
    for m in months:
        area = data.automation.area(m.area)
        setting = auto.setting(m.area)
        made = [p for p in auto.proposals if p.turn == turn and p.area == m.area]
        lines = [line.text for line in m.lines]
        out.append(
            DigestAreaOut(
                key=m.area,
                label=area.label,
                owner_name=name_of(state, m.owner_id),
                decisions=m.decisions,
                lines=lines[: bal.did_lines],
                more_lines=max(0, len(lines) - bal.did_lines),
                committed_cents=m.committed_cents,
                limit_cents=setting.limit_cents,
                events_answered=len(m.events_answered),
                proposals=[_proposal_out(state, data, p) for p in made],
                kpis=kpis(area, snaps, turn),
                no_time=m.no_time,
                over_budget=m.over_budget,
            )
        )
        if m.no_time:
            worth.append(f"{name_of(state, m.owner_id)} had no time for {area.label.lower()}.")
        if m.over_budget:
            worth.append(f"{area.label} reached this month's budget; a decision waited.")
        worth += [f"{area.label}: {p.text}" for p in made if p.status == "waiting"]
    date = format_turn(turn, state.meta.start_ym)
    return DigestOut(
        turn=turn,
        title=f"Your month: {date}",
        opening=opening,
        areas=out,
        worth=worth[: bal.worth_lines],
    )


def _snaps(path: Path) -> dict[int, dict[str, object]]:
    return dict(saves.snapshots(path))


def digest_opening(path: Path, turn: int) -> str:
    """The digest's opening paragraph, as the text service wrote it (LLM or template)."""
    with saves.session_for(path) as session:
        row = session.scalars(
            select(EventTextRow)
            .where(EventTextRow.kind == "monthly_digest", EventTextRow.turn == turn + 1)
            .order_by(EventTextRow.id.desc())
        ).first()
        return "" if row is None else row.body


# --- Holiday ------------------------------------------------------------------------------------


def _figures(state: CoreState, path: Path) -> HolidayFiguresOut:
    _state, balances = saves.read_state(path)
    dirty, clean = cash(balances, PLAYER_ORG_ID)
    snaps = _snaps(path)
    now = snaps.get(state.turn - 1, {})
    band = _int(now.get("org_heat_band"))
    return HolidayFiguresOut(
        dirty_cents=dirty,
        clean_cents=clean,
        revenue_cents=_int(now.get("sales_cents")),
        members=len(state.sub(Members).active_ids(PLAYER_ORG_ID)),
        heat_band=BAND_NAMES[min(band, len(BAND_NAMES) - 1)],
    )


def _plan(row: HolidayRow) -> HolidayPlan:
    return HolidayPlan(
        until_turn=row.until_turn,
        stop_severity=row.stop_severity,
        stop_for_approvals=row.stop_for_approvals,
        stop_for_council=row.stop_for_council,
        stop_requested=row.stop_requested,
        cash_warned=row.cash_warned,
    )


def _summary_out(row: HolidaySummaryRow | None) -> HolidaySummaryOut | None:
    return None if row is None else HolidaySummaryOut.model_validate(json.loads(row.body_json))


def _latest_summary(path: Path) -> HolidaySummaryOut | None:
    with saves.session_for(path) as session:
        row = session.scalars(
            select(HolidaySummaryRow).order_by(HolidaySummaryRow.id.desc())
        ).first()
        return _summary_out(row)


def _ym(turn: int, start: tuple[int, int]) -> str:
    year, month = turn_to_ym(turn, start)
    return f"{year:04d}-{month:02d}"


def holiday_view(state: CoreState, data: GameData, path: Path) -> HolidayOut:
    hb = data.balance.holiday
    start = state.meta.start_ym
    final = last_turn(state)
    furthest = min(final, state.turn + hb.max_months - 1)
    default = min(furthest, state.turn + hb.default_months - 1)
    with saves.session_for(path) as session:
        row = session.get(HolidayRow, HOLIDAY_ID)
        active = row is not None and row.active
        until = default if row is None or not active else row.until_turn
        out = HolidayOut(
            active=active,
            until_label=format_turn(until, start),
            until_value=_ym(until, start),
            months=[
                MonthOptionOut(value=_ym(t, start), label=format_turn(t, start))
                for t in range(state.turn, furthest + 1)
            ],
            until_turn=until,
            stop_severity=hb.default_stop if row is None else row.stop_severity,
            stop_for_approvals=True if row is None else row.stop_for_approvals,
            stop_for_council=True if row is None else row.stop_for_council,
            max_label=format_turn(furthest, start),
            default_label=format_turn(default, start),
            summary=None,
        )
    out.summary = _latest_summary(path)
    return out


def start_holiday(state: CoreState, data: GameData, path: Path, body: HolidayIn) -> None:
    hb = data.balance.holiday
    year, month = (int(x) for x in body.until.split("-"))
    until = ym_to_turn(year, month, state.meta.start_ym)
    furthest = min(last_turn(state), state.turn + hb.max_months - 1)
    if not state.turn <= until <= furthest:
        raise InvalidActionError(
            f"a holiday ends between {format_turn(state.turn, state.meta.start_ym)} and"
            f" {format_turn(furthest, state.meta.start_ym)}"
        )
    if not is_active(state):
        raise InvalidActionError("the campaign has ended")
    if critical_event_id(state) is not None:
        raise InvalidActionError("answer the critical event before you go away")
    figures: dict[str, Any] = _figures(state, path).model_dump()
    figures["member_ids"] = sorted(state.sub(Members).active_ids(PLAYER_ORG_ID))
    with saves.session_for(path) as session, session.begin():
        row = session.get(HolidayRow, HOLIDAY_ID)
        if row is None:
            row = HolidayRow(id=HOLIDAY_ID)
            session.add(row)
        row.active = True
        row.start_turn = state.turn
        row.until_turn = until
        row.stop_severity = body.stop_severity or hb.default_stop
        row.stop_for_approvals = body.stop_for_approvals
        row.stop_for_council = body.stop_for_council
        row.stop_requested = False
        row.cash_warned = False
        row.start_json = json.dumps(figures, sort_keys=True)
        row.reason = ""


def _summary(
    before: CoreState, after: CoreState, path: Path, row: HolidayRow, reason: str
) -> dict[str, Any]:
    started = json.loads(row.start_json)
    start = HolidayFiguresOut.model_validate(started)
    there = set(started.get("member_ids", ()))
    auto = after.sub(Automation)
    turns = range(row.start_turn, after.turn)
    answered = sum(len(m.events_answered) for m in auto.months if m.turn in turns)
    proposals = sum(1 for p in auto.proposals if p.turn in turns)
    mine = [e for e in after.sub(Members).employments if e.entity_id == PLAYER_ORG_ID]
    hires = sum(1 for e in mine if e.start_turn in turns and e.person_id not in there)
    gone = sum(1 for e in mine if e.end_turn is not None and e.end_turn in turns)
    del before
    return {
        "turn": after.turn - 1,
        "months": len(turns),
        "start": start.model_dump(),
        "end": _figures(after, path).model_dump(),
        "events_answered": answered,
        "proposals": proposals,
        "hires": hires,
        "departures": gone,
        "reason": reason,
        "reason_text": REASONS[reason],
    }


def step_holiday(path: Path, data: GameData, advance: Any) -> HolidayStepOut:
    """One month of the holiday: one ordinary Continue (`advance`), then the stop check."""
    before, _balances = saves.read_state(path)
    with saves.session_for(path) as session:
        row = session.get(HolidayRow, HOLIDAY_ID)
        if row is None or not row.active:
            raise InvalidActionError("no holiday is running")
        plan = _plan(row)
    if plan.stop_requested:
        reason: str | None = "stopped"
        after = before
    else:
        advance()
        after, balances = saves.read_state(path)
        reason = stop_reason(before, after, balances, data, plan)
    summary = None
    with saves.session_for(path) as session, session.begin():
        row = session.get(HolidayRow, HOLIDAY_ID)
        assert row is not None
        if reason == "cash":
            row.cash_warned = True
        if reason is not None:
            body = _summary(before, after, path, row, reason)
            row.active = False
            row.reason = reason
            session.add(HolidaySummaryRow(turn=body["turn"], body_json=json.dumps(body)))
            summary = HolidaySummaryOut.model_validate(body)
    return HolidayStepOut(
        played_label=format_turn(after.turn - 1, after.meta.start_ym),
        go_on=reason is None,
        reason=reason,
        reason_text=None if reason is None else REASONS[reason],
        summary=summary,
    )


def stop_holiday(path: Path) -> None:
    """The player pressed Stop: the next step ends the holiday without playing a month."""
    with saves.session_for(path) as session, session.begin():
        row = session.get(HolidayRow, HOLIDAY_ID)
        if row is not None and row.active:
            row.stop_requested = True


# --- routes -------------------------------------------------------------------------------------


def register(errors: dict[int | str, dict[str, Any]], advance: Any) -> APIRouter:
    """`advance(slug)` is the app's own Continue (the same turn, transaction and texts)."""
    router = APIRouter()

    def _open(slug: str) -> tuple[Path, CoreState, GameData]:
        path = saves.open_save(get_settings().resolved_save_dir(), slug)
        state, _balances = saves.read_state(path)
        return path, state, loader.data_for(state)

    @router.get(
        "/api/saves/{slug}/automation",
        response_model=AutomationOut,
        responses=errors,
        operation_id="getAutomation",
    )
    def get_automation(slug: str) -> AutomationOut:
        """Each area: its owner and the members who may own it (displayed fit), status, limit,
        priority, guardrails, last month's work, KPIs and the owner's record; the proposals."""
        path, state, data = _open(slug)
        return automation_view(state, data, _snaps(path))

    @router.get(
        "/api/saves/{slug}/digest",
        response_model=DigestOut | None,
        responses=errors,
        operation_id="getDigest",
    )
    def get_digest(slug: str, turn: int | None = None) -> DigestOut | None:
        """The monthly digest of the month just played (or of `turn`)."""
        path, state, data = _open(slug)
        month = state.turn - 1 if turn is None else turn
        return digest_view(state, data, _snaps(path), month, digest_opening(path, month))

    @router.get(
        "/api/saves/{slug}/holiday",
        response_model=HolidayOut,
        responses=errors,
        operation_id="getHoliday",
    )
    def get_holiday(slug: str) -> HolidayOut:
        path, state, data = _open(slug)
        return holiday_view(state, data, path)

    @router.post(
        "/api/saves/{slug}/holiday",
        response_model=HolidayOut,
        responses=errors,
        operation_id="startHoliday",
    )
    def post_holiday(slug: str, body: HolidayIn) -> HolidayOut:
        """Start a holiday: Continue until the end month or an interruption."""
        path, state, data = _open(slug)
        start_holiday(state, data, path, body)
        return holiday_view(state, data, path)

    @router.post(
        "/api/saves/{slug}/holiday/step",
        response_model=HolidayStepOut,
        responses=errors,
        operation_id="stepHoliday",
    )
    def post_holiday_step(slug: str) -> HolidayStepOut:
        """Play one month of the holiday; says whether to go on and, if not, why."""
        path, _state, data = _open(slug)
        return step_holiday(path, data, lambda: advance(slug))

    @router.post(
        "/api/saves/{slug}/holiday/stop",
        response_model=HolidayOut,
        responses=errors,
        operation_id="stopHoliday",
    )
    def post_holiday_stop(slug: str) -> HolidayOut:
        path, state, data = _open(slug)
        stop_holiday(path)
        return holiday_view(state, data, path)

    return router

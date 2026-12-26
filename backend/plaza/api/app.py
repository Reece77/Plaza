"""FastAPI app. OpenAPI is the contract; the front end's client is generated from it
(`pnpm gen:api`, checked by `make check-api`). Adapted from Partner Track's `ptk/api/app.py`
at PT-M0. Responses carry only public values (SC-0008): a member is returned only through
the organisation's views (`plaza.sim.member_views`), never as a `Person`, so informant risk,
potential and the other hidden values cannot reach a response.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from simcore.events.effects import check_continue
from simcore.events.models import EventsState
from simcore.kernel.calendar import YearMonth, format_turn, turn_to_ym, ym_to_turn
from simcore.kernel.errors import (
    CriticalEventOpenError,
    EventActionError,
    SimError,
    UnknownCandidateError,
    UnknownEventError,
    UnknownOfferError,
    UnknownPersonError,
    UnknownSearchError,
    UnknownSeatError,
    UnknownUnitError,
)
from simcore.state import CoreState
from simcore_db.turns import SaveBusyError
from simcore_llm.settings import month_spend, reset_date, save_settings

from plaza import loader
from plaza.api import (
    agency_routes,
    automation_routes,
    books_routes,
    conflict_routes,
    corridors_routes,
    council_routes,
    events_routes,
    heat_routes,
    imports_routes,
    influence_routes,
    leader_routes,
    legitimacy_routes,
    logistics_routes,
    org_routes,
    presentation_routes,
    quality_routes,
    research_routes,
    rivals_routes,
    sitdowns_routes,
    supply_routes,
    territory_routes,
)
from plaza.api.recruitment_api import add_recruitment_routes
from plaza.config import get_settings
from plaza.db import saves
from plaza.events.service import Meter, write_month
from plaza.llm.kinds import adapter as llm_adapter
from plaza.llm.kinds import llm_settings
from plaza.presentation.errors import JobNotFoundError, NotGameOverError, UnknownStartError
from plaza.sim.agency_views import cases_summary, suspicion_view
from plaza.sim.books import CLEAN_CASH, DIRTY_CASH, cash
from plaza.sim.books_state import Books
from plaza.sim.books_views import books_view
from plaza.sim.colleagues import relationships_of
from plaza.sim.corridors import is_live, region_of
from plaza.sim.council import name_of, penalised_plazas
from plaza.sim.council_state import Council
from plaza.sim.council_views import council_view
from plaza.sim.data_models import GameData
from plaza.sim.errors import (
    AutomationRuleError,
    BooksRuleError,
    CaseNotFoundError,
    ConflictRuleError,
    CouncilRuleError,
    EnforcementRuleError,
    ExitResultError,
    FinancierNotFoundError,
    FrontNotFoundError,
    GameOverError,
    HeatNotFoundError,
    ImportRuleError,
    InfluenceRuleError,
    InvalidLeaderAgeError,
    InvalidSaveNameError,
    LeaderRuleError,
    LegitimacyRuleError,
    LoanNotFoundError,
    LogisticsRuleError,
    MotionNotFoundError,
    PersonNotFoundError,
    PlazaNotFoundError,
    ProducerNotFoundError,
    ResearchRuleError,
    RivalNotFoundError,
    RouteNotFoundError,
    SaveExistsError,
    SaveNotFoundError,
    SitdownRuleError,
    SiteNotFoundError,
    SupplyRuleError,
    TerritoryRuleError,
    TextNotFoundError,
    UnknownBackgroundError,
    UnknownDifficultyError,
    UnknownKpiError,
    UnknownScenarioError,
    WarNotFoundError,
)
from plaza.sim.fronts import front_type
from plaza.sim.heat_views import band_of_record, heat_summary, person_heat, plaza_bands
from plaza.sim.holders import SPLINTER_HOLDER, holder_of
from plaza.sim.interfaces import CLEAN_CASH_KPI, DIRTY_CASH_KPI
from plaza.sim.logistics_state import Logistics
from plaza.sim.member_views import (
    AttrRangeView,
    MemberSummaryView,
    detail_view,
    roster_view,
)
from plaza.sim.members import Members
from plaza.sim.recruitment import Recruitment, monthly_payroll_cents
from plaza.sim.rivals_state import Rivals
from plaza.sim.state import PLAYER_ORG_ID, Organisation, SaveInfo, is_active, last_turn
from plaza.sim.supply_state import Supply
from plaza.sim.territory import TerritoryKpis
from plaza.sim.territory_views import territory_view

_STATUS: dict[type[SimError], int] = {
    SaveNotFoundError: 404,
    UnknownKpiError: 404,
    SaveExistsError: 409,
    GameOverError: 409,
    SaveBusyError: 409,
    InvalidSaveNameError: 400,
    UnknownScenarioError: 400,
    UnknownDifficultyError: 400,
    UnknownBackgroundError: 400,
    InvalidLeaderAgeError: 400,
    PersonNotFoundError: 404,
    PlazaNotFoundError: 404,  # PL-M3a
    HeatNotFoundError: 404,  # PL-M5a
    CaseNotFoundError: 404,  # PL-M5b
    RivalNotFoundError: 404,  # PL-M7a
    WarNotFoundError: 404,  # PL-M7b
    ConflictRuleError: 400,  # PL-M7b
    EnforcementRuleError: 400,
    TerritoryRuleError: 400,
    SiteNotFoundError: 404,  # PL-M3b
    SupplyRuleError: 400,
    RouteNotFoundError: 404,  # PL-M3c
    LogisticsRuleError: 400,
    UnknownCandidateError: 404,
    UnknownOfferError: 404,
    UnknownSearchError: 404,
    UnknownPersonError: 404,
    UnknownUnitError: 404,  # PL-M2
    UnknownSeatError: 404,
    FrontNotFoundError: 404,  # PL-M4
    FinancierNotFoundError: 404,
    LoanNotFoundError: 404,
    BooksRuleError: 400,
    MotionNotFoundError: 404,  # PL-M6
    CouncilRuleError: 400,
    ProducerNotFoundError: 404,  # PL-M7c
    ImportRuleError: 400,
    AutomationRuleError: 400,  # PL-M17
    ResearchRuleError: 400,  # PL-M11
    InfluenceRuleError: 400,  # PL-M16
    LegitimacyRuleError: 400,  # PL-M19
    SitdownRuleError: 400,  # PL-M15
    ExitResultError: 409,  # PL-M19
    LeaderRuleError: 400,  # PL-M18
    CriticalEventOpenError: 409,  # PL-M8
    UnknownEventError: 404,
    EventActionError: 400,
    TextNotFoundError: 404,
    NotGameOverError: 409,  # PL-M9d
    UnknownStartError: 400,
    JobNotFoundError: 404,
}
_KPI_ACCOUNTS = {DIRTY_CASH_KPI: DIRTY_CASH, CLEAN_CASH_KPI: CLEAN_CASH}


class ErrorBody(BaseModel):
    code: str
    message: str
    event_id: int | None = None  # PL-M8: the critical event Continue waits on


class OptionOut(BaseModel):
    id: str
    name: str
    description: str


class MetaOut(BaseModel):
    scenarios: list[OptionOut]
    difficulties: list[OptionOut]
    backgrounds: list[OptionOut]
    default_scenario: str
    default_difficulty: str
    leader_age_min: int
    leader_age_max: int
    leader_age_default: int


class SaveOut(BaseModel):
    slug: str
    name: str
    org_name: str
    leader_name: str
    turn: int
    date_label: str
    status: str


class NewGameIn(BaseModel):
    slug: str = Field(min_length=1, max_length=63)
    org_name: str = Field(min_length=1, max_length=120)
    leader_name: str = Field(min_length=1, max_length=120)
    background: str
    difficulty: str | None = None
    scenario_id: str | None = None
    ironman: bool = False
    seed: int | None = Field(default=None, ge=0, le=2**64 - 1)
    leader_age: int | None = None  # years; the balance file's range (28-45) is checked by the sim
    guide: bool | None = None  # PL-M9d: the guided first year; None: the profile's default
    lean: Literal["", "feared", "respected", "reckless", "discreet"] = ""  # PL-M18
    family: Literal["none", "partner", "partner_children"] = "none"  # PL-M18
    dynasty: bool = False  # PL-M18: the campaign runs to December 2065


class StateOut(BaseModel):
    slug: str
    org_name: str
    leader_name: str
    background: str
    difficulty: str
    ironman: bool
    turn: int
    date_label: str
    last_turn: int
    last_date_label: str
    ended_date_label: str | None = None  # PL-M9d: the month a finished game ended
    dirty_cash_cents: int
    clean_cash_cents: int
    members: int
    payroll_cents: int  # the month's pay bill (PL-M1b)
    plazas_held: int  # PL-M3a: held plazas (claims not counted)
    plazas_contested: int  # PL-M3a: held plazas contested
    plaza_tax_cents: int  # PL-M3a: last month's plaza tax
    sites: int  # PL-M3b: sites open
    output_lots: int  # PL-M3b: last month's output, all sites
    lots_sold: int  # PL-M3b: last month's lots sold, all markets
    sales_cents: int  # PL-M3b: last month's sales
    margin_cents: int  # PL-M3b: last month's sales less supply, site running costs and transit
    laundered_cents: int  # PL-M4: dirty cash the fronts took last month
    capacity_used_bp: int  # PL-M4: of the fronts' ceilings last month
    debt_cents: int  # PL-M4: owed to financiers
    council_seats: int  # PL-M6: seats filled
    mean_confidence: float | None  # PL-M6: weight-averaged, None with no seat
    months_low: int  # PL-M6: months in a row below the deposition line
    next_meeting_label: str  # PL-M6: the next December council
    standing: Literal["leader", "holder"]  # PL-M6: the player's standing
    heat_band: str  # PL-M5a: the organisation's heat band (never a value)
    heat_trend: Literal["rising", "steady", "falling"]  # PL-M5a: over the month
    press_band: str  # PL-M5a
    cases_open: int = 0  # PL-M5b: discovered open cases
    cases_warned: int = 0  # PL-M5b: their stage ends soon
    cases_furthest: str | None = None  # PL-M5b: the furthest stage among them
    leader_in_custody: bool = False  # PL-M5b
    status: Literal["active", "campaign_complete", "game_over", "lawful_exit"]
    critical_event_id: int | None = None  # PL-M8: Continue is refused while it waits
    inbox_unread: int = 0  # PL-M8: events still to answer
    achievements_earned: list[presentation_routes.EarnedOut] = []  # PL-M9d: for a toast


class AttrRangeOut(BaseModel):
    """One attribute as the organisation sees it: an integer range on 1-20."""

    key: str
    label: str
    group: str
    lo: int
    hi: int


class MemberSummaryOut(BaseModel):
    id: int
    first_name: str
    last_name: str
    age: int
    role: str
    role_label: str
    rank: str
    rank_label: str
    is_leader: bool
    rating: float
    loyalty: AttrRangeOut
    ambition: AttrRangeOut
    strain: int
    burnt_out: bool
    start_turn: int
    start_date_label: str
    pay_monthly_cents: int
    morale_band: str | None
    region: str
    region_label: str
    sponsor_id: int | None
    sponsor_name: str | None


class SuspicionOut(BaseModel):
    """PL-M5b: a suspicion reading, a range on none, slight, some, strong, grave (never one
    step: never a certainty)."""

    low: str
    high: str
    date_label: str | None  # the month of the reading
    cut_out: bool
    revealed: bool


class RelationshipOut(BaseModel):
    """PL-M10c: a member's relationship with someone they work with, as a label."""

    role: Literal["unit leader", "the leader"]
    person_id: int
    name: str
    label: Literal["hostile", "strained", "neutral", "good", "close"]


class MemberDetailOut(BaseModel):
    summary: MemberSummaryOut
    skills: list[AttrRangeOut]
    personality: list[AttrRangeOut]
    familiarity: list[AttrRangeOut]  # PL-M3a: each plaza's, key the plaza's, label its name
    potential: str
    interests: list[str]
    work_style: str | None
    revealed_tags: list[str]
    heat_band: str | None = None  # PL-M5a: the member's heat band, None for a non-member
    heat_trend: Literal["rising", "steady", "falling"] | None = None  # PL-M5a: over the month
    suspicion: SuspicionOut | None = None  # PL-M5b: the latest reading, None without one
    relationships: list[RelationshipOut] = []  # PL-M10c: labels only, never a value


class ExplainLineOut(BaseModel):
    turn: int
    date_label: str
    book: str
    memo: str
    amount_cents: int


class ExplainOut(BaseModel):
    kpi: str
    account: str
    total_cents: int
    lines: list[ExplainLineOut]


class MapZoneOut(BaseModel):
    id: str
    name: str


class MapPlazaOut(BaseModel):
    id: int
    key: str
    name: str
    state: str
    country: str
    zone: str
    zone_name: str  # PL-M14b: a market plaza abroad names its own market
    kind: str
    lat: float  # drawing position only
    lon: float
    neighbours: list[int]  # plaza ids joined by an edge, sorted
    # PL-M3a: the plaza as live state (basis points 0-10,000, shown 0-100; money in cents)
    holder: Literal["player", "unaligned"]
    claim: bool
    contested: bool
    control_bp: int | None
    control_target_bp: int | None
    loyalty_bp: int | None
    tax_level: str | None
    yield_cents: int
    upkeep_cents: int
    patronage_cents: int
    unit_ids: list[int]
    members: int
    site_ids: list[int]  # PL-M3b: the organisation's sites here
    fronts: list[str]  # PL-M4: the organisation's fronts here, by type and id
    holder_id: int | None  # PL-M6: the member who holds it (None: the leader's own)
    holder_name: str | None
    no_holder_penalty: bool  # PL-M6: beyond the plazas the leader holds directly
    splinter_name: str | None  # PL-M6: the splinter's leader, when a splinter holds it
    can_claim: bool
    months_to_held_lo: int | None
    months_to_held_hi: int | None
    heat_band: str | None = None  # PL-M5a: a held or claimed plaza's heat band
    # PL-M7a: the organisation holding it (the player, a rival or a splinter not yet a rival),
    # and a rival's claim on an unaligned plaza
    org_id: int | None = None
    org_name: str | None = None
    org_kind: Literal["player", "rival", "splinter"] | None = None
    rival_claim_id: int | None = None
    rival_claim_name: str | None = None
    can_attack: bool = False  # PL-M7b: sending a crew or cell here opens a war
    region_id: int = 1  # PL-M14: the region it lies in
    entered: bool = True  # PL-M14: false in a region not entered: its holders are not simulated


class MapEdgeOut(BaseModel):
    a: int
    b: int


class MapRouteOut(BaseModel):
    """A catalogue route drawn on the map (PL-M3c): its path as plaza ids, and whether the
    player runs it. Terms and Explain are on `/routes`."""

    id: int
    key: str
    name: str
    method: str
    path: list[int]
    direct: bool
    open: bool
    heat_band: str | None = None  # PL-M5a: an open route's heat band


class MapOut(BaseModel):
    zones: list[MapZoneOut]
    plazas: list[MapPlazaOut]
    edges: list[MapEdgeOut]
    routes: list[MapRouteOut]  # PL-M3c
    home_plaza_id: int  # PL-M3a
    tax_levels: list[str]  # PL-M3a: the levels a held plaza may be set to
    max_upkeep_cents: int  # PL-M3a: spending limits a month, per plaza
    max_patronage_cents: int


class LlmSettingsOut(BaseModel):
    adapter: Literal["claude", "templates", "mock"]
    has_key: bool
    monthly_budget_cents: int
    spent_cents: float
    calls: int
    resets_on: str


class LlmSettingsIn(BaseModel):
    adapter: Literal["claude", "templates"]
    monthly_budget_cents: int = Field(ge=0, le=1_000_000)


def _next_meeting(state: CoreState, meeting_month: int) -> str:
    """The next council meeting's month label (this month's if it is the meeting month)."""
    year, month = turn_to_ym(state.turn, state.meta.start_ym)
    if month > meeting_month:
        year += 1
    return format_turn(ym_to_turn(year, meeting_month, state.meta.start_ym), state.meta.start_ym)


def _suspicion(state: CoreState, person_id: int) -> SuspicionOut | None:
    s = suspicion_view(state, person_id)
    if s is None:
        return None
    return SuspicionOut(
        low=s.low,
        high=s.high,
        date_label=None if s.turn < 0 else format_turn(s.turn, state.meta.start_ym),
        cut_out=s.cut_out,
        revealed=s.revealed,
    )


def _state(slug: str) -> StateOut:
    path = saves.open_save(get_settings().resolved_save_dir(), slug)
    state, balances = saves.read_state(path)
    org, info = state.sub(Organisation), state.sub(SaveInfo)
    start = state.meta.start_ym
    dirty, clean = cash(balances, org.id)
    status = state.meta.status
    territory = TerritoryKpis().kpis(state, org.id)  # PL-M3a
    supply = state.sub(Supply)  # PL-M3b: the last month played
    books = books_view(state, loader.data_for(state), balances, state.turn - 1)  # PL-M4
    council = council_view(state, loader.data_for(state))  # PL-M6
    heat = heat_summary(state, loader.data_for(state), balances)  # PL-M5a
    cases = cases_summary(state, loader.data_for(state))  # PL-M5b
    month = max((m.turn for m in supply.markets), default=-1)
    worked = [x for x in supply.sites if x.last_turn == month]
    sales = sum(m.revenue_cents for m in supply.markets if m.turn == month)
    shipped = state.sub(Logistics).month
    return StateOut(
        slug=slug,
        org_name=org.name,
        leader_name=org.leader_name,
        background=org.background,
        difficulty=info.difficulty,
        ironman=info.ironman,
        turn=state.turn,
        date_label=format_turn(state.turn, start),
        last_turn=last_turn(state),
        last_date_label=format_turn(last_turn(state), start),
        ended_date_label=(None if info.ended_turn is None else format_turn(info.ended_turn, start)),
        dirty_cash_cents=dirty,
        clean_cash_cents=clean,
        members=len(state.sub(Members).active_ids(org.id)),
        payroll_cents=monthly_payroll_cents(state, org.id),
        plazas_held=int(territory["plazas_held"] or 0),
        plazas_contested=int(territory["plazas_contested"] or 0),
        plaza_tax_cents=int(territory["plaza_tax_cents"] or 0),
        sites=len(supply.sites),
        output_lots=sum(x.last_output_lots for x in worked),
        lots_sold=sum(m.sold_lots for m in supply.markets if m.turn == month),
        sales_cents=sales,
        margin_cents=sales
        - sum(x.last_supply_cents + x.last_running_cents for x in worked)
        - sum(m.transit_cents for m in supply.markets if m.turn == month)
        - (shipped.cost_cents if shipped.turn == month else 0),  # PL-M3c: haul, tolls, cash
        laundered_cents=books.laundered_cents,  # PL-M4
        capacity_used_bp=books.capacity_used_bp,
        debt_cents=books.debt_cents,
        council_seats=council.seats_filled,  # PL-M6
        mean_confidence=council.mean_confidence,
        months_low=council.months_low,
        next_meeting_label=_next_meeting(state, council.meeting_month),
        standing="holder" if council.standing == "holder" else "leader",
        heat_band=heat.organisation.band,  # PL-M5a
        heat_trend=heat.organisation.month,
        press_band=heat.press.band,
        cases_open=cases.open,  # PL-M5b
        cases_warned=cases.warned,
        cases_furthest=cases.furthest,
        leader_in_custody=cases.custody,
        status="game_over"
        if status == "game_over"
        else "lawful_exit"  # PL-M19
        if status == "lawful_exit"
        else ("campaign_complete" if status == "campaign_complete" else "active"),
        critical_event_id=events_routes.critical_event_id(state),  # PL-M8
        inbox_unread=events_routes.unread(state),
    )


def _org_of(state: CoreState, plaza_id: int) -> dict[str, Any]:
    """PL-M7a: who holds a plaza on the map, by organisation, and a rival's claim."""
    rivals = state.sub(Rivals)
    out: dict[str, Any] = {}
    holder = holder_of(state, plaza_id)
    if holder == PLAYER_ORG_ID:
        out.update(org_id=PLAYER_ORG_ID, org_name=state.sub(Organisation).name, org_kind="player")
    elif holder == SPLINTER_HOLDER:
        out.update(org_kind="splinter")
    elif (r := rivals.rival(holder)) is not None:
        out.update(org_id=r.id, org_name=r.name, org_kind="rival")
    claim = rivals.claimant_of(plaza_id)
    if claim is not None and (c := rivals.rival(claim)) is not None:
        out.update(rival_claim_id=c.id, rival_claim_name=c.name)
    return out


def _map(state: CoreState) -> MapOut:
    """The map (PL-M0b; every region's plazas from PL-M14) with each plaza's holder and public
    values (PL-M3a; `plaza.sim.territory_views`)."""
    data = loader.data_for(state)
    world = data.world  # PL-M14: every region's plazas
    ids = {p.key: p.id for p in world.plazas}
    neighbours = world.neighbours()
    zones = {z.id: z.name for z in world.zones}
    abroad = {key: f"{m.name} market" for m in data.export_markets.markets for key in m.plazas}
    live = territory_view(state, data)
    by_id = {v.plaza_id: v for v in live.plazas}
    council = state.sub(Council)  # PL-M6
    penalised = penalised_plazas(state, data)
    terms = data.balance.territory
    running = state.sub(Logistics)
    bands = plaza_bands(state, data)  # PL-M5a
    plazas = []
    for p in world.plazas:
        v = by_id[p.id]
        lo, hi = v.months_to_held or (None, None)
        plazas.append(
            MapPlazaOut(
                id=p.id,
                key=p.key,
                name=p.name,
                state=p.state,
                country=p.country,
                zone=p.zone,
                zone_name=abroad.get(p.key, zones[p.zone]),
                kind=p.kind,
                lat=p.lat,
                lon=p.lon,
                neighbours=sorted(ids[n] for n in neighbours[p.key]),
                holder=v.holder,
                claim=v.claim,
                contested=v.contested,
                control_bp=v.control_bp,
                control_target_bp=v.control_target_bp,
                loyalty_bp=v.loyalty_bp,
                tax_level=v.tax_level,
                yield_cents=v.yield_cents,
                upkeep_cents=v.upkeep_cents,
                patronage_cents=v.patronage_cents,
                unit_ids=list(v.unit_ids),
                members=v.members,
                site_ids=[x.id for x in state.sub(Supply).sites_at(p.id)],
                fronts=[
                    f"{front_type(data, f.type).name} {f.id}"
                    for f in state.sub(Books).fronts
                    if f.plaza_id == p.id
                ],
                holder_id=None if (h := council.holder_at(p.id)) is None else h.person_id,
                holder_name=None if h is None else name_of(state, h.person_id),
                no_holder_penalty=p.id in penalised,
                splinter_name=None
                if (sp := council.splinter_at(p.id)) is None
                else name_of(state, sp.leader_id),
                can_claim=v.can_claim,
                months_to_held_lo=lo,
                months_to_held_hi=hi,
                heat_band=bands.get(p.id),  # PL-M5a
                **_org_of(state, p.id),  # PL-M7a
                can_attack=v.can_attack,  # PL-M7b
                region_id=region_of(data, p.id),  # PL-M14
                entered=is_live(state, region_of(data, p.id)),
            )
        )
    return MapOut(
        zones=[MapZoneOut(id=z.id, name=z.name) for z in world.zones],
        plazas=plazas,
        edges=[MapEdgeOut(a=ids[e.a], b=ids[e.b]) for e in world.edges],
        routes=[
            MapRouteOut(
                id=r.id,
                key=r.key,
                name=r.name,
                method=r.method,
                path=[ids[k] for k in r.path],
                direct=r.direct,
                open=running.route(r.id) is not None,
                heat_band=None
                if running.route(r.id) is None
                else band_of_record(state, data, "route", r.id),  # PL-M5a
            )
            for r in data.catalogue.routes
        ],
        home_plaza_id=live.home_plaza_id,
        tax_levels=list(terms.tax_levels),
        max_upkeep_cents=terms.max_upkeep_cents,
        max_patronage_cents=terms.max_patronage_cents,
    )


def _range(r: AttrRangeView) -> AttrRangeOut:
    return AttrRangeOut(key=r.key, label=r.label, group=r.group, lo=r.lo, hi=r.hi)


def _summary(v: MemberSummaryView, start: YearMonth) -> MemberSummaryOut:
    return MemberSummaryOut(
        id=v.id,
        first_name=v.first_name,
        last_name=v.last_name,
        age=v.age,
        role=v.role,
        role_label=v.role_label,
        rank=v.rank,
        rank_label=v.rank_label,
        is_leader=v.is_leader,
        rating=v.rating,
        loyalty=_range(v.loyalty),
        ambition=_range(v.ambition),
        strain=v.strain,
        burnt_out=v.burnt_out,
        start_turn=v.start_turn,
        start_date_label=format_turn(v.start_turn, start),
        pay_monthly_cents=v.pay_monthly_cents,
        morale_band=v.morale_band,
        region=v.region,
        region_label=v.region_label,
        sponsor_id=v.sponsor_id,
        sponsor_name=v.sponsor_name,
    )


def _members(slug: str) -> tuple[Members, int, YearMonth, Recruitment, GameData]:
    path = saves.open_save(get_settings().resolved_save_dir(), slug)
    state, _ = saves.read_state(path)
    return (
        state.sub(Members),
        _shown_turn(state),
        state.meta.start_ym,
        state.sub(Recruitment),
        loader.data_for(state),
    )


def _shown_turn(state: CoreState) -> int:
    """The month the player is looking at: the last one played once the campaign is over."""
    return state.turn if is_active(state) else state.turn - 1


def _llm() -> LlmSettingsOut:
    settings = get_settings()
    folder = settings.resolved_save_dir()
    chosen = llm_settings(folder)
    spend = month_spend(folder)
    return LlmSettingsOut(
        adapter=chosen.adapter,
        has_key=bool(settings.anthropic_api_key),
        monthly_budget_cents=chosen.monthly_budget_cents,
        spent_cents=spend.cents,
        calls=spend.calls,
        resets_on=reset_date(),
    )


def create_app() -> FastAPI:
    app = FastAPI(title="Plaza", version="0.1.0")
    presentation_routes.startup_check()  # PL-M9d: a broken presentation file stops the start

    @app.exception_handler(SimError)
    async def _sim_error(_request: Request, exc: SimError) -> JSONResponse:
        status = next((s for cls, s in _STATUS.items() if isinstance(exc, cls)), 400)
        content: dict[str, Any] = {"code": exc.code, "message": exc.message}
        if isinstance(exc, CriticalEventOpenError):  # PL-M8
            content["event_id"] = exc.event_id
        return JSONResponse(status_code=status, content=content)

    errors: dict[int | str, dict[str, Any]] = {
        400: {"model": ErrorBody},
        404: {"model": ErrorBody},
        409: {"model": ErrorBody},
    }

    @app.get("/api/meta", response_model=MetaOut, operation_id="getMeta")
    def get_meta() -> MetaOut:
        data = loader.game_data()
        s, members = data.scenarios, data.balance.members
        return MetaOut(
            scenarios=[
                OptionOut(id=x.id, name=x.name, description=x.description) for x in s.scenarios
            ],
            difficulties=[
                OptionOut(id=x.id, name=x.name, description=x.description) for x in s.difficulties
            ],
            backgrounds=[
                OptionOut(id=x.id, name=x.name, description=x.lean) for x in s.backgrounds
            ],
            default_scenario=s.default_scenario,
            default_difficulty=s.default_difficulty,
            leader_age_min=members.leader_age_range[0],
            leader_age_max=members.leader_age_range[1],
            leader_age_default=members.leader_default_age,
        )

    @app.get("/api/saves", response_model=list[SaveOut], operation_id="listSaves")
    def list_saves() -> list[SaveOut]:
        return [
            SaveOut(
                slug=s.slug,
                name=s.name,
                org_name=s.org_name,
                leader_name=s.leader_name,
                turn=s.turn,
                date_label=s.date_label,
                status=s.status,
            )
            for s in saves.list_saves(get_settings().resolved_save_dir())
        ]

    @app.post("/api/saves", response_model=StateOut, responses=errors, operation_id="newGame")
    def new_game(body: NewGameIn) -> StateOut:
        saves.create_save(
            get_settings().resolved_save_dir(),
            body.slug,
            org_name=body.org_name,
            leader_name=body.leader_name,
            background=body.background,
            scenario_id=body.scenario_id,
            difficulty=body.difficulty,
            ironman=body.ironman,
            data=loader.game_data(),
            seed=body.seed,
            leader_age=body.leader_age,
            lean=body.lean,
            family=body.family,
            dynasty=body.dynasty,
        )
        presentation_routes.record_new_game(  # PL-M9d: the profile's achievements and guide
            saves.open_save(get_settings().resolved_save_dir(), body.slug), body.slug, body.guide
        )
        return _state(body.slug)

    @app.get(
        "/api/saves/{slug}/state",
        response_model=StateOut,
        responses=errors,
        operation_id="getState",
    )
    def get_state(slug: str) -> StateOut:
        return _state(slug)

    @app.post(
        "/api/saves/{slug}/advance",
        response_model=StateOut,
        responses=errors,
        operation_id="advance",
    )
    def advance(slug: str) -> StateOut:
        folder = get_settings().resolved_save_dir()
        path = saves.open_save(folder, slug)
        state, _balances = saves.read_state(path)
        check_continue(state.sub(EventsState), PLAYER_ORG_ID)  # PL-M8: a critical event waits
        data = loader.data_for(state)
        saves.run_turn(path, data)
        write_month(path, data, llm_adapter(), Meter(llm_settings(folder), folder))  # PL-M8
        out = _state(slug)
        out.achievements_earned = presentation_routes.earned_now(path, slug)  # PL-M9d
        return out

    @app.get(
        "/api/saves/{slug}/map",
        response_model=MapOut,
        responses=errors,
        operation_id="getMap",
    )
    def get_map(slug: str) -> MapOut:
        """The territory map: zones, plazas and edges, each plaza's holder, control, loyalty,
        contested status, yield, spending and units (PL-M3a)."""
        path = saves.open_save(get_settings().resolved_save_dir(), slug)
        state, _ = saves.read_state(path)
        return _map(state)

    @app.get(
        "/api/saves/{slug}/explain/{kpi}",
        response_model=ExplainOut,
        responses=errors,
        operation_id="explainKpi",
    )
    def explain(slug: str, kpi: str) -> ExplainOut:
        """The breakdown of a cash KPI: every posted line on its account."""
        account = _KPI_ACCOUNTS.get(kpi)
        if account is None:
            raise UnknownKpiError(f"no breakdown for {kpi!r}")
        path = saves.open_save(get_settings().resolved_save_dir(), slug)
        state, _ = saves.read_state(path)
        lines = saves.account_lines(path, account)
        return ExplainOut(
            kpi=kpi,
            account=account,
            total_cents=sum(ln.amount_cents for ln in lines),
            lines=[
                ExplainLineOut(
                    turn=ln.turn,
                    date_label=format_turn(ln.turn, state.meta.start_ym),
                    book=ln.book,
                    memo=ln.memo,
                    amount_cents=ln.amount_cents,
                )
                for ln in lines
            ],
        )

    @app.get(
        "/api/saves/{slug}/people",
        response_model=list[MemberSummaryOut],
        responses=errors,
        operation_id="listPeople",
    )
    def list_people(slug: str) -> list[MemberSummaryOut]:
        """The organisation's members as it knows them: revealed ranges only (SC-0008)."""
        members, turn, start, rec, data = _members(slug)
        return [_summary(v, start) for v in roster_view(members, PLAYER_ORG_ID, turn, data, rec)]

    @app.get(
        "/api/saves/{slug}/people/{person_id}",
        response_model=MemberDetailOut,
        responses=errors,
        operation_id="getPerson",
    )
    def get_person(slug: str, person_id: int) -> MemberDetailOut:
        """One member as the organisation knows them: revealed ranges only (SC-0008)."""
        path = saves.open_save(get_settings().resolved_save_dir(), slug)
        state, _ = saves.read_state(path)
        members, turn, start, rec = (
            state.sub(Members),
            _shown_turn(state),
            state.meta.start_ym,
            state.sub(Recruitment),
        )
        data = loader.data_for(state)
        v = detail_view(members, PLAYER_ORG_ID, person_id, turn, data, rec)
        mine = person_heat(state, data, person_id)  # PL-M5a
        return MemberDetailOut(
            summary=_summary(v.summary, start),
            skills=[_range(r) for r in v.skills],
            personality=[_range(r) for r in v.personality],
            familiarity=[_range(r) for r in v.familiarity],  # PL-M3a
            potential=v.potential,
            interests=list(v.interests),
            work_style=v.work_style,
            revealed_tags=list(v.revealed_tags),
            heat_band=None if mine is None else mine.band,
            heat_trend=None if mine is None else mine.month,
            suspicion=_suspicion(state, person_id),  # PL-M5b
            relationships=[  # PL-M10c
                RelationshipOut(
                    role=r.role,
                    person_id=r.person_id,
                    name=r.name,
                    label=r.label,
                )
                for r in relationships_of(state, data, person_id)
            ],
        )

    app.include_router(org_routes.register(errors))  # PL-M2: Organisation
    app.include_router(territory_routes.register(errors))  # PL-M3a: Territory
    app.include_router(supply_routes.register(errors))  # PL-M3b: supply chain, sites, markets
    app.include_router(books_routes.register(errors))  # PL-M4: the two books
    app.include_router(logistics_routes.register(errors))  # PL-M3c: routes and shipments
    app.include_router(council_routes.register(errors))  # PL-M6: the council
    app.include_router(heat_routes.register(errors))  # PL-M5a: heat
    app.include_router(agency_routes.register(errors))  # PL-M5b: the agency and cases
    app.include_router(rivals_routes.register(errors))  # PL-M7a: rivals, World news, History
    app.include_router(events_routes.register(errors))  # PL-M8: Inbox, texts, storylines
    app.include_router(conflict_routes.register(errors))  # PL-M7b: wars and alliances
    app.include_router(corridors_routes.register(errors))  # PL-M14: the world's regions
    app.include_router(imports_routes.register(errors))  # PL-M7c: producers and imports
    app.include_router(quality_routes.register(errors))  # PL-M7d: cut and quality
    app.include_router(presentation_routes.register(errors))  # PL-M9d: presentation
    app.include_router(automation_routes.register(errors, advance))  # PL-M17: delegation
    app.include_router(research_routes.register(errors))  # PL-M11: research
    app.include_router(influence_routes.register(errors))  # PL-M16: reach
    app.include_router(legitimacy_routes.register(errors))  # PL-M19: the lawful group, the exit
    app.include_router(sitdowns_routes.register(errors))  # PL-M15: sit-downs
    app.include_router(leader_routes.register(errors))  # PL-M18: the leader and the family

    @app.get("/api/settings/llm", response_model=LlmSettingsOut, operation_id="getLlmSettings")
    def get_llm() -> LlmSettingsOut:
        return _llm()

    @app.put("/api/settings/llm", response_model=LlmSettingsOut, operation_id="putLlmSettings")
    def put_llm(body: LlmSettingsIn) -> LlmSettingsOut:
        folder = get_settings().resolved_save_dir()
        current = llm_settings(folder)
        save_settings(
            folder,
            current.model_copy(
                update={"adapter": body.adapter, "monthly_budget_cents": body.monthly_budget_cents}
            ),
        )
        return _llm()

    add_recruitment_routes(app, errors)

    frontend = get_settings().frontend_dir
    if frontend is not None and (frontend / "index.html").is_file():
        _serve_frontend(app, frontend)
    return app


def _serve_frontend(app: FastAPI, folder: Path) -> None:
    """The built front end on the API's own port (the launcher's single server)."""
    app.mount("/assets", StaticFiles(directory=folder / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str) -> FileResponse:
        target = (folder / path).resolve()
        if path and target.is_file() and folder.resolve() in target.parents:
            return FileResponse(target)
        return FileResponse(folder / "index.html")


app = create_app()

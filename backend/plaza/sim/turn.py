"""The monthly turn (ADR PL-0002 section 5; sim-core's phase registry, SC-0005).

Plaza's twelve phases fill sim-core's twelve slots one each, in PL-0002's order, so the slot
order is the phase order and `describe()` prints it (guarded by tests/unit/test_turn_order.py).
Every phase is a pure `TurnContext -> TurnContext`. From PL-M3b `production` and
`markets_and_sales` have bodies too, and from PL-M3c `logistics`; each later milestone gives
its phase a body and never moves it.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Final

from simcore.interfaces import AnyKpiProvider, build_snapshot
from simcore.kernel.calendar import turn_to_ym
from simcore.kernel.ledger import LedgerBalances
from simcore.kernel.rng import RngFactory
from simcore.state import CoreState
from simcore.turn import Phase, PhaseRegistry, TurnContext, TurnResult
from simcore.turn import advance_turn as run_phases

from plaza.sim.abroad import agency_abroad_month
from plaza.sim.agency import agency_month
from plaza.sim.automation.run import delegates_phase
from plaza.sim.books import chart, check_declared
from plaza.sim.books_month import books_month, dirty_cash_of, dirty_costs_of
from plaza.sim.cases import cases_month, open_cases
from plaza.sim.conflict import conflict_month
from plaza.sim.corridor_politics import alliance_offers_month
from plaza.sim.corridors import flow_month, live_data
from plaza.sim.council import CouncilKpis, council_month
from plaza.sim.data_models import GameData
from plaza.sim.decisions import Decisions
from plaza.sim.errors import GameOverError
from plaza.sim.events_month import answers_phase, events_phase
from plaza.sim.fronts import BooksKpis
from plaza.sim.heat import BAND_HEAT, HeatKpis, heat_informant_drift, heat_month, mark_sitdowns
from plaza.sim.imports import imports_month
from plaza.sim.influence import influence_costs_phase, influence_phase
from plaza.sim.informants import informants_month
from plaza.sim.interfaces import CashKpis, CoordinationKpi, MembersKpi, PayrollKpi
from plaza.sim.inventory import inventory_phase
from plaza.sim.leader.month import leader_month
from plaza.sim.legitimacy.month import legitimacy_phase
from plaza.sim.logistics import CashAwayKpi, LogisticsKpis, logistics_month
from plaza.sim.org_month import people_and_org_month
from plaza.sim.quality import MarketQualityKpis, harm_levels_phase, market_quality_phase
from plaza.sim.research.month import research_phase
from plaza.sim.rivals import close_rivals_month, rivals_month
from plaza.sim.sitdowns.engine import sitdowns_month
from plaza.sim.state import CAMPAIGN_COMPLETE, PLAYER_ORG_ID, SaveInfo, is_active, last_turn
from plaza.sim.structure import org_view
from plaza.sim.supply import ProductionKpis, production_month, sales_month
from plaza.sim.territory import TerritoryKpis, territory_month
from plaza.sim.world import world_month

# The month-end KPI providers; `CashKpis` reads the closing balances (sim-core 0.4).
KPI_PROVIDERS: Final[tuple[AnyKpiProvider, ...]] = (
    CashKpis(),
    MembersKpi(),
    PayrollKpi(),
    TerritoryKpis(),  # PL-M3a
    BooksKpis(),  # PL-M4
    LogisticsKpis(),  # PL-M3c
    CashAwayKpi(),  # PL-M3c
    CouncilKpis(),  # PL-M6
)


def world_and_policy_shocks(ctx: TurnContext) -> TurnContext:
    """1. Dated policy and enforcement shocks to 2025, generated after (PL-M13;
    `plaza.sim.world`): the month's report lines for each entry falling in it, and in January
    2026 the notice that the generated years are not predictions. No state changes here; the
    agency answers entries in phase 2, and generated legalisation steps reach demand in the
    markets phase."""
    data = ctx.data
    assert isinstance(data, GameData)
    start = ctx.state.meta.start_ym
    ym = turn_to_ym(ctx.state.turn, start)
    return ctx.log(*world_month(ctx.rng, data, start, ctx.state.turn, ym))


def agency(ctx: TurnContext) -> TurnContext:
    """2. The agency (PL-M5b; `plaza.sim.agency`, `plaza.sim.cases`): dated shocks and
    pressure; every open case's month (stream `case`) and its outcomes, as effects; in
    December the budget, research and the target table (stream `agency`), whose choices open
    cases."""
    data = ctx.data
    assert isinstance(data, GameData)
    if not data.balance.agency.enabled:
        return ctx
    out = agency_month(ctx.state, ctx.rng, data)
    cm = cases_month(out.state, ctx.rng, data, ctx.balances)
    state = open_cases(cm.state, ctx.rng, data, out.opened)
    state, abroad = agency_abroad_month(state, ctx.rng, data)  # PL-M14b: Europe's agency
    return ctx.with_state(state).post(*cm.entries).log(*out.log, *cm.log, *abroad)


def rivals(ctx: TurnContext) -> TurnContext:
    """3. Rival organisations (PL-M7a; `plaza.sim.rivals`). A save made before PL-M7a gains
    its five rivals first, with New game's keyed draws (stream `org_gen`). Each rival's
    holdings run through sim-core's `run_areas` (stream `rival_org`, keyed by area), then its
    month at lower fidelity (stream `rival_org`): output offered to the market, costs, morale,
    pools, heat, its council and laundering across `launder.rival`; in December its decisions."""
    data = ctx.data
    assert isinstance(data, GameData)
    out = rivals_month(ctx.state, ctx.rng, data, ctx.balances)
    return ctx.with_state(out.state).post(*out.entries).log(*out.log)


def conflict(ctx: TurnContext) -> TurnContext:
    """3b. Wars (PL-M7b; `plaza.sim.conflict`): each active war's month, after the rivals'
    (stream `war`, keyed by war): each contested plaza's shift, losses, costs, heat and press,
    and the ends (taken, collapse, agency pressure, exhaustion, truce)."""
    data = ctx.data
    assert isinstance(data, GameData)
    out = conflict_month(ctx.state, ctx.rng, data, ctx.balances)
    return ctx.with_state(out.state).post(*out.entries).log(*out.log)


def production(ctx: TurnContext) -> TurnContext:
    """4. Sites buy supply from their suppliers (stream `supplier`) and produce lots at a
    quality (stream `production`), into each product's inventory; supply and running costs
    post to the dirty book (PL-M3b; `plaza.sim.supply`)."""
    data = ctx.data
    assert isinstance(data, GameData)
    out = production_month(
        ctx.state, ctx.rng, data, org_view(ctx.state), dirty_cash_of(ctx.balances)
    )
    return ctx.with_state(out.state).post(*out.entries).log(*out.log)


def imports(ctx: TurnContext) -> TurnContext:
    """4b. Imports (PL-M7c; `plaza.sim.imports`): tolls for this month's purchases; imports
    due arrive at their port or crossing (or resolve) and their price is owed; producers are
    paid or not; each producer draws next month's offer (stream `producer`)."""
    data = ctx.data
    assert isinstance(data, GameData)
    out = imports_month(ctx.state, ctx.rng, data, ctx.balances)
    return ctx.with_state(out.state).post(*out.entries).log(*out.log)


def logistics(ctx: TurnContext) -> TurnContext:
    """5. Cargo leaves the home stock on the open routes and cash runs home from the market;
    flow loses its flat share and named shipments draw their outcome (stream `shipment`);
    consignments due arrive or resolve; haul, tolls, cash runs and losses post to the dirty
    book (PL-M3c; `plaza.sim.logistics`)."""
    data = ctx.data
    assert isinstance(data, GameData)
    out = logistics_month(
        ctx.state, ctx.rng, data, org_view(ctx.state), ctx.balances, dirty_cash_of(ctx.balances)
    )
    return ctx.with_state(out.state).post(*out.entries).log(*out.log)


def markets_and_sales(ctx: TurnContext) -> TurnContext:
    """6. Each market's demand (stream `market`); the lots that have reached the market sell
    up to demand and the sell cap at the market price, and sales post to the dirty cash away
    from home (PL-M3b, PL-M3c; `plaza.sim.supply`). Plaza tax posts in the territory phase
    (PL-M3a). From PL-M7a demand is shared with rivals' lots and each rival's month posts as
    one summary entry (`plaza.sim.rivals_market`, `plaza.sim.rivals`)."""
    data = ctx.data
    assert isinstance(data, GameData)
    out = sales_month(ctx.state, ctx.rng, data)
    state, closed = close_rivals_month(out.state, data)  # PL-M7a: each rival's summary entry
    return ctx.with_state(state).post(*out.entries, *closed).log(*out.log)


def laundering(ctx: TurnContext) -> TurnContext:
    """7. The books' month (PL-M4; `plaza.sim.books_month`): financiers' instalments are paid
    or missed; each front earns its lawful revenue and launders up to its ceiling across its
    type's bridge (stream `laundering`), with exposure and audits; then dirty cash held in
    quantity may be stolen (stream `theft`)."""
    data = ctx.data
    assert isinstance(data, GameData)
    out = books_month(
        ctx.state,
        ctx.rng,
        data,
        ctx.chart,
        dirty_cash_of(ctx.balances),
        dirty_costs_of(ctx.balances, data),
    )
    return ctx.with_state(out.state).post(*out.entries).log(*out.log)


def heat(ctx: TurnContext) -> TurnContext:
    """8. Heat (PL-M5a; `plaza.sim.heat`): every record decays, then rises from the month's
    sites, routes, crews, plazas, spending, sit-downs and press, as effects; named seizures
    cost control and loyalty on their path; the organisation's figure is kept. No draw."""
    data = ctx.data
    assert isinstance(data, GameData)
    out = heat_month(ctx.state, data, org_view(ctx.state), ctx.balances)
    return ctx.with_state(out.state).post(*out.entries).log(*out.log)


def people(ctx: TurnContext) -> TurnContext:
    """9. Seat holders act under authority (PL-M2); recruitment, pay, growth with learning
    (each supervisor's M_growth), strain (with coordination overhead) and the reveal, morale
    and desertion (PL-M1a, PL-M1b, PL-M2; `plaza.sim.org_month`); from PL-M4 pay owed is paid
    first and payroll is limited by dirty cash; from PL-M5a heat drifts informant risk; from
    PL-M5b the agency approaches members and the head of security reads suspicions."""
    data = ctx.data
    assert isinstance(data, GameData)
    out = people_and_org_month(ctx.state, ctx.rng, data, dirty_cash_of(ctx.balances))
    state = heat_informant_drift(out.state, data)  # PL-M5a: after the pay drift
    informed = informants_month(state, ctx.rng, data)  # PL-M5b: approaches, intel, suspicion
    return ctx.with_state(informed.state).post(*out.entries).log(*out.log, *informed.log)


def territory(ctx: TurnContext) -> TurnContext:
    """9b. Territory (PL-M3a; Reece's decision 5, PL-0002 amended): claims no unit works
    lapse; each held or claimed plaza's control and loyalty drift (stream `plaza`); claims
    are won and plazas contested or secured; plaza tax, upkeep and patronage post to the dirty
    book. After `people`, so the month's hires, desertions and moves count."""
    data = ctx.data
    assert isinstance(data, GameData)
    out = territory_month(
        ctx.state, ctx.rng, data, org_view(ctx.state), dirty_cash_of(ctx.balances)
    )
    return ctx.with_state(out.state).post(*out.entries).log(*out.log)


def council(ctx: TurnContext) -> TurnContext:
    """10. The council (PL-M6; `plaza.sim.council`): holders who lost their plaza leave it;
    each holder keeps their share of the plaza tax and pays tribute; confidence steps toward
    its target; a challenge rises or is tallied (stream `council_vote`, and the `council`
    alias for a split); the agenda opens in November and is voted in December."""
    data = ctx.data
    assert isinstance(data, GameData)
    out = council_month(ctx.state, ctx.rng, data, BAND_HEAT)  # PL-M5a: heat's term by band
    state = mark_sitdowns(out.state)  # PL-M5a
    return ctx.with_state(state).post(*out.entries).log(*out.log)


def leader(ctx: TurnContext) -> TurnContext:
    """10b. The leader's life (PL-M18; `plaza.sim.leader.month`): lifestyle and protection paid
    from the leader's account, the persona, the family's month (setting none: nothing), stress
    and burnout, the warning, next month's energy; then death of age (each January, stream
    `leader_life`) or at very high personal heat after a warning, with the council's
    succession."""
    data = ctx.data
    assert isinstance(data, GameData)
    out = leader_month(ctx.state, ctx.rng, data, ctx.balances)
    return ctx.with_state(out.state).post(*out.entries).log(*out.log)


def legitimacy(ctx: TurnContext) -> TurnContext:
    """10c. The lawful group (PL-M19; `plaza.sim.legitimacy.month`): each business's clean
    clock, the trace (stream `asset_trace`), the exit's review and its end. With no group only
    December's marks are kept and nothing is drawn."""
    data = ctx.data
    assert isinstance(data, GameData)
    return legitimacy_phase(ctx, ctx.rng, data)


def events(ctx: TurnContext) -> TurnContext:
    """11. The event director (PL-M8; `plaza.sim.events_month`): due storyline endings, next
    month's events from Plaza's triggers (stream `events`), each with its template's words."""
    return events_phase(ctx)


def research(ctx: TurnContext) -> TurnContext:
    """4a. Research (PL-M11; `plaza.sim.research.month`): researchers who left leave their
    projects; the player's projects pay and progress, gated on dirty cash; rivals' projects do
    the same, and in December a rival with nothing running picks one (stream
    `rival_research`). A node completed this month is known from the next. Nothing running and
    nothing to choose: nothing happens, nothing is drawn."""
    return research_phase(ctx)


def corridors(ctx: TurnContext) -> TurnContext:
    """4b. The regions the player has not entered (PL-M14; `plaza.sim.corridors`): one flow
    record each, one fixed number of draws a month (stream `corridor`)."""
    data = ctx.data
    assert isinstance(data, GameData)
    state = flow_month(ctx.state, ctx.rng, data)
    state, logs = alliance_offers_month(state, ctx.rng, data)
    return ctx.with_state(state).log(*logs)


def delegates(ctx: TurnContext) -> TurnContext:
    """1a. The area owners' month (PL-M17; `plaza.sim.automation.run`): proposals expire,
    owners who can no longer own an area hand it back, each owned area's quality is drawn
    (stream `automation`), each owner makes their moves under their limit and answers routine
    events. Nothing automated and nothing waiting: nothing happens, nothing is drawn."""
    return delegates_phase(ctx)


def sitdowns(ctx: TurnContext) -> TurnContext:
    """1e. Sit-downs (PL-M15; `plaza.sim.sitdowns`): one left open ends on what stands, terms
    that have run out are dropped. Nothing is drawn; with nothing held, nothing happens."""
    data = ctx.data
    assert isinstance(data, GameData)
    state, logs = sitdowns_month(ctx.state, data)
    return ctx.with_state(state).log(*logs)


def answers(ctx: TurnContext) -> TurnContext:
    """1b. Last month's open events resolve to their first choice (PL-M8)."""
    return answers_phase(ctx)


def snapshot(ctx: TurnContext) -> TurnContext:
    """12. The month-end snapshot from the KPI providers, on the closing balances."""
    data = ctx.data
    assert isinstance(data, GameData)
    providers = (*KPI_PROVIDERS, CoordinationKpi(data), ProductionKpis(data), HeatKpis(data))
    providers = (*providers, MarketQualityKpis(data))  # PL-M7d
    snap = build_snapshot(ctx.state, providers, (PLAYER_ORG_ID,), balances=ctx.balances)
    return replace(ctx, snapshot=snap)


# (slot, phase): sim-core's slots in their order, one Plaza phase each (PL-0002 section 5).
PHASES: Final[tuple[tuple[str, str, Phase], ...]] = (
    ("decisions", "world_and_policy_shocks", world_and_policy_shocks),
    ("actors", "agency", agency),
    ("progress", "rivals", rivals),
    ("operations", "production", production),
    ("revenue", "logistics", logistics),
    ("costs", "markets_and_sales", markets_and_sales),
    ("financing", "laundering", laundering),
    ("people", "heat", heat),
    ("world", "people", people),
    ("checks", "council", council),
    ("report", "events", events),
    ("requests", "snapshot", snapshot),
)


# Phases added after PL-0002's twelve, each placed by its neighbours (SC-0005):
# (slot, phase, function, after).
EXTRA_PHASES: Final[tuple[tuple[str, str, Phase, tuple[str, ...]], ...]] = (
    ("world", "territory", territory, ("people",)),  # PL-M3a (Reece's decision 5)
    ("decisions", "answers", answers, ("delegates",)),  # PL-M8; from PL-M17 after the owners
    ("decisions", "delegates", delegates, ("world_and_policy_shocks",)),  # PL-M17
    ("progress", "conflict", conflict, ("rivals",)),  # PL-M7b
    ("progress", "imports", imports, ("conflict",)),  # PL-M7c: bills before inputs
    ("progress", "research", research, ("imports",)),  # PL-M11: before production
    ("progress", "corridors", corridors, ("research",)),  # PL-M14: the unentered regions
    ("costs", "market_quality", market_quality_phase, ("markets_and_sales",)),  # PL-M7d
    ("decisions", "harm_levels", harm_levels_phase, ("answers",)),  # PL-M7d
    ("report", "inventory", inventory_phase, ("events",)),  # PL-M10c: product at mean cost
    ("decisions", "influence", influence_phase, ("harm_levels",)),  # PL-M16: resets, draws, relief
    ("world", "influence_costs", influence_costs_phase, ("territory",)),  # PL-M16: cost, build
    ("checks", "leader", leader, ("council",)),  # PL-M18: the leader's life, family, death
    ("checks", "legitimacy", legitimacy, ("leader",)),  # PL-M19: after a death or removal
    ("decisions", "sitdowns", sitdowns, ("influence",)),  # PL-M15: before anything reads a term
)


def phase_registry() -> PhaseRegistry:
    reg = PhaseRegistry()
    for slot, name, fn in PHASES:
        reg.register(slot, name, fn)
    for slot, name, fn, after in EXTRA_PHASES:
        reg.register(slot, name, fn, after=after)
    reg.freeze()
    return reg


REGISTRY: Final = phase_registry()


def advance_turn(
    state: CoreState,
    decisions: Decisions,
    rng: RngFactory,
    data: GameData,
    balances: LedgerBalances,
) -> TurnResult:
    """Play one month. Pure: the same state, decisions, seed, data and balances always give
    the same result. After the campaign's last month the save is complete; a further turn
    raises GameOverError."""
    if not is_active(state):
        raise GameOverError(f"the campaign ended on turn {state.sub(SaveInfo).ended_turn}")
    played = state.turn
    data = live_data(state, data)  # PL-M14: the regions entered (v1's map with none)
    result = run_phases(
        REGISTRY,
        state,
        decisions,
        rng,
        balance=data.balance,
        data=data,
        chart=chart(data),
        balances=balances,
    )
    check_declared(result.ledger_entries, data.accounts)
    info = result.new_state.sub(SaveInfo)
    if not is_active(result.new_state) and info.ended_turn is None:  # PL-M5b: no successor
        return replace(
            result, new_state=result.new_state.with_sub(replace(info, ended_turn=played))
        )
    if played < last_turn(state):
        return result
    info = result.new_state.sub(SaveInfo)
    done = result.new_state.with_meta(status=CAMPAIGN_COMPLETE)
    return replace(result, new_state=done.with_sub(replace(info, ended_turn=played)))

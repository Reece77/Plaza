"""PL-M9c: what a calibration game records, month by month.

`play` runs one player for a number of years and returns a `GameReading`. The reading is a
measurement, not a player's decision, so it may read hidden values (organisation heat in
points, informants), as the earlier milestones' reference tables did; no player reads them.
"""

from __future__ import annotations

import statistics
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from itertools import pairwise
from typing import Final

from simcore.events.models import EventsState
from simcore.kernel.calendar import turn_to_ym
from simcore.kernel.errors import SimError
from simcore.kernel.ledger import account_balance
from simcore.state import CoreState

from plaza.balance.game import Game
from plaza.balance.substitution import RaceLog
from plaza.sim.abroad_state import Abroad
from plaza.sim.agency_state import AgencyState, Enforcement
from plaza.sim.agency_views import agency_bands
from plaza.sim.automation.state import Automation
from plaza.sim.books import cash, totals_by_type
from plaza.sim.books_state import Books
from plaza.sim.conflict_state import Conflict
from plaza.sim.corridors import region_of
from plaza.sim.corridors_data import BASE_REGION
from plaza.sim.corridors_state import Corridors
from plaza.sim.council_state import Council
from plaza.sim.data_models import GameData
from plaza.sim.events_catalog import CRISES, ENGINE_QUEUED
from plaza.sim.events_state import EventNotes
from plaza.sim.events_story import PROGRESS
from plaza.sim.events_world import SHIPMENT_LOST
from plaza.sim.family.heirs import heir_ids
from plaza.sim.family.state import Family
from plaza.sim.fronts import LEADER_ACCOUNT
from plaza.sim.heat_state import Heat
from plaza.sim.imports_state import Imports
from plaza.sim.leader.state import Leader
from plaza.sim.legitimacy.state import Legitimacy
from plaza.sim.logistics_state import Logistics
from plaza.sim.members import Members
from plaza.sim.research.projects import RESEARCH_ACCOUNT
from plaza.sim.research.state import Research
from plaza.sim.rivals_state import Rivals
from plaza.sim.state import LAWFUL_EXIT, PLAYER_ORG_ID, last_turn
from plaza.sim.streams import rng_factory
from plaza.sim.structure import player_person
from plaza.sim.supply_state import Supply
from plaza.sim.territory_state import Territory
from plaza.sim.world import calendar

MONTHS_PER_YEAR: Final = 12  # tunable-exempt: the calendar
BP: Final = 10_000  # tunable-exempt: basis points in one
RAISED_POINTS: Final = 20  # tunable-exempt: heat points where "raised" begins (PL-M5a's bands)
LEADER_LEVELS: Final = ("lieutenant", "council", "leader")  # tunable-exempt: leader-level ranks
SITDOWN_ENDS: Final = ("agreed", "closed", "walked")  # log templates
INSOLVENT_RUN: Final = 3  # tunable-exempt: the solvency target's run of months (brief Q6)
RACE_FROM: Final = 120  # tunable-exempt: January 2016, a year before any control acts (PL-M12)
LOOKBACK: Final = 3  # tunable-exempt: months before a run read for its cause (decisions)


def year_of(turn: int) -> int:
    """1 = 2006."""
    return turn // MONTHS_PER_YEAR + 1


@dataclass
class GameReading:
    player: str
    seed: int
    years: int
    months: int = 0  # months played
    status: str = "active"
    game_over: str = ""
    first_case: int | None = None
    first_investigation: int | None = None
    first_raid: int | None = None
    first_leader_level_arrest: int | None = None
    first_custody: int | None = None
    captured: int | None = None  # year the leader was lost to a conviction
    deposed: int | None = None  # year the player was first deposed by the council
    cases: int = 0
    furthest_case: int = -1
    first_plaza_lost: int | None = None
    insolvent: list[int] = field(default_factory=list)  # turns that ended insolvent
    insolvent_causes: Counter[str] = field(default_factory=Counter)
    losses: list[tuple[int, str]] = field(default_factory=list)  # (turn, kind): shocks
    members: list[int] = field(default_factory=list)  # each December
    revenue: list[int] = field(default_factory=list)  # each year, cents
    revenue_by_product: list[dict[str, int]] = field(default_factory=list)
    dirty: list[int] = field(default_factory=list)  # each December, cents at home
    clean: list[int] = field(default_factory=list)  # each December, clean cash + leader
    heat: list[int] = field(default_factory=list)  # organisation heat each December, points
    plazas: list[int] = field(default_factory=list)  # held each December
    named: Counter[int] = field(default_factory=Counter)  # named shipments by stage
    stage_months: Counter[int] = field(default_factory=Counter)
    events: int = 0
    criticals: int = 0
    over_cap: int = 0  # months whose drawn events passed `max_slots` (PL-M8's caps)
    gap_breaches: int = 0  # crises closer than `critical_gap_turns`
    storyline_breaches: int = 0  # months with more than `max_storylines` running
    year_end_reports: int = 0
    wars: int = 0
    war_months: int = 0
    first_war: tuple[int, int, str] | None = None  # (opened turn, months, end reason or "")
    truce_proposals: int = 0  # by the player's own rule (PL-M7b's warlord)
    stopped: bool = False  # the game raised (a refused month)
    unbalanced: int = 0  # months that ended with a book out of balance (must be 0)
    granted: list[tuple[int, str]] = field(default_factory=list)  # (turn, want): growth spent
    # PL-M10's readings
    case_log: list[tuple[str, int, int]] = field(default_factory=list)  # (kind, year, stage)
    first_audit: int | None = None  # year a front was first audited
    first_informant: int | None = None  # year a member first turned informant (hidden; scored)
    critical_turns: list[int] = field(default_factory=list)  # each shown critical event
    line_revenue: Counter[str] = field(default_factory=Counter)  # cents by product
    line_cost: Counter[str] = field(default_factory=Counter)  # supply, running, transit, buying
    line_lots: Counter[str] = field(default_factory=Counter)  # lots sold by product
    utility_heat: int = 0  # December rows at or over the open line: heat terms' utility
    utility_priority: int = 0  # and the product-level term's
    first_year: dict[str, int] = field(default_factory=dict)  # dirty-book lines, cents, year 1
    # PL-M17's readings (delegation): each month's load on the player, and heat by months
    proposals: list[int] = field(default_factory=list)  # one-off proposals made each month
    shown_events: list[int] = field(default_factory=list)  # events left to the player
    inbox_lines: list[int] = field(default_factory=list)  # inbox lines outside the digest
    own_actions: list[int] = field(default_factory=list)  # the player's own actions
    raised_months: int = 0  # months that ended with the organisation's heat raised or worse
    # PL-M13's 30-year readings (T-M13-1, T-M13-4, T-M13-5)
    agency_bands: list[tuple[str, str]] = field(default_factory=list)  # (budget, pressure) each
    # December, as the Agency screen shows them; empty with the agency switched off
    events_by_year: list[int] = field(default_factory=list)  # shown events, year 1 first
    criticals_by_year: list[int] = field(default_factory=list)
    world_kinds: dict[str, int] = field(default_factory=dict)  # generated entries by kind (and
    # a debate's outcome) over the game's seeded calendar, 2026-2035
    # PL-M18's readings (the leader's life): burnouts, warnings, a death and its succession,
    # and the partner's relationship while there is one
    burnouts: list[int] = field(default_factory=list)  # year of each burnout
    warnings: int = 0  # warnings at very high personal heat
    died: int | None = None  # year the (first) leader died
    heir_successions: int = 0  # successions an heir won with the late leader's estate (a death)
    heirs_chosen: int = 0  # PL-M20b: every succession an heir won, after a capture or a death
    partner_left: int | None = None  # year a partner first left
    relationship_low: list[float] = field(default_factory=list)  # each year's lowest bond
    # PL-M11's readings (research)
    research_spent: int = 0  # cents the player paid to research, to the game's end
    rival_nodes: list[float] = field(default_factory=list)  # each December: median nodes a
    # live rival knows (0 with none alive)
    rival_nodes_mean: list[float] = field(default_factory=list)  # and the mean
    rival_researched: list[tuple[int, int]] = field(default_factory=list)  # and (live rivals
    # knowing a node, live rivals)
    interdiction: list[int] = field(default_factory=list)  # the agency's interdiction level
    # each December (T-M11-2: Concealment I is rated against level 2)
    # PL-M12's readings (`substitution.RaceLog`): the races opened, each one's first through
    # and shares, and the player's lots around each control
    races_opened: list[str] = field(default_factory=list)
    races: list[dict[str, object]] = field(default_factory=list)
    controls: list[dict[str, object]] = field(default_factory=list)

    # PL-M14b's readings (corridors and markets)
    regions_entered: dict[int, int] = field(default_factory=dict)  # region id: year entered
    markets_opened: dict[int, int] = field(default_factory=dict)  # market id: year opened
    revenue_by_market: Counter[int] = field(default_factory=Counter)  # cents, the whole game
    cash_abroad: int = 0  # cents held in the export markets at the game's end
    price_walk: list[tuple[int, str, int]] = field(default_factory=list)  # (market id, product,
    # price) at the game's end, in bp of what the still price (hidden; scored only)

    # PL-M20's readings (T-M20-3, T-M20-5, T-M20-6)
    campaign_turn: int | None = None  # when a campaign player's crew first set out
    held_abroad: tuple[int, bool] | None = None  # (turn, taken in a war) of the first plaza
    # held outside the northern corridor
    sitdowns: dict[str, int] = field(default_factory=dict)  # "supplier.agreed" and so on
    exit_year: int | None = None  # year of a lawful exit
    exit_failures: list[str] = field(default_factory=list)  # conditions failed reviews broke on

    @property
    def survived(self) -> bool:
        return self.months >= self.years * MONTHS_PER_YEAR and self.captured is None

    def lost_by(self, year: int) -> bool:
        """The leader convicted or the player deposed by December of `year` (spec §18)."""
        return any(y is not None and y <= year for y in (self.captured, self.deposed))

    def margin_a_lot(self, product: str) -> int | None:
        """A line's margin a lot over the game: its revenue less supply, running cost, haul and
        tolls (and, for an import, what its lots cost), over the lots sold."""
        lots = self.line_lots[product]
        if not lots:
            return None
        return (self.line_revenue[product] - self.line_cost[product]) // lots

    @property
    def longest_insolvent_run(self) -> int:
        best = run = 0
        last = None
        for t in self.insolvent:
            run = run + 1 if last is not None and t == last + 1 else 1
            best, last = max(best, run), t
        return best

    def failures(self) -> list[tuple[int, int, str]]:
        """Each run of at least `INSOLVENT_RUN` insolvent months, with its cause (PL-M9c
        decisions, from Reece's answer of 2026-12-12): `shock` when a loss the planner could not
        see (a raid, a seizure, theft, an audit, a lost shipment, a taken plaza) fell in the
        `LOOKBACK` months before it or its first month; else `growth` when the planner granted
        growth in the `LOOKBACK` months before it (the planner's own failure); else
        `running loss` (the operation it already had lost money: a known miss owned by
        PL-M10)."""
        out = []
        for start, length in self.insolvent_runs():
            if length < INSOLVENT_RUN:
                continue
            window = range(start - LOOKBACK, start + 1)
            if any(t in window for t, _kind in self.losses):
                cause = "shock"
            elif any(start - LOOKBACK <= t < start for t, _key in self.granted):
                cause = "growth"
            else:
                cause = "running loss"
            out.append((start, length, cause))
        return out

    def insolvent_runs(self) -> list[tuple[int, int]]:
        """(first turn, length) of each run of insolvent months."""
        out: list[tuple[int, int]] = []
        for t in self.insolvent:
            if out and out[-1][0] + out[-1][1] == t:
                out[-1] = (out[-1][0], out[-1][1] + 1)
            else:
                out.append((t, 1))
        return out


NOT_DRAWN: Final = frozenset(ENGINE_QUEUED) | frozenset(PROGRESS.values())  # PL-M8's caps

SHOCKS: Final = {
    "site_raided": "raid",
    "cash_stolen": "theft",
    "front_audited": "audit",
    "cash_seized": "seizure",
    "clean_cash_seized": "seizure",
    "front_seized": "seizure",
    "product_seized": "seizure",
}  # tunable-exempt: log templates read as losses the planner could not see coming


def _in_office(state: CoreState) -> bool:
    """PL-M18 (T-M18-3): the leader's burnout began in their own term. A successor who was
    already burnt out as a member is shown as burnt out, but did not burn out leading."""
    pid = player_person(state)
    person = state.sub(Members).person(pid)
    life = state.sub(Leader).life(pid)
    if person is None or person.burnout_since is None or life is None:
        return False
    return person.burnout_since >= life.since_turn


def play(
    make: Callable[[GameData, int], Game], data: GameData, seed: int, years: int, label: str = ""
) -> GameReading:
    game = make(data, seed)
    r = GameReading(label or type(game).__name__, seed, years)
    year_rev: Counter[str] = Counter()
    held_before = set(game.state.sub(Territory).held_ids())
    caps = data.balance.events
    bought: set[int] = set()  # import consignments whose toll is counted
    billed: set[int] = set()  # and whose producer's bill is
    product_of: dict[int, str] = {}
    race = RaceLog(data)  # PL-M12
    for _ in range(years * MONTHS_PER_YEAR):
        if game.state.meta.status != "active":
            break
        leader, heirs = player_person(game.state), heir_ids(game.state)
        try:
            game.month()
        except SimError:
            r.stopped = True
            break
        state = game.state
        r.unbalanced += any(
            sum(totals_by_type(game.balances, PLAYER_ORG_ID, data.accounts, book).values())
            for book in ("dirty", "clean")
        )
        running = sum(1 for s in state.sub(EventsState).storylines if s.status == "active")
        r.storyline_breaches += running > caps.max_storylines
        turn = state.turn - 1
        year = year_of(turn)
        r.months += 1
        led_by = player_person(state)
        r.heirs_chosen += led_by != leader and led_by in heirs
        if turn >= RACE_FROM:
            race.watch(state)
        # enforcement (PL-M5b's reading)
        enf = state.sub(Enforcement)
        mine = [c for c in enf.cases if c.kind != "rival"]
        if mine and r.first_case is None:
            r.first_case = year
        if r.first_investigation is None and any(c.case.stage_index >= 1 for c in mine):
            r.first_investigation = year
        if r.first_informant is None and enf.informants:  # PL-M10 sub-task 4's reading
            r.first_informant = year
        month_lines = {i.template for i in game.log[-300:] if i.turn == turn}
        died = "leader_died" in month_lines  # PL-M18: a death's succession is not a capture
        for item in game.log[-300:]:
            if item.turn != turn:
                continue
            params = dict(item.params)
            how = (item.template or "").removeprefix("sitdown_")
            if how != item.template and how in SITDOWN_ENDS:
                key = f"{params['about']}.{how}"
                r.sitdowns[key] = r.sitdowns.get(key, 0) + 1
            if item.template == "leader_burnout" and _in_office(state):
                r.burnouts.append(year)
            if item.template == "leader_warned":
                r.warnings += 1
            if item.template == "leader_died":
                r.died = r.died or year
            if item.template == "estate_to_heir":
                r.heir_successions += 1
            if item.template == "family_partner_left":
                r.partner_left = r.partner_left or year
            if item.template == "site_raided" and params.get("equipment") == 1:
                r.first_raid = r.first_raid or year
            if item.template == "leader_custody" and r.first_custody is None:
                r.first_custody = year
                r.first_leader_level_arrest = r.first_leader_level_arrest or year
            if (
                item.template in ("successor_chosen", "no_successor")
                and r.captured is None
                and not died
            ):
                r.captured = year
            if item.template in SHOCKS:
                r.losses.append((turn, SHOCKS[item.template]))
            if item.template == "front_audited":
                r.first_audit = r.first_audit or year
            if item.template == "shipment_result" and params.get("outcome") in SHIPMENT_LOST:
                r.losses.append((turn, "shipment"))
        members = state.sub(Members)
        for e in members.employments:
            if e.entity_id == PLAYER_ORG_ID and e.end_reason == "arrested" and e.end_turn == turn:
                p = members.person(e.person_id)
                if p is not None and p.level in LEADER_LEVELS:
                    r.first_leader_level_arrest = r.first_leader_level_arrest or year
        # council
        council = state.sub(Council)
        if council.standing == "holder" and r.deposed is None:
            r.deposed = year
        r.game_over = council.game_over or r.game_over
        # territory and wars
        held_now = set(state.sub(Territory).held_ids())
        lost = held_before - held_now
        if lost:
            for w in state.sub(Conflict).wars:
                if any(p in lost and o != PLAYER_ORG_ID for p, o in w.taken):
                    r.first_plaza_lost = r.first_plaza_lost or year
                    r.losses.append((turn, "war"))
                    break
        held_before = held_now
        if r.held_abroad is None:
            abroad = sorted(p for p in held_now if region_of(data, p) != BASE_REGION)
            if abroad:
                wars = state.sub(Conflict).wars
                forced = any((p, PLAYER_ORG_ID) in w.taken for w in wars for p in abroad)
                r.held_abroad = (turn, forced)
        # money: insolvency at the month's end
        dirty, _clean = cash(game.balances, PLAYER_ORG_ID)
        books = state.sub(Books)
        overdue = any(p.due_turn < state.turn for p in state.sub(Imports).payables)
        causes = []
        if books.pay_owed_cents > 0:
            causes.append("pay owed")
        if dirty < 0:
            causes.append("cash below zero")
        if any(u.turn == turn for u in books.unpaid):  # PL-M10c (question 3): its successor
            causes.append("cost unpaid")
        if overdue:
            causes.append("bill overdue")
        if causes:
            r.insolvent.append(turn)
            r.insolvent_causes.update(causes)
        # sales and shipments
        for m in state.sub(Supply).markets:
            if m.turn == turn:
                year_rev[m.product] += m.revenue_cents
                r.line_revenue[m.product] += m.revenue_cents
                r.revenue_by_market[m.market_id] += m.revenue_cents
                r.line_lots[m.product] += m.sold_lots
        for site in state.sub(Supply).sites:  # PL-M10: each line's costs (the books' lines)
            if site.last_turn == turn:
                r.line_cost[site.product] += site.last_supply_cents + site.last_running_cents
        lg = state.sub(Logistics).month
        for product, _lots, carried in lg.by_product:
            r.line_cost[product] += carried
        imp = state.sub(Imports)
        for lot in imp.in_transit:  # an import's toll at departure, and its bill on arrival
            if lot.id not in bought:
                bought.add(lot.id)
                product_of[lot.id] = lot.product
                r.line_cost[lot.product] += lot.toll_cents
        for bill in imp.payables:
            if bill.consignment_id not in billed and bill.consignment_id in product_of:
                billed.add(bill.consignment_id)
                r.line_cost[product_of[bill.consignment_id]] += bill.cents
        # PL-M17: the month's load on the player and its heat (zero load while nothing is
        # automated, beyond what the player's own events and lines already are)
        auto = state.sub(Automation)
        answered = {e for m in auto.months_of(turn) for e in m.events_answered}
        r.proposals.append(sum(1 for p in auto.proposals if p.turn == turn))
        r.shown_events.append(
            sum(
                1
                for e in state.sub(EventsState).events
                if e.turn == turn and e.entity_id == PLAYER_ORG_ID and e.id not in answered
            )
        )
        r.inbox_lines.append(
            sum(1 for i in game.log[-300:] if i.turn == turn and i.template and not i.in_digest)
        )
        r.own_actions.append(sum(1 for t, _seq, _a in game.actions[-200:] if t == turn))
        r.raised_months += state.sub(Heat).org_bp // 100 >= RAISED_POINTS
        r.named[lg.stage] += lg.named
        r.stage_months[lg.stage] += 1
        fam = state.sub(Family)  # PL-M18: the bond while there is a partner
        if fam.active and fam.partner() is not None:
            if len(r.relationship_low) < year:
                r.relationship_low.extend([101.0] * (year - len(r.relationship_low)))
            r.relationship_low[year - 1] = min(r.relationship_low[year - 1], fam.relationship)
        # each December
        if state.turn % MONTHS_PER_YEAR == 0:
            r.members.append(len(members.active_ids(PLAYER_ORG_ID)))
            r.revenue.append(sum(year_rev.values()))
            r.revenue_by_product.append(dict(year_rev))
            year_rev = Counter()
            r.dirty.append(dirty)
            # Clean cash plus the leader's clean wealth, as the field says (Reece, PL-M10
            # decision 9; PL-M9c read the cash alone).
            _d, clean = cash(game.balances, PLAYER_ORG_ID)
            leader = account_balance(game.balances, PLAYER_ORG_ID, LEADER_ACCOUNT)
            r.clean.append(clean + leader)
            r.heat.append(state.sub(Heat).org_bp // 100)
            r.plazas.append(len(held_now))
            if not r.first_year:  # T-M10-10: the first year's lines, each a positive amount
                r.first_year = {
                    code: abs(amount)
                    for (eid, code, _cur), amount in game.balances.items()
                    if eid == PLAYER_ORG_ID and code[:2] in ("D4", "D5")
                }
            if data.balance.agency.enabled:
                r.agency_bands.append(agency_bands(state, data))
            counts = rival_node_counts(state)  # PL-M11
            r.rival_nodes.append(statistics.median(counts) if counts else 0.0)
            r.rival_nodes_mean.append(statistics.fmean(counts) if counts else 0.0)
            r.rival_researched.append((sum(1 for c in counts if c), len(counts)))
            r.interdiction.append(state.sub(AgencyState).level("interdiction"))
            heat_u, priority_u = december_utility(state, data)
            r.utility_heat += heat_u
            r.utility_priority += priority_u
    state = game.state
    r.research_spent = account_balance(game.balances, PLAYER_ORG_ID, RESEARCH_ACCOUNT)
    ab = state.sub(Abroad)  # PL-M14b
    r.regions_entered = {rid: year_of(t) for rid, t in state.sub(Corridors).entered}
    r.markets_opened = {mid: year_of(t) for mid, t in ab.opened}
    r.cash_abroad = sum(cents for _mid, cents in ab.cash)
    r.price_walk = list(ab.prices)
    r.granted = list(getattr(game, "granted", []))
    r.status = state.meta.status
    r.campaign_turn = getattr(game, "campaign_turn", None)
    if r.status == LAWFUL_EXIT:
        r.exit_year = year_of(state.turn - 1)
    r.exit_failures = [
        c for a in state.sub(Legitimacy).attempts if a.outcome == "failed" for c in a.causes
    ]
    enf = state.sub(Enforcement)
    for c in enf.cases:
        if c.kind == "rival":
            continue
        r.case_log.append((c.kind, year_of(c.case.opened_turn), c.case.stage_index))
        if year_of(c.case.opened_turn) > years:
            continue
        r.cases += 1
        r.furthest_case = max(r.furthest_case, c.case.stage_index)
    for w in state.sub(Conflict).wars:
        if w.side_of(PLAYER_ORG_ID) is not None:
            r.wars += 1
            r.war_months += w.months
            if r.first_war is None:
                r.first_war = (w.opened_turn, w.months, "" if w.active else w.end_reason)
    r.truce_proposals = getattr(game, "proposals", 0)
    es = state.sub(EventsState)
    shown = [e for e in es.events if e.turn <= state.turn and e.status != "pending"]
    r.events = len(shown)
    r.criticals = sum(1 for e in shown if e.severity == "critical")
    r.critical_turns = sorted(e.turn for e in shown if e.severity == "critical")
    played_years = (r.months + MONTHS_PER_YEAR - 1) // MONTHS_PER_YEAR
    r.events_by_year = [0] * played_years
    r.criticals_by_year = [0] * played_years
    for ev in shown:
        y = year_of(ev.turn) - 1
        if 0 <= y < played_years:
            r.events_by_year[y] += 1
            r.criticals_by_year[y] += ev.severity == "critical"
    r.world_kinds = world_kinds(state, data)
    drawn = Counter(
        e.turn for e in shown if e.template_id not in NOT_DRAWN and e.storyline_id is None
    )
    r.over_cap = sum(1 for n in drawn.values() if n > caps.max_slots)
    crises = sorted(e.turn for e in shown if e.severity == "critical" and e.template_id in CRISES)
    r.gap_breaches = sum(1 for a, b in pairwise(crises) if b - a < caps.critical_gap_turns)
    r.races_opened, r.races, r.controls = race.announced(), race.races(), race.controls()
    r.year_end_reports = sum(1 for n in state.sub(EventNotes).texts if n.kind == "year_end_report")
    return r


def rival_node_counts(state: CoreState) -> list[int]:
    """T-M11-3: the nodes each live rival has researched (hidden; scored, never shown)."""
    research = state.sub(Research)
    return sorted(len(research.known_of(rv.id, rival=True)) for rv in state.sub(Rivals).active())


def world_kinds(state: CoreState, data: GameData) -> dict[str, int]:
    """T-M13-1: the game's generated calendar by kind, a debate split by its outcome (the
    calendar is the seed's, whatever the player does; ends of a surge are not counted)."""
    out: Counter[str] = Counter()
    rng = rng_factory(state.meta.master_seed)
    end = turn_to_ym(last_turn(state), state.meta.start_ym)  # PL-M18: the calendar runs on
    for e in calendar(rng, data, state.meta.start_ym):
        if e.ym > end:
            continue
        if e.outcome == "start":
            out[e.kind] += 1
        elif e.outcome in ("passed", "failed"):
            out[f"{e.kind} ({e.outcome})"] += 1
    return dict(sorted(out.items()))


HEAT_TERMS: Final = ("own_heat", "org_heat")  # tunable-exempt: the table's heat terms


def december_utility(state: CoreState, data: GameData) -> tuple[int, int]:
    """PL-M10 sub-task 3: over the player's rows of December's target table at or above the
    open line, the utility its heat terms carry and the utility its product-level term
    carries (a measurement: the terms are hidden values, read only here)."""
    from plaza.sim.agency import weights

    ag = state.sub(AgencyState)  # read each December, right after the table is drawn
    w = weights(data)
    line = data.balance.agency.targets.open_line_bp
    heat = priority = 0
    for row in ag.targets:
        if row.kind == "rival" or row.utility_bp < line:
            continue
        terms = dict(row.terms)
        heat += sum(w[t] * terms.get(t, 0) for t in HEAT_TERMS) // BP
        priority += w["priority"] * terms.get("priority", 0) // BP
    return heat, priority

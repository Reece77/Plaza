"""PL-M9c: what a calibration game records, month by month.

`play` runs one player for a number of years and returns a `GameReading`. The reading is a
measurement, not a player's decision, so it may read hidden values (organisation heat in
points, informants), as the earlier milestones' reference tables did; no player reads them.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from itertools import pairwise
from typing import Final

from simcore.events.models import EventsState
from simcore.kernel.errors import SimError

from plaza.balance.game import Game
from plaza.sim.agency_state import Enforcement
from plaza.sim.books import cash, totals_by_type
from plaza.sim.books_state import Books
from plaza.sim.conflict_state import Conflict
from plaza.sim.council_state import Council
from plaza.sim.data_models import GameData
from plaza.sim.events_catalog import CRISES, ENGINE_QUEUED
from plaza.sim.events_state import EventNotes
from plaza.sim.events_story import PROGRESS
from plaza.sim.events_world import SHIPMENT_LOST
from plaza.sim.heat_state import Heat
from plaza.sim.imports_state import Imports
from plaza.sim.logistics_state import Logistics
from plaza.sim.members import Members
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.supply_state import Supply
from plaza.sim.territory_state import Territory

MONTHS_PER_YEAR: Final = 12  # tunable-exempt: the calendar
LEADER_LEVELS: Final = ("lieutenant", "council", "leader")  # tunable-exempt: leader-level ranks
INSOLVENT_RUN: Final = 3  # tunable-exempt: the solvency target's run of months (brief Q6)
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

    @property
    def survived(self) -> bool:
        return self.months >= self.years * MONTHS_PER_YEAR and self.captured is None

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


def play(
    make: Callable[[GameData, int], Game], data: GameData, seed: int, years: int, label: str = ""
) -> GameReading:
    game = make(data, seed)
    r = GameReading(label or type(game).__name__, seed, years)
    year_rev: Counter[str] = Counter()
    held_before = set(game.state.sub(Territory).held_ids())
    caps = data.balance.events
    for _ in range(years * MONTHS_PER_YEAR):
        if game.state.meta.status != "active":
            break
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
        # enforcement (PL-M5b's reading)
        enf = state.sub(Enforcement)
        mine = [c for c in enf.cases if c.kind != "rival"]
        if mine and r.first_case is None:
            r.first_case = year
        if r.first_investigation is None and any(c.case.stage_index >= 1 for c in mine):
            r.first_investigation = year
        for item in game.log[-300:]:
            if item.turn != turn:
                continue
            params = dict(item.params)
            if item.template == "site_raided" and params.get("equipment") == 1:
                r.first_raid = r.first_raid or year
            if item.template == "leader_custody" and r.first_custody is None:
                r.first_custody = year
                r.first_leader_level_arrest = r.first_leader_level_arrest or year
            if item.template in ("successor_chosen", "no_successor") and r.captured is None:
                r.captured = year
            if item.template in SHOCKS:
                r.losses.append((turn, SHOCKS[item.template]))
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
        # money: insolvency at the month's end
        dirty, _clean = cash(game.balances, PLAYER_ORG_ID)
        books = state.sub(Books)
        overdue = any(p.due_turn < state.turn for p in state.sub(Imports).payables)
        causes = []
        if books.pay_owed_cents > 0:
            causes.append("pay owed")
        if dirty < 0:
            causes.append("cash below zero")
        if overdue:
            causes.append("bill overdue")
        if causes:
            r.insolvent.append(turn)
            r.insolvent_causes.update(causes)
        # sales and shipments
        for m in state.sub(Supply).markets:
            if m.turn == turn:
                year_rev[m.product] += m.revenue_cents
        lg = state.sub(Logistics).month
        r.named[lg.stage] += lg.named
        r.stage_months[lg.stage] += 1
        # each December
        if state.turn % MONTHS_PER_YEAR == 0:
            r.members.append(len(members.active_ids(PLAYER_ORG_ID)))
            r.revenue.append(sum(year_rev.values()))
            r.revenue_by_product.append(dict(year_rev))
            year_rev = Counter()
            r.dirty.append(dirty)
            _d, clean = cash(game.balances, PLAYER_ORG_ID)
            r.clean.append(clean)
            r.heat.append(state.sub(Heat).org_bp // 100)
            r.plazas.append(len(held_now))
    state = game.state
    r.granted = list(getattr(game, "granted", []))
    r.status = state.meta.status
    enf = state.sub(Enforcement)
    for c in enf.cases:
        if c.kind == "rival" or year_of(c.case.opened_turn) > years:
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
    drawn = Counter(
        e.turn for e in shown if e.template_id not in NOT_DRAWN and e.storyline_id is None
    )
    r.over_cap = sum(1 for n in drawn.values() if n > caps.max_slots)
    crises = sorted(e.turn for e in shown if e.severity == "critical" and e.template_id in CRISES)
    r.gap_breaches = sum(1 for a, b in pairwise(crises) if b - a < caps.critical_gap_turns)
    r.year_end_reports = sum(1 for n in state.sub(EventNotes).texts if n.kind == "year_end_report")
    return r

"""PL-M5c: practice saves for Reece's playtests. A tool's players, never imported by `plaza`.

Each scenario plays a reference player (PL-M3a.1's load player, PL-M3c's logistics player,
PL-M5b's aggressive player) month by month and stops at the first month that meets its
position. `SaveDriven` runs a player through a save: every action through `saves.run_action`
and every month through `saves.run_turn`, as the API does, so the result is an ordinary game.
The players' decisions are unchanged; a scenario adds only the few actions its position
needs (a cell, a head of security, holders, a lieutenant). Stop conditions read the state;
the summary printed for a save is built from views and plain counts only, never a hidden value.

`tools/practice_save.py` is the command line; `docs/playtest.md` describes the positions.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Final

from simcore.kernel.ledger import LedgerBalances
from simcore.org.models import OrgState
from simcore.state import CoreState
from simcore.turn import TurnResult

from plaza.db import saves
from plaza.sim.actions import Action, Promote
from plaza.sim.agency_state import Enforcement
from plaza.sim.agency_views import discovered_cases
from plaza.sim.books_state import Books
from plaza.sim.conflict_actions import SetWarIntensity
from plaza.sim.conflict_state import Conflict, War
from plaza.sim.council import mean_confidence, month_of, plaza_name, rank_at_least, year_of
from plaza.sim.council_actions import AppointHolder
from plaza.sim.council_state import LEADER, Council
from plaza.sim.data_models import GameData
from plaza.sim.heat_views import organisation_view
from plaza.sim.imports_actions import BuyImport
from plaza.sim.imports_state import ImportConsignment, Imports
from plaza.sim.logistics import stage
from plaza.sim.logistics_actions import OpenRouteAction
from plaza.sim.logistics_state import Logistics
from plaza.sim.members import Members
from plaza.sim.org_actions import AppointSeat, CreateUnit, MoveMember
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.structure import HEAD_OF_SECURITY, player_person, seat_score
from plaza.sim.supply_state import Supply
from plaza.sim.territory_actions import AssignUnit
from plaza.sim.territory_state import Territory
from tests.agency_reference import AggressiveGame
from tests.exit_practice import ReadyPlayer, exit_ready
from tests.imports_reference import ImportsGame
from tests.load import PureGame, month_actions
from tests.logistics_reference import ReferenceGame

ORG_NAME: Final = "Practice"  # tunable-exempt: a practice save's organisation
LEADER_NAME: Final = "The Leader"  # tunable-exempt: as the reference players' games
MONTHS_PER_YEAR: Final = 12  # tunable-exempt: the calendar
FALLBACKS: Final = 3  # tunable-exempt: seeds tried after the pinned one (Reece, question 6)
COAST_NAME: Final = "Coast crew"  # tunable-exempt: pt-coast's crew (PL-M14)
CELL_NAME: Final = "Cell 1"  # tunable-exempt: the growth player's first cell
CELL_MEMBERS: Final = 3  # tunable-exempt: root members the growth player moves into its cell
COUNCIL_BAND: Final = (30.0, 40.0)  # tunable-exempt: "near the deposition line" (question 3)
COUNCIL_HOLDERS: Final = 2  # tunable-exempt: seated holders pt-council needs
# A new holder's confidence drifts from about 54 to under 30 in about 11 months (seed 1), and
# six months under 30 depose the leader: the council player appoints in February 2012, so
# December's council meets with confidence near the line, not past it.
COUNCIL_APPOINT_TURN: Final = 73  # tunable-exempt: February 2012
WAR_OPEN_TURN: Final = 48  # tunable-exempt: pt-war's player moves from January 2010 (PL-M9a)
WAR_LEVEL: Final = "open_conflict"  # tunable-exempt: pt-war's intensity (Reece, PL-M9a)
COAST_TURN: Final = 1  # tunable-exempt: pt-coast forms its crew from February 2006 (PL-M14)
COAST_CREW: Final = (4, 10)  # tunable-exempt: free members to start pt-coast's crew, and its size
EUROPE_MEMBERS: Final = 20  # tunable-exempt: pt-europe's members before it opens a route (PL-M14b)
EUROPE_ROUTES: Final = ("gulf_to_antwerp", "cash_from_antwerp")  # tunable-exempt
EUROPE_LANE: Final = "caribbean_ports"  # tunable-exempt: corridors.yaml's lane
EUROPE_LANDING: Final = "colon"  # tunable-exempt: where pt-europe's cocaine lands
IMPORT_KINDS: Final = ("port", "crossing")  # tunable-exempt: pt-import's delivery plazas
SUSPECT_ABOVE: Final = 1  # tunable-exempt: a reading's lower step above "none" (shown only)


# --- a player through a save -------------------------------------------------------------------


class SaveDriven(PureGame):
    """A reference player through a save. Subclasses set `save_dir`, `slug` and `background`
    (see `driven`). The state is the save's after each action and turn."""

    save_dir: Path
    slug: str
    background: str
    family: str = "none"  # PL-M18: the family setting at New game

    def __init__(self, data: GameData, seed: int = 1) -> None:
        self.data = data
        self.path = saves.save_path(self.save_dir, self.slug)
        saves.create_save(
            self.save_dir,
            self.slug,
            org_name=ORG_NAME,
            leader_name=LEADER_NAME,
            background=self.background,
            data=data,
            seed=seed,
            family=self.family,
        )
        self.state, self.balances = saves.read_state(self.path)
        self.entries = []
        self.log = []
        self.actions: list[tuple[int, int, Action]] = []

    def _act(self, state: CoreState, action: Action) -> CoreState:
        out = saves.run_action(self.path, self.data, action)
        self.actions.append((state.turn, len(self.actions) + 1, action))
        self.log.extend(out.log)
        return out.state

    def month(self) -> TurnResult:
        self.state = month_actions(self.state, self.data, self._act, self.target)
        result = saves.run_turn(self.path, self.data)
        self.state, self.balances = result.new_state, dict(result.balances)
        self.log.extend(result.log_items)
        return result


def driven(
    player: type[PureGame], save_dir: Path, slug: str, background: str, family: str = "none"
) -> type[PureGame]:
    """`player` played through the save `slug` in `save_dir`, with `background` (and, PL-M18,
    the family setting)."""
    attrs = {"save_dir": save_dir, "slug": slug, "background": background, "family": family}
    bases = (SaveDriven,) if player is PureGame else (player, SaveDriven)
    return type(f"Saved{player.__name__}", bases, attrs)


# --- what the scenarios add ----------------------------------------------------------------------


def _try(game: PureGame, action: Action) -> bool:
    """Apply `action` if the game allows it; True when it changed the state."""
    from simcore.kernel.errors import SimError

    before = game.state
    try:
        game.state = game._act(game.state, action)
    except SimError:
        return False
    return game.state is not before


def _others(state: CoreState) -> list[int]:
    """Active members other than the player's person, ascending."""
    me = player_person(state)
    return [p for p in state.sub(Members).active_ids(PLAYER_ORG_ID) if p != me]


def seat_security(game: PureGame) -> None:
    """A head of security, as `tests/e2e_fixture.py`'s `cases` (suspicions need one)."""
    if seat_score(game.state, game.data, HEAD_OF_SECURITY) is not None:
        return
    for pid in _others(game.state):
        if _try(game, AppointSeat(HEAD_OF_SECURITY, pid)):
            return


def open_cell(game: PureGame) -> None:
    """Once cells unlock: one cell, with a few members who are in no unit."""
    org = game.state.sub(OrgState)
    if any(u.kind == "cell" for u in org.units):
        return
    unit_id = org.next_unit_id
    if not _try(game, CreateUnit("cell", CELL_NAME)):
        return
    in_unit = {m.person_id for m in game.state.sub(OrgState).members}
    free = [p for p in _others(game.state) if p not in in_unit]
    for pid in free[:CELL_MEMBERS]:
        _try(game, MoveMember(pid, unit_id))


def lieutenant(game: PureGame) -> int | None:
    """An active member of holder rank who holds no plaza, promoting the longest-serving
    member if none is."""
    data, members = game.data, game.state.sub(Members)
    rank = data.balance.council.holder_min_rank
    council = game.state.sub(Council)
    others = [p for p in _others(game.state) if council.holder(p) is None]
    for pid in others:
        p = members.person(pid)
        if p is not None and rank_at_least(data, p.level, rank):
            return pid
    for pid in others:
        if council.holder(pid) is not None:
            continue
        while True:
            p = game.state.sub(Members).person(pid)
            if p is None or rank_at_least(data, p.level, rank):
                break
            if not _try(game, Promote(pid)):
                break
        p = game.state.sub(Members).person(pid)
        if p is not None and rank_at_least(data, p.level, rank):
            return pid
    return None


def appoint_holders(game: PureGame) -> None:
    """A holder in every held plaza that may have one (not home, none yet), each a member
    promoted to lieutenant if need be."""
    council = game.state.sub(Council)
    if council.standing != LEADER:
        return
    terr = game.state.sub(Territory)
    for hold in terr.holds:
        if not hold.held or hold.plaza_id == terr.home_plaza_id:
            continue
        if game.state.sub(Council).holder_at(hold.plaza_id) is not None:
            continue
        pid = lieutenant(game)
        if pid is None:
            return
        _try(game, AppointHolder(hold.plaza_id, pid))


def player_wars(state: CoreState) -> tuple[War, ...]:
    """The active wars the player is part of, by id."""
    return state.sub(Conflict).wars_of(PLAYER_ORG_ID)


def war_crew(game: PureGame) -> tuple[int, int] | None:
    """PL-M7b's warlord crew (`tests.rivals_reference.WarlordGame.form_crew`): `WAR_CREW` root
    members formed into a crew, and the rival's plaza next to one the player holds that it is
    sent to: (unit id, plaza id). None while no rival holds a neighbour or too few are free."""
    from plaza.sim.rivals_state import Rivals
    from plaza.sim.territory import neighbour_ids
    from tests.rivals_reference import WAR_CREW

    state, data = game.state, game.data
    terr, rivals = state.sub(Territory), state.sub(Rivals)
    near = sorted({n for p in terr.held_ids() for n in neighbour_ids(data, p)})
    target = next((p for p in near if rivals.holder_of(p) is not None), None)
    if target is None:
        return None
    org = state.sub(OrgState)
    in_unit = {m.person_id for m in org.members}
    root = [p for p in _others(state) if p not in in_unit]
    if len(root) < WAR_CREW:
        return None
    unit_id = org.next_unit_id
    if not _try(game, CreateUnit("crew", "War crew")):
        return None
    for pid in sorted(root, reverse=True)[:WAR_CREW]:
        _try(game, MoveMember(pid, unit_id))
    return unit_id, target


def go_to_war(game: PureGame) -> None:
    """PL-M9a, `pt-war`: PL-M7b's warlord move from January 2010, at open conflict. With no
    war, the war crew (six root members) is formed and sent to a rival's plaza next to one
    the player holds, which opens a war; every war the player is in is set to open conflict.
    It never proposes a truce: that is left to the playtester."""
    if game.state.turn < WAR_OPEN_TURN:
        return
    if not player_wars(game.state):
        ready = war_crew(game)
        if ready is not None:
            _try(game, AssignUnit(*ready))
    for war in player_wars(game.state):
        side = war.side_of(PLAYER_ORG_ID)
        assert side is not None
        if war.intensity(side) != WAR_LEVEL:
            _try(game, SetWarIntensity(war.id, WAR_LEVEL))


def to_the_coast(game: PureGame) -> None:
    """PL-M14, `pt-coast`: a crew, topped up from members in no unit, claims Culiacán and then
    Mazatlán, whose neighbour Manzanillo is the way into the Pacific region. It stops there."""
    if game.state.turn < COAST_TURN:
        return
    ids = {p.key: p.id for p in game.data.plazas.plazas}
    step = ids["culiacan"]
    if step in game.state.sub(Territory).held_ids():
        step = ids["mazatlan"]
    org = game.state.sub(OrgState)
    unit = next(
        (u.id for u in org.entity_units(PLAYER_ORG_ID) if u.name == COAST_NAME),
        None,
    )
    in_unit = {m.person_id for m in org.members}
    free = sorted((p for p in _others(game.state) if p not in in_unit), reverse=True)
    if unit is None:
        unit = org.next_unit_id
        if len(free) < COAST_CREW[0] or not _try(game, CreateUnit("crew", COAST_NAME)):
            return
    size = sum(m.unit_id == unit for m in org.members)
    for pid in free[: max(0, COAST_CREW[1] - size)]:
        _try(game, MoveMember(pid, unit))
    if game.state.sub(Territory).plaza_of_unit(unit) != step:
        _try(game, AssignUnit(unit, step))


def coast_ready(state: CoreState, data: GameData) -> bool:
    """Mazatlán held and the Pacific region not yet entered."""
    from plaza.sim.corridors_state import Corridors

    port = next(p.id for p in data.plazas.plazas if p.key == "mazatlan")
    return port in state.sub(Territory).held_ids() and not state.sub(Corridors).entered


def to_europe(game: PureGame) -> None:
    """PL-M14b, `pt-europe`: once it can crew them, opens the maritime route to Antwerp and the
    cash run back, and has each month's cheapest cocaine offer landed at Colón, on that route."""
    state = game.state
    if len(state.sub(Members).active_ids(PLAYER_ORG_ID)) < EUROPE_MEMBERS:
        return
    ids = {r.key: r.id for r in game.data.catalogue.routes}
    for key in EUROPE_ROUTES:
        if state.sub(Logistics).route(ids[key]) is None:
            _try(game, OpenRouteAction(ids[key]))
    if game.state.sub(Logistics).route(ids[EUROPE_ROUTES[0]]) is None:
        return
    port = next(p.id for p in game.data.world.plazas if p.key == EUROPE_LANDING)
    offers = [o for o in state.sub(Imports).offers if o.turn == state.turn]
    for offer in sorted(offers, key=lambda o: (o.price_cents, o.producer_id))[:1]:
        _try(game, BuyImport(offer.producer_id, EUROPE_LANE, port))


def europe_ready(state: CoreState, data: GameData) -> bool:
    """Cocaine sold in Europe, more of it there or on the way, and cash to bring home."""
    from plaza.sim.abroad_state import Abroad

    market = next(m.id for m in data.export_markets.markets if m.key == "europe")
    route = next(r.id for r in data.catalogue.routes if r.key == EUROPE_ROUTES[0])
    log = state.sub(Logistics)
    more = log.stock_at(market, "cocaine").lots > 0 or any(
        c.route_id == route for c in log.in_transit
    )
    return state.sub(Abroad).cash_in(market) > 0 and more


# --- the positions -------------------------------------------------------------------------------


def turn_in_year(state: CoreState, year: int) -> bool:
    return year_of(state) == year


def growth_ready(state: CoreState, data: GameData) -> bool:
    log = state.sub(Logistics)
    return (
        turn_in_year(state, 2009)
        and stage(state, data) == 2
        and any(u.kind == "cell" for u in state.sub(OrgState).units)
        and len(state.sub(Supply).sites) >= 2
        and len(log.routes) >= 1
        and len(state.sub(Books).fronts) >= 1
        and any(c.named for c in log.in_transit)
    )


def suspects(state: CoreState) -> list[int]:
    """Members whose shown suspicion reading starts above "none" (the Agency screen's)."""
    return [s.person_id for s in state.sub(Enforcement).suspicions if s.low >= SUSPECT_ABOVE]


def heat_ready(state: CoreState, data: GameData, balances: LedgerBalances) -> bool:
    if not turn_in_year(state, 2011):
        return False
    if organisation_view(state, data, balances).band != "raised":
        return False
    if not any(
        c.stage == "investigation" and c.outcome is None for c in discovered_cases(state, data)
    ):
        return False
    return turned(state) == 1


def turned(state: CoreState) -> int:
    """Active members the agency has truly flipped. Hidden: read only to stop at pt-heat's
    position (Reece, 2026-12-06), never printed."""
    active = set(state.sub(Members).active_ids(PLAYER_ORG_ID))
    return sum(1 for i in state.sub(Enforcement).informants if i.person_id in active)


def council_mean(state: CoreState, data: GameData) -> float | None:
    council = state.sub(Council)
    return mean_confidence(council, state.turn, data.balance.council, player_person(state))


def council_ready(state: CoreState, data: GameData) -> bool:
    council = state.sub(Council)
    mean = council_mean(state, data)
    return (
        turn_in_year(state, 2012)
        and month_of(state) == MONTHS_PER_YEAR
        and council.standing == LEADER
        and len(council.seated()) >= COUNCIL_HOLDERS
        and bool(council.open_motions())
        and mean is not None
        and COUNCIL_BAND[0] <= mean <= COUNCIL_BAND[1]
    )


def sitdown_ready(state: CoreState, data: GameData) -> bool:
    """A month in which the leader may sit down with a rival at war, a supplier and a council
    member, by the same rule the Sit-downs screen lists them with."""
    from plaza.sim.sitdowns.table import counterparts, refusal

    free = {c.about for c in counterparts(state, data) if refusal(state, data, c) is None}
    return {"truce", "supplier", "council"} <= free


def war_ready(state: CoreState, data: GameData) -> bool:
    """A war the player is in, fought at least a month, its side at open conflict; a truce
    may be proposed (the war active, conflict on: `propose_truce` is legal; question 1)."""
    if not turn_in_year(state, 2010) or not data.balance.conflict.enabled:
        return False
    for war in player_wars(state):
        side = war.side_of(PLAYER_ORG_ID)
        assert side is not None
        if war.plazas and war.months >= 1 and war.intensity(side) == WAR_LEVEL:
            return True
    return False


def plaza_kind(data: GameData, plaza_id: int) -> str:
    return next(p.kind for p in data.plazas.plazas if p.id == plaza_id)


def lots_on_the_way(state: CoreState, data: GameData) -> list[ImportConsignment]:
    """Cocaine the player bought, in transit to a port or crossing plaza: not yet arrived (one
    due this month lands in this month's imports phase)."""
    product = data.balance.imports.product
    return [
        c
        for c in state.sub(Imports).in_transit
        if c.product == product
        and c.due_turn >= state.turn
        and plaza_kind(data, c.plaza_id) in IMPORT_KINDS
    ]


def second_offers(state: CoreState, data: GameData) -> list[int]:
    """Producers with an offer open this month and nothing in transit to the player."""
    imp = state.sub(Imports)
    return [
        o.producer_id
        for o in imp.offers
        if o.turn == state.turn and imp.in_transit_from(o.producer_id) is None
    ]


def import_ready(state: CoreState, data: GameData) -> bool:
    return (
        turn_in_year(state, 2007)
        and bool(lots_on_the_way(state, data))
        and bool(second_offers(state, data))
    )


def successor_candidates(state: CoreState, data: GameData) -> list[int]:
    """Who could succeed: seated holders, else members of holder rank (PL-M6's pool)."""
    council = state.sub(Council)
    me = player_person(state)
    seated = [h.person_id for h in council.seated() if h.person_id != me]
    if seated:
        return seated
    members, rank = state.sub(Members), data.balance.council.holder_min_rank
    return [
        p
        for p in _others(state)
        if (person := members.person(p)) is not None and rank_at_least(data, person.level, rank)
    ]


def captured_ready(state: CoreState, data: GameData) -> bool:
    return state.sub(Enforcement).custody_case is not None and bool(
        successor_candidates(state, data)
    )


# PL-M17: pt-auto's seats, in filling order (the delegator's order, plaza/balance/delegation.py)
AUTO_SEATS: Final = (
    "second_in_command",
    "head_of_security",
    "head_of_logistics",
    "chief_accountant",
)


def fill_seats(game: PureGame) -> None:
    """Every empty seat filled with the first member the game accepts for it."""
    from plaza.sim.automation import owners as own

    staff = game.state.sub(Members).active_ids(PLAYER_ORG_ID)
    held = {own.seat_of(game.state, pid) for pid in staff}
    seated = {pid for pid in staff if own.seat_of(game.state, pid) is not None}
    for seat in AUTO_SEATS:
        if seat in held:
            continue
        for pid in _others(game.state):
            if pid not in seated and _try(game, AppointSeat(seat, pid)):
                seated.add(pid)
                break


def auto_ready(state: CoreState, data: GameData) -> bool:
    """Stage 2, every seat filled, someone may own each area, and nothing automated yet."""
    from plaza.sim.automation import owners as own
    from plaza.sim.automation.state import Automation

    staff = state.sub(Members).active_ids(PLAYER_ORG_ID)
    seats = {own.seat_of(state, pid) for pid in staff}
    return (
        stage(state, data) == 2
        and all(seat in seats for seat in AUTO_SEATS)
        and all(own.eligible(state, data, area) for area in data.automation.areas)
        and not any(a.automated for a in state.sub(Automation).areas)
    )


def _auto_before(game: PureGame) -> None:
    open_cell(game)
    if stage(game.state, game.data) == 2:
        fill_seats(game)


RESEARCH_TURN: Final = 33  # tunable-exempt: October 2008, so projects run by January 2009
RESEARCH_READY: Final = 36  # tunable-exempt: January 2009 (PL-M11 brief sub-task 10)


def start_research(game: PureGame) -> None:
    """PL-M11: a project in each branch with none, at most two in all: the cheapest node the
    game lets it start, the idle member of best shown skill in the branch researching."""
    from plaza.sim.research.actions import StartResearch
    from plaza.sim.research.projects import can_start
    from plaza.sim.research.state import Research
    from plaza.sim.research.views import research_view

    tree = game.data.research
    for branch in tree.branches:
        research = game.state.sub(Research)
        if len([p for p in research.projects_of(PLAYER_ORG_ID) if p.active]) >= 2:
            return
        if research.active_in(PLAYER_ORG_ID, branch.key) is not None:
            continue
        nodes = [
            n
            for n in tree.of_branch(branch.key)
            if n.researchable and can_start(game.state, game.data, PLAYER_ORG_ID, n).ok
        ]
        if not nodes:
            continue
        node = min(nodes, key=lambda n: (n.project_cost()[0], n.id))
        idle = [
            (max((s.lo + s.hi) / 2 for s in m.skills if s.branch == branch.key), -m.id, m.id)
            for m in research_view(game.state, game.data).members
            if m.researching is None
        ]
        pick = max(idle, default=None)
        if not _try(game, StartResearch(node.key, None if pick is None else pick[2])):
            _try(game, StartResearch(node.key, None))


def research_ready(state: CoreState, data: GameData) -> bool:
    """Stage 2 in January 2009 or later, two projects running, and no war (so the screen is
    the exercise)."""
    from plaza.sim.research.state import Research

    running = [p for p in state.sub(Research).projects_of(PLAYER_ORG_ID) if p.active]
    return (
        state.turn >= RESEARCH_READY
        and stage(state, data) == 2
        and len(running) >= 2
        and not player_wars(state)
    )


def _research_before(game: PureGame) -> None:
    open_cell(game)
    if game.state.turn >= RESEARCH_TURN:
        start_research(game)


RACE_TURN: Final = 132  # tunable-exempt: January 2017, when the lab opens (PL-M12)
RACE_READY: Final = 137  # tunable-exempt: June 2017, the first race three months open (PL-M12)
LAB_CREW: Final = 2  # tunable-exempt: members the substitution player gives its lab
RACE_FAMILY: Final = "synthetic_opioid_era"  # tunable-exempt: the family the lab opens with


def _lab(state: CoreState) -> bool:
    return any(s.product == "fentanyl" for s in state.sub(Supply).sites)


def open_lab(game: PureGame) -> None:
    """PL-M12: from January 2017, a fentanyl lab in the home plaza worked by a crew of its own."""
    from plaza.sim.supply_actions import AssignSiteCrew, OpenSite

    if game.state.turn < RACE_TURN or _lab(game.state):
        return
    home = game.state.sub(Territory).home_plaza_id
    before = {s.id for s in game.state.sub(Supply).sites}
    if not _try(game, OpenSite(home, "small_lab", "small_lab", "fentanyl", RACE_FAMILY)):
        return
    site = next(s.id for s in game.state.sub(Supply).sites if s.id not in before)
    unit_id = game.state.sub(OrgState).next_unit_id
    if not _try(game, CreateUnit("crew", "Lab crew")):
        return
    in_unit = {m.person_id for m in game.state.sub(OrgState).members}
    free = [p for p in _others(game.state) if p not in in_unit] or _others(game.state)
    for pid in free[-LAB_CREW:]:
        _try(game, MoveMember(pid, unit_id))
    _try(game, AssignSiteCrew(site, unit_id))


def substitution_ready(state: CoreState, data: GameData, balances: LedgerBalances) -> bool:
    """June 2017 or later: a lab that made lots last month, the first substitution open to
    start with its whole cost in cash, and no war."""
    from simcore.kernel.ledger import account_balance

    from plaza.sim.books import DIRTY_CASH
    from plaza.sim.precursors.race import substitutions

    nodes = substitutions(state, data, PLAYER_ORG_ID, rival=False)
    return (
        state.turn >= RACE_READY
        and any(s.product == "fentanyl" and s.last_output_lots > 0 for s in state.sub(Supply).sites)
        and bool(nodes)
        and account_balance(balances, PLAYER_ORG_ID, DIRTY_CASH) > nodes[0].project_cost()[0]
        and not player_wars(state)
    )


# --- the scenarios -------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Scenario:
    key: str
    summary: str
    background: str
    player: type[PureGame]
    seeds: tuple[int, ...]  # the pinned seed, then the fallbacks
    limit: int  # the last turn to look at
    before: Callable[[PureGame], None]  # the scenario's own actions, before each month
    ready: Callable[[CoreState, GameData, LedgerBalances], bool]  # the position, each month
    family: str = "none"  # PL-M18: the family setting at New game


def _none(_game: PureGame) -> None:
    return None


def _growth_before(game: PureGame) -> None:
    open_cell(game)


def _heat_before(game: PureGame) -> None:
    seat_security(game)


def _council_before(game: PureGame) -> None:
    if game.state.turn >= COUNCIL_APPOINT_TURN:
        appoint_holders(game)


def _captured_before(game: PureGame) -> None:
    lieutenant(game)  # a successor candidate; no holders, whose confidence would depose


def _sitdown_before(game: PureGame) -> None:
    """PL-M15, `pt-sitdown`: a council, then PL-M9a's war; no one has been sat down with."""
    appoint_holders(game)
    go_to_war(game)


def _war_before(game: PureGame) -> None:
    go_to_war(game)


SCENARIOS: Final[dict[str, Scenario]] = {
    s.key: s
    for s in (
        Scenario(
            "pt-start",
            "a new game, January 2006, accountant background",
            "accountant",
            PureGame,
            (1,),
            0,
            _none,
            lambda state, _data, _balances: state.turn == 0,
        ),
        Scenario(
            "pt-growth",
            "stage 2 in 2009: cells, two sites, a route, a front and named shipments running",
            "accountant",
            ReferenceGame,
            (1, 2, 3, 4),
            47,  # December 2009
            _growth_before,
            lambda state, data, _balances: growth_ready(state, data),
        ),
        Scenario(
            "pt-heat",
            "an aggressive organisation in 2011 at raised heat, an investigation open, "
            "one informant",
            "smuggler",
            AggressiveGame,
            (2, 4, 21, 23),  # PL-M10: heat bites harder, so most seeds are past raised in 2011;
            # of seeds 1-36, 2, 4, 21, 23, 25 and 34 reach it (10, PL-M7d's pin, no longer does)
            71,  # December 2011
            _heat_before,
            heat_ready,
        ),
        Scenario(
            "pt-council",
            "the December 2012 council, confidence near the deposition line",
            "smuggler",
            PureGame,
            (21, 22, 2, 9),  # PL-M7c: richer rivals leave one holder seat by 2012 on 1-20
            # (2, the PL-M7b pin, no longer reaches it; 21 and 22 do)
            83,  # December 2012
            _council_before,
            lambda state, data, _balances: council_ready(state, data),
        ),
        Scenario(
            "pt-captured",
            "the leader in custody before conviction, with a successor candidate",
            "smuggler",
            AggressiveGame,
            (1, 7, 8, 10),  # PL-M10: of seeds 1-12, 1, 7, 8, 10, 11 and 12 reach it (4, 3 and
            # 5, PL-M7a's, no longer do)
            132,  # December 2016
            _captured_before,
            lambda state, data, _balances: captured_ready(state, data),
        ),
        Scenario(
            "pt-war",
            "an open war over a contested plaza in 2010, at open conflict, a truce possible",
            "smuggler",
            AggressiveGame,
            (2, 3, 4, 6),  # PL-M20: the player attacks on these; on 1, 5 and 8 a rival did
            59,  # December 2010
            _war_before,
            lambda state, data, _balances: war_ready(state, data),
        ),
        Scenario(
            "pt-import",
            "2007: a cocaine lot bought and in transit to a port or crossing, a second "
            "producer's offer open",
            "accountant",
            ImportsGame,
            (1, 6, 7, 10),  # PL-M9a: seeds 1, 6, 7, 10, 11, 12, 15 of 1-20 reach it
            23,  # December 2007
            _none,
            lambda state, data, _balances: import_ready(state, data),
        ),
        Scenario(
            "pt-auto",
            "stage 2 with every seat filled and a lead in each area, nothing automated yet",
            "accountant",
            ReferenceGame,
            (1, 2, 3, 4),  # PL-M17: the first seed that reaches it is pinned (docs/playtest.md)
            71,  # December 2011
            _auto_before,
            lambda state, data, _balances: auto_ready(state, data),
        ),
        Scenario(
            "pt-family",
            "a partner and children: the first adult heir has just come of age",
            "accountant",
            PureGame,
            (15, 6, 8, 16),  # PL-M18: the eldest child comes of age in 2010 on these seeds
            72,  # January 2012
            _none,
            lambda state, data, _balances: family_ready(state, data),
            "partner_children",
        ),
        Scenario(
            "pt-research",
            "stage 2 in 2009 with two research projects running and no war",
            "accountant",
            ReferenceGame,
            (2, 3, 4, 1),  # PL-M20: two half-done projects and a quiet organisation on each
            47,  # December 2009
            _research_before,
            lambda state, data, _balances: research_ready(state, data),
        ),
        Scenario(
            "pt-substitution",
            "mid-2017: a fentanyl lab running and the first substitution race open",
            "accountant",
            ReferenceGame,
            (3, 4, 2, 1),  # PL-M12
            143,  # December 2017
            open_lab,
            substitution_ready,
        ),
        Scenario(
            "pt-coast",
            "Mazatlán held, next to the Pacific region, which no one has entered",
            "accountant",
            ReferenceGame,
            (28, 62, 49, 12),  # PL-M14: no rival starts in Mazatlán on these seeds
            71,  # December 2011
            to_the_coast,
            lambda state, data, _balances: coast_ready(state, data),
        ),
        Scenario(
            "exit-ready",
            "a lawful group with every exit condition met: declare, and the review ends well",
            "accountant",
            ReadyPlayer,  # type: ignore[arg-type]
            (28, 16, 18, 14),  # PL-M20: played on with no move, all four end in a lawful exit
            240,  # January 2026
            _none,
            exit_ready,
        ),
        Scenario(
            "exit-fails",
            "a lawful group with every exit condition met: declare, and the review fails",
            "accountant",
            ReadyPlayer,  # type: ignore[arg-type]
            (10, 40, 20, 5),  # PL-M20: played on with no move, a condition breaks
            240,  # January 2026
            _none,
            exit_ready,
        ),
        Scenario(
            "pt-europe",
            "cocaine selling in Europe through Antwerp, with cash there to bring home",
            "accountant",
            ImportsGame,
            (1, 2, 3, 4),  # PL-M14b
            71,  # December 2011
            to_europe,
            lambda state, data, _balances: europe_ready(state, data),
        ),
        Scenario(
            "pt-sitdown",
            "an open war, a council motion before the vote and suppliers, to sit down over",
            "smuggler",
            AggressiveGame,
            (3, 15, 9, 8),  # PL-M15: the four of seeds 1-16 that reach it
            83,  # December 2012
            _sitdown_before,
            lambda state, data, _balances: sitdown_ready(state, data),
        ),
    )
}


def family_ready(state: CoreState, data: GameData) -> bool:
    """PL-M18: the first adult heir has come of age and not yet been brought in."""
    from plaza.sim.family.state import NEVER, Family

    fam = state.sub(Family)
    return any(h.joined_turn == NEVER for h in fam.adult_heirs())


class PositionNotReachedError(RuntimeError):
    """A scenario's position was not reached on any of its seeds."""


def play(scenario: Scenario, game: PureGame) -> bool:
    """Play `game` until `scenario`'s position, or its limit; True when reached."""

    def ready() -> bool:
        return scenario.ready(game.state, game.data, game.balances)

    if ready():
        return True
    while game.state.turn < scenario.limit and game.state.meta.status == "active":
        scenario.before(game)
        game.month()
        if ready():
            return True
    return False


def build(
    key: str, data: GameData, save_dir: Path, name: str, *, replace: bool = False
) -> tuple[Path, int]:
    """Build the practice save `name` for scenario `key`; return its path and the seed used.
    A seed that misses leaves no file behind."""
    scenario = SCENARIOS[key]
    path = saves.save_path(save_dir, name)
    if path.exists():
        if not replace:
            raise saves.SaveExistsError(f"a save named {name!r} already exists")
        _remove(path)
    for seed in scenario.seeds[: 1 + FALLBACKS]:
        player = driven(scenario.player, save_dir, name, scenario.background, scenario.family)
        game = player(data, seed)
        if play(scenario, game):
            return path, seed
        _remove(path)
    raise PositionNotReachedError(
        f"{key}: no seed of {scenario.seeds} reached the position ({scenario.summary}) "
        f"by turn {scenario.limit}"
    )


def _remove(path: Path) -> None:
    from simcore_db import backup

    from plaza.db import live

    backup.wait(path)  # PL-M20: December's backup may still be reading it (Windows refuses then)
    live.forget(path)
    for suffix in ("", "-wal", "-shm"):
        Path(f"{path}{suffix}").unlink(missing_ok=True)


def describe(state: CoreState, data: GameData, balances: LedgerBalances) -> list[str]:
    """The save's position in shown terms only (views, bands, counts and names)."""
    from simcore.kernel.calendar import turn_to_ym

    year, month = turn_to_ym(state.turn, state.meta.start_ym)
    council = state.sub(Council)
    cases = [c for c in discovered_cases(state, data) if c.outcome is None]
    lines = [
        f"date: {year}-{month:02d} (turn {state.turn})",
        f"members: {len(state.sub(Members).active_ids(PLAYER_ORG_ID))}, stage {stage(state, data)}",
        f"sites: {len(state.sub(Supply).sites)}, routes: {len(state.sub(Logistics).routes)}, "
        f"fronts: {len(state.sub(Books).fronts)}",
        f"heat: {organisation_view(state, data, balances).band}",
        "open cases: "
        + (", ".join(f"{c.subject} ({c.stage})" for c in cases) if cases else "none"),
        f"members under suspicion: {len(suspects(state))}",
    ]
    if council.holders:
        mean = council_mean(state, data)
        held = ", ".join(plaza_name(data, h.plaza_id) for h in council.holders if h.seated)
        lines.append(
            f"council: {council.standing}, seated holders in {held or 'none'}, mean confidence "
            + ("-" if mean is None else f"{mean:.0f}")
            + (", agenda open" if council.open_motions() else "")
        )
    if state.sub(Enforcement).custody_case is not None:
        lines.append("the leader is in custody, not yet convicted")
    lines += _war_lines(state, data) + _import_lines(state, data) + _research_lines(state, data)
    return lines


def _research_lines(state: CoreState, data: GameData) -> list[str]:
    """PL-M11: the player's projects as the Research screen shows them (nothing while none)."""
    from plaza.sim.research.views import research_view

    view = research_view(state, data)
    return [
        f"research: {p.name} ({p.branch}), {p.progress_tenths}/10 done"
        + ("" if p.active else ", stopped")
        for p in view.projects
    ]


def _war_lines(state: CoreState, data: GameData) -> list[str]:
    """PL-M9a: the player's wars as the war report shows them (no strength, noise or control)."""
    from plaza.sim.conflict import org_name

    offers = {o.war_id for o in state.sub(Conflict).offers}
    lines = []
    for war in player_wars(state):
        side = war.side_of(PLAYER_ORG_ID)
        assert side is not None
        lines.append(
            f"war with {org_name(state, war.other(PLAYER_ORG_ID))} over "
            + ", ".join(plaza_name(data, p) for p in war.plazas)
            + f": {war.months} month{'s' if war.months != 1 else ''} fought, you are the {side}"
            + f" at {war.intensity(side).replace('_', ' ')}"
            + (", a truce offer is pending" if war.id in offers else "")
        )
    return lines


def _import_lines(state: CoreState, data: GameData) -> list[str]:
    """PL-M9a: imports on the way and the month's offers, as the Imports panel shows them (no
    producer reliability, price factor or drawn outcome). Nothing while nothing is on the way."""
    from simcore.kernel.calendar import turn_to_ym

    imp = state.sub(Imports)
    names = {p.id: p.name for p in imp.producers}
    lines = []
    for c in imp.in_transit:
        year, month = turn_to_ym(c.due_turn, state.meta.start_ym)
        lines.append(
            f"in transit: {c.lots} lots of {c.product} from {names.get(c.producer_id, '?')} "
            f"to {plaza_name(data, c.plaza_id)}, due {year}-{month:02d}"
        )
    open_offers = [o for o in imp.offers if o.turn == state.turn]
    if imp.in_transit:  # the offers matter beside lots on the way (pt-import), not alone
        lines.append(
            "offers open: "
            + (
                ", ".join(
                    f"{names.get(o.producer_id, '?')} ({o.lots} lots at "
                    f"${o.price_cents // 100:,} a lot)"
                    for o in open_offers
                )
                or "none"
            )
        )
    return lines

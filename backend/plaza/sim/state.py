"""Plaza's game state: a sim-core `CoreState` with Plaza's registered sub-states (SC-0003).

The state holds the save's own settings, the player's organisation and, from PL-M1a, its
members (`plaza.sim.members`), from PL-M1b recruitment and pay (`plaza.sim.recruitment`), and
from PL-M2 its structure (sim-core's `OrgState` and `LeadershipState`, and each cell's
compartment level, `plaza.sim.structure`) and from PL-M3a its territory
(`plaza.sim.territory_state`), from PL-M3b its sites, suppliers and markets
(`plaza.sim.supply_state`), from PL-M4 its fronts, financiers and pay owed
(`plaza.sim.books_state`), from PL-M3c its routes and shipments
(`plaza.sim.logistics_state`), from PL-M6 its council (`plaza.sim.council_state`), from
PL-M5a its heat (`plaza.sim.heat_state`), from PL-M5b the agency and its cases
(`plaza.sim.agency_state`), from PL-M7a the rival organisations (`plaza.sim.rivals_state`);
from PL-M7b wars and alliances (`plaza.sim.conflict_state`); from PL-M7c imports
(`plaza.sim.imports_state`); from PL-M8 its events (`plaza.sim.events_state`); from PL-M17
its delegation (`plaza.sim.automation.state`); from PL-M16 its reach
(`plaza.sim.influence_state`); from PL-M18 the leader's life (`plaza.sim.leader.state`) and
family (`plaza.sim.family.state`); from PL-M11 its research (`plaza.sim.research.state`);
from PL-M19 the lawful group (`plaza.sim.legitimacy.state`); the rest arrive with their
milestones, each as its own sub-state. The core `SaveMeta` carries the save name, master seed,
game id, the month of turn 0 (`start_ym`), the first turn and the status ("active",
"campaign_complete", from PL-M6 "game_over" or, from PL-M19, "lawful_exit").
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from simcore.events.models import EventsState
from simcore.org.models import EMPTY_ORG, OrgState
from simcore.org.seat_models import EMPTY_LEADERSHIP, LeadershipState
from simcore.state import CoreState, SaveMeta, SubStateRegistry, SubStateSpec

from plaza.sim.abroad_state import Abroad
from plaza.sim.agency_state import AgencyState, Enforcement
from plaza.sim.automation.state import Automation
from plaza.sim.books_state import Books
from plaza.sim.conflict_state import Conflict
from plaza.sim.corridors_state import Corridors
from plaza.sim.council_state import Council
from plaza.sim.events_state import EVENTS_EMPTY, EventNotes
from plaza.sim.family.state import Family
from plaza.sim.heat_state import Heat
from plaza.sim.imports_state import Imports
from plaza.sim.influence_state import Influence
from plaza.sim.leader.state import Leader
from plaza.sim.legitimacy.state import Legitimacy
from plaza.sim.logistics_state import Logistics
from plaza.sim.members import Members
from plaza.sim.quality_state import MarketQuality
from plaza.sim.recruitment import Recruitment
from plaza.sim.research.state import Research
from plaza.sim.rivals_state import Rivals
from plaza.sim.sitdowns.state import Sitdowns
from plaza.sim.supply_state import Supply
from plaza.sim.territory_state import Territory

GAME: Final = "plaza"
PLAYER_ORG_ID: Final = 1
ACTIVE: Final = "active"
CAMPAIGN_COMPLETE: Final = "campaign_complete"
GAME_OVER: Final = "game_over"  # PL-M6: succession found nobody (ADR PL-0007 section 5)
LAWFUL_EXIT: Final = "lawful_exit"  # PL-M19: the legitimacy exit succeeded (ADR PL-0018)


@dataclass(frozen=True, slots=True)
class SaveInfo:
    """The choices made at New game that are not the core's (spec 17; ADR PL-0011)."""

    scenario_id: str = ""
    difficulty: str = ""
    ironman: bool = False
    campaign_turns: int = 0
    ended_turn: int | None = None


@dataclass(frozen=True, slots=True)
class Organisation:
    """The player's organisation (spec 2.1): its name, the leader's name and background."""

    id: int = PLAYER_ORG_ID
    name: str = ""
    leader_name: str = ""
    background: str = ""


@dataclass(frozen=True, slots=True)
class CellLevels:
    """Each cell's compartment level (ADR PL-0013): (unit id, level), sorted by unit id. A
    cell missing here is at the data's default level."""

    levels: tuple[tuple[int, str], ...] = ()

    def of(self, unit_id: int, default: str) -> str:
        return next((lv for uid, lv in self.levels if uid == unit_id), default)

    def put(self, unit_id: int, level: str | None) -> CellLevels:
        rest = [(u, lv) for u, lv in self.levels if u != unit_id]
        if level is not None:
            rest.append((unit_id, level))
        return CellLevels(tuple(sorted(rest)))


SPECS: Final = (
    SubStateSpec("organisation", Organisation, Organisation()),
    SubStateSpec("save", SaveInfo, SaveInfo()),
    SubStateSpec("members", Members, Members()),
    SubStateSpec("recruitment", Recruitment, Recruitment()),
    SubStateSpec("org", OrgState, EMPTY_ORG),  # PL-M2: units, memberships, plans, nudges
    SubStateSpec("leadership", LeadershipState, EMPTY_LEADERSHIP),  # PL-M2: seats
    SubStateSpec("cell_levels", CellLevels, CellLevels()),  # PL-M2: compartment levels
    SubStateSpec("territory", Territory, Territory()),  # PL-M3a: holds, claims, assignments
    SubStateSpec("supply", Supply, Supply()),  # PL-M3b: sites, suppliers, stock, markets
    SubStateSpec("books", Books, Books()),  # PL-M4: fronts, financiers, loans, pay owed
    SubStateSpec("logistics", Logistics, Logistics()),  # PL-M3c: routes, shipments, cash home
    SubStateSpec("council", Council, Council()),  # PL-M6: holders, confidence, motions
    SubStateSpec("heat", Heat, Heat()),  # PL-M5a: person, site and route heat, press
    SubStateSpec("agency", AgencyState, AgencyState()),  # PL-M5b: the agency
    SubStateSpec("enforcement", Enforcement, Enforcement()),  # PL-M5b: cases, informants
    SubStateSpec("rivals", Rivals, Rivals()),  # PL-M7a: rival organisations, news, history
    SubStateSpec("events", EventsState, EVENTS_EMPTY),  # PL-M8: events, storylines, queue
    SubStateSpec("event_notes", EventNotes, EventNotes()),  # PL-M8: text requests, memory
    SubStateSpec("conflict", Conflict, Conflict()),  # PL-M7b: wars, alliances, betrayals
    SubStateSpec("imports", Imports, Imports()),  # PL-M7c: producers, offers, imports
    SubStateSpec("market_quality", MarketQuality, MarketQuality()),  # PL-M7d: cuts, brands, harm
    SubStateSpec("automation", Automation, Automation()),  # PL-M17: areas, owners, proposals
    SubStateSpec("influence", Influence, Influence()),  # PL-M16: reach, relief, exposures
    SubStateSpec("leader", Leader, Leader()),  # PL-M18: persona, stress, energy, generations
    SubStateSpec("family", Family, Family()),  # PL-M18: the leader's family and heirs
    SubStateSpec("research", Research, Research()),  # PL-M11: known nodes, projects
    SubStateSpec("corridors", Corridors, Corridors()),  # PL-M14: regions entered, and flows
    SubStateSpec("legitimacy", Legitimacy, Legitimacy()),  # PL-M19: the lawful group, the exit
    SubStateSpec("abroad", Abroad, Abroad()),  # PL-M14b: export markets, prices, Europe's agency
    SubStateSpec("sitdowns", Sitdowns, Sitdowns()),  # PL-M15: the open sit-down, terms, waits
)

REGISTRY: Final = SubStateRegistry(SPECS).freeze()


def new_state(meta: SaveMeta) -> CoreState:
    return REGISTRY.new_state(meta)


def is_active(state: CoreState) -> bool:
    return state.meta.status == ACTIVE


def last_turn(state: CoreState) -> int:
    """The campaign's final turn (December 2035 for the standard campaign)."""
    return state.meta.start_turn + state.sub(SaveInfo).campaign_turns - 1

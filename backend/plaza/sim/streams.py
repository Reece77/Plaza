"""Plaza's stream table (ADR PL-0009; SC-0002).

Ids 1-19 are sim-core's core streams with TST's names and meanings. Plaza registers its own
rows 20-36 exactly as PL-0009's table lists them, row 37 `strain` (PL-M1a, Reece's
decision of 2026-12-01; PL-0009 amended in the Claude doc on 2026-11-30) and row 38 `seat_act`
(PL-M2, Reece's decision 7 of 2026-12-01), and later rows as their milestones' ADRs record
them (rows 50 `leader_life` and 51 `family`: ADR PL-0021 section 2). It names the core
`governance` stream (17) `council`, as TST names it `board` and PT `partnership`, and the
core `resign` stream (11) `desertion` (PL-0009; PL-M1b). Ids 200-299
are reserved for sim-core. The table is append-only: never renumber or reuse an id, it is
part of every draw.

Each row's milestone adds its one call site (TST ADR-0013, checked by
tests/unit/test_rng_call_sites.py).
"""

from __future__ import annotations

from collections.abc import Mapping
from types import MappingProxyType
from typing import Final

from simcore.kernel.rng import RngFactory, StreamTable

# name -> id, with the key each draw passes and the milestone that first draws on it.
OWN_ROWS: Final[Mapping[str, int]] = MappingProxyType(
    {
        "market": 20,  # (market, product): monthly demand noise (PL-M3b)
        "production": 21,  # (site_id,): a site's monthly output and quality noise (PL-M3b)
        "shipment": 22,  # (shipment_id,): a named shipment's transit, delay, outcome (PL-M3c)
        "plaza": 23,  # (plaza_id,): control and loyalty noise (PL-M3a)
        "heat": 24,  # (level, id): heat events at person, site, route level (PL-M5)
        "agency": 25,  # (agency_id, year): budget, priorities and target choice (PL-M5)
        "case": 26,  # (case_id,): a case's stage progress and outcome (PL-M5)
        "informant": 27,  # (person_id,): recruitment by the agency and reveal (PL-M5)
        "laundering": 28,  # (front_id,): lawful revenue noise and audit draws (PL-M4; Reece)
        "rival_org": 29,  # (*rival_key,): a rival organisation's month (PL-M7)
        "war": 30,  # (war_id,): conflict resolution draws, PL-0010 (PL-M7)
        "supplier": 31,  # (supplier_id,): delivery and betrayal draws (PL-M3b)
        "council_vote": 32,  # (vote_id, person_id): each plaza holder's vote noise (PL-M6)
        "recruit_pool": 33,  # (region, search_id): regional recruitment pools (PL-M1b)
        "org_gen": 34,  # (org_index,): generated rival organisations at creation (PL-M7)
        "price": 35,  # (market, product): price walk after 2025 (PL-M3b)
        "policy": 36,  # (year,): the generated years 2026-2035 at each January (PL-M13; v2)
        "strain": 37,  # (person_id,): a member's starting strain (PL-M1a; Reece, 2026-12-01)
        "seat_act": 38,  # (seat_index, entity_id, slot): a seat holder's month (PL-M2; Reece)
        "theft": 39,  # (entity_id,): theft of dirty cash held in quantity (PL-M4; Reece)
        "financier": 40,  # (financier_id,): generated financiers at New game (PL-M4; Reece)
        "producer": 41,  # (producer_id,): a producer at New game, then its monthly offer (PL-M7c)
        "automation": 42,  # (area_index, entity_id): an area owner's month (PL-M17; run_areas)
        "rival_research": 43,  # (rival_id,): a rival's December research choice (PL-M11)
        "influence": 44,  # (plaza_id, institution_index): a line's turn and expose (PL-M16)
        "precursor": 45,  # (0, supplier_id) a drop; (1, rival_id) a rival's start (PL-M12)
        "corridor": 47,  # (corridor_id,): an unentered region's month (PL-M14, ADR PL-0015)
        # 43-49 are left to the lanes running beside PL-M18 (PL-0021 section 2).
        "leader_life": 50,  # (person_id, 0, year) death of age; (person_id, 1, turn) risk (PL-M18)
        "family": 51,  # (head_id, 0, turn) the family's month; (head_id, 1, index) an heir (PL-M18)
        "asset_trace": 60,  # (entity_id,): a month's trace of the lawful group (PL-M19)
        "sitdown": 61,  # (about, subject_id, member_id): a sit-down's opening (PL-M15)
    }
)

# PL-0009: "resign 11 -> desertion" (PL-M1b names the core row by Plaza's word).
ALIASES: Final[Mapping[str, str]] = MappingProxyType(
    {"council": "governance", "desertion": "resign"}
)

TABLE: Final = StreamTable.build(OWN_ROWS, aliases=ALIASES)


def rng_factory(master_seed: int) -> RngFactory:
    """The only way Plaza builds an RNG factory: the save's seed over Plaza's table, with
    platform-exact draws (SC-0020; PL-M9b): `normal`, `standard_normal` and `poisson` are
    replayed without the platform's C maths library, so a seed gives the same game on Linux and
    Windows. The derivation and every stream id are unchanged (SC-0002). The draw guard
    (tests/unit/test_draw_guard.py) keeps every other draw to methods exact everywhere."""
    return RngFactory(master_seed, TABLE, exact=True)


STRAIN_STREAM: Final = "strain"  # passed to simcore.people.strain.initial_strain

# PL-M1b: the streams hiring's steps draw on, passed to simcore.hiring by name (SC-0015).
OFFER_STREAM: Final = "hiring"  # (offer_id,): an offer's acceptance
MORALE_STREAM: Final = "morale"  # (person_id,): a member's monthly morale noise
DESERTION_STREAM: Final = "desertion"  # (person_id,): a member's desertion roll (core row 11)
POOL_STREAM: Final = "recruit_pool"  # (search_id, n): a regional pool's batch (row 33)
ACTION_STREAM: Final = "actions"  # (seq,): an immediate action's draws
SEAT_ACT_STREAM: Final = "seat_act"  # passed to simcore.org.authority.run_holders
DELEGATE_STREAM: Final = (
    "delegate"  # (person_id, n): a plan delegate's n-th request (core row 14; PL-M2)
)
AUTOMATION_STREAM: Final = "automation"  # passed to simcore.interfaces.run_areas (PL-M17)

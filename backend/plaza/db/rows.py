"""Write only what changed (PL-M3a.1 sub-task 4): the current-state tables synced by primary
key against the rows of the last commit.

Each table's rows are encoded in groups, one group per record of the state (a person with
their attributes, one reveal with its records, one candidate, one unit ...), or one group for
a small table written whole. A group whose record is the same immutable object as at the last
write is not encoded again; any other group is encoded and compared row by row with what was
committed. Rows that are gone are deleted, changed rows updated and new rows inserted: deletes
child tables first, then updates and inserts parent tables first, so the foreign keys hold.
The tables end up exactly as the full rewrite (`state_io.write_people`, kept as the reference)
leaves them; `tests/integration/test_live_saves.py` compares the two.

`RowCache` is a save's encoded rows as committed: read from the database once when the save
is opened (`read_rows`), then kept by `plaza.db.live` with the state and replaced by `sync`'s
result after each commit.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Iterable, Mapping
from dataclasses import asdict, dataclass
from typing import Any, Final

from simcore.events.models import EventsState
from simcore.org.models import OrgState
from simcore.org.seat_models import LeadershipState
from simcore.people.models import Person, RevealState
from simcore.state import CoreState
from sqlalchemy import Table, and_, bindparam, delete, insert, select, update
from sqlalchemy.orm import Session

from plaza.db.abroad_io import abroad_row
from plaza.db.agency_io import agency_tables, case_row, enforcement_tables
from plaza.db.automation_io import automation_row
from plaza.db.books_io import meta_row
from plaza.db.conflict_io import alliance_row, war_row
from plaza.db.conflict_io import meta_row as conflict_meta_row
from plaza.db.corridors_io import corridors_row
from plaza.db.council_io import meta_row as council_meta_row
from plaza.db.events_io import event_row, notes_row, pair_row, queued_row, storyline_row
from plaza.db.events_io import meta_row as events_meta_row
from plaza.db.heat_io import meta_row as heat_meta_row
from plaza.db.heat_io import part_rows, record_row
from plaza.db.imports_io import consignment_row, producer_row, result_row
from plaza.db.imports_io import meta_row as imports_meta_row
from plaza.db.influence_io import influence_row
from plaza.db.leader_io import family_row, leader_row
from plaza.db.legitimacy_io import legitimacy_row
from plaza.db.logistics_io import meta_row as logistics_meta_row
from plaza.db.logistics_io import route_row
from plaza.db.members_io import ATTR_SETS
from plaza.db.models import (
    AbroadRow,
    AgencyCapabilityRow,
    AgencyMetaRow,
    AgencyShockRow,
    AgencyTargetRow,
    AllianceRow,
    AutomationRow,
    BooksMetaRow,
    CandidateRow,
    CellLevelRow,
    ColleaguePairRow,
    ConflictMetaRow,
    ConsignmentRow,
    CorridorsRow,
    CouncilChallengeRow,
    CouncilMetaRow,
    CouncilMotionRow,
    CourtRecordRow,
    EmploymentRow,
    EnforcementCaseRow,
    EnforcementHoldRow,
    EnforcementInformantRow,
    EnforcementIntelRow,
    EnforcementMetaRow,
    EnforcementSuspicionRow,
    EntityLeadershipRow,
    EventNotesRow,
    EventQueuedRow,
    EventRow,
    EventsMetaRow,
    EventStorylineRow,
    FamilyRow,
    FinancierRow,
    FormerHolderRow,
    FrontRow,
    HeatMetaRow,
    HeatPartRow,
    HeatRecordRow,
    HiringPlanRow,
    HolderMonthRow,
    ImportConsignmentRow,
    ImportResultRow,
    ImportsMetaRow,
    InfluenceRow,
    LeaderRow,
    LegitimacyRow,
    LoanRow,
    LogisticsMetaRow,
    MarketMonthRow,
    MarketStockRow,
    MotionSeatRow,
    OfferRow,
    OpenRouteRow,
    OrgCountersRow,
    OrgMembershipRow,
    OrgNudgeRow,
    OrgPersonRow,
    OrgUnitRow,
    PayOwedRow,
    PayPolicyRow,
    PersonAttributeRow,
    PersonRow,
    PersonStateRow,
    PlazaAssignmentRow,
    PlazaHolderRow,
    PlazaHoldRow,
    ProducerRow,
    QualityBrandRow,
    QualityHarmRow,
    QualityMetaRow,
    QualitySaleRow,
    ResearchRow,
    RevealRecordRow,
    RevealStateRow,
    RivalHistoryRow,
    RivalNewsRow,
    RivalRow,
    RivalsMetaRow,
    SearchRow,
    SeatAuthorityRow,
    SeatDecisionRow,
    SeatHolderRow,
    SeatPitchRow,
    SellCapRow,
    ShipmentResultRow,
    SitdownsRow,
    SiteRow,
    SplinterRow,
    SponsorRow,
    StockRow,
    SupplierRow,
    SupplyMetaRow,
    TerritoryRow,
    UnpaidRow,
    WarRow,
    WorkPlazaRow,
)
from plaza.db.quality_io import brand_row, harm_row, sale_row
from plaza.db.quality_io import meta_row as quality_meta_row
from plaza.db.research_io import research_row
from plaza.db.rivals_io import history_row, news_row, rival_row
from plaza.db.rivals_io import meta_row as rivals_meta_row
from plaza.db.sitdowns_io import sitdowns_row
from plaza.db.supply_io import SUPPLY_META_ID
from plaza.db.territory_io import TERRITORY_ID
from plaza.sim.abroad_state import Abroad
from plaza.sim.agency_state import AgencyState, Enforcement
from plaza.sim.automation.state import Automation
from plaza.sim.books_state import Books
from plaza.sim.conflict_state import Conflict
from plaza.sim.corridors_state import Corridors
from plaza.sim.council_state import Council
from plaza.sim.events_state import EventNotes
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
from plaza.sim.state import PLAYER_ORG_ID, CellLevels
from plaza.sim.supply_state import Supply
from plaza.sim.territory_state import Territory

type Row = tuple[Any, ...]  # the table's columns, in the table's order
type Key = tuple[Any, ...]  # a primary key, or a group's key
type Rows = dict[Key, Row]  # primary key -> row
type Encoded = dict[str, list[dict[str, Any]]]  # table name -> rows as column dicts

COUNTERS_ID: Final = 1  # tunable-exempt: the single org_counters row (org_io)

# Parent tables before their children: updates and inserts run in this order, deletes in
# reverse. Every current-state table is here; the save's meta, the organisation, the ledger,
# the log, the snapshots and the action log are written elsewhere.
_MODELS: Final[tuple[Any, ...]] = (
    PersonRow,
    PersonAttributeRow,
    EmploymentRow,
    RevealStateRow,
    RevealRecordRow,
    PayPolicyRow,
    SearchRow,
    CandidateRow,
    OfferRow,
    PersonStateRow,
    SponsorRow,
    OrgCountersRow,
    OrgUnitRow,
    OrgMembershipRow,
    OrgPersonRow,
    OrgNudgeRow,
    HiringPlanRow,
    SeatHolderRow,
    SeatAuthorityRow,
    SeatDecisionRow,
    SeatPitchRow,
    EntityLeadershipRow,
    CellLevelRow,
    TerritoryRow,
    PlazaHoldRow,
    PlazaAssignmentRow,
    SupplyMetaRow,  # PL-M3b
    SiteRow,
    SupplierRow,
    StockRow,
    MarketMonthRow,
    SellCapRow,
    BooksMetaRow,  # PL-M4
    FrontRow,
    FinancierRow,
    LoanRow,
    PayOwedRow,
    CourtRecordRow,
    LogisticsMetaRow,  # PL-M3c
    OpenRouteRow,
    ConsignmentRow,
    ShipmentResultRow,
    MarketStockRow,
    CouncilMetaRow,  # PL-M6
    PlazaHolderRow,
    HolderMonthRow,
    CouncilMotionRow,
    MotionSeatRow,
    CouncilChallengeRow,
    SplinterRow,
    WorkPlazaRow,
    FormerHolderRow,
    HeatMetaRow,  # PL-M5a
    HeatRecordRow,
    HeatPartRow,
    AgencyMetaRow,  # PL-M5b
    AgencyCapabilityRow,
    AgencyShockRow,
    AgencyTargetRow,
    EnforcementMetaRow,
    EnforcementCaseRow,
    EnforcementIntelRow,
    EnforcementInformantRow,
    EnforcementSuspicionRow,
    EnforcementHoldRow,
    RivalsMetaRow,  # PL-M7a
    RivalRow,
    RivalNewsRow,
    RivalHistoryRow,
    EventsMetaRow,  # PL-M8
    EventRow,
    EventStorylineRow,
    EventQueuedRow,
    EventNotesRow,
    ConflictMetaRow,  # PL-M7b
    WarRow,
    AllianceRow,
    ImportsMetaRow,  # PL-M7c
    ProducerRow,
    ImportConsignmentRow,
    ImportResultRow,
    QualityMetaRow,  # PL-M7d
    QualityBrandRow,
    QualitySaleRow,
    QualityHarmRow,
    AutomationRow,  # PL-M17
    UnpaidRow,  # PL-M10c
    ColleaguePairRow,
    InfluenceRow,  # PL-M16
    CorridorsRow,  # PL-M14
    AbroadRow,  # PL-M14b
    SitdownsRow,  # PL-M15
    LeaderRow,  # PL-M18
    FamilyRow,
    ResearchRow,  # PL-M11
    LegitimacyRow,  # PL-M19
)
TABLES: Final[tuple[Table, ...]] = tuple(m.__table__ for m in _MODELS)
_BY_NAME: Final = {t.name: t for t in TABLES}
_COLS: Final = {t.name: tuple(c.name for c in t.columns) for t in TABLES}
_PK: Final = {t.name: tuple(c.name for c in t.primary_key.columns) for t in TABLES}
_PK_AT: Final = {name: tuple(_COLS[name].index(k) for k in keys) for name, keys in _PK.items()}


def row_of(table: str, values: Mapping[str, Any]) -> Row:
    return tuple(values[c] for c in _COLS[table])


def key_of(table: str, row: Row) -> Key:
    return tuple(row[i] for i in _PK_AT[table])


# --- Encoders: exactly the values the reference mappers write -----------------------------


def _person(_key: Key, p: Person) -> Encoded:
    return {
        "person": [
            {
                "id": p.id,
                "first_name": p.first_name,
                "last_name": p.last_name,
                "birth_turn": p.birth_turn,
                "role": p.role,
                "level": p.level,
                "potential_ability": p.potential_ability,
                "interests_json": json.dumps(list(p.interests)),
                "work_style": p.work_style,
                "tags_json": json.dumps(list(p.tags)),
                "tier": p.tier,
                "admissions_json": json.dumps(list(p.admissions)),
                "city": p.city,
                "strain": p.strain,
                "burnout_since": p.burnout_since,
                "last_burnout_turn": p.last_burnout_turn,
                "book_cents": p.book_cents,
                "portability_bp": p.portability_bp,
                "is_founder": p.is_founder,
                "founding_member": p.founding_member,
                "background": p.background,
                "real": p.real,
            }
        ],
        "person_attribute": [
            {"person_id": p.id, "kind": kind, "key": key, "position": n, "value": value}
            for kind, name in ATTR_SETS
            for n, (key, value) in enumerate(getattr(p, name).items)
        ],
    }


def _reveal(_key: Key, rv: RevealState) -> Encoded:
    return {
        "reveal_state": [
            {
                "observer_id": rv.observer_id,
                "person_id": rv.person_id,
                "profile_revealed_turn": rv.profile_revealed_turn,
                "revealed_tags_json": json.dumps([list(t) for t in rv.revealed_tags]),
            }
        ],
        "reveal_record": [
            {
                "observer_id": rv.observer_id,
                "person_id": rv.person_id,
                "key": key,
                "position": n,
                "hw": rec.hw,
                "offset": rec.offset,
                "last_updated_turn": rec.last_updated_turn,
            }
            for n, (key, rec) in enumerate(rv.attributes)
        ],
    }


def _plain(table: str) -> Callable[[Key, Any], Encoded]:
    """A record whose dataclass fields are the table's columns."""

    def encode(_key: Key, record: Any) -> Encoded:
        return {table: [asdict(record)]}

    return encode


def _searches(_key: Key, rec: Recruitment) -> Encoded:
    regions = {r.search_id: r.zone for r in rec.search_regions}
    return {
        "search": [
            {**asdict(s), "tiers_json": json.dumps(list(s.tiers)), "region": regions[s.id]}
            for s in rec.searches
        ]
    }


def _plan(_key: Key, plan: Any) -> Encoded:
    fields = asdict(plan)
    activity = fields.pop("last_activity")
    hires = fields.pop("hires")
    fields["last_activity_json"] = None if activity is None else json.dumps(activity)
    fields["hires_json"] = json.dumps(list(hires))
    return {"hiring_plan": [fields]}


# --- Sections: how a state splits into groups ----------------------------------------------


@dataclass(frozen=True, slots=True)
class Section:
    """`groups` yields (group key, record) from a state; `encode` turns a group's key and
    record into rows; `group_of` gives the group key of a row read from the database, by
    table (and so names the tables the section writes)."""

    name: str
    groups: Callable[[CoreState], Iterable[tuple[Key, Any]]]
    encode: Callable[[Key, Any], Encoded]
    group_of: Mapping[str, Callable[[Mapping[str, Any]], Key]]


def _by(*cols: str) -> Callable[[Mapping[str, Any]], Key]:
    return lambda r: tuple(r[c] for c in cols)


def _whole(_row: Mapping[str, Any]) -> Key:
    return ()


def _items(
    name: str,
    table: str,
    records: Callable[[CoreState], Iterable[Any]],
    key: Callable[[Any], Key],
    encode: Callable[[Key, Any], Encoded] | None = None,
) -> Section:
    """One group per record, keyed by its primary key."""
    return Section(
        name,
        lambda s: ((key(r), r) for r in records(s)),
        encode or _plain(table),
        {table: _by(*_PK[table])},
    )


def _positions(name: str, table: str, records: Callable[[CoreState], Iterable[Any]]) -> Section:
    """One group per record of an ordered list, keyed by its position."""

    def encode(key: Key, record: Any) -> Encoded:
        return {table: [{"position": key[0], **asdict(record)}]}

    return Section(
        name,
        lambda s: (((n,), r) for n, r in enumerate(records(s))),
        encode,
        {table: _by("position")},
    )


def _members(s: CoreState) -> Members:
    return s.sub(Members)


def _rec(s: CoreState) -> Recruitment:
    return s.sub(Recruitment)


def _org(s: CoreState) -> OrgState:
    return s.sub(OrgState)


def _ls(s: CoreState) -> LeadershipState:
    return s.sub(LeadershipState)


def _terr(s: CoreState) -> Territory:
    return s.sub(Territory)


def _supply(s: CoreState) -> Supply:
    return s.sub(Supply)


def _books(s: CoreState) -> Books:
    return s.sub(Books)


def _logistics(s: CoreState) -> Logistics:
    return s.sub(Logistics)


def _council(s: CoreState) -> Council:
    return s.sub(Council)


def _site(_key: Key, site: Any) -> Encoded:
    """As `supply_io._site_row`."""
    row = asdict(site)
    row["suppliers_json"] = json.dumps([list(p) for p in row.pop("suppliers")])
    return {"site": [row]}


SECTIONS: Final[tuple[Section, ...]] = (
    Section(
        "people",
        lambda s: (((p.id,), p) for p in _members(s).people),
        _person,
        {"person": _by("id"), "person_attribute": _by("person_id")},
    ),
    _items("employments", "employment", lambda s: _members(s).employments, lambda e: (e.id,)),
    Section(
        "reveals",
        lambda s: (((r.observer_id, r.person_id), r) for r in _members(s).reveals),
        _reveal,
        {
            "reveal_state": _by("observer_id", "person_id"),
            "reveal_record": _by("observer_id", "person_id"),
        },
    ),
    Section(
        "pay_policy",
        lambda s: (((), _rec(s).pay_policy),),
        lambda _k, p: {
            "pay_policy": [{"entity_id": PLAYER_ORG_ID, "mode": p.mode, "pct_bp": p.pct_bp}]
        },
        {"pay_policy": _whole},
    ),
    Section("searches", lambda s: (((), _rec(s)),), _searches, {"search": _whole}),
    _items("candidates", "candidate", lambda s: _rec(s).candidates, lambda c: (c.person_id,)),
    _items("offers", "offer", lambda s: _rec(s).offers, lambda o: (o.id,)),
    _items(
        "person_states", "person_state", lambda s: _rec(s).person_states, lambda p: (p.person_id,)
    ),
    _items("sponsors", "sponsor", lambda s: _rec(s).sponsors, lambda p: (p.person_id,)),
    Section(
        "counters",
        lambda s: (((), (_org(s).next_unit_id, _org(s).next_plan_id, _ls(s).next_pitch_id)),),
        lambda _k, c: {
            "org_counters": [
                {
                    "id": COUNTERS_ID,
                    "next_unit_id": c[0],
                    "next_plan_id": c[1],
                    "next_pitch_id": c[2],
                }
            ]
        },
        {"org_counters": _whole},
    ),
    _items("units", "org_unit", lambda s: _org(s).units, lambda u: (u.id,)),
    _items("memberships", "org_membership", lambda s: _org(s).members, lambda m: (m.person_id,)),
    _items("org_people", "org_person", lambda s: _org(s).people, lambda p: (p.person_id,)),
    _positions("nudges", "org_nudge", lambda s: _org(s).nudges),
    _items("plans", "hiring_plan", lambda s: _org(s).plans, lambda p: (p.id,), _plan),
    _items(
        "seat_holders",
        "seat_holder",
        lambda s: _ls(s).holders,
        lambda h: (h.entity_id, h.seat, h.slot),
    ),
    _items(
        "seat_authorities",
        "seat_authority",
        lambda s: _ls(s).authorities,
        lambda a: (a.entity_id, a.seat, a.slot),
        lambda _k, a: {
            "seat_authority": [
                {
                    "entity_id": a.entity_id,
                    "seat": a.seat,
                    "slot": a.slot,
                    "enabled": a.enabled,
                    "guardrails_json": json.dumps([list(g) for g in a.guardrails]),
                }
            ]
        },
    ),
    _positions("seat_decisions", "seat_decision", lambda s: _ls(s).decisions),
    _items(
        "pitches",
        "seat_pitch",
        lambda s: _ls(s).pitches,
        lambda p: (p.id,),
        lambda _k, p: {"seat_pitch": [{"id": p.id, "pitch_json": json.dumps(asdict(p))}]},
    ),
    _items("leadership", "entity_leadership", lambda s: _ls(s).entities, lambda e: (e.entity_id,)),
    _items(
        "cell_levels",
        "cell_level",
        lambda s: s.sub(CellLevels).levels,
        lambda lv: (lv[0],),
        lambda _k, lv: {"cell_level": [{"unit_id": lv[0], "level": lv[1]}]},
    ),
    Section(
        "territory",
        lambda s: (((), _terr(s).home_plaza_id),),
        lambda _k, home: {"territory": [{"id": TERRITORY_ID, "home_plaza_id": home}]},
        {"territory": _whole},
    ),
    _items("holds", "plaza_hold", lambda s: _terr(s).holds, lambda h: (h.plaza_id,)),
    _items(
        "assignments",
        "plaza_assignment",
        lambda s: _terr(s).assignments,
        lambda a: (a[0],),
        lambda _k, a: {"plaza_assignment": [{"unit_id": a[0], "plaza_id": a[1]}]},
    ),
    # PL-M3b's supply tables, as `supply_io.write_supply` writes them
    Section(
        "supply_meta",
        lambda s: (((), _supply(s).next_site_id),),
        lambda _k, n: {"supply_meta": [{"id": SUPPLY_META_ID, "next_site_id": n}]},
        {"supply_meta": _whole},
    ),
    _items("sites", "site", lambda s: _supply(s).sites, lambda x: (x.id,), _site),
    _items("suppliers", "supplier", lambda s: _supply(s).suppliers, lambda x: (x.id,)),
    _items("stock", "stock", lambda s: _supply(s).stock, lambda x: (x.product,)),
    _items(
        "markets", "market_month", lambda s: _supply(s).markets, lambda x: (x.market_id, x.product)
    ),
    _items(
        "sell_caps",
        "sell_cap",
        lambda s: _supply(s).sell_caps,
        lambda c: (c[0],),
        lambda _k, c: {"sell_cap": [{"product": c[0], "lots": c[1]}]},
    ),
    # PL-M4's books tables, as `books_io.write_books` writes them
    Section(
        "books_meta",
        lambda s: (((), _books(s)),),
        lambda _k, b: {"books_meta": [meta_row(b)]},
        {"books_meta": _whole},
    ),
    _items("fronts", "front", lambda s: _books(s).fronts, lambda x: (x.id,)),
    _items("financiers", "financier", lambda s: _books(s).financiers, lambda x: (x.id,)),
    _items("loans", "loan", lambda s: _books(s).loans, lambda x: (x.id,)),
    _items("pay_owed", "pay_owed", lambda s: _books(s).owed, lambda x: (x.person_id,)),
    _items("court_records", "court_record", lambda s: _books(s).court_records, lambda x: (x.id,)),
    # PL-M3c's logistics tables, as `logistics_io.write_logistics` writes them
    Section(
        "logistics_meta",
        lambda s: (((), _logistics(s)),),
        lambda _k, lg: {"logistics_meta": [logistics_meta_row(lg)]},
        {"logistics_meta": _whole},
    ),
    _items(
        "routes",
        "open_route",
        lambda s: _logistics(s).routes,
        lambda x: (x.route_id,),
        lambda _k, r: {"open_route": [route_row(r)]},
    ),
    _items("in_transit", "consignment", lambda s: _logistics(s).in_transit, lambda x: (x.id,)),
    _items("results", "shipment_result", lambda s: _logistics(s).results, lambda x: (x.id,)),
    _items(
        "market_stock",
        "market_stock",
        lambda s: _logistics(s).market_stock,
        lambda x: (x.market_id, x.product),
    ),
    # PL-M6's council tables, as `council_io.write_council` writes them
    Section(
        "council_meta",
        lambda s: (((), _council(s)),),
        lambda _k, c: {"council_meta": [council_meta_row(c)]},
        {"council_meta": _whole},
    ),
    _items("plaza_holders", "plaza_holder", lambda s: _council(s).holders, lambda x: (x.plaza_id,)),
    _items(
        "holder_months",
        "holder_month",
        lambda s: _council(s).months,
        lambda x: (x.person_id, x.turn),
    ),
    _items("council_motions", "council_motion", lambda s: _council(s).motions, lambda x: (x.id,)),
    _items(
        "motion_seats",
        "motion_seat",
        lambda s: _council(s).motion_seats,
        lambda x: (x.motion_id, x.person_id),
    ),
    _items(
        "council_challenges",
        "council_challenge",
        lambda s: _council(s).challenges,
        lambda x: (x.id,),
    ),
    _items("splinters", "splinter", lambda s: _council(s).splinters, lambda x: (x.id,)),
    _items("work_plazas", "work_plaza", lambda s: _council(s).work, lambda x: (x.person_id,)),
    _items(
        "former_holders", "former_holder", lambda s: _council(s).former, lambda x: (x.person_id,)
    ),
    # PL-M5a's heat tables, as `heat_io.write_heat` writes them
    Section(
        "heat_meta",
        lambda s: (((), s.sub(Heat)),),
        lambda _k, h: {"heat_meta": [heat_meta_row(h)]},
        {"heat_meta": _whole},
    ),
    Section(
        "heat_records",
        lambda s: ((r.key, r) for r in s.sub(Heat).records),
        lambda _k, r: {"heat_record": [record_row(r)], "heat_part": part_rows(r)},
        {"heat_record": _by("level", "target_id"), "heat_part": _by("level", "target_id")},
    ),
    # PL-M5b's agency and enforcement tables, as `agency_io.write_agency` writes them
    Section(
        "agency",
        lambda s: (((), s.sub(AgencyState)),),
        lambda _k, ag: {m.__tablename__: list(rows) for m, rows in agency_tables(ag)},
        {
            "agency_meta": _whole,
            "agency_capability": _whole,
            "agency_shock": _whole,
            "agency_target": _whole,
        },
    ),
    Section(
        "enforcement",
        lambda s: (((), s.sub(Enforcement)),),
        lambda _k, enf: {
            m.__tablename__: list(rows)
            for m, rows in enforcement_tables(enf)
            if m.__tablename__ != "enforcement_case"
        },
        {
            "enforcement_meta": _whole,
            "enforcement_intel": _whole,
            "enforcement_informant": _whole,
            "enforcement_suspicion": _whole,
            "enforcement_hold": _whole,
        },
    ),
    _items(
        "enforcement_cases",
        "enforcement_case",
        lambda s: s.sub(Enforcement).cases,
        lambda x: (x.id,),
        lambda _k, c: {"enforcement_case": [case_row(c)]},
    ),
    # PL-M7a's rivals tables, as `rivals_io.write_rivals` writes them
    Section(
        "rivals_meta",
        lambda s: (((), s.sub(Rivals)),),
        lambda _k, r: {"rivals_meta": [rivals_meta_row(r)]},
        {"rivals_meta": _whole},
    ),
    _items(
        "rivals",
        "rival",
        lambda s: s.sub(Rivals).rivals,
        lambda x: (x.id,),
        lambda _k, r: {"rival": [rival_row(r)]},
    ),
    _items(
        "rival_news",
        "rival_news",
        lambda s: s.sub(Rivals).news,
        lambda x: (x.id,),
        lambda _k, m: {"rival_news": [news_row(m)]},
    ),
    _items(
        "rival_history",
        "rival_history",
        lambda s: s.sub(Rivals).history,
        lambda x: (x.year, x.org_id),
        lambda _k, h: {"rival_history": [history_row(h)]},
    ),
    # PL-M8's events tables, as `events_io.write_events` writes them
    Section(
        "events_meta",
        lambda s: (((), s.sub(EventsState)),),
        lambda _k, es: {"events_meta": [events_meta_row(es)]},
        {"events_meta": _whole},
    ),
    _items(
        "events",
        "event",
        lambda s: s.sub(EventsState).events,
        lambda x: (x.id,),
        lambda _k, e: {"event": [event_row(e)]},
    ),
    _items(
        "event_storylines",
        "event_storyline",
        lambda s: s.sub(EventsState).storylines,
        lambda x: (x.id,),
        lambda _k, st: {"event_storyline": [storyline_row(st)]},
    ),
    _items(
        "event_queued",
        "event_queued",
        lambda s: s.sub(EventsState).queued,
        lambda x: (x.id,),
        lambda _k, q: {"event_queued": [queued_row(q)]},
    ),
    Section(
        "event_notes",
        lambda s: (((), s.sub(EventNotes)),),
        lambda _k, n: {"event_notes": [notes_row(n)]},
        {"event_notes": _whole},
    ),
    # PL-M7b's conflict tables, as `conflict_io.write_conflict` writes them
    Section(
        "conflict_meta",
        lambda s: (((), s.sub(Conflict)),),
        lambda _k, c: {"conflict_meta": [conflict_meta_row(c)]},
        {"conflict_meta": _whole},
    ),
    _items(
        "wars",
        "war",
        lambda s: s.sub(Conflict).wars,
        lambda x: (x.id,),
        lambda _k, w: {"war": [war_row(w)]},
    ),
    _items(
        "alliances",
        "alliance",
        lambda s: s.sub(Conflict).alliances,
        lambda x: (x.id,),
        lambda _k, a: {"alliance": [alliance_row(a)]},
    ),
    # PL-M7c's imports tables, as `imports_io.write_imports` writes them
    Section(
        "imports_meta",
        lambda s: (((), s.sub(Imports)),),
        lambda _k, i: {"imports_meta": [imports_meta_row(i)]},
        {"imports_meta": _whole},
    ),
    _items(
        "producers",
        "producer",
        lambda s: s.sub(Imports).producers,
        lambda x: (x.id,),
        lambda _k, p: {"producer": [producer_row(p)]},
    ),
    _items(
        "import_consignments",
        "import_consignment",
        lambda s: s.sub(Imports).in_transit,
        lambda x: (x.id,),
        lambda _k, c: {"import_consignment": [consignment_row(c)]},
    ),
    _items(
        "import_results",
        "import_result",
        lambda s: s.sub(Imports).results,
        lambda x: (x.id,),
        lambda _k, r: {"import_result": [result_row(r)]},
    ),
    # PL-M7d's cut-and-quality tables, as `quality_io.write_quality` writes them
    Section(
        "quality_meta",
        lambda s: (((), s.sub(MarketQuality)),),
        lambda _k, mq: {"quality_meta": [quality_meta_row(mq)]},
        {"quality_meta": _whole},
    ),
    _items(
        "quality_brands",
        "quality_brand",
        lambda s: s.sub(MarketQuality).brands,
        lambda x: x.key,
        lambda _k, b: {"quality_brand": [brand_row(b)]},
    ),
    _items(
        "quality_sales",
        "quality_sale",
        lambda s: s.sub(MarketQuality).sales,
        lambda x: (x.market_id, x.product),
        lambda _k, m: {"quality_sale": [sale_row(m)]},
    ),
    _items(
        "quality_harm",
        "quality_harm",
        lambda s: s.sub(MarketQuality).harm,
        lambda x: (x.market_id,),
        lambda _k, h: {"quality_harm": [harm_row(h)]},
    ),
    # PL-M17's automation record, as `automation_io.write_automation` writes it
    Section(
        "automation",
        lambda s: (((), s.sub(Automation)),),
        lambda _k, a: {"automation": [automation_row(a)]},
        {"automation": _whole},
    ),
    # PL-M18's leader and family records, as `leader_io.write_leader` writes them
    Section(
        "leader",
        lambda s: (((), s.sub(Leader)),),
        lambda _k, x: {"leader": [leader_row(x)]},
        {"leader": _whole},
    ),
    Section(
        "family",
        lambda s: (((), s.sub(Family)),),
        lambda _k, x: {"family": [family_row(x)]},
        {"family": _whole},
    ),
    # PL-M11's research record, as `research_io.write_research` writes it
    Section(
        "research",
        lambda s: (((), s.sub(Research)),),
        lambda _k, r: {"research": [research_row(r)]},
        {"research": _whole},
    ),
    # PL-M14's corridors record, as `corridors_io.write_corridors` writes it
    Section(
        "corridors",
        lambda s: (((), s.sub(Corridors)),),
        lambda _k, c: {"corridors": [corridors_row(c)]},
        {"corridors": _whole},
    ),
    # PL-M14b's abroad record, as `abroad_io.write_abroad` writes it
    Section(
        "abroad",
        lambda s: (((), s.sub(Abroad)),),
        lambda _k, a: {"abroad": [abroad_row(a)]},
        {"abroad": _whole},
    ),
    # PL-M15's sit-downs record, as `sitdowns_io.write_sitdowns` writes it
    Section(
        "sitdowns",
        lambda s: (((), s.sub(Sitdowns)),),
        lambda _k, x: {"sitdowns": [sitdowns_row(x)]},
        {"sitdowns": _whole},
    ),
    # PL-M10c: the month's unpaid costs, as `books_io.write_books` writes them
    _items("unpaid_costs", "unpaid_cost", lambda s: _books(s).unpaid, lambda x: (x.kind, x.target)),
    _items(  # PL-M10c: colleague pairs, as `events_io.write_events` writes them
        "colleague_pairs",
        "colleague_pair",
        lambda s: s.sub(EventsState).colleagues,
        lambda x: x.key,
        lambda _k, p: {"colleague_pair": [pair_row(p)]},
    ),
    # PL-M16's influence record, as `influence_io.write_influence` writes it
    Section(
        "influence",
        lambda s: (((), s.sub(Influence)),),
        lambda _k, a: {"influence": [influence_row(a)]},
        {"influence": _whole},
    ),
    # PL-M19's legitimacy record, as `legitimacy_io.write_legitimacy` writes it
    Section(
        "legitimacy",
        lambda s: (((), s.sub(Legitimacy)),),
        lambda _k, g: {"legitimacy": [legitimacy_row(g)]},
        {"legitimacy": _whole},
    ),
)


# --- The cache and the sync -------------------------------------------------------------------


_UNKNOWN: Final = object()  # a group read from the database: its record is not known yet


@dataclass(frozen=True, slots=True, eq=False)
class Group:
    record: Any  # the state's record these rows encode (identity is what counts)
    rows: dict[str, Rows]  # table name -> its rows in this group


type RowCache = dict[str, dict[Key, Group]]  # section name -> group key -> group


def _encode(section: Section, key: Key, record: Any) -> dict[str, Rows]:
    out: dict[str, Rows] = {}
    for table, rows in section.encode(key, record).items():
        encoded = (row_of(table, r) for r in rows)
        out[table] = {key_of(table, r): r for r in encoded}
    return out


def encode_all(state: CoreState) -> RowCache:
    """Every current-state row of `state` (the reference's content, in the cache's shape)."""
    return {
        sec.name: {k: Group(r, _encode(sec, k, r)) for k, r in sec.groups(state)}
        for sec in SECTIONS
    }


def read_rows(session: Session) -> RowCache:
    """The save's current-state rows as stored, grouped as `sync` groups them."""
    cache: RowCache = {sec.name: {} for sec in SECTIONS}
    for sec in SECTIONS:
        for table, group_of in sec.group_of.items():
            t = _BY_NAME[table]
            for found in session.execute(select(*t.columns)):
                values = dict(found._mapping)
                row = tuple(values[c] for c in _COLS[table])
                gkey = group_of(values)
                group = cache[sec.name].get(gkey)
                if group is None:
                    group = cache[sec.name][gkey] = Group(_UNKNOWN, {})
                group.rows.setdefault(table, {})[key_of(table, row)] = row
    return cache


def stored_rows(cache: RowCache) -> dict[str, Rows]:
    """The cache flattened to table name -> rows (for comparisons with the database)."""
    out: dict[str, Rows] = {t.name: {} for t in TABLES}
    for groups in cache.values():
        for group in groups.values():
            for table, rows in group.rows.items():
                out[table].update(rows)
    return out


@dataclass
class _Changes:
    deletes: dict[Key, None]
    upserts: dict[Key, Row]  # rows to insert or update, by key

    @classmethod
    def empty(cls) -> _Changes:
        return cls({}, {})


@dataclass(frozen=True, slots=True)
class SyncStats:
    """What a sync wrote: rows deleted, updated and inserted, and groups encoded."""

    deleted: int
    updated: int
    inserted: int
    encoded: int


def _diff(old: Rows, new: Rows, changes: _Changes) -> None:
    for key, row in new.items():
        if old.get(key) != row:
            changes.upserts[key] = row
    for key in old:
        if key not in new:
            changes.deletes[key] = None


def sync(session: Session, state: CoreState, cache: RowCache) -> tuple[RowCache, SyncStats]:
    """Write `state`'s current-state rows over those in `cache` (the rows as committed);
    return the new cache, to keep once the transaction commits, and what was written."""
    changes = {t.name: _Changes.empty() for t in TABLES}
    stored = {t.name: _Stored() for t in TABLES}
    out: RowCache = {}
    encoded = 0
    for sec in SECTIONS:
        old = cache.get(sec.name, {})
        new: dict[Key, Group] = {}
        for gkey, record in sec.groups(state):
            prev = old.get(gkey)
            if prev is not None and prev.record is record:
                new[gkey] = prev
                continue
            rows = _encode(sec, gkey, record)
            encoded += 1
            new[gkey] = Group(record, rows)
            prev_rows = prev.rows if prev is not None else {}
            for table in sec.group_of:
                before = prev_rows.get(table, {})
                _diff(before, rows.get(table, {}), changes[table])
                stored[table].note(before)
        for gkey, prev in old.items():
            if gkey not in new:
                for table, gone in prev.rows.items():
                    _diff(gone, {}, changes[table])
                    stored[table].note(gone)
        out[sec.name] = new
    stats = _apply(session, changes, stored)
    return out, SyncStats(*stats, encoded)


class _Stored:
    """The committed rows a table's changes were diffed against: tells an update from an
    insert when a row moves between groups."""

    __slots__ = ("keys",)

    def __init__(self) -> None:
        self.keys: set[Key] = set()

    def note(self, rows: Rows) -> None:
        self.keys.update(rows)


def _where(t: Table) -> Any:
    return and_(*(t.c[k] == bindparam(f"k_{k}") for k in _PK[t.name]))


def _apply(
    session: Session, changes: dict[str, _Changes], stored: dict[str, _Stored]
) -> tuple[int, int, int]:
    deleted = updated = inserted = 0
    for t in reversed(TABLES):
        ch = changes[t.name]
        gone = [k for k in ch.deletes if k not in ch.upserts]
        if gone:
            pk = _PK[t.name]
            session.execute(
                delete(t).where(_where(t)),
                [dict(zip([f"k_{c}" for c in pk], k, strict=True)) for k in gone],
            )
            deleted += len(gone)
    for t in TABLES:
        ch, cols, pk = changes[t.name], _COLS[t.name], _PK[t.name]
        ups = [(k, r) for k, r in ch.upserts.items() if k in stored[t.name].keys]
        news = [r for k, r in ch.upserts.items() if k not in stored[t.name].keys]
        rest = [c for c in cols if c not in pk]
        if ups and rest:
            stmt = update(t).where(_where(t)).values({c: bindparam(f"v_{c}") for c in rest})
            params = []
            for key, row in ups:
                values = dict(zip(cols, row, strict=True))
                params.append(
                    {
                        **{f"k_{c}": v for c, v in zip(pk, key, strict=True)},
                        **{f"v_{c}": values[c] for c in rest},
                    }
                )
            session.execute(stmt, params)
            updated += len(ups)
        if news:
            session.execute(insert(t), [dict(zip(cols, r, strict=True)) for r in news])
            inserted += len(news)
    return deleted, updated, inserted

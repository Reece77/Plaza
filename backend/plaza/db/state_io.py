"""The save mapper: Plaza's tables <-> sim-core's `CoreState`, and a turn's writes
(TST ADR-0004). `tests/integration/test_saves.py` checks that a state read back from the
tables encodes exactly as the state that was written (SC-0003's mapper contract)."""

from __future__ import annotations

import json
from collections.abc import Iterable

from simcore.events.models import EventsState
from simcore.interfaces import Snapshot
from simcore.kernel.ledger import DEFAULT_CURRENCY, LedgerEntry
from simcore.kernel.log import LogItem
from simcore.kernel.money import Cents
from simcore.org.models import OrgState
from simcore.org.seat_models import LeadershipState
from simcore.state import CoreState, SaveMeta
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from plaza.db.abroad_io import load_abroad, write_abroad
from plaza.db.agency_io import load_agency, load_enforcement, write_agency
from plaza.db.automation_io import load_automation, write_automation
from plaza.db.books_io import load_books, write_books
from plaza.db.conflict_io import load_conflict, write_conflict
from plaza.db.corridors_io import load_corridors, write_corridors
from plaza.db.council_io import load_council, write_council
from plaza.db.events_io import load_events, write_events
from plaza.db.heat_io import load_heat, write_heat
from plaza.db.imports_io import load_imports, write_imports
from plaza.db.influence_io import load_influence, write_influence
from plaza.db.leader_io import load_family, load_leader, write_leader
from plaza.db.legitimacy_io import load_legitimacy, write_legitimacy
from plaza.db.logistics_io import load_logistics, write_logistics
from plaza.db.members_io import load_members, write_members
from plaza.db.models import (
    LedgerEntryRow,
    LedgerLineRow,
    OrganisationRow,
    SaveMetaRow,
    TurnLogRow,
    TurnSnapshotRow,
)
from plaza.db.org_io import load_structure, write_structure
from plaza.db.quality_io import load_quality, write_quality
from plaza.db.recruitment_io import clear_recruitment, load_recruitment, write_recruitment
from plaza.db.research_io import load_research, write_research
from plaza.db.rivals_io import load_rivals, write_rival_orgs, write_rivals
from plaza.db.rows import RowCache, SyncStats, sync
from plaza.db.sitdowns_io import load_sitdowns, write_sitdowns
from plaza.db.supply_io import load_supply, write_supply
from plaza.db.territory_io import load_territory, write_territory
from plaza.sim.abroad_state import Abroad
from plaza.sim.agency_state import AgencyState, Enforcement
from plaza.sim.automation.state import Automation
from plaza.sim.books import CLEAN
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
from plaza.sim.state import PLAYER_ORG_ID, CellLevels, Organisation, SaveInfo, new_state
from plaza.sim.supply_state import Supply
from plaza.sim.territory_state import Territory

META_ID = 1
_SIGN = 2**63  # SQLite integers are signed 64-bit; seeds are 0..2**64-1 (PT-M0)

type Balances = dict[tuple[int, str, str], Cents]


def seed_to_db(seed: int) -> int:
    return seed - _SIGN


def seed_from_db(value: int) -> int:
    return value + _SIGN


def insert_new(session: Session, state: CoreState, entries: Iterable[LedgerEntry]) -> None:
    meta, info, org = state.meta, state.sub(SaveInfo), state.sub(Organisation)
    session.add(
        SaveMetaRow(
            id=META_ID,
            name=meta.name,
            game=meta.game,
            master_seed=seed_to_db(meta.master_seed),
            start_year=meta.start_ym[0],
            start_month=meta.start_ym[1],
            start_turn=meta.start_turn,
            current_turn=state.turn,
            status=meta.status,
            scenario_id=info.scenario_id,
            difficulty=info.difficulty,
            ironman=info.ironman,
            campaign_turns=info.campaign_turns,
            ended_turn=info.ended_turn,
        )
    )
    session.add(
        OrganisationRow(
            id=org.id,
            name=org.name,
            leader_name=org.leader_name,
            background=org.background,
            is_player=org.id == PLAYER_ORG_ID,
        )
    )
    session.flush()
    write_people(session, state)
    write_entries(session, entries)


def write_people(session: Session, state: CoreState) -> None:
    """Rewrite the members, recruitment, structure and territory rows, and write the supply
    and logistics rows that changed (recruitment's rows point at
    people, so they go first and come back last): every current-state table but the save's."""
    clear_recruitment(session)
    write_members(session, state.sub(Members))
    write_recruitment(session, state.sub(Recruitment))
    write_structure(session, state.sub(OrgState), state.sub(LeadershipState), state.sub(CellLevels))
    write_territory(session, state.sub(Territory))  # PL-M3a
    write_supply(session, state.sub(Supply))  # PL-M3b: changed rows only
    write_books(session, state.sub(Books))  # PL-M4: changed rows only
    write_logistics(session, state.sub(Logistics))  # PL-M3c: changed rows only
    write_council(session, state.sub(Council))  # PL-M6: changed rows only
    write_heat(session, state.sub(Heat))  # PL-M5a: changed rows only
    write_agency(session, state.sub(AgencyState), state.sub(Enforcement))  # PL-M5b
    write_rivals(session, state.sub(Rivals))  # PL-M7a: changed rows only
    write_events(session, state.sub(EventsState), state.sub(EventNotes))  # PL-M8
    write_conflict(session, state.sub(Conflict))  # PL-M7b: changed rows only
    write_imports(session, state.sub(Imports))  # PL-M7c: changed rows only
    write_quality(session, state.sub(MarketQuality))  # PL-M7d: changed rows only
    write_automation(session, state.sub(Automation))  # PL-M17: the one row, when it changed
    write_influence(session, state.sub(Influence))  # PL-M16: the one row, when it changed
    write_leader(session, state.sub(Leader), state.sub(Family))  # PL-M18: one row each
    write_research(session, state.sub(Research))  # PL-M11: the one row, when it changed
    write_corridors(session, state.sub(Corridors))  # PL-M14: the one row, when it changed
    write_legitimacy(session, state.sub(Legitimacy))  # PL-M19: the one row, when it changed
    write_abroad(session, state.sub(Abroad))  # PL-M14b: the one row, when it changed
    write_sitdowns(session, state.sub(Sitdowns))  # PL-M15: the one row, when it changed


def write_log(session: Session, log_items: Iterable[LogItem]) -> None:
    session.add_all(
        TurnLogRow(
            turn=i.turn,
            entity_id=i.entity_id,
            kind=i.kind,
            message=i.message,
            template=i.template,
            params_json=json.dumps(list(i.params)),
            link_kind=i.link_kind,
            link_id=i.link_id,
            in_digest=i.in_digest,
        )
        for i in log_items
    )


def load_state(session: Session) -> CoreState:
    row = session.get(SaveMetaRow, META_ID)
    if row is None:
        raise LookupError("save has no save_meta row")
    org = session.get(OrganisationRow, PLAYER_ORG_ID)
    if org is None:
        raise LookupError("save has no player organisation")
    meta = SaveMeta(
        name=row.name,
        master_seed=seed_from_db(row.master_seed),
        game=row.game,
        start_ym=(row.start_year, row.start_month),
        start_turn=row.start_turn,
        status=row.status,
    )
    state = (
        new_state(meta)
        .with_turn(row.current_turn)
        .with_sub(
            SaveInfo(
                scenario_id=row.scenario_id,
                difficulty=row.difficulty,
                ironman=row.ironman,
                campaign_turns=row.campaign_turns,
                ended_turn=row.ended_turn,
            )
        )
        .with_sub(
            Organisation(
                id=org.id, name=org.name, leader_name=org.leader_name, background=org.background
            )
        )
        .with_sub(load_members(session))
        .with_sub(load_recruitment(session))
    )
    structure, leadership, levels = load_structure(session)
    state = state.with_sub(structure).with_sub(leadership).with_sub(levels)
    state = state.with_sub(load_territory(session))  # PL-M3a
    state = state.with_sub(load_supply(session))  # PL-M3b
    state = state.with_sub(load_books(session))  # PL-M4
    state = state.with_sub(load_logistics(session))  # PL-M3c
    state = state.with_sub(load_council(session))  # PL-M6
    state = state.with_sub(load_heat(session))  # PL-M5a
    state = state.with_sub(load_agency(session)).with_sub(load_enforcement(session))  # PL-M5b
    state = state.with_sub(load_rivals(session))  # PL-M7a
    state = state.with_sub(load_conflict(session))  # PL-M7b
    state = state.with_sub(load_imports(session))  # PL-M7c
    state = state.with_sub(load_quality(session))  # PL-M7d
    state = state.with_sub(load_automation(session))  # PL-M17
    state = state.with_sub(load_influence(session))  # PL-M16
    state = state.with_sub(load_leader(session)).with_sub(load_family(session))  # PL-M18
    state = state.with_sub(load_research(session))  # PL-M11
    state = state.with_sub(load_corridors(session))  # PL-M14
    state = state.with_sub(load_legitimacy(session))  # PL-M19
    state = state.with_sub(load_abroad(session))  # PL-M14b
    state = state.with_sub(load_sitdowns(session))  # PL-M15
    events, notes = load_events(session)  # PL-M8
    return state.with_sub(events).with_sub(notes)


def ledger_balances(session: Session) -> Balances:
    stmt = (
        select(
            LedgerEntryRow.entity_id,
            LedgerLineRow.account,
            LedgerLineRow.currency,
            func.sum(LedgerLineRow.amount_cents),
        )
        .join(LedgerEntryRow, LedgerLineRow.entry_id == LedgerEntryRow.id)
        .group_by(LedgerEntryRow.entity_id, LedgerLineRow.account, LedgerLineRow.currency)
    )
    return {
        (int(e), str(a), str(c)): int(total)
        for e, a, c, total in session.execute(stmt)
        if int(total)
    }


def write_entries(session: Session, entries: Iterable[LedgerEntry]) -> None:
    for entry in entries:
        row = LedgerEntryRow(
            turn=entry.turn,
            entity_id=entry.entity_id,
            book=entry.book or CLEAN,
            memo=entry.memo,
            link=entry.link,
        )
        session.add(row)
        session.flush()
        session.add_all(
            LedgerLineRow(
                entry_id=row.id,
                account=line.account,
                amount_cents=line.amount,
                currency=line.currency or DEFAULT_CURRENCY,
                dims_json=json.dumps(list(line.dims)),
            )
            for line in entry.lines
        )


def write_turn_full(
    session: Session,
    new_state: CoreState,
    entries: Iterable[LedgerEntry],
    log_items: Iterable[LogItem],
    snapshot: Snapshot | None,
) -> None:
    """A month written by the full rewrite: every current-state row replaced. Until PL-M3a.1
    this was every turn's write; it is kept as the reference `write_turn` is compared with
    (tests/integration/test_live_saves.py)."""
    write_rival_orgs(session, new_state.sub(Rivals))  # PL-M7a: the entries' entities first
    write_entries(session, entries)
    write_people(session, new_state)
    _write_month_end(session, new_state, log_items, snapshot)


def write_turn(
    session: Session,
    new_state: CoreState,
    entries: Iterable[LedgerEntry],
    log_items: Iterable[LogItem],
    snapshot: Snapshot | None,
    rows: RowCache,
) -> tuple[RowCache, SyncStats]:
    """A month written with only the current-state rows that changed since `rows` (the rows
    as committed; PL-M3a.1). Returns the rows to keep once the transaction commits."""
    write_rival_orgs(session, new_state.sub(Rivals))  # PL-M7a: the entries' entities first
    write_entries(session, entries)
    kept, stats = sync(session, new_state, rows)
    _write_month_end(session, new_state, log_items, snapshot)
    return kept, stats


def _write_month_end(
    session: Session,
    new_state: CoreState,
    log_items: Iterable[LogItem],
    snapshot: Snapshot | None,
) -> None:
    write_log(session, log_items)
    if snapshot is not None:
        session.add_all(
            TurnSnapshotRow(
                turn=snapshot.turn, entity_id=e.entity_id, kpis_json=json.dumps(dict(e.kpis))
            )
            for e in snapshot.entities
        )
    meta = session.get(SaveMetaRow, META_ID)
    assert meta is not None
    meta.current_turn = new_state.turn
    write_save_info(session, new_state)


def write_save_info(session: Session, state: CoreState) -> None:
    """The save row's status and campaign length (PL-M18: an action can change them, the
    choice at the campaign's end and dynasty mode)."""
    meta = session.get(SaveMetaRow, META_ID)
    assert meta is not None
    info = state.sub(SaveInfo)
    meta.status = state.meta.status
    meta.ended_turn = info.ended_turn
    meta.campaign_turns = info.campaign_turns

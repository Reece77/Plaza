"""Save files on `simcore_db`: create, list, open, and play a turn in one transaction
(TST ADR-0004; SC-0009). Adapted from Partner Track's `ptk/db/saves.py` at PT-M0.

One SQLite file per save (`<slug>.plaza.sqlite`), Plaza's own Alembic chain, one write lock
per save, and a periodic backup every `backups.every_turns` months after the turn commits.

The open save (PL-M3a.1; `plaza.db.live`): a save is read once, at `open_save` or at the first
turn or action, and the process keeps the state, ledger balances and current-state rows of its
last commit, checked against the file's stamp. What is kept is replaced only after a commit,
while the write lock is held, and dropped if the transaction raises (an action the rules refuse
wrote nothing, so it drops nothing: PL-M19c); any other commit to the file makes the next turn
read the save again. Turns and actions write only the rows that
changed (`plaza.db.rows`).
"""

from __future__ import annotations

import json
import re
import secrets
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Final

from simcore.kernel.calendar import format_turn
from simcore.kernel.errors import SimError
from simcore.kernel.ledger import apply_entries
from simcore.kernel.rng import MAX_SEED
from simcore.state import CoreState
from simcore.turn import TurnResult
from simcore_db import backup
from simcore_db.migrate import Migrator
from simcore_db.session import make_sessionmaker, shared_engine
from simcore_db.turns import SaveBusyError, SaveLocks, run_in_transaction
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from plaza.config import BACKEND_DIR, SQLITE_SYNC_ENV
from plaza.db import live
from plaza.db.models import (
    LedgerEntryRow,
    LedgerLineRow,
    OrganisationRow,
    SaveMetaRow,
    TurnSnapshotRow,
)
from plaza.db.presentation_io import (
    STANDARD,
    SaveStart,
    new_token,
    read_start,
    write_rival_shown,
    write_start,
)
from plaza.db.recruitment_io import append_action, next_seq
from plaza.db.rivals_io import write_rival_orgs
from plaza.db.rows import sync
from plaza.db.state_io import (
    META_ID,
    Balances,
    insert_new,
    ledger_balances,
    load_state,
    seed_from_db,
    write_entries,
    write_log,
    write_save_info,
    write_turn,
)
from plaza.sim.actions import Action, ActionResult, apply_action
from plaza.sim.books import cash, chart
from plaza.sim.corridors import live_data
from plaza.sim.data_models import GameData
from plaza.sim.decisions import Decisions
from plaza.sim.errors import InvalidSaveNameError, SaveExistsError, SaveNotFoundError
from plaza.sim.rivals_state import Rivals
from plaza.sim.setup import new_game
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.streams import rng_factory
from plaza.sim.turn import advance_turn

SAVE_SUFFIX: Final = ".plaza.sqlite"
MIGRATIONS_DIR: Final = BACKEND_DIR / "migrations"
MIGRATOR: Final = Migrator(
    MIGRATIONS_DIR,
    suffix=SAVE_SUFFIX,
    turn_sql="SELECT current_turn FROM save_meta",
    sync_env=SQLITE_SYNC_ENV,
)
LOCKS: Final = SaveLocks()
_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}$")


@dataclass(frozen=True, slots=True)
class SaveSummary:
    slug: str
    name: str
    org_name: str
    leader_name: str
    turn: int
    date_label: str
    status: str


@dataclass(frozen=True, slots=True)
class LineOut:
    turn: int
    book: str
    memo: str
    account: str
    amount_cents: int


def save_path(save_dir: Path, slug: str) -> Path:
    if not _SLUG_RE.match(slug):
        raise InvalidSaveNameError(
            f"save names use lower-case letters, digits and hyphens, got {slug!r}"
        )
    return save_dir / f"{slug}{SAVE_SUFFIX}"


def _sessions(path: Path) -> sessionmaker[Session]:
    return make_sessionmaker(shared_engine(path, SQLITE_SYNC_ENV))


def create_save(
    save_dir: Path,
    slug: str,
    *,
    org_name: str,
    leader_name: str,
    background: str,
    data: GameData,
    scenario_id: str | None = None,
    difficulty: str | None = None,
    ironman: bool = False,
    seed: int | None = None,
    leader_age: int | None = None,
    lean: str = "",
    family: str = "none",
    dynasty: bool = False,
) -> CoreState:
    path = save_path(save_dir, slug)
    if path.exists():
        raise SaveExistsError(f"a save named {slug!r} already exists")
    master_seed = secrets.randbelow(MAX_SEED + 1) if seed is None else seed
    game = new_game(
        name=slug,
        master_seed=master_seed,
        org_name=org_name,
        leader_name=leader_name,
        background=background,
        scenario_id=scenario_id or data.scenarios.default_scenario,
        difficulty=difficulty or data.scenarios.default_difficulty,
        ironman=ironman,
        data=data,
        leader_age=leader_age,
        lean=lean,  # PL-M18: the persona's lean, the family setting and the length
        family=family,
        dynasty=dynasty,
    )
    save_dir.mkdir(parents=True, exist_ok=True)
    MIGRATOR.upgrade_new(path)

    def persist(session: Session) -> None:
        insert_new(session, game.state, game.ledger_entries)
        # PL-M9d: how the save began, and the first month's rivals as the screen shows them
        write_start(session, SaveStart(STANDARD, 0, seed, master_seed, new_token()))
        write_rival_shown(session, game.state, live_data(game.state, data))

    run_in_transaction(_sessions(path), persist)
    live.forget(path)  # a new file at this path: nothing kept from an earlier one applies
    return game.state


def open_save(save_dir: Path, slug: str, keep: bool = True) -> Path:
    """The save's path, migrated to the current schema and (unless `keep` is False, for a read
    of a few rows: PL-M9d's guide on every screen) read into memory once."""
    path = save_path(save_dir, slug)
    if not path.is_file():
        raise SaveNotFoundError(f"no save named {slug!r}")
    backup.wait(path)
    MIGRATOR.ensure_current(path)
    if keep:
        _keep_open(path)
    return path


def _keep_open(path: Path) -> None:
    """Read the save into memory once, at open (PL-M3a.1), unless this process already keeps
    it as it is on disk. A save busy with a turn or an action is left to that writer.

    PL-M5b: the read runs without the write lock, and only keeping it takes the lock, for as
    long as a stamp check. Every API read opens the save, and a read holding the lock for a
    whole cold read (after a checkpoint changes the file's stamp) made a turn or an action
    arriving then fail with `save_busy` (409). The read is one SQLite read transaction, so it
    is a consistent state; it is kept only if the file's stamp is the same before the read and
    after it (no commit in between), and nothing is kept otherwise."""
    if live.recall(path) is not None:
        return
    before = live.stamp(path)
    with _sessions(path)() as session:
        opened = live.read(session)
    try:
        with LOCKS.exclusive(path):
            if live.recall(path) is None and live.stamp(path) == before:
                live.remember(path, opened)
    except SaveBusyError:
        pass


def session_for(path: Path) -> Session:
    """A read session on a save (the caller closes it: `with session_for(path) as s`)."""
    return _sessions(path)()


def read_state(path: Path) -> tuple[CoreState, Balances]:
    with _sessions(path)() as session:
        return load_state(session), ledger_balances(session)


def run_turn(path: Path, data: GameData, decisions: Decisions | None = None) -> TurnResult:
    """Play one month in one transaction (TST ADR-0004 section 4): from the state this
    process kept at its last commit to the save, else read from the save (`plaza.db.live`);
    only the rows that changed are written (`plaza.db.rows`). If anything raises, nothing of
    the month is written and what was kept is dropped."""

    def persist(session: Session) -> tuple[TurnResult, live.Live]:
        start = live.opened(session, kept)
        result = advance_turn(
            start.state,
            decisions or Decisions(),
            rng_factory(start.state.meta.master_seed),
            data,
            start.balances,
        )
        rows, stats = write_turn(
            session,
            result.new_state,
            result.ledger_entries,
            result.log_items,
            result.snapshot,
            start.rows,
        )
        write_rival_shown(session, result.new_state, live_data(result.new_state, data))  # PL-M9d
        return result, live.Live(
            result.new_state, live.normal_balances(result.balances), rows, stats
        )

    with LOCKS.exclusive(path):
        kept = live.recall(path)
        try:
            result, after = run_in_transaction(_sessions(path), persist)
        except BaseException:
            live.forget(path)
            raise
        live.remember(path, after)
    backups = data.balance.backups
    if result.new_state.turn % backups.every_turns == 0:
        backup.periodic_backup_in_background(
            path, result.new_state.turn, backups.keep_periodic, suffix=SAVE_SUFFIX
        )
    return result


def run_action(path: Path, data: GameData, action: Action) -> ActionResult:
    """Apply one immediate action in its own transaction (TST ADR-0014), from the kept state
    as `run_turn` does: apply, write the entries, the rows that changed and the log, and
    append the action to the log with the next sequence number. If anything raises, nothing
    is written and what was kept is dropped, unless the rules refused the action (PL-M19c): a
    `SimError` from `apply_action`, before the first write, leaves the save and what was kept
    as they were, under the stamp of the last commit."""
    refused = False

    def persist(session: Session) -> tuple[ActionResult, live.Live]:
        nonlocal refused
        start = live.opened(session, kept)
        state = start.state
        seq = next_seq(session)
        dirty_cash, _clean = cash(start.balances, PLAYER_ORG_ID)
        try:
            out = apply_action(
                state,
                action,
                data,
                rng_factory(state.meta.master_seed),
                seq,
                dirty_cash,
                balances=start.balances,
            )
        except SimError:
            refused = True
            raise
        write_rival_orgs(session, out.state.sub(Rivals))  # PL-M14: a region's rivals' stakes
        write_entries(session, out.entries)
        rows, stats = sync(session, out.state, start.rows)
        write_log(session, out.log)
        write_save_info(session, out.state)  # PL-M18: the campaign's end and length
        payload = {k: v for k, v in asdict(action).items() if k != "kind"}
        append_action(session, seq, state.turn, action.kind, payload)
        balances = apply_entries(start.balances, out.entries, chart(data))
        return out, live.Live(out.state, live.normal_balances(balances), rows, stats)

    with LOCKS.exclusive(path):
        kept = live.recall(path)
        try:
            out, after = run_in_transaction(_sessions(path), persist)
        except BaseException:
            if not refused:
                live.forget(path)
            raise
        live.remember(path, after)
    return out


def save_start(path: Path) -> SaveStart:
    """How the save began (PL-M9d): its start, handover month, seeds and token."""
    with _sessions(path)() as session:
        meta = session.get(SaveMetaRow, META_ID)
        assert meta is not None
        return read_start(session, seed_from_db(meta.master_seed))


def set_start(path: Path, start: SaveStart) -> None:
    """Record a scenario start's handover (PL-M9d), in its own transaction under the lock."""
    with LOCKS.exclusive(path):
        run_in_transaction(_sessions(path), lambda session: write_start(session, start))


def list_saves(save_dir: Path) -> list[SaveSummary]:
    out: list[SaveSummary] = []
    if not save_dir.is_dir():
        return out
    for path in sorted(save_dir.glob(f"*{SAVE_SUFFIX}")):
        with _sessions(path)() as session:
            meta = session.get(SaveMetaRow, META_ID)
            org = session.get(OrganisationRow, PLAYER_ORG_ID)
            if meta is None or org is None:
                continue
            start = (meta.start_year, meta.start_month)
            out.append(
                SaveSummary(
                    slug=backup.slug_of(path, SAVE_SUFFIX),
                    name=meta.name,
                    org_name=org.name,
                    leader_name=org.leader_name,
                    turn=meta.current_turn,
                    date_label=format_turn(meta.current_turn, start),
                    status=meta.status,
                )
            )
    return out


def snapshots(path: Path, entity_id: int = PLAYER_ORG_ID) -> list[tuple[int, dict[str, object]]]:
    with _sessions(path)() as session:
        rows = session.scalars(
            select(TurnSnapshotRow)
            .where(TurnSnapshotRow.entity_id == entity_id)
            .order_by(TurnSnapshotRow.turn)
        )
        return [(r.turn, json.loads(r.kpis_json)) for r in rows]


def account_lines(path: Path, account: str, entity_id: int = PLAYER_ORG_ID) -> list[LineOut]:
    """Every posted line on one account, oldest first (the Explain breakdown of a balance)."""
    with _sessions(path)() as session:
        rows = session.execute(
            select(LedgerEntryRow, LedgerLineRow)
            .join(LedgerLineRow, LedgerLineRow.entry_id == LedgerEntryRow.id)
            .where(LedgerEntryRow.entity_id == entity_id, LedgerLineRow.account == account)
            .order_by(LedgerEntryRow.turn, LedgerEntryRow.id, LedgerLineRow.id)
        )
        return [LineOut(e.turn, e.book, e.memo, ln.account, ln.amount_cents) for e, ln in rows]


def update_state(path: Path, change: Callable[[Session, CoreState], CoreState]) -> CoreState:
    """Change the save's current state outside a turn in its own transaction (PL-M8: the event
    service writes words after the turn commits), from the kept state as `run_action` does:
    `change` may also add rows of its own to the session; the state's changed rows are synced
    and the result kept. If anything raises, nothing is written and what was kept is dropped."""

    def persist(session: Session) -> tuple[CoreState, live.Live]:
        start = live.opened(session, kept)
        state = change(session, start.state)
        rows, stats = sync(session, state, start.rows)
        return state, live.Live(state, start.balances, rows, stats)

    with LOCKS.exclusive(path):
        kept = live.recall(path)
        try:
            state, after = run_in_transaction(_sessions(path), persist)
        except BaseException:
            live.forget(path)
            raise
        live.remember(path, after)
    return state

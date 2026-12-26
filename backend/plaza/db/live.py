"""The open save (PL-M3a.1 sub-task 3): a save is read once, then each turn and action runs
from the state kept in memory and writes back inside its own transaction. TST's pattern
(`tst/db/repository.py`, M6 sub-task 0, M7a and M8r), made Plaza's.

For each save path the process keeps what its last commit wrote: the state, the ledger
balances and the current-state rows (`plaza.db.rows`), with the save file's stamp (the size
and modification time of the file and of its WAL). The rules:

- What is kept is used only while the file's stamp is the one taken after that commit; any
  other commit (another process, a restored file) changes the stamp, and the save is read
  again.
- It is replaced only after the commit, while the save's write lock is still held and no
  connection is open, so no other write lands between the commit and the stamp (TST M8r).
- If the transaction raises, what was kept is dropped, so the next turn reads the save. An
  action the rules refuse, before anything is written, keeps it (PL-M19c).
- `PLAZA_STATE_CACHE_CHECK=1` reads the save anyway and fails on any difference from what
  was kept (on in the test suite: tests/conftest.py).
"""

from __future__ import annotations

import os
import threading
from collections import OrderedDict
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Final

from simcore.kernel.ledger import DEFAULT_CURRENCY
from simcore.state import CoreState, state_digest
from sqlalchemy.orm import Session

from plaza.db.rows import RowCache, SyncStats, read_rows, stored_rows
from plaza.db.state_io import Balances, ledger_balances, load_state

CHECK_ENV: Final = "PLAZA_STATE_CACHE_CHECK"
SAVES_KEPT: Final = 8  # tunable-exempt: open saves kept in memory, most recently used

type Stamp = tuple[int, int, int, int]


@dataclass(frozen=True, slots=True)
class Live:
    """A save as its last commit left it."""

    state: CoreState
    balances: Balances
    rows: RowCache
    stats: SyncStats | None = None  # what the commit wrote (None: read from the save)


_KEPT: OrderedDict[str, tuple[Stamp, Live]] = OrderedDict()
_GUARD = threading.Lock()


def _key(path: Path) -> str:
    return str(path.resolve())


def stamp(path: Path) -> Stamp:
    """The save file and its WAL as they are on disk: any commit changes one of them. An
    empty WAL counts as none (a reader's connection creates one; only a commit writes to it)."""
    main = path.stat()
    try:
        wal = path.with_name(path.name + "-wal").stat()
    except FileNotFoundError:
        return (main.st_size, main.st_mtime_ns, -1, -1)
    if wal.st_size == 0:
        return (main.st_size, main.st_mtime_ns, -1, -1)
    return (main.st_size, main.st_mtime_ns, wal.st_size, wal.st_mtime_ns)


def recall(path: Path) -> Live | None:
    """What the last commit through this process kept, if the file has not changed since.
    Call with the save's write lock held, before a connection is opened."""
    with _GUARD:
        entry = _KEPT.get(_key(path))
    if entry is None or not path.exists() or entry[0] != stamp(path):
        return None
    return entry[1]


def remember(path: Path, live: Live) -> None:
    """Keep `live` for `path`. Call after the commit, with the write lock still held and the
    session closed."""
    with _GUARD:
        _KEPT[_key(path)] = (stamp(path), live)
        _KEPT.move_to_end(_key(path))
        while len(_KEPT) > SAVES_KEPT:
            _KEPT.popitem(last=False)


def forget(path: Path) -> None:
    with _GUARD:
        _KEPT.pop(_key(path), None)


def normal_balances(balances: Mapping[tuple[int, str, str], int]) -> Balances:
    """Balances as `ledger_balances` reads them: no zero totals, the default currency named,
    sorted by (entity, account, currency)."""
    out: dict[tuple[int, str, str], int] = {}
    for (entity, account, currency), amount in balances.items():
        key = (entity, account, currency or DEFAULT_CURRENCY)
        out[key] = out.get(key, 0) + amount
    return {k: v for k, v in sorted(out.items()) if v}


def read(session: Session) -> Live:
    """The save as stored: state, balances and rows, read once."""
    return Live(load_state(session), ledger_balances(session), read_rows(session))


def opened(session: Session, kept: Live | None) -> Live:
    """What a turn or action starts from: `kept` if there is one (compared with the save
    under PLAZA_STATE_CACHE_CHECK=1), else the save as stored."""
    if kept is None:
        return read(session)
    if os.environ.get(CHECK_ENV) == "1":
        check(session, kept)
    return kept


class StaleStateError(RuntimeError):
    """What was kept differs from the save (only raised under PLAZA_STATE_CACHE_CHECK=1)."""


def check(session: Session, kept: Live) -> None:
    stored = read(session)
    if state_digest(stored.state) != state_digest(kept.state):
        raise StaleStateError("the kept state differs from the save")
    if list(stored.balances.items()) != list(kept.balances.items()):
        raise StaleStateError("the kept ledger balances differ from the save")
    if stored_rows(stored.rows) != stored_rows(kept.rows):
        raise StaleStateError("the kept rows differ from the save")


def last_stats(path: Path) -> SyncStats | None:
    """What the last commit through this process wrote to `path` (for tests and readings)."""
    with _GUARD:
        entry = _KEPT.get(_key(path))
    return None if entry is None else entry[1].stats

"""The presentation tables (PL-M9d sub-task 2): `rival_shown` and `save_start`.

`rival_shown` holds each month's rival record exactly as the Rivals screen shows it, built from
`plaza.sim.rivals_views` (bands, ranges and counts only; SC-0008) and written in the turn's own
transaction, so a crash keeps or loses it with the month. Neither table is part of `CoreState`:
no state digest, golden record or state cache reads them.
"""

from __future__ import annotations

import secrets
from dataclasses import dataclass

from simcore.state import CoreState
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from plaza.db.models import RivalShownRow, SaveStartRow
from plaza.db.state_io import seed_from_db, seed_to_db
from plaza.sim.data_models import GameData
from plaza.sim.rivals_views import rivals_view

START_ID = 1
STANDARD = "standard"


@dataclass(frozen=True, slots=True)
class SaveStart:
    start_id: str  # "standard" or a start's id
    handover_turn: int  # the first month the player plays
    seed_asked: int | None
    seed_used: int
    token: str  # "" for a save made before PL-M9d


@dataclass(frozen=True, slots=True)
class RivalShown:
    turn: int
    rival_id: int
    name: str
    status: str
    size_band: str
    strength_low: str
    strength_high: str
    plazas: int


def shown_rivals(state: CoreState, data: GameData) -> tuple[RivalShown, ...]:
    """This month's rival records, from the Rivals screen's own views."""
    return tuple(
        RivalShown(
            turn=state.turn,
            rival_id=v.id,
            name=v.name,
            status=v.status,
            size_band=v.size_band,
            strength_low=v.strength.low,
            strength_high=v.strength.high,
            plazas=len(v.plazas),
        )
        for v in rivals_view(state, data)
    )


def write_rival_shown(session: Session, state: CoreState, data: GameData) -> None:
    """This month's rows (replacing any already written for the month)."""
    session.execute(delete(RivalShownRow).where(RivalShownRow.turn == state.turn))
    for r in shown_rivals(state, data):
        session.add(
            RivalShownRow(
                turn=r.turn,
                rival_id=r.rival_id,
                name=r.name,
                status=r.status,
                size_band=r.size_band,
                strength_low=r.strength_low,
                strength_high=r.strength_high,
                plazas=r.plazas,
            )
        )


def read_rival_shown(session: Session) -> list[RivalShown]:
    rows = session.scalars(
        select(RivalShownRow).order_by(RivalShownRow.turn, RivalShownRow.rival_id)
    )
    return [
        RivalShown(r.turn, r.rival_id, r.name, r.status, r.size_band, r.strength_low,
                   r.strength_high, r.plazas)
        for r in rows
    ]  # fmt: skip


def write_start(session: Session, start: SaveStart) -> None:
    row = session.get(SaveStartRow, START_ID)
    if row is None:
        row = SaveStartRow(id=START_ID)
        session.add(row)
    row.start_id = start.start_id
    row.handover_turn = start.handover_turn
    row.seed_asked = None if start.seed_asked is None else seed_to_db(start.seed_asked)
    row.seed_used = seed_to_db(start.seed_used)
    row.token = start.token


def read_start(session: Session, master_seed: int) -> SaveStart:
    """The save's start; a save made before PL-M9d reads as a standard start with no token."""
    row = session.get(SaveStartRow, START_ID)
    if row is None:
        return SaveStart(STANDARD, 0, None, master_seed, "")
    asked = None if row.seed_asked is None else seed_from_db(row.seed_asked)
    return SaveStart(row.start_id, row.handover_turn, asked, seed_from_db(row.seed_used), row.token)


def new_token() -> str:
    """A fresh token for a new save file (not a game draw: the game's streams are untouched)."""
    return secrets.token_hex(8)

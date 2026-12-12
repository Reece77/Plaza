"""A save's stored history, read once for the Chronicle, the downfall page, statistics and the
achievement checks (PL-M9d). Only what the screens already show: KPI snapshots, the turn log in
the Inbox's words, the events' stored words, the rival record, the wars as the war page lists
them, and the start record. Read-only; nothing here writes the save.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from simcore.events.models import EventsState, GameEvent, Storyline
from simcore.kernel.calendar import MONTHS_PER_YEAR, format_turn
from simcore.state import CoreState
from simcore_db.turns import SaveBusyError
from sqlalchemy import select

from plaza.db import live, saves
from plaza.db.models import RivalHistoryRow, TurnLogRow
from plaza.db.presentation_io import RivalShown, SaveStart, read_rival_shown
from plaza.sim.conflict_state import Conflict, War
from plaza.sim.state import PLAYER_ORG_ID, Organisation, SaveInfo


@dataclass(frozen=True, slots=True)
class LogLine:
    id: int
    turn: int
    template: str
    params: dict[str, Any]
    link_kind: str | None
    link_id: int | None

    def text(self) -> str:
        """The line in the Inbox's words (`plaza.api.recruitment_api.render`)."""
        from plaza.api.recruitment_api import render

        return render(self.template, self.params) or ""


@dataclass(frozen=True, slots=True)
class RivalYear:
    """PL-M7a's December row for a rival: what older saves have instead of `rival_shown`."""

    org_id: int
    year: int
    name: str
    plazas: int
    members_band: str


@dataclass(frozen=True, slots=True)
class SaveRecord:
    slug: str
    start_ym: tuple[int, int]
    turn: int  # the save's current month (the next to play)
    status: str  # active, campaign_complete or game_over
    ended_turn: int | None
    difficulty: str
    org_name: str
    start: SaveStart
    snapshots: tuple[tuple[int, dict[str, Any]], ...]  # (turn, KPIs), oldest first
    logs: tuple[LogLine, ...]  # the player's templated lines, oldest first
    events: tuple[GameEvent, ...]  # the player's events (pending excluded), by id
    storylines: tuple[Storyline, ...]
    rivals: tuple[RivalShown, ...]
    rival_years: tuple[RivalYear, ...]
    wars: tuple[War, ...]  # every war the organisation is or was in

    def date(self, turn: int) -> str:
        return format_turn(turn, self.start_ym)

    def year_of(self, turn: int) -> int:
        return self.start_ym[0] + (self.start_ym[1] - 1 + turn) // MONTHS_PER_YEAR

    def month_of(self, turn: int) -> int:
        return (self.start_ym[1] - 1 + turn) % MONTHS_PER_YEAR + 1

    def turn_of(self, year: int, month: int) -> int:
        return (year - self.start_ym[0]) * MONTHS_PER_YEAR + month - self.start_ym[1]


def current_state(path: Path) -> CoreState:
    """The save's current state: what this process kept at its last commit (`plaza.db.live`,
    checked against the file's stamp), else a read of the save. A large save's cold read
    takes about a second, and the achievement check runs after every month."""
    try:
        with saves.LOCKS.exclusive(path):
            kept = live.recall(path)
    except SaveBusyError:
        kept = None
    return kept.state if kept is not None else saves.read_state(path)[0]


def read_record(path: Path, slug: str, state: CoreState | None = None) -> SaveRecord:
    """The save's record; `state` stands in for the save's state (the hidden-value test)."""
    if state is None:
        state = current_state(path)
    info = state.sub(SaveInfo)
    es = state.sub(EventsState)
    with saves.session_for(path) as session:
        rows = session.scalars(
            select(TurnLogRow)
            .where(TurnLogRow.entity_id == PLAYER_ORG_ID, TurnLogRow.template.is_not(None))
            .order_by(TurnLogRow.id)
        )
        logs = tuple(
            LogLine(
                r.id,
                r.turn,
                str(r.template),
                {str(k): v for k, v in json.loads(r.params_json)},
                r.link_kind,
                r.link_id,
            )
            for r in rows
        )
        rivals = tuple(read_rival_shown(session))
        years = tuple(
            RivalYear(h.org_id, h.year, h.name, h.plazas, h.members_band)
            for h in session.scalars(select(RivalHistoryRow))
            if h.org_id != PLAYER_ORG_ID
        )
    return SaveRecord(
        slug=slug,
        start_ym=state.meta.start_ym,
        turn=state.turn,
        status=state.meta.status,
        ended_turn=info.ended_turn,
        difficulty=info.difficulty,
        org_name=state.sub(Organisation).name,
        start=saves.save_start(path),
        snapshots=tuple(saves.snapshots(path)),
        logs=logs,
        events=tuple(
            e for e in es.events if e.entity_id == PLAYER_ORG_ID and e.status != "pending"
        ),
        storylines=tuple(s for s in es.storylines if s.entity_id == PLAYER_ORG_ID),
        rivals=rivals,
        rival_years=tuple(sorted(years, key=lambda y: (y.year, y.org_id))),
        wars=tuple(w for w in state.sub(Conflict).wars if w.side_of(PLAYER_ORG_ID) is not None),
    )

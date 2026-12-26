"""The events API (PL-M8 sub-task 11): the Inbox, an answer, texts, storylines and History.

Responses carry what the player sees: an event's words and choices, each choice described by
`plaza.sim.events_describe` (numbers only where the screens show numbers, else a direction),
the month's log lines in the inbox's words, the texts the event service wrote, and the
storylines' titles and summaries. No response carries a trigger's strength, a cap or a hidden
value (SC-0008).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Final, Literal

from fastapi import APIRouter
from pydantic import BaseModel
from simcore.events.effects import critical_open
from simcore.events.models import EventsState, GameEvent, Storyline
from simcore.kernel.calendar import MONTHS_PER_YEAR, format_turn
from simcore.state import CoreState
from sqlalchemy import select

from plaza import loader
from plaza.api.presentation_routes import EarnedOut, earned_now
from plaza.config import get_settings
from plaza.db import saves
from plaza.db.models import EventTextRow, TurnLogRow
from plaza.sim.data_models import GameData
from plaza.sim.errors import TextNotFoundError
from plaza.sim.events_actions import AnswerEvent
from plaza.sim.events_describe import choice_lines
from plaza.sim.state import PLAYER_ORG_ID

SEVERITY_ORDER: Final = {"critical": 0, "major": 1, "minor": 2}
# The API's names for the text kinds: the tip kind is called `tip` on the wire, so no schema or
# response names the informant machinery (the hidden-words guard, `test_api_people`).
TextKind = Literal[
    "field_report", "council_minutes", "tip", "year_end_report", "monthly_digest", "sitdown_report"
]
API_KIND: Final = {"informant_tip": "tip"}
STORED_KIND: Final = {v: k for k, v in API_KIND.items()}


class EventChoiceOut(BaseModel):
    key: str  # A, B or C
    label: str
    effects: list[str]  # each effect in the player's words
    do_nothing: bool


class GameEventOut(BaseModel):
    id: int
    turn: int
    date_label: str
    category: str
    severity: Literal["minor", "major", "critical"]
    status: Literal["pending", "open", "answered", "auto"]
    title: str
    body: str
    choices: list[EventChoiceOut]
    chosen: str | None  # the key taken (answered or auto)
    chosen_label: str | None
    storyline_id: int | None
    source: str  # who wrote the words: template, claude or mock


class LogLineOut(BaseModel):
    id: int
    kind: str
    text: str
    in_digest: bool = False  # PL-M17: an area owner's line, shown under the digest


class InboxOut(BaseModel):
    turn: int
    date_label: str
    critical_event_id: int | None  # Continue is refused while this waits
    unread: int  # events still to answer
    events: list[GameEventOut]
    lines: list[LogLineOut]  # last month's log in the inbox's words, owners' lines excepted
    digest_lines: list[LogLineOut] = []  # PL-M17: last month's lines from the area owners
    has_digest: bool = False  # PL-M17: a monthly digest for last month (getDigest)


class AnswerIn(BaseModel):
    choice: str


class AnswerOut(BaseModel):
    event: GameEventOut
    messages: list[str]
    achievements_earned: list[EarnedOut] = []  # PL-M9d: for a toast


class TextOut(BaseModel):
    id: int
    kind: str
    turn: int
    date_label: str
    title: str
    body: str
    source: str  # template, claude or mock


class TextsOut(BaseModel):
    texts: list[TextOut]


class StorylineOut(BaseModel):
    id: int
    key: str
    title: str
    summary: str
    step: int
    status: Literal["active", "ended"]
    started_label: str
    ended_label: str | None
    events: list[int]  # its events' ids, oldest first


class StorylinesOut(BaseModel):
    storylines: list[StorylineOut]


class HistoryEventsOut(BaseModel):
    year: int
    years: list[int]  # every year with an event or a text, oldest first
    events: list[GameEventOut]
    texts: list[TextOut]


def critical_event_id(state: CoreState) -> int | None:
    waiting = critical_open(state.sub(EventsState), PLAYER_ORG_ID)
    return waiting[0].id if waiting else None


def unread(state: CoreState) -> int:
    return sum(1 for e in state.sub(EventsState).open_events(PLAYER_ORG_ID) if e.status == "open")


def event_out(state: CoreState, data: GameData, e: GameEvent) -> GameEventOut:
    start = state.meta.start_ym
    chosen = e.choice(e.chosen) if e.chosen else None
    return GameEventOut(
        id=e.id,
        turn=e.turn,
        date_label=format_turn(e.turn, start),
        category=e.category,
        severity=e.severity,
        status=e.status,
        title=e.title,
        body=e.body,
        choices=[
            EventChoiceOut(
                key=c.key,
                label=c.label,
                effects=choice_lines(state, data, e, c),
                do_nothing=c.do_nothing,
            )
            for c in e.choices
        ],
        chosen=e.chosen,
        chosen_label=None if chosen is None else chosen.label,
        storyline_id=e.storyline_id,
        source=e.source,
    )


def _text_out(row: EventTextRow, start: tuple[int, int]) -> TextOut:
    return TextOut(
        id=row.id,
        kind=API_KIND.get(row.kind, row.kind),
        turn=row.turn,
        date_label=format_turn(row.turn, start),
        title=row.title,
        body=row.body,
        source=row.source,
    )


def _story_out(s: Storyline, es: EventsState, start: tuple[int, int]) -> StorylineOut:
    return StorylineOut(
        id=s.id,
        key=s.key,
        title=s.title,
        summary=s.summary,
        step=s.step,
        status="ended" if s.status == "ended" else "active",
        started_label=format_turn(s.started_turn, start),
        ended_label=None if s.ended_turn is None else format_turn(s.ended_turn, start),
        events=[e.id for e in es.events if e.storyline_id == s.id],
    )


def inbox_events(state: CoreState) -> list[GameEvent]:
    """This month's events and any still open: open first, then by severity and id."""
    es = state.sub(EventsState)
    shown = [
        e
        for e in es.events
        if e.entity_id == PLAYER_ORG_ID
        and e.status != "pending"
        and (e.turn == state.turn or e.status == "open")
    ]
    return sorted(shown, key=lambda e: (e.status != "open", SEVERITY_ORDER[e.severity], e.id))


def year_of(turn: int, start: tuple[int, int]) -> int:
    return start[0] + (start[1] - 1 + turn) // MONTHS_PER_YEAR


def _log_lines(path: Path, turn: int) -> list[LogLineOut]:
    from plaza.api.recruitment_api import render

    with saves.session_for(path) as session:
        rows = session.scalars(
            select(TurnLogRow)
            .where(TurnLogRow.turn == turn, TurnLogRow.entity_id == PLAYER_ORG_ID)
            .order_by(TurnLogRow.id)
        )
        out = []
        for r in rows:
            params = {str(k): v for k, v in json.loads(r.params_json)}
            text = render(r.template, params) or r.message
            if text:
                out.append(LogLineOut(id=r.id, kind=r.kind, text=text, in_digest=r.in_digest))
        return out


def register(errors: dict[int | str, dict[str, Any]]) -> APIRouter:
    router = APIRouter()

    def _open(slug: str) -> tuple[Path, CoreState, GameData]:
        path = saves.open_save(get_settings().resolved_save_dir(), slug)
        state, _balances = saves.read_state(path)
        return path, state, loader.data_for(state)

    @router.get(
        "/api/saves/{slug}/inbox",
        response_model=InboxOut,
        responses=errors,
        operation_id="getInbox",
    )
    def get_inbox(slug: str) -> InboxOut:
        """This month's events with their responses, and last month's log lines."""
        from plaza.sim.automation.state import Automation

        path, state, data = _open(slug)
        lines = _log_lines(path, state.turn - 1)
        return InboxOut(
            turn=state.turn,
            date_label=format_turn(state.turn, state.meta.start_ym),
            critical_event_id=critical_event_id(state),
            unread=unread(state),
            events=[event_out(state, data, e) for e in inbox_events(state)],
            lines=[x for x in lines if not x.in_digest],
            digest_lines=[x for x in lines if x.in_digest],
            has_digest=bool(state.sub(Automation).months_of(state.turn - 1)),
        )

    @router.post(
        "/api/saves/{slug}/events/{event_id}/answer",
        response_model=AnswerOut,
        responses=errors,
        operation_id="answerEvent",
    )
    def answer_event(slug: str, event_id: int, body: AnswerIn) -> AnswerOut:
        """Answer an open event with one of its choices, at once (TST ADR-0014)."""
        from plaza.api.recruitment_api import render

        path = saves.open_save(get_settings().resolved_save_dir(), slug)
        data = loader.game_data()
        out = saves.run_action(path, data, AnswerEvent(event_id, body.choice))
        event = out.state.sub(EventsState).event(event_id)
        assert event is not None
        messages = [render(i.template, dict(i.params)) for i in out.log]
        return AnswerOut(
            event=event_out(out.state, loader.data_for(out.state), event),
            messages=[m for m in messages if m is not None],
            achievements_earned=earned_now(path, slug),  # PL-M9d
        )

    @router.get(
        "/api/saves/{slug}/texts",
        response_model=TextsOut,
        responses=errors,
        operation_id="getTexts",
    )
    def get_texts(slug: str, kind: TextKind | None = None) -> TextsOut:
        """The written texts, newest first; `kind` narrows them."""
        path, state, _data = _open(slug)
        with saves.session_for(path) as session:
            stmt = select(EventTextRow).order_by(EventTextRow.turn.desc(), EventTextRow.id.desc())
            if kind is not None:
                stmt = stmt.where(EventTextRow.kind == STORED_KIND.get(kind, kind))
            rows = list(session.scalars(stmt))
            return TextsOut(texts=[_text_out(r, state.meta.start_ym) for r in rows])

    @router.get(
        "/api/saves/{slug}/texts/{text_id}",
        response_model=TextOut,
        responses=errors,
        operation_id="getText",
    )
    def get_text(slug: str, text_id: int) -> TextOut:
        path, state, _data = _open(slug)
        with saves.session_for(path) as session:
            row = session.get(EventTextRow, text_id)
            if row is None:
                raise TextNotFoundError(f"no text {text_id}")
            return _text_out(row, state.meta.start_ym)

    @router.get(
        "/api/saves/{slug}/storylines",
        response_model=StorylinesOut,
        responses=errors,
        operation_id="getStorylines",
    )
    def get_storylines(slug: str) -> StorylinesOut:
        """Every storyline, running ones first, then newest first."""
        _path, state, _data = _open(slug)
        es = state.sub(EventsState)
        stories = sorted(
            (s for s in es.storylines if s.entity_id == PLAYER_ORG_ID),
            key=lambda s: (s.status == "ended", -s.started_turn, -s.id),
        )
        return StorylinesOut(storylines=[_story_out(s, es, state.meta.start_ym) for s in stories])

    @router.get(
        "/api/saves/{slug}/history/events",
        response_model=HistoryEventsOut,
        responses=errors,
        operation_id="getEventHistory",
    )
    def get_event_history(slug: str, year: int | None = None) -> HistoryEventsOut:
        """A year's events (with the answers taken) and texts; the latest year by default."""
        path, state, data = _open(slug)
        start = state.meta.start_ym
        es = state.sub(EventsState)
        events = [e for e in es.events if e.entity_id == PLAYER_ORG_ID and e.status != "pending"]
        with saves.session_for(path) as session:
            rows = list(session.scalars(select(EventTextRow).order_by(EventTextRow.id)))
        years = sorted(
            {year_of(e.turn, start) for e in events} | {year_of(r.turn, start) for r in rows}
        )
        chosen = year if year is not None else (years[-1] if years else year_of(state.turn, start))
        return HistoryEventsOut(
            year=chosen,
            years=years,
            events=[event_out(state, data, e) for e in events if year_of(e.turn, start) == chosen],
            texts=[_text_out(r, start) for r in rows if year_of(r.turn, start) == chosen],
        )

    return router

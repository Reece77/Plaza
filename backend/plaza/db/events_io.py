"""The events mapper (PL-M8, schema v14): Plaza's `events` and `event_notes` sub-states <-> their
tables, and the event service's own tables (written texts and the LLM call log).

Each event, storyline and queued event is one row holding sim-core's canonical encoding of the
record (SC-0003), so a state read back encodes exactly as the one written. Rows are written only
when they change (PL-M3b's rule, through `supply_io`'s sync). The written texts and the call
log are not game state: the service writes them after the turn commits, and a replay copies
them, never calling an adapter.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from typing import Any, Final

from simcore.events.models import ColleaguePair, EventsState, GameEvent, QueuedEvent, Storyline
from simcore.state.codec import decode, encode
from sqlalchemy.orm import Session

from plaza.db.models import (
    Base,
    ColleaguePairRow,
    EventNotesRow,
    EventQueuedRow,
    EventRow,
    EventsMetaRow,
    EventStorylineRow,
)
from plaza.db.supply_io import _load, _sync
from plaza.sim.events_state import EventNotes

EVENTS_META_ID: Final = 1  # tunable-exempt: the single events_meta row

type Row = dict[str, Any]


def _json(record: object) -> str:
    return json.dumps(encode(record), sort_keys=True, separators=(",", ":"))


def meta_row(es: EventsState) -> Row:
    return {
        "id": EVENTS_META_ID,
        "next_event_id": es.next_event_id,
        "next_storyline_id": es.next_storyline_id,
        "next_queued_id": es.next_queued_id,
        "next_modifier_id": es.next_modifier_id,
    }


def event_row(e: GameEvent) -> Row:
    return {"id": e.id, "turn": e.turn, "status": e.status, "record_json": _json(e)}


def storyline_row(s: Storyline) -> Row:
    return {"id": s.id, "status": s.status, "record_json": _json(s)}


def queued_row(q: QueuedEvent) -> Row:
    return {"id": q.id, "done": q.done, "record_json": _json(q)}


def notes_row(n: EventNotes) -> Row:
    return {"id": EVENTS_META_ID, "record_json": _json(n)}


def tables(es: EventsState, notes: EventNotes) -> tuple[tuple[type[Base], Iterable[Row]], ...]:
    return (
        (EventsMetaRow, (meta_row(es),)),
        (EventRow, (event_row(e) for e in es.events)),
        (EventStorylineRow, (storyline_row(s) for s in es.storylines)),
        (EventQueuedRow, (queued_row(q) for q in es.queued)),
        (EventNotesRow, (notes_row(notes),)),
        (ColleaguePairRow, (pair_row(p) for p in es.colleagues)),  # PL-M10c
    )


def pair_row(p: ColleaguePair) -> Row:
    return {"a": p.a, "b": p.b, "value": p.value, "start": p.start, "since_turn": p.since_turn}


def write_events(session: Session, es: EventsState, notes: EventNotes) -> int:
    """Write both events sub-states, changed rows only. Returns the rows written."""
    if es.modifiers:
        raise ValueError("Plaza keeps no event modifiers (PL-M8)")
    return sum(_sync(session, model, rows) for model, rows in tables(es, notes))


def load_events(session: Session) -> tuple[EventsState, EventNotes]:
    meta = session.get(EventsMetaRow, EVENTS_META_ID)
    if meta is None:
        return EventsState(), EventNotes()  # a save made before PL-M8
    events = _load(
        session, EventRow, "id", lambda r: decode(GameEvent, json.loads(r["record_json"]))
    )
    stories = _load(
        session, EventStorylineRow, "id", lambda r: decode(Storyline, json.loads(r["record_json"]))
    )
    queued = _load(
        session, EventQueuedRow, "id", lambda r: decode(QueuedEvent, json.loads(r["record_json"]))
    )
    found = session.get(EventNotesRow, EVENTS_META_ID)
    notes = EventNotes() if found is None else decode(EventNotes, json.loads(found.record_json))
    pairs = _load(session, ColleaguePairRow, "a,b", lambda r: ColleaguePair(**r))  # PL-M10c
    es = EventsState(
        events=events,
        colleagues=pairs,
        storylines=stories,
        queued=queued,
        next_event_id=meta.next_event_id,
        next_storyline_id=meta.next_storyline_id,
        next_queued_id=meta.next_queued_id,
        next_modifier_id=meta.next_modifier_id,
    )
    return es, notes

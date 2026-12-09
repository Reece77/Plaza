"""The events mapper round-trips (PL-M8 sub-task 2): events, storylines, queued events and the
notes read back exactly, and only changed rows are written again."""

from __future__ import annotations

from simcore.events.models import (
    Effect,
    EventChoice,
    EventsState,
    GameEvent,
    QueuedEvent,
    Storyline,
    with_event,
    with_queued,
    with_storyline,
)
from simcore.state.codec import encode
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from plaza.db.events_io import load_events, write_events
from plaza.db.models import Base
from plaza.sim.events_state import EventNotes


def _state() -> tuple[EventsState, EventNotes]:
    es = EventsState()
    es = with_event(
        es,
        GameEvent(
            id=es.next_event_id,
            entity_id=1,
            turn=5,
            template_id="desertion_talk",
            category="members",
            severity="minor",
            trigger="desertion_talk",
            strength=0.33,
            person_ids=(4,),
            unit_id=2,
            cash_base_cents=1_000_000,
            status="open",
            title="A title",
            body="A body.",
            choices=(
                EventChoice("A", "Wait", do_nothing=True),
                EventChoice("B", "Pay", (Effect("cash", "organisation:1", -25.0),)),
            ),
            source="template",
        ),
    )
    es = with_storyline(
        es,
        Storyline(
            id=es.next_storyline_id,
            entity_id=1,
            key="investigation",
            title="The case",
            step=1,
            started_turn=5,
            summary="It began.",
            area="case:3",
            next_turn=9,
            next_template="investigation_progress",
        ),
    )
    es = with_queued(
        es,
        QueuedEvent(
            id=es.next_queued_id,
            entity_id=1,
            template_id="site_raided",
            due_turn=6,
            source_event_id=None,
            area="site:2",
            project_id=7,
        ),
    )
    notes = EventNotes(rival_bands=((2, 1), (3, 0)), last_turn=5).add_text(
        "year_end_report", 12, 2006
    )
    return es, notes


def test_events_round_trip_and_write_only_changes() -> None:
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    es, notes = _state()
    with Session(engine) as session:
        assert write_events(session, es, notes) > 0
        session.commit()
    with Session(engine) as session:
        again, notes_again = load_events(session)
        assert encode(again) == encode(es)
        assert notes_again == notes
        assert write_events(session, again, notes_again) == 0


def test_a_save_before_pl_m8_loads_empty() -> None:
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        es, notes = load_events(session)
    assert es == EventsState() and notes == EventNotes()

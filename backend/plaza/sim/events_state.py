"""Plaza's events sub-states (PL-M8 sub-task 2).

`events` is sim-core's `EventsState` as it stands (events, storylines, queued events; Plaza
uses no modifiers and no colleague pairs). `event_notes` is Plaza's own: the read-only text
requests the events phase queues for the event service (sub-task 8), and the little the
triggers remember between months (each rival's last shown size band, and how many months a
suspected member's reading has stayed below the line).

A subject's thing is named by its `area`, written `<kind>:<id>` (`site:3`, `route:2`,
`front:1`, `case:7`, `product:meth`, `supplier:4`, `target:route:2`); the director's names
turn it into words (`plaza.sim.events_world.PlazaWorld.item_name`).
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Final

from simcore.events.models import EMPTY_EVENTS

EVENTS_EMPTY: Final = EMPTY_EVENTS


@dataclass(frozen=True, slots=True)
class TextNote:
    """A read-only text the service is asked to write (TST 16.8): its kind, the month it was
    asked in, and what it is about (`ref_id`: a person for a tip, a year for the report)."""

    id: int
    kind: str
    turn: int
    ref_id: int | None = None
    ref: str = ""  # a subject in words' key, as an area (`case:7`), when it has one


@dataclass(frozen=True, slots=True)
class EventNotes:
    texts: tuple[TextNote, ...] = ()  # sorted by id
    next_text_id: int = 1
    rival_bands: tuple[tuple[int, int], ...] = ()  # (rival id, last shown size band), sorted
    clear_months: tuple[
        tuple[int, int], ...
    ] = ()  # (person id, months read below the line), sorted
    rival_rises: tuple[
        tuple[int, int], ...
    ] = ()  # (rival id, the last month its band rose), sorted
    last_turn: int | None = None  # the last month the events phase ran

    def text(self, text_id: int) -> TextNote | None:
        return next((t for t in self.texts if t.id == text_id), None)

    def add_text(
        self, kind: str, turn: int, ref_id: int | None = None, ref: str = ""
    ) -> EventNotes:
        note = TextNote(self.next_text_id, kind, turn, ref_id, ref)
        return replace(self, texts=(*self.texts, note), next_text_id=note.id + 1)

    def band_of(self, rival_id: int) -> int | None:
        return next((b for r, b in self.rival_bands if r == rival_id), None)

    def last_rise(self, rival_id: int) -> int | None:
        return next((t for r, t in self.rival_rises if r == rival_id), None)

    def months_clear(self, person_id: int) -> int:
        return next((q for p, q in self.clear_months if p == person_id), 0)

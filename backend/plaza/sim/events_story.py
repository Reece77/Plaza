"""The four storylines' running and endings (PL-M8 sub-task 6; TST 16.6).

sim-core runs a storyline's steps as templates chain (step 1 drawn by a trigger, step 2 queued
`next_after_turns` later). Plaza keeps a running storyline alive: each month the events phase
re-arms its progress step (`events.progress_months` ahead) unless an ending is due, so a thread
runs until the game's state ends it. Each ending is an offline template the engine chooses from
the state and queues by id (`queue_event`), whatever any LLM writes:

- **investigation** (a case, `area` `case:<id>`): the case reaches action (`investigation_action`),
  or closes, dropped or acquitted (`investigation_dropped`), by plea or conviction
  (`investigation_verdict`);
- **informant** (a member): PL-M5b reveals them (`informant_revealed`), they leave
  (`informant_gone`), or the head of security's reading stays below the line for
  `events.informant_clear_months` (`informant_cleared`);
- **succession** (the captured leader): the council names a successor (`succession_successor`)
  or the leader returns (`succession_returned`); a game with no successor ends instead;
- **rival_rise** (a rival): it collapses (`rival_collapsed`), it opens a war on the organisation
  (`rival_war`, PL-M8b), or its size band rises no further for `events.rival_peak_months`
  (`rival_peaked`).

A crisis's storyline (the leader's capture opens **succession**) starts even when
`events.max_storylines` are running: sim-core's director caps drawn storylines only. When it
leaves more than the cap running, the oldest running rival's rise ends that month as peaked
(`make_room`; Reece's decision at PL-M10, phase 4), the one thread that can end without a
state change.

Endings read shown values and the month's report only (Reece's decision on question 5).
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Final

from simcore.events.director import queue_event
from simcore.events.models import EventsState, Storyline, with_event, with_storyline
from simcore.kernel.log import LogItem
from simcore.state import CoreState

from plaza.sim.agency_state import Enforcement
from plaza.sim.cases import ACTION
from plaza.sim.conflict_state import Conflict
from plaza.sim.data_models import GameData
from plaza.sim.events_state import EventNotes
from plaza.sim.members import Members
from plaza.sim.rivals_state import Rivals
from plaza.sim.state import PLAYER_ORG_ID

PROGRESS: Final = {
    "investigation": "investigation_progress",
    "informant": "informant_progress",
    "succession": "succession_progress",
    "rival_rise": "rival_rise_progress",
}
ENDING_KEY: Final = {
    "investigation_dropped": "investigation",
    "investigation_action": "investigation",
    "investigation_verdict": "investigation",
    "informant_revealed": "informant",
    "informant_cleared": "informant",
    "informant_gone": "informant",
    "succession_successor": "succession",
    "succession_returned": "succession",
    "rival_peaked": "rival_rise",
    "rival_collapsed": "rival_rise",
    "rival_war": "rival_rise",
}
CLEARED_OUTCOMES: Final = frozenset({"dropped", "acquitted"})


@dataclass(frozen=True, slots=True)
class Endings:
    """The month's queued endings: (storyline id, template id), in storyline order."""

    es: EventsState
    ended: tuple[tuple[int, str], ...] = ()


def _kinds(logs: tuple[LogItem, ...]) -> frozenset[str]:
    return frozenset(i.kind for i in logs)


def _went_to_war(state: CoreState, rival_id: int) -> bool:
    """The rival opened a war on the organisation this month (from the conflict sub-state: a
    rival's war opens in its December council without a report line)."""
    return any(
        w.attacker == rival_id and w.defender == PLAYER_ORG_ID and w.opened_turn == state.turn
        for w in state.sub(Conflict).wars
    )


def ending_for(
    story: Storyline,
    state: CoreState,
    data: GameData,
    notes: EventNotes,
    logs: tuple[LogItem, ...],
) -> str | None:
    """The ending template due for a running storyline this month, or None."""
    turn = state.turn
    if story.key == "investigation" and story.area and story.area.startswith("case:"):
        pc = state.sub(Enforcement).case(int(story.area.partition(":")[2]))
        if pc is None:
            return "investigation_dropped"
        if not pc.open:
            return (
                "investigation_dropped"
                if pc.case.outcome in CLEARED_OUTCOMES
                else "investigation_verdict"
            )
        if pc.case.stage_index >= ACTION:
            return "investigation_action"
        return None
    if story.key == "informant" and story.person_ids:
        pid = story.person_ids[0]
        enf = state.sub(Enforcement)
        if pid in enf.revealed:
            return "informant_revealed"
        if pid not in state.sub(Members).active_ids(PLAYER_ORG_ID):
            return "informant_gone"
        if notes.months_clear(pid) >= data.balance.events.informant_clear_months:
            return "informant_cleared"
        return None
    if story.key == "succession":
        kinds = _kinds(logs)
        if "successor_chosen" in kinds:
            return "succession_successor"
        if kinds & {"leader_released", "player_restored"}:
            return "succession_returned"
        return None
    if story.key == "rival_rise" and story.party_id is not None:
        rival = state.sub(Rivals).rival(story.party_id)
        if rival is None or not rival.active:
            return "rival_collapsed"
        if _went_to_war(state, story.party_id):
            return "rival_war"
        last = notes.last_rise(story.party_id)
        since = story.started_turn - 1 if last is None else last
        if turn - since >= data.balance.events.rival_peak_months:
            return "rival_peaked"
    return None


def queue_endings(
    es: EventsState,
    state: CoreState,
    data: GameData,
    notes: EventNotes,
    logs: tuple[LogItem, ...],
) -> Endings:
    """Before the director runs: queue each due ending for next month and stop the
    storyline's steps (its `next_template` cleared, so answering the ending closes it)."""
    ended: list[tuple[int, str]] = []
    for story in es.storylines:
        if story.entity_id != PLAYER_ORG_ID or story.status != "active":
            continue
        template_id = ending_for(story, state, data, notes, logs)
        if template_id is None:
            continue
        es = with_storyline(es, replace(story, next_template=None, next_turn=None))
        es = queue_event(
            es,
            PLAYER_ORG_ID,
            template_id,
            state.turn + 1,
            person_ids=story.person_ids,
            unit_id=story.unit_id,
            party_id=story.party_id,
            project_id=story.project_id,
            area=story.area,
        )
        ended.append((story.id, template_id))
    return Endings(es, tuple(ended))


QUIET_ENDINGS: Final = {"rival_rise": "rival_peaked"}  # storylines a crisis may close early


def make_room(es: EventsState, turn: int, data: GameData) -> EventsState:
    """After the director: while more than `events.max_storylines` of the organisation's
    storylines run (a crisis opened one past the cap), end the oldest that can end quietly this
    month and queue its ending for next month, as a standalone event."""
    cap = data.balance.events.max_storylines
    while True:
        active = [s for s in es.storylines if s.entity_id == PLAYER_ORG_ID and s.status == "active"]
        quiet = sorted(
            (s for s in active if s.key in QUIET_ENDINGS), key=lambda s: (s.started_turn, s.id)
        )
        if len(active) <= cap or not quiet:
            return es
        story = quiet[0]
        es = with_storyline(
            es, replace(story, next_template=None, next_turn=None, status="ended", ended_turn=turn)
        )
        es = queue_event(
            es,
            PLAYER_ORG_ID,
            QUIET_ENDINGS[story.key],
            turn + 1,
            person_ids=story.person_ids,
            unit_id=story.unit_id,
            party_id=story.party_id,
            project_id=story.project_id,
            area=story.area,
        )


def after_director(
    es: EventsState, first_new_id: int, ended: tuple[tuple[int, str], ...], turn: int, months: int
) -> EventsState:
    """After the director: tie each ending event to its storyline, and re-arm the progress
    step of every running storyline whose step was just queued (not one that is ending)."""
    by_template = {template_id: story_id for story_id, template_id in ended}
    for event in es.events:
        if event.id >= first_new_id and event.storyline_id is None:
            story_id = by_template.get(event.template_id)
            if story_id is not None:
                es = with_event(es, replace(event, storyline_id=story_id))
    ending = {story_id for story_id, _ in ended}
    for story in es.storylines:
        if (
            story.entity_id == PLAYER_ORG_ID
            and story.status == "active"
            and story.id not in ending
            and story.next_template is None
            and story.key in PROGRESS
        ):
            es = with_storyline(
                es,
                replace(story, next_template=PROGRESS[story.key], next_turn=turn + 1 + months),
            )
    return es


def update_notes(
    notes: EventNotes,
    es: EventsState,
    state: CoreState,
    data: GameData,
    bands: tuple[tuple[int, int], ...],
) -> EventNotes:
    """What the triggers remember for next month: each rival's band and when it last rose,
    and how long each suspected member in an informant storyline has read below the line."""
    turn = state.turn
    old = dict(notes.rival_bands)
    rises = dict(notes.rival_rises)
    for rid, band in bands:
        if rid in old and band > old[rid]:
            rises[rid] = turn
    line = data.balance.events.trigger["suspected_informant"].at_least or 0
    enf = state.sub(Enforcement)
    clear: dict[int, int] = {}
    for story in es.storylines:
        if story.key == "informant" and story.status == "active" and story.person_ids:
            pid = story.person_ids[0]
            reading = enf.suspicion(pid)
            low = reading is None or reading.low < line
            clear[pid] = notes.months_clear(pid) + 1 if low else 0
    return replace(
        notes,
        rival_bands=tuple(sorted(bands)),
        rival_rises=tuple(sorted(rises.items())),
        clear_months=tuple(sorted(clear.items())),
        last_turn=turn,
    )

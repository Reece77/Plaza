"""The month's text requests (PL-M8 sub-task 8; TST 16.8): which read-only texts the event
service is asked to write after the turn commits. Each is a `TextNote` in `EventNotes`, landing
next month; its words come from the active adapter or the offline template in `texts.yaml`.

- **field report**: a month with a named shipment result or a raid, or a month the organisation
  is at war (PL-M8b: PL-M7b's `war_report` lines, as `war_lines`);
- **council minutes**: after the December meeting (landing in `texts.minutes_month`), and the
  month after a removal vote or a split;
- **informant tip**: a suspicion reading that rose to the trigger's line this month, or a new
  case; at most `texts.tips_per_month`;
- **year-end report**: in the month before `texts.year_end_month`, for the year just ending.

No draw, and shown values only.
"""

from __future__ import annotations

from typing import Final

from simcore.kernel.calendar import turn_to_ym
from simcore.kernel.log import LogItem
from simcore.state import CoreState

from plaza.sim.agency_state import Enforcement
from plaza.sim.conflict_data import BP
from plaza.sim.conflict_state import Conflict
from plaza.sim.council_state import Council
from plaza.sim.data_models import GameData
from plaza.sim.events_state import EventNotes
from plaza.sim.rivals_state import Rivals
from plaza.sim.state import PLAYER_ORG_ID

FIELD_KINDS: Final = frozenset({"shipment_result", "site_raided"})
MONTHS_PER_YEAR: Final = 12  # tunable-exempt: calendar
DECEMBER: Final = 12  # tunable-exempt: calendar


LOSS_WORDS: Final = ("none", "light", "heavy", "severe")


def loss_band(lost: int, starting: int, bands: tuple[int, int]) -> str:
    """The organisation's war losses as a word: none, then by share of its starting members."""
    if lost <= 0:
        return LOSS_WORDS[0]
    share = BP if starting <= 0 else lost * BP // starting
    return LOSS_WORDS[1 + sum(1 for line in bands if share >= line)]


def war_lines(state: CoreState, data: GameData, logs: tuple[LogItem, ...]) -> list[str]:
    """One line per war of the organisation's this month (PL-M7b's `war_report`): the fronts
    that moved, held and changed hands, and the organisation's losses as a band."""
    conflict, rivals = state.sub(Conflict), state.sub(Rivals)
    out = []
    for item in logs:
        war = None if item.kind != "war_report" else conflict.war(item.link_id or 0)
        side = None if war is None else war.side_of(PLAYER_ORG_ID)
        if war is None or side is None:
            continue
        params = dict(item.params)
        rival = rivals.rival(war.other(PLAYER_ORG_ID))
        name = "a rival" if rival is None else rival.name
        totals = war.totals(side)
        band = loss_band(
            totals.members_lost, totals.starting_members, data.balance.events.texts.war_loss_bands
        )
        out.append(
            f"the war with {name}: {params.get('moved', 0)} fronts moved, "
            f"{params.get('held', 0)} held, {params.get('changed', 0)} changed hands; "
            f"losses {band}"
        )
    return out


def queue_texts(
    notes: EventNotes,
    state: CoreState,
    data: GameData,
    logs: tuple[LogItem, ...],
    start: CoreState | None,
) -> EventNotes:
    terms = data.balance.events.texts
    turn = state.turn
    lands = turn + 1
    year, month = turn_to_ym(turn, state.meta.start_ym)
    kinds = {i.kind for i in logs}
    if kinds & FIELD_KINDS or war_lines(state, data, logs):
        notes = notes.add_text("field_report", lands)
    resolved = [c for c in state.sub(Council).challenges if c.resolved_turn == turn]
    next_month = month % MONTHS_PER_YEAR + 1
    if (month == DECEMBER and next_month == terms.minutes_month) or resolved:
        notes = notes.add_text("council_minutes", lands)
    tips = 0
    line = data.balance.events.trigger["suspected_informant"].at_least or 0
    before = (
        {} if start is None else {s.person_id: s.low for s in start.sub(Enforcement).suspicions}
    )
    for s in state.sub(Enforcement).suspicions:
        if tips >= terms.tips_per_month:
            break
        if s.turn == turn and s.low >= line and before.get(s.person_id, -1) < line:
            notes = notes.add_text("informant_tip", lands, s.person_id)
            tips += 1
    for item in logs:
        if tips >= terms.tips_per_month:
            break
        if item.kind == "case_discovered" and item.link_id is not None:
            notes = notes.add_text("informant_tip", lands, None, f"case:{item.link_id}")
            tips += 1
    from plaza.sim.automation.state import Automation  # PL-M17: the month's digest

    if state.sub(Automation).months_of(turn):
        notes = notes.add_text("monthly_digest", lands)
    from plaza.sim.sitdowns.state import Sitdowns  # PL-M15: how each sit-down ended

    for r in state.sub(Sitdowns).results:
        if r.turn == turn:
            notes = notes.add_text("sitdown_report", lands, r.id)
    if next_month == terms.year_end_month:
        ended = year if month == DECEMBER else year - 1
        notes = notes.add_text("year_end_report", lands, ended)
    return notes

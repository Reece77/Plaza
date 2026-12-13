"""PL-M10 phase 4: whatever storylines run, `make_room` leaves at most `max_storylines` running
unless none left can end quietly; it ends only quiet ones, oldest first, and queues one ending
for each, next month."""

from __future__ import annotations

from hypothesis import given
from hypothesis import strategies as st
from simcore.events.models import EventsState, Storyline, with_storyline

from plaza.loader import load_game_data
from plaza.sim.data_models import GameData
from plaza.sim.events_story import QUIET_ENDINGS, make_room
from plaza.sim.state import PLAYER_ORG_ID
from tests.conftest import DATA_DIR

DATA: GameData = load_game_data(DATA_DIR)
KEYS = ("investigation", "informant", "succession", "rival_rise")
TURN = 60


@given(st.lists(st.tuples(st.sampled_from(KEYS), st.integers(0, TURN)), max_size=6))
def test_make_room_holds_the_cap_with_quiet_endings_only(rows: list[tuple[str, int]]) -> None:
    es = EventsState()
    for i, (key, started) in enumerate(rows, start=1):
        story = Storyline(
            id=i, entity_id=PLAYER_ORG_ID, key=key, title="t", step=1,
            started_turn=started, summary="s", party_id=i, next_template="x",
        )  # fmt: skip
        es = with_storyline(es, story)
    out = make_room(es, TURN, DATA)
    cap = DATA.balance.events.max_storylines
    running = [s for s in out.storylines if s.status == "active"]
    ended = [s for s in out.storylines if s.status == "ended"]
    assert len(running) <= cap or not any(s.key in QUIET_ENDINGS for s in running)
    assert all(s.key in QUIET_ENDINGS and s.ended_turn == TURN for s in ended)
    assert len(out.queued) == len(ended) and all(q.due_turn == TURN + 1 for q in out.queued)
    # oldest first: no running quiet storyline started before an ended one
    if ended:
        last = max((s.started_turn, s.id) for s in ended)
        assert all((s.started_turn, s.id) > last for s in running if s.key in QUIET_ENDINGS)

"""PL-M15 sub-task 8 and criterion 6: what the player and a prompt see of a sit-down, the
Explain notes, and the hidden values that reach neither."""

from __future__ import annotations

from dataclasses import asdict, replace

import pytest
from simcore.kernel.hidden import check_public, registered_views
from simcore.state import CoreState

from plaza.events.context import NO_LEDGER, text_prompt
from plaza.sim.data_models import GameData
from plaza.sim.events_state import TextNote
from plaza.sim.imports import next_offers
from plaza.sim.imports_state import Imports
from plaza.sim.imports_views import explain_landed_cost
from plaza.sim.logistics_state import Logistics
from plaza.sim.logistics_views import explain_cost
from plaza.sim.sitdowns.state import ABOUT, Sitdown, Sitdowns
from plaza.sim.sitdowns.views import ABOUT_LABELS, MOODS, SitDownView, sitdowns_view, step_text
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.streams import rng_factory
from tests.sitdown_support import (
    ANY,
    NONE,
    current,
    first_supplier,
    leave,
    rig,
    sit,
    talk,
    with_toll,
)
from tests.support import started
from tests.unit.test_conflict import at_war


def seen(state: CoreState, data: GameData) -> dict[str, object]:
    return asdict(sitdowns_view(state, data))


def test_the_view_is_registered_and_carries_nothing_hidden(data: GameData) -> None:
    assert registered_views()[SitDownView] is Sitdown
    state = started(data)
    check_public(sitdowns_view(state, data))
    check_public(sitdowns_view(sit(state, data, "supplier", first_supplier(state)), data))


def test_the_screen_is_the_same_whatever_the_hidden_draws(data: GameData) -> None:
    """The bar, patience, chances and receptiveness re-drawn: the view does not move."""
    state = started(data)
    state = rig(sit(state, data, "supplier", first_supplier(state)), bar_bp=9_000, patience=4)
    state = talk(state, data, "press", ask=0)
    s = current(state)
    base = seen(state, data)
    for bar, patience, chances, receptive in ((1, 1, (1,) * 4, 0.7), (9_999, 9, (9_000,) * 4, 1.3)):
        draws = tuple(receptive for _ in s.talk.hidden.receptiveness)
        redrawn = replace(s.talk, hidden=replace(s.talk.hidden, receptiveness=draws, skill=0.8))
        other = rig(state, bar_bp=bar, patience=patience, chances_bp=chances, talk=redrawn)
        assert seen(other, data) == base


def test_the_mood_reads_the_players_own_refusals(data: GameData) -> None:
    state = started(data)
    state = rig(sit(state, data, "supplier", first_supplier(state)), bar_bp=NONE, patience=9)
    assert current_mood(state, data) == MOODS[0]
    state = talk(state, data, "press")
    assert current_mood(state, data) == MOODS[1]
    state = rig(state, chances_bp=(0, 0, 0, 0))
    if len(current(state).talk.prompts) > 2:
        state = talk(state, data, ask=2)
        assert current_mood(state, data) == MOODS[2]


def current_mood(state: CoreState, data: GameData) -> str:
    view = sitdowns_view(state, data).current
    assert view is not None
    return view.mood


def test_who_can_be_sat_down_with_and_why_not(data: GameData) -> None:
    state = started(data)
    sid = first_supplier(state)
    rows = {(c.about, c.subject_id): c for c in sitdowns_view(state, data).counterparts}
    assert rows[("supplier", sid)].open and rows[("supplier", sid)].energy == 10
    state = leave(sit(state, data, "supplier", sid), data)
    rows = {(c.about, c.subject_id): c for c in sitdowns_view(state, data).counterparts}
    assert rows[("supplier", sid)].why_not == "will sit down again from Jul 2006"
    assert sitdowns_view(state, data).results[0].text == "It ended with nothing agreed."


def test_every_kind_has_its_words(data: GameData) -> None:
    assert set(ABOUT_LABELS) == set(ABOUT)
    said = [step_text(a, data.balance.sitdowns.table(a).values[1]) for a in ABOUT]
    assert said == [
        "A truce of 12 months",
        "6% off the price",
        "8% off the price",
        "30% off the toll",
        "Support of +0.30 in the vote",
    ]


# --- Explain --------------------------------------------------------------------------------------


def test_explain_names_an_agreed_toll(data: GameData) -> None:
    state, rid = with_toll(started(data), data)
    agreed = leave(talk(rig(sit(state, data, "toll", rid), bar_bp=ANY), data, ask=1), data)
    notes = [
        (n.label, n.value)
        for r in agreed.sub(Logistics).routes
        for n in explain_cost(agreed, data, r.route_id).notes
        if n.label.startswith("Agreed with")
    ]
    assert notes and all(v == 3000 for _label, v in notes)
    plain = [
        n.label
        for r in state.sub(Logistics).routes
        for n in explain_cost(state, data, r.route_id).notes
    ]
    assert not any(label.startswith("Agreed with") for label in plain)


def test_explain_names_a_producers_agreed_price(data: GameData) -> None:
    state = started(data)
    offers = next_offers(state, rng_factory(7), data)
    pid = offers[0].producer_id
    state = leave(talk(rig(sit(state, data, "producer", pid), bar_bp=ANY), data, ask=1), data)
    offers = next_offers(state, rng_factory(7), data)
    state = replace(state.with_sub(replace(state.sub(Imports), offers=offers)), turn=1)
    lane = data.catalogue.import_lanes[0]
    plaza = next(p for p in data.world.plazas if p.key == lane.plazas[0])
    notes = explain_landed_cost(state, data, pid, lane.key, plaza.id).notes
    assert [n.value for n in notes if n.label.startswith("Agreed with")] == [800]


# --- the report -----------------------------------------------------------------------------------


@pytest.mark.parametrize("bar", [ANY, NONE])
def test_the_report_says_how_it_ended_and_nothing_hidden(data: GameData, bar: int) -> None:
    state, war = at_war(data)
    rid = war.other(PLAYER_ORG_ID)
    opened = rig(sit(state, data, "truce", rid), bar_bp=bar, patience=2, chances_bp=(5_000,) * 4)
    ended = talk(opened, data, ask=3)
    if ended.sub(Sitdowns).current is not None:
        ended = leave(ended, data)
    note = TextNote(1, "sitdown_report", ended.turn + 1, ended.sub(Sitdowns).results[-1].id, "")
    built = text_prompt(note, replace(ended, turn=ended.turn + 1), data, (), NO_LEDGER)
    body, user = built.prompt.fallback, built.prompt.user
    assert ("a truce of 24 months" in body) == (bar == ANY)
    assert ("They left the table" in body) == (bar == NONE)
    assert current(opened).name in built.names and current(opened).name in body
    for word in ("chance", "patience", "bar", "goodwill", "mood", "%"):
        assert word not in user.lower().replace("barr", "")

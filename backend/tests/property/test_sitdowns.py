"""PL-M15 criterion 5: whatever the leader says and asks for, goodwill stays within its step, no
term leaves its table, patience never rises, a sit-down always ends, and no money moves."""

from __future__ import annotations

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from simcore.kernel.errors import SimError
from simcore.state import CoreState
from simcore.state.codec import decode, encode

from plaza.sim.data_models import GameData
from plaza.sim.sitdowns.actions import CloseSitdown, OpenSitdown, SitdownRound
from plaza.sim.sitdowns.config import MOVES
from plaza.sim.sitdowns.engine import goodwill_bp
from plaza.sim.sitdowns.state import Sitdowns
from plaza.sim.state import PLAYER_ORG_ID
from tests.sitdown_support import act, first_producer, first_supplier, with_toll
from tests.support import started
from tests.unit.test_conflict import at_war

ROUND = st.builds(
    SitdownRound,
    st.lists(st.sampled_from([*MOVES, "shout"]), max_size=3).map(tuple),
    st.one_of(st.none(), st.integers(-1, 3)),
    st.one_of(st.none(), st.integers(-1, 4)),
)


@pytest.fixture(scope="module")
def tables(data: GameData) -> dict[str, tuple[CoreState, int]]:
    """A state with one of each to sit down with (a council member's is the unit tests')."""
    new = started(data)
    tolled, rid = with_toll(new, data)
    fighting, war = at_war(data)
    return {
        "supplier": (new, first_supplier(new)),
        "producer": (new, first_producer(new)),
        "toll": (tolled, rid),
        "truce": (fighting, war.other(PLAYER_ORG_ID)),
    }


@settings(max_examples=150, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(
    about=st.sampled_from(["supplier", "producer", "toll", "truce"]),
    seed=st.integers(1, 10_000),
    rounds=st.lists(ROUND, max_size=12),
)
def test_a_sit_down_keeps_its_bounds_and_ends(
    data: GameData,
    tables: dict[str, tuple[CoreState, int]],
    about: str,
    seed: int,
    rounds: list[SitdownRound],
) -> None:
    bal = data.balance.sitdowns
    step = bal.talks.kinds["sitdown"].outputs["goodwill"].step
    start, subject = tables[about]
    state = act(start, data, OpenSitdown(about, subject), seed)[0]
    played = 0
    while (s := state.sub(Sitdowns).current) is not None:
        assert abs(goodwill_bp(s, bal)) <= step
        assert -1 <= s.agreed < len(bal.table(about).values)
        assert played == len(s.rounds) < len(s.talk.prompts) <= 4
        if not rounds:
            state = act(state, data, CloseSitdown(), seed)[0]  # entries checked empty by `act`
            break
        try:
            state = act(state, data, rounds.pop(0), seed)[0]
        except SimError:
            assert state.sub(Sitdowns).current == s
            continue
        played += 1
        now = state.sub(Sitdowns).current
        assert now is None or 0 < now.patience <= s.patience
        assert now is None or now.agreed >= s.agreed
    sitdowns = state.sub(Sitdowns)
    assert sitdowns.current is None and len(sitdowns.results) == 1
    r = sitdowns.results[0]
    assert (r.value in bal.table(about).values) == (r.end == "agreed")
    assert all(t.value in bal.table(about).values for t in sitdowns.terms)
    assert decode(Sitdowns, encode(sitdowns)) == sitdowns

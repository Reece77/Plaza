"""Members' invariants (PL-M1a sub-task 10; CLAUDE.md section 8): every attribute stays in
1-20 and strain in 0-100 through growth, strain and the reveal across a campaign, and every
shown range contains the true value."""

from __future__ import annotations

from hypothesis import given, settings
from hypothesis import strategies as st
from simcore.kernel.scale import ATTR_MAX, ATTR_MIN
from simcore.people.models import FAM_PREFIX, PA_KEY, Person, RevealState
from simcore.people.reveal import revealed_range

from plaza.loader import load_game_data
from plaza.sim.data_models import GameData
from plaza.sim.members import Members
from plaza.sim.state import PLAYER_ORG_ID
from tests.conftest import DATA_DIR
from tests.support import play

DATA: GameData = load_game_data(DATA_DIR)
BACKGROUNDS = tuple(b.id for b in DATA.scenarios.backgrounds)


def check_bounds(p: Person) -> None:
    for attrs in (p.skills, p.personality, p.hidden, p.familiarity, p.familiarity_peak):
        assert all(ATTR_MIN <= v <= ATTR_MAX for _, v in attrs.items), p.id
    assert 0.0 <= p.strain <= 100.0  # tunable-exempt: strain's scale


def check_ranges(p: Person, reveal: RevealState) -> None:
    for key, rec in reveal.attributes:
        assert rec.hw >= 0
        lo, hi = revealed_range(p, reveal, key)
        if key == PA_KEY:
            true = p.potential_ability
        elif key in p.skills:
            true = p.skills[key]
            assert ATTR_MIN <= lo <= hi <= ATTR_MAX
        elif key.startswith(FAM_PREFIX):  # PL-M3a: familiarity with each plaza
            true = p.familiarity[key.removeprefix(FAM_PREFIX)]
            assert ATTR_MIN <= lo <= hi <= ATTR_MAX
        else:
            true = p.personality[key]
            assert ATTR_MIN <= lo <= hi <= ATTR_MAX
        assert lo <= true + 0.5 and hi >= true - 0.5, (p.id, key, lo, hi, true)


@settings(max_examples=12, deadline=None)
@given(
    seed=st.integers(min_value=0, max_value=2**64 - 1),
    turns=st.integers(min_value=0, max_value=360),
    background=st.sampled_from(BACKGROUNDS),
)
def test_members_stay_in_bounds_and_ranges_hold_the_truth(
    seed: int, turns: int, background: str
) -> None:
    # PL-M5b: a no-action game can end early, its leader captured with no successor; the
    # members are checked as the game ended.
    played = play(DATA, seed, turns, background=background, to_the_end=True)
    members = played.state.sub(Members)
    assert len(members.people) == 1 + len(DATA.balance.members.start_crew)
    for p in members.people:
        check_bounds(p)
        reveal = members.reveal(PLAYER_ORG_ID, p.id)
        assert reveal is not None
        check_ranges(p, reveal)


def test_ranges_narrow_monotonically_over_a_campaign() -> None:
    played = play(DATA, 17, 360)
    widths: dict[tuple[int, str], float] = {}
    for result in played.results:
        members = result.new_state.sub(Members)
        for rv in members.reveals:
            for key, rec in rv.attributes:
                before = widths.get((rv.person_id, key), rec.hw)
                assert rec.hw <= before
                widths[(rv.person_id, key)] = rec.hw
        for p in members.people:
            check_bounds(p)

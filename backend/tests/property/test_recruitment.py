"""Recruitment's invariants (PL-M1b sub-task 17): over a campaign with a recruiting player and
any pay policy, morale stays in 0-100, pay is never negative, every payroll entry balances in
the dirty book and matches the payroll KPI, informant risk stays in 1-20 and never falls,
every deserter's employment ends, and every recruit's shown ranges hold the true values.

PL-M5c: the campaign stops when the game ends (PL-M5b's `to_the_end`, as in
`test_members.py`): a leader captured with no successor ends a game (PL-0007 section 5; on
`main` seeds 242 and 854 raised `GameOverError` at the next month's action). The leader is
then not a member, and the end must be that capture."""

from __future__ import annotations

import contextlib

from hypothesis import given, settings
from hypothesis import strategies as st
from simcore.kernel.errors import SimError
from simcore.kernel.scale import ATTR_MAX, ATTR_MIN

from plaza.loader import load_game_data
from plaza.sim.actions import MakeOffer, Meet, OpenSearch, SetPayPolicy
from plaza.sim.books import DIRTY
from plaza.sim.council import NO_SUCCESSOR
from plaza.sim.council_state import Council
from plaza.sim.data_models import INFORMANT_RISK, GameData
from plaza.sim.interfaces import PAYROLL_KPI
from plaza.sim.members import LEADER_ID, Members
from plaza.sim.recruitment import DESERTED, PAYROLL, Recruitment
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.structure import player_person
from tests.conftest import DATA_DIR
from tests.property.test_members import check_bounds, check_ranges
from tests.support import Game

DATA: GameData = load_game_data(DATA_DIR)
ZONES = tuple(z.zone for z in DATA.balance.regions.zones)
POLICIES = st.one_of(
    st.just(("match", 10_000)),
    st.tuples(st.just("lag"), st.integers(min_value=7_000, max_value=9_999)),
    st.tuples(st.just("lead"), st.integers(min_value=10_001, max_value=15_000)),
)


def _recruit(game: Game, zone: str, factor_pct: int) -> None:
    """A simple recruiting player: keep one search open; meet and offer to one recruit a
    month at `factor_pct` of their ask."""
    rec = game.state.sub(Recruitment)
    if not any(s.status == "open" for s in rec.searches):
        game.act(OpenSearch(LEADER_ID, zone, "courier", "vouched"))
        return
    for c in rec.candidates:
        if c.status == "open" and not any(
            o.candidate_id == c.person_id and o.status == "pending" for o in rec.offers
        ):
            game.act(Meet(c.person_id))
            with contextlib.suppress(SimError):
                game.act(MakeOffer(c.person_id, c.ask_cents // 12 * factor_pct // 100))
            return


@settings(max_examples=8, deadline=None)
@given(
    seed=st.integers(min_value=0, max_value=2**64 - 1),
    turns=st.integers(min_value=1, max_value=360),
    policy=POLICIES,
    zone=st.sampled_from(ZONES),
    factor_pct=st.integers(min_value=50, max_value=200),
)
def test_recruitment_invariants(
    seed: int, turns: int, policy: tuple[str, int], zone: str, factor_pct: int
) -> None:
    game = Game(DATA, seed=seed)
    mode, pct = policy
    game.act(SetPayPolicy(mode, pct))  # type: ignore[arg-type]
    risk = {p.id: p.hidden[INFORMANT_RISK] for p in game.state.sub(Members).people}
    for _ in range(turns):
        if game.state.meta.status != "active":
            break
        _recruit(game, zone, factor_pct)
        result = game.advance()
        members = game.state.sub(Members)
        rec = game.state.sub(Recruitment)
        for ps in rec.person_states:
            assert ps.morale is None or 0.0 <= ps.morale <= 100.0  # tunable-exempt: morale scale
        assert all(e.salary_cents >= 0 for e in members.employments)
        paid = 0
        for entry in result.ledger_entries:
            if entry.entity_id != PLAYER_ORG_ID:  # PL-M7a: rivals' payroll is their own
                continue
            if any(ln.account == PAYROLL for ln in entry.lines):
                assert entry.book == DIRTY and sum(ln.amount for ln in entry.lines) == 0
                paid += sum(ln.amount for ln in entry.lines if ln.account == PAYROLL)
        assert result.snapshot is not None
        assert result.snapshot.entities[0].get(PAYROLL_KPI) == paid
        for p in members.people:
            value = p.hidden[INFORMANT_RISK]
            assert ATTR_MIN <= value <= ATTR_MAX
            assert value >= risk.get(p.id, value)
            risk[p.id] = value
        for e in members.employments:
            if e.end_reason == DESERTED:
                assert e.status in ("notice", "ended")
                assert e.end_turn is not None and e.end_turn <= game.state.turn
                if e.end_turn < game.state.turn:
                    assert e.status == "ended"
    members = game.state.sub(Members)
    if game.state.meta.status in ("active", "campaign_complete"):  # PL-M7a: a full 360 months
        assert player_person(game.state) in members.active_ids(PLAYER_ORG_ID)
    else:  # the game ended: its leader was captured and nobody could succeed
        assert game.state.sub(Council).game_over == NO_SUCCESSOR
        assert any(e.end_reason == "capture" for e in members.employments)
    for p in members.people:
        check_bounds(p)
        reveal = members.reveal(PLAYER_ORG_ID, p.id)
        assert reveal is not None
        check_ranges(p, reveal)

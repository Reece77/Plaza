"""PL-M6's Hypothesis properties: tribute and the holder's share always add up to the plaza's
earnings exactly, neither negative; a confidence step stays within 0-100 and never overshoots
its target; after any sequence of council actions and months, every confidence stays within
0-100, every council entry balances inside the dirty book, at most nine holders sit, a seat's
weight is at least the minimum, and a refused action changes nothing. PL-M5c: after any
capture and succession, nothing on the council names the captured person."""

from __future__ import annotations

import contextlib

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from simcore.kernel.errors import SimError
from simcore.state import state_digest

from plaza.loader import load_game_data
from plaza.sim.books import DIRTY, DIRTY_CASH
from plaza.sim.council import (
    COUNCIL_PAYMENTS,
    HOLDER_PURSE,
    HOLDERS_SHARE,
    split_earnings,
    step,
)
from plaza.sim.council_actions import AppointHolder, CouncilAction, Lobby, Propose, RemoveHolder
from plaza.sim.council_state import LEADER, Council
from plaza.sim.data_models import GameData
from plaza.sim.structure import player_person
from tests.conftest import DATA_DIR
from tests.support import Game
from tests.unit.test_council import act, bal, council_game, plazas_to_hold

DATA: GameData = load_game_data(DATA_DIR)
CB = DATA.balance.council
RATES = tuple(range(CB.tribute.min_rate_bp, CB.tribute.max_rate_bp + 1, CB.tribute.step_bp))
COUNCIL_ACCOUNTS = {HOLDERS_SHARE, HOLDER_PURSE, COUNCIL_PAYMENTS}


@given(st.integers(min_value=0, max_value=10**10), st.sampled_from(RATES))
def test_share_and_tribute_add_up_exactly(earnings: int, rate_bp: int) -> None:
    share, tribute = split_earnings(earnings, rate_bp)
    assert share + tribute == earnings and share >= 0 and tribute >= 0
    assert share == earnings * (10_000 - rate_bp) // 10_000


@given(
    st.floats(min_value=0.0, max_value=100.0),
    st.floats(min_value=-200.0, max_value=300.0),
)
def test_a_step_stays_in_range_and_never_overshoots(before: float, target: float) -> None:
    after = step(before, target, CB)
    assert 0.0 <= after <= 100.0
    clamped = min(100.0, max(0.0, target))
    assert min(before, clamped) - 1e-9 <= after <= max(before, clamped) + 1e-9


ACTIONS = st.one_of(
    st.builds(Propose, st.integers(1, 3), st.sampled_from((*RATES, 0, 1, 2, 3, 4, 2250))),
    st.builds(
        Lobby, st.integers(1, 3), st.integers(1, 12), st.sampled_from(("payment", "sitdown"))
    ),
    st.builds(RemoveHolder, st.sampled_from(plazas_to_hold(DATA, 3))),
    st.builds(AppointHolder, st.sampled_from(plazas_to_hold(DATA, 3)), st.integers(1, 12)),
    st.none(),  # a month
)


@settings(
    max_examples=15,
    deadline=None,
    suppress_health_check=[HealthCheck.too_slow, HealthCheck.data_too_large],
)
@given(st.lists(ACTIONS, min_size=1, max_size=14))
def test_any_play_keeps_the_council_in_bounds(steps: list[CouncilAction | None]) -> None:
    game, _ = council_game(DATA, holders=3)
    for action in steps:
        if action is None:
            result = game.advance()
            mine = [
                e
                for e in result.ledger_entries
                if any(ln.account in COUNCIL_ACCOUNTS for ln in e.lines)
            ]
            for e in mine:
                assert e.book == DIRTY and {ln.account[0] for ln in e.lines} == {"D"}
                assert sum(ln.amount for ln in e.lines) == 0
            continue
        before = state_digest(game.state)
        cash = bal(game, DIRTY_CASH)
        try:
            act(game, action)
        except SimError:
            assert state_digest(game.state) == before
            assert bal(game, DIRTY_CASH) == cash
    council = game.state.sub(Council)
    assert all(0.0 <= h.confidence <= 100.0 for h in council.holders)
    assert len(council.seated()) <= CB.max_seats
    assert all(h.weight >= CB.vote.min_weight for h in council.seated() if h.weight)
    assert CB.tribute.min_rate_bp <= council.rate_bp <= CB.tribute.max_rate_bp
    assert bal(game, COUNCIL_PAYMENTS) % CB.lobby.payment_cents == 0


CAPTURE, DEPOSE = "capture", "depose"
STEPS_AFTER_A_CAPTURE = st.lists(
    st.one_of(ACTIONS, st.just(CAPTURE), st.just(DEPOSE)), min_size=1, max_size=14
)


def _depose(game: Game) -> None:
    """Drive a deposition now: every holder's confidence at the floor, a challenge raised,
    and the removal passed."""
    from dataclasses import replace

    from plaza.sim.council import depose, deposition

    council = game.state.sub(Council)
    if council.standing != LEADER or not council.seated():
        return
    council = replace(
        council, months_low=5, holders=tuple(replace(h, confidence=0.0) for h in council.holders)
    )
    state, _, _ = deposition(game.state.with_sub(council), game.rng, DATA)
    ch = state.sub(Council).open_challenge()
    if ch is not None:
        game.state, _, _ = depose(state, DATA, ch)


@settings(
    max_examples=15,
    deadline=None,
    suppress_health_check=[HealthCheck.too_slow, HealthCheck.data_too_large],
)
@given(STEPS_AFTER_A_CAPTURE)
def test_after_a_capture_the_council_never_names_the_captured(steps: list[object]) -> None:
    """PL-M5c: after any capture and succession (with deposition and council play around
    it), no holder, motion seat or council view names a captured person, and in leader
    standing the player's person is never a holder."""
    from plaza.sim.cases import repoint_root
    from plaza.sim.council import leader_lost
    from plaza.sim.council_views import council_view

    game, _ = council_game(DATA, holders=3)
    captured: set[int] = set()
    for step_ in steps:
        if game.state.meta.status != "active":
            break
        if step_ == CAPTURE:
            if game.state.sub(Council).standing != LEADER:
                continue  # the player as holder: decision 1's game over, tested in unit
            gone = player_person(game.state)
            state, _ = leader_lost(game.state, DATA, "capture", gone)
            game.state = repoint_root(state)
            captured.add(gone)
        elif step_ == DEPOSE:
            _depose(game)
        elif step_ is None:
            game.advance()
        else:
            with contextlib.suppress(SimError):
                act(game, step_)  # type: ignore[arg-type]
        if game.state.meta.status != "active":
            break
        council = game.state.sub(Council)
        player = player_person(game.state)
        assert player not in captured
        assert not captured & {h.person_id for h in council.holders}
        open_ids = {m.id for m in council.open_motions()}
        assert not captured & {s.person_id for s in council.motion_seats if s.motion_id in open_ids}
        view = council_view(game.state, DATA)
        assert view.leader_id not in captured
        assert not captured & {m.person_id for m in view.members}
        assert not captured & {c.id for c in view.eligible_holders}
        if council.standing == LEADER:
            assert council.holder(player) is None and council.leader_id == player
        else:
            assert [m.person_id for m in view.members if m.is_player] == [player]

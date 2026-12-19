"""PL-M7a's Hypothesis properties: after any seed and any yearly territory actions over a
360-month campaign, every plaza has at most one holder (the player, one rival or a splinter
not yet a rival) and no two organisations claim the same plaza; every rival entry balances in
its own book and currency, and the only entries that cross books are linked laundering pairs
(dirty out, clean in); pools are never negative; relations stay in -100..100; a rival
holding's control and loyalty stay in 0-10,000; and every rival's figures sit on its council.
"""

from __future__ import annotations

import contextlib

from hypothesis import HealthCheck, example, given, settings
from hypothesis import strategies as st
from simcore.kernel.errors import SimError

from plaza.loader import load_game_data
from plaza.sim.books import CLEAN, CLEAN_LAUNDERED_IN, DIRTY, DIRTY_LAUNDERED_OUT
from plaza.sim.data_models import GameData
from plaza.sim.rivals_data import BP
from plaza.sim.rivals_state import RELATION_MAX, RELATION_MIN, Rivals
from plaza.sim.streams import rng_factory
from plaza.sim.territory_actions import AssignUnit, apply_action
from plaza.sim.territory_state import Territory
from plaza.sim.turn import Decisions, advance_turn
from tests.conftest import DATA_DIR
from tests.property.test_territory import _start
from tests.support import opening_balances

DATA: GameData = load_game_data(DATA_DIR)
PLAZAS = tuple(p.id for p in DATA.plazas.plazas)


def _check_state(state) -> None:  # type: ignore[no-untyped-def]
    rivals = state.sub(Rivals)
    held: dict[int, int] = {pid: 1 for pid in state.sub(Territory).held_ids()}
    claims: dict[int, int] = {h.plaza_id: 1 for h in state.sub(Territory).holds if h.claim}
    for r in rivals.rivals:
        assert all(p.members >= 0 for p in r.pools), r.id
        assert all(RELATION_MIN <= v <= RELATION_MAX for _o, v in r.relations)
        assert {f.person_id for f in r.figures} >= {m.person_id for m in r.body.members}
        if not r.active:
            continue
        for h in r.holdings:
            assert 0 <= h.control_bp <= BP and 0 <= h.loyalty_bp <= BP
            book = claims if h.claim else held
            assert h.plaza_id not in book, (h.plaza_id, r.id, book.get(h.plaza_id))
            book[h.plaza_id] = r.id
    assert set(held) <= set(PLAZAS)


def _check_entries(entries, rival_ids: set[int]) -> None:  # type: ignore[no-untyped-def]
    links: dict[str, list[object]] = {}
    for e in entries:
        totals: dict[str, int] = {}
        for line in e.lines:
            totals[line.currency] = totals.get(line.currency, 0) + line.amount
        assert all(v == 0 for v in totals.values())
        assert e.book in (DIRTY, CLEAN)
        if e.link:
            links.setdefault(e.link, []).append(e)
    for pair in links.values():
        books = sorted(e.book for e in pair)  # type: ignore[attr-defined]
        if any(e.entity_id in rival_ids for e in pair):  # type: ignore[attr-defined]
            assert books == [CLEAN, DIRTY]
            accounts = {ln.account for e in pair for ln in e.lines}  # type: ignore[attr-defined]
            assert {DIRTY_LAUNDERED_OUT, CLEAN_LAUNDERED_IN} <= accounts


@settings(
    max_examples=3,
    deadline=None,
    suppress_health_check=[HealthCheck.too_slow, HealthCheck.data_too_large],
)
@given(
    seed=st.integers(1, 2**31),
    yearly=st.lists(st.none() | st.sampled_from(PLAZAS), min_size=30, max_size=30),
)
# PL-M10c (PL-M8b follow-up 4): a claim meeting a rival's claim waits for the war. Seed 126 is
# PL-M8b's recorded case (it passes on v1.0.0 only because PL-M10's tuning moved that world);
# seeds 2 and 3 send a crew to a plaza a rival claims and failed on v1.0.0.
@example(seed=126, yearly=[None, None, 1] + [None] * 27)
@example(seed=2, yearly=[None, None, 1] + [None] * 27)
@example(seed=3, yearly=[None, 1] + [None] * 28)
def test_a_campaign_keeps_the_rivals_invariants(seed: int, yearly: list[int | None]) -> None:
    state = _start(seed)  # two crews, so a claim can be made
    rng = rng_factory(seed)
    balances = opening_balances(DATA)
    for month in range(360):
        if state.meta.status != "active":
            break
        if month % 12 == 0 and yearly[month // 12] is not None:
            with contextlib.suppress(SimError):  # a claim the rules refuse changes nothing
                state, _ = apply_action(
                    state, AssignUnit(1 + month // 12 % 2, yearly[month // 12]), DATA
                )
        result = advance_turn(state, Decisions(), rng, DATA, balances)
        state, balances = result.new_state, dict(result.balances)
        _check_state(state)
        _check_entries(result.ledger_entries, {r.id for r in state.sub(Rivals).rivals})

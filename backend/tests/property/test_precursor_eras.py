"""PL-M12 invariants (ADR PL-0022): a precursor's terms never fall from month to month, stay
within the caps, and are exactly the constants before 2017; a node with a trading supplier keeps
one whatever lands; a family's squeeze is never a gain."""

from __future__ import annotations

from dataclasses import replace

from hypothesis import given, settings
from hypothesis import strategies as st

from plaza.loader import load_game_data
from plaza.sim.precursors.month import land_controls
from plaza.sim.precursors.race import squeeze
from plaza.sim.precursors.timeline import era_now
from plaza.sim.streams import rng_factory
from plaza.sim.supply import ensure_suppliers
from plaza.sim.supply_state import Supply
from tests.conftest import DATA_DIR
from tests.support import started

DATA = load_game_data(DATA_DIR)
BASE = started(DATA)
NODES = [p.key for p in DATA.precursors.precursors]
JAN_2017 = 132
seeds = st.integers(0, 2**32)


@settings(max_examples=150, deadline=None)
@given(seed=seeds, node=st.sampled_from(NODES), turn=st.integers(0, 718))
def test_terms_never_fall_and_stay_within_the_caps(seed: int, node: str, turn: int) -> None:
    state = BASE.with_meta(master_seed=seed)
    one, two = (era_now(replace(state, turn=t), DATA).terms(node) for t in (turn, turn + 1))
    base = DATA.precursors.by_key(node)
    assert base is not None
    assert one.cost_cents <= two.cost_cents and one.risk_bp <= two.risk_bp
    assert one.tracking <= two.tracking <= 5
    assert two.cost_cents <= base.cost_cents * DATA.balance.eras.cost_cap_bp // 10_000
    assert two.risk_bp <= DATA.balance.eras.risk_cap_bp
    if turn + 1 < JAN_2017:
        assert (two.cost_cents, two.risk_bp, two.tracking) == (
            base.cost_cents,
            base.scheduling_risk_bp,
            base.tracking,
        )


@settings(max_examples=60, deadline=None)
@given(seed=seeds, turn=st.integers(JAN_2017, 718))
def test_a_node_in_trade_always_keeps_a_supplier(seed: int, turn: int) -> None:
    rng = rng_factory(seed)
    state = ensure_suppliers(replace(BASE.with_meta(master_seed=seed), turn=turn), rng, DATA)
    for t in (turn, turn + 1, turn + 2):
        state = ensure_suppliers(replace(state, turn=t), rng, DATA)
        now = era_now(state, DATA)
        state, _ = land_controls(state, rng, DATA, now)
        trading = {s.node for s in state.sub(Supply).suppliers if s.available_turn <= t}
        assert {n for n in NODES if now.line.in_trade(n, now.ym)} <= trading


@settings(max_examples=60, deadline=None)
@given(seed=seeds, turn=st.integers(0, 719))
def test_a_squeeze_is_never_a_gain(seed: int, turn: int) -> None:
    now = era_now(replace(BASE.with_meta(master_seed=seed), turn=turn), DATA)
    for family in DATA.process_families.families:
        found = squeeze(DATA, now, family)
        assert 0 <= found.delivery_bp <= 10_000 <= found.cost_bp

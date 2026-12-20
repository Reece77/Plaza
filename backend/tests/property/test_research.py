"""PL-M11 invariants (ADR PL-0014): whatever the organisation knows and whatever the agency's
levels, every key's factor stays within its cap; a decayed modifier never overshoots its base;
and each research payment balances in the dirty book."""

from __future__ import annotations

from dataclasses import replace

from hypothesis import given, settings
from hypothesis import strategies as st
from simcore.kernel.ledger import apply_entries

from plaza.loader import load_game_data
from plaza.sim.agency_state import AgencyState, CapabilityState
from plaza.sim.books import chart
from plaza.sim.research.keys import CAPABILITIES, KEYS
from plaza.sim.research.modifiers import contributions, factor_bp
from plaza.sim.research.projects import entry
from plaza.sim.research.rivals import rival_factor_bp
from plaza.sim.research.state import BP, Known, Research
from plaza.sim.state import PLAYER_ORG_ID
from tests.conftest import DATA_DIR
from tests.support import Game

DATA = load_game_data(DATA_DIR)
BASE = Game(DATA).state
RESEARCHED = [n.key for n in DATA.research.nodes if n.researchable]
RIVALS = [n.key for n in DATA.research.nodes if n.rival_key is not None]


@settings(max_examples=60, deadline=None)
@given(
    known=st.lists(st.sampled_from(RESEARCHED), unique=True),
    levels=st.lists(st.integers(min_value=0, max_value=5), min_size=4, max_size=4),
)
def test_every_factor_stays_within_its_cap(known: list[str], levels: list[int]) -> None:
    research = Research()
    for key in known:
        research = research.with_known(Known(PLAYER_ORG_ID, key, -1))
    caps = tuple(CapabilityState(c, lv) for c, lv in zip(sorted(CAPABILITIES), levels, strict=True))
    state = BASE.with_sub(research).with_sub(replace(BASE.sub(AgencyState), capabilities=caps))
    for key in KEYS:
        cap = DATA.balance.research.caps_bp[key]
        assert BP - cap <= factor_bp(state, DATA, PLAYER_ORG_ID, key) <= BP + cap
        for c in contributions(state, DATA, PLAYER_ORG_ID, key):
            assert abs(c.bp) <= abs(c.base_bp)
            assert c.bp * c.base_bp >= 0


@settings(max_examples=40, deadline=None)
@given(known=st.lists(st.sampled_from(RIVALS), unique=True))
def test_a_rivals_factor_stays_within_its_caps(known: list[str]) -> None:
    research = Research()
    for key in known:
        research = research.with_known(Known(2, key, -1), rival=True)
    state = BASE.with_sub(research)
    top = max(DATA.balance.research.caps_bp.values())
    for rk in ("capacity", "costs", "heat", "attrition"):
        assert BP - top <= rival_factor_bp(state, DATA, 2, rk) <= BP + top


@settings(max_examples=40, deadline=None)
@given(
    node=st.sampled_from(RESEARCHED),
    amount=st.integers(min_value=1, max_value=10**10),
)
def test_a_research_payment_balances_in_the_dirty_book(node: str, amount: int) -> None:
    n = DATA.research.by_key(node)
    assert n is not None
    e = entry(0, PLAYER_ORG_ID, n, amount)
    assert sum(line.amount for line in e.lines) == 0
    apply_entries({}, (e,), chart(DATA))  # raises on an unbalanced or cross-book entry

"""PL-M5b's Hypothesis properties: a case's shown range always contains its true odds as they
move; a suspicion reading is always 2 or 3 steps wide and within the scale; clamped odds stay
within their bounds; seizure odds never pass the cap; and over 120 months of the aggressive
reference player (seeds 1-3) every case's shown range contains its truth, intel stays within
its cap, and suspicions and cut-outs stay within the scale and on active members."""

from __future__ import annotations

from dataclasses import replace

from hypothesis import given, settings
from hypothesis import strategies as st
from simcore.cases import Case
from simcore.state import CoreState

from plaza.loader import load_game_data
from plaza.sim.agency_data import BP, SUSPICION_STEPS
from plaza.sim.agency_state import Enforcement
from plaza.sim.cases import clamp_odds, with_odds
from plaza.sim.data_models import GameData
from plaza.sim.informants import decay_intel, reading
from plaza.sim.members import Members
from plaza.sim.state import PLAYER_ORG_ID
from tests.conftest import DATA_DIR

DATA: GameData = load_game_data(DATA_DIR)
TERMS = DATA.balance.agency


@st.composite
def cases(draw: st.DrawFn) -> Case:
    odds = draw(st.integers(TERMS.cases.min_odds_bp, TERMS.cases.max_odds_bp))
    width = TERMS.cases.odds_band_bp
    low = draw(st.integers(max(0, odds - width), odds))
    return Case(
        id=1,
        kind="site",
        entity_id=PLAYER_ORG_ID,
        subject_id=1,
        opened_turn=0,
        stage_index=0,
        stage_until=3,
        shown_low_bp=low,
        shown_high_bp=min(BP, low + width),
        true_odds_bp=odds,
    )


@given(cases(), st.lists(st.integers(-2 * BP, 2 * BP), max_size=8))
def test_the_shown_range_contains_the_truth(case: Case, moves: list[int]) -> None:
    for raw in moves:
        case = with_odds(case, clamp_odds(DATA, raw))
        assert TERMS.cases.min_odds_bp <= case.true_odds_bp <= TERMS.cases.max_odds_bp
        assert 0 <= case.shown_low_bp <= case.true_odds_bp <= case.shown_high_bp <= BP


@given(
    st.integers(0, SUSPICION_STEPS - 1),
    st.sampled_from((TERMS.suspicion.width_good, TERMS.suspicion.width_poor)),
    st.floats(0, 1, exclude_max=True),
)
def test_a_reading_is_within_the_scale_and_never_certain(centre: int, width: int, u: float) -> None:
    low, high = reading(centre, width, u)
    assert 0 <= low < high < SUSPICION_STEPS
    assert high - low + 1 == width >= 2


@given(st.integers(0, 3 * BP), st.integers(0, BP), st.integers(-1, 30))
@settings(max_examples=40, deadline=None)
def test_seizure_odds_never_pass_the_cap(risk: int, heat: int, until: int) -> None:
    from plaza.sim.agency_state import Hold
    from plaza.sim.heat_state import Heat, HeatPart, HeatRecord
    from plaza.sim.logistics_state import Logistics
    from plaza.sim.seizure_odds import seizure_rates

    state = _base()
    route = state.sub(Logistics).routes[0].route_id
    record = HeatRecord("route", route, (HeatPart("test", heat),))
    state = state.with_sub(state.sub(Heat).put(record))
    state = state.with_sub(replace(state.sub(Enforcement), interdicted=(Hold(route, until),)))
    seized, partial = seizure_rates(state, DATA, route, risk, None)
    assert seized >= 0 and partial >= 0
    assert seized + partial <= TERMS.seizure.cap_bp


_BASE: list[CoreState] = []


def _base() -> CoreState:
    if not _BASE:
        from plaza.sim.agency import ensure_agency
        from tests.support import started

        _BASE.append(ensure_agency(started(DATA), DATA))
    return _BASE[0]


def test_ten_years_of_the_aggressive_player_hold_the_invariants() -> None:
    from tests.agency_reference import AggressiveGame

    for seed in (1, 2, 3):
        game = AggressiveGame(DATA, seed)
        for _ in range(120):
            if game.state.meta.status != "active":
                break
            game.month()
            enf = game.state.sub(Enforcement)
            for pc in enf.cases:
                c = pc.case
                assert c.shown_low_bp <= c.true_odds_bp <= c.shown_high_bp, (seed, pc.id)
            assert all(0 <= i.bp <= TERMS.informants.intel_max_bp for i in enf.intel)
            active = set(game.state.sub(Members).active_ids(PLAYER_ORG_ID))
            for s in enf.suspicions:
                assert s.person_id in active
                assert 0 <= s.low < s.high < SUSPICION_STEPS
            assert set(enf.cut_out) <= active


def _with_decay(data: GameData, rate: int) -> GameData:
    from simcore.data import DataSet

    terms = data.balance.agency.informants.model_copy(update={"intel_decay_bp": rate})
    agency = data.balance.agency.model_copy(update={"informants": terms})
    sections = dict(data._set._sections)
    sections["balance"] = data.balance.model_copy(update={"agency": agency})
    return GameData(DataSet(sections))  # type: ignore[arg-type]


@given(st.lists(st.integers(0, BP), max_size=8), st.integers(0, BP))
@settings(max_examples=200, deadline=None)
def test_decay_never_raises_intel_and_always_reaches_zero(values: list[int], rate: int) -> None:
    data = _with_decay(DATA, rate)
    enf = Enforcement()
    for n, v in enumerate(values):
        enf = enf.put_intel("site", n, v)
    out = decay_intel(enf, data)
    for n, v in enumerate(values):
        got = out.intel_on("site", n)
        assert 0 <= got <= v
        if rate and v:
            assert got < v  # rounded up: never stuck above zero

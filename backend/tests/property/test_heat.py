"""PL-M5a's Hypothesis properties: adding heat keeps a record within 0-10,000 and equal to the
sum of its parts; decay never raises a record and its share is never above `decay_max_bp`;
after any sequence of territory actions and months (and over 360 months of seeds 1-3), every
record and the press stay within 0-10,000, the organisation's heat too, a quiet record only
falls, plaza control and loyalty stay within 0-10,000, and informant risk stays within 1-20
and never falls."""

from __future__ import annotations

import contextlib

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from simcore.kernel.errors import SimError
from simcore.state import CoreState

from plaza.loader import load_game_data
from plaza.sim.data_models import INFORMANT_RISK, GameData
from plaza.sim.effects import add_to_record
from plaza.sim.heat import decay_share_bp, decayed
from plaza.sim.heat_data import BP
from plaza.sim.heat_state import PERSON_SOURCES, Heat, HeatPart, HeatRecord
from plaza.sim.members import Members
from plaza.sim.territory_actions import AssignUnit, SetPlazaSpending, SetTaxLevel
from plaza.sim.territory_state import Territory
from tests.conftest import DATA_DIR
from tests.support import Game, play

DATA: GameData = load_game_data(DATA_DIR)
TERMS = DATA.balance.heat
PLAZAS = tuple(p.id for p in DATA.plazas.plazas)

parts = st.lists(
    st.tuples(st.sampled_from(PERSON_SOURCES), st.integers(0, BP)),
    max_size=6,
    unique_by=lambda t: t[0],
).map(lambda xs: tuple(HeatPart(s, bp=v) for s, v in sorted(xs)))


def _record(ps: tuple[HeatPart, ...]) -> HeatRecord:
    total = sum(p.bp for p in ps)
    record = HeatRecord("person", 1, ps)
    if total > BP:
        from plaza.sim.effects import scale_parts

        record = HeatRecord("person", 1, scale_parts(ps, BP))
    return record


@given(parts, st.sampled_from(PERSON_SOURCES), st.integers(-BP, BP))
def test_adding_heat_keeps_the_record_in_range(
    ps: tuple[HeatPart, ...], source: str, points: int
) -> None:
    record = _record(ps)
    after = add_to_record(record, source, points)
    assert 0 <= after.value() <= BP
    assert all(p.bp >= 0 for p in after.parts)
    assert after.value() == sum(p.bp for p in after.parts)
    if points <= 0:
        assert after.value() <= record.value()


@given(parts)
def test_decay_never_raises_and_its_share_is_bounded(ps: tuple[HeatPart, ...]) -> None:
    record = _record(ps)
    share = decay_share_bp(TERMS, record.value())
    assert TERMS.decay_min_bp <= share <= TERMS.decay_max_bp
    after = decayed(record, share)
    assert after.value() <= record.value()
    assert after.value() >= record.value() - (record.value() * TERMS.decay_max_bp + BP - 1) // BP


def check_month(before: CoreState, after: CoreState) -> None:
    """The invariants after one month."""
    heat = after.sub(Heat)
    for r in heat.records:
        assert 0 <= r.value() <= BP and all(p.bp >= 0 for p in r.parts)
        if heat.started and r.last_turn == before.turn and r.added() <= 0:
            assert r.value() <= r.prev_bp  # a quiet record only falls
    assert 0 <= heat.org_bp <= BP
    for hold in after.sub(Territory).holds:
        assert 0 <= hold.control_bp <= BP and 0 <= hold.loyalty_bp <= BP
    was = {p.id: p.hidden[INFORMANT_RISK] for p in before.sub(Members).people}
    for p in after.sub(Members).people:
        risk = p.hidden[INFORMANT_RISK]
        assert 1.0 <= risk <= 20.0
        if p.id in was:
            assert risk >= was[p.id] - 1e-9


actions = st.one_of(
    st.builds(AssignUnit, st.just(1), st.none() | st.sampled_from(PLAZAS)),
    st.builds(
        SetTaxLevel, st.sampled_from(PLAZAS), st.sampled_from(("light", "standard", "heavy"))
    ),
    st.builds(SetPlazaSpending, st.sampled_from(PLAZAS), st.integers(0, 500_000), st.just(0)),
)


@settings(
    max_examples=10,
    deadline=None,
    suppress_health_check=[HealthCheck.too_slow, HealthCheck.data_too_large],
)
@given(st.integers(1, 40), st.lists(st.one_of(actions, st.just("month")), max_size=40))
def test_any_play_keeps_heat_in_bounds(seed: int, steps: list[object]) -> None:
    game = Game(DATA, seed)
    for step in steps:
        if step == "month":
            before = game.state
            game.advance()
            check_month(before, game.state)
        else:
            with contextlib.suppress(SimError):
                game.act(step)


def test_three_hundred_and_sixty_months_keep_heat_in_bounds() -> None:
    for seed in (1, 2, 3):
        played = play(DATA, seed, 360)
        before = played.results[0].new_state
        for result in played.results[1:]:
            check_month(before, result.new_state)
            before = result.new_state

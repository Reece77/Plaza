"""PL-M10c (PL-M4 question 6, follow-up a; ADR PL-0003 amended): production, cargo and plaza
spending are limited by dirty cash. An unpaid cost is recorded, reported and explained, and not
owed: what it would have bought does not happen."""

from __future__ import annotations

from dataclasses import replace

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from simcore.kernel.ledger import LedgerEntry
from simcore.state import CoreState

from plaza.sim.books import DIRTY_CASH
from plaza.sim.books_state import Books, Unpaid
from plaza.sim.data_models import GameData
from plaza.sim.logistics import logistics_month
from plaza.sim.streams import rng_factory
from plaza.sim.structure import org_view
from plaza.sim.supply import (
    SITE_RUNNING,
    SUPPLY_COST,
    affordable_lots,
    production_month,
    tier_of,
)
from plaza.sim.supply_state import Supply
from plaza.sim.supply_views import explain_output
from plaza.sim.territory import gate_spending, territory_month
from plaza.sim.territory_actions import AssignUnit, SetPlazaSpending
from plaza.sim.territory_state import PlazaHold, Territory
from plaza.sim.territory_views import explain_control
from plaza.sim.unpaid import COSTS_UNPAID
from tests.support import started
from tests.unit.test_logistics import with_stock
from tests.unit.test_territory import CULIACAN, act, with_crew


def _spent(entries: tuple[LedgerEntry, ...]) -> int:
    """Dirty cash the entries took out."""
    return -sum(ln.amount for e in entries for ln in e.lines if ln.account == DIRTY_CASH)


# --- production --------------------------------------------------------------------------


def test_a_site_that_cannot_pay_its_running_cost_stands_idle(data: GameData) -> None:
    state = started(data)
    out = production_month(state, rng_factory(7), data, org_view(state), dirty_cash=0)
    site = out.state.sub(Supply).sites[0]
    tier = tier_of(data, site.tier)
    assert site.last_output_lots == 0 and site.last_wanted_lots == 0
    assert site.last_running_cents == 0 and site.last_supply_cents == 0
    assert out.entries == ()
    books = out.state.sub(Books)
    assert books.unpaid_of("site_running", site.id, 0) == tier.running_cents
    assert [i.template for i in out.log] == [COSTS_UNPAID]
    notes = {n.label: n.value for n in explain_output(out.state, data, site.id).notes}
    assert any("stood idle" in k for k in notes)


def test_a_site_buys_the_supply_cash_still_covers(data: GameData) -> None:
    state = started(data)
    full = production_month(state, rng_factory(7), data, org_view(state))
    site = full.state.sub(Supply).sites[0]
    tier = tier_of(data, site.tier)
    cash = tier.running_cents + site.last_supply_cents // 2
    out = production_month(state, rng_factory(7), data, org_view(state), dirty_cash=cash)
    short = out.state.sub(Supply).sites[0]
    assert 0 < short.last_wanted_lots < site.last_wanted_lots
    assert short.last_running_cents == tier.running_cents
    assert _spent(out.entries) <= cash
    assert out.state.sub(Books).unpaid_of("site_supply", site.id, 0) > 0


def test_with_cash_to_spare_production_is_as_before(data: GameData) -> None:
    state = started(data)
    before = production_month(state, rng_factory(7), data, org_view(state))
    after = production_month(state, rng_factory(7), data, org_view(state), dirty_cash=10**12)
    assert after.entries == before.entries and after.log == before.log
    assert after.state.sub(Supply) == before.state.sub(Supply)
    assert after.state.sub(Books).unpaid == ()


@settings(
    max_examples=40, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture]
)
@given(cash=st.integers(0, 2_000_000))
def test_production_never_spends_more_than_the_cash(data: GameData, cash: int) -> None:
    state = started(data)
    out = production_month(state, rng_factory(7), data, org_view(state), dirty_cash=cash)
    assert _spent(out.entries) <= cash
    for e in out.entries:
        assert sum(ln.amount for ln in e.lines) == 0
    accounts = {ln.account for e in out.entries for ln in e.lines}
    assert accounts <= {SUPPLY_COST, SITE_RUNNING, DIRTY_CASH}


@given(
    capacity=st.integers(1, 40),
    count=st.integers(1, 20),
    wanted=st.integers(0, 40),
    unit=st.integers(0, 50_000),
    cash=st.integers(0, 2_000_000),
)
def test_affordable_lots_is_the_most_cash_covers(
    capacity: int, count: int, wanted: int, unit: int, cash: int
) -> None:
    from plaza.sim.supply import order_units

    class Tier:
        capacity_lots = capacity
        supply_count = count

    wanted = min(wanted, capacity)
    got = affordable_lots(Tier, wanted, unit, cash)  # type: ignore[arg-type]
    assert 0 <= got <= wanted
    assert got == wanted or order_units(Tier, got) * unit <= cash  # type: ignore[arg-type]
    if got < wanted:
        assert order_units(Tier, got + 1) * unit > cash  # type: ignore[arg-type]


# --- logistics ---------------------------------------------------------------------------


def _cargo_month(state: CoreState, data: GameData, cash: int | None):  # type: ignore[no-untyped-def]
    return logistics_month(state, rng_factory(7), data, org_view(state), {}, cash)


def test_cargo_not_paid_for_stays_home(data: GameData) -> None:
    state = with_stock(started(data), 40)
    out = _cargo_month(state, data, 0)
    assert out.state.sub(Supply).stock_of("cannabis").lots == 40
    assert _spent(out.entries) == 0
    assert any(u.kind == "cargo" and u.cents > 0 for u in out.state.sub(Books).unpaid)
    assert COSTS_UNPAID in [i.template for i in out.log]


@settings(
    max_examples=30, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture]
)
@given(cash=st.integers(0, 3_000_000))
def test_cargo_never_spends_more_than_the_cash(data: GameData, cash: int) -> None:
    state = with_stock(started(data), 60)
    out = _cargo_month(state, data, cash)
    left = out.state.sub(Supply).stock_of("cannabis").lots
    full = _cargo_month(state, data, None)
    assert _spent(out.entries) <= max(cash, 0) or _spent(out.entries) == _spent(full.entries)
    assert left >= full.state.sub(Supply).stock_of("cannabis").lots
    unpaid = sum(u.cents for u in out.state.sub(Books).unpaid)
    assert (unpaid == 0) == (left == full.state.sub(Supply).stock_of("cannabis").lots)


# --- territory ---------------------------------------------------------------------------


def test_plaza_spending_is_paid_as_far_as_cash_goes(data: GameData) -> None:
    state, crew = with_crew(data)
    state = act(state, data, AssignUnit(crew, CULIACAN), SetPlazaSpending(CULIACAN, 30_000, 5_000))
    full = territory_month(state, rng_factory(7), data, org_view(state))
    out = territory_month(state, rng_factory(7), data, org_view(state), dirty_cash=20_000)
    upkeep = sum(
        ln.amount for e in out.entries for ln in e.lines if ln.account == "D5600_plaza_upkeep"
    )
    assert upkeep == 20_000
    books = out.state.sub(Books)
    assert books.unpaid_of("upkeep", CULIACAN, 0) == 10_000
    assert books.unpaid_of("patronage", CULIACAN, 0) == 5_000
    hold, before = out.state.sub(Territory).hold(CULIACAN), full.state.sub(Territory).hold(CULIACAN)
    assert hold is not None and before is not None
    assert hold.control_bp <= before.control_bp  # less spent, a lower target
    assert hold.upkeep_cents == 30_000  # the setting stands
    later = replace(out.state, turn=1)
    labels = {n.label: n.value for n in explain_control(later, data, CULIACAN).notes}
    assert labels["Upkeep not paid last month: dirty cash ran out"] == 10_000


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(
    cash=st.integers(-1_000, 200_000),
    spend=st.lists(st.tuples(st.integers(0, 60_000), st.integers(0, 60_000)), max_size=4),
)
def test_gate_spending_pays_in_order_and_never_past_cash(
    data: GameData, cash: int, spend: list[tuple[int, int]]
) -> None:
    holds = tuple(
        PlazaHold(
            plaza_id=i + 1, holder=0, claim=False, control_bp=5000, loyalty_bp=5000,
            contested=False, tax_level="standard", since_turn=0, upkeep_cents=u, patronage_cents=p,
        )
        for i, (u, p) in enumerate(spend)
    )  # fmt: skip
    start = started(data)
    state = start.with_sub(replace(start.sub(Territory), holds=holds))
    out, paid, _log = gate_spending(state, cash)
    total = sum(u + p for u, p in paid.values())
    assert total <= max(0, cash)
    unpaid = sum(u.cents for u in out.sub(Books).unpaid)
    assert total + unpaid == sum(u + p for u, p in spend)
    for (u, p), (pu, pp) in zip(spend, (paid[h.plaza_id] for h in holds), strict=True):
        assert 0 <= pu <= u and 0 <= pp <= p


def test_records_replace_only_their_own_kinds() -> None:
    books = Books(unpaid=(Unpaid("cargo", 2, 4, 100),))
    books = books.with_unpaid(("upkeep", "patronage"), (Unpaid("upkeep", 1, 5, 50),))
    assert {u.kind for u in books.unpaid} == {"cargo", "upkeep"}
    books = books.with_unpaid(("cargo",), ())
    assert [u.kind for u in books.unpaid] == ["upkeep"]

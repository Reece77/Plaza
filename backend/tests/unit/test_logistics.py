"""PL-M3c: logistics. A route's terms (hops, tolls, held cuts, the Smuggler's cuts, transit
time and stored risk), crews and capacity, flow and named shipments, arrivals, delays, losses,
cash coming home, the entries, the KPIs, Explain, the route actions and their refusals, and the
`shipment` stream's draws.

The start: route 1, Highway 15 to Nogales (cross-border trucking, Culiacán to Tucson, eight
hops through nine unaligned plazas), uncrewed, carrying cash (Reece's decision 7)."""

from __future__ import annotations

from collections import Counter
from dataclasses import replace

import pytest
from simcore.kernel.errors import InvalidActionError, SimError
from simcore.kernel.ledger import LedgerEntry, LedgerLine, apply_entries
from simcore.state import CoreState, state_digest

from plaza.sim.books import DIRTY, DIRTY_CASH, chart
from plaza.sim.data_models import GameData
from plaza.sim.errors import LogisticsRuleError, RouteNotFoundError
from plaza.sim.logistics import (
    CASH_AWAY,
    LOGISTICS,
    LOSSES,
    LogisticsKpis,
    capacity_lots,
    crew_by_route,
    crew_factor_bp,
    draw_outcome,
    haul_per_lot_cents,
    logistics_month,
    outcome_bands,
    route_def,
    route_terms,
    stage,
    tidy_routes,
    toll_cents,
)
from plaza.sim.logistics_actions import (
    AssignRouteCrew,
    CloseRoute,
    LogisticsAction,
    OpenRouteAction,
    SetRouteCash,
    SetRouteLoad,
    apply_action,
)
from plaza.sim.logistics_state import NO_CREW, Consignment, Logistics
from plaza.sim.logistics_views import EXPLAINS, routes_view, shipments_view
from plaza.sim.org_actions import CreateUnit, DissolveUnit, MoveMember
from plaza.sim.org_actions import apply_action as org_action
from plaza.sim.rivals_state import Rivals
from plaza.sim.seizure_odds import seizure_rates
from plaza.sim.state import Organisation
from plaza.sim.streams import rng_factory
from plaza.sim.structure import org_view
from plaza.sim.supply_data import BP
from plaza.sim.supply_state import ROOT_CREW, Supply
from plaza.sim.territory_state import PlazaHold, Territory
from tests.support import play, started, with_extra_members

LOS_MOCHIS, CULIACAN = 3, 1


def cannabis_lot(data: GameData) -> int:
    """Cannabis's reference price a lot, in cents (products.yaml; a constant before PL-M10)."""
    return next(p.ref_price_cents for p in data.products.products if p.key == "cannabis")


def month(
    state: CoreState, data: GameData, away: int = 0, seed: int = 7
) -> tuple[CoreState, tuple[LedgerEntry, ...], tuple[str | None, ...]]:
    balances = {}
    if away:
        lines = (LedgerLine(CASH_AWAY, away), LedgerLine(DIRTY_CASH, -away))
        balances = apply_entries({}, [LedgerEntry(0, 1, "seed", lines, book=DIRTY)], chart(data))
    out = logistics_month(state, rng_factory(seed), data, org_view(state), balances)
    return out.state, out.entries, tuple(i.template for i in out.log)


def with_stock(state: CoreState, lots: int, product: str = "cannabis") -> CoreState:
    supply = state.sub(Supply)
    return state.with_sub(
        supply.put_stock(replace(supply.stock_of(product), lots=lots, quality_bp=5000))
    )


def no_cash(state: CoreState) -> CoreState:
    logistics = state.sub(Logistics)
    return state.with_sub(logistics.put_route(replace(logistics.routes[0], cash=False)))


def hold(
    state: CoreState, plaza_id: int, *, claim: bool = False, contested: bool = False
) -> CoreState:
    territory = state.sub(Territory).put(
        PlazaHold(plaza_id, 1, claim, 5000, 5000, contested, "standard", 0)
    )
    return state.with_sub(territory)


def amount(entries: tuple[LedgerEntry, ...], account: str, memo: str | None = None) -> int:
    return sum(
        x.amount
        for e in entries
        for x in e.lines
        if x.account == account and x.amount > 0 and (memo is None or e.memo == memo)
    )


def act(state: CoreState, data: GameData, action: LogisticsAction) -> CoreState:
    return apply_action(state, action, data)[0]


def refused(
    state: CoreState, data: GameData, action: LogisticsAction, error: type[SimError]
) -> None:
    before = state_digest(state)
    with pytest.raises(error):
        apply_action(state, action, data)
    assert state_digest(state) == before


# --- the start and a route's terms ----------------------------------------------------------


def test_the_start_route(data: GameData) -> None:
    logistics = started(data).sub(Logistics)
    (route,) = logistics.routes
    assert (route.route_id, route.crew_unit_id, route.loads, route.cash) == (1, None, (), True)
    assert logistics.started and logistics.next_shipment_id == 1 and not logistics.in_transit


def test_the_start_routes_terms(data: GameData) -> None:
    lb = data.balance.logistics
    state = started(data).with_sub(Rivals())  # PL-M3c's unaligned plazas (rivals: PL-M7a's tests)
    terms = route_terms(state, data, 1)
    assert len(terms.hops) == 8 and len(terms.toll_plazas) == 9 and not terms.held_plazas
    assert terms.transit_months == 1  # trucking is 0 months; over six hops adds one
    assert terms.smuggler and terms.risk_bp == 700 + 8 * 50 - lb.smuggler_risk_bp
    assert terms.hop_cents == 8 * 180
    assert haul_per_lot_cents(data, terms, 4) == 8 * 180 * (BP - lb.smuggler_cost_bp) // BP
    assert toll_cents(data, terms, 1_000_000) == 1_000_000 * 9 * lb.toll_bp // BP
    other = state.with_sub(replace(state.sub(Organisation), background="producer"))
    plain = route_terms(other, data, 1)
    assert not plain.smuggler and plain.risk_bp == 700 + 8 * 50
    assert haul_per_lot_cents(data, plain, 4) == 8 * 180


def test_held_plazas_cut_cost_and_risk_and_take_no_toll(data: GameData) -> None:
    lb = data.balance.logistics
    state = started(data).with_sub(Rivals())  # no rival on the path (PL-M7a)
    base = route_terms(state, data, 1)
    held = route_terms(hold(state, LOS_MOCHIS), data, 1)
    assert len(held.toll_plazas) == 8 and held.held_plazas == ("los_mochis",)
    assert held.hop_cents == base.hop_cents - 180 * lb.held_cost_bp // BP
    assert held.risk_bp == base.risk_bp - lb.held_risk_bp
    for neutral in (hold(state, LOS_MOCHIS, claim=True), hold(state, LOS_MOCHIS, contested=True)):
        terms = route_terms(neutral, data, 1)
        assert len(terms.toll_plazas) == 8 and not terms.held_plazas  # no toll, no cut
        assert terms.hop_cents == base.hop_cents and terms.risk_bp == base.risk_bp
    head = route_terms(hold(state, CULIACAN), data, 1)  # the head is not a hop: risk only
    assert head.hop_cents == base.hop_cents and head.risk_bp == base.risk_bp - lb.held_risk_bp


def test_direct_and_short_routes(data: GameData) -> None:
    state = started(data)
    air = route_terms(state, data, 8)
    assert len(air.hops) == 1 and air.transit_months == 0
    assert air.toll_plazas == ("culiacan", "phoenix_west")  # both ends; nothing between
    sierra = route_terms(state, data, 5)  # four hops from the home plaza, which is held
    assert sierra.transit_months == 0 and sierra.held_plazas == ("sierra_sinaloa",)


def test_risk_is_clamped(data: GameData) -> None:
    state = started(data)
    for plaza in data.plazas.plazas:
        state = hold(state, plaza.id)
    for route in data.routes.routes:
        assert 0 <= route_terms(state, data, route.id).risk_bp <= BP


# --- crews and capacity ---------------------------------------------------------------------


def crewed(data: GameData) -> CoreState:
    """Every starting member in crew unit 1, which works route 1."""
    state = org_action(started(data), CreateUnit("crew", "Drivers"), data)
    view = org_view(state)
    for pid in view.unit_of:
        if pid != view.root_leader_id:
            state = org_action(state, MoveMember(pid, 1), data)
    return act(state, data, AssignRouteCrew(1, 1))


def test_a_crew_raises_capacity(data: GameData) -> None:
    lb = data.balance.logistics
    route = route_def(data, 1)
    state = crewed(data)
    weight, count = crew_by_route(state, data, org_view(state))[1]
    assert count == 8 and weight == pytest.approx(0.5 + 1.0 + 6 * 0.25)  # the leader stays on top
    crew_bp = crew_factor_bp(data, route, weight)
    assert crew_bp == int(weight * BP / lb.crew_needed["cross_border_trucking"])
    assert capacity_lots(data, route, 0, BP) == 300 * lb.uncrewed_bp // BP
    term = lb.uncrewed_bp + (BP - lb.uncrewed_bp) * crew_bp // BP
    assert capacity_lots(data, route, crew_bp, BP) == 300 * term // BP
    assert capacity_lots(data, route, BP, BP) == 300
    assert crew_by_route(started(data), data, org_view(started(data))) == {}


def test_a_dissolved_crew_leaves_the_route(data: GameData) -> None:
    state = crewed(data)
    assert state.sub(Logistics).route(1).crew_unit_id == 1  # type: ignore[union-attr]
    view = org_view(state)
    for pid in view.unit_of:
        if pid != view.root_leader_id:
            state = org_action(state, MoveMember(pid, None), data)
    state = tidy_routes(org_action(state, DissolveUnit(1), data))
    assert state.sub(Logistics).route(1).crew_unit_id is None  # type: ignore[union-attr]


# --- the month: flow ------------------------------------------------------------------------


def test_flow_ships_loses_its_seizure_share_and_arrives_after_transit(data: GameData) -> None:
    state = with_stock(no_cash(started(data)), 100)
    after, entries, logs = month(state, data)
    lg = after.sub(Logistics)
    # PL-M5b: the route's seized rate (PL-M3c's flat rate with the agency disabled)
    seized_bp, _ = seizure_rates(state, data, 1, route_terms(state, data, 1).risk_bp, "cannabis")
    lost = 100 * seized_bp // BP
    (c,) = lg.in_transit
    assert (c.kind, c.lots, c.named, c.due_turn, c.crew_unit_id) == (
        "cargo",
        100 - lost,
        False,
        1,
        NO_CREW,
    )
    assert after.sub(Supply).stock_of("cannabis").lots == 0
    assert lg.month.lots_shipped == 100 and lg.month.lots_lost == lost and lg.month.named == 0
    terms = route_terms(state, data, 1)
    bulk = next(p.bulk for p in data.products.products if p.key == "cannabis")
    haul = 100 * haul_per_lot_cents(data, terms, bulk)
    toll = toll_cents(data, terms, 100 * cannabis_lot(data))
    assert amount(entries, LOGISTICS, "Haul") == haul and amount(entries, LOGISTICS, "Toll") == toll
    assert lg.month.cost_cents == haul + toll == lg.month.shipped("cannabis")[1]
    assert lg.routes[0].last_lots == 100 and lg.routes[0].last_lost_lots == lost
    assert logs == ()
    later, _, _ = month(replace(after, turn=1), data)
    assert later.sub(Logistics).stock_at(1, "cannabis").lots == 100 - lost
    assert not later.sub(Logistics).in_transit


def test_flow_draws_nothing(data: GameData) -> None:
    state = with_stock(started(data), 100)
    a, b = month(state, data, 500_000, seed=1)[0], month(state, data, 500_000, seed=2)[0]
    assert state_digest(a) == state_digest(b)


def test_a_load_and_capacity_limit_what_leaves(data: GameData) -> None:
    state = with_stock(no_cash(started(data)), 10_000)
    cap = capacity_lots(data, route_def(data, 1), 0, 10_000)
    after, _, logs = month(state, data)
    route = after.sub(Logistics).routes[0]
    assert route.last_lots == route.last_capacity_lots <= cap
    assert after.sub(Supply).stock_of("cannabis").lots == 10_000 - route.last_lots
    assert logs == ("route_full",)
    loaded = act(state, data, SetRouteLoad(1, "cannabis", 10))
    after, _, logs = month(loaded, data)
    assert after.sub(Logistics).routes[0].last_lots == 10 and logs == ()


def test_transit_zero_arrives_the_same_month(data: GameData) -> None:
    state = act(no_cash(started(data)), data, OpenRouteAction(8))
    state = act(state, data, CloseRoute(1))
    after, _, _ = month(with_stock(state, 10), data)
    assert after.sub(Logistics).stock_at(1, "cannabis").lots == 10 - 10 * 500 // BP
    assert not after.sub(Logistics).in_transit


# --- cash home ------------------------------------------------------------------------------


def test_cash_comes_home_as_its_own_shipment(data: GameData) -> None:
    lb = data.balance.logistics
    state = started(data)
    after, entries, _ = month(state, data, away=1_000_000)
    lg = after.sub(Logistics)
    seized_bp, _ = seizure_rates(state, data, 1, route_terms(state, data, 1).risk_bp, None)
    lost = 1_000_000 * seized_bp // BP  # PL-M5b: the route's seized rate
    (c,) = lg.in_transit
    assert (c.kind, c.cents, c.due_turn) == ("cash", 1_000_000 - lost, 1)
    terms = route_terms(state, data, 1)
    cost = 1_000_000 * lb.cash_cost_bp // BP + toll_cents(data, terms, 1_000_000)
    assert amount(entries, LOGISTICS, "Cash run") == cost == lg.month.cost_cents
    assert amount(entries, LOSSES) == lost == lg.month.cash_lost_cents
    # next month: the cash lands, and only what is not already in transit leaves again
    later, entries, logs = month(replace(after, turn=1), data, away=1_000_000 - lost)
    assert amount(entries, DIRTY_CASH, "Cash home") == 1_000_000 - lost
    assert "first_cash_home" in logs and later.sub(Logistics).ever_cash_home
    assert all(c.departed_turn == 1 for c in later.sub(Logistics).in_transit)
    assert later.sub(Logistics).cash_in_transit() == 0  # all of it was already on the road


def test_every_entry_balances_in_the_dirty_book(data: GameData) -> None:
    state = with_stock(started(data), 100)
    _, entries, _ = month(state, data, away=1_000_000)
    assert entries
    for e in entries:
        assert e.book == DIRTY and sum(x.amount for x in e.lines) == 0


# --- named shipments ------------------------------------------------------------------------


def test_stage_and_threshold_name_a_shipment(data: GameData) -> None:
    state = with_stock(no_cash(started(data)), 140)
    assert stage(state, data) == 1
    after, _, _ = month(state, data)
    assert not any(c.named for c in after.sub(Logistics).in_transit)  # nothing named at stage 1
    big = with_extra_members(state, 20)
    assert stage(big, data) == 2
    after, _, _ = month(big, data)
    (c,) = after.sub(Logistics).in_transit
    shipped = after.sub(Logistics).routes[0].last_lots
    lot = cannabis_lot(data)
    assert c.named and c.lots == shipped and c.value_cents == shipped * lot  # none lost
    threshold = data.balance.logistics.named_threshold.cargo_cents[1] or 0
    assert c.value_cents >= threshold
    assert after.sub(Logistics).month.named == 1
    small = with_stock(big, (threshold - 1) // lot)  # below the stage-2 threshold: flow
    (c,) = month(small, data)[0].sub(Logistics).in_transit
    assert not c.named


def test_outcome_bands_and_the_crews_cut(data: GameData) -> None:
    lb = data.balance.logistics
    o = lb.outcomes
    bands = dict(outcome_bands(lb, 0))
    assert bands["seized"] == o.seizure_bp
    assert bands["delayed"] == o.seizure_bp + o.partial_bp + o.stolen_bp + o.delayed_bp
    full = dict(outcome_bands(lb, BP))
    cut = BP - o.crew_cut_bp
    assert full["delayed"] == o.seizure_bp + o.partial_bp + (o.stolen_bp + o.delayed_bp) * cut // BP


def test_outcomes_are_seeded_and_independent(data: GameData) -> None:
    lb = data.balance.logistics
    rng = rng_factory(3)
    first = [draw_outcome(rng, lb, 5, i, 0) for i in range(1, 2001)]
    assert first == [draw_outcome(rng_factory(3), lb, 5, i, 0) for i in range(1, 2001)]
    assert draw_outcome(rng, lb, 5, 7, 0) == first[6]  # another shipment's draws change nothing
    counts: Counter[str] = Counter(name for name, _ in first)
    o = lb.outcomes
    for name, rate in (("seized", o.seizure_bp), ("delayed", o.delayed_bp)):
        assert abs(counts[name] / 2000 - rate / BP) < 0.03, name
    lo, hi = o.partial_share_bp
    assert all(lo <= s <= hi for name, s in first if name == "partly_seized")
    assert all(s == 0 for name, s in first if name != "partly_seized")


def named(state: CoreState, kind: str, outcome: str, share: int = 0) -> CoreState:
    c = Consignment(
        id=50,
        route_id=1,
        kind=kind,  # type: ignore[arg-type]
        product="cannabis" if kind == "cargo" else "",
        lots=100 if kind == "cargo" else 0,
        quality_bp=5000,
        cents=0 if kind == "cargo" else 4_000_000,
        departed_turn=state.turn - 1,
        due_turn=state.turn,
        named=True,
        crew_unit_id=NO_CREW,
        crew_weight_c=0,
        crew_bp=0,
        value_cents=2_000_000 if kind == "cargo" else 4_000_000,
        outcome=outcome,  # type: ignore[arg-type]
        loss_share_bp=share,
    )
    lg = state.sub(Logistics)
    return state.with_sub(replace(lg, in_transit=(c,), next_shipment_id=51))


@pytest.mark.parametrize(
    ("outcome", "share", "lots_lost"),
    [("arrived", 0, 0), ("partly_seized", 4000, 40), ("seized", 0, 100), ("stolen", 0, 100)],
)
def test_a_named_cargo_resolves_when_due(
    data: GameData, outcome: str, share: int, lots_lost: int
) -> None:
    state = no_cash(named(replace(started(data), turn=3), "cargo", outcome, share))
    after, _, logs = month(state, data)
    lg = after.sub(Logistics)
    (r,) = lg.results
    assert (r.id, r.outcome, r.lost_lots, r.resolved_turn) == (50, outcome, lots_lost, 3)
    assert lg.stock_at(1, "cannabis").lots == 100 - lots_lost
    assert lg.month.lots_lost == lots_lost and logs == ("shipment_result",)


def test_a_named_cash_shipment_lost_posts_the_loss(data: GameData) -> None:
    state = named(replace(started(data), turn=3), "cash", "seized")
    _, entries, _ = month(state, data, away=4_000_000)
    assert amount(entries, LOSSES, "Cash lost") == 4_000_000
    assert amount(entries, DIRTY_CASH, "Cash home") == 0
    state = named(replace(started(data), turn=3), "cash", "partly_seized", 2500)
    after, entries, logs = month(state, data, away=4_000_000)
    assert amount(entries, LOSSES, "Cash lost") == 1_000_000
    assert amount(entries, DIRTY_CASH, "Cash home") == 3_000_000
    assert after.sub(Logistics).results[0].lost_cents == 1_000_000
    assert "first_cash_home" in logs


def test_a_delay_holds_a_shipment_back_once(data: GameData) -> None:
    state = no_cash(named(replace(started(data), turn=3), "cargo", "delayed"))
    after, _, logs = month(state, data)
    (c,) = after.sub(Logistics).in_transit
    assert c.delayed and c.due_turn == 4 and logs == ("shipment_delayed",)
    later, _, logs = month(replace(after, turn=4), data)
    (r,) = later.sub(Logistics).results
    assert r.outcome == "delayed" and r.lost_lots == 0 and r.resolved_turn == 4
    assert later.sub(Logistics).stock_at(1, "cannabis").lots == 100


def test_the_view_hides_an_outcome_until_it_is_due(data: GameData) -> None:
    state = no_cash(named(replace(started(data), turn=2), "cargo", "seized"))
    state = replace(state, turn=1)
    view = shipments_view(state, data, 0)
    (c,) = view.in_transit
    assert not hasattr(c, "outcome") and not hasattr(c, "loss_share_bp")


# --- actions --------------------------------------------------------------------------------


def test_route_actions(data: GameData) -> None:
    state = act(started(data), data, OpenRouteAction(5))
    assert [r.route_id for r in state.sub(Logistics).routes] == [1, 5]
    state = act(state, data, SetRouteLoad(5, "cannabis", 10))
    assert state.sub(Logistics).route(5).loads == (("cannabis", 10),)  # type: ignore[union-attr]
    state = act(state, data, SetRouteLoad(5, "cannabis", None))
    assert state.sub(Logistics).route(5).loads == ()  # type: ignore[union-attr]
    state = act(state, data, SetRouteCash(5, False))
    assert not state.sub(Logistics).route(5).cash  # type: ignore[union-attr]
    state = act(state, data, CloseRoute(5))
    assert [r.route_id for r in state.sub(Logistics).routes] == [1]


def test_route_refusals_change_nothing(data: GameData) -> None:
    state = act(started(data), data, OpenRouteAction(2))  # a tunnel
    state = act(state, data, OpenRouteAction(9))  # a cash run
    refused(state, data, OpenRouteAction(2), LogisticsRuleError)
    refused(state, data, OpenRouteAction(99), RouteNotFoundError)
    refused(state, data, CloseRoute(5), RouteNotFoundError)
    refused(state, data, SetRouteCash(2, True), LogisticsRuleError)
    refused(state, data, SetRouteLoad(9, "cannabis", 5), LogisticsRuleError)
    refused(state, data, SetRouteLoad(2, "cannabis", -1), InvalidActionError)
    refused(state, data, SetRouteLoad(2, "gold", 5), InvalidActionError)
    refused(state, data, AssignRouteCrew(2, 99), SimError)
    refused(state, data, AssignRouteCrew(2, ROOT_CREW), LogisticsRuleError)  # the root crews site 1
    region = org_action(
        with_extra_members(state, 20), CreateUnit("region", "North", zone="producing_region"), data
    )
    refused(region, data, AssignRouteCrew(2, 1), LogisticsRuleError)
    busy = named(state, "cargo", "arrived")
    refused(busy, data, CloseRoute(1), LogisticsRuleError)


def test_a_unit_moves_from_one_route_to_another(data: GameData) -> None:
    state = act(crewed(data), data, OpenRouteAction(5))
    state = act(state, data, AssignRouteCrew(5, 1))
    lg = state.sub(Logistics)
    assert lg.route(1).crew_unit_id is None and lg.route(5).crew_unit_id == 1  # type: ignore[union-attr]


# --- KPIs, views and Explain ----------------------------------------------------------------


def test_the_kpis(data: GameData) -> None:
    played = play(data, 7, 4)
    kpis = dict(next(iter(played.results[-1].snapshot.entities)).kpis)
    month_ = played.state.sub(Logistics).month
    assert kpis["lots_shipped"] == month_.lots_shipped > 0
    assert kpis["logistics_cents"] == month_.cost_cents > 0
    assert kpis["cash_home_cents"] == month_.cash_home_cents > 0
    assert kpis["cash_away_cents"] >= 0
    assert LogisticsKpis().kpis(replace(played.state, turn=99), 1)["lots_shipped"] == 0


def test_explain_matches_the_route(data: GameData) -> None:
    state = hold(play(data, 7, 3).state, LOS_MOCHIS)
    for view in routes_view(state, data):
        cost = EXPLAINS["cost"](state, data, view.id)
        assert sum(x.value for x in cost.lines) == cost.total == view.haul_cents_per_lot
        transit = EXPLAINS["transit"](state, data, view.id)
        assert sum(x.value for x in transit.lines) == transit.total == view.transit_months
        risk = EXPLAINS["risk"](state, data, view.id)
        raw = sum(x.value for x in risk.lines)
        assert risk.total == view.risk_bp == min(BP, max(0, raw))
        cap = EXPLAINS["capacity"](state, data, view.id)
        base, crew, coord = (x.value for x in cap.lines)
        assert cap.total == base * crew * coord // BP**2 == view.capacity_lots

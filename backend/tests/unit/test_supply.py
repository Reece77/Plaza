"""PL-M3b: products and supply. The start, generated suppliers, the site actions and their
refusals, crew and coordination, supply delivery and the suppliers' record, output and
quality, demand, price and saturation, the entries, the KPIs, Explain, and the turn's draws.

The start: site 1, a makeshift field of cannabis (field cultivation) in Sierra Madre
(Sinaloa), plaza 4, worked by the root (Reece's decision 3)."""

from __future__ import annotations

from dataclasses import replace

import pytest
from simcore.kernel.errors import InvalidActionError, SimError
from simcore.kernel.hidden import hidden_names
from simcore.state import CoreState, state_digest

from plaza.sim.books import DIRTY, DIRTY_CASH
from plaza.sim.data_models import GameData
from plaza.sim.errors import SiteNotFoundError, SupplyRuleError
from plaza.sim.logistics import CASH_AWAY
from plaza.sim.logistics_state import Logistics, MarketStock
from plaza.sim.org_actions import CreateUnit, MoveMember
from plaza.sim.org_actions import apply_action as org_action
from plaza.sim.setup import new_game
from plaza.sim.streams import rng_factory
from plaza.sim.structure import org_view
from plaza.sim.supply import (
    SALES,
    SITE_RUNNING,
    SITE_WRITEOFFS,
    SITES,
    SUPPLY_COST,
    ProductionKpis,
    crew_by_site,
    crew_factor_bp,
    delivery_chance_bp,
    demand_lots,
    order_units,
    price_terms,
    production_month,
    quality_factor_bp,
    sales_month,
    supplier_month,
    tidy_sites,
    tier_of,
    wanted_lots,
)
from plaza.sim.supply_actions import (
    AssignSiteCrew,
    CloseSite,
    OpenSite,
    SetSellCap,
    SetSitePlan,
    SupplyAction,
    UpgradeSite,
    apply_action,
)
from plaza.sim.supply_crews import site_exposure_bp, site_of_members
from plaza.sim.supply_data import BP
from plaza.sim.supply_state import PRECURSOR_SLOT, ROOT_CREW, Stock, Supplier, Supply
from plaza.sim.supply_views import (
    explain_margin,
    explain_output,
    explain_quality,
    markets_view,
    sites_view,
    supply_chain_view,
)
from plaza.sim.territory_actions import AssignUnit
from plaza.sim.territory_actions import apply_action as terr_action
from plaza.sim.world_data import Product
from tests.support import play, started

HOME, CULIACAN = 4, 1
CASH = 10**10  # plenty: the refusals tested are not about cash
FENTANYL_TURN = 96  # January 2014: fentanyl and the synthetic-opioid era are open


def act(
    state: CoreState, data: GameData, action: SupplyAction, cash: int = CASH
) -> tuple[CoreState, tuple[object, ...]]:
    state, entries, _ = apply_action(state, action, data, cash)
    return state, entries


def refused(
    state: CoreState, data: GameData, action: SupplyAction, error: type[SimError], cash: int = CASH
) -> None:
    before = state_digest(state)
    with pytest.raises(error):
        apply_action(state, action, data, cash)
    assert state_digest(state) == before


def meth_lab(home: int = HOME) -> OpenSite:
    return OpenSite(home, "small_lab", "small_lab", "methamphetamine", "ephedrine_era")


# --- the start and the suppliers -----------------------------------------------------------


def test_the_start_site(data: GameData) -> None:
    supply = started(data).sub(Supply)
    (site,) = supply.sites
    assert (site.id, site.plaza_id, site.kind, site.tier) == (1, HOME, "field", "makeshift")
    assert (site.product, site.family, site.crew_unit_id) == (
        "cannabis",
        "field_cultivation",
        ROOT_CREW,
    )
    assert site.book_value_cents == 0 and site.last_turn == -1 and supply.next_site_id == 2
    assert dict(site.suppliers).keys() == {"cultivation_inputs"}


def test_a_producer_starts_at_small_lab(data: GameData) -> None:
    game = new_game(
        name="p",
        master_seed=7,
        org_name="O",
        leader_name="L",
        background="producer",
        scenario_id=data.scenarios.default_scenario,
        difficulty=data.scenarios.default_difficulty,
        ironman=False,
        data=data,
    )
    assert game.state.sub(Supply).sites[0].tier == "small_lab"


def test_suppliers_are_generated_per_node_with_a_hidden_reliability(data: GameData) -> None:
    supply = started(data).sub(Supply)
    terms = data.balance.supply.suppliers
    later = {n.node for n in data.precursor_eras.nodes}  # PL-M12: they join from 2017
    for p in data.precursors.precursors:
        n = sum(1 for s in supply.suppliers if s.node == p.key)
        if p.key in later:
            assert n == 0, p.key
            continue
        assert terms.per_precursor[0] <= n <= terms.per_precursor[1]
    for c in data.reagent_categories.categories:
        n = sum(1 for s in supply.suppliers if s.node == c.key)
        assert terms.per_category[0] <= n <= terms.per_category[1]
    assert "reliability_bp" in hidden_names(Supplier)
    for s in supply.suppliers:
        assert terms.price_bp[0] <= s.price_bp <= terms.price_bp[1]
        assert terms.reliability_bp[0] <= s.reliability_bp <= terms.reliability_bp[1]
    fentanyl = [s for s in supply.suppliers if s.node in ("npp", "anpp")]
    assert fentanyl and all(s.available_turn == 84 for s in fentanyl)  # January 2013
    assert len({s.name for s in supply.suppliers}) == len(supply.suppliers)


def test_suppliers_are_seeded(data: GameData) -> None:
    a = started(data, 7).sub(Supply).suppliers
    assert a == started(data, 7).sub(Supply).suppliers
    assert a != started(data, 8).sub(Supply).suppliers


# --- actions --------------------------------------------------------------------------------


def test_open_upgrade_and_close_post_to_the_dirty_book(data: GameData) -> None:
    state = started(data)
    state, entries = act(state, data, meth_lab())
    (opened,) = entries
    small = tier_of(data, "small_lab")
    assert opened.book == DIRTY  # type: ignore[attr-defined]
    assert {(x.account, x.amount) for x in opened.lines} == {  # type: ignore[attr-defined]
        (SITES, small.setup_cents),
        (DIRTY_CASH, -small.setup_cents),
    }
    site = state.sub(Supply).site(2)
    assert site is not None and site.crew_unit_id is None and site.plan_pct == 100
    assert dict(site.suppliers).keys() == {
        PRECURSOR_SLOT,
        "bulk_solvents",
        "industrial_acids_and_bases",
        "controlled_reagents",
    }
    refused(state, data, UpgradeSite(2, "industrial"), SupplyRuleError)  # another kind's tier
    refused(state, data, UpgradeSite(1, "industrial"), SupplyRuleError)  # skips small_lab
    state, (up,) = act(state, data, UpgradeSite(1, "small_lab"))
    diff = small.setup_cents - tier_of(data, "makeshift").setup_cents
    assert {(x.account, x.amount) for x in up.lines} == {  # type: ignore[attr-defined]
        (SITES, diff),
        (DIRTY_CASH, -diff),
    }
    state, (gone,) = act(state, data, CloseSite(2))
    assert {(x.account, x.amount) for x in gone.lines} == {  # type: ignore[attr-defined]
        (SITE_WRITEOFFS, small.setup_cents),
        (SITES, -small.setup_cents),
    }
    assert [s.id for s in state.sub(Supply).sites] == [1]
    state, (off,) = act(state, data, CloseSite(1))  # the start site was free: only the upgrade
    assert {(x.account, x.amount) for x in off.lines} == {  # type: ignore[attr-defined]
        (SITE_WRITEOFFS, diff),
        (SITES, -diff),
    }
    assert state.sub(Supply).sites == ()
    state, none = act(started(data), data, CloseSite(1))
    assert none == ()


def test_open_site_refusals_change_nothing(data: GameData) -> None:
    state = started(data)
    refused(state, data, meth_lab(CULIACAN), SupplyRuleError)  # not held
    refused(state, data, meth_lab(), SupplyRuleError, cash=0)
    refused(state, data, replace(meth_lab(), site_kind="mine"), InvalidActionError)
    refused(state, data, replace(meth_lab(), product="tea"), InvalidActionError)
    refused(
        state, data, OpenSite(HOME, "small_lab", "small_lab", "fentanyl", "synthetic_opioid_era"),
        SupplyRuleError,
    )  # fmt: skip  # not traded before 2013
    refused(state, data, replace(meth_lab(), site_kind="field"), SupplyRuleError)
    refused(state, data, replace(meth_lab(), tier="industrial"), SupplyRuleError)
    refused(state, data, replace(meth_lab(), family="field_cultivation"), SupplyRuleError)
    refused(state, data, replace(meth_lab(), family="p2p_era"), SupplyRuleError)  # from 2009
    later = replace(state, turn=FENTANYL_TURN)
    act(later, data, OpenSite(HOME, "small_lab", "small_lab", "fentanyl", "synthetic_opioid_era"))
    act(later, data, replace(meth_lab(), family="p2p_era"))


def test_plan_suppliers_family_and_sell_cap(data: GameData) -> None:
    state, _ = act(replace(started(data), turn=48), data, meth_lab())  # 2010: P2P era open
    supply = state.sub(Supply)
    pseudo = next(s for s in supply.suppliers if s.node == "pseudoephedrine")
    p2p = next(s for s in supply.suppliers if s.node == "p2p")
    solvent = next(s for s in supply.suppliers if s.node == "bulk_solvents")
    state, _ = act(state, data, SetSitePlan(2, 60, suppliers=((PRECURSOR_SLOT, pseudo.id),)))
    site = state.sub(Supply).site(2)
    assert site is not None and site.plan_pct == 60
    assert site.supplier_for(PRECURSOR_SLOT) == pseudo.id
    refused(state, data, SetSitePlan(2, 101), InvalidActionError)
    refused(state, data, SetSitePlan(2, 50, suppliers=((PRECURSOR_SLOT, p2p.id),)), SupplyRuleError)
    refused(
        state, data, SetSitePlan(2, 50, suppliers=(("cultivation_inputs", 1),)), SupplyRuleError
    )
    refused(
        state, data, SetSitePlan(2, 50, suppliers=(("bulk_solvents", pseudo.id),)), SupplyRuleError
    )
    refused(state, data, SetSitePlan(9, 50), SiteNotFoundError)
    state, _ = act(state, data, SetSitePlan(2, 50, suppliers=(("bulk_solvents", solvent.id),)))
    # a new family resets the inputs to the lowest-id trading supplier of each
    state, _ = act(state, data, SetSitePlan(2, 50, family="p2p_era"))
    site = state.sub(Supply).site(2)
    assert site is not None and site.family == "p2p_era"
    p2p_first = min(s.id for s in supply.suppliers if s.node == "p2p")
    assert site.supplier_for(PRECURSOR_SLOT) == p2p_first
    state, _ = act(state, data, SetSellCap("cannabis", 10))
    assert state.sub(Supply).sell_cap("cannabis") == 10
    state, _ = act(state, data, SetSellCap("cannabis", None))
    assert state.sub(Supply).sell_cap("cannabis") is None
    refused(state, data, SetSellCap("cannabis", -1), InvalidActionError)
    refused(state, data, SetSellCap("tea", 5), InvalidActionError)


def test_crew_assignment(data: GameData) -> None:
    state = org_action(started(data), CreateUnit("crew", "Lab"), data)
    for pid in (3, 4):
        state = org_action(state, MoveMember(pid, 1), data)
    state, _ = act(state, data, meth_lab())
    view = org_view(state)
    assert set(site_of_members(state, view).values()) == {1}  # unit 1 is unassigned: the root's
    state, _ = act(state, data, AssignSiteCrew(2, 1))
    crewed = state.sub(Supply).site(2)
    assert crewed is not None and crewed.crew_unit_id == 1
    where = site_of_members(state, org_view(state))
    assert where[3] == where[4] == 2 and all(s == 1 for p, s in where.items() if p not in (3, 4))
    crews = crew_by_site(state, data, org_view(state))
    assert crews[2] == (2.0, 2)  # two producers at full weight (decision 2)
    # moving the unit to another site frees the first
    state, _ = act(state, data, replace(meth_lab(), family="ephedrine_era"))
    state, _ = act(state, data, AssignSiteCrew(3, 1))
    s2, s3 = state.sub(Supply).site(2), state.sub(Supply).site(3)
    assert s2 is not None and s2.crew_unit_id is None
    assert s3 is not None and s3.crew_unit_id == 1
    # assigning the unit to a plaza without a site leaves no site crewed by it
    state, _ = terr_action(state, AssignUnit(1, CULIACAN), data)
    state = tidy_sites(state)
    s3 = state.sub(Supply).site(3)
    assert s3 is not None and s3.crew_unit_id is None
    refused(state, data, AssignSiteCrew(9, 1), SiteNotFoundError)


def test_the_root_works_only_a_home_site(data: GameData) -> None:
    state, _ = act(started(data), data, AssignSiteCrew(1, None))
    site = state.sub(Supply).site(1)
    assert site is not None and site.crew_unit_id is None
    assert site_of_members(state, org_view(state)) == {}
    state, _ = act(state, data, AssignSiteCrew(1, ROOT_CREW))
    assert set(site_of_members(state, org_view(state)).values()) == {1}
    state, _ = act(state, data, meth_lab())
    state, _ = act(state, data, AssignSiteCrew(2, ROOT_CREW))  # the root moves; site 1 is freed
    s1, s2 = state.sub(Supply).site(1), state.sub(Supply).site(2)
    assert s1 is not None and s1.crew_unit_id is None
    assert s2 is not None and s2.crew_unit_id == ROOT_CREW
    assert set(site_of_members(state, org_view(state)).values()) == {2}


def test_site_exposure(data: GameData) -> None:
    state, _ = act(started(data), data, meth_lab())  # site 2, no crew
    view = org_view(state)
    exposure = site_exposure_bp(state, data, view)
    assert exposure[view.root_leader_id] == BP  # type: ignore[index]
    assert {v for p, v in exposure.items() if p != view.root_leader_id} == {BP // 2}
    none = state.with_sub(Supply())
    assert set(site_exposure_bp(none, data, view).values()) == {0}


# --- the production month -------------------------------------------------------------------


def test_crew_wanted_and_order_arithmetic(data: GameData) -> None:
    tier = tier_of(data, "small_lab")
    assert crew_factor_bp(0.0, tier) == 0
    assert crew_factor_bp(tier.crew_needed / 2, tier) == BP // 2
    assert crew_factor_bp(tier.crew_needed * 3, tier) == BP
    assert wanted_lots(tier, 100, BP, BP) == tier.capacity_lots
    assert wanted_lots(tier, 50, BP, BP) == tier.capacity_lots // 2
    assert wanted_lots(tier, 100, BP // 2, BP // 2) == tier.capacity_lots // 4
    assert order_units(tier, 0) == 0
    assert order_units(tier, tier.capacity_lots) == tier.supply_count
    assert order_units(tier, 1) == 1  # rounded up


def test_production_posts_supply_and_running_cost_and_fills_stock(data: GameData) -> None:
    state = started(data)
    month = production_month(state, rng_factory(7), data, org_view(state))
    site = month.state.sub(Supply).sites[0]
    tier = tier_of(data, site.tier)
    assert site.last_turn == 0 and 0 < site.last_output_lots <= tier.capacity_lots
    assert 0 <= site.last_quality_bp <= min(tier.quality_ceiling_bp, 6000)
    accounts = {line.account for e in month.entries for line in e.lines}
    assert accounts == {SUPPLY_COST, SITE_RUNNING, DIRTY_CASH}
    for e in month.entries:
        assert e.book == DIRTY and sum(line.amount for line in e.lines) == 0
    running = sum(x.amount for e in month.entries for x in e.lines if x.account == SITE_RUNNING)
    supply_cost = sum(x.amount for e in month.entries for x in e.lines if x.account == SUPPLY_COST)
    assert running == tier.running_cents and supply_cost == site.last_supply_cents
    stock = month.state.sub(Supply).stock_of("cannabis")
    assert stock.lots == site.last_output_lots and stock.quality_bp == site.last_quality_bp


def test_a_site_without_supply_or_plan_makes_nothing(data: GameData) -> None:
    state = started(data)
    site = state.sub(Supply).sites[0]
    no_supplier = state.with_sub(state.sub(Supply).put_site(replace(site, suppliers=())))
    month = production_month(no_supplier, rng_factory(7), data, org_view(state))
    made = month.state.sub(Supply).sites[0]
    assert made.last_output_lots == 0 and made.last_supply_cents == 0
    assert made.last_supplied_bp == 0
    state, _ = act(state, data, SetSitePlan(1, 0))
    month = production_month(state, rng_factory(7), data, org_view(state))
    idle = month.state.sub(Supply).sites[0]
    assert idle.last_wanted_lots == 0 and idle.last_output_lots == 0
    assert all(x.account != SUPPLY_COST for e in month.entries for x in e.lines)
    supplier = month.state.sub(Supply).supplier(dict(site.suppliers)["cultivation_inputs"])
    assert supplier is not None and supplier.months_ordered == 0


def test_supplier_records_and_short_deliveries(data: GameData) -> None:
    played = play(data, 7, 36)
    supply = played.state.sub(Supply)
    used = [s for s in supply.suppliers if s.months_ordered]
    assert used
    for s in supply.suppliers:
        assert 0 <= s.units_delivered <= s.units_ordered
    logs = [i for r in played.results for i in r.log_items if i.template == "supplier_short"]
    short = sum(s.units_ordered - s.units_delivered for s in used)
    assert (short > 0) == bool(logs)


def test_delivery_chance_falls_with_scheduling_risk(data: GameData) -> None:
    supply = started(data).sub(Supply)
    ephedrine = next(s for s in supply.suppliers if s.node == "ephedrine")
    solvent = next(s for s in supply.suppliers if s.node == "bulk_solvents")
    assert delivery_chance_bp(data, ephedrine) < ephedrine.reliability_bp
    assert delivery_chance_bp(data, solvent) == solvent.reliability_bp
    deliveries = supplier_month(rng_factory(7), data, supply, 0)
    trading = {s.id for s in supply.suppliers if s.available_turn <= 0}
    assert set(deliveries) == trading
    lo, hi = data.balance.supply.suppliers.partial_bp
    assert all(lo <= d.share_bp <= hi for d in deliveries.values())


# --- the market month ----------------------------------------------------------------------


def test_demand_price_and_saturation(data: GameData) -> None:
    market = data.markets.markets[0]
    cannabis = data.products.product("cannabis")
    assert cannabis is not None
    series = next(d for d in market.demand if d.product == "cannabis")
    assert demand_lots(series, 100, 0) == series.base_lots
    assert demand_lots(series, 200, 0) == 2 * series.base_lots
    assert demand_lots(series, 100, -BP) == 0
    q = [quality_factor_bp(data, cannabis, market, q) for q in (0, 2500, 5000, 7500)]
    assert q == sorted(q) and q[1] == BP  # standard is the reference
    alone = price_terms(data, cannabis, market, 5000, 0, 1000, year=2006)
    half = price_terms(data, cannabis, market, 5000, 500, 1000, year=2006)
    full = price_terms(data, cannabis, market, 5000, 1000, 1000, year=2006)
    assert alone.price_cents > half.price_cents > full.price_cents > 0
    assert full.saturation_bp == BP - series.saturation_bp


def test_a_lines_later_saturation_starts_in_january_of_its_year(data: GameData) -> None:
    """PL-M20: cannabis saturates less from 2017, on every seed's market; before it, and on a
    line without a later value, the price is as it was."""
    market = data.markets.markets[0]
    cannabis, heroin = (data.products.product(k) for k in ("cannabis", "heroin"))
    assert cannabis is not None and heroin is not None
    series = market.series("cannabis")
    assert series is not None and series.later_saturation is not None
    later = series.later_saturation
    assert later.saturation_bp < series.saturation_bp

    def left(product: Product, year: int) -> int:
        return price_terms(data, product, market, 5000, 1000, 1000, year=year).saturation_bp

    assert left(cannabis, later.from_year - 1) == BP - series.saturation_bp
    assert left(cannabis, later.from_year) == left(cannabis, 2035) == BP - later.saturation_bp
    assert left(heroin, 2006) == left(heroin, 2035)


def test_sales_sell_stock_up_to_demand_and_the_cap(data: GameData) -> None:
    """PL-M3c: only lots that have reached the market sell, and the proceeds are dirty cash
    away from home; there is no flat transit any more."""
    state = started(data)
    supply = state.sub(Supply).put_stock(Stock("cannabis", 50, 5000, False))  # home: unsold
    logistics = state.sub(Logistics).put_stock(MarketStock(1, "cannabis", 300, 5000))
    state = state.with_sub(supply).with_sub(logistics)
    month = sales_month(state, rng_factory(7), data)
    mm = month.state.sub(Supply).market(1, "cannabis")
    assert mm is not None and mm.sold_lots == 300 and mm.quality_bp == 5000
    assert month.state.sub(Logistics).stock_at(1, "cannabis").lots == 0
    assert month.state.sub(Supply).stock_of("cannabis").lots == 50  # home stock never sells
    assert [i.template for i in month.log] == ["first_sale"]
    revenue = sum(x.amount for e in month.entries for x in e.lines if x.account == SALES)
    away = sum(x.amount for e in month.entries for x in e.lines if x.account == CASH_AWAY)
    assert -revenue == away == mm.revenue_cents == 300 * mm.price_cents
    assert {x.account for e in month.entries for x in e.lines} == {SALES, CASH_AWAY}
    assert mm.transit_cents == 0
    capped = state.with_sub(state.sub(Supply).with_sell_cap("cannabis", 120))
    month = sales_month(capped, rng_factory(7), data)
    assert month.state.sub(Logistics).stock_at(1, "cannabis").lots == 180
    meth = month.state.sub(Supply).market(1, "methamphetamine")
    assert meth is not None and meth.sold_lots == 0 and meth.demand_lots > 0
    assert month.state.sub(Supply).market(1, "fentanyl") is None  # not traded in 2006


def test_the_kpis(data: GameData) -> None:
    played = play(data, 7, 3)
    kpis = dict(next(iter(played.results[-1].snapshot.entities)).kpis)
    supply = played.state.sub(Supply)
    assert kpis["sites"] == 1
    assert kpis["lots_sold"] == kpis["lots_sold.cannabis"] > 0
    assert kpis["sales_cents"] == kpis["sales_cents.cannabis"]
    assert "price_cents.fentanyl" not in kpis
    assert ProductionKpis(data).key == "production"
    assert supply.sites[0].last_output_lots == kpis["output_lots"]


# --- views and Explain ----------------------------------------------------------------------


def test_explain_matches_the_month(data: GameData) -> None:
    state = play(data, 7, 6).state
    site = state.sub(Supply).sites[0]
    out = explain_output(state, data, 1)
    capacity, plan, crew, coord, supplied, local = (x.value for x in out.lines)
    wanted = capacity * plan * crew * coord // BP**3
    assert wanted == site.last_wanted_lots
    assert out.total == min(wanted * supplied // BP * local // BP, capacity)
    assert out.total == site.last_output_lots
    quality = explain_quality(state, data, 1)
    assert sum(x.value for x in quality.lines) == quality.total == site.last_quality_bp
    margin = explain_margin(state, data, "us_southwest", "cannabis")
    first, *rest = (x.value for x in margin.lines)
    assert margin.total == first - sum(rest)
    with pytest.raises(SupplyRuleError):
        explain_output(started(data), data, 1)  # no month yet
    with pytest.raises(SiteNotFoundError):
        explain_quality(state, data, 9)
    with pytest.raises(SupplyRuleError):
        explain_margin(state, data, "us_southwest", "fentanyl")


def test_views_carry_no_reliability(data: GameData) -> None:
    state = play(data, 7, 2).state
    chain = supply_chain_view(state, data)
    for node in chain.nodes:
        for s in node.suppliers:
            assert not hasattr(s, "reliability_bp")
    assert {e.kind for e in chain.edges} == {"requires", "accepts"}
    sites = sites_view(state, data)
    assert sites.home_plaza_id == HOME and [s.id for s in sites.sites] == [1]
    (market,) = markets_view(state, data)
    assert [p.product for p in market.products] == [
        "cannabis",
        "methamphetamine",
        "fentanyl",
        "heroin",
        "cocaine",
    ]  # PL-M7c: heroin and cocaine join


def test_production_and_sales_are_seeded(data: GameData) -> None:
    a = play(data, 5, 12).state.sub(Supply)
    b = play(data, 5, 12).state.sub(Supply)
    c = play(data, 6, 12).state.sub(Supply)
    assert a == b
    assert a.sites[0].last_output_noise_bp != c.sites[0].last_output_noise_bp or a != c


def _months(data: GameData, state: CoreState, seed: int, n: int) -> list[CoreState]:
    """`n` supply months (production then sales) on the pure functions, one state a month."""
    rng, out = rng_factory(seed), []
    for _ in range(n):
        state = production_month(state, rng, data, org_view(state)).state
        state = replace(sales_month(state, rng, data).state, turn=state.turn + 1)
        out.append(state)
    return out


def test_one_sites_draws_do_not_change_when_another_opens(data: GameData) -> None:
    alone = _months(data, started(data), 3, 6)
    state, _ = act(started(data), data, meth_lab())
    state, _ = act(state, data, AssignSiteCrew(2, ROOT_CREW))
    state, _ = act(state, data, AssignSiteCrew(1, ROOT_CREW))  # site 1 keeps the root
    both = _months(data, state, 3, 6)
    for a, b in zip(alone, both, strict=True):
        s1a, s1b = a.sub(Supply).site(1), b.sub(Supply).site(1)
        assert s1a is not None and s1b is not None
        assert (s1a.last_output_noise_bp, s1a.last_quality_noise_bp) == (
            s1b.last_output_noise_bp,
            s1b.last_quality_noise_bp,
        )


def test_demand_draws_do_not_depend_on_play(data: GameData) -> None:
    played = _months(data, started(data), 4, 6)
    held_back, _ = act(started(data), data, SetSellCap("cannabis", 0))
    held_back, _ = act(held_back, data, SetSitePlan(1, 0))
    idle = _months(data, held_back, 4, 6)
    for a, b in zip(played, idle, strict=True):
        for m in a.sub(Supply).markets:
            other = b.sub(Supply).market(m.market_id, m.product)
            assert other is not None and other.demand_noise_bp == m.demand_noise_bp
            assert other.demand_lots == m.demand_lots
    assert idle[-1].sub(Supply).market(1, "cannabis").sold_lots == 0  # type: ignore[union-attr]


def test_supply_moves_no_other_draw(data: GameData) -> None:
    """With the start site gone (no production, sales or supply costs), every other sub-state
    plays exactly as with it: supply draws only on its own streams (rows 20, 21 and 31)."""
    with_site = play(data, 2, 12).state
    without = play(data, 2, 12, start=lambda s: s.with_sub(Supply())).state
    assert without.sub(Supply).sites == ()
    for key in ("members", "org", "leadership", "recruitment", "territory"):
        assert with_site.subs[key] == without.subs[key], key

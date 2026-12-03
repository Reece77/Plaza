"""PL-M3a: territory. The start, the player's actions and their refusals, who works a plaza,
the control and loyalty targets, drift, contests and claims, yield and its entries, the KPIs,
Explain, the months-to-held range, plaza exposure and familiarity.

The starting crew (balance members.start_crew): 1 the leader, 2 a cell leader, 3 a producer,
4 a producer, 5 a courier, 6 a distributor, 7 a distributor, 8 an enforcer, 9 a lookout. The
start plaza is Sierra Madre (Sinaloa), plaza 4; its neighbours are Culiacán (1), Sierra
Madre (Durango) (5) and Sierra Madre (Chihuahua) (6)."""

from __future__ import annotations

from dataclasses import replace

import pytest
from simcore.kernel.errors import InvalidActionError, NotFoundError, SimError
from simcore.state import CoreState, state_digest

from plaza.sim.books import DIRTY, DIRTY_CASH
from plaza.sim.data_models import GameData
from plaza.sim.errors import PlazaNotFoundError, TerritoryRuleError
from plaza.sim.members import Members, work_month
from plaza.sim.org_actions import CreateUnit, DissolveUnit, MoveMember
from plaza.sim.org_actions import apply_action as org_action
from plaza.sim.streams import rng_factory
from plaza.sim.structure import org_view
from plaza.sim.supply_state import Supply
from plaza.sim.territory import (
    PATRONAGE,
    PLAZA_TAX,
    PLAZA_UPKEEP,
    TerritoryKpis,
    control_target,
    drift,
    garrison,
    loyalty_target,
    months_to_held,
    plaza_by_id,
    plaza_exposure_bp,
    plaza_of_members,
    tax_base_cents,
    territory_month,
    yield_breakdown,
)
from plaza.sim.territory_actions import (
    AssignUnit,
    ReleasePlaza,
    SetHomePlaza,
    SetPlazaSpending,
    SetTaxLevel,
    TerritoryAction,
    apply_action,
)
from plaza.sim.territory_data import BP
from plaza.sim.territory_state import UNALIGNED, PlazaHold, Territory
from plaza.sim.territory_views import explain_control, explain_yield, territory_view
from tests.support import play_from, started

HOME, CULIACAN, DURANGO_SIERRA, NOGALES = 4, 1, 5, 13


def act(state: CoreState, data: GameData, *actions: TerritoryAction) -> CoreState:
    for a in actions:
        state, _ = apply_action(state, a, data)
    return state


def with_crew(data: GameData, members: tuple[int, ...] = (8, 9, 3)) -> tuple[CoreState, int]:
    """The start, plus a crew (unit 1) of the given members, at the root."""
    state = org_action(started(data), CreateUnit("crew", "North"), data)
    for pid in members:
        state = org_action(state, MoveMember(pid, 1), data)
    return state, 1


def hold(state: CoreState, plaza_id: int) -> PlazaHold:
    h = state.sub(Territory).hold(plaza_id)
    assert h is not None
    return h


# --- the start -----------------------------------------------------------------------------


def test_a_new_game_holds_the_start_plaza_and_nothing_else(data: GameData) -> None:
    terr = started(data).sub(Territory)
    terms = data.balance.territory
    assert terr.home_plaza_id == HOME == data.plazas.plaza(terms.start_plaza).id  # type: ignore[union-attr]
    assert [h.plaza_id for h in terr.holds] == [HOME]
    h = terr.holds[0]
    assert (h.control_bp, h.loyalty_bp) == (terms.start_control_bp, terms.start_loyalty_bp)
    assert h.held and not h.contested and h.tax_level == terms.default_tax_level
    assert all(terr.holder_of(p.id) == UNALIGNED for p in data.plazas.plazas if p.id != HOME)


def test_everyone_works_the_home_plaza_until_assigned(data: GameData) -> None:
    state = started(data)
    where = plaza_of_members(state.sub(Territory), org_view(state))
    assert set(where) == set(range(1, 10)) and set(where.values()) == {HOME}


# --- actions and refusals ---------------------------------------------------------------


def test_assigning_to_a_neighbour_starts_a_claim(data: GameData) -> None:
    state, crew = with_crew(data)
    state, log = apply_action(state, AssignUnit(crew, CULIACAN), data)
    claim = hold(state, CULIACAN)
    terms = data.balance.territory
    assert claim.claim and claim.contested and not claim.held
    assert claim.control_bp == terms.claim_control_bp == 1500
    assert claim.loyalty_bp == terms.claim_loyalty_bp
    assert [i.template for i in log] == ["claim_started"]
    where = plaza_of_members(state.sub(Territory), org_view(state))
    assert {where[p] for p in (8, 9, 3)} == {CULIACAN} and where[2] == HOME


@pytest.mark.parametrize(
    ("action", "error"),
    [
        (AssignUnit(1, NOGALES), TerritoryRuleError),  # not next to a held plaza
        (AssignUnit(1, 99), PlazaNotFoundError),
        (AssignUnit(7, HOME), NotFoundError),  # no such unit
        (ReleasePlaza(HOME), TerritoryRuleError),  # the home plaza
        (ReleasePlaza(CULIACAN), TerritoryRuleError),  # not ours
        (SetTaxLevel(HOME, "crushing"), InvalidActionError),
        (SetTaxLevel(CULIACAN, "light"), TerritoryRuleError),  # not held
        (SetPlazaSpending(HOME, -1, 0), InvalidActionError),
        (SetPlazaSpending(HOME, 0, 10**9), InvalidActionError),
        (SetPlazaSpending(CULIACAN, 0, 0), TerritoryRuleError),
        (SetHomePlaza(CULIACAN), TerritoryRuleError),
    ],
)
def test_a_refused_action_changes_nothing(
    data: GameData, action: TerritoryAction, error: type[SimError]
) -> None:
    state, _ = with_crew(data)
    before = state_digest(state)
    with pytest.raises(error):
        apply_action(state, action, data)
    assert state_digest(state) == before


def test_a_region_works_no_one_plaza(data: GameData) -> None:
    from tests.support import with_extra_members

    state = with_extra_members(started(data), 12)
    state = org_action(state, CreateUnit("region", "South", zone="producing_region"), data)
    with pytest.raises(TerritoryRuleError):
        apply_action(state, AssignUnit(1, HOME), data)


def test_a_unit_in_a_region_works_only_that_regions_plazas(data: GameData) -> None:
    from tests.support import with_extra_members

    state = with_extra_members(started(data), 12)
    state = org_action(state, CreateUnit("region", "Border", zone="transit_corridor"), data)
    state = org_action(state, CreateUnit("cell", "Cell", parent_id=1), data)
    with pytest.raises(TerritoryRuleError):
        apply_action(state, AssignUnit(2, HOME), data)


def test_taking_the_last_unit_off_a_claim_lapses_it(data: GameData) -> None:
    state, crew = with_crew(data)
    state = act(state, data, AssignUnit(crew, CULIACAN))
    state, log = apply_action(state, AssignUnit(crew, HOME), data)
    assert state.sub(Territory).hold(CULIACAN) is None
    assert [i.template for i in log] == ["claim_lapsed"]


def test_dissolving_a_claims_only_unit_lapses_it(data: GameData) -> None:
    from plaza.sim.actions import apply_action as dispatch

    state, crew = with_crew(data)
    state = act(state, data, AssignUnit(crew, CULIACAN))
    out = dispatch(state, DissolveUnit(crew), data, rng_factory(7), 1)
    terr = out.state.sub(Territory)
    assert terr.hold(CULIACAN) is None and terr.assignments == ()
    assert [i.template for i in out.log] == ["claim_lapsed"]


def test_release_spending_tax_level_and_home(data: GameData) -> None:
    state, crew = with_crew(data)
    held = replace(hold(act(state, data, AssignUnit(crew, CULIACAN)), CULIACAN), claim=False)
    state = act(state, data, AssignUnit(crew, CULIACAN))
    state = state.with_sub(state.sub(Territory).put(held))
    state = act(
        state,
        data,
        SetPlazaSpending(CULIACAN, 50_000, 20_000),
        SetTaxLevel(CULIACAN, "heavy"),
        SetHomePlaza(CULIACAN),
    )
    h = hold(state, CULIACAN)
    assert (h.upkeep_cents, h.patronage_cents, h.tax_level) == (50_000, 20_000, "heavy")
    assert state.sub(Territory).home_plaza_id == CULIACAN
    with pytest.raises(TerritoryRuleError):  # PL-M3b: the starting site is there (decision 10)
        act(state, data, ReleasePlaza(HOME))
    state = state.with_sub(state.sub(Supply).drop_site(1))
    state = act(state, data, ReleasePlaza(HOME))
    terr = state.sub(Territory)
    assert terr.hold(HOME) is None and [h.plaza_id for h in terr.holds] == [CULIACAN]


# --- targets, drift, contests, claims -----------------------------------------------------


def test_the_control_target_adds_its_terms(data: GameData) -> None:
    terms = data.balance.territory
    plaza = plaza_by_id(data, CULIACAN)
    assert plaza is not None
    need = garrison(terms, plaza)
    assert need == terms.kinds["district"].garrison * plaza.trade_bp / BP
    h = PlazaHold(CULIACAN, 1, False, 5000, 7500, False, "standard", 0, upkeep_cents=0)
    full = control_target(data, plaza, h, need, 10)
    half = control_target(data, plaza, h, need / 2, 5)
    c = terms.control
    assert full.presence == c.presence_max_bp and half.presence == c.presence_max_bp // 2
    assert full.loyalty == c.loyalty_span_bp // 2  # loyalty 75: half the span
    assert full.pressure == terms.kinds["district"].pressure_bp
    assert full.target == c.base_bp + full.presence + full.loyalty - full.pressure
    spent = control_target(data, plaza, replace(h, upkeep_cents=10**9), need, 10)
    assert full.spending == 0 < spent.spending < c.spend_max_bp
    base = tax_base_cents(terms, plaza)
    at_half = control_target(
        data, plaza, replace(h, upkeep_cents=base * c.spend_half_bp // BP), need, 10
    )
    assert at_half.spending == c.spend_max_bp // 2


def test_loyalty_rises_with_patronage_and_restraint(data: GameData) -> None:
    plaza = plaza_by_id(data, HOME)
    assert plaza is not None
    h = PlazaHold(HOME, 1, False, 5000, 5000, False, "standard", 0)
    standard = loyalty_target(data, plaza, h).target
    light = loyalty_target(data, plaza, replace(h, tax_level="light")).target
    heavy = loyalty_target(data, plaza, replace(h, tax_level="heavy")).target
    patron = loyalty_target(data, plaza, replace(h, patronage_cents=100_000)).target
    assert heavy < standard < light and standard < patron


def test_drift_closes_its_share_of_the_gap() -> None:
    assert drift(1500, 5900, 1000) == 440
    assert drift(6000, 2000, 1000) == -400
    assert drift(3000, 3000, 1000) == 0


def test_a_stripped_plaza_turns_contested_and_keeps_its_holder(data: GameData) -> None:
    state = started(data)
    terr = state.sub(Territory)
    state = state.with_sub(terr.put(replace(terr.holds[0], control_bp=3000)))
    # Nobody works it: the crew all go to a claim on Culiacán (the leader stays home)
    state = org_action(state, CreateUnit("crew", "All"), data)
    for pid in range(2, 10):
        state = org_action(state, MoveMember(pid, 1), data)
    state = act(state, data, AssignUnit(1, CULIACAN))
    contested = 0
    for _ in range(36):
        state = play_from(state, data, 1)
        h = hold(state, HOME)
        assert h.held and h.holder == 1  # never lost before PL-M7
        contested += h.contested
    assert contested > 0  # only the leader works it: the target sits below the threshold


def test_a_claim_is_won_when_control_passes_the_threshold(data: GameData) -> None:
    state, crew = with_crew(data, (8, 9, 2, 3, 4, 5))
    state = act(state, data, AssignUnit(crew, DURANGO_SIERRA))
    won_at = None
    for month in range(1, 37):
        state = play_from(state, data, 1)
        h = state.sub(Territory).hold(DURANGO_SIERRA)
        assert h is not None
        if h.claim:
            assert h.contested and h.yield_cents == 0
        elif won_at is None:
            won_at = month
            assert (
                not h.contested and h.control_bp >= data.balance.territory.control.contest_clear_bp
            )
    assert won_at is not None


def test_a_claim_pays_no_tax_and_costs_its_spending(data: GameData) -> None:
    state, crew = with_crew(data)
    state = act(state, data, AssignUnit(crew, CULIACAN), SetPlazaSpending(CULIACAN, 30_000, 5_000))
    out = territory_month(state, rng_factory(7), data, org_view(state))
    culiacan = [e for e in out.entries if dict(e.lines[0].dims).get("plaza") == "culiacan"]
    accounts = sorted(ln.account for e in culiacan for ln in e.lines if ln.amount > 0)
    assert accounts == sorted([PATRONAGE, PLAZA_UPKEEP])
    assert all(e.book == DIRTY for e in out.entries)
    assert hold(out.state, CULIACAN).yield_cents == 0


def test_a_claim_no_unit_works_lapses_in_the_month(data: GameData) -> None:
    state = started(data)
    claim = replace(hold(state, HOME), plaza_id=CULIACAN, claim=True, contested=True)
    state = state.with_sub(state.sub(Territory).put(claim))
    out = territory_month(state, rng_factory(7), data, org_view(state))
    assert out.state.sub(Territory).hold(CULIACAN) is None
    assert [i.template for i in out.log][:1] == ["claim_lapsed"]


# --- yield, entries, KPIs ---------------------------------------------------------------


def test_yield_is_the_product_of_its_terms(data: GameData) -> None:
    terms = data.balance.territory
    plaza = plaza_by_id(data, CULIACAN)
    assert plaza is not None
    h = PlazaHold(CULIACAN, 1, False, 6000, 5000, False, "heavy", 0)
    yb = yield_breakdown(data, plaza, h)
    base = terms.kinds["district"].tax_cents * plaza.trade_bp // BP
    assert yb.yield_cents == base * 14_000 * 6000 // BP**2
    contested = yield_breakdown(data, plaza, replace(h, contested=True))
    assert contested.yield_cents == base * 14_000 * 6000 * terms.contested_yield_bp // BP**3
    assert yield_breakdown(data, plaza, replace(h, claim=True)).yield_cents == 0


def test_the_months_tax_posts_to_the_dirty_book_and_the_kpi_matches(data: GameData) -> None:
    state = started(data)
    out = territory_month(state, rng_factory(7), data, org_view(state))
    tax = [e for e in out.entries if any(ln.account == PLAZA_TAX for ln in e.lines)]
    assert len(tax) == 1 and tax[0].book == DIRTY
    lines = {ln.account: ln.amount for ln in tax[0].lines}
    assert lines[DIRTY_CASH] == -lines[PLAZA_TAX] > 0
    assert all(sum(ln.amount for ln in e.lines) == 0 for e in out.entries)
    kpis = TerritoryKpis().kpis(out.state, 1)
    assert kpis["plaza_tax_cents"] == lines[DIRTY_CASH] == hold(out.state, HOME).yield_cents
    assert kpis["plazas_held"] == 1 and kpis["plazas_contested"] == 0
    assert kpis["mean_control_pct"] == round(hold(out.state, HOME).control_bp / 100)


# --- Explain and the months-to-held range ---------------------------------------------------


def test_explain_control_adds_up_to_the_target(data: GameData) -> None:
    state, crew = with_crew(data)
    state = act(state, data, AssignUnit(crew, CULIACAN), SetPlazaSpending(CULIACAN, 40_000, 0))
    state = play_from(state, data, 2)
    for plaza_id in (HOME, CULIACAN):
        ex = explain_control(state, data, plaza_id)
        assert sum(line.value for line in ex.lines) == ex.total
        shown = next(p for p in territory_view(state, data).plazas if p.plaza_id == plaza_id)
        assert shown.control_target_bp == ex.total
        notes = {n.label: n.value for n in ex.notes}
        assert notes["Control now"] == shown.control_bp


def test_explain_yield_multiplies_to_the_yield(data: GameData) -> None:
    state = play_from(started(data), data, 1)
    ex = explain_yield(state, data, HOME)
    base, level, control, contested = (line.value for line in ex.lines)
    assert ex.total == base * level * control * contested // BP**3
    assert ex.total == hold(state, HOME).yield_cents


def test_explain_refuses_an_unaligned_plaza(data: GameData) -> None:
    with pytest.raises(PlazaNotFoundError):
        explain_control(started(data), data, NOGALES)


def test_months_to_held_is_a_range(data: GameData) -> None:
    terms = data.balance.territory
    lo, hi = months_to_held(1500, 5900, terms)
    assert lo is not None and hi is not None and 1 <= lo <= hi
    assert months_to_held(1500, 1000, terms) == (None, None)  # not at this target
    assert months_to_held(3500, 5000, terms) == (1, 1)
    lo2, hi2 = months_to_held(1500, 3100, terms)
    assert lo2 is not None and hi2 is None  # the slow end never gets there


def test_a_claims_estimate_is_shown_on_the_map(data: GameData) -> None:
    state, crew = with_crew(data, (8, 9, 2, 3))
    state = act(state, data, AssignUnit(crew, DURANGO_SIERRA))
    shown = next(p for p in territory_view(state, data).plazas if p.plaza_id == DURANGO_SIERRA)
    assert shown.claim and shown.months_to_held is not None
    assert shown.months_to_held[0] is not None


# --- plazas as areas; plaza exposure -----------------------------------------------------


def test_hours_fall_in_the_plaza_worked(data: GameData) -> None:
    person = started(data).sub(Members).person(8)
    assert person is not None
    month = work_month(person, data, 0, "culiacan")
    assert month.other_tenths == 0 and month.tenths_in("culiacan") == month.total_tenths > 0
    assert work_month(person, data).area_tenths == ()


def test_familiarity_grows_where_a_member_works(data: GameData) -> None:
    state, crew = with_crew(data)
    state = act(state, data, AssignUnit(crew, CULIACAN))
    before = state.sub(Members).person(8)
    after = play_from(state, data, 12).sub(Members).person(8)
    assert before is not None and after is not None
    assert after.familiarity["culiacan"] > before.familiarity["culiacan"]
    stay = after.familiarity["sierra_sinaloa"]
    assert stay <= before.familiarity["sierra_sinaloa"]


def test_the_start_crew_is_at_home_in_the_start_plaza(data: GameData) -> None:
    levels = data.balance.people.levels
    for person in started(data).sub(Members).people:
        span = levels[person.level].home_familiarity
        assert span is not None
        assert span.lo <= person.familiarity["sierra_sinaloa"] <= span.hi
        other = data.balance.people.other_familiarity
        assert other.lo <= person.familiarity["culiacan"] <= other.hi


def test_plaza_exposure(data: GameData) -> None:
    """A tight cell working Culiacán: a root member names only the home plaza; the cell's
    members name both (their own, and the leader's above them)."""
    from plaza.sim.org_actions import SetCompartment
    from tests.support import with_extra_members

    state = with_extra_members(started(data), 12)
    for a in (CreateUnit("cell", "Cell"), SetCompartment(1, "tight"), MoveMember(8, 1)):
        state = org_action(state, a, data)
    state = org_action(state, MoveMember(9, 1), data)
    state = act(state, data, AssignUnit(1, CULIACAN))
    exposure = plaza_exposure_bp(state, data, org_view(state))
    assert exposure[1] == BP  # the leader knows every plaza
    assert exposure[2] == BP // 2  # the open core knows no cell's members
    assert exposure[8] == BP


def test_no_holds_no_exposure(data: GameData) -> None:
    state = started(data)
    state = state.with_sub(Territory())
    assert set(plaza_exposure_bp(state, data, org_view(state)).values()) == {0}

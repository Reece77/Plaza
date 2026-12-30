"""PL-M5b: the agency and cases (ADR PL-0006; spec 13.2-13.4). Data; the agency at its start;
pressure; the December budget and research; the target table and its seeded draw; case odds
and their shown range; seizure odds; the enforcement effects; informants and suspicion
readings; the suspect actions; custody's influence and confidence; heat's feeds into people;
the views, which carry no hidden value; and the agency disabled."""

from __future__ import annotations

from dataclasses import replace
from functools import cache

import pytest
from pydantic import ValidationError
from simcore.interfaces import Effect
from simcore.kernel.errors import InvalidEffectError
from simcore.kernel.hidden import check_public
from simcore.org.models import OrgState
from simcore.state import CoreState

from plaza.sim import enforcement_actions as acts
from plaza.sim.agency import (
    agency_gen,
    agency_month,
    case_capacity,
    december_budget,
    ensure_agency,
    level_of,
    pressure_month,
    target_table,
)
from plaza.sim.agency_data import BP, SUSPICION_STEPS, AgencyBalance
from plaza.sim.agency_state import AgencyState, Enforcement, Hold, Informant, Suspicion
from plaza.sim.agency_views import (
    ODDS_LABELS,
    SUSPICION_LABELS,
    agency_view,
    case_detail,
    cases_summary,
    discovered_cases,
    explain_case,
    suspicion_view,
)
from plaza.sim.cases import clamp_odds, odds_terms, true_odds_bp, with_odds
from plaza.sim.council import custody_influence
from plaza.sim.data_models import GameData
from plaza.sim.enforcement_effects import (
    ARREST,
    CUSTODY,
    INTERDICT_ROUTE,
    RAID_SITE,
    SEIZE_ASSETS,
    enforcement_effects,
)
from plaza.sim.errors import CaseNotFoundError, EnforcementRuleError
from plaza.sim.heat import custody_points
from plaza.sim.heat_state import PRESS_ID, Heat, HeatPart, HeatRecord
from plaza.sim.informants import (
    band_above_raised,
    cut_out_overhead,
    decay_intel,
    flip_line,
    informants_month,
    people_feeds,
    reading,
    suspicion_centre,
)
from plaza.sim.logistics_state import Logistics
from plaza.sim.members import LEADER_ID, Members
from plaza.sim.seizure_odds import seizure_rates
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.streams import rng_factory
from plaza.sim.structure import root_leader
from plaza.sim.supply_state import Supply
from tests.support import agency_disabled, started

# --- fixtures --------------------------------------------------------------------------------


@cache
def _case_game(data: GameData) -> CoreState:
    """PL-M5b's e2e fixture game: the aggressive reference player (seed 1) with a head of
    security, played until a discovered case is open and a suspicion reading is taken."""
    from tests.e2e_fixture import _cases

    return _cases(data).state


@pytest.fixture
def cased(data: GameData) -> CoreState:
    return _case_game(data)


@pytest.fixture
def fresh(data: GameData) -> CoreState:
    return ensure_agency(started(data), data)


def _member(state: CoreState) -> int:
    leader = root_leader(state)
    return next(p for p in state.sub(Members).active_ids(PLAYER_ORG_ID) if p != leader)


def _with_heat(state: CoreState, level: str, target_id: int, value: int) -> CoreState:
    record = HeatRecord(level, target_id, (HeatPart("test", value),))  # type: ignore[arg-type]
    return state.with_sub(state.sub(Heat).put(record))


# --- data ------------------------------------------------------------------------------------


def test_the_agency_section_loads(data: GameData) -> None:
    a = data.balance.agency
    assert a.enabled
    assert a.targets.warn_line_bp <= a.targets.open_line_bp
    assert a.suspicion.width_good >= 2 and a.suspicion.width_poor <= SUSPICION_STEPS
    assert a.cases.min_odds_bp < a.cases.max_odds_bp


def test_own_heat_outweighs_product_level(data: GameData) -> None:
    """PL-M10 sub-task 3: the product-level term's whole range is worth less than one heat
    band of the candidate's own heat, so the December choice tracks noise, not product mix."""
    t = data.balance.agency.targets
    band = data.balance.heat.bands[1] - data.balance.heat.bands[0]
    assert t.priority_bp * BP < t.own_heat_bp * band


@pytest.mark.parametrize(
    ("path", "value"),
    [
        (("targets", "warn_line_bp"), 9000),  # above the open line
        (("targets", "own_heat_bp"), 9000),  # weights past 10,000
        (("research", "thresholds"), [0, 100, 100, 450, 700, 1000]),  # not strictly rising
    ],
)
def test_bad_agency_data_is_refused(data: GameData, path: tuple[str, str], value: object) -> None:
    raw = data.balance.agency.model_dump()
    raw[path[0]][path[1]] = value
    with pytest.raises(ValidationError):
        AgencyBalance.model_validate(raw)


# --- the agency ------------------------------------------------------------------------------


def test_the_agency_starts_from_its_data(fresh: CoreState, data: GameData) -> None:
    ag = fresh.sub(AgencyState)
    assert ag.started and fresh.sub(Enforcement).started
    assert ag.budget_c == ag.budget_prev_c > 0
    # PL-M7c: independent levels, each as the data sets it (no sum)
    want = {p.product: p.level_bp for p in data.agencies.agencies[0].priorities}
    assert dict(ag.priorities) == want
    assert all(0 <= w <= BP for _p, w in ag.priorities)
    thresholds = data.balance.agency.research.thresholds
    for c in ag.capabilities:
        assert c.points == thresholds[c.level]
    assert ensure_agency(fresh, data) is fresh


def test_levels_follow_the_thresholds(data: GameData) -> None:
    t = data.balance.agency.research.thresholds
    assert [level_of(data, p) for p in t] == list(range(len(t)))
    assert level_of(data, t[2] - 1) == 1


def test_pressure_decays_and_rises_with_the_press(fresh: CoreState, data: GameData) -> None:
    ag = replace(fresh.sub(AgencyState), pressure_bp=5000)
    quiet = pressure_month(fresh.with_sub(ag), data).sub(AgencyState)
    assert quiet.pressure_prev_bp == 5000
    assert quiet.pressure_bp == 5000 - 5000 * data.balance.agency.pressure.decay_bp // BP
    loud = pressure_month(_with_heat(fresh.with_sub(ag), "press", PRESS_ID, BP), data)
    assert loud.sub(AgencyState).pressure_bp > quiet.pressure_bp


def test_december_moves_the_budget_and_research(fresh: CoreState, data: GameData) -> None:
    rng = rng_factory(7)
    gen = agency_gen(rng, 11, 1, 2006)
    state, _logs = december_budget(fresh, data, gen)
    before, after = fresh.sub(AgencyState), state.sub(AgencyState)
    assert after.budget_prev_c == before.budget_c
    assert after.budget_c >= data.balance.agency.budget.floor * 100
    for b, a in zip(before.capabilities, after.capabilities, strict=True):
        assert a.points >= b.points and a.level >= b.level


def test_the_target_table_is_seeded(cased: CoreState, data: GameData) -> None:
    rng = rng_factory(cased.meta.master_seed)
    one = target_table(cased, data, agency_gen(rng, cased.turn, 1, 2008))
    two = target_table(cased, data, agency_gen(rng, cased.turn, 1, 2008))
    assert one == two and one
    other = target_table(cased, data, agency_gen(rng_factory(99), cased.turn, 1, 2008))
    assert [r.utility_bp for r in one] != [r.utility_bp for r in other]
    # the year's budget carries at least one case; open cases (rivals' too, PL-M7a) use it
    enf = cased.sub(Enforcement)
    none_open = cased.with_sub(replace(enf, cases=tuple(c for c in enf.cases if not c.open)))
    carried = case_capacity(none_open, data)
    assert carried >= 1
    assert case_capacity(cased, data) == max(0, carried - len(enf.open_cases()))


def test_the_agency_month_is_deterministic(fresh: CoreState, data: GameData) -> None:
    state = replace(fresh, turn=11)  # December 2006
    a = agency_month(state, rng_factory(5), data)
    b = agency_month(state, rng_factory(5), data)
    assert a == b
    assert a.state.sub(AgencyState).targets_year == 2006


# --- cases -----------------------------------------------------------------------------------


def test_odds_terms_add_up_and_clamp(cased: CoreState, data: GameData) -> None:
    pc = next(c for c in cased.sub(Enforcement).cases if c.open)
    t = odds_terms(cased, data, pc.kind, pc.target_id, pc.case)
    assert true_odds_bp(cased, data, pc.kind, pc.target_id, pc.case) == clamp_odds(data, t.raw)
    terms = data.balance.agency.cases
    assert clamp_odds(data, -BP) == terms.min_odds_bp
    assert clamp_odds(data, 2 * BP) == terms.max_odds_bp


def test_the_shown_range_follows_the_odds(cased: CoreState) -> None:
    case = next(c for c in cased.sub(Enforcement).cases if c.open).case
    assert case.shown_low_bp <= case.true_odds_bp <= case.shown_high_bp
    for odds in (500, case.true_odds_bp + 1234, 9500):
        moved = with_odds(case, odds)
        assert moved.shown_low_bp <= odds <= moved.shown_high_bp
    assert with_odds(case, case.true_odds_bp) is case


def test_case_views_and_explain(cased: CoreState, data: GameData) -> None:
    views = discovered_cases(cased, data)
    assert views
    v = views[0]
    assert 0 <= v.odds_low_pct <= v.odds_high_pct <= 100
    assert case_detail(cased, data, v.id) == v
    x = explain_case(cased, data, v.id)
    assert [t.key for t in x.terms] == list(ODDS_LABELS)
    assert "intel" not in {t.key for t in x.terms}
    s = cases_summary(cased, data)
    assert s.open >= 1 and s.furthest is not None
    hidden = [c for c in cased.sub(Enforcement).cases if not c.discovered]
    missing = hidden[0].id if hidden else 999
    with pytest.raises(CaseNotFoundError):
        case_detail(cased, data, missing)


def test_views_carry_no_hidden_value(cased: CoreState, data: GameData) -> None:
    check_public(agency_view(cased, data))
    for v in discovered_cases(cased, data):
        check_public(v)
    for s in cased.sub(Enforcement).suspicions:
        view = suspicion_view(cased, s.person_id)
        assert view is not None
        check_public(view)


# --- seizure odds ----------------------------------------------------------------------------


def test_seizure_odds_rise_with_heat_and_interdiction(cased: CoreState, data: GameData) -> None:
    route = cased.sub(Logistics).routes[0].route_id
    risk = data.balance.agency.seizure.ref_risk_bp
    base = seizure_rates(cased, data, route, risk, None)
    hot = seizure_rates(_with_heat(cased, "route", route, BP), data, route, risk, None)
    assert hot[0] >= base[0]
    enf = replace(cased.sub(Enforcement), interdicted=(Hold(route, cased.turn + 3),))
    held = seizure_rates(cased.with_sub(enf), data, route, risk, None)
    assert held[0] > base[0]
    cap = data.balance.agency.seizure.cap_bp
    for rates in (base, hot, held, seizure_rates(cased, data, route, 10 * BP, None)):
        assert rates[0] + rates[1] <= cap


def test_seizure_odds_are_flat_with_the_agency_disabled(cased: CoreState, data: GameData) -> None:
    off = _disabled(data)
    flat = data.balance.logistics.outcomes
    route = cased.sub(Logistics).routes[0].route_id
    assert seizure_rates(cased, off, route, 9999, None) == (flat.seizure_bp, flat.partial_bp)


def _disabled(data: GameData) -> GameData:
    return agency_disabled(data)


# --- effects ---------------------------------------------------------------------------------


def test_effects_are_clamped(fresh: CoreState, data: GameData) -> None:
    reg = enforcement_effects(data)
    o = data.balance.agency
    site = fresh.sub(Supply).sites[0].id
    raid = reg.validate(
        Effect(RAID_SITE, site, (("equipment", 5), ("paused_months", 99), ("product_share_bp", BP)))
    )
    params = dict(raid.params)
    assert params["equipment"] == 1 and params["paused_months"] == o.outcomes.paused_months
    assert params["product_share_bp"] == o.effects.max_share_bp
    route = fresh.sub(Logistics).routes[0].route_id
    held = reg.validate(Effect(INTERDICT_ROUTE, route, (("months", 99),)))
    assert dict(held.params)["months"] == o.outcomes.interdict_months
    with pytest.raises(InvalidEffectError):
        reg.validate(Effect(SEIZE_ASSETS, 0, (("kind", "gold"), ("share_bp", 1))))


def test_a_raid_without_equipment_pauses_the_site(fresh: CoreState, data: GameData) -> None:
    reg = enforcement_effects(data)
    site = fresh.sub(Supply).sites[0].id
    e = reg.validate(
        Effect(RAID_SITE, site, (("equipment", 0), ("paused_months", 2), ("product_share_bp", 0)))
    )
    state = reg.apply(fresh, (e,))
    enf = state.sub(Enforcement)
    assert enf.paused(site, fresh.turn) and enf.paused(site, fresh.turn + 1)
    assert not enf.paused(site, fresh.turn + 2)


def test_the_leader_is_held_not_arrested(fresh: CoreState, data: GameData) -> None:
    reg = enforcement_effects(data)
    leader = root_leader(fresh)
    with pytest.raises(InvalidEffectError):
        reg.apply(fresh, (Effect(ARREST, leader, ()),))
    with pytest.raises(InvalidEffectError):
        reg.apply(fresh, (Effect(CUSTODY, _member(fresh), (("case_id", 1),)),))
    held = reg.apply(fresh, (Effect(CUSTODY, leader, (("case_id", 1),)),))
    assert held.sub(Enforcement).custody_case == 1
    assert custody_influence(held, data) == data.balance.agency.custody.influence_bp / BP
    assert custody_points(held, data) == data.balance.agency.custody.confidence_points
    assert custody_influence(fresh, data) == 1.0 and custody_points(fresh, data) == 0.0


def test_an_arrest_ends_the_membership(fresh: CoreState, data: GameData) -> None:
    pid = _member(fresh)
    state = enforcement_effects(data).apply(fresh, (Effect(ARREST, pid, ()),))
    assert pid not in state.sub(Members).active_ids(PLAYER_ORG_ID)


# --- informants and suspicion ----------------------------------------------------------------


@pytest.mark.parametrize("width", [2, 3])
@pytest.mark.parametrize("centre", range(SUSPICION_STEPS))
@pytest.mark.parametrize("u", [0.0, 0.5, 0.99])
def test_a_reading_is_never_a_certainty(centre: int, width: int, u: float) -> None:
    low, high = reading(centre, width, u)
    assert 0 <= low < high <= SUSPICION_STEPS - 1
    assert high - low + 1 == width


def test_an_informant_reads_higher(cased: CoreState, data: GameData) -> None:
    pid = _member(cased)
    clean = suspicion_centre(cased, data, pid)
    enf = replace(cased.sub(Enforcement), informants=(Informant(pid, cased.turn),))
    flipped = suspicion_centre(cased.with_sub(enf), data, pid)
    assert flipped == data.balance.agency.suspicion.informant_centre >= clean


def test_bands_above_raised(data: GameData) -> None:
    bands = data.balance.heat.bands
    assert band_above_raised(data, 0) == 0
    assert band_above_raised(data, bands[1] - 1) == 0
    assert band_above_raised(data, bands[1]) == 1
    assert band_above_raised(data, BP) == len(bands) - 1
    assert flip_line(data, 20.0) == data.balance.agency.informants.flip_scale


def test_the_informant_month_is_seeded(cased: CoreState, data: GameData) -> None:
    a = informants_month(cased, rng_factory(3), data)
    b = informants_month(cased, rng_factory(3), data)
    assert a == b
    enf = a.state.sub(Enforcement)
    cap = data.balance.agency.informants.intel_max_bp
    assert all(0 <= i.bp <= cap for i in enf.intel)
    active = set(a.state.sub(Members).active_ids(PLAYER_ORG_ID))
    assert {s.person_id for s in enf.suspicions} <= active


def test_an_informant_feeds_a_case_on_the_organisation(cased: CoreState, data: GameData) -> None:
    """PL-M20: members named organisation 0, and the player's is 1, so what an informant gave
    on the organisation was dropped every month."""
    from plaza.sim.informants import nameable

    assert all(("organisation", PLAYER_ORG_ID) in names for names in nameable(cased, data).values())
    enf = cased.sub(Enforcement)
    member = max(cased.sub(Members).active_ids(PLAYER_ORG_ID))
    first = next(pc for pc in enf.cases if pc.open)
    case = replace(first, case=replace(first.case, kind="organisation", subject_id=PLAYER_ORG_ID))
    turned = replace(enf, cases=(case,), intel=(), informants=(Informant(member, cased.turn),))
    out = informants_month(cased.with_sub(turned), rng_factory(3), data).state.sub(Enforcement)
    assert out.intel_on("organisation", PLAYER_ORG_ID) > 0
    assert member in out.cases[0].fed_by


def _with_decay(data: GameData, rate: int) -> GameData:
    from simcore.data import DataSet

    terms = data.balance.agency.informants.model_copy(update={"intel_decay_bp": rate})
    agency = data.balance.agency.model_copy(update={"informants": terms})
    sections = dict(data._set._sections)
    sections["balance"] = data.balance.model_copy(update={"agency": agency})
    return GameData(DataSet(sections))  # type: ignore[arg-type]


def test_intel_fades_each_month_and_spent_intel_goes(data: GameData) -> None:
    rate = data.balance.agency.informants.intel_decay_bp
    assert rate > 0
    enf = Enforcement().put_intel("organisation", PLAYER_ORG_ID, 3000).put_intel("site", 4, 1)
    once = decay_intel(enf, data)
    assert once.intel_on("organisation", PLAYER_ORG_ID) == 3000 - -(-3000 * rate // BP)
    assert once.intel_on("site", 4) == 0 and len(once.intel) == 1  # rounded up: it goes
    for _ in range(400):
        once = decay_intel(once, data)
    assert once.intel == ()  # stale intel fades to nothing
    assert decay_intel(enf, _with_decay(data, 0)) == enf


def test_the_informant_month_decays_intel_before_adding(fresh: CoreState, data: GameData) -> None:
    from plaza.sim.agency import ensure_agency

    state = ensure_agency(fresh, data)
    enf = state.sub(Enforcement).put_intel("rival", 99, 2000)
    out = informants_month(state.with_sub(enf), rng_factory(3), data)
    assert out.state.sub(Enforcement).intel_on("rival", 99) == decay_intel(enf, data).intel_on(
        "rival", 99
    )


def test_people_feeds(fresh: CoreState, data: GameData) -> None:
    pid = _member(fresh)
    t = data.balance.agency.people
    hot = _with_heat(fresh, "person", pid, BP)
    morale, strain = people_feeds(hot, data)
    bands = band_above_raised(data, BP)
    assert morale[pid] == -t.morale_band_points * bands
    assert strain[pid] == 1.0 + t.strain_band_bp * bands / BP
    assert people_feeds(hot, _disabled(data)) == ({}, {})


def test_cut_out_overhead(fresh: CoreState, data: GameData) -> None:
    pid = _member(fresh)
    state = fresh.with_sub(replace(fresh.sub(Enforcement), cut_out=(pid,)))
    assert cut_out_overhead(state, data) == {
        pid: data.balance.agency.informants.cut_out_overhead_bp
    }
    assert cut_out_overhead(state, _disabled(data)) == {}


# --- suspect actions -------------------------------------------------------------------------


def _act(state: CoreState, data: GameData, action: acts.EnforcementAction, cash: int = 0):  # type: ignore[no-untyped-def]
    return acts.apply_action(state, action, data, rng_factory(1), cash)


def test_suspect_actions_refuse_the_leader_and_strangers(fresh: CoreState, data: GameData) -> None:
    for pid in (root_leader(fresh), 9999):
        for action in (acts.CutOut(pid), acts.Expel(pid), acts.ReassignSuspect(pid, None)):
            with pytest.raises(EnforcementRuleError):
                _act(fresh, data, action)


def test_cut_out(fresh: CoreState, data: GameData) -> None:
    pid = _member(fresh)
    state, entries, logs = _act(fresh, data, acts.CutOut(pid))
    assert pid in state.sub(Enforcement).cut_out and not entries
    assert logs[0].template == "member_cut_out"
    nudges = [n for n in state.sub(OrgState).nudges if n.person_id == pid]
    assert nudges and nudges[-1].points == -data.balance.agency.informants.cut_out_morale
    with pytest.raises(EnforcementRuleError):
        _act(state, data, acts.CutOut(pid))


def test_expel_ends_the_employment_and_may_reveal(fresh: CoreState, data: GameData) -> None:
    pid = _member(fresh)
    enf = replace(
        fresh.sub(Enforcement),
        informants=(Informant(pid, 0),),
        cut_out=(pid,),
        suspicions=(Suspicion(pid, 0, 2, 3),),
    )
    state, _entries, logs = _act(fresh.with_sub(enf), data, acts.Expel(pid))
    assert pid not in state.sub(Members).active_ids(PLAYER_ORG_ID)
    after = state.sub(Enforcement)
    assert pid not in after.cut_out and after.suspicion(pid) is None
    assert ("informant_revealed" in {i.template for i in logs}) == (pid in after.revealed)
    again, *_ = _act(fresh.with_sub(enf), data, acts.Expel(pid))
    assert again == state  # the reveal is seeded


def test_respond_needs_a_discovered_case_and_cash(cased: CoreState, data: GameData) -> None:
    with pytest.raises(CaseNotFoundError):
        _act(cased, data, acts.RespondCase(999, "plead"))
    pc = next(c for c in cased.sub(Enforcement).cases if c.open and c.discovered)
    with pytest.raises(EnforcementRuleError):
        _act(cased, data, acts.RespondCase(pc.id, "bribe"))
    if pc.case.stage_index < 3:  # neither response is open before indictment
        with pytest.raises(EnforcementRuleError):
            _act(cased, data, acts.RespondCase(pc.id, "plead"), cash=10**12)


def test_counsel_costs_dirty_cash(cased: CoreState, data: GameData) -> None:
    from simcore.cases import Case

    pc = next(c for c in cased.sub(Enforcement).cases if c.open and c.discovered)
    case: Case = replace(pc.case, stage_index=3, stage_until=cased.turn + 3)
    state = cased.with_sub(cased.sub(Enforcement).put_case(replace(pc, case=case)))
    cost = data.balance.agency.cases.counsel_cents
    with pytest.raises(EnforcementRuleError):
        _act(state, data, acts.RespondCase(pc.id, "retain_counsel"), cash=cost - 1)
    after, entries, logs = _act(state, data, acts.RespondCase(pc.id, "retain_counsel"), cash=cost)
    assert len(entries) == 1 and logs[0].template == "case_response"
    new = after.sub(Enforcement).case(pc.id)
    assert new is not None and new.case.responses
    t = odds_terms(after, data, pc.kind, pc.target_id, new.case)
    assert t.responses < 0


def test_suspicion_view_labels(cased: CoreState) -> None:
    s = cased.sub(Enforcement).suspicions[0]
    v = suspicion_view(cased, s.person_id)
    assert v is not None
    assert SUSPICION_LABELS.index(v.low) == s.low and SUSPICION_LABELS.index(v.high) == s.high
    assert suspicion_view(cased, LEADER_ID) is None or root_leader(cased) != LEADER_ID

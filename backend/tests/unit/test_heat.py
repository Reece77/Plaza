"""PL-M5a: heat (ADR PL-0005; spec 13.1 and 14). Data and consistency; decay and its shares;
each source's formula; crew and plaza splits; the roll-up; the press; Plaza's effect types;
seizure effects on control and loyalty; the three feeds; records removed with their subject;
the KPIs; Explain's shares; and that the heat phase draws nothing."""

from __future__ import annotations

import inspect
from dataclasses import replace
from types import SimpleNamespace

import pytest
from pydantic import ValidationError
from simcore.interfaces import Effect
from simcore.kernel.errors import InvalidEffectError
from simcore.kernel.hidden import check_public
from simcore.state import CoreState

from plaza.sim.books_state import Books, Front
from plaza.sim.council_state import Council, Splinter
from plaza.sim.data_models import INFORMANT_RISK, GameData, _heat_problems, check_consistency
from plaza.sim.effects import PLAZA_CONTROL, PLAZA_LOYALTY, add_to_record, heat_effect, heat_effects
from plaza.sim.heat import (
    BAND_HEAT,
    HeatKpis,
    _split,
    band_of,
    decay_share_bp,
    decayed,
    heat_informant_drift,
    heat_month,
    heat_pressure_bp,
    organisation_terms,
    plaza_heat_terms,
    sync_records,
)
from plaza.sim.heat_data import BP, HeatBalance
from plaza.sim.heat_state import PRESS_ID, Heat, HeatPart, HeatRecord
from plaza.sim.heat_views import heat_screen, organisation_view, record_view, shares
from plaza.sim.logistics_state import Logistics, ShipmentResult
from plaza.sim.members import LEADER_ID, Members
from plaza.sim.state import Organisation
from plaza.sim.structure import org_view
from plaza.sim.supply import tier_of
from plaza.sim.supply_state import Supply
from plaza.sim.territory_state import Territory
from tests.support import Game, opening_balances, play

# --- data ------------------------------------------------------------------------------------


def test_the_heat_section_loads_and_is_consistent(data: GameData) -> None:
    terms = data.balance.heat
    assert list(terms.bands) == [2000, 4000, 6000, 8000]
    assert terms.decay_min_bp <= terms.decay_max_bp
    check_consistency(data)


def test_bad_heat_data_is_refused(data: GameData) -> None:
    raw = data.balance.heat.model_dump()
    with pytest.raises(ValidationError):
        HeatBalance.model_validate({**raw, "bands": [4000, 2000, 6000, 8000]})
    with pytest.raises(ValidationError):
        HeatBalance.model_validate({**raw, "decay_min_bp": 900, "decay_max_bp": 800})
    heat = data.balance.heat
    plaza = heat.plaza.model_copy(update={"held_bp": {"district": 1}, "heavy_tax_level": "x"})
    balance = data.balance.model_copy(update={"heat": heat.model_copy(update={"plaza": plaza})})
    bad = SimpleNamespace(balance=balance, scenarios=data.scenarios)  # the two sections read
    problems = " ".join(_heat_problems(bad))  # type: ignore[arg-type]
    assert "no value for plaza kind" in problems and "unknown tax level" in problems


# --- decay ------------------------------------------------------------------------------------


def _record(*parts: tuple[str, int], level: str = "site") -> HeatRecord:
    return HeatRecord(level, 1, tuple(HeatPart(s, bp=v) for s, v in sorted(parts)))  # type: ignore[arg-type]


def test_decay_runs_from_its_top_at_zero_to_its_floor_at_one_hundred(data: GameData) -> None:
    terms = data.balance.heat
    assert decay_share_bp(terms, 0) == terms.decay_max_bp
    assert decay_share_bp(terms, BP) == terms.decay_min_bp
    assert terms.decay_min_bp < decay_share_bp(terms, BP // 2) < terms.decay_max_bp


def test_decay_keeps_the_shares_and_reaches_zero() -> None:
    r = _record(("standing", 3000), ("volume", 1000))
    d = decayed(r, 1000)
    assert d.value() == 3600 and (d.part("standing"), d.part("volume")) == (2700, 900)
    assert decayed(_record(("standing", 1)), 800).value() == 0
    assert all(p.added_bp == 0 for p in d.parts)


# --- effects ----------------------------------------------------------------------------------


def test_add_heat_scales_above_the_top_and_relief_lowers_in_proportion() -> None:
    r = add_to_record(_record(("standing", 6000), ("volume", 3000)), "supply", 3000)
    assert r.value() == BP and r.part("supply") >= 2400
    low = add_to_record(_record(("standing", 600), ("volume", 200)), "concealment", -400)
    assert low.value() == 400 and (low.part("standing"), low.part("volume")) == (300, 100)
    assert next(p for p in low.parts if p.source == "concealment").added_bp == -400


def _started(data: GameData, seed: int = 7, months: int = 1) -> tuple[Game, CoreState]:
    game = Game(data, seed)
    game.advance(months)
    return game, game.state


def test_add_heat_validates_clamps_and_refuses(data: GameData) -> None:
    reg = heat_effects(data.balance.heat)
    big = reg.validate(heat_effect("site", 1, "volume", 99_999))
    assert dict(big.params)["points_bp"] == data.balance.heat.effects.max_effect_bp
    for bad in (heat_effect("plaza", 1, "volume", 1), heat_effect("site", 1, "pay", 1)):
        with pytest.raises(InvalidEffectError):
            reg.validate(bad)
    _game, state = _started(data)
    with pytest.raises(InvalidEffectError):
        reg.apply(state, [heat_effect("site", 99, "volume", 10)])


def test_plaza_effects_clamp_and_refuse_a_plaza_not_ours(data: GameData) -> None:
    _game, state = _started(data)
    reg = heat_effects(data.balance.heat)
    home = state.sub(Territory).home_plaza_id
    before = state.sub(Territory).hold(home)
    assert before is not None
    after = reg.apply(state, [Effect.of(PLAZA_CONTROL, home, delta_bp=-99_999)])
    held = after.sub(Territory).hold(home)
    assert held is not None
    bound = data.balance.heat.effects.seizure_control_bp
    assert held.control_bp == max(0, before.control_bp - bound)
    not_ours = next(p.id for p in data.plazas.plazas if state.sub(Territory).hold(p.id) is None)
    with pytest.raises(InvalidEffectError):
        reg.apply(state, [Effect.of(PLAZA_LOYALTY, not_ours, delta_bp=-10)])


# --- the month's sources ------------------------------------------------------------------------


def test_a_site_gains_its_standing_volume_and_supply(data: GameData) -> None:
    _game, state = _started(data)
    terms = data.balance.heat.site
    (site,) = state.sub(Supply).sites
    record = state.sub(Heat).record("site", site.id)
    assert record is not None
    tier = tier_of(data, site.tier)
    standing = next(p for p in record.parts if p.source == "standing")
    assert standing.added_bp == tier.footprint * terms.standing_bp
    assert next(p for p in record.parts if p.source == "volume").added_bp > 0
    assert record.value() == record.added()  # the first month: nothing to decay


def test_the_crew_carries_its_share_split_by_role_weight(data: GameData) -> None:
    _game, state = _started(data)
    heat = state.sub(Heat)
    (site,) = state.sub(Supply).sites
    site_month = heat.record("site", site.id).added()  # type: ignore[union-attr]
    carried = sum(
        next((p.added_bp for p in r.parts if p.source == "site_work"), 0)
        for r in heat.of_level("person")
    )
    assert carried == site_month * data.balance.heat.crew_share_bp // BP


def test_split_is_exact_and_by_weight() -> None:
    out = dict(_split(100, [(1, 1.0), (2, 2.0), (3, 1.0)]))
    assert sum(out.values()) == 100 and out[2] == 50
    assert _split(0, [(1, 1.0)]) == [] and _split(10, []) == []


def test_a_held_plaza_falls_on_the_members_working_it(data: GameData) -> None:
    _game, state = _started(data)
    terms = data.balance.heat.plaza
    home = state.sub(Territory).hold(state.sub(Territory).home_plaza_id)
    assert home is not None
    kind = next(p.kind for p in data.plazas.plazas if p.id == home.plaza_id)
    carried = sum(
        next((p.added_bp for p in r.parts if p.source == "plaza"), 0)
        for r in state.sub(Heat).of_level("person")
    )
    assert carried == terms.held_bp[kind]


def test_pay_above_the_market_rate_and_the_leaders_spending(data: GameData) -> None:
    game, state = _started(data)
    members = state.sub(Members)
    worker = next(e for e in members.employments if e.person_id != LEADER_ID)
    rich = replace(worker, salary_cents=worker.salary_cents * 3 + 10_000_00)
    jobs = tuple(rich if e.id == worker.id else e for e in members.employments)
    state = state.with_sub(replace(members, employments=jobs))
    out = heat_month(state, data, org_view(state), game.balances)
    record = out.state.sub(Heat).record("person", worker.person_id)
    assert record is not None and any(p.source == "pay" and p.added_bp > 0 for p in record.parts)


def test_sitdowns_and_a_mixed_cash_front_fall_on_the_leader(data: GameData) -> None:
    game, state = _started(data)
    council = state.sub(Council)
    state = state.with_sub(replace(council, sitdowns_used=council.sitdowns_used + 2))
    books = state.sub(Books)
    front = Front(1, "retail", 1, state.turn, 0, dirty_paid_cents=50_000_00)
    state = state.with_sub(replace(books, fronts=(front,)))
    out = heat_month(state, data, org_view(state), game.balances)
    leader = out.state.sub(Heat).record("person", LEADER_ID)
    assert leader is not None
    added = {p.source: p.added_bp for p in leader.parts}
    lt, sp = data.balance.heat.leader, data.balance.heat.spending
    assert added["sitdowns"] == 2 * lt.sitdown_bp
    assert added["purchases"] == sp.mixed_purchase_bp * 5


def test_the_enforcer_draws_more_heat(data: GameData) -> None:
    game, state = _started(data)
    council = state.sub(Council)
    state = state.with_sub(replace(council, sitdowns_used=council.sitdowns_used + 1))
    enforcer = state.with_sub(replace(state.sub(Organisation), background="enforcer"))
    plain = heat_month(state, data, org_view(state), game.balances).state
    hot = heat_month(enforcer, data, org_view(enforcer), game.balances).state
    a = plain.sub(Heat).record("person", LEADER_ID)
    b = hot.sub(Heat).record("person", LEADER_ID)
    assert a is not None and b is not None
    gain = data.balance.heat.leader.enforcer_gain_bp
    assert b.part("sitdowns") - a.part("sitdowns") == (
        data.balance.heat.leader.sitdown_bp * gain // BP - data.balance.heat.leader.sitdown_bp
    )


def test_the_press_rises_from_audits_contested_plazas_and_splits(data: GameData) -> None:
    game, state = _started(data)
    terms = data.balance.heat.press
    books = state.sub(Books)
    audited = Front(1, "retail", 1, 0, 0, last_turn=state.turn, last_audited=True)
    state = state.with_sub(replace(books, fronts=(audited,)))
    council = state.sub(Council)
    split = Splinter(1, 2, 3, 2, state.turn - 1, 1)
    state = state.with_sub(replace(council, splinters=(split,)))
    terr = state.sub(Territory)
    home = terr.hold(terr.home_plaza_id)
    assert home is not None
    state = state.with_sub(terr.put(replace(home, contested=True)))
    out = heat_month(state, data, org_view(state), game.balances).state
    press = out.sub(Heat).record("press", PRESS_ID)
    assert press is not None
    added = {p.source: p.added_bp for p in press.parts}
    assert added == {"audits": terms.audit_bp, "contested": terms.contested_bp,
                     "splits": terms.split_bp}  # fmt: skip


def test_a_named_seizure_raises_route_heat_and_costs_control_on_its_path(data: GameData) -> None:
    game, state = _started(data)
    logistics = state.sub(Logistics)
    (route,) = logistics.routes
    seized = ShipmentResult(
        id=900, route_id=route.route_id, kind="cash", product="", lots=0, cents=500_000,
        departed_turn=state.turn - 1, resolved_turn=state.turn, outcome="seized", lost_lots=0,
        lost_cents=500_000, crew_unit_id=0, value_cents=500_000,
    )  # fmt: skip
    state = state.with_sub(replace(logistics, results=(*logistics.results, seized)))
    terr = state.sub(Territory)
    out = heat_month(state, data, org_view(state), game.balances)
    record = out.state.sub(Heat).record("route", route.route_id)
    assert record is not None
    assert next(p.added_bp for p in record.parts if p.source == "seizures") == (
        data.balance.heat.route.seized_bp
    )
    home = terr.hold(terr.home_plaza_id)
    after = out.state.sub(Territory).hold(terr.home_plaza_id)
    assert home is not None and after is not None
    path = data.routes.route(route.route_id).path  # type: ignore[union-attr]
    home_key = next(p.key for p in data.plazas.plazas if p.id == terr.home_plaza_id)
    if home_key in path and home.held:
        cut = data.balance.heat.effects.seizure_control_bp
        assert after.control_bp == max(0, home.control_bp - cut)
        assert any(i.template == "seizure_cost_control" for i in out.log)
    press = out.state.sub(Heat).record("press", PRESS_ID)
    assert press is not None and press.part("seizures") == data.balance.heat.press.seized_bp // 2


def test_one_site_opening_does_not_change_a_routes_heat(data: GameData) -> None:
    game, state = _started(data)
    supply = state.sub(Supply)
    (site,) = supply.sites
    more = state.with_sub(supply.put_site(replace(site, id=site.id + 1, crew_unit_id=None)))
    a = heat_month(state, data, org_view(state), game.balances).state
    b = heat_month(more, data, org_view(more), game.balances).state
    assert a.sub(Heat).of_level("route") == b.sub(Heat).of_level("route")


def test_records_follow_their_subjects(data: GameData) -> None:
    _game, state = _started(data)
    heat = state.sub(Heat)
    logistics = state.sub(Logistics)
    gone = state.with_sub(replace(logistics, routes=()))
    assert sync_records(heat, gone).of_level("route") == ()
    assert sync_records(heat, state) == heat


# --- the roll-up and the feeds -------------------------------------------------------------------


def _with_value(state: CoreState, level: str, target: int, bp: int) -> CoreState:
    heat = state.sub(Heat)
    record = heat.record(level, target) or HeatRecord(level, target)  # type: ignore[arg-type]
    return state.with_sub(heat.put(replace(record, parts=(HeatPart("standing", bp=bp),))))


def test_the_roll_up_is_in_range_and_rises_with_the_leader(data: GameData) -> None:
    _game, state = _started(data)
    low = organisation_terms(state, data, 0).value
    hot = organisation_terms(_with_value(state, "person", LEADER_ID, BP), data, 0).value
    assert 0 <= low < hot <= BP
    rich = organisation_terms(state, data, 10**12)
    assert rich.cash == data.balance.heat.organisation.cash_max_bp


def test_the_councils_term_reads_the_organisations_band(data: GameData) -> None:
    _game, state = _started(data)
    terms = data.balance.heat
    holder = None
    for bp, band in ((0, 0), (5000, 2), (9000, 4)):
        s = state.with_sub(replace(state.sub(Heat), org_bp=bp))
        assert BAND_HEAT.points(s, data, holder) == terms.feeds.council_points[band]  # type: ignore[arg-type]


def test_control_pressure_reads_the_plazas_band(data: GameData) -> None:
    _game, state = _started(data)
    terms = data.balance.heat
    home = state.sub(Territory).home_plaza_id
    (site,) = state.sub(Supply).sites
    hot = _with_value(state, "site", site.id, BP)
    pressure = heat_pressure_bp(hot, data, org_view(hot))[home]
    band = band_of(terms, plaza_heat_terms(hot, data)[home].value(terms))
    assert band >= 1 and pressure == terms.feeds.pressure_bp[band]
    assert heat_pressure_bp(state, data, org_view(state))[home] == 0


def test_informant_drift_rises_only_above_the_line(data: GameData) -> None:
    _game, state = _started(data)
    feeds = data.balance.heat.feeds
    pid = next(p.id for p in state.sub(Members).people if p.id != LEADER_ID)
    before = state.sub(Members).person(pid).hidden[INFORMANT_RISK]  # type: ignore[union-attr]
    assert heat_informant_drift(
        _with_value(state, "person", pid, feeds.informant_line_bp), data
    ) == (_with_value(state, "person", pid, feeds.informant_line_bp))
    hot = heat_informant_drift(_with_value(state, "person", pid, BP), data)
    after = hot.sub(Members).person(pid).hidden[INFORMANT_RISK]  # type: ignore[union-attr]
    assert after == pytest.approx(min(20.0, before + feeds.informant_drift))


# --- KPIs and views ------------------------------------------------------------------------------


def test_the_kpis_are_bands_and_counts(data: GameData) -> None:
    _game, state = _started(data)
    (site,) = state.sub(Supply).sites
    kpis = HeatKpis(data).kpis(_with_value(state, "site", site.id, 7000), 1)
    assert kpis["hot_sites"] == 1 and kpis["org_heat_band"] in range(5)


def test_shares_are_in_five_percent_steps_with_small_sources_as_other() -> None:
    out = shares([("standing", 700), ("volume", 280), ("supply", 20)])
    assert [(s.key, s.pct) for s in out] == [("standing", 70), ("volume", 30)]
    out = shares([("standing", 900), ("volume", 30), ("supply", 30), ("pay", 40)])
    assert {s.key for s in out} == {"standing", "other"}
    assert all(s.pct % 5 == 0 for s in out)
    assert shares([]) == ()


def test_views_carry_no_value_and_pass_the_hidden_check(data: GameData) -> None:
    game, state = _started(data, months=6)
    screen = heat_screen(state, data, game.balances)
    check_public(screen)
    values = {r.value() for r in state.sub(Heat).records} | {state.sub(Heat).org_bp}
    for r in state.sub(Heat).records:
        v = record_view(state, data, r)
        assert v.band in ("low", "raised", "high", "severe", "extreme")
        assert sum(s.pct for s in v.shares) in range(90, 111) or not v.shares
        numbers = {s.pct for s in v.shares} | {v.target_id}
        assert not (numbers & {x for x in values if x % 5})
    org = organisation_view(state, data, game.balances)
    assert org.band and org.hottest


# --- determinism ---------------------------------------------------------------------------------


def test_the_heat_phase_takes_no_generator() -> None:
    assert "rng" not in inspect.signature(heat_month).parameters


def test_same_seed_same_heat(data: GameData) -> None:
    a = play(data, 5, 24).state.sub(Heat)
    b = play(data, 5, 24).state.sub(Heat)
    assert a == b and a.started and a.records


def test_every_record_is_the_sum_of_its_parts_in_range(data: GameData) -> None:
    state = play(data, 3, 48).state
    for r in state.sub(Heat).records:
        assert 0 <= r.value() <= BP and all(p.bp >= 0 for p in r.parts)
    assert 0 <= state.sub(Heat).org_bp <= BP
    assert opening_balances(data)


def _result(rid: int, resolved: int) -> ShipmentResult:
    return ShipmentResult(
        id=rid,
        route_id=1,
        kind="cargo",
        product="cannabis",
        lots=1,
        cents=0,
        departed_turn=resolved,
        resolved_turn=resolved,
        outcome="seized",
        lost_lots=1,
        lost_cents=0,
        crew_unit_id=-1,
        value_cents=1,
    )


def test_named_this_month_reads_results_kept_by_id() -> None:
    """PL-M5c: results are kept sorted by id (as a save reads them back), so a result that
    resolves this month need not be last; every one of this month's is read."""
    from plaza.sim.heat import named_this_month

    logistics = Logistics(results=(_result(83, 18), _result(90, 20), _result(97, 19)))
    assert [r.id for r in named_this_month(logistics, 20)] == [90]
    assert [r.id for r in named_this_month(logistics, 19)] == [97]


def test_a_month_keeps_shipment_results_sorted_by_id(data: GameData) -> None:
    """PL-M5c: the logistics month keeps `results` sorted by id, as every tuple of state."""
    from tests.agency_reference import AggressiveGame

    game = AggressiveGame(data, 5)  # seed 5: id 97 lands in turn 19, ahead of 93 (turn 20)
    for _ in range(24):
        game.month()
        ids = [r.id for r in game.state.sub(Logistics).results]
        assert ids == sorted(ids)

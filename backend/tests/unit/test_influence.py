"""Influence and corruption's rules (PL-M16 sub-tasks 3-6; ADR PL-0016): lines, cost and build;
relief through `INFLUENCE_EFFECTS`; resets; informant risk and exposure."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from simcore.data import DataSet
from simcore.interfaces import Effect
from simcore.kernel.errors import InvalidEffectError
from simcore.state import CoreState

from plaza.sim.agency_data import STAGES
from plaza.sim.agency_state import AgencyState, Enforcement, Informant
from plaza.sim.books_state import Books
from plaza.sim.data_models import GameData
from plaza.sim.errors import InfluenceRuleError
from plaza.sim.heat import RELIEF
from plaza.sim.heat_state import HeatRecord
from plaza.sim.influence import (
    PROTECTION,
    cost_cents,
    costs_month,
    draw_lines,
    eligible_plazas,
    expose_chance_bp,
    influence_month,
    plaza_of,
    relief_effects,
    resets,
    set_relief,
    shock_this_month,
    turn_chance_bp,
    turned_intel,
)
from plaza.sim.influence_actions import SetReach, apply_action
from plaza.sim.influence_data import BP, RELIEF_KEYS
from plaza.sim.influence_effects import ODDS_RELIEF, REACH_CHANGE, influence_effects
from plaza.sim.influence_relief import (
    case_reach_bp,
    case_relief,
    customs_factor_bp,
    discovery_bp,
    raid_cuts,
    venue,
)
from plaza.sim.influence_state import NEVER, Influence, ReachLine, Relief
from plaza.sim.logistics_actions import OpenRouteAction
from plaza.sim.seizure_odds import seizure_factors, seizure_rates
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.streams import rng_factory
from plaza.sim.supply_state import Supply
from tests.support import Game, started

HOME = 4  # sierra_sinaloa: the starting plaza (a district)
CHIHUAHUA = 12  # a district on route 5's path
JUAREZ = 16  # ciudad_juarez: a crossing on route 5's path (trade 25,000)
ALBUQUERQUE = 24  # on no starting path
SIERRA_JUAREZ = 5  # route 5: sierra_sinaloa ... ciudad_juarez, el_paso
CASH = 10**12  # plenty of dirty cash
FIXTURE = HealthCheck.function_scoped_fixture


def with_lines(state: CoreState, *lines: ReachLine) -> CoreState:
    inf = state.sub(Influence)
    for ln in lines:
        inf = inf.put(ln)
    return state.with_sub(inf)


def routed(data: GameData) -> Game:
    g = Game(data)
    g.act(OpenRouteAction(SIERRA_JUAREZ))
    return g


def with_balance(data: GameData, **update: Any) -> GameData:
    influence = data.balance.influence.model_copy(update=update)
    balance = data.balance.model_copy(update={"influence": influence})
    sections = dict(data._set._sections)
    sections["balance"] = balance
    return GameData(DataSet(sections))


def at_level(data: GameData, level: int) -> int:
    return level * data.balance.influence.points_per_level


# --- sub-task 3: where, refusals, cost, build and decay ---------------------------------------


def test_reach_is_bought_where_the_organisation_is(data: GameData) -> None:
    g = routed(data)
    where = eligible_plazas(g.state, data)
    assert {HOME, CHIHUAHUA, JUAREZ} <= where
    assert ALBUQUERQUE not in where


def test_set_reach_sets_a_target_and_logs_it(data: GameData) -> None:
    g = routed(data)
    state, entries, log = apply_action(g.state, SetReach(JUAREZ, "customs", 3), data)
    line = state.sub(Influence).line(JUAREZ, "customs")
    assert line is not None and (line.target, line.points, line.since_turn) == (3, 0, 0)
    assert entries == () and [i.template for i in log] == ["reach_set"]
    again = apply_action(state, SetReach(JUAREZ, "customs", 3), data)
    assert again[0] is state and again[2] == ()  # the same target changes nothing


@pytest.mark.parametrize(
    ("action", "why"),
    [
        (SetReach(ALBUQUERQUE, "police", 1), "present"),
        (SetReach(HOME, "customs", 1), "no such institution"),
        (SetReach(HOME, "army", 1), "no such institution"),
        (SetReach(HOME, "police", 6), "0-5"),
        (SetReach(HOME, "police", -1), "0-5"),
    ],
)
def test_set_reach_refusals(data: GameData, action: SetReach, why: str) -> None:
    g = routed(data)
    with pytest.raises(InfluenceRuleError, match=why):
        apply_action(g.state, action, data)


def test_a_cooling_line_is_refused(data: GameData) -> None:
    g = routed(data)
    state = with_lines(g.state, ReachLine(HOME, "police", cooldown_until=g.state.turn + 3))
    with pytest.raises(InfluenceRuleError, match="lost for now"):
        apply_action(state, SetReach(HOME, "police", 2), data)


def test_cost_is_level_base_and_trade(data: GameData) -> None:
    juarez = plaza_of(data, JUAREZ)
    assert juarez is not None
    assert cost_cents(data, juarez, "customs", 3) == 4_500_000  # $45,000 a month


def test_a_paid_line_posts_to_protection_and_builds(data: GameData) -> None:
    g = routed(data)
    state = with_lines(g.state, ReachLine(JUAREZ, "customs", target=3))
    out = costs_month(state, data, CASH)
    (entry,) = out.entries
    assert sum(ln.amount for ln in entry.lines) == 0
    debit = next(ln for ln in entry.lines if ln.account == PROTECTION)
    assert debit.amount == 4_500_000 and dict(debit.dims) == {"plaza": "ciudad_juarez"}
    line = out.state.sub(Influence).line(JUAREZ, "customs")
    assert line is not None and line.points == 500 and line.paid_cents == 4_500_000
    for _ in range(30):
        out = costs_month(out.state, data, CASH)
    line = out.state.sub(Influence).line(JUAREZ, "customs")
    assert line is not None and line.points == at_level(data, 3)  # builds to its target only


def test_unpaid_reach_is_recorded_and_decays(data: GameData) -> None:
    g = routed(data)
    state = with_lines(g.state, ReachLine(JUAREZ, "customs", points=3000, target=3))
    out = costs_month(state, data, 1_000_000)
    line = out.state.sub(Influence).line(JUAREZ, "customs")
    assert line is not None and line.points == 2000 and line.unpaid_cents == 3_500_000
    unpaid = [u for u in out.state.sub(Books).unpaid if u.kind == "influence"]
    assert [(u.target, u.cents) for u in unpaid] == [(JUAREZ, 3_500_000)]
    assert [i.template for i in out.log] == ["costs_unpaid"]
    assert sum(ln.amount for e in out.entries for ln in e.lines if ln.amount > 0) == 1_000_000


def test_above_target_decays_to_it_and_no_target_lapses(data: GameData) -> None:
    g = routed(data)
    state = with_lines(
        g.state,
        ReachLine(HOME, "police", points=4500, target=2),
        ReachLine(HOME, "courts", points=800, target=0),
    )
    out = costs_month(state, data, CASH)
    inf = out.state.sub(Influence)
    assert inf.line(HOME, "police").points == 4000  # type: ignore[union-attr]
    out = costs_month(out.state, data, CASH)
    inf = out.state.sub(Influence)
    assert inf.line(HOME, "police").points == 4000  # type: ignore[union-attr]
    assert inf.line(HOME, "courts") is None  # lapsed to nothing: dropped


def test_a_plaza_that_stops_qualifying_is_not_paid(data: GameData) -> None:
    state = with_lines(started(data), ReachLine(ALBUQUERQUE, "police", points=2000, target=1))
    out = costs_month(state, data, CASH)
    line = out.state.sub(Influence).line(ALBUQUERQUE, "police")
    assert out.entries == () and line is not None and line.points == 1000


def test_no_line_no_change(data: GameData) -> None:
    state = started(data)
    assert costs_month(state, data, CASH).state is state
    assert influence_month(state, rng_factory(1), data)[0] is state


@settings(
    max_examples=60, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture]
)
@given(
    targets=st.lists(st.integers(0, 5), min_size=1, max_size=12),
    cash=st.lists(st.integers(0, 6_000_000), min_size=12, max_size=12),
    points=st.integers(0, BP),
)
def test_points_levels_and_entries_stay_in_bounds(
    data: GameData, targets: list[int], cash: list[int], points: int
) -> None:
    g = routed(data)
    state = with_lines(g.state, ReachLine(JUAREZ, "customs", points=points))
    for month, target in enumerate(targets):
        line = state.sub(Influence).line(JUAREZ, "customs") or ReachLine(JUAREZ, "customs")
        state = with_lines(state, replace(line, target=target))
        out = costs_month(state, data, cash[month])
        for entry in out.entries:
            assert sum(ln.amount for ln in entry.lines) == 0
        state = out.state
        for ln in state.sub(Influence).lines:
            assert 0 <= ln.points <= BP
            assert 0 <= data.balance.influence.level_of(ln.points) <= 5


# --- sub-task 4: relief through INFLUENCE_EFFECTS -----------------------------------------------


@pytest.mark.parametrize("level", range(6))
def test_each_key_at_each_level(data: GameData, level: int) -> None:
    g = routed(data)
    lines = [
        ReachLine(JUAREZ, inst, points=at_level(data, level))
        for inst in ("police", "customs", "courts", "politics")
    ]
    state = set_relief(with_lines(g.state, *lines), data)
    terms = data.balance.influence.relief
    inf = state.sub(Influence)
    for key in RELIEF_KEYS:
        assert inf.relief_on(JUAREZ, key) == terms[key].at(level)
        assert inf.relief_on(JUAREZ, key) <= terms[key].cap_bp
    assert (inf.relief_on(JUAREZ, "raid_arrests") == 1) == (level >= 3)
    assert (level == 0) == (inf.relief == ())


def test_the_effects_clamp_and_refuse(data: GameData) -> None:
    reg = influence_effects(data)
    state = started(data)
    big = reg.apply(state, [Effect.of(ODDS_RELIEF, HOME, key="seizure", bp=BP)])
    assert big.sub(Influence).relief_on(HOME, "seizure") == 4000  # the cap
    with pytest.raises(InvalidEffectError):
        reg.apply(state, [Effect.of(ODDS_RELIEF, HOME, key="trial", bp=100)])
    with pytest.raises(InvalidEffectError):
        reg.apply(state, [Effect.of(REACH_CHANGE, HOME, institution="customs", delta_bp=500)])
    up = reg.apply(state, [Effect.of(REACH_CHANGE, HOME, institution="police", delta_bp=99_999)])
    assert up.sub(Influence).line(HOME, "police").points == BP  # type: ignore[union-attr]
    down = reg.apply(up, [Effect.of(REACH_CHANGE, HOME, institution="police", delta_bp=-99_999)])
    assert down.sub(Influence).line(HOME, "police") is None  # 0 points, nothing set: dropped


def _relieved(state: CoreState, *rows: Relief) -> CoreState:
    return state.with_sub(replace(state.sub(Influence), relief=rows))


def test_venue_rule_by_kind(data: GameData) -> None:
    g = routed(data)
    state = g.state
    assert venue(state, "organisation", PLAYER_ORG_ID) == HOME
    from plaza.sim.members import Members

    member = min(state.sub(Members).active_ids(PLAYER_ORG_ID))
    assert venue(state, "person", member) == HOME
    assert venue(state, "rival", 1) is None
    sites = state.sub(Supply).sites
    if sites:
        assert venue(state, "site", sites[0].id) == sites[0].plaza_id
    state = _relieved(
        state, Relief(CHIHUAHUA, "case_early", 300), Relief(JUAREZ, "case_early", 900)
    )
    assert case_relief(state, data, "route", SIERRA_JUAREZ, "case_early") == 900  # the most
    assert case_relief(state, data, "organisation", PLAYER_ORG_ID, "case_early") == 0
    assert case_relief(state, data, "rival", 1, "case_early") == 0


def test_stage_reach_and_the_extradition_eras(data: GameData) -> None:
    state = _relieved(
        started(data), Relief(HOME, "case_early", 600), Relief(HOME, "case_late", 1200)
    )
    org = ("organisation", PLAYER_ORG_ID)
    by_stage = {s: case_reach_bp(state, data, *org, STAGES.index(s)) for s in STAGES}
    assert by_stage == {
        "surveillance": 600,
        "investigation": 600,
        "action": 0,
        "indictment": 1200,
        "trial": 1200,
    }
    ag = state.sub(AgencyState)
    era = state.with_sub(replace(ag, era="extradition"))
    assert case_reach_bp(era, data, *org, STAGES.index("trial")) == 600  # halved
    assert case_reach_bp(era, data, *org, STAGES.index("surveillance")) == 600
    assert case_reach_bp(state, data, "rival", 1, STAGES.index("trial")) == 0


def test_discovery_raid_and_customs_read_the_table(data: GameData) -> None:
    state = started(data)
    assert discovery_bp(state, data, "organisation", PLAYER_ORG_ID) == 0
    assert raid_cuts(state, HOME) == (0, 0)
    assert customs_factor_bp(state, (JUAREZ,)) == BP
    state = _relieved(
        state,
        Relief(HOME, "case_discovery", 900),
        Relief(HOME, "raid_equipment", 2400),
        Relief(HOME, "raid_arrests", 1),
        Relief(JUAREZ, "seizure", 1600),
    )
    assert discovery_bp(state, data, "organisation", PLAYER_ORG_ID) == 900
    assert raid_cuts(state, HOME) == (2400, 1)
    assert raid_cuts(state, None) == (0, 0)
    assert customs_factor_bp(state, (CHIHUAHUA, JUAREZ)) == BP - 1600
    assert customs_factor_bp(state, ()) == BP


def test_seizure_odds_gain_the_customs_factor(data: GameData) -> None:
    g = routed(data)
    plain = seizure_factors(g.state, data, SIERRA_JUAREZ, 3000, "cocaine")
    assert plain.reach == BP
    state = _relieved(g.state, Relief(JUAREZ, "seizure", 2400))
    cut = seizure_factors(state, data, SIERRA_JUAREZ, 3000, "cocaine")
    assert cut.reach == BP - 2400
    assert cut.total() == plain.total() * (BP - 2400) // BP
    seized, partial = seizure_rates(state, data, SIERRA_JUAREZ, 3000, "cocaine")
    assert (seized, partial) <= seizure_rates(g.state, data, SIERRA_JUAREZ, 3000, "cocaine")
    lane = seizure_factors(state, data, 1, 3000, None, heat_bp=0)
    assert lane.reach == BP  # a lane reads only the plazas it is given
    landed = seizure_factors(state, data, 1, 3000, None, heat_bp=0, plaza_ids=(JUAREZ,))
    assert landed.reach == BP - 2400


@settings(
    max_examples=80, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture]
)
@given(
    levels=st.tuples(*(st.integers(0, 5) for _ in range(4))),
    risk=st.integers(0, BP),
    stage=st.integers(0, len(STAGES) - 1),
)
def test_relief_stays_within_caps_and_odds_within_bounds(
    data: GameData, levels: tuple[int, int, int, int], risk: int, stage: int
) -> None:
    from plaza.sim.cases import clamp_odds, odds_terms

    g = routed(data)
    insts = ("police", "customs", "courts", "politics")
    lines = [
        ReachLine(p, inst, points=at_level(data, lv))
        for p in (HOME, JUAREZ)
        for inst, lv in zip(insts, levels, strict=True)
        if inst != "customs" or p == JUAREZ
    ]
    state = set_relief(with_lines(g.state, *lines), data)
    caps: dict[str, int] = {k: t.cap_bp for k, t in data.balance.influence.relief.items()}
    assert all(0 < r.bp <= caps[r.key] for r in state.sub(Influence).relief)
    seized, partial = seizure_rates(state, data, SIERRA_JUAREZ, risk, "cocaine")
    assert 0 <= seized + partial <= data.balance.agency.seizure.cap_bp
    t = odds_terms(state, data, "organisation", PLAYER_ORG_ID, None)
    odds = clamp_odds(data, t.raw)
    cases = data.balance.agency.cases
    assert cases.min_odds_bp <= odds <= cases.max_odds_bp
    assert t.reach == case_reach_bp(state, data, "organisation", PLAYER_ORG_ID, 0)
    assert (
        0
        <= case_reach_bp(state, data, "organisation", PLAYER_ORG_ID, stage)
        <= max(caps["case_early"], caps["case_late"])
    )


def test_relief_at_level_zero_is_none(data: GameData) -> None:
    g = routed(data)
    state = set_relief(with_lines(g.state, ReachLine(JUAREZ, "customs", points=1999)), data)
    assert state.sub(Influence).relief == ()
    assert relief_effects(state, data) == []
    from plaza.sim.cases import odds_terms

    plain = odds_terms(g.state, data, "organisation", PLAYER_ORG_ID, None)
    assert odds_terms(state, data, "organisation", PLAYER_ORG_ID, None) == plain


def test_police_reach_relieves_heat_in_its_plaza(data: GameData) -> None:
    corruption = next(p for p in RELIEF if p.source == "corruption")
    state = _relieved(started(data), Relief(HOME, "heat_relief", 120))
    from plaza.sim.members import Members

    member = min(state.sub(Members).active_ids(PLAYER_ORG_ID))
    assert corruption.relief(state, data, HeatRecord("person", member)) == 120
    assert corruption.relief(state, data, HeatRecord("route", SIERRA_JUAREZ)) == 0
    elsewhere = _relieved(started(data), Relief(JUAREZ, "heat_relief", 120))
    assert corruption.relief(elsewhere, data, HeatRecord("person", member)) == 0


# --- sub-task 5: resets ---------------------------------------------------------------------


def test_the_cycle_turnover_takes_politics_and_courts(data: GameData) -> None:
    jan_2009 = 36
    state = with_lines(
        started(data).with_turn(jan_2009),
        ReachLine(HOME, "politics", points=6000, target=3),
        ReachLine(HOME, "courts", points=6000, target=3),
        ReachLine(HOME, "police", points=6000, target=3),
    )
    out, log = resets(state, data, rng_factory(1))
    inf = out.sub(Influence)
    points = {ln.institution: ln.points for ln in inf.lines}
    assert points == {"politics": 3000, "courts": 4500, "police": 6000}
    assert [i.template for i in log] == ["reach_cycle"]
    assert dict(log[0].params) == {"politics": 1, "courts": 1}
    feb = resets(state.with_turn(jan_2009 + 1), data, rng_factory(1))
    assert feb[0].sub(Influence) == state.sub(Influence) and feb[1] == ()


def test_the_2006_escalation_takes_police_and_customs(data: GameData) -> None:
    dec_2006 = 11
    state = with_lines(
        started(data).with_turn(dec_2006),
        ReachLine(HOME, "police", points=4000),
        ReachLine(JUAREZ, "customs", points=4000),
        ReachLine(HOME, "courts", points=4000),
    )
    assert shock_this_month(state, data, rng_factory(1))
    out, log = resets(state, data, rng_factory(1))
    points = {ln.key: ln.points for ln in out.sub(Influence).lines}
    assert points == {(HOME, "courts"): 4000, (HOME, "police"): 2000, (JUAREZ, "customs"): 2000}
    assert [i.template for i in log] == ["reach_shock"]


def test_a_generated_surge_takes_police(data: GameData) -> None:
    aug_2027 = (2027 - 2006) * 12 + 7  # seed 1's first generated enforcement surge
    state = with_lines(started(data).with_turn(aug_2027), ReachLine(HOME, "police", points=4000))
    assert shock_this_month(state, data, rng_factory(1))
    out, _log = resets(state, data, rng_factory(1))
    assert out.sub(Influence).line(HOME, "police").points == 2000  # type: ignore[union-attr]


def test_no_reset_when_no_line_holds_points(data: GameData) -> None:
    state = with_lines(started(data).with_turn(36), ReachLine(HOME, "politics", target=3))
    out, log = resets(state, data, rng_factory(1))
    assert out is state and log == ()


# --- sub-task 6: informant risk and exposure ---------------------------------------------------


class Counting:
    """An `RngFactory` stand-in that counts each stream's uniforms."""

    def __init__(self, seed: int) -> None:
        self.inner = rng_factory(seed)
        self.calls: list[tuple[str, tuple[int, ...]]] = []
        self.draws = 0

    def stream(self, turn: int, name: str, *key: int) -> Any:
        self.calls.append((name, key))
        gen = self.inner.stream(turn, name, *key)
        outer = self

        class Gen:
            def random(self) -> float:
                outer.draws += 1
                return float(gen.random())

        return Gen()


def _programmes(state: CoreState, level: int) -> CoreState:
    ag = state.sub(AgencyState)
    caps = tuple(
        replace(c, level=level) if c.key == "informant_programmes" else c for c in ag.capabilities
    )
    return state.with_sub(replace(ag, capabilities=caps, started=True))


def _played(data: GameData) -> CoreState:
    g = routed(data)
    g.advance(1)  # the agency starts
    return g.state


def test_each_line_with_points_draws_twice_and_no_more(data: GameData) -> None:
    state = with_lines(
        _played(data),
        ReachLine(HOME, "police", points=2000),
        ReachLine(JUAREZ, "customs", points=4000),
        ReachLine(HOME, "courts", target=2),  # no points: draws nothing
    )
    rng = Counting(5)
    draw_lines(state, data, rng)  # type: ignore[arg-type]
    assert rng.calls == [("influence", (HOME, 0)), ("influence", (JUAREZ, 1))]
    assert rng.draws == 4
    empty = Counting(5)
    draw_lines(with_lines(_played(data), ReachLine(HOME, "police", target=1)), data, empty)  # type: ignore[arg-type]
    assert empty.calls == [] and empty.draws == 0


def test_the_same_seed_gives_the_same_turns_and_exposures(data: GameData) -> None:
    hot = with_balance(
        data,
        turn=data.balance.influence.turn.model_copy(update={"max_bp": BP, "divisor": 1}),
        exposure=data.balance.influence.exposure.model_copy(update={"scale_bp": 3000}),
    )
    base = _programmes(_played(hot), 5)
    lines = [ReachLine(p, "police", points=at_level(hot, 5)) for p in (HOME, CHIHUAHUA, JUAREZ)]
    state = with_lines(base, *lines)
    outcomes = []
    for _ in range(2):
        s = state
        trace = []
        for turn in range(state.turn, state.turn + 12):
            s, log = draw_lines(s.with_turn(turn), hot, rng_factory(9))
            trace.append((tuple(ln.turned for ln in s.sub(Influence).lines), len(log)))
        outcomes.append(trace)
    assert outcomes[0] == outcomes[1]
    assert any(any(t) for t, _ in outcomes[0])  # something turned at these odds


def test_no_exposure_without_a_namer(data: GameData) -> None:
    state = with_lines(_programmes(_played(data), 5), ReachLine(HOME, "police", points=BP))
    terms = data.balance.influence
    assert expose_chance_bp(terms, "police", 5, 0) == 0
    for turn in range(state.turn, state.turn + 120):
        s, log = draw_lines(
            state.with_turn(turn), with_balance(data, turn=_no_turn(data)), rng_factory(3)
        )
        assert not s.sub(Influence).exposures and log == ()


def _certain(data: GameData) -> Any:
    """Exposure terms under which any line with a namer is exposed this month."""
    per = {k: BP for k in data.balance.influence.exposure.per_level_bp}
    return data.balance.influence.exposure.model_copy(
        update={"scale_bp": BP, "max_bp": BP, "per_level_bp": per}
    )


def _no_turn(data: GameData) -> Any:
    return data.balance.influence.turn.model_copy(update={"max_bp": 0})


def test_a_flipped_member_can_expose_a_line(data: GameData) -> None:
    sure = with_balance(
        data,
        turn=_no_turn(data),
        exposure=_certain(data),
    )
    state = _played(sure)
    from plaza.sim.members import Members

    member = max(state.sub(Members).active_ids(PLAYER_ORG_ID))
    enf = state.sub(Enforcement)
    state = state.with_sub(replace(enf, informants=(Informant(member, state.turn),)))
    state = with_lines(state, ReachLine(HOME, "police", points=at_level(sure, 2), target=2))
    from plaza.sim.heat_state import PRESS_ID, Heat

    press_before = state.sub(Heat).value("press", PRESS_ID)
    pressure_before = state.sub(AgencyState).pressure_bp
    out, log = draw_lines(state, sure, rng_factory(1))
    inf = out.sub(Influence)
    line = inf.line(HOME, "police")
    assert line is not None and (line.points, line.target) == (0, 0)
    assert line.cooldown_until == state.turn + sure.balance.influence.cooldown_months
    assert [e.revealed for e in inf.exposures] == [False]
    assert [i.template for i in log] == ["reach_exposed"]
    exposed = sure.balance.influence.exposed
    assert out.sub(AgencyState).pressure_bp == min(BP, pressure_before + exposed.pressure_bp)
    assert out.sub(Heat).value("press", PRESS_ID) > press_before
    assert out.sub(Enforcement).intel_on("organisation", PLAYER_ORG_ID) >= exposed.intel_bp


def test_a_turned_line_exposes_itself_and_is_revealed(data: GameData) -> None:
    sure = with_balance(
        data,
        exposure=_certain(data),
    )
    state = with_lines(
        _played(sure), ReachLine(JUAREZ, "customs", points=at_level(sure, 2), turned=True)
    )
    out, log = draw_lines(state, sure, rng_factory(1))
    assert [e.revealed for e in out.sub(Influence).exposures] == [True]
    assert [i.template for i in log] == ["reach_exposed", "reach_turned"]
    assert out.sub(Influence).line(JUAREZ, "customs").turned is False  # type: ignore[union-attr]


def test_turn_chance_reads_programmes_and_is_capped(data: GameData) -> None:
    state = _programmes(_played(data), 2)
    t = data.balance.influence.turn
    assert turn_chance_bp(state, data, HOME, "police", 3) == min(t.max_bp, 20 * 3 * 2 // t.divisor)
    assert turn_chance_bp(_programmes(state, 0), data, HOME, "police", 5) == 0
    assert turn_chance_bp(_programmes(state, 5), data, HOME, "police", 5) <= t.max_bp


def test_turned_intel_stays_under_the_cap(data: GameData) -> None:
    state = with_lines(_played(data), ReachLine(HOME, "police", points=4000, turned=True))
    cap = data.balance.agency.informants.intel_max_bp
    for _ in range(60):
        state = turned_intel(state, data)
    assert state.sub(Enforcement).intel_on("organisation", PLAYER_ORG_ID) == cap
    assert all(i.bp <= cap for i in state.sub(Enforcement).intel)


def test_influence_draws_leave_other_streams_alone(data: GameData) -> None:
    """Buying reach adds row 44's draws only: the month's other draws are keyed apart."""
    state = with_lines(_played(data), ReachLine(HOME, "police", points=4000))
    rng = Counting(2)
    influence_month(state, rng, data)  # type: ignore[arg-type]
    assert {name for name, _key in rng.calls} <= {"influence", "policy"}


def test_a_lapsed_turned_line_is_dropped_unrevealed(data: GameData) -> None:
    g = routed(data)
    state = with_lines(g.state, ReachLine(HOME, "police", points=500, turned=True))
    out = costs_month(state, data, CASH)
    assert out.state.sub(Influence).lines == ()
    assert out.state.sub(Influence).exposures == ()


def test_cooldown_ends(data: GameData) -> None:
    g = routed(data)
    state = with_lines(g.state, ReachLine(HOME, "police", cooldown_until=g.state.turn))
    out = costs_month(state, data, CASH)
    assert out.state.sub(Influence).line(HOME, "police") is None  # its cooldown over: idle


def test_a_fresh_line_has_no_cooldown() -> None:
    assert ReachLine(HOME, "police").cooldown_until == NEVER


def test_the_case_explain_shows_reach_by_band(data: GameData) -> None:
    from plaza.sim.agency_views import discovered_cases, explain_case
    from tests.e2e_fixture import _cases

    state = _cases(data).state
    case = next(c for c in discovered_cases(state, data) if c.outcome is None)
    plain = explain_case(state, data, case.id)
    assert next(t for t in plain.terms if t.key == "reach").band == "none"  # none held
    rows = tuple(
        Relief(p.id, key, 900) for p in data.plazas.plazas for key in ("case_late", "case_early")
    )
    shown = explain_case(_relieved(state, *rows), data, case.id)
    reach = next(t for t in shown.terms if t.key == "reach")
    assert reach.band in ("low", "moderate", "high")
    assert case.stage != "action"  # action takes no reach

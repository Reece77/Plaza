"""PL-M18: the leader's life (ADR PL-0021; brief sub-tasks 4-7, 10 and 12).

Persona drift, sources, caps and effects; stress sources, reliefs and burnout with its answers;
energy; the clean book; death of age and at very high personal heat after a warning; dynasty
mode; and the owner's temper (PL-0017 amendment)."""

from __future__ import annotations

from dataclasses import replace
from functools import cache

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from simcore.kernel.errors import InvalidActionError
from simcore.kernel.ledger import apply_entries
from simcore.state import CoreState, decode_state, encode_state

from plaza.loader import game_data
from plaza.sim.actions import ACTION_KINDS
from plaza.sim.automation.actions import SetOwnerTemper
from plaza.sim.automation.rules import Look, production
from plaza.sim.automation.state import CAUTIOUS, STEADY, AreaSetting, Automation
from plaza.sim.books import chart
from plaza.sim.data_models import GameData
from plaza.sim.decisions import Decisions
from plaza.sim.errors import AutomationRuleError, GameOverError, LeaderRuleError
from plaza.sim.family.state import Family
from plaza.sim.heat import band_of
from plaza.sim.heat_state import Heat
from plaza.sim.leader import mortality
from plaza.sim.leader.actions import (
    ContinueDynasty,
    EndCampaign,
    GoToGround,
    PushOn,
    Rest,
    SetLifestyle,
    SetProtection,
)
from plaza.sim.leader.config import TRAIT_MAX, TRAITS
from plaza.sim.leader.month import energy_budget, leader_month, life_share
from plaza.sim.leader.persona import add_points, drift, effect_sizes, persona_month
from plaza.sim.leader.state import Leader, LeaderLife, StressPart
from plaza.sim.leader.stress import StressInputs, apply_stress, stress_parts
from plaza.sim.leader.views import leader_view
from plaza.sim.members import Members
from plaza.sim.setup import new_game
from plaza.sim.state import CAMPAIGN_COMPLETE, REGISTRY, SaveInfo, is_active, last_turn
from plaza.sim.streams import rng_factory
from plaza.sim.structure import player_person
from plaza.sim.supply_state import Supply
from plaza.sim.turn import advance_turn
from tests.support import Game


@cache
def data() -> GameData:
    return game_data()


def game(
    d: GameData | None = None,
    seed: int = 7,
    lean: str = "",
    family: str = "none",
    dynasty: bool = False,
) -> Game:
    """`tests.support.Game` from a New game with the leader's settings."""
    d = d or data()
    g = Game(d, seed)
    made = new_game(
        name=f"g{seed}",
        master_seed=seed,
        org_name="The Organisation",
        leader_name="The Leader",
        background="smuggler",
        scenario_id=d.scenarios.default_scenario,
        difficulty=d.scenarios.default_difficulty,
        ironman=False,
        data=d,
        lean=lean,
        family=family,
        dynasty=dynasty,
    )
    g.state = made.state
    g.balances = apply_entries({}, made.ledger_entries, chart(d))
    return g


def life_of(state: CoreState) -> LeaderLife:
    life = state.sub(Leader).life(player_person(state))
    assert life is not None
    return life


def with_strain(state: CoreState, strain: float) -> CoreState:
    members = state.sub(Members)
    pid = player_person(state)
    people = tuple(replace(p, strain=strain) if p.id == pid else p for p in members.people)
    return state.with_sub(replace(members, people=people))


def with_data(**changes: object) -> GameData:
    """The game data with `leader` balance sections replaced."""
    d = data()
    lb = d.balance.leader.model_copy(update=changes)
    return sections(balance=d.balance.model_copy(update={"leader": lb}))


def sections(**changed: object) -> GameData:
    """The game data with whole sections replaced (test-only)."""
    from simcore.data import DataSet

    made = dict(data()._set._sections)
    made.update(changed)
    return GameData(DataSet(made))  # type: ignore[arg-type]


# --- data and setup -----------------------------------------------------------------------------


def test_leader_data_loads_and_every_source_names_a_trait() -> None:
    d = data()
    assert tuple(t.key for t in d.leader.traits) == TRAITS
    assert {s.trait for s in d.leader.sources} <= set(TRAITS)
    assert {e.trait for e in d.leader.effects} <= set(TRAITS)
    assert d.balance.family.adult_age >= 18  # content rule 3: heirs are adults


def test_new_game_starts_the_record_and_the_lean() -> None:
    g = game(lean="discreet")
    life = life_of(g.state)
    pb = data().balance.leader.persona
    assert life.discreet == pb.lean and life.feared == pb.start
    leader = g.state.sub(Leader)
    assert leader.started and leader.length == "standard"
    assert [gen.person_id for gen in leader.generations] == [player_person(g.state)]
    with pytest.raises(LeaderRuleError):
        game(lean="loud")


def test_actions_are_registered() -> None:
    for kind in (
        "set_lifestyle",
        "set_protection",
        "set_family_time",
        "bring_in_heir",
        "rest",
        "push_on",
        "go_to_ground",
        "continue_dynasty",
        "end_campaign",
        "set_owner_temper",
    ):
        assert kind in ACTION_KINDS


# --- persona ------------------------------------------------------------------------------------


@given(value=st.floats(0, 100), start=st.floats(0, 100), step=st.floats(0, 10))
def test_drift_moves_toward_start_and_never_past(value: float, start: float, step: float) -> None:
    out = drift(value, start, step)
    assert min(value, start) <= out <= max(value, start)
    assert abs(out - value) <= step + 1e-9


@settings(max_examples=60)
@given(
    source=st.sampled_from([s.key for s in data().leader.sources]),
    months=st.lists(st.floats(0, 50), max_size=30),
)
def test_a_source_never_passes_its_yearly_cap_or_the_trait_max(
    source: str, months: list[float]
) -> None:
    d = data()
    sdef = d.leader.source(source)
    assert sdef is not None
    life = LeaderLife(person_id=1, since_turn=0)
    for t, points in enumerate(months):
        life = add_points(d, life, t, source, points)
        assert life.year_total(source) <= sdef.cap + 1e-9
        assert 0.0 <= life.trait(sdef.trait) <= TRAIT_MAX


def test_lavish_living_builds_reckless_up_to_the_cap_and_a_new_year_resets_it() -> None:
    d = data()
    free = tuple(x.model_copy(update={"cost_cents": 0}) for x in d.leader.lifestyles)
    paid = sections(leader=d.leader.model_copy(update={"lifestyles": free}))
    g = game(paid)  # lavish, paid for
    g.act(SetLifestyle("lavish"))
    g.advance(12)  # January to December 2006
    life = life_of(g.state)
    sdef = data().leader.source("lavish_living")
    assert sdef is not None
    assert life.year_total("lavish_living") == pytest.approx(sdef.cap)
    assert any(c.source == "lavish_living" for c in life.causes)
    g.advance()  # January 2007: the year's totals start again
    assert life_of(g.state).year_total("lavish_living") == pytest.approx(sdef.points)


def test_traits_drift_back_without_sources() -> None:
    g = game(lean="feared")
    start = life_of(g.state).feared
    g.advance(3)
    assert life_of(g.state).feared < start


def test_persona_month_reads_shown_settings_and_draws_nothing() -> None:
    g = game()
    g.act(SetLifestyle("modest"))
    life = persona_month(g.state, data(), life_of(g.state))  # takes no stream at all
    assert life.discreet > life_of(g.state).discreet - data().balance.leader.persona.drift


def test_effects_apply_at_threshold_only() -> None:
    d = data()
    threshold = d.balance.leader.persona.threshold
    life = LeaderLife(person_id=1, since_turn=0, discreet=threshold - 0.01)
    assert effect_sizes(d, life) == {}
    assert effect_sizes(d, replace(life, discreet=threshold)) == {"heat": -60.0}
    both = effect_sizes(d, replace(life, feared=threshold, respected=threshold))
    assert both == {"confidence": pytest.approx(0.1), "control": 20.0}


# --- stress -------------------------------------------------------------------------------------


def _inputs(**kw: object) -> StressInputs:
    base: dict[str, object] = {
        "energy_used": 0,
        "energy_budget": 60,
        "family_time": 0,
        "has_partner": False,
        "lifestyle_stress": 0.0,
        "rested": False,
    }
    base.update(kw)
    return StressInputs(**base)  # type: ignore[arg-type]


def test_energy_above_comfort_strains_and_family_time_and_rest_relieve() -> None:
    g = game()
    d = data()
    pid = player_person(g.state)
    sb = d.balance.leader.stress
    assert stress_parts(g.state, d, pid, _inputs()) == ()
    full = stress_parts(g.state, d, pid, _inputs(energy_used=60))
    assert full == (StressPart("energy", pytest.approx(sb.energy_load)),)
    calm = stress_parts(g.state, d, pid, _inputs(family_time=20, has_partner=True))
    assert calm == (StressPart("family_time", -sb.family_calm),)
    assert stress_parts(g.state, d, pid, _inputs(family_time=20)) == ()  # no partner
    rested = stress_parts(g.state, d, pid, _inputs(rested=True))
    assert rested == (StressPart("rest", -sb.rest),)


def test_the_organisations_heat_strains_the_leader_by_its_band() -> None:
    """PL-M20b (question 10): nothing below `org_heat_from_band`, then a step a band."""
    g = game()
    d = data()
    sb = d.balance.leader.stress
    pid = player_person(g.state)
    floors = (0, *d.balance.heat.bands)
    for band, floor in enumerate(floors):
        g.state = g.state.with_sub(replace(g.state.sub(Heat), started=True, org_bp=floor))
        parts = {p.key: p.points for p in stress_parts(g.state, d, pid, _inputs())}
        want = sb.org_heat_band * max(0, band - sb.org_heat_from_band + 1)
        assert parts.get("organisation_heat", 0.0) == want
    assert want > 0


def test_apply_stress_uses_sim_cores_burnout_thresholds() -> None:
    d = data()
    g = game()
    person = g.state.sub(Members).person(player_person(g.state))
    assert person is not None
    cfg = d.balance.strain
    hot = apply_stress(replace(person, strain=cfg.burnout_at - 1), 5, d, (StressPart("war", 2),))
    assert hot.burnt_out and hot.burnout_since == 5
    calm = apply_stress(replace(hot, strain=cfg.burnout_exit), 6, d, (StressPart("rest", -1),))
    assert not calm.burnt_out
    floor = apply_stress(person, 7, d, (StressPart("rest", -500),))
    assert floor.strain == 0.0


def test_a_burnout_is_reported_and_answered_once() -> None:
    g = game()
    with pytest.raises(LeaderRuleError):
        g.act(Rest())
    g.state = with_strain(g.state, 100.0)
    result = g.advance()
    assert "leader_burnout" in [i.template for i in result.log_items]
    assert energy_budget(data(), g.state.sub(Members).person(player_person(g.state))) < (
        data().balance.leader.energy.per_month
    )
    assert life_share(g.state, data(), player_person(g.state)) < 1.0
    g.act(Rest())
    assert life_of(g.state).energy_left == 0 and life_of(g.state).burnout_answered
    with pytest.raises(LeaderRuleError):
        g.act(PushOn())
    before = g.state.sub(Members).person(player_person(g.state))
    g.advance()
    after = g.state.sub(Members).person(player_person(g.state))
    assert before is not None and after is not None and after.strain < before.strain


def test_pushing_on_adds_strain_and_recklessness() -> None:
    g = game()
    g.state = with_strain(g.state, 100.0)
    g.advance()
    strain = g.state.sub(Members).person(player_person(g.state)).strain  # type: ignore[union-attr]
    reckless = life_of(g.state).reckless
    g.act(PushOn())
    person = g.state.sub(Members).person(player_person(g.state))
    assert person is not None and person.strain >= min(100.0, strain)
    assert life_of(g.state).reckless > reckless


def test_v1_actions_never_run_out_of_energy() -> None:
    """A month's energy covers every sit-down of a meeting, the default family time, bringing
    an heir in and going to ground: no v1 play is refused for energy (brief sub-task 6)."""
    d = data()
    eb = d.balance.leader.energy
    sitdowns = d.balance.council.lobby.sitdowns_per_meeting
    most = sitdowns * eb.sitdown + eb.bring_in + eb.ground + eb.family_time_default
    assert most <= energy_budget(d, None) == eb.per_month


# --- the clean book -----------------------------------------------------------------------------


@settings(max_examples=8, deadline=None)
@given(
    lifestyle=st.sampled_from(["modest", "comfortable", "lavish"]),
    protection=st.sampled_from(["none", "some", "full"]),
    months=st.integers(1, 6),
)
def test_the_leaders_costs_stay_in_the_clean_book_and_never_overdraw(
    lifestyle: str, protection: str, months: int
) -> None:
    g = game(data(), seed=3)
    g.act(SetLifestyle(lifestyle))
    g.act(SetProtection(protection))
    accounts = {a.code: a for a in data().accounts.accounts}
    for _ in range(months):
        result = g.advance()
        for e in result.ledger_entries:
            books = {accounts[line.account].book for line in e.lines}
            assert len(books) == 1
            if any(line.account.startswith("C56") for line in e.lines):
                assert books == {"clean"}
        assert all(
            v >= 0 for (_, code, *_), v in g.balances.items() if code == "C1300_leader_account"
        )


def test_an_unaffordable_lifestyle_steps_down_with_a_line() -> None:
    g = game()
    g.act(SetLifestyle("lavish"))
    g.act(SetProtection("full"))
    lines = []
    for _ in range(3):
        lines += [i.template for i in g.advance().log_items]
    life = life_of(g.state)
    if life.lifestyle != "lavish":
        assert "leader_lifestyle_down" in lines
    if life.protection != "full":
        assert "leader_protection_down" in lines


# --- death --------------------------------------------------------------------------------------


def test_no_death_of_age_before_the_table_starts() -> None:
    d = data()
    assert mortality.age_chance(d, d.balance.leader.mortality.from_age - 1, 50.0, 0, False) == 0
    old = mortality.age_chance(d, 85, 0.0, 0, False)
    stressed = mortality.age_chance(d, 85, 100.0, 0, False)
    calm = mortality.age_chance(d, 85, 0.0, 20, True)
    assert 0 < calm < old < stressed


def test_the_risk_needs_two_warning_months_and_an_unanswered_month() -> None:
    d = data()
    life = LeaderLife(person_id=1, since_turn=0, warning_months=1)
    assert mortality.risk_chance(d, life, 10) == 0
    warned = replace(life, warning_months=2)
    assert mortality.risk_chance(d, warned, 10) > 0
    assert mortality.risk_chance(d, replace(warned, answered_turn=10), 10) == 0
    assert mortality.risk_chance(d, replace(warned, ground_until=11), 10) == 0
    guarded = mortality.risk_chance(d, replace(warned, protection="full"), 10)
    assert 0 < guarded < mortality.risk_chance(d, warned, 10)


def test_going_to_ground_answers_a_warning_only() -> None:
    g = game()
    with pytest.raises(LeaderRuleError):
        g.act(GoToGround())
    life = replace(life_of(g.state), warning_months=2)
    g.state = g.state.with_sub(g.state.sub(Leader).put_life(life))
    g.act(GoToGround())
    life = life_of(g.state)
    assert life.ground_until == g.state.turn + data().balance.leader.risk.ground_months
    assert life.answered_turn == g.state.turn
    assert life_share(g.state, data(), life.person_id) < 1.0


def _old(state: CoreState, years: int) -> CoreState:
    members = state.sub(Members)
    pid = player_person(state)
    people = tuple(
        replace(p, birth_turn=state.turn - years * 12) if p.id == pid else p for p in members.people
    )
    return state.with_sub(replace(members, people=people))


def test_death_of_age_is_drawn_in_january_and_calls_the_succession() -> None:
    sure = with_data(mortality=data().balance.leader.mortality.model_copy(update={"mult": 1000.0}))
    g = game(sure)
    g.state = _old(g.state, 90)
    first = player_person(g.state)
    templates: list[str] = []
    while g.state.turn < 12 and is_active(g.state):
        templates += [i.template for i in g.advance().log_items]
    assert "leader_died" in templates
    leader = g.state.sub(Leader)
    gone = leader.life(first)
    assert gone is not None and gone.ended == "death"
    if is_active(g.state):
        assert player_person(g.state) != first
        assert leader.current_generation() is not None


def test_mortality_draws_are_seeded() -> None:
    d = data()
    a = mortality.life_draw(rng_factory(5), 12, 1, 0, 2007).random()
    b = mortality.life_draw(rng_factory(5), 12, 1, 0, 2007).random()
    c = mortality.life_draw(rng_factory(6), 12, 1, 0, 2007).random()
    assert a == b != c
    del d


# --- dynasty ------------------------------------------------------------------------------------


def _strip(state: CoreState) -> str:
    """The state's encoding without the length (the only thing the mode writes before 2036)."""
    state = state.with_sub(replace(state.sub(Leader), length="standard"))
    state = state.with_sub(replace(state.sub(SaveInfo), campaign_turns=0))
    return str(encode_state(state))


def test_nothing_before_2036_depends_on_the_mode() -> None:
    a, b = game(seed=4), game(seed=4, dynasty=True)
    assert last_turn(b.state) > last_turn(a.state)
    for _ in range(14):
        a.advance()
        b.advance()
        assert _strip(a.state) == _strip(b.state)
        assert a.balances == b.balances


def test_campaign_end_waits_for_the_choice_and_dynasty_plays_on() -> None:
    g = game()
    end = last_turn(g.state)
    g.state = g.state.with_sub(replace(g.state.sub(SaveInfo), ended_turn=end)).with_meta(
        status=CAMPAIGN_COMPLETE
    )
    assert leader_view(g.state, data(), g.balances).at_end
    with pytest.raises(GameOverError):
        g.act(SetLifestyle("modest"))
    g.act(EndCampaign())
    assert g.state.sub(Leader).declined and not is_active(g.state)
    with pytest.raises(LeaderRuleError):
        g.act(EndCampaign())
    with pytest.raises(LeaderRuleError):
        g.act(ContinueDynasty())
    g2 = game()
    g2.state = g2.state.with_sub(replace(g2.state.sub(SaveInfo), ended_turn=end)).with_meta(
        status=CAMPAIGN_COMPLETE
    )
    g2.act(ContinueDynasty())
    assert is_active(g2.state)
    assert (
        last_turn(g2.state) == g2.state.meta.start_turn + data().balance.dynasty.campaign_turns - 1
    )
    with pytest.raises(LeaderRuleError):
        g2.act(ContinueDynasty())


def test_end_campaign_only_at_the_end() -> None:
    g = game()
    with pytest.raises(LeaderRuleError):
        g.act(EndCampaign())


# --- the owner's temper -------------------------------------------------------------------------


def test_temper_is_set_only_for_an_owner() -> None:
    g = game()
    with pytest.raises(AutomationRuleError):
        g.act(SetOwnerTemper(2, CAUTIOUS))
    with pytest.raises(InvalidActionError):
        g.act(SetOwnerTemper(2, "bold"))


def _heated(state: CoreState, band: int) -> CoreState:
    terms = data().balance.heat
    value = next(v for v in range(0, 10_001, 50) if band_of(terms, v) == band)
    return state.with_sub(replace(state.sub(Heat), org_bp=value, started=True))


@pytest.mark.parametrize("band", [0, 1, 2, 3, 4])
def test_a_cautious_owner_never_raises_a_plan_at_raised_heat(band: int) -> None:
    g = game(seed=2)
    g.advance(6)
    d = data()
    state = _heated(g.state, band)
    setting = AreaSetting("production", owner_id=2, limit_cents=10**9)
    steady = production(Look(state, d, g.balances, setting, 2, True))
    auto = state.sub(Automation).with_temper(2, CAUTIOUS)
    careful = production(Look(state.with_sub(auto), d, g.balances, setting, 2, True))
    sites = {s.id: s.plan_pct for s in state.sub(Supply).sites}
    if band < d.balance.automation.temper.cautious_from_band:
        assert careful == steady  # below the band a cautious owner is a steady one
        return
    for move in careful:
        plan = getattr(move.action, "plan_pct", None)
        site = getattr(move.action, "site_id", None)
        assert plan is not None and site is not None and plan <= sites[site]
    wrong = production(Look(state.with_sub(auto), d, g.balances, setting, 2, False))
    assert wrong == []


def test_steady_is_the_default_and_is_not_stored() -> None:
    auto = Automation()
    assert auto.temper_of(5) == STEADY
    assert auto.with_temper(5, STEADY).tempers == ()
    assert auto.with_temper(5, CAUTIOUS).with_temper(5, STEADY).tempers == ()


# --- persistence ----------------------------------------------------------------------------------


def test_the_leader_and_family_survive_a_round_trip() -> None:
    g = game(lean="respected", family="partner_children")
    g.advance(3)
    again = decode_state(REGISTRY, encode_state(g.state))
    assert again.sub(Leader) == g.state.sub(Leader)
    assert again.sub(Family) == g.state.sub(Family)


def test_the_leader_phase_is_pure_and_seeded() -> None:
    a, b = game(seed=9, family="partner_children"), game(seed=9, family="partner_children")
    ra = leader_month(a.state, a.rng, data(), a.balances)
    rb = leader_month(b.state, b.rng, data(), b.balances)
    assert ra == rb
    one = advance_turn(a.state, Decisions(), a.rng, data(), a.balances)
    two = advance_turn(b.state, Decisions(), b.rng, data(), b.balances)
    assert one.new_state == two.new_state

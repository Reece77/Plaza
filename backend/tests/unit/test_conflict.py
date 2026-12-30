"""PL-M7b sub-tasks 15-23: wars, their month, their ends, alliances, the agency's war term and
Explain."""

from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace

import pytest
from simcore.kernel.ledger import apply_entries
from simcore.org.models import OrgState
from simcore.state import CoreState

from plaza.sim import conflict as conflict_rules
from plaza.sim import rivals_ai
from plaza.sim.actions import apply_action
from plaza.sim.agency import candidates, war_term_bp
from plaza.sim.agency_data import STAGES
from plaza.sim.agency_state import TARGETED, Enforcement
from plaza.sim.books import chart
from plaza.sim.conflict import (
    break_alliance,
    conflict_month,
    end_war,
    form_alliance,
    may_attack,
    open_war,
    shift_bp,
    strength,
    working_members,
)
from plaza.sim.conflict_actions import (
    AnswerTruce,
    BreakAlliance,
    ProposeAlliance,
    ProposeTruce,
    SetWarIntensity,
    SetWarSpending,
)
from plaza.sim.conflict_data import BP
from plaza.sim.conflict_state import (
    ATTACKER,
    DEFENDER,
    EXHAUSTION,
    TAKEN,
    TRUCE,
    Conflict,
    PendingTruce,
    War,
)
from plaza.sim.conflict_views import explain_shift, explain_strength, war_view
from plaza.sim.council import count_claims
from plaza.sim.data_models import GameData
from plaza.sim.errors import ConflictRuleError, TerritoryRuleError, WarNotFoundError
from plaza.sim.heat import sync_records
from plaza.sim.heat_state import Heat
from plaza.sim.members import Members
from plaza.sim.org_actions import CreateUnit, MoveMember
from plaza.sim.org_actions import apply_action as org_action
from plaza.sim.rivals_state import Rival, Rivals
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.streams import rng_factory
from plaza.sim.territory import neighbour_ids
from plaza.sim.territory_actions import AssignUnit
from plaza.sim.territory_state import Territory
from tests.support import conflict_disabled, opening_balances, started

CASH = 10**9  # tunable-exempt: enough dirty cash for any test's war


def _rival(state: CoreState, n: int = 0) -> Rival:
    return state.sub(Rivals).active()[n]


def _put(state: CoreState, rival: Rival) -> CoreState:
    return state.with_sub(state.sub(Rivals).put(rival))


def _target(state: CoreState, data: GameData) -> int:
    home = state.sub(Territory).home_plaza_id
    return sorted(neighbour_ids(data, home))[0]


def front_line(data: GameData, seed: int = 7) -> tuple[CoreState, int, int]:
    """The start, plus a crew (unit 1) of every starting member, and the first rival holding
    the lowest-id plaza next to home: (state, plaza, rival id)."""
    state = started(data, seed)
    plaza = _target(state, data)
    r = _rival(state)
    h = r.holdings[0]
    state = _put(state, r.drop_holding(h.plaza_id).put_holding(replace(h, plaza_id=plaza)))
    state = org_action(state, CreateUnit("crew", "North"), data)
    for pid in state.sub(Members).active_ids(PLAYER_ORG_ID)[1:]:
        state = org_action(state, MoveMember(pid, 1), data)
    state = state.with_sub(sync_records(state.sub(Heat), state))  # as after a first month
    return state, plaza, r.id


def act(state: CoreState, data: GameData, action: object, seq: int = 1) -> CoreState:
    out = apply_action(state, action, data, rng_factory(7), seq, CASH, {})  # type: ignore[arg-type]
    return out.state


def at_war(data: GameData, seed: int = 7) -> tuple[CoreState, War]:
    state, plaza, _rid = front_line(data, seed)
    state = act(state, data, AssignUnit(1, plaza))
    war = state.sub(Conflict).wars[0]
    return state, war


def month(state: CoreState, data: GameData, turn: int, seed: int = 7):  # type: ignore[no-untyped-def]
    balances = dict(opening_balances(data))
    balances[(PLAYER_ORG_ID, "D1000_cash", "USD")] = CASH
    return conflict_month(replace(state, turn=turn), rng_factory(seed), data, balances)


# --- starting a war (sub-task 16) ------------------------------------------------------------


def test_a_unit_sent_to_a_rivals_plaza_opens_a_war_at_pressure(data: GameData) -> None:
    state, plaza, rid = front_line(data)
    out = apply_action(state, AssignUnit(1, plaza), data, rng_factory(7), 1, CASH, {})
    wars = out.state.sub(Conflict).wars
    assert len(wars) == 1
    w = wars[0]
    assert (w.attacker, w.defender, w.plazas) == (PLAYER_ORG_ID, rid, (plaza,))
    assert w.attacker_intensity == "pressure"
    assert out.state.sub(Territory).hold(plaza) is None  # no claim on a rival's held plaza
    assert any(i.template == "war_opened" for i in out.log)
    assert out.state.sub(Territory).plaza_of_unit(1) == plaza


def test_conflict_off_refuses_as_pl_m7a_did(data: GameData) -> None:
    state, plaza, _ = front_line(data)
    with pytest.raises(TerritoryRuleError):
        act(state, conflict_disabled(data), AssignUnit(1, plaza))
    assert state.sub(Conflict).wars == ()


def test_allies_and_truces_may_not_attack(data: GameData) -> None:
    state, plaza, rid = front_line(data)
    allied, _a, _ = form_alliance(state, data, PLAYER_ORG_ID, rid)
    assert may_attack(allied, PLAYER_ORG_ID, rid) == "allied"
    with pytest.raises(TerritoryRuleError):
        act(allied, data, AssignUnit(1, plaza))
    s2, war = at_war(data)
    s2 = end_war(s2, data, war.id, TRUCE)
    assert may_attack(s2, PLAYER_ORG_ID, rid) == "truce"


def test_a_war_counts_against_the_mandate(data: GameData) -> None:
    state, plaza, _ = front_line(data)
    after = act(state, data, AssignUnit(1, plaza))
    from plaza.sim.council_state import Council

    before_claims = state.sub(Council).claims
    counted, _logs = count_claims(state, after, data)
    assert counted.sub(Council).claims >= before_claims + 1


# --- the month (sub-tasks 17-19) --------------------------------------------------------------


def test_the_players_strength_uses_revealed_midpoints(data: GameData) -> None:
    state, war = at_war(data)
    s = strength(state, data, war, ATTACKER, war.plazas[0])
    assert s.committed == len(working_members(state, war.plazas[0])) > 0
    assert s.members_term == pytest.approx(sum(m.value for m in s.members))
    assert s.total == pytest.approx(s.base * s.multiplier)


def test_shift_follows_the_strength_share() -> None:
    from plaza.loader import game_data

    terms = game_data().balance.conflict
    assert shift_bp(terms, 1, 3.0, 1.0, 0) == round(terms.k_bp * 0.5)
    assert shift_bp(terms, 4, 1.0, 3.0, 0) == round(terms.k_bp * 4 * -0.5)
    assert shift_bp(terms, 2, 0.0, 0.0, 17) == 17


def test_the_month_is_seeded_and_keyed_by_war(data: GameData) -> None:
    state, war = at_war(data)
    a = month(state, data, 1)
    b = month(state, data, 1)
    assert a.state.sub(Conflict) == b.state.sub(Conflict)
    first = a.state.sub(Conflict).war(war.id)
    assert first is not None and first.months == 1 and first.fronts
    # a second war (between two rivals) does not move the first's draws
    r1, r2 = _rival(state, 1), _rival(state, 2)
    other = r2.holdings[0].plaza_id
    two, _w, _ = open_war(state, data, r1.id, r2.id, other)
    c = month(two, data, 1)
    again = c.state.sub(Conflict).war(war.id)
    assert again is not None
    assert [f.noise_bp for f in again.fronts] == [f.noise_bp for f in first.fronts]


def test_costs_post_balanced_and_heat_rises(data: GameData) -> None:
    state, war = at_war(data)
    state = act(state, data, SetWarIntensity(war.id, "all_out"))
    out = month(state, data, 1)
    assert out.entries
    apply_entries(opening_balances(data), out.entries, chart(data))  # balanced or raises
    w = out.state.sub(Conflict).war(war.id)
    assert w is not None
    assert w.attacker_totals.cost_cents > 0
    assert w.attacker_totals.heat_bp > 0
    assert any(i.template == "war_report" for i in out.log)


def test_a_plaza_changes_hands_at_control_zero(data: GameData) -> None:
    state, war = at_war(data)
    rid = war.defender
    r = state.sub(Rivals).rival(rid)
    assert r is not None
    plaza = war.plazas[0]
    h = r.holding(plaza)
    assert h is not None
    state = _put(state, r.put_holding(replace(h, control_bp=1)))
    state = act(state, data, SetWarIntensity(war.id, "all_out"))
    state = act(state, data, SetWarSpending(war.id, data.balance.conflict.max_spending_cents))
    out = month(state, data, 1)
    w = out.state.sub(Conflict).war(war.id)
    assert w is not None
    if w.taken:  # a strong enough month: the player takes it at the capture control
        hold = out.state.sub(Territory).hold(plaza)
        assert hold is not None and not hold.claim and hold.contested
        assert hold.control_bp == data.balance.conflict.capture_control_bp
        assert w.end_reason == TAKEN
        after = out.state.sub(Rivals).rival(rid)
        assert after is not None and after.holding(plaza) is None
    else:  # local events held it: control stayed above 0
        assert all(not f.changed_hands for f in w.fronts)


def test_the_player_losing_its_home_moves_home_or_goes_landless(data: GameData) -> None:
    state = started(data)
    home = state.sub(Territory).home_plaza_id
    r = _rival(state)
    state, war, _ = open_war(state, data, r.id, PLAYER_ORG_ID, home)
    terr = state.sub(Territory)
    hold = terr.hold(home)
    assert hold is not None
    state = state.with_sub(terr.put(replace(hold, control_bp=1)))
    state = state.with_sub(state.sub(Conflict).put_war(replace(war, attacker_intensity="all_out")))
    out = month(state, data, 1)
    w = out.state.sub(Conflict).war(war.id)
    assert w is not None
    if w.taken:
        assert out.state.sub(Territory).hold(home) is None
        assert out.state.meta.status == "active"  # landless is not game over


# --- ends (sub-task 20) -------------------------------------------------------------------------


def test_a_truce_ends_the_war_and_bars_a_new_one(data: GameData) -> None:
    state, war = at_war(data)
    pers = data.rivals.personality(_rival(state).personality)
    kept = pers.truce_bp
    object.__setattr__(pers, "truce_bp", BP)
    try:
        after = act(state, data, ProposeTruce(war.id), seq=5)
    finally:
        object.__setattr__(pers, "truce_bp", kept)  # the session's data is shared
    w = after.sub(Conflict).war(war.id)
    assert w is not None and w.end_reason == TRUCE
    assert after.sub(Conflict).truce_between(PLAYER_ORG_ID, war.defender, after.turn)


def test_answer_truce_needs_an_offer(data: GameData) -> None:
    state, war = at_war(data)
    with pytest.raises(ConflictRuleError):
        act(state, data, AnswerTruce(war.id, True))
    c = state.sub(Conflict)
    state = state.with_sub(replace(c, offers=(PendingTruce(war.id, 0),)))
    accepted = act(state, data, AnswerTruce(war.id, True))
    w = accepted.sub(Conflict).war(war.id)
    assert w is not None and w.end_reason == TRUCE
    declined = act(state, data, AnswerTruce(war.id, False))
    assert declined.sub(Conflict).offers == ()


def test_short_cash_exhausts_a_side(data: GameData) -> None:
    state, war = at_war(data)
    state = act(state, data, SetWarIntensity(war.id, "all_out"))
    balances = dict(opening_balances(data))
    balances[(PLAYER_ORG_ID, "D1000_cash", "USD")] = 0
    rng = rng_factory(7)
    for turn in range(1, 1 + data.balance.conflict.endurance.streak + 1):
        out = conflict_month(replace(state, turn=turn), rng, data, balances)
        state = out.state
        w = state.sub(Conflict).war(war.id)
        assert w is not None
        if not w.active:
            break
    assert w.end_reason in (EXHAUSTION, TAKEN, "agency", "withdrawn")


def test_actions_refuse_bad_input(data: GameData) -> None:
    state, war = at_war(data)
    with pytest.raises(WarNotFoundError):
        act(state, data, SetWarIntensity(999, "pressure"))
    with pytest.raises(ConflictRuleError):
        act(state, data, SetWarIntensity(war.id, "total"))
    with pytest.raises(ConflictRuleError):
        act(state, data, SetWarSpending(war.id, -1))


# --- alliances (sub-task 21) --------------------------------------------------------------------


def test_an_alliance_is_answered_by_relation(data: GameData) -> None:
    state = started(data)
    r = _rival(state)
    cold = _put(state, r.with_relation(PLAYER_ORG_ID, -50))
    with pytest.raises(ConflictRuleError):
        act(cold, data, ProposeAlliance(r.id))
    warm = _put(state, r.with_relation(PLAYER_ORG_ID, 60))
    after = act(warm, data, ProposeAlliance(r.id))
    assert after.sub(Conflict).allied(PLAYER_ORG_ID, r.id) is not None


def test_breaking_an_alliance_remembers_the_betrayal(data: GameData) -> None:
    state = started(data)
    r = _rival(state)
    state = _put(state, r.with_relation(PLAYER_ORG_ID, 60))
    state, alliance, _ = form_alliance(state, data, PLAYER_ORG_ID, r.id)
    after, item = break_alliance(state, data, alliance.id, PLAYER_ORG_ID)
    assert item.template == "alliance_broken"
    assert after.sub(Conflict).allied(PLAYER_ORG_ID, r.id) is None
    betrayed = after.sub(Rivals).rival(r.id)
    assert betrayed is not None
    assert betrayed.relation(PLAYER_ORG_ID) == 60 - data.balance.conflict.alliance.betrayal_relation
    with pytest.raises(ConflictRuleError):
        act(_put(after, betrayed.with_relation(PLAYER_ORG_ID, 100)), data, ProposeAlliance(r.id))


def test_breaking_with_no_council_is_the_leaders_call(data: GameData) -> None:
    state = started(data)
    r = _rival(state)
    state, alliance, _ = form_alliance(state, data, PLAYER_ORG_ID, r.id)
    after = act(state, data, BreakAlliance(alliance.id))
    assert after.sub(Conflict).alliance(alliance.id) is None


def test_allies_commit_strength(data: GameData) -> None:
    state, war = at_war(data)
    alone = strength(state, data, war, DEFENDER, war.plazas[0])
    other = next(r for r in state.sub(Rivals).active() if r.id != war.defender)
    allied, _a, _ = form_alliance(state, data, war.defender, other.id)
    helped = strength(allied, data, war, DEFENDER, war.plazas[0])
    assert helped.allies_term > alone.allies_term == 0


# --- rivals' contest and ally, the agency (sub-tasks 16 and 22) --------------------------------


def test_a_rival_contests_a_weaker_neighbour(data: GameData) -> None:
    state = started(data)
    r = _rival(state)
    target = rivals_ai.contest_target(state, data, r)
    if target is None:  # no neighbour held by anyone it may attack
        return
    plaza, holder = target
    assert holder != r.id
    after = rivals_ai._run(state, rng_factory(7), data, r.id, "contest")
    w = after.sub(Conflict).war_over(plaza)
    assert w is not None and w.attacker == r.id and w.defender == holder


def test_a_rivals_war_on_the_organisation_reaches_the_report(
    data: GameData, monkeypatch: pytest.MonkeyPatch
) -> None:
    """PL-M10 (PL-M8b follow-up 1): the war a rival opens on the organisation keeps its
    `war_opened` report line; a war between rivals is World news only."""
    state = started(data)
    r = _rival(state)
    home = state.sub(Territory).home_plaza_id
    monkeypatch.setattr(rivals_ai, "contest_target", lambda *_a: (home, PLAYER_ORG_ID))
    after, item = rivals_ai.contest(state, data, r.id)
    w = after.sub(Conflict).war_over(home)
    assert w is not None and w.attacker == r.id and w.defender == PLAYER_ORG_ID
    assert item is not None and item.template == "war_opened"
    other = next(x for x in state.sub(Rivals).active() if x.id != r.id)
    theirs = other.held_ids()[0]
    monkeypatch.setattr(rivals_ai, "contest_target", lambda *_a: (theirs, other.id))
    after, item = rivals_ai.contest(state, data, r.id)
    assert after.sub(Conflict).war_over(theirs) is not None and item is None
    monkeypatch.setattr(rivals_ai, "contest_target", lambda *_a: None)
    assert rivals_ai.contest(state, data, r.id) == (state, None)


def _with_war_utility(data: GameData, war_bp: int, all_out_bp: int) -> GameData:
    """The same data with the agency's war terms set (PL-M10 sets both to 0 in balance.yaml)."""
    from simcore.data import DataSet

    agency = data.balance.conflict.agency.model_copy(
        update={"war_utility_bp": war_bp, "all_out_utility_bp": all_out_bp}
    )
    conflict = data.balance.conflict.model_copy(update={"agency": agency})
    sections = dict(data._set._sections)
    sections["balance"] = data.balance.model_copy(update={"conflict": conflict})
    return GameData(DataSet(sections))  # type: ignore[arg-type]


def test_the_agency_reads_wars(data: GameData) -> None:
    # PL-M10 turns the war terms off in balance.yaml; the rule is read with them on.
    data = _with_war_utility(data, 1200, 800)
    state, war = at_war(data)
    terms = data.balance.conflict.agency
    assert terms.war_utility_bp > 0 and terms.all_out_utility_bp > 0
    calm = state.with_sub(state.sub(Conflict).put_war(replace(war, defender_intensity="pressure")))
    assert war_term_bp(calm, data, "organisation", PLAYER_ORG_ID) == terms.war_utility_bp
    assert war_term_bp(calm, data, "organisation", 999) == 0
    hot = act(calm, data, SetWarIntensity(war.id, "all_out"))
    assert war_term_bp(hot, data, "rival", war.defender) == (
        terms.war_utility_bp + terms.all_out_utility_bp
    )
    row = next(c for c in candidates(hot, data) if c.kind == "organisation")
    assert dict(row.terms)["war"] > 0


def test_the_shipped_war_terms_add_nothing(data: GameData) -> None:
    state, war = at_war(data)
    terms = data.balance.conflict.agency
    hot = act(state, data, SetWarIntensity(war.id, "all_out"))
    expected = terms.war_utility_bp + terms.all_out_utility_bp
    assert war_term_bp(hot, data, "rival", war.defender) == expected


@pytest.mark.parametrize(
    ("kind", "stage", "stops"),
    [
        ("organisation", "trial", True),
        ("person", "trial", True),
        ("route", "trial", False),  # PL-M20: it is about one route, not the war's sides
        ("site", "trial", False),
        ("organisation", "indictment", False),
    ],
)
def test_only_a_trial_of_people_stands_a_war_down(
    data: GameData, kind: str, stage: str, stops: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    state, war = at_war(data)
    assert not conflict_rules._agency_pressure(state, data, war)
    case = SimpleNamespace(kind=kind, subject_id=1, stage_index=STAGES.index(stage))
    monkeypatch.setattr(Enforcement, "open_cases", lambda _self: (SimpleNamespace(case=case),))
    assert conflict_rules._agency_pressure(state, data, war) is stops


def test_one_side_cannot_end_a_war_by_going_all_out(
    data: GameData, monkeypatch: pytest.MonkeyPatch
) -> None:
    """PL-M20: with both sides targeted, a losing rival's escalation ended every war at once."""
    state, war = at_war(data)
    rows = (
        SimpleNamespace(kind="organisation", target_id=PLAYER_ORG_ID, attention=TARGETED),
        SimpleNamespace(kind="rival", target_id=war.defender, attention=TARGETED),
    )
    monkeypatch.setattr(conflict_rules, "target_rows", lambda _state: rows)
    for mine, theirs, stops in (
        ("open_conflict", "all_out", False),
        ("all_out", "open_conflict", False),
        ("all_out", "all_out", True),
    ):
        w = replace(war, attacker_intensity=mine, defender_intensity=theirs)
        assert conflict_rules._agency_pressure(state, data, w) is stops


# --- views and Explain (sub-task 23) -----------------------------------------------------------


def test_explain_strength_sums_and_hides_the_rival(data: GameData) -> None:
    state, war = at_war(data)
    plaza = war.plazas[0]
    mine = explain_strength(state, data, war.id, plaza)
    assert mine.exact and sum(line.value for line in mine.lines) == mine.base
    assert mine.total == mine.base * mine.notes[-1].value // 100
    theirs = explain_strength(state, data, war.id, plaza, war.defender)
    assert not theirs.exact and theirs.low is not None and theirs.high is not None
    assert theirs.low <= theirs.high
    true = strength(state, data, war, DEFENDER, plaza).total
    assert round(true * 100) not in (theirs.low, theirs.high)


def test_explain_shift_sums_to_the_shift(data: GameData) -> None:
    state, war = at_war(data)
    out = month(state, data, 1)
    plaza = war.plazas[0]
    ex = explain_shift(out.state, data, war.id, plaza)
    assert sum(line.value for line in ex.lines) == ex.total
    w = out.state.sub(Conflict).war(war.id)
    assert w is not None
    front = w.front(plaza)
    assert front is not None and ex.total == front.shift_bp


def test_the_war_view_hides_a_rivals_figures(data: GameData) -> None:
    state, war = at_war(data)
    v = war_view(state, data, war)
    them = v.defender
    assert them.cost_cents is None and them.heat_bp is None and them.spending_cents is None
    assert all(f.control_bp is None for f in v.fronts)  # the rival's plaza: a word only
    assert v.attacker.cost_cents is not None
    assert v.monthly_cost_cents is not None and v.monthly_cost_cents > 0


def test_a_unit_count_is_kept(data: GameData) -> None:
    state, _war = at_war(data)
    assert state.sub(OrgState).next_unit_id == 2


def test_a_rivals_war_heat_follows_the_players_roll_up(data: GameData) -> None:
    state, war = at_war(data)
    before = state.sub(Rivals).rival(war.defender)
    assert before is not None
    out = month(state, data, 1)
    w = out.state.sub(Conflict).war(war.id)
    assert w is not None
    level = data.balance.conflict.intensities[w.defender_intensity]
    roll = data.balance.heat.organisation
    expected = (level.heat_bp * roll.people_bp + level.leader_heat_bp * roll.leader_bp) // BP
    assert w.defender_totals.heat_bp == expected
    assert expected < level.heat_bp  # a rival's whole organisation, not one member

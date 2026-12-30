"""PL-M15 sub-tasks 3 to 7: sit-downs' data, opening, zone, rounds, patience, ends, effects,
costs, waits and expiry (ADR PL-0023)."""

from __future__ import annotations

from dataclasses import replace

import pytest
from pydantic import ValidationError
from simcore.state import CoreState, state_digest

from plaza.sim.agency_state import Enforcement
from plaza.sim.conflict import TRUCE_KEY, may_attack, open_war, truce_chance_bp
from plaza.sim.conflict_actions import ProposeTruce
from plaza.sim.conflict_state import Conflict, PendingTruce
from plaza.sim.council import predict
from plaza.sim.council_actions import Lobby
from plaza.sim.council_state import Council
from plaza.sim.data_models import GameData
from plaza.sim.errors import (
    ConflictRuleError,
    CouncilRuleError,
    LeaderRuleError,
    SitdownRuleError,
)
from plaza.sim.heat_state import Heat
from plaza.sim.imports import lane_terms, next_offers
from plaza.sim.imports_state import Imports
from plaza.sim.leader.state import Leader
from plaza.sim.logistics import route_terms
from plaza.sim.logistics_state import Logistics
from plaza.sim.sitdowns.actions import CloseSitdown, OpenSitdown, SitdownRound
from plaza.sim.sitdowns.config import SitdownsBalance
from plaza.sim.sitdowns.effects import cut, supplier_term
from plaza.sim.sitdowns.engine import sitdowns_month
from plaza.sim.sitdowns.state import Sitdowns
from plaza.sim.sitdowns.table import chances, counterpart, counterparts, refusal
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.streams import rng_factory
from plaza.sim.structure import player_person
from plaza.sim.supply import unit_cost_cents
from plaza.sim.supply_state import Supply
from tests.sitdown_support import (
    ANY,
    NONE,
    act,
    current,
    first_producer,
    first_supplier,
    leave,
    relation,
    rig,
    sit,
    talk,
    with_toll,
)
from tests.support import started
from tests.unit.test_conflict import at_war
from tests.unit.test_council import MEETING_TURN, council_game, to_turn


def last(state: CoreState) -> tuple[str, int, int]:
    r = state.sub(Sitdowns).results[-1]
    return r.end, r.step, r.value


# --- data ---------------------------------------------------------------------------------------


def test_the_section_loads_and_the_usual_truce_is_on_its_table(data: GameData) -> None:
    bal = data.balance.sitdowns
    usual = bal.truce.values.index(data.balance.conflict.truce.months)
    assert bal.truce.chance_bp[usual] == 10_000  # at PL-M7b's own chance
    assert len({len(bal.table(a).values) for a in ("truce", "supplier", "toll", "council")}) == 1


@pytest.mark.parametrize(
    ("path", "value"),
    [
        (("supplier", "chance_bp"), [1500, 3500, 6000, 8000]),  # a larger step likelier
        (("toll", "values"), [1500, 3000]),  # one chance a step
        (("speaker",), {"negotiation": 0.5}),  # weights sum to 1
        (("walkout_wait_months",), 1),
        (("patience",), [0, 3]),
        (("supplier", "months"), 0),
    ],
)
def test_bad_data_is_refused(data: GameData, path: tuple[str, ...], value: object) -> None:
    raw = data.balance.sitdowns.model_dump()
    raw["patience"] = [raw["patience"]["lo"], raw["patience"]["hi"]]
    at = raw
    for key in path[:-1]:
        at = at[key]
    at[path[-1]] = value
    with pytest.raises(ValidationError):
        SitdownsBalance.model_validate(raw)


# --- opening --------------------------------------------------------------------------------------


def test_opening_is_seeded_and_the_same_counterpart_answers_twice(data: GameData) -> None:
    state = started(data)
    sid = first_supplier(state)
    a, b = sit(state, data, "supplier", sid), sit(state, data, "supplier", sid)
    assert current(a) == current(b)
    other = act(state, data, OpenSitdown("supplier", sid), seed=8)[0]
    assert current(other).talk.hidden != current(a).talk.hidden
    s = current(a)
    assert 2 <= len(s.talk.prompts) <= 4 and 2 <= s.patience <= 4 and 0 <= s.bar_bp < 10_000


def test_only_one_sit_down_at_a_time_and_only_with_someone(data: GameData) -> None:
    state = started(data)
    sid = first_supplier(state)
    for bad in (
        OpenSitdown("supplier", 999),
        OpenSitdown("truce", 999),
        OpenSitdown("toll", 999),
        OpenSitdown("council", 1, 2),
        OpenSitdown("nobody", 1),
    ):
        with pytest.raises(SitdownRuleError):
            act(state, data, bad)
    open_ = sit(state, data, "supplier", sid)
    with pytest.raises(SitdownRuleError, match="finish"):
        sit(open_, data, "producer", first_producer(state))
    with pytest.raises(SitdownRuleError, match="not in a sit-down"):
        leave(state, data)


def test_every_listed_counterpart_can_be_opened(data: GameData) -> None:
    state, _rid = with_toll(started(data), data)
    listed = counterparts(state, data)
    assert {c.about for c in listed} == {"supplier", "producer", "toll"}
    for c in listed:
        assert refusal(state, data, c) is None
        sit(state, data, c.about, c.subject_id, c.member_id)


# --- rounds, zone and patience --------------------------------------------------------------------


def test_an_agreed_step_stands_and_may_be_improved_on(data: GameData) -> None:
    state = started(data)
    sid = first_supplier(state)
    state = rig(sit(state, data, "supplier", sid), bar_bp=ANY, patience=4)
    state = talk(state, data, ask=1)
    s = current(state)
    assert (s.agreed, s.rounds[0].answer) == (1, "agreed")
    with pytest.raises(SitdownRuleError):
        talk(state, data, ask=1)  # only above what stands
    done = leave(state, data)
    assert last(done) == ("agreed", 1, 600)
    pushed = rig(state, chances_bp=(9000, 9000, 0, 0), bar_bp=5000)
    pushed = talk(pushed, data, ask=2)
    if pushed.sub(Sitdowns).current is not None:
        assert current(pushed).agreed == 1 and current(pushed).rounds[-1].answer == "short"


def test_refusals_cost_patience_and_a_walk_out_loses_the_standing_step(data: GameData) -> None:
    state = started(data)
    sid = first_supplier(state)
    opened = sit(state, data, "supplier", sid)
    far = rig(opened, bar_bp=5000, chances_bp=(9000, 0, 0, 0), patience=3)
    far = talk(far, data, ask=0)
    far = talk(far, data, ask=3)
    if far.sub(Sitdowns).current is not None:
        assert (current(far).rounds[-1].answer, current(far).patience) == ("far", 1)
    gone = rig(opened, bar_bp=5000, chances_bp=(9000, 0, 0, 0), patience=2)
    gone = talk(gone, data, ask=0)
    assert current(gone).agreed == 0
    gone = talk(gone, data, ask=3)
    assert last(gone) == ("walked", -1, 0)
    assert gone.sub(Sitdowns).terms == ()
    bal = data.balance.sitdowns
    assert gone.sub(Sitdowns).wait("supplier", sid) == state.turn + bal.walkout_wait_months


def test_press_costs_patience_before_the_answer(data: GameData) -> None:
    state = started(data)
    state = rig(sit(state, data, "supplier", first_supplier(state)), bar_bp=ANY, patience=1)
    state = talk(state, data, "press", ask=0)
    assert last(state)[0] == "walked"


def test_the_last_round_ends_the_sit_down(data: GameData) -> None:
    state = started(data)
    state = rig(sit(state, data, "supplier", first_supplier(state)), bar_bp=ANY, patience=4)
    rounds = len(current(state).talk.prompts)
    for n in range(rounds):
        state = talk(state, data, "neutral", ask=n if n < rounds else None)
    assert state.sub(Sitdowns).current is None
    assert last(state)[:2] == ("agreed", rounds - 1)
    assert state.sub(Sitdowns).results[-1].rounds == rounds


def test_a_move_the_rules_do_not_allow_changes_nothing(data: GameData) -> None:
    state = started(data)  # nothing ordered yet: no clean record with the supplier
    state = sit(state, data, "supplier", first_supplier(state))
    before = state_digest(state)
    for bad in (
        SitdownRound(("common_ground",)),
        SitdownRound(("reason",)),
        SitdownRound(("reason",), 99),
        SitdownRound(("shout",)),
        SitdownRound(("respect", "respect")),
        SitdownRound(("respect", "reassure", "press")),
        SitdownRound((), None, 4),
        SitdownRound((), None, -2),
    ):
        with pytest.raises(SitdownRuleError):
            act(state, data, bad)
    assert state_digest(state) == before
    state = rig(state, patience=4)
    state = talk(state, data, "reason", fact=0)
    with pytest.raises(SitdownRuleError, match="already been named"):
        talk(state, data, "reason", fact=0)


# --- a truce --------------------------------------------------------------------------------------


def test_a_truce_agreed_ends_the_war_for_its_months(data: GameData) -> None:
    state, war = at_war(data)
    rid = war.other(PLAYER_ORG_ID)
    state = rig(sit(state, data, "truce", rid), bar_bp=ANY, chances_bp=(9000,) * 4)
    state = talk(state, data, ask=2)
    state, log = act(state, data, CloseSitdown())
    assert last(state) == ("agreed", 2, 18)
    conflict = state.sub(Conflict)
    assert conflict.at_war(PLAYER_ORG_ID, rid) is None
    assert [t.until_turn for t in conflict.truces] == [state.turn + 18]
    assert may_attack(state, PLAYER_ORG_ID, rid) == "truce"
    assert [i.template for i in log] == ["war_ended", "sitdown_agreed"]


def test_a_truce_closed_with_nothing_or_walked_out_of_leaves_the_war(data: GameData) -> None:
    state, war = at_war(data)
    rid = war.other(PLAYER_ORG_ID)
    opened = sit(state, data, "truce", rid)
    closed = leave(opened, data)
    assert last(closed) == ("closed", -1, 0)
    assert closed.sub(Conflict).at_war(PLAYER_ORG_ID, rid) is not None
    assert relation(closed, rid) == relation(state, rid)
    walked = talk(rig(opened, bar_bp=NONE, chances_bp=(0,) * 4, patience=1), data, ask=3)
    assert last(walked)[0] == "walked"
    assert relation(walked, rid) == relation(state, rid) - 5
    assert walked.sub(Conflict).at_war(PLAYER_ORG_ID, rid) is not None


def test_neutral_talk_accepts_the_usual_truce_at_pl_m7bs_chance(data: GameData) -> None:
    """Criterion 4: over many seeds, a year's truce asked for at once is accepted as often as
    `truce_chance_bp` says, as `propose_truce` is."""
    state, war = at_war(data)
    rid = war.other(PLAYER_ORG_ID)
    chance = truce_chance_bp(state, data, war, rid)
    assert 1000 < chance < 9000
    n = 1500
    said_yes = 0
    for seed in range(n):
        s = act(state, data, OpenSitdown("truce", rid), seed=seed)[0]
        s = act(s, data, SitdownRound((), None, 1), seed=seed)[0]
        now = s.sub(Sitdowns).current
        said_yes += now is not None and now.agreed == 1
    assert abs(said_yes / n - chance / 10_000) < 0.04  # three standard errors at the worst chance


def test_a_rival_that_offered_a_truce_accepts_the_usual_one(data: GameData) -> None:
    state, war = at_war(data)
    rid = war.other(PLAYER_ORG_ID)
    conflict = state.sub(Conflict)
    offered = state.with_sub(replace(conflict, offers=(PendingTruce(war.id, state.turn),)))
    c = counterpart(offered, data, "truce", rid)
    assert c is not None
    assert chances(offered, data, c)[:2] == (10_000, 10_000)
    gone = rig(sit(offered, data, "truce", rid), chances_bp=(0,) * 4, bar_bp=NONE, patience=1)
    assert talk(gone, data, ask=3).sub(Conflict).offers == ()  # leaving withdraws it


def test_a_truce_is_proposed_by_word_once_a_month(data: GameData) -> None:
    state, war = at_war(data)
    calm = data.balance.conflict.truce
    assert calm.months == 12 and TRUCE_KEY == 1
    for seed in range(40):  # a seed on which the rival refuses
        out = act(state, data, ProposeTruce(war.id), seed=seed)[0]
        if out.sub(Conflict).at_war(PLAYER_ORG_ID, war.other(PLAYER_ORG_ID)) is not None:
            break
    with pytest.raises(ConflictRuleError, match="this month"):
        act(out, data, ProposeTruce(war.id))
    act(replace(out, turn=out.turn + 1), data, ProposeTruce(war.id))


# --- prices ---------------------------------------------------------------------------------------


def test_a_suppliers_cut_runs_for_its_months_and_draws_nothing(data: GameData) -> None:
    state = started(data)
    sid = first_supplier(state)
    plain = state.sub(Supply).supplier(sid)
    assert plain is not None
    state = leave(talk(rig(sit(state, data, "supplier", sid), bar_bp=ANY), data, ask=3), data)
    assert last(state) == ("agreed", 3, 1200)
    family = data.process_families.families[0].key
    term = supplier_term(state, sid)
    assert term is not None and (term.from_turn, term.until_turn) == (0, 11)
    full = unit_cost_cents(data, plain, family)
    assert unit_cost_cents(data, plain, family, agreed=term) == cut(full, term) == full * 88 // 100
    assert supplier_term(replace(state, turn=11), sid) is not None
    assert supplier_term(replace(state, turn=12), sid) is None
    after, log = sitdowns_month(replace(state, turn=12), data)
    assert after.sub(Sitdowns).terms == () and after.sub(Sitdowns).waits == ()
    assert [i.template for i in log] == ["sitdown_term_ended"]


def test_a_producers_cut_is_on_its_offers_from_the_next_month(data: GameData) -> None:
    state = started(data)
    rng = rng_factory(7)
    before = {o.producer_id: o for o in next_offers(state, rng, data)}
    pid = next(iter(before))
    state = leave(talk(rig(sit(state, data, "producer", pid), bar_bp=ANY), data, ask=1), data)
    assert last(state) == ("agreed", 1, 800)
    after = {o.producer_id: o for o in next_offers(state, rng, data)}
    assert after[pid].price_cents == before[pid].price_cents * 92 // 100
    assert replace(after[pid], price_cents=0) == replace(before[pid], price_cents=0)
    assert {k: v for k, v in after.items() if k != pid} == {
        k: v for k, v in before.items() if k != pid
    }
    late = {o.producer_id: o for o in next_offers(replace(state, turn=12), rng, data)}
    plain = {o.producer_id: o for o in next_offers(replace(started(data), turn=12), rng, data)}
    assert late == plain  # the year is over


def test_a_producer_that_is_owed_does_not_sit_down(data: GameData) -> None:
    state = started(data)
    pid = first_producer(state)
    imp = state.sub(Imports)
    p = imp.producer(pid)
    assert p is not None
    late = replace(p, late_run=data.balance.imports.payment.refuse_late_months, months_late=3)
    with pytest.raises(SitdownRuleError, match="until it is paid"):
        sit(state.with_sub(imp.put_producer(late)), data, "producer", pid)


# --- tolls ----------------------------------------------------------------------------------------


def _toll_of(state: CoreState, data: GameData, rid: int) -> list[int]:
    return [
        f
        for r in state.sub(Logistics).routes
        for _k, who, f in route_terms(state, data, r.route_id).rival_tolls
        if who == rid
    ]


def test_a_toll_cut_lowers_that_rivals_toll_on_routes_and_lanes(data: GameData) -> None:
    state, rid = with_toll(started(data), data)
    before = _toll_of(state, data, rid)
    agreed = leave(talk(rig(sit(state, data, "toll", rid), bar_bp=ANY), data, ask=1), data)
    assert last(agreed) == ("agreed", 1, 3000)
    assert _toll_of(agreed, data, rid) == [f * 70 // 100 for f in before]
    for lane in data.catalogue.import_lanes:
        for key in lane.plazas:
            was, now = lane_terms(state, data, lane, key), lane_terms(agreed, data, lane, key)
            assert (now.toll_bp < was.toll_bp) == (was.toll_rival_id == rid)


def test_a_war_ends_the_agreed_toll_at_once(data: GameData) -> None:
    state, rid = with_toll(started(data), data)
    before = _toll_of(state, data, rid)
    agreed = leave(talk(rig(sit(state, data, "toll", rid), bar_bp=ANY), data, ask=1), data)
    fighting, _war, _ = open_war(agreed, data, PLAYER_ORG_ID, rid, 1)
    assert fighting.sub(Sitdowns).terms == ()
    assert _toll_of(fighting, data, rid) == before
    with pytest.raises(SitdownRuleError):
        sit(fighting, data, "toll", rid)


# --- the council ----------------------------------------------------------------------------------


def test_a_members_support_moves_that_vote_alone(data: GameData) -> None:
    game, (a, b) = council_game(data)
    to_turn(game, MEETING_TURN)
    state = game.state
    motions = [m.id for m in state.sub(Council).open_motions()]
    first = {m: predict(state, data, m) for m in motions}
    opened = sit(state, data, "council", motions[0], a)
    assert opened.sub(Council).sitdowns_used == 1
    agreed = leave(talk(rig(opened, bar_bp=ANY), data, ask=3), data)
    support = data.balance.sitdowns.table("council").values
    assert last(agreed) == ("agreed", 3, support[3])
    after = predict(agreed, data, motions[0])
    lobby = {t.person_id: t.lobby for t in after.terms}
    assert lobby == {a: support[3] / 100, b: 0.0}
    assert after.pass_bp > first[motions[0]].pass_bp
    assert predict(agreed, data, motions[1]) == first[motions[1]]
    with pytest.raises(CouncilRuleError, match="already sat down"):
        act(agreed, data, Lobby(motions[0], a, "sitdown"))
    with pytest.raises(SitdownRuleError):  # a member waits, whatever the motion
        sit(agreed, data, "council", motions[1], a)
    game.state = agreed
    game.advance()
    assert not game.state.sub(Council).open_motions()
    after_month, _ = sitdowns_month(game.state, data)
    assert after_month.sub(Sitdowns).terms == ()


def test_the_council_shares_pl_m6s_limit_and_word(data: GameData) -> None:
    game, (a, b) = council_game(data)
    to_turn(game, MEETING_TURN)
    motion = game.state.sub(Council).open_motions()[0].id
    sent = act(game.state, data, Lobby(motion, a, "sitdown"))[0]
    with pytest.raises(SitdownRuleError, match="already sat down"):
        sit(sent, data, "council", motion, a)
    full = sent.with_sub(replace(sent.sub(Council), sitdowns_used=3))
    with pytest.raises(SitdownRuleError, match="no sit-downs left"):
        sit(full, data, "council", motion, b)


# --- costs, custody and the month -----------------------------------------------------------------


def test_a_sit_down_takes_energy_and_is_refused_without_it(data: GameData) -> None:
    state = started(data)
    sid = first_supplier(state)
    opened = sit(state, data, "supplier", sid)
    me = player_person(state)
    life = opened.sub(Leader).life(me)
    assert life is not None
    assert life.energy_left == data.balance.leader.energy.per_month - data.balance.sitdowns.energy
    tired = leave(opened, data)
    tired = tired.with_sub(tired.sub(Leader).put_life(replace(life, energy_left=9)))
    before = state_digest(tired)
    with pytest.raises(LeaderRuleError):
        sit(tired, data, "producer", first_producer(tired))
    assert state_digest(tired) == before


def test_the_wait_is_over_when_it_says(data: GameData) -> None:
    state = started(data)
    sid = first_supplier(state)
    state = leave(sit(state, data, "supplier", sid), data)
    with pytest.raises(SitdownRuleError, match="yet"):
        sit(state, data, "supplier", sid)
    until = data.balance.sitdowns.wait_months
    with pytest.raises(SitdownRuleError, match="yet"):
        sit(replace(state, turn=until - 1), data, "supplier", sid)
    sit(replace(state, turn=until), data, "supplier", sid)


def test_in_custody_only_the_council_sits_down_at_the_reduced_share(data: GameData) -> None:
    game, (a, _b) = council_game(data)
    to_turn(game, MEETING_TURN)
    motion = game.state.sub(Council).open_motions()[0].id
    free = leave(
        talk(rig(sit(game.state, data, "council", motion, a), bar_bp=ANY), data, ask=1), data
    )
    held = free.with_sub(replace(free.sub(Enforcement), custody_case=1))
    with pytest.raises(SitdownRuleError, match="custody"):
        sit(held, data, "supplier", first_supplier(held))
    share = data.balance.agency.custody.influence_bp / 10_000
    lobby = {t.person_id: t.lobby for t in predict(held, data, motion).terms}
    assert lobby[a] == pytest.approx(data.balance.sitdowns.table("council").values[1] / 100 * share)


def test_one_left_open_ends_on_what_stands_when_the_month_is_played(data: GameData) -> None:
    from plaza.balance.game import Game

    game = Game(data, 7)
    sid = first_supplier(game.state)
    state = talk(rig(sit(game.state, data, "supplier", sid), bar_bp=ANY, patience=4), data, ask=0)
    assert state.sub(Sitdowns).current is not None
    game.state = state
    game.advance()
    assert last(game.state) == ("agreed", 0, 300)
    assert game.state.sub(Sitdowns).current is None
    assert "sitdown_agreed" in {i.template for i in game.log}
    leader = game.state.sub(Heat).record("person", player_person(game.state))
    assert leader is not None
    assert any(p.source == "sitdowns" and p.added_bp == 150 for p in leader.parts)


# --- draws ----------------------------------------------------------------------------------------


def test_a_sit_down_moves_no_other_systems_draws_that_month(data: GameData) -> None:
    """Criterion 7: row 61 is its own stream, so a sit-down closed with nothing changes only
    what it costs (energy, the leader's heat and what reads it), and the month's other results
    are the same draws."""
    from simcore.state import sub_digests

    from plaza.balance.game import Game

    plain, sat = Game(data, 7), Game(data, 7)
    sat.state = leave(sit(sat.state, data, "supplier", first_supplier(sat.state)), data)
    plain.advance()
    sat.advance()
    a, b = sub_digests(plain.state), sub_digests(sat.state)
    moved = {k for k in a if a[k] != b[k]}
    assert "sitdowns" in moved
    # the leader's energy and stress, heat, and the text the month queues
    assert moved <= {"sitdowns", "heat", "leader", "members", "event_notes"}
    assert plain.balances == sat.balances


def test_the_same_seed_and_moves_give_the_same_sit_down(data: GameData) -> None:
    state, war = at_war(data)
    rid = war.other(PLAYER_ORG_ID)
    for seed in range(5):
        ends = []
        for _ in range(2):
            s = act(state, data, OpenSitdown("truce", rid), seed=seed)[0]
            s = act(s, data, SitdownRound(("respect", "reason"), 0, 2), seed=seed)[0]
            ends.append(state_digest(s))
        assert ends[0] == ends[1]

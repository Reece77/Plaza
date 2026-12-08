"""Recruitment, pay, morale and desertion (PL-M1b sub-tasks 4-12) on simcore.hiring."""

from __future__ import annotations

import pytest
from simcore.kernel.errors import (
    InterviewRequiredError,
    InvalidActionError,
    SimError,
    UnknownPersonError,
)
from simcore.kernel.fastcopy import replace
from simcore.people.reveal import revealed_range
from simcore.state import state_digest

from plaza.sim.actions import (
    ChangeRole,
    Check,
    CloseSearch,
    MakeOffer,
    Meet,
    OpenSearch,
    Promote,
    SetPayPolicy,
    WithdrawOffer,
)
from plaza.sim.books import DIRTY, DIRTY_CASH
from plaza.sim.data_models import INFORMANT_RISK, GameData
from plaza.sim.interfaces import PAYROLL_KPI
from plaza.sim.members import LEADER_ID, Members
from plaza.sim.recruitment import (
    DESERTED,
    PAYROLL,
    REGION_DIM,
    Holder,
    PlazaRecruiting,
    Recruitment,
    fairness_term,
    holder_of,
    leadership_term,
    lose_member,
    market_rate_cents,
    monthly_payroll_cents,
    policy_pay,
)
from plaza.sim.state import PLAYER_ORG_ID
from tests.support import Game

CELL_LEADER, PRODUCER, COURIER, LOOKOUT = 2, 3, 5, 9


def _members(game: Game) -> Members:
    return game.state.sub(Members)


def _rec(game: Game) -> Recruitment:
    return game.state.sub(Recruitment)


def _salary(game: Game, person_id: int) -> int:
    e = next(e for e in _members(game).employments if e.person_id == person_id)
    return e.salary_cents


def _open(game: Game, sponsor: int = CELL_LEADER, region: str = "producing_region") -> int:
    game.act(OpenSearch(sponsor_id=sponsor, region=region, role="courier", channel="vouched"))
    return max(s.id for s in _rec(game).searches)


def _recruits(game: Game, search_id: int) -> list[int]:
    return [c.person_id for c in _rec(game).candidates if c.search_id == search_id]


# --- pay -------------------------------------------------------------------------------------


def test_the_market_rate_is_rank_x_role_x_region(data: GameData) -> None:
    game = Game(data)
    courier = _members(game).person(COURIER)
    assert courier is not None and courier.level == "member" and courier.city == "producing_region"
    assert market_rate_cents(data.balance, courier) == 54_000  # 45,000 x 120% x 100%
    in_market = replace(courier, city="consumer_market")
    assert market_rate_cents(data.balance, in_market) == 135_000  # x 250%
    leader = _members(game).person(LEADER_ID)
    assert leader is not None and market_rate_cents(data.balance, leader) == 0


def test_the_crew_starts_paid_at_match_and_the_leader_unpaid(data: GameData) -> None:
    game = Game(data)
    members = _members(game)
    for person in members.people:
        pay = _salary(game, person.id)
        if person.founding_member:
            assert pay == 0
        else:
            assert pay == policy_pay(data.balance, _rec(game).pay_policy, person) > 0
    states = {ps.person_id: ps for ps in _rec(game).person_states}
    assert LEADER_ID not in states
    assert {ps.morale for ps in states.values()} == {data.balance.morale.start}
    assert all(ps.energy is None for ps in states.values())


def test_payroll_is_one_dirty_book_entry_per_region_matching_the_kpi(data: GameData) -> None:
    game = Game(data)
    result = game.advance()
    pay = [  # the player's (PL-M7a: rivals post their own payroll under their own ids)
        e
        for e in result.ledger_entries
        if e.entity_id == PLAYER_ORG_ID and any(ln.account == PAYROLL for ln in e.lines)
    ]
    assert len(pay) == 1
    entry = pay[0]
    assert entry.book == DIRTY and sum(ln.amount for ln in entry.lines) == 0
    debit = sum(ln.amount for ln in entry.lines if ln.account == PAYROLL)
    assert debit == -sum(ln.amount for ln in entry.lines if ln.account == DIRTY_CASH)
    assert all(ln.dims == ((REGION_DIM, "producing_region"),) for ln in entry.lines)
    assert result.snapshot is not None
    assert result.snapshot.entities[0].get(PAYROLL_KPI) == debit
    assert debit == monthly_payroll_cents(game.state, PLAYER_ORG_ID)


# --- recruitment -----------------------------------------------------------------------------


def test_a_search_brings_recruits_from_its_region(data: GameData) -> None:
    game = Game(data)
    sid = _open(game, region="transit_corridor")
    assert _recruits(game, sid) == []
    game.advance()
    recruits = _recruits(game, sid)
    lo, hi = data.balance.channels["vouched"].size.lo, data.balance.channels["vouched"].size.hi
    assert lo <= len(recruits) <= hi
    members = _members(game)
    for pid in recruits:
        person = members.person(pid)
        assert person is not None
        assert person.city == "transit_corridor" and person.role == "courier"
        assert person.level in ("associate", "member")
        assert members.reveal(PLAYER_ORG_ID, pid) is not None
        candidate = next(c for c in _rec(game).candidates if c.person_id == pid)
        assert candidate.ask_cents % 12_000 == 0  # whole $10 a month


def _width(game: Game, data: GameData, pid: int) -> float:
    """The sum of every attribute's half-width (skills, personality and potential), after
    checking each displayed skill range holds the true value."""
    members = _members(game)
    person, reveal = members.person(pid), members.reveal(PLAYER_ORG_ID, pid)
    assert person is not None and reveal is not None
    for key in data.people.skill_keys:
        lo, hi = revealed_range(person, reveal, key)
        assert lo <= person.skills[key] <= hi
    return sum(rec.hw for _, rec in reveal.attributes)


def test_a_better_sponsor_narrows_the_recruits_ranges(data: GameData) -> None:
    """Same seed and sponsor; only the sponsor's judgement of talent differs."""
    widths = []
    for judgement in (1.0, 20.0):
        game = Game(data, seed=11)
        members = _members(game)
        sponsor = members.person(CELL_LEADER)
        assert sponsor is not None
        sharp = replace(sponsor, skills=sponsor.skills.updated({"judgment_of_talent": judgement}))
        game.state = game.state.with_sub(
            replace(
                members, people=tuple(sharp if p.id == CELL_LEADER else p for p in members.people)
            )
        )
        sid = _open(game)
        game.advance()
        recruits = _recruits(game, sid)
        assert recruits
        widths.append(sum(_width(game, data, pid) for pid in recruits))
    assert widths[1] < widths[0]


def test_the_recruiter_channel_needs_a_recruiter(data: GameData) -> None:
    game = Game(data)
    with pytest.raises(InvalidActionError):
        game.act(OpenSearch(CELL_LEADER, "producing_region", "courier", "recruiter"))


@pytest.mark.parametrize(
    "action",
    [
        OpenSearch(CELL_LEADER, "atlantis", "courier", "vouched"),
        OpenSearch(CELL_LEADER, "producing_region", "lieutenant", "vouched"),
        OpenSearch(CELL_LEADER, "producing_region", "leader", "vouched"),
        OpenSearch(CELL_LEADER, "producing_region", "courier", "rumour"),
        OpenSearch(99, "producing_region", "courier", "vouched"),
    ],
)
def test_bad_searches_are_refused(data: GameData, action: OpenSearch) -> None:
    game = Game(data)
    with pytest.raises(SimError):
        game.act(action)


def _hire(game: Game, sid: int, factor: int = 2) -> int:
    game.advance()
    pid = _recruits(game, sid)[0]
    candidate = next(c for c in _rec(game).candidates if c.person_id == pid)
    game.act(Meet(pid))
    game.act(MakeOffer(pid, candidate.ask_cents // 12 * factor))
    game.advance()
    return pid


def test_an_offer_needs_a_meeting(data: GameData) -> None:
    game = Game(data)
    sid = _open(game)
    game.advance()
    pid = _recruits(game, sid)[0]
    with pytest.raises(InterviewRequiredError):
        game.act(MakeOffer(pid, 100_000))
    game.act(Check(pid))
    with pytest.raises(InterviewRequiredError):
        game.act(MakeOffer(pid, 100_000))


def test_a_generous_offer_is_accepted_and_the_recruit_joins(data: GameData) -> None:
    game = Game(data)
    sid = _open(game)
    pid = _hire(game, sid)
    rec = _rec(game)
    offer = next(o for o in rec.offers if o.candidate_id == pid)
    assert offer.status == "accepted" and offer.actor_id == CELL_LEADER
    assert PLAYER_ORG_ID in {e.entity_id for e in _members(game).employments if e.person_id == pid}
    assert _salary(game, pid) == offer.salary_cents
    assert holder_of(game.state).sponsor_of(pid) == CELL_LEADER
    state = next(ps for ps in rec.person_states if ps.person_id == pid)
    assert state.morale is not None


def test_a_lowball_offer_is_declined(data: GameData) -> None:
    game = Game(data)
    sid = _open(game)
    game.advance()
    pid = _recruits(game, sid)[0]
    candidate = next(c for c in _rec(game).candidates if c.person_id == pid)
    game.act(Meet(pid))
    game.act(MakeOffer(pid, candidate.ask_cents // 12 // 2))
    game.advance()
    offer = next(o for o in _rec(game).offers if o.candidate_id == pid)
    assert offer.status == "declined"
    assert pid not in _members(game).active_ids(PLAYER_ORG_ID)


def test_withdraw_and_close(data: GameData) -> None:
    game = Game(data)
    sid = _open(game)
    game.advance()
    pid = _recruits(game, sid)[0]
    game.act(Meet(pid))
    game.act(MakeOffer(pid, 100_000))
    oid = max(o.id for o in _rec(game).offers)
    game.act(WithdrawOffer(oid))
    assert next(o for o in _rec(game).offers if o.id == oid).status == "withdrawn"
    game.act(CloseSearch(sid))
    game.advance()
    assert len(_recruits(game, sid)) == len(
        {c.person_id for c in _rec(game).candidates if c.search_id == sid}
    )
    assert next(s for s in _rec(game).searches if s.id == sid).status == "closed"


def test_recruits_leave_the_pool_after_the_shelf_months(data: GameData) -> None:
    game = Game(data)
    sid = _open(game)
    game.advance()
    first = _recruits(game, sid)
    game.act(CloseSearch(sid))
    game.advance(data.balance.hiring.candidate_shelf_turns)
    statuses = {c.status for c in _rec(game).candidates if c.person_id in first}
    assert statuses == {"expired"}


def test_never_hired_recruits_retire_after_the_balance_months(data: GameData) -> None:
    """sim-core 0.5's `retire_unhired` (PL-M4 sub-task 1): a recruit who left the pool
    unhired leaves the state `hiring.retire_after_months` months later; one who was offered a
    place (hired here) stays, and so does the person with the highest id (SC-0002)."""
    game = Game(data)
    sid = _open(game)
    hired = _hire(game, sid)
    game.act(CloseSearch(sid))
    pool = [pid for pid in _recruits(game, sid) if pid != hired]
    assert pool, "the batch brought more than the one recruit hired"
    game.advance(data.balance.hiring.candidate_shelf_turns)
    expired = [c for c in _rec(game).candidates if c.person_id in pool]
    assert {c.status for c in expired} == {"expired"}
    left = max(c.resolved_turn or 0 for c in expired)
    # month `left + after_months` retires them; the state then reads the month after
    game.advance(left + data.balance.hiring.retire_after_months + 1 - game.state.turn)
    people = {p.id for p in _members(game).people}
    top = max(people)
    assert hired in people
    assert all(pid not in people or pid == top for pid in pool)
    assert not [c for c in _rec(game).candidates if c.person_id in pool and c.person_id != top]


# --- morale, desertion and informant risk ----------------------------------------------------


def _desertions(game: Game) -> int:
    return sum(1 for e in _members(game).employments if e.end_reason == DESERTED)


def _risk(game: Game) -> float:
    return sum(p.hidden[INFORMANT_RISK] for p in _members(game).people if not p.founding_member)


def test_lag_raises_desertion_and_informant_risk_against_match(data: GameData) -> None:
    deserted = {"match": 0, "lag": 0}
    for seed in range(1, 6):
        for mode in ("match", "lag"):
            game = Game(data, seed=seed)
            before = _risk(game)
            if mode == "lag":
                game.act(SetPayPolicy("lag", 7_000))
            game.advance(36)
            deserted[mode] += _desertions(game)
            risk = _risk(game)
            if mode == "match":
                assert risk == before
            else:
                assert risk > before
    assert deserted["lag"] > deserted["match"]


def test_a_new_policy_reprices_every_member_at_once(data: GameData) -> None:
    game = Game(data)
    before = _salary(game, COURIER)
    game.act(SetPayPolicy("lag", 8_000))
    assert _salary(game, COURIER) == before * 8 // 10
    game.act(SetPayPolicy("lead", 12_000))
    assert _salary(game, COURIER) == before * 12 // 10
    assert _salary(game, LEADER_ID) == 0
    with pytest.raises(InvalidActionError):
        game.act(SetPayPolicy("lag", 5_000))


def test_deserters_leave_with_the_reason_deserted(data: GameData) -> None:
    game = Game(data, seed=3)
    game.act(SetPayPolicy("lag", 7_000))
    game.advance(60)
    ended = [e for e in _members(game).employments if e.end_reason == DESERTED]
    assert ended and all(e.status == "ended" for e in ended)
    assert LEADER_ID in _members(game).active_ids(PLAYER_ORG_ID)


def test_the_fairness_term_only_punishes_pay_below_the_rank_average(data: GameData) -> None:
    game = Game(data)
    h = holder_of(game.state)
    e = h.employment_of(COURIER)
    person = h.person(COURIER)
    assert e is not None
    peers_avg = [x for x in h.staff(PLAYER_ORG_ID) if h.person(x.person_id).level == "member"]
    assert peers_avg
    low = replace(e, salary_cents=1_200)
    high = replace(e, salary_cents=10**9)
    assert (
        fairness_term(_with(h, low), low, person, data.balance) == data.balance.morale.fairness_min
    )
    assert fairness_term(_with(h, high), high, person, data.balance) == 0.0


def _with(h: Holder, e: object) -> Holder:
    from simcore.hiring.records import with_employment

    return with_employment(h, e)  # type: ignore[arg-type]


def test_the_leadership_term_follows_the_leader_and_is_capped(data: GameData) -> None:
    game = Game(data)
    h = holder_of(game.state)
    leader = h.person(LEADER_ID)
    cap = data.balance.morale.leadership_cap
    per = data.balance.morale.leadership_per_point
    for value in (10.0, 20.0, 1.0):
        expected = max(-cap, min(cap, per * (value - 10.0)))
        moved = replace(leader, skills=leader.skills.updated({"leadership": value}))
        h2 = replace(h, people=tuple(moved if p.id == LEADER_ID else p for p in h.people))
        got = leadership_term(h2, PLAYER_ORG_ID, data.balance)
        assert got == pytest.approx(expected)


# --- promotion, roles and losses -------------------------------------------------------------


def test_promotion_raises_rank_and_pay(data: GameData) -> None:
    game = Game(data)
    before = _salary(game, LOOKOUT)
    game.act(Promote(LOOKOUT))
    person = _members(game).person(LOOKOUT)
    assert person is not None and person.level == "member"
    assert _salary(game, LOOKOUT) > before


def test_promotion_stops_at_council_and_refuses_the_leader(data: GameData) -> None:
    game = Game(data)
    for _ in range(3):  # cell leader -> lieutenant -> council
        if _members(game).person(CELL_LEADER).level == "council":  # type: ignore[union-attr]
            break
        game.act(Promote(CELL_LEADER))
    assert _members(game).person(CELL_LEADER).level == "council"  # type: ignore[union-attr]
    with pytest.raises(InvalidActionError):
        game.act(Promote(CELL_LEADER))
    with pytest.raises(InvalidActionError):
        game.act(Promote(LEADER_ID))


def test_a_role_needs_its_minimum_rank(data: GameData) -> None:
    game = Game(data)
    with pytest.raises(InvalidActionError):
        game.act(ChangeRole(LOOKOUT, "lieutenant"))
    with pytest.raises(InvalidActionError):
        game.act(ChangeRole(LOOKOUT, "leader"))
    with pytest.raises(InvalidActionError):
        game.act(ChangeRole(LOOKOUT, "lookout"))
    game.act(ChangeRole(LOOKOUT, "courier"))
    person = _members(game).person(LOOKOUT)
    assert person is not None and person.role == "courier"
    game.act(Promote(CELL_LEADER))  # cell leader -> lieutenant
    game.act(ChangeRole(CELL_LEADER, "lieutenant"))


def test_a_role_change_raises_pay_to_the_new_rate_and_never_cuts(data: GameData) -> None:
    game = Game(data)
    before = _salary(game, LOOKOUT)  # lookouts earn 80% of the rank's rate
    game.act(ChangeRole(LOOKOUT, "courier"))  # couriers 120%
    raised = _salary(game, LOOKOUT)
    assert raised > before
    game.act(ChangeRole(LOOKOUT, "lookout"))
    assert _salary(game, LOOKOUT) == raised


def test_members_lost_to_arrest_or_conflict(data: GameData) -> None:
    game = Game(data)
    h = holder_of(game.state)
    out, item = lose_member(h, PLAYER_ORG_ID, COURIER, "arrested")
    e = next(e for e in out.employments if e.person_id == COURIER)
    assert e.status == "ended" and e.end_reason == "arrested" and e.end_turn == h.turn
    assert item.template == "member_lost" and dict(item.params)["reason"] == "arrested"
    out2, _ = lose_member(out, PLAYER_ORG_ID, PRODUCER, "conflict")
    assert next(e for e in out2.employments if e.person_id == PRODUCER).end_reason == "conflict"
    with pytest.raises(InvalidActionError):
        lose_member(h, PLAYER_ORG_ID, LEADER_ID, "arrested")
    with pytest.raises(InvalidActionError):
        lose_member(h, PLAYER_ORG_ID, COURIER, "retired")
    with pytest.raises(UnknownPersonError):
        lose_member(out, PLAYER_ORG_ID, COURIER, "arrested")


# --- determinism -----------------------------------------------------------------------------


def _scripted(data: GameData, seed: int) -> Game:
    game = Game(data, seed=seed)
    sid = _open(game)
    _hire(game, sid)
    game.act(SetPayPolicy("lag", 8_000))
    game.act(Promote(LOOKOUT))
    game.advance(12)
    return game


def test_same_seed_and_actions_same_recruits_offers_and_desertions(data: GameData) -> None:
    a, b = _scripted(data, 5), _scripted(data, 5)
    assert state_digest(a.state) == state_digest(b.state)
    assert a.balances == b.balances
    c = _scripted(data, 6)
    assert state_digest(c.state) != state_digest(a.state)


def test_the_context_satisfies_sim_core(data: GameData) -> None:
    ctx = PlazaRecruiting(data)
    assert ctx.keys.recruiting == "charisma" and ctx.keys.scouting == "judgment_of_talent"
    assert ctx.accounts.cash == DIRTY_CASH and ctx.text.resigned == "member_deserted"

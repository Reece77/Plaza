"""PL-M6: the council. Its data, holders and their refusals, tribute, confidence and its
Explain, the November agenda and December vote (prediction, lobbying, seeded member-keyed
noise), deposition (survive, deposed, split), succession, the mandate, the no-holder penalty,
the KPIs and the player's holder standing.

The start: the home plaza Sierra Madre (Sinaloa), plaza 4; turn 0 is January 2006, so the
agenda opens at turn 10 (November) and the meeting is held at turn 11 (December)."""

from __future__ import annotations

from dataclasses import replace

import pytest
from pydantic import ValidationError
from simcore.governance import ballot_noise
from simcore.kernel.errors import SimError
from simcore.kernel.ledger import apply_entries
from simcore.state import CoreState, state_digest

from plaza.sim.actions import apply_action
from plaza.sim.books import DIRTY, DIRTY_CASH, chart
from plaza.sim.books_actions import BuyFront
from plaza.sim.council import (
    COUNCIL_PAYMENTS,
    HOLDER_PURSE,
    HOLDERS_SHARE,
    NO_HEAT,
    PLAYER_CAPTURED,
    CouncilKpis,
    choose_challenger,
    council_month,
    count_claims,
    depose,
    deposition,
    expected_share_cents,
    leader_lost,
    penalised_plazas,
    predict,
    reseat,
    resolve_challenge,
    split_away,
    split_chance_bp,
    split_earnings,
    step,
)
from plaza.sim.council_actions import (
    AppointHolder,
    CastVote,
    Lobby,
    Propose,
    RemoveHolder,
    check_standing,
)
from plaza.sim.council_data import CouncilBalance
from plaza.sim.council_state import (
    HOLDER,
    LEADER,
    Challenge,
    Council,
    HolderMonth,
    PlazaHolder,
    WorkPlaza,
)
from plaza.sim.council_views import (
    council_view,
    explain_confidence,
    explain_motion,
    explain_tribute,
)
from plaza.sim.data_models import GameData
from plaza.sim.errors import CouncilRuleError, MotionNotFoundError, PlazaNotFoundError
from plaza.sim.members import LEADER_ID, Members
from plaza.sim.rivals_state import Rivals
from plaza.sim.state import GAME_OVER, PLAYER_ORG_ID
from plaza.sim.streams import rng_factory
from plaza.sim.territory import new_claim
from plaza.sim.territory_actions import AssignUnit
from plaza.sim.territory_state import Territory
from plaza.sim.territory_views import explain_control, territory_view
from tests.support import Game, with_extra_members

HOME = 4  # Sierra Madre (Sinaloa)
AGENDA_TURN = 10  # November 2006
MEETING_TURN = 11  # December 2006


def bal(game: Game, code: str) -> int:
    return sum(v for (e, c, *_), v in game.balances.items() if e == PLAYER_ORG_ID and c == code)


def act(game: Game, action: object) -> object:
    """`Game.act` with the dirty cash the API passes (`plaza.db.saves.run_action`)."""
    game.seq += 1
    out = apply_action(
        game.state,
        action,  # type: ignore[arg-type]
        game.data,
        game.rng,
        game.seq,
        bal(game, DIRTY_CASH),
        balances=game.balances,
    )
    game.state = out.state
    game.balances = apply_entries(game.balances, out.entries, chart(game.data))
    return out


def plazas_to_hold(data: GameData, count: int) -> list[int]:
    return [p.id for p in data.plazas.plazas if p.id != HOME][:count]


def hold(state: CoreState, data: GameData, plaza_ids: list[int]) -> CoreState:
    """The organisation holds these plazas outright (well past a claim); a rival's holding
    there is dropped (PL-M7a: the fixture's hold supersedes it)."""
    terr = state.sub(Territory)
    rivals = state.sub(Rivals)
    for pid in plaza_ids:
        terr = terr.put(
            replace(new_claim(data, pid, state.turn), claim=False, contested=False, control_bp=9000)
        )
        for r in rivals.rivals:
            if r.holding(pid) is not None:
                rivals = rivals.put(r.drop_holding(pid))
    return state.with_sub(terr).with_sub(rivals)


def lieutenants(state: CoreState, count: int) -> tuple[CoreState, list[int]]:
    before = {p.id for p in state.sub(Members).people}
    state = with_extra_members(state, count, rank="lieutenant")
    new = sorted(p.id for p in state.sub(Members).people if p.id not in before)
    return state, new


def council_game(data: GameData, holders: int = 2, seed: int = 7) -> tuple[Game, list[int]]:
    """A game holding `holders` plazas beyond home, each with a lieutenant appointed to it."""
    game = Game(data, seed)
    plazas = plazas_to_hold(data, holders)
    state = hold(game.state, data, plazas)
    state, people = lieutenants(state, holders)
    game.state = state
    for plaza_id, person_id in zip(plazas, people, strict=True):
        act(game, AppointHolder(plaza_id, person_id))
    return game, people


def to_turn(game: Game, turn: int) -> None:
    while game.state.turn < turn:
        game.advance()


def _dirty_and_balanced(entries: object) -> None:
    for e in entries:  # type: ignore[attr-defined]
        assert sum(ln.amount for ln in e.lines) == 0
        assert e.book == DIRTY and {ln.account[0] for ln in e.lines} == {"D"}, e.memo


# --- data ---------------------------------------------------------------------------------------


def test_council_data_loads(data: GameData) -> None:
    cb = data.balance.council
    assert (cb.max_seats, cb.holder_min_rank, cb.tribute.start_rate_bp) == (9, "lieutenant", 2000)
    assert (cb.agenda_month, cb.meeting_month) == (11, 12)
    assert (cb.confidence.low, cb.confidence.low_months, cb.confidence.drift_bp) == (30, 6, 2000)
    codes = {a.code for a in data.accounts.accounts}
    assert {HOLDERS_SHARE, COUNCIL_PAYMENTS, HOLDER_PURSE} <= codes


def test_council_data_rejects_off_grid_rules_and_a_split_meeting(data: GameData) -> None:
    raw = data.balance.council.model_dump()
    bad_rate = {**raw, "tribute": {**raw["tribute"], "start_rate_bp": 2250}}
    with pytest.raises(ValidationError):
        CouncilBalance.model_validate(bad_rate)
    with pytest.raises(ValidationError):
        CouncilBalance.model_validate({**raw, "meeting_month": 1})


# --- holders ------------------------------------------------------------------------------------


def test_appoint_and_remove_a_holder(data: GameData) -> None:
    game, (a, b) = council_game(data)
    council = game.state.sub(Council)
    assert [h.person_id for h in council.holders] == [a, b]
    assert all(h.seated and h.confidence == 60.0 for h in council.holders)
    plaza = council.holders[0].plaza_id
    act(game, RemoveHolder(plaza))
    council = game.state.sub(Council)
    assert council.holder_at(plaza) is None
    (former,) = council.former
    assert (former.person_id, former.confidence) == (a, 50.0)  # 60 less the removal shock
    act(game, AppointHolder(plaza, a))  # reappointed at what they left with
    assert game.state.sub(Council).holder(a).confidence == 50.0  # type: ignore[union-attr]


def test_appointment_refusals_change_nothing(data: GameData) -> None:
    game, (a, _b) = council_game(data)
    plaza_a = game.state.sub(Council).holder(a).plaza_id  # type: ignore[union-attr]
    spare = plazas_to_hold(data, 3)[2]
    game.state = hold(game.state, data, [spare])
    game.state, (lt,) = lieutenants(game.state, 1)
    low = next(p.id for p in game.state.sub(Members).people if p.level == "associate")
    unheld = next(p.id for p in data.plazas.plazas if game.state.sub(Territory).hold(p.id) is None)
    cases = (
        (AppointHolder(999, lt), PlazaNotFoundError),
        (AppointHolder(unheld, lt), CouncilRuleError),  # not held
        (AppointHolder(HOME, lt), CouncilRuleError),  # the leader's own
        (AppointHolder(plaza_a, lt), CouncilRuleError),  # already has a holder
        (AppointHolder(spare, low), CouncilRuleError),  # below lieutenant
        (AppointHolder(spare, LEADER_ID), CouncilRuleError),  # the leader
        (AppointHolder(spare, a), CouncilRuleError),  # already holds one
        (AppointHolder(spare, 999), CouncilRuleError),  # not a member
        (RemoveHolder(spare), CouncilRuleError),  # no holder there
        (Propose(99, 1500), MotionNotFoundError),
        (CastVote(1, True), CouncilRuleError),  # the leader does not vote
    )
    for action, error in cases:
        before = state_digest(game.state)
        with pytest.raises(error):
            act(game, action)
        assert state_digest(game.state) == before, action


def test_at_most_nine_seats_by_trailing_earnings(data: GameData) -> None:
    cb = data.balance.council
    holders = tuple(PlazaHolder(pid, pid, 0, 60.0) for pid in range(1, 12))
    months = tuple(HolderMonth(pid, 0, pid, 100_000 * pid, 0, 0) for pid in range(1, 12))
    council = reseat(Council(holders=holders, months=months), 1, cb, full=True)
    assert [h.person_id for h in council.seated()] == list(range(3, 12))  # the top 9
    assert len(council.holders) == 11


def test_the_home_plaza_and_two_direct_plazas_pay_no_penalty(data: GameData) -> None:
    game = Game(data)
    plazas = plazas_to_hold(data, 3)
    game.state = hold(game.state, data, plazas)
    penalised = penalised_plazas(game.state, data)
    assert penalised == {plazas[1], plazas[2]}  # home plus one more are the leader's own
    lines = {ln.label: ln.value for ln in explain_control(game.state, data, plazas[2]).lines}
    assert lines["No plaza holder"] == -1500
    assert "No plaza holder" not in {
        ln.label for ln in explain_control(game.state, data, plazas[0]).lines
    }
    game.state, (lt,) = lieutenants(game.state, 1)
    act(game, AppointHolder(plazas[2], lt))
    assert penalised_plazas(game.state, data) == {plazas[1]}


# --- tribute and confidence ---------------------------------------------------------------------


def test_tribute_is_kept_inside_the_dirty_book(data: GameData) -> None:
    game, people = council_game(data)
    before = bal(game, HOLDERS_SHARE)
    result = game.advance()
    council = game.state.sub(Council)
    shares = 0
    for h in council.holders:
        assert h.earnings_cents > 0
        assert h.share_cents + h.tribute_cents == h.earnings_cents
        assert h.share_cents == h.earnings_cents * 8000 // 10_000
        shares += h.share_cents
    assert bal(game, HOLDERS_SHARE) - before == shares
    mine = [e for e in result.ledger_entries if any(ln.account == HOLDERS_SHARE for ln in e.lines)]
    assert len(mine) == len(people)
    _dirty_and_balanced(mine)
    played = replace(game.state, turn=game.state.turn - 1)  # the snapshot phase's turn
    kpis = CouncilKpis().ledger_kpis(played, PLAYER_ORG_ID, game.balances)
    assert kpis["tribute_cents"] == sum(h.tribute_cents for h in council.holders)
    assert kpis["holders_share_cents"] == shares and kpis["tribute_rate_bp"] == 2000
    assert kpis["seats_filled"] == 2


def test_tribute_explain_adds_up(data: GameData) -> None:
    game, _ = council_game(data)
    game.advance()
    for h in game.state.sub(Council).holders:
        ex = explain_tribute(game.state, data, h.plaza_id)
        assert sum(int(line.value) for line in ex.lines) == ex.total == h.earnings_cents
        assert ex.notes[1].value == expected_share_cents(data, h.plaza_id)


def test_confidence_steps_toward_its_target_and_explain_sums(data: GameData) -> None:
    game, people = council_game(data)
    for _ in range(3):
        before = {h.person_id: h.confidence for h in game.state.sub(Council).holders}
        game.advance()
        for h in game.state.sub(Council).holders:
            assert h.last_before == before[h.person_id]
            assert h.confidence == pytest.approx(
                step(h.last_before, h.last_target, data.balance.council)
            )
            assert h.confidence == pytest.approx(
                h.last_before + 0.2 * (h.last_target - h.last_before)
            )
            ex = explain_confidence(game.state, data, h.person_id)
            assert sum(line.value for line in ex.lines) == pytest.approx(ex.total)
            assert ex.total == pytest.approx(h.confidence)
            *terms, target = ex.notes
            assert target.label == "Target" and target.value == pytest.approx(h.last_target)
            assert sum(t.value for t in terms) == pytest.approx(h.last_target)
    assert set(people) == {h.person_id for h in game.state.sub(Council).holders}


class _Heat:
    def points(self, state: CoreState, data: GameData, holder: PlazaHolder) -> float:
        return -5.0


def test_heat_enters_as_a_hook(data: GameData) -> None:
    game, _ = council_game(data)
    rng = rng_factory(7)
    cold = council_month(game.state, rng, data, NO_HEAT).state.sub(Council)
    hot = council_month(game.state, rng, data, _Heat()).state.sub(Council)
    for c, h in zip(cold.holders, hot.holders, strict=True):
        assert c.t_heat == 0.0 and h.t_heat == -5.0
        assert c.last_target - h.last_target == pytest.approx(5.0)


# --- the December council -----------------------------------------------------------------------


def test_the_agenda_opens_in_november(data: GameData) -> None:
    game, people = council_game(data)
    to_turn(game, AGENDA_TURN)
    assert not game.state.sub(Council).open_motions()
    game.advance()  # November's council phase
    council = game.state.sub(Council)
    tribute, expansion = council.open_motions()
    assert (tribute.kind, tribute.proposal, tribute.standing) == ("tribute", 2000, 2000)
    assert (expansion.kind, expansion.proposal) == ("expansion", 1)
    assert {s.person_id for s in council.seats_of(tribute.id)} == set(people)
    assert all(s.weight >= 1 for s in council.seats_of(tribute.id))
    assert council.sitdowns_used == 0


def test_propose_and_lobby_move_the_prediction(data: GameData) -> None:
    game, (a, b) = council_game(data)
    to_turn(game, MEETING_TURN)
    first = predict(game.state, data, 1)
    act(game, Propose(1, 3000))  # a higher rule: holders like it less
    higher = predict(game.state, data, 1)
    assert higher.pass_bp < first.pass_bp
    act(game, Lobby(1, a, "sitdown"))
    sat = predict(game.state, data, 1)
    assert sat.pass_bp > higher.pass_bp
    assert game.state.sub(Council).sitdowns_used == 1
    cash = bal(game, DIRTY_CASH)
    act(game, Lobby(1, b, "payment"))
    paid = predict(game.state, data, 1)
    seat_b = [t.person_id for t in paid.terms].index(b)
    assert paid.chances_bp[seat_b] > sat.chances_bp[seat_b]
    assert paid.pass_bp >= sat.pass_bp
    assert bal(game, DIRTY_CASH) == cash - data.balance.council.lobby.payment_cents
    assert bal(game, COUNCIL_PAYMENTS) == data.balance.council.lobby.payment_cents
    ex = explain_motion(game.state, data, 1)
    assert ex.total == paid.pass_bp and len(ex.lines) == 2
    for action in (Lobby(1, a, "sitdown"), Lobby(1, b, "payment"), Propose(1, 2250)):
        before = state_digest(game.state)
        with pytest.raises(CouncilRuleError):
            act(game, action)
        assert state_digest(game.state) == before


def test_december_settles_the_agenda_on_member_keyed_noise(data: GameData) -> None:
    game, people = council_game(data)
    to_turn(game, MEETING_TURN)
    act(game, Propose(1, 1500))
    act(game, Propose(2, 2))
    game.advance()  # December: the meeting
    council = game.state.sub(Council)
    tribute, expansion = council.motion(1), council.motion(2)
    assert tribute is not None and expansion is not None
    assert {tribute.status, expansion.status} <= {"passed", "failed"}
    assert tribute.yes_weight + tribute.no_weight == sum(s.weight for s in council.seats_of(1))
    sd = data.balance.council.vote.sd
    for s in council.seats_of(1):
        assert s.vote in (0, 1)
        assert s.noise == ballot_noise(game.rng, MEETING_TURN, "council_vote", 1, s.person_id, sd)
    if tribute.status == "passed":
        assert (council.rate_bp, council.rate_set_turn) == (1500, MEETING_TURN)
    else:
        assert council.rate_bp == 2000
    assert council.mandate == (2 if expansion.status == "passed" else 0)
    assert council.mandate_year == 2007
    templates = [item.template for item in game.results[-1].log_items]
    assert f"council_tribute_{tribute.status}" in templates
    assert f"council_expansion_{expansion.status}" in templates
    assert templates.count("council_ballot") == 2 * len(people)
    # Seeded: the same game played again votes the same way.
    again, _ = council_game(data)
    to_turn(again, MEETING_TURN)
    act(again, Propose(1, 1500))
    act(again, Propose(2, 2))
    again.advance()
    assert again.state.sub(Council).motion_seats == council.motion_seats
    assert set(people) == {s.person_id for s in council.seats_of(1)}


# --- deposition ---------------------------------------------------------------------------------


def _low(game: Game, confidences: dict[int, float], months_low: int) -> None:
    council = game.state.sub(Council)
    council = replace(
        council,
        months_low=months_low,
        holders=tuple(replace(h, confidence=confidences[h.person_id]) for h in council.holders),
    )
    game.state = game.state.with_sub(council)


def test_six_low_months_raise_the_lowest_holder_as_challenger(data: GameData) -> None:
    game, (a, b) = council_game(data)
    _low(game, {a: 20.0, b: 10.0}, months_low=4)
    state, _, _ = deposition(game.state, game.rng, data)
    assert state.sub(Council).months_low == 5 and state.sub(Council).open_challenge() is None
    game.state = state
    state, _, logs = deposition(game.state, game.rng, data)
    council = state.sub(Council)
    ch = council.open_challenge()
    assert ch is not None and ch.challenger_id == b and council.months_low == 0
    motion = council.motion(ch.motion_id)
    assert motion is not None and motion.kind == "remove_leader" and motion.subject_id == b
    assert [i.template for i in logs] == ["challenger_rises"]
    assert choose_challenger(state, council) is not None


def _challenge(game: Game, challenger: int) -> Challenge:
    state, _, _ = deposition(
        game.state.with_sub(replace(game.state.sub(Council), months_low=5)), game.rng, game.data
    )
    game.state = state
    ch = state.sub(Council).open_challenge()
    assert ch is not None and ch.challenger_id == challenger
    return ch


def test_a_challenge_the_council_rejects_survives_with_a_shock(data: GameData) -> None:
    game, (a, b, c) = council_game(data, holders=3)
    _low(game, {a: 20.0, b: 10.0, c: 20.0}, months_low=0)
    ch = _challenge(game, b)
    # Lobbying before the vote: the others back the leader, and the challenger is at the
    # line, so a failed challenge cannot split (chance 0).
    _low(game, {a: 100.0, b: 30.0, c: 100.0}, months_low=0)
    assert split_chance_bp(30.0, data.balance.council) == 0
    state, _, logs = resolve_challenge(game.state, game.rng, data, ch)
    council = state.sub(Council)
    done = council.motion(ch.motion_id)
    assert done is not None and done.status == "failed"
    assert council.challenges[0].status == "survived"
    assert council.holder(b).confidence == 15.0  # type: ignore[union-attr]
    assert council.standing == LEADER and "leader_survived" in [i.template for i in logs]


def test_deposed_the_player_plays_on_as_holder_of_home(data: GameData) -> None:
    game, (a, b) = council_game(data)
    _low(game, {a: 10.0, b: 5.0}, months_low=0)
    ch = _challenge(game, b)
    state, entries, logs = depose(game.state, data, ch)
    assert entries == ()
    council = state.sub(Council)
    assert (council.standing, council.leader_id) == (HOLDER, b)
    mine = council.holder(LEADER_ID)
    assert mine is not None and mine.plaza_id == HOME and mine.seated
    assert council.holder(b) is None  # the new leader holds directly
    assert all(h.confidence == 50.0 for h in council.holders)
    assert [i.template for i in logs] == ["leader_deposed"]
    game.state = state
    # Holder standing: only the player's own plaza and recruiting, and the vote.
    with pytest.raises(CouncilRuleError):
        check_standing(state, "buy_front", None)
    with pytest.raises(CouncilRuleError):
        check_standing(state, "set_tax_level", ch.plaza_id)
    check_standing(state, "set_tax_level", HOME)
    check_standing(state, "cast_vote", None)
    before = state_digest(game.state)
    for action in (BuyFront("retail", HOME), Propose(1, 1500), AppointHolder(HOME, a)):
        with pytest.raises(SimError):
            act(game, action)
        assert state_digest(game.state) == before
    # The player's share of the home plaza goes to their purse, not the holders' share.
    shares = bal(game, HOLDERS_SHARE)
    game.advance()
    council = game.state.sub(Council)
    mine = council.holder(LEADER_ID)
    assert mine is not None and mine.share_cents > 0
    assert bal(game, HOLDER_PURSE) == council.purse_cents == mine.share_cents
    assert bal(game, HOLDERS_SHARE) - shares == sum(
        h.share_cents for h in council.holders if h.person_id != LEADER_ID
    )
    assert council_view(game.state, data).standing == HOLDER


def test_a_split_takes_the_plaza_and_its_crew_as_a_splinter(data: GameData) -> None:
    game, (a, b) = council_game(data)
    _low(game, {a: 10.0, b: 0.0}, months_low=0)
    ch = _challenge(game, b)
    plaza = ch.plaza_id
    state, entries, logs = split_away(game.state, data, ch)
    _dirty_and_balanced([e for e in entries if e.book == DIRTY])
    council = state.sub(Council)
    (splinter,) = council.splinters
    assert (splinter.leader_id, splinter.plaza_id, splinter.challenge_id) == (b, plaza, ch.id)
    assert splinter.members >= 1 and council.holder(b) is None
    assert state.sub(Territory).hold(plaza) is None
    assert b not in state.sub(Members).active_ids(PLAYER_ORG_ID)
    assert [i.template for i in logs] == ["crew_split"]
    # Decision 13: the splinter's plaza cannot be claimed until PL-M7.
    game.state = state
    view = {v.plaza_id: v for v in territory_view(state, data).plazas}
    assert not view[plaza].can_claim
    unit = next(iter(state.sub(Territory).units_at(HOME)), None)
    before = state_digest(game.state)
    with pytest.raises(CouncilRuleError, match="splinter"):
        act(game, AssignUnit(unit or 1, plaza))
    assert state_digest(game.state) == before
    assert split_chance_bp(0.0, data.balance.council) == 5000
    assert split_chance_bp(15.0, data.balance.council) == 2500


# --- succession ---------------------------------------------------------------------------------


def test_leader_lost_the_seated_holders_choose_a_successor(data: GameData) -> None:
    game, people = council_game(data)
    state, logs = leader_lost(game.state, data, "capture")
    council = state.sub(Council)
    assert council.leader_id in people and council.standing == LEADER
    assert council.holder(council.leader_id) is None
    assert all(h.confidence == data.balance.council.confidence.start for h in council.holders)
    assert LEADER_ID not in state.sub(Members).active_ids(PLAYER_ORG_ID)
    assert [i.template for i in logs] == ["successor_chosen"]


def test_leader_lost_without_holders_takes_the_best_lieutenant(data: GameData) -> None:
    game = Game(data)
    game.state, (lt,) = lieutenants(game.state, 1)
    state, _ = leader_lost(game.state, data, "death")
    assert state.sub(Council).leader_id == lt and state.meta.status != GAME_OVER


def test_leader_lost_with_nobody_is_game_over(data: GameData) -> None:
    game = Game(data)
    state, logs = leader_lost(game.state, data, "death")
    assert state.sub(Council).game_over == "no_successor"
    assert state.meta.status == GAME_OVER
    assert [i.template for i in logs] == ["no_successor"]
    with pytest.raises(ValueError):
        leader_lost(game.state, data, "retirement")


# --- the mandate --------------------------------------------------------------------------------


def test_claims_beyond_the_mandate_cost_every_holder_confidence(data: GameData) -> None:
    game, people = council_game(data)
    council = game.state.sub(Council)
    assert (council.mandate, council.claims) == (1, 0)
    free = [p.id for p in data.plazas.plazas if game.state.sub(Territory).hold(p.id) is None]
    state = game.state
    for n, plaza in enumerate(free[:2], start=1):
        after = state.with_sub(state.sub(Territory).put(new_claim(data, plaza, state.turn)))
        state, logs = count_claims(state, after, data)
        council = state.sub(Council)
        assert council.claims == n
        shock = 0.0 if n == 1 else data.balance.council.expansion.over_mandate_shock
        assert all(h.confidence == 60.0 - shock for h in council.holders)
        assert [i.template for i in logs] == ([] if n == 1 else ["claim_over_mandate"])
    assert {h.person_id for h in state.sub(Council).holders} == set(people)


def test_split_earnings_is_exact() -> None:
    assert split_earnings(1001, 2000) == (800, 201)  # the share rounds down
    assert split_earnings(0, 2000) == (0, 0)


def test_the_player_as_holder_votes_and_the_npc_leader_proposes_no_expansion(
    data: GameData,
) -> None:
    game, (a, b) = council_game(data)
    _low(game, {a: 10.0, b: 5.0}, months_low=0)
    ch = _challenge(game, b)
    game.state, _, _ = depose(game.state, data, ch)
    to_turn(game, MEETING_TURN)
    council = game.state.sub(Council)
    tribute, expansion = council.open_motions()[-2:]
    assert expansion.proposal == 0  # the engine's leader proposes no expansion
    assert any(s.person_id == LEADER_ID for s in council.seats_of(tribute.id))
    with pytest.raises(CouncilRuleError):
        act(game, Propose(tribute.id, 1500))  # holders vote; they do not propose
    act(game, CastVote(tribute.id, False))
    mine = next(s for s in game.state.sub(Council).seats_of(tribute.id) if s.person_id == LEADER_ID)
    assert (mine.fixed, mine.vote) == (0, -1)  # decided now, cast when the meeting tallies
    game.advance()
    mine = next(s for s in game.state.sub(Council).seats_of(tribute.id) if s.person_id == LEADER_ID)
    assert mine.vote == 0


def test_no_stored_term_is_a_negative_zero(data: GameData) -> None:
    """-0.0 equals 0.0 but encodes differently, and a save reads it back as 0.0: the kept
    state's digest would then differ from the save's (found by the PL-M6 turn-time run)."""
    import math

    from plaza.sim.council import (
        appointed_term,
        clamp_confidence,
        earnings_term,
        fairness_term,
        losses_term,
        relationship_term,
    )

    cb = data.balance.council
    for value in (
        losses_term(0, 0, cb),
        earnings_term(100, 100, 20.0),
        fairness_term(cb.tribute.start_rate_bp, cb),
        relationship_term(10, 11, cb),
        appointed_term(0, 99, cb),
        clamp_confidence(-0.0),
        step(0.0, -5.0, cb),
    ):
        assert value == 0.0 and math.copysign(1.0, value) == 1.0


# --- PL-M5c: the player's person after a capture, and expulsions -------------------------------


def _captured(data: GameData, holders: int = 3) -> tuple[Game, int, list[int]]:
    """A council game whose founding leader was convicted (PL-M5b's `_capture`): the council
    chose a successor from the seated holders and the chart's root moved to them."""
    from plaza.sim.cases import repoint_root
    from plaza.sim.structure import player_person

    game, people = council_game(data, holders=holders)
    state, _ = leader_lost(game.state, data, "capture", player_person(game.state))
    game.state = repoint_root(state)
    successor = game.state.sub(Council).leader_id
    assert successor in people and player_person(game.state) == successor
    return game, successor, [p for p in people if p != successor]


def test_a_successor_who_leads_never_deserts(
    data: GameData, monkeypatch: pytest.MonkeyPatch
) -> None:
    """PL-M20: only the founder was barred, so a successor could desert with no succession after
    it, and the campaign went on without a leader. Here every desertion roll succeeds."""
    from simcore.hiring import phases

    from plaza.sim.members import Members
    from plaza.sim.structure import root_leader

    game, successor, others = _captured(data)
    monkeypatch.setattr(phases, "roll_succeeds", lambda _roll, _chance: True)
    game.advance(2)
    left = set(game.state.sub(Members).active_ids(PLAYER_ORG_ID))
    assert successor in left and not left & set(others)
    assert root_leader(game.state) == successor


def test_after_a_capture_the_council_view_reads_the_successor(data: GameData) -> None:
    game, successor, others = _captured(data)
    view = council_view(game.state, data)
    assert view.standing == LEADER and view.leader_id == successor
    eligible = {c.id for c in view.eligible_holders}
    assert successor not in eligible and LEADER_ID not in eligible
    assert all(not m.is_player for m in view.members)
    # The successor leads: they may not hold a plaza, and they propose and lobby.
    free = next(p.id for p in view.appointable_plazas) if view.appointable_plazas else None
    if free is not None:
        with pytest.raises(CouncilRuleError, match="leader"):
            act(game, AppointHolder(free, successor))
    with pytest.raises(CouncilRuleError):
        check_standing(game.state, "cast_vote", None)
    for pid in others:
        assert explain_confidence(game.state, data, pid).lines


def test_after_a_capture_the_successor_deposed_plays_on_as_holder(data: GameData) -> None:
    """PL-M5b follow-up (a): on `main` the founding leader's ended id was seated at home."""
    game, successor, (a, b) = _captured(data)
    _low(game, {a: 10.0, b: 5.0}, months_low=0)
    ch = _challenge(game, b)
    game.state, _, _ = depose(game.state, data, ch)
    council = game.state.sub(Council)
    assert (council.standing, council.leader_id) == (HOLDER, b)
    mine = council.holder(successor)
    assert mine is not None and mine.plaza_id == HOME and mine.seated
    assert council.holder(LEADER_ID) is None
    view = council_view(game.state, data)
    assert [m.person_id for m in view.members if m.is_player] == [successor]
    check_standing(game.state, "set_tax_level", HOME)
    with pytest.raises(CouncilRuleError):
        check_standing(game.state, "set_tax_level", ch.plaza_id)
    # In holder standing the player, seated, is the challenger.
    picked = choose_challenger(game.state, game.state.sub(Council))
    assert picked is not None and picked.person_id == successor
    # The player has a seat on the December motions and casts their own vote.
    to_turn(game, MEETING_TURN)
    council = game.state.sub(Council)
    tribute = council.open_motions()[-2]
    assert any(s.person_id == successor for s in council.seats_of(tribute.id))
    act(game, CastVote(tribute.id, False))
    seat = next(s for s in game.state.sub(Council).seats_of(tribute.id) if s.person_id == successor)
    assert seat.fixed == 0


def test_after_a_capture_a_split_never_takes_the_player(data: GameData) -> None:
    game, successor, (a, b) = _captured(data)
    _low(game, {a: 10.0, b: 0.0}, months_low=0)
    ch = _challenge(game, b)
    council = game.state.sub(Council)
    # The successor worked in the challenger's plaza at the last council phase.
    game.state = game.state.with_sub(
        replace(council, work=(*council.work, WorkPlaza(successor, ch.plaza_id)))
    )
    state, _, _ = split_away(game.state, data, ch)
    assert successor in state.sub(Members).active_ids(PLAYER_ORG_ID)
    assert b not in state.sub(Members).active_ids(PLAYER_ORG_ID)


def test_the_player_convicted_as_a_deposed_holder_ends_the_game(data: GameData) -> None:
    """Reece's decision (PL-M5c question 1): the council's leader stays; the game ends."""
    game, (a, b) = council_game(data)
    _low(game, {a: 10.0, b: 5.0}, months_low=0)
    ch = _challenge(game, b)
    game.state, _, _ = depose(game.state, data, ch)
    state, logs = leader_lost(game.state, data, "capture", LEADER_ID)
    council = state.sub(Council)
    assert council.game_over == PLAYER_CAPTURED and state.meta.status == GAME_OVER
    assert council.leader_id == b and council.holder(LEADER_ID) is None
    active = state.sub(Members).active_ids(PLAYER_ORG_ID)
    assert b in active and LEADER_ID not in active
    assert [i.template for i in logs] == [PLAYER_CAPTURED]
    with pytest.raises(ValueError):
        leader_lost(game.state, data, "capture", a)  # neither the leader nor the player


def test_an_expulsion_counts_as_a_loss_in_the_holders_plaza(data: GameData) -> None:
    """PL-M5b follow-up (c)."""
    from plaza.sim.agency_state import Enforcement, Suspicion
    from plaza.sim.council import tribute_and_confidence
    from plaza.sim.enforcement_actions import Expel

    game, (a, _b) = council_game(data)
    game.advance()  # a council phase: the holders' first month on record
    plaza = game.state.sub(Council).holder(a).plaza_id  # type: ignore[union-attr]
    worker = next(
        pid
        for pid in game.state.sub(Members).active_ids(PLAYER_ORG_ID)
        if pid != LEADER_ID and game.state.sub(Council).holder(pid) is None
    )
    council = game.state.sub(Council)
    work = tuple(w for w in council.work if w.person_id != worker)
    game.state = game.state.with_sub(replace(council, work=(*work, WorkPlaza(worker, plaza))))
    enf = game.state.sub(Enforcement)
    game.state = game.state.with_sub(
        replace(enf, suspicions=(Suspicion(worker, game.state.turn, 2, 3),))
    )
    act(game, Expel(worker))
    state, _ = tribute_and_confidence(game.state, data, NO_HEAT)
    month = next(
        m for m in state.sub(Council).months if m.person_id == a and m.turn == game.state.turn
    )
    assert month.lost == 1


def test_no_council_module_reads_the_founding_leaders_id() -> None:
    """PL-M5c: council code reads the player's person (`structure.player_person`), never
    `LEADER_ID`, which names the founding leader even after a capture and succession."""
    from pathlib import Path

    import plaza.sim

    sim = Path(plaza.sim.__file__).parent
    for path in sorted(sim.glob("council*.py")):
        assert "LEADER_ID" not in path.read_text(encoding="utf-8"), path.name

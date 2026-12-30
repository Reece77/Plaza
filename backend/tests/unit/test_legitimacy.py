"""PL-M19: the lawful group, its scrutiny and tracing, the exit's conditions and review, and the
score (ADR PL-0018; the brief's acceptance criteria 1-7)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from itertools import pairwise

import pytest
from simcore.kernel.errors import SimError
from simcore.kernel.ledger import account_balance
from simcore.kernel.rng import RngFactory

from plaza.balance.game import Game
from plaza.sim.agency_state import Enforcement
from plaza.sim.books_actions import BuyFront, PayBack, PayLeader, SellFront, SetLaundering
from plaza.sim.books_state import Books
from plaza.sim.council_state import Council
from plaza.sim.data_models import GameData
from plaza.sim.fronts import fronts_month
from plaza.sim.heat_state import Heat
from plaza.sim.leader.actions import ContinueDynasty
from plaza.sim.legitimacy.actions import (
    ASSETS,
    DeclareExit,
    ExpandBusiness,
    FoundGroup,
    JoinGroup,
    LeaveGroup,
    WithdrawExit,
)
from plaza.sim.legitimacy.factors import finding_bp, revenue_bp, scrutiny_bp
from plaza.sim.legitimacy.rules import (
    broken,
    conditions,
    counted_cents,
    group_value_cents,
    nearness_bp,
    trace_chance_bp,
    traceable_share_bp,
)
from plaza.sim.legitimacy.score import months_since_last_case, score, wealth_retained_cents
from plaza.sim.legitimacy.state import Legitimacy, Mark
from plaza.sim.legitimacy.views import exit_result, final_score, legitimacy_view
from plaza.sim.seizure import seize, seize_business
from plaza.sim.state import CAMPAIGN_COMPLETE, LAWFUL_EXIT
from tests.exit_support import (
    CLEAN_CASH,
    FRONTS,
    HOME,
    MILLION,
    group_game,
    leader_case,
    post,
    quiet,
    value_of,
    with_legitimacy,
)

BP = 10_000


@pytest.fixture(scope="module")
def calm(data: GameData) -> GameData:
    """No agency, no events, and no trace: a test adds what it checks."""
    leg = data.balance.legitimacy
    return with_legitimacy(quiet(data), trace=leg.trace.model_copy(update={"base_bp": 0}))


def group(game: Game) -> Legitimacy:
    return game.state.sub(Legitimacy)


def refuse(game: Game, action: object, words: str) -> None:
    before = game.state
    with pytest.raises(SimError, match=words):
        game._act(game.state, action)  # type: ignore[arg-type]
    assert game.state is before


def played(game: Game, months: int) -> Game:
    for _ in range(months):
        game.month()
    return game


# --- the group (criteria 1 and 2) -----------------------------------------------------------------


def test_found_join_expand_and_leave_balance_in_the_clean_book(calm: GameData) -> None:
    game = Game(calm, 3)
    refuse(game, FoundGroup(), "not frozen")
    post(game, CLEAN_CASH, 10 * MILLION)
    assert game.attempt(BuyFront("retail", HOME))
    refuse(game, JoinGroup(1), "found the lawful group")
    assert game.attempt(FoundGroup())
    refuse(game, FoundGroup(), "already founded")
    assert game.attempt(SetLaundering(1, 100_000))
    assert game.attempt(JoinGroup(1))
    refuse(game, JoinGroup(1), "already in")
    price = calm.front_types.types[0].price_cents
    cash = value_of(game, CLEAN_CASH)
    assert game.attempt(ExpandBusiness(1))
    assert (value_of(game, CLEAN_CASH), value_of(game, ASSETS)) == (cash - price, price)
    refuse(game, ExpandBusiness(1), "still building")
    b = group(game).business(1)
    assert b is not None and b.level(game.state.turn) == 1
    assert b.level(game.state.turn + calm.balance.legitimacy.build_months) == 2
    refuse(game, SellFront(1), "leave it")
    assert group_value_cents(game.state) == 2 * price
    assert game.attempt(LeaveGroup(1))
    assert (value_of(game, CLEAN_CASH), value_of(game, ASSETS)) == (cash, 0)
    assert value_of(game, FRONTS) == price
    refuse(game, LeaveGroup(1), "not in the group")


def test_a_group_business_launders_nothing(calm: GameData) -> None:
    game = Game(calm, 3)
    post(game, CLEAN_CASH, MILLION)
    game.attempt(BuyFront("retail", HOME))
    game.attempt(SetLaundering(1, 100_000))
    game.attempt(FoundGroup())
    game.attempt(JoinGroup(1))
    assert game.state.sub(Books).front(1).planned_cents == 0  # type: ignore[union-attr]
    refuse(game, SetLaundering(1, 1), "launders nothing")
    assert game.attempt(SetLaundering(1, 0))
    game.month()
    front = game.state.sub(Books).front(1)
    assert front is not None and front.last_taken_cents == 0 and front.last_revenue_cents > 0


def test_the_laundering_owner_leaves_the_group_alone(calm: GameData) -> None:
    from plaza.sim.automation.rules import Look, laundering
    from plaza.sim.automation.state import AreaSetting

    game = group_game(calm, fronts=2)
    first = group(game).businesses[0].front_id
    state = game.state.with_sub(group(game).drop(first))
    look = Look(state, calm, game.balances, AreaSetting("laundering"), 1, False)
    fronts = [m.action.front_id for m in laundering(look) if isinstance(m.action, SetLaundering)]
    assert fronts == [first]


def test_one_front_of_a_type_in_a_plaza(calm: GameData) -> None:
    game = Game(calm, 3)
    post(game, CLEAN_CASH, 10 * MILLION)
    assert game.attempt(BuyFront("retail", HOME))
    refuse(game, BuyFront("retail", HOME), "already has a retail front")
    assert game.attempt(BuyFront("hospitality", HOME))


def test_expansion_stops_at_the_highest_level_and_needs_clean_cash(calm: GameData) -> None:
    game = group_game(calm, cash=0)
    refuse(game, ExpandBusiness(1), "clean cash")
    post(game, CLEAN_CASH, 100 * MILLION)
    top = calm.balance.legitimacy.max_level
    while 1 + len(group(game).business(1).levels) < top:  # type: ignore[union-attr]
        assert game.attempt(ExpandBusiness(1))
        played(game, calm.balance.legitimacy.build_months)
    refuse(game, ExpandBusiness(1), "highest level")


def test_each_level_earns_less_than_the_last(data: GameData) -> None:
    bal = data.balance.legitimacy
    earns = [revenue_bp(bal, n) for n in range(1, bal.max_level + 1)]
    steps = [b - a for a, b in pairwise(earns)]
    assert earns[0] == BP and steps == sorted(steps, reverse=True) and min(steps) > 0


# --- the clock ------------------------------------------------------------------------------------


def test_the_clock_runs_a_month_at_a_time(calm: GameData) -> None:
    scrutiny = calm.balance.legitimacy.scrutiny.model_copy(update={"finding_floor_bp": 0})
    data = with_legitimacy(calm, scrutiny=scrutiny)
    game = played(group_game(data, clean_months=60), 5)
    assert group(game).business(1).clean_months == 65  # type: ignore[union-attr]


def _audited(game: Game) -> None:
    books = game.state.sub(Books)
    front = books.front(1)
    assert front is not None
    game.state = game.state.with_sub(
        books.put_front(replace(front, frozen_until=game.state.turn + 2))
    )


def test_a_frozen_business_starts_its_record_again(calm: GameData) -> None:
    game = group_game(calm)
    _audited(game)
    game.month()
    b = group(game).business(1)
    assert b is not None and b.clean_months == 0 and b.reset_cause == "frozen"


def test_only_a_known_case_on_the_business_resets_it(calm: GameData) -> None:
    for discovered in (True, False):
        game = group_game(calm)
        pc = leader_case(game, discovered=discovered)
        on_front = replace(pc, case=replace(pc.case, kind="front", subject_id=1))
        game.state = game.state.with_sub(game.state.sub(Enforcement).put_case(on_front))
        game.month()
        b = group(game).business(1)
        assert b is not None
        assert (b.clean_months == 0) is discovered


def test_new_levels_and_young_records_do_not_count(calm: GameData) -> None:
    game = group_game(calm, cash=10 * MILLION)
    b = group(game).business(1)
    assert b is not None
    before = counted_cents(game.state, calm, b)
    game.attempt(ExpandBusiness(1))
    grown = group(game).business(1)
    assert grown is not None and counted_cents(game.state, calm, grown) == before
    young = replace(grown, clean_months=calm.balance.legitimacy.clean_months - 1)
    assert counted_cents(game.state, calm, young) == 0


# --- scrutiny and tracing (criterion 4) -----------------------------------------------------------


def test_scrutiny_and_findings(data: GameData) -> None:
    bal = data.balance.legitimacy
    assert scrutiny_bp(bal, 0, 2010) == BP < scrutiny_bp(bal, 5000, 2010)
    assert scrutiny_bp(bal, 5000, 2010) < scrutiny_bp(bal, BP, 2010) < scrutiny_bp(bal, BP, 2022)
    assert finding_bp(bal, 0) == BP > finding_bp(bal, 30) > finding_bp(bal, bal.clean_months)
    assert finding_bp(bal, 600) == bal.scrutiny.finding_floor_bp


def test_nearness_rises_with_wealth_and_record_and_peaks_in_review(calm: GameData) -> None:
    def near(**kw: int) -> int:
        return nearness_bp(group_game(calm, **kw).state, calm)

    full = calm.balance.legitimacy.clean_months
    assert near(clean_months=0) == 0 < near(clean_months=30) < near(clean_months=full) == BP
    assert near(built=MILLION, clean_months=30) < near(built=2 * MILLION, clean_months=30)
    game = group_game(calm)
    game.attempt(DeclareExit())
    assert group(game).nearness_bp == BP


def test_the_audit_and_trace_chances_rise_with_nearness_all_else_equal(data: GameData) -> None:
    game = group_game(quiet(data))
    chances, traces = [], []
    for near in (0, 5000, BP):
        state = game.state.with_sub(replace(group(game), nearness_bp=near))
        rng: RngFactory = game.rng
        out = fronts_month(state, rng, game.data, _chart(game.data), 0)
        front = out.state.sub(Books).front(1)
        assert front is not None
        chances.append(front.last_audit_chance_bp)
        traces.append(trace_chance_bp(state, game.data, near, 5000))
    assert chances == sorted(set(chances)) and traces == sorted(set(traces)) and traces[0] == 0
    assert trace_chance_bp(game.state, game.data, BP, 0) == 0


def _chart(data: GameData):  # type: ignore[no-untyped-def]
    from plaza.sim.books import chart

    return chart(data)


def test_the_traceable_share_looks_back_over_its_window() -> None:
    marks = (Mark(11, 900, 100), Mark(23, 900, 300))
    assert traceable_share_bp((), Mark(5, 0, 0), 10) == 0
    assert traceable_share_bp((), Mark(5, 300, 100), 10) == 7500
    assert traceable_share_bp(marks, Mark(100, 900, 900), 10) == BP // 2  # from the start
    assert traceable_share_bp(marks, Mark(131, 900, 900), 10) == 0  # since the first mark


def test_a_trace_takes_part_of_a_business_with_a_court_record(data: GameData) -> None:
    game = group_game(quiet(data))
    before = group_value_cents(game.state)
    out = seize_business(game.state, 1, 2500)
    assert abs(out.seized - before // 4) <= 1
    assert group_value_cents(out.state) == before - out.seized
    assert sum(ln.amount for e in out.entries for ln in e.lines) == 0
    record = out.state.sub(Books).court_records[-1]
    assert (record.kind, record.target, record.amount_cents) == ("business", 1, out.seized)


def test_traces_land_in_play_and_repeat_for_a_seed(data: GameData) -> None:
    leg = data.balance.legitimacy
    sure = with_legitimacy(quiet(data), trace=leg.trace.model_copy(update={"base_bp": BP}))

    def run() -> Game:
        game = group_game(sure)
        marked = replace(group(game), trace_chance_bp=BP)
        game.state = game.state.with_sub(marked)
        return played(game, 1)

    a, b = run(), run()
    assert group(a).trace_cents > 0 and group(a) == group(b)
    hit = group(a).business(1)
    assert hit is not None and hit.clean_months == 0 and hit.reset_cause == "trace"
    assert value_of(a, FRONTS) + value_of(a, ASSETS) == group_value_cents(a.state)


def test_a_seized_front_takes_its_levels_with_it(calm: GameData) -> None:
    game = group_game(calm)
    out = seize(game.state, game.balances, "front", 1, 0, calm)
    game.state = out.state
    from simcore.kernel.ledger import apply_entries

    game.balances = apply_entries(game.balances, out.entries, _chart(calm))
    game.month()
    assert not group(game).businesses and value_of(game, ASSETS) == 0


# --- the exit (criteria 3, 5 and 6) ---------------------------------------------------------------


def _poor(game: Game) -> None:
    b = group(game).business(1)
    assert b is not None
    game.state = game.state.with_sub(group(game).put(replace(b, levels=())))


def _young(game: Game) -> None:
    b = group(game).business(1)
    assert b is not None
    game.state = game.state.with_sub(group(game).put(replace(b, clean_months=10)))


def _hot(game: Game) -> None:
    game.state = game.state.with_sub(replace(game.state.sub(Heat), org_bp=5000))


def _case(game: Game) -> None:
    leader_case(game, discovered=True)


BREAKS: dict[str, Callable[[Game], None]] = {
    "wealth": _poor,
    "clean_years": _young,
    "heat": _hot,
    "case": _case,
}


@pytest.mark.parametrize("key", list(BREAKS))
def test_each_condition_alone_blocks_a_declaration(calm: GameData, key: str) -> None:
    game = group_game(calm)
    assert broken(game.state, calm) == ()
    BREAKS[key](game)
    assert broken(game.state, calm) == (key,)
    refuse(game, DeclareExit(), "not yet met")


@pytest.mark.parametrize("key", list(BREAKS))
def test_each_condition_alone_fails_a_review(calm: GameData, key: str) -> None:
    from plaza.sim.legitimacy.month import _Month, _review

    game = group_game(calm)
    assert game.attempt(DeclareExit())
    BREAKS[key](game)
    m = _Month(game.state, [], [])
    _review(m, calm)
    after = m.state.sub(Legitimacy)
    assert not after.in_review and after.attempts[-1].causes == (key,)
    assert after.wait_until == game.state.turn + 1 + calm.balance.legitimacy.wait_months
    game.state = m.state
    refuse(game, DeclareExit(), "too soon")


@pytest.fixture(scope="module")
def cool(calm: GameData) -> GameData:
    """Calm, with audits finding nothing: only the test's own change can fail a review."""
    scrutiny = calm.balance.legitimacy.scrutiny.model_copy(update={"finding_floor_bp": 0})
    return with_legitimacy(calm, scrutiny=scrutiny)


def _review_out(game: Game) -> None:
    """Plays until the review ends, with the sites closed so heat stays low."""
    from plaza.sim.supply_actions import CloseSite
    from plaza.sim.supply_state import Supply

    for site in game.state.sub(Supply).sites:
        game.attempt(CloseSite(site.id))
    assert game.attempt(DeclareExit())
    while group(game).in_review and game.active:
        game.month()


def test_a_clean_review_ends_the_campaign_as_a_lawful_exit(cool: GameData) -> None:
    game = group_game(cool)
    start = game.state.turn
    _review_out(game)
    assert game.state.meta.status == LAWFUL_EXIT, group(game).attempts
    assert group(game).exit_turn == start + cool.balance.legitimacy.review_months - 1
    from plaza.sim.state import SaveInfo

    assert game.state.sub(SaveInfo).ended_turn == group(game).exit_turn
    with pytest.raises(SimError):
        game.advance()
    refuse(game, ContinueDynasty(), "the game is over")
    result = exit_result(game.state, cool, game.balances)
    assert result.wealth_retained_cents == wealth_retained_cents(game.state, game.balances)
    assert {x.label for x in result.left_behind} >= {"Dirty cash", "Members", "Plazas"}


def test_a_hidden_case_shows_nowhere_and_fails_the_exit_at_the_end(cool: GameData) -> None:
    game, clean = group_game(cool), group_game(cool)
    leader_case(game, discovered=False)
    assert legitimacy_view(game.state, cool, game.balances) == legitimacy_view(
        clean.state, cool, clean.balances
    )
    from plaza.sim.legitimacy.views import SUBJECTS, explain

    for subject in SUBJECTS:
        assert explain(game.state, cool, subject) == explain(clean.state, cool, subject)
    _review_out(game)
    assert game.active
    assert group(game).attempts[-1].causes == ("hidden_case",)
    assert game.state.sub(Enforcement).case(900).discovered  # type: ignore[union-attr]
    assert broken(game.state, cool)[-1] == "case"


def test_custody_breaks_the_case_condition(calm: GameData) -> None:
    game = group_game(calm)
    enf = game.state.sub(Enforcement)
    game.state = game.state.with_sub(replace(enf, custody_case=77))
    assert conditions(game.state, calm)[3].text == "in custody"
    assert broken(game.state, calm) == ("case",)


def test_a_deposed_player_cannot_act_and_a_review_ends(calm: GameData) -> None:
    game = group_game(calm)
    game.attempt(DeclareExit())
    game.state = game.state.with_sub(replace(game.state.sub(Council), standing="holder"))
    refuse(game, WithdrawExit(), "act only on your own plaza")
    game.month()
    assert group(game).attempts[-1].causes == ("leader",)


def test_a_withdrawn_exit_may_be_declared_again(calm: GameData) -> None:
    game = group_game(calm)
    refuse(game, WithdrawExit(), "under review")
    game.attempt(DeclareExit())
    refuse(game, DeclareExit(), "already under review")
    assert game.attempt(WithdrawExit()) and game.attempt(DeclareExit())
    assert [a.outcome for a in group(game).attempts] == ["withdrawn"]


def test_a_review_open_at_the_campaigns_end_is_unfinished(cool: GameData) -> None:
    from plaza.sim.state import SaveInfo

    game = group_game(cool)
    game.attempt(DeclareExit())
    info = game.state.sub(SaveInfo)
    game.state = game.state.with_sub(replace(info, campaign_turns=3))
    played(game, 3)
    assert game.state.meta.status == CAMPAIGN_COMPLETE


# --- the score (criterion 7) ----------------------------------------------------------------------


def test_the_score_sums_its_parts_and_waits_for_the_end(cool: GameData) -> None:
    game = group_game(cool)
    with pytest.raises(SimError):
        final_score(game.state, cool, game.balances)
    s = score(game.state, cool, game.balances)
    assert s.total == sum(x.points for x in s.lines) and len(s.lines) == 7
    assert all(0 <= x.points <= x.cap for x in s.lines)


def test_wealth_retained_and_the_last_case(calm: GameData) -> None:
    game = played(group_game(calm), 4)
    assert months_since_last_case(game.state) == 4  # none known: the whole campaign
    leader_case(game, discovered=False)
    assert months_since_last_case(game.state) == 4  # an unknown case tells nothing
    leader_case(game, discovered=True)
    assert months_since_last_case(game.state) == 0
    held = wealth_retained_cents(game.state, game.balances)
    game.attempt(PayLeader(1000))
    assert wealth_retained_cents(game.state, game.balances) == held
    game.attempt(PayBack(1000))
    assert account_balance(game.balances, 1, "C1300_leader_account") == 0


def test_no_simulation_module_reads_the_score() -> None:
    from pathlib import Path

    import plaza.sim as sim

    root = Path(sim.__file__).parent
    readers = {
        p.name
        for p in root.rglob("*.py")
        if "legitimacy.score" in p.read_text(encoding="utf-8") and p.name != "score.py"
    }
    assert readers == {"views.py"}

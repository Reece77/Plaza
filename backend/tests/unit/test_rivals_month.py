"""PL-M7a sub-tasks 3-11: `RivalHolding` through `run_areas`; the rivals' month and its
entries; each December action; shared demand and saturation; tolls both ways; poaching and
defection; the market pull; rival candidates and cases; and the Explain lines that name
rivals."""

from __future__ import annotations

from dataclasses import replace

import pytest
from simcore.kernel.ledger import apply_entries

from plaza.sim import rivals_ai
from plaza.sim.agency import candidates
from plaza.sim.agency_state import Enforcement
from plaza.sim.books import chart
from plaza.sim.data_models import GameData
from plaza.sim.holders import holder_of
from plaza.sim.logistics import rival_toll_parts, route_terms, toll_cents
from plaza.sim.logistics_state import Logistics
from plaza.sim.members import Members
from plaza.sim.rivals import close_rivals_month, rivals_month
from plaza.sim.rivals_ai import _run, council_agrees
from plaza.sim.rivals_cases import rival_action, rival_outcome
from plaza.sim.rivals_data import BP
from plaza.sim.rivals_holdings import control_target_bp, holdings_month, rival_pressure
from plaza.sim.rivals_market import market_pull, share_demand, shown_share_bp
from plaza.sim.rivals_state import Holding, Rival, Rivals
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.streams import rng_factory
from plaza.sim.territory_state import Territory
from plaza.sim.territory_views import explain_control
from tests.support import opening_balances, play, started


def _first(state) -> Rival:  # type: ignore[no-untyped-def]
    return state.sub(Rivals).active()[0]


def _put(state, rival: Rival):  # type: ignore[no-untyped-def]
    return state.with_sub(state.sub(Rivals).put(rival))


# --- holdings (sub-task 3) -------------------------------------------------------------------


def test_holdings_drift_toward_their_target_through_run_areas(data: GameData) -> None:
    state = started(data)
    rival = _first(state)
    low = rival.put_holding(replace(rival.holdings[0], control_bp=0, loyalty_bp=0))
    state = _put(state, low)
    rng = rng_factory(7)
    for turn in range(1, 13):
        state = holdings_month(replace(state, turn=turn), rng, data)
    after = _first(state).holdings[0]
    assert 0 < after.control_bp <= BP and 0 < after.loyalty_bp <= BP
    assert after.control_bp <= control_target_bp(data.balance.rivals, 1.0) + 2000
    # Same seed, same drift.
    again = _put(started(data), low)
    for turn in range(1, 13):
        again = holdings_month(replace(again, turn=turn), rng_factory(7), data)
    assert _first(again).holdings[0] == after


def test_a_rival_next_door_presses_on_the_players_control_target(data: GameData) -> None:
    state = started(data)
    home = state.sub(Territory).home_plaza_id
    home_key = next(p.key for p in data.plazas.plazas if p.id == home)
    keys = {p.key: p.id for p in data.plazas.plazas}
    neighbour = keys[sorted(data.plazas.neighbours()[home_key])[0]]
    rival = _first(state)
    before = explain_control(state, data, home)
    state = _put(state, rival.put_holding(Holding(neighbour, rival.figures[0].person_id, 0)))
    pressure = rival_pressure(state, data)
    assert home in pressure and pressure[home].rival_id == rival.id
    ex = explain_control(state, data, home)
    line = next(x for x in ex.lines if x.label.startswith(f"Pressure from {rival.name}"))
    assert line.value == -pressure[home].bp
    assert sum(x.value for x in ex.lines) == ex.total  # Explain sums to the value shown
    assert ex.total <= before.total


# --- the month and its entries (sub-task 4) ---------------------------------------------------


def test_the_rivals_month_posts_balanced_entries_under_each_rival(data: GameData) -> None:
    played = play(data, 3, 14)
    turn_entries = [e for r in played.results for e in r.ledger_entries]
    rival_ids = {r.id for r in played.state.sub(Rivals).rivals}
    mine = [e for e in turn_entries if e.entity_id in rival_ids]
    assert mine, "rivals post entries"
    for e in mine:
        by_currency: dict[str, int] = {}
        for line in e.lines:
            by_currency[line.currency] = by_currency.get(line.currency, 0) + line.amount
        assert all(v == 0 for v in by_currency.values()), e
        assert e.book in ("dirty", "clean") or e.book.startswith("launder")
    summaries = [e for e in mine if e.memo == "The month's business"]
    assert {e.entity_id for e in summaries} == rival_ids
    # Every rival's month leaves pools non-negative and its offer and pending cleared.
    for r in played.state.sub(Rivals).rivals:
        assert all(p.members >= 0 for p in r.pools)
        assert r.pending == ()


def test_close_posts_one_summary_entry_and_resets_pending(data: GameData) -> None:
    state = started(data)
    rival = _first(state).add_pending("D4000_sales", 500_000).add_pending("D5000_payroll", 200_000)
    state, entries = close_rivals_month(_put(state, rival), data)
    (entry,) = [e for e in entries if e.entity_id == rival.id]
    assert {(line.account, line.amount) for line in entry.lines} == {
        ("D4000_sales", -500_000),
        ("D5000_payroll", 200_000),
        ("D1000_cash", 300_000),
    }
    assert _first(state).pending == ()
    assert _first(state).last_profit_cents == 300_000


# --- the AI's actions (sub-tasks 5 and 9) ------------------------------------------------------


def test_informing_keeps_the_intel_cap(data: GameData) -> None:
    """PL-M10: an informing rival's intel stops at `informants.intel_max_bp`, like every source,
    and intel already above the cap is not lowered."""
    cap = data.balance.agency.informants.intel_max_bp
    state = replace(started(data), turn=11)
    rival = _first(state)
    other = state.sub(Rivals).active()[1]
    state = _put(state, replace(other, heat_bp=7000))
    for start, want in ((cap - 1, cap), (cap, cap), (cap + 500, cap + 500)):
        enf = state.sub(Enforcement).put_intel("rival", other.id, start)
        out = _run(state.with_sub(enf), rng_factory(7), data, rival.id, "inform")
        assert out.sub(Enforcement).intel_on("rival", other.id) == want


@pytest.mark.parametrize("action", ["expand", "go_quiet", "launder", "inform"])
def test_each_action_runs_sets_its_cooldown_and_writes_news(data: GameData, action: str) -> None:
    state = replace(started(data), turn=11)
    rival = _first(state)
    other = state.sub(Rivals).active()[1]
    state = _put(state, replace(other, heat_bp=7000))  # someone to inform on: severe heat
    before = len(state.sub(Rivals).news)
    out = _run(state, rng_factory(7), data, rival.id, action)
    after = out.sub(Rivals).rival(rival.id)
    assert after is not None
    assert after.cooldown(action) > 11
    assert len(out.sub(Rivals).news) == before + 1
    if action == "expand":
        claim = [h for h in after.holdings if h.claim]
        assert len(claim) == 1 and holder_of(out, claim[0].plaza_id) != rival.id
    if action == "go_quiet":
        assert after.quiet_until > 11
    if action == "launder":
        assert after.launder_until > 11
    if action == "inform":
        enf = out.sub(Enforcement)
        assert (
            enf.intel_on("organisation", PLAYER_ORG_ID)
            + sum(enf.intel_on("rival", r.id) for r in out.sub(Rivals).rivals)
            == data.balance.rivals.inform.intel_bp
        )


def test_december_decisions_go_to_world_news_and_history(data: GameData) -> None:
    played = play(data, 3, 13)
    rivals = played.state.sub(Rivals)
    december = [m for m in rivals.news if m.turn == 11]
    assert december
    history = [h for h in rivals.history if h.year == 2006]
    assert {h.org_id for h in history} == {PLAYER_ORG_ID} | {r.id for r in rivals.rivals}


def _confident(state, rival: Rival, confidence: float):  # type: ignore[no-untyped-def]
    members = tuple(replace(m, confidence=confidence) for m in rival.body.members)
    return _put(state, replace(rival, body=replace(rival.body, members=members)))


def test_expanding_goes_to_the_rivals_council_and_moves_its_motion_counter(
    data: GameData,
) -> None:
    state = replace(started(data), turn=11)
    rival = _first(state)
    first = state.sub(Rivals).next_motion_id
    sure, agreed = council_agrees(_confident(state, rival, 100.0), rng_factory(7), data, rival.id)
    assert agreed and sure.sub(Rivals).next_motion_id == first + 1
    again, agreed_again = council_agrees(sure, rng_factory(7), data, rival.id)
    assert agreed_again and again.sub(Rivals).next_motion_id == first + 2
    doubt, refused = council_agrees(_confident(state, rival, 0.0), rng_factory(7), data, rival.id)
    assert not refused and doubt.sub(Rivals).next_motion_id == first + 1
    assert council_agrees(sure, rng_factory(7), data, rival.id) == (again, True)  # seeded


# --- markets (sub-task 6) ------------------------------------------------------------------------


def test_demand_is_shared_pro_rata_and_unchanged_without_rivals() -> None:
    assert share_demand(30, (), 100) == (30, {})
    assert share_demand(130, (), 100) == (100, {})
    sold, theirs = share_demand(100, ((101, 100),), 100)
    assert sold + sum(theirs.values()) == 100 and sold == 50
    sold, theirs = share_demand(10, ((101, 20), (102, 30)), 100)
    assert (sold, theirs) == (10, {101: 20, 102: 30})
    sold, theirs = share_demand(1, ((101, 1), (102, 1)), 2)  # largest remainder, to the lower id
    assert sold + sum(theirs.values()) == 2


def test_the_rivals_share_is_shown_in_five_percent_steps() -> None:
    assert shown_share_bp(0, 0) == 0
    assert shown_share_bp(41, 100) == 4000
    assert shown_share_bp(43, 100) == 4500
    assert all(shown_share_bp(n, 97) % 500 == 0 for n in range(98))


def test_rivals_supply_lowers_the_players_price(data: GameData) -> None:
    from plaza.sim.supply_state import Supply
    from tests.support import rivals_disabled

    on = play(data, 3, 6).state.sub(Supply)
    off = play(rivals_disabled(data), 3, 6).state.sub(Supply)
    p_on = [m.price_cents for m in on.markets if m.product == "cannabis" and m.sold_lots]
    p_off = [m.price_cents for m in off.markets if m.product == "cannabis" and m.sold_lots]
    assert p_on and p_off and sum(p_on) / len(p_on) < sum(p_off) / len(p_off)


# --- tolls (sub-task 7) ------------------------------------------------------------------------


def test_the_players_route_through_a_rival_plaza_pays_that_rival(data: GameData) -> None:
    state = started(data)
    route = state.sub(Logistics).routes[0] if state.sub(Logistics).routes else None
    route_id = route.route_id if route else data.routes.routes[0].id
    path = data.routes.route(route_id).path  # type: ignore[union-attr]
    keys = {p.key: p.id for p in data.plazas.plazas}
    middle = next(k for k in path[1:] if holder_of(state, keys[k]) != PLAYER_ORG_ID)
    rival = _first(state)
    state = _put(state, rival.put_holding(Holding(keys[middle], rival.figures[0].person_id, 0)))
    terms = route_terms(state, data, route_id)
    parts = rival_toll_parts(data, terms, 1_000_000)
    factor = data.rivals.personality(rival.personality).toll_factor_bp
    assert (rival.id, 1_000_000 * data.balance.logistics.toll_bp * factor // BP**2) in parts
    assert toll_cents(data, terms, 1_000_000) >= sum(c for _r, c in parts)


def test_a_rivals_route_through_the_players_plaza_pays_the_player(data: GameData) -> None:
    from plaza.sim.rivals import _route_tolls

    state = started(data)
    home = state.sub(Territory).home_plaza_id
    home_key = next(p.key for p in data.plazas.plazas if p.id == home)
    route = next(r for r in data.routes.routes if home_key in r.path)
    rival = replace(_first(state), routes=(route.id,), offered=(("cannabis", 100),))
    state, entries = _route_tolls(_put(state, rival), data, rival.id)
    mine = [e for e in entries if e.entity_id == PLAYER_ORG_ID]
    assert mine and all(e.book == "dirty" for e in mine)
    line = next(x for e in mine for x in e.lines if x.account == "D4200_tolls_received")
    assert dict(line.dims)["route"] == str(route.id) and line.amount < 0
    assert dict(_first(state).pending).get("D5200_logistics", 0) > 0
    apply_entries(opening_balances(data), entries, chart(data))  # balances in the chart


# --- poaching and the market pull (sub-task 8) -------------------------------------------------


def test_an_accepted_approach_is_a_defection_with_intel(
    data: GameData, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(rivals_ai, "poach_chance_bp", lambda *_a: BP)
    state = started(data)
    rival = _first(state)
    members_before = rival.members
    approached = rivals_ai.poach_targets(state, data, data.balance.rivals.poach.per_year)
    assert approached and PLAYER_ORG_ID not in approached
    out = rivals_ai.poach(state, rng_factory(7), data, rival.id)
    after = out.sub(Rivals).rival(rival.id)
    assert after is not None and after.members == members_before + len(approached)
    jobs = {e.person_id: e for e in out.sub(Members).employments}
    assert all(jobs[p].end_reason == "defected" for p in approached)
    assert after.intel_on(PLAYER_ORG_ID) >= 0
    assert any(m.action == "poach" for m in out.sub(Rivals).news)


def test_a_refused_approach_changes_no_one(data: GameData, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(rivals_ai, "poach_chance_bp", lambda *_a: 0)
    state = started(data)
    out = rivals_ai.poach(state, rng_factory(7), data, _first(state).id)
    assert out.sub(Members) == state.sub(Members)


def test_rivals_recruiting_raises_the_market_pull(data: GameData) -> None:
    state = started(data)
    assert market_pull(state, data) == 1.0
    state = _put(state, replace(_first(state), recruiting_turn=state.turn))
    assert market_pull(state, data) == 1.0 + data.balance.rivals.poach.market_pull_bp / BP


# --- the agency (sub-task 11) --------------------------------------------------------------------


def test_every_active_rival_is_an_agency_candidate(data: GameData) -> None:
    state = started(data)
    rows = [c for c in candidates(state, data) if c.kind == "rival"]
    assert [c.target_id for c in rows] == [r.id for r in state.sub(Rivals).active()]


def test_a_case_on_a_rival_arrests_raids_and_seizes(data: GameData) -> None:
    state = started(data)
    rival = _first(state)
    balances = opening_balances(data)
    state2, entries = rival_action(state, data, balances, rival.id, equipment=True)
    after = state2.sub(Rivals).rival(rival.id)
    assert after is not None and entries == ()
    assert after.members == rival.members - data.balance.agency.outcomes.org_arrests
    top = max(n for _p, n in rival.capacity)
    assert max(n for _p, n in after.capacity) < top
    assert state2.sub(Rivals).news[-1].action == "raided"
    seeded = dict(balances)
    seeded[(rival.id, "D1000_cash", "USD")] = 1_000_000
    state3, seized = rival_outcome(state2, data, seeded, rival.id, "convicted")
    (entry,) = [e for e in seized if e.book == "dirty"]
    assert entry.entity_id == rival.id and entry.book == "dirty"
    share = data.balance.agency.outcomes.conviction_dirty_bp
    assert {(x.account, x.amount) for x in entry.lines} == {
        ("D5500_losses", 1_000_000 * share // BP),
        ("D1000_cash", -1_000_000 * share // BP),
    }
    assert state3.sub(Rivals).news[-1].action == "convicted"
    _, none = rival_outcome(state2, data, seeded, rival.id, "acquitted")
    assert none == ()


def test_a_rival_month_runs_with_rivals_disabled_as_nothing(data: GameData) -> None:
    from tests.support import rivals_disabled

    off = rivals_disabled(data)
    state = started(off)
    out = rivals_month(state, rng_factory(7), off, {})
    assert out.state is state and out.entries == ()

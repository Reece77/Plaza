"""PL-M14: regions beyond the northern corridor (ADR PL-0015): their data, the flow of one not
entered, trading through one, and entry."""

from __future__ import annotations

import copy
from dataclasses import replace
from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError
from simcore.kernel.errors import SimError
from simcore.kernel.ledger import apply_entries
from simcore.org.models import OrgState
from simcore.state import CoreState, sub_digests

from plaza.db import saves
from plaza.sim import logistics as logistics_module
from plaza.sim.books import chart
from plaza.sim.conflict import open_war, strength
from plaza.sim.conflict_actions import AnswerAlliance
from plaza.sim.conflict_state import Conflict
from plaza.sim.conflict_views import explain_strength
from plaza.sim.corridor_politics import alliance_offers_month, landed_offer, projection_bp
from plaza.sim.corridors import (
    ENTERED,
    TRADING,
    UNENTERED,
    ally_toll_bp,
    enter_region,
    flow_month,
    ground,
    live_data,
    presence_bp,
    region_status,
)
from plaza.sim.corridors_data import BP, CorridorsFile, join_problems
from plaza.sim.corridors_state import Corridors
from plaza.sim.data_models import GameData
from plaza.sim.imports_state import Imports, Offer
from plaza.sim.logistics import FLOW, new_route, plaza_status, route_terms
from plaza.sim.logistics_state import Logistics
from plaza.sim.members import LEADER_ID, Members
from plaza.sim.org_actions import CreateUnit, MoveMember
from plaza.sim.rivals_state import PRODUCER, REGIONAL, Rival, Rivals
from plaza.sim.seizure_odds import seizure_factors
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.streams import rng_factory
from plaza.sim.territory import new_claim
from plaza.sim.territory_actions import AssignUnit
from plaza.sim.territory_state import Territory
from tests.support import Game, make_save, play, started

RAW = Path(__file__).resolve().parents[2] / "plaza" / "data" / "corridors.yaml"
ANDEAN, PACIFIC, CARIBBEAN = 2, 3, 4
CORRIDORS = (ANDEAN, PACIFIC, CARIBBEAN)
MARKETS = (5, 6, 7)  # PL-M14b: US Midwest, US East, Europe


def _pid(data: GameData, key: str) -> int:
    plaza = data.world.plaza(key)
    assert plaza is not None
    return plaza.id


def holding(state: CoreState, data: GameData, key: str) -> CoreState:
    """The state with the player holding one more plaza (test only), taken from any rival."""
    pid = _pid(data, key)
    rivals = state.sub(Rivals)
    for r in rivals.rivals:
        rivals = rivals.put(r.drop_holding(pid))
    hold = replace(new_claim(data, pid, state.turn), claim=False, control_bp=8000, loyalty_bp=6000)
    return state.with_sub(rivals).with_sub(state.sub(Territory).put(hold))


def at_the_coast(data: GameData, seed: int = 7) -> tuple[Game, int]:
    """A game with a crew, holding Mazatlán, next to the Pacific region's Manzanillo."""
    game = Game(data, seed)
    game.state = holding(game.state, data, "mazatlan")
    game.act(CreateUnit("crew", "Coast crew"))
    unit = max(u.id for u in game.state.sub(OrgState).entity_units(PLAYER_ORG_ID))
    crew = [p for p in game.state.sub(Members).active_ids(PLAYER_ORG_ID) if p != LEADER_ID]
    game.act(MoveMember(crew[-1], unit))
    return game, unit


# --- the data -----------------------------------------------------------------------------------


def test_the_world_map_and_v1s_live_map(data: GameData) -> None:
    assert len(data.plazas.plazas) == 24 and data.live(frozenset()) is data
    assert [p.id for p in data.world.plazas] == list(range(1, 57))
    pacific = data.live(frozenset({PACIFIC}))
    assert len(pacific.plazas.plazas) == 30 and data.live(frozenset({PACIFIC})) is pacific
    assert len(data.plazas.plazas) == 24
    assert set(pacific.people.area_keys) == {p.key for p in pacific.plazas.plazas}


def test_a_region_joins_only_the_live_map_it_is_on(data: GameData) -> None:
    mazatlan, manzanillo = _pid(data, "mazatlan"), _pid(data, "manzanillo")
    assert manzanillo in data.regions.neighbours(mazatlan)
    assert "manzanillo" not in data.plazas.neighbours()["mazatlan"]
    assert "manzanillo" in data.live(frozenset({PACIFIC})).plazas.neighbours()["mazatlan"]


@pytest.mark.parametrize(
    "change",
    [
        lambda d: d["regions"][1].update(id=9),
        lambda d: d["regions"][1].pop("flow"),
        lambda d: d["regions"][1]["flow"]["holders"][0].update(home="manzanillo"),
        lambda d: d["regions"][1]["flow"]["holders"][0].update(home="cauca_narino"),
        lambda d: d["regions"][1]["flow"]["holders"][0].update(share_bp=9000),
        lambda d: d["regions"][1]["flow"]["producers"][0].update(home="chapare"),
        lambda d: d["regions"][1]["edges"].append({"a": "callao", "b": "manzanillo"}),
        lambda d: d["regions"][2]["flow"]["presence"].update(base_bp=0),
        lambda d: d["regions"][2].update(extra=1),
    ],
)
def test_bad_regions_are_refused(change: object) -> None:
    raw = copy.deepcopy(yaml.safe_load(RAW.read_text(encoding="utf-8")))
    CorridorsFile.model_validate(raw)
    change(raw)  # type: ignore[operator]
    with pytest.raises(ValidationError):
        CorridorsFile.model_validate(raw)


def test_a_sea_join_needs_two_ports(data: GameData) -> None:
    raw = yaml.safe_load(RAW.read_text(encoding="utf-8"))
    base = data._set.section("plazas", type(data.plazas))
    assert join_problems(base, CorridorsFile.model_validate(raw)) == []
    raw["joins"].append({"a": "chapare", "b": "manzanillo", "by": "sea"})
    assert join_problems(base, CorridorsFile.model_validate(raw))


# --- unentered ----------------------------------------------------------------------------------


def test_new_game_starts_a_flow_per_region(data: GameData) -> None:
    state = started(data)
    c = state.sub(Corridors)
    assert c.started and [f.region_id for f in c.flows] == [*CORRIDORS, *MARKETS]
    names = [h.name for f in c.flows for h in f.holders] + [
        r.name for r in state.sub(Rivals).rivals
    ]
    assert len(set(names)) == len(names)
    assert live_data(state, data) is data
    for region in (*CORRIDORS, *MARKETS):
        assert region_status(state, data, region) == UNENTERED


def test_flows_are_seeded_and_bounded(data: GameData) -> None:
    a, b = (play(data, 5, 24).state.sub(Corridors) for _ in range(2))
    assert a == b
    assert a != play(data, 6, 24).state.sub(Corridors)
    state, rng = started(data), rng_factory(3)
    lo, hi = data.balance.corridors.flow.traffic_range_bp
    for turn in range(240):
        state = replace(state, turn=turn)
        state = flow_month(state, rng, data)
        for f in state.sub(Corridors).flows:
            assert lo <= f.traffic_bp <= hi
            assert sum(h.share_bp for h in f.holders) <= BP
            assert all(h.share_bp > 0 for h in f.holders)


def test_an_older_save_starts_its_flows_next_month(data: GameData) -> None:
    want = play(data, 7, 1).state
    old = play(data, 7, 1, start=lambda s: s.with_sub(Corridors())).state
    assert sub_digests(old) == sub_digests(want)


def _open_route(state: CoreState, data: GameData, route_id: int) -> CoreState:
    logistics = state.sub(Logistics)
    routes = (*logistics.routes, new_route(data, route_id, state.turn))
    return state.with_sub(
        replace(logistics, routes=tuple(sorted(routes, key=lambda r: r.route_id)))
    )


def test_trading_through_a_region_pays_its_tolls(data: GameData) -> None:
    state = _open_route(started(data), data, 10)
    assert region_status(state, data, PACIFIC) == TRADING
    assert region_status(state, data, ANDEAN) == UNENTERED
    assert plaza_status(state, data, "manzanillo") == FLOW
    # stock waiting at the head paid its toll when it landed: the route's own tolls start after
    assert "manzanillo" not in {k for k, _r, _f in route_terms(state, data, 10).rival_tolls}
    tolls = logistics_module._rival_tolls(state, data, (("manzanillo", FLOW),))
    assert tolls == (("manzanillo", 0, 12_000),)
    busy = tuple(
        replace(f, traffic_bp=12_000) if f.region_id == PACIFIC else f
        for f in state.sub(Corridors).flows
    )
    state = state.with_sub(replace(state.sub(Corridors), flows=busy))
    tolls = logistics_module._rival_tolls(state, data, (("manzanillo", FLOW),))
    assert tolls == (("manzanillo", 0, 14_400),)


def test_presence_scales_the_seizure_odds(data: GameData) -> None:
    state = started(data)
    for route in data.routes.routes:
        assert seizure_factors(state, data, route.id, 1000, "cocaine").presence == BP
    pacific = (_pid(data, "manzanillo"),)
    assert presence_bp(state, data, pacific) == 8500
    late = replace(state, turn=240)  # January 2026: the last year known
    assert presence_bp(late, data, pacific) > 8500
    mixed = presence_bp(state, data, (*pacific, _pid(data, "mazatlan")))
    assert mixed == (8500 + BP) // 2


# --- entry --------------------------------------------------------------------------------------


def test_the_first_attack_enters_the_region(data: GameData) -> None:
    game, unit = at_the_coast(data)
    before = game.state
    flow = before.sub(Corridors).flow(PACIFIC)
    assert flow is not None
    game.act(AssignUnit(unit, _pid(data, "manzanillo")))
    state = game.state
    assert region_status(state, data, PACIFIC) == ENTERED
    assert state.sub(Corridors).entered == ((PACIFIC, state.turn),)
    assert state.sub(Corridors).flow(PACIFIC) is None
    new = [r for r in state.sub(Rivals).rivals if r.kind == REGIONAL]
    assert [r.name for r in new] == [h.name for h in flow.holders]
    old = {r.id: r for r in before.sub(Rivals).rivals}
    assert all(state.sub(Rivals).rival(i) == r for i, r in old.items())
    region = data.corridors.region(PACIFIC)
    assert region is not None
    assert [tuple(sorted(r.held_ids())) for r in new] == [
        tuple(sorted(g)) for g in ground(region, flow)
    ]
    assert all(not r.capacity for r in new)
    game.advance(24)


def test_a_refused_claim_enters_nothing(data: GameData) -> None:
    game, unit = at_the_coast(data)
    before = game.state
    for key in ("cartagena", "guayaquil"):  # not next to a plaza held
        with pytest.raises(SimError):
            game.act(AssignUnit(unit, _pid(data, key)))
        assert game.state is before
    with pytest.raises(SimError):
        game.act(AssignUnit(9999, _pid(data, "manzanillo")))
    assert game.state is before


def everything_entered(data: GameData, seed: int = 7, turn_play: int = 0) -> Game:
    game = Game(data, seed)
    if turn_play:
        game.advance(turn_play)
    for region in data.corridors.regions[1:]:
        state, entries, _log = enter_region(game.state, game.rng, data, region.id)
        game.state = state
        game.balances = apply_entries(game.balances, entries, chart(data))
    return game


def test_entry_gives_every_holder_ground_and_no_one_two(data: GameData) -> None:
    game = everything_entered(data)
    rivals = game.state.sub(Rivals)
    held = [p for r in rivals.rivals for p in r.held_ids()]
    assert len(held) == len(set(held))
    producers = [r for r in rivals.rivals if r.kind == PRODUCER]
    assert [r.ordinal for r in producers] == [1, 2, 3]
    region = data.corridors.region(ANDEAN)
    assert region is not None and region.flow is not None
    country = {p.id: p.country for p in region.plazas}
    names = {p.id: p.name for p in game.state.sub(Imports).producers}
    for r, terms in zip(producers, region.flow.producers, strict=True):
        assert {country[p] for p in r.held_ids()} == {terms.country}
        assert r.name == names[r.ordinal]


def test_a_game_with_every_region_entered_plays_on(data: GameData) -> None:
    game = everything_entered(data)
    game.advance(60)
    everyone = game.state.sub(Members).people
    keys = {p.key for p in data.world.plazas}
    assert all({k for k, _v in p.familiarity.items} == keys for p in everyone)
    assert game.state.sub(Corridors).flows == ()
    again = everything_entered(data)
    again.advance(60)
    assert sub_digests(game.state) == sub_digests(again.state)


def test_entry_is_the_same_whichever_order(data: GameData) -> None:
    """A region's own rivals depend on its own keyed draws only, not on the others' entry."""
    a, b = Game(data), Game(data)
    for order, g in (((PACIFIC, CARIBBEAN), a), ((CARIBBEAN, PACIFIC), b)):
        for r in order:
            g.state, _e, _l = enter_region(g.state, g.rng, data, r)

    def seen(g: Game) -> dict[str, object]:
        rivals = [r for r in g.state.sub(Rivals).rivals if r.kind == REGIONAL]
        return {r.name: (r.personality, tuple(f.name for f in r.figures), r.pools) for r in rivals}

    assert seen(a) == seen(b)


def test_a_save_keeps_its_regions(data: GameData, save_dir: Path) -> None:
    path = make_save(save_dir, data)
    fresh, _ = saves.read_state(path)
    assert [f.region_id for f in fresh.sub(Corridors).flows] == [*CORRIDORS, *MARKETS]

    def enter(_session: object, state: CoreState) -> CoreState:
        return holding(state, data, "mazatlan")

    saves.update_state(path, enter)
    saves.run_action(path, data, CreateUnit("crew", "Coast crew"))
    state, _ = saves.read_state(path)
    unit = max(u.id for u in state.sub(OrgState).entity_units(PLAYER_ORG_ID))
    crew = [p for p in state.sub(Members).active_ids(PLAYER_ORG_ID) if p != LEADER_ID]
    saves.run_action(path, data, MoveMember(crew[-1], unit))
    out = saves.run_action(path, data, AssignUnit(unit, _pid(data, "manzanillo")))
    back, _ = saves.read_state(path)
    assert sub_digests(back) == sub_digests(out.state)
    assert back.sub(Corridors).entered_ids() == {PACIFIC}
    for _ in range(3):
        saves.run_turn(path, data)
    back, _ = saves.read_state(path)
    assert back.turn == 3
    assert [f.region_id for f in back.sub(Corridors).flows] == [
        ANDEAN,
        CARIBBEAN,
        *MARKETS,
    ]


# --- politics across regions --------------------------------------------------------------------


def _producer(state: CoreState, ordinal: int) -> Rival:
    return next(r for r in state.sub(Rivals).rivals if r.kind == PRODUCER and r.ordinal == ordinal)


def test_a_producers_supply_follows_its_ground_after_entry_only(data: GameData) -> None:
    before = started(data)
    producer = before.sub(Imports).producers[0]
    offer = Offer(producer.id, 1, 20, 6000, 50_000)
    assert landed_offer(before, data, producer, offer) is offer
    state = everything_entered(data).state
    assert landed_offer(state, data, producer, offer) == offer  # every district held, 2006
    later = replace(offer, turn=17 * 12)  # January 2023: Colombia's index is 173 (dossier 3.1)
    grown = landed_offer(state, data, producer, later)
    assert grown is not None and grown.lots == 20 * 173 // 100

    rival = _producer(state, 1)
    half = state.with_sub(state.sub(Rivals).put(rival.drop_holding(_pid(data, "catatumbo"))))
    less = landed_offer(half, data, producer, offer)
    assert less is not None and less.lots == 10

    landless = replace(rival, holdings=())
    gone = state.with_sub(state.sub(Rivals).put(landless))
    assert landed_offer(gone, data, producer, offer) is None
    other = gone.sub(Imports).producers[1]
    more = landed_offer(gone, data, other, replace(offer, producer_id=other.id))
    assert more is not None and more.lots == 26  # 60% of the first's, shared by the two left


def test_a_producer_attacked_or_hostile_makes_no_offer(data: GameData) -> None:
    state = everything_entered(data).state
    producer, rival = state.sub(Imports).producers[0], _producer(state, 1)
    offer = Offer(producer.id, 1, 20, 6000, 50_000)
    warm = state.with_sub(state.sub(Rivals).put(rival.with_relation(PLAYER_ORG_ID, 50)))
    cheap = landed_offer(warm, data, producer, offer)
    assert cheap is not None and cheap.price_cents == 47_500
    cold = state.with_sub(state.sub(Rivals).put(rival.with_relation(PLAYER_ORG_ID, -40)))
    assert landed_offer(cold, data, producer, offer) is None
    war, _w, _i = open_war(state, data, PLAYER_ORG_ID, rival.id, rival.held_ids()[0])
    assert landed_offer(war, data, producer, offer) is None


def test_projection_counts_members_less_far_from_home(data: GameData) -> None:
    game, unit = at_the_coast(data)
    manzanillo = _pid(data, "manzanillo")
    assert projection_bp(game.state, data, PLAYER_ORG_ID, manzanillo) == BP  # nothing entered
    game.act(AssignUnit(unit, manzanillo))
    state = game.state
    assert projection_bp(state, data, PLAYER_ORG_ID, _pid(data, "mazatlan")) == BP
    assert projection_bp(state, data, PLAYER_ORG_ID, manzanillo) == 8500  # holds Mazatlán
    inland = state.with_sub(state.sub(Territory).drop(_pid(data, "mazatlan")))
    assert projection_bp(inland, data, PLAYER_ORG_ID, manzanillo) == 6000
    war = state.sub(Conflict).war_over(manzanillo)
    assert war is not None
    s = strength(state, data, war, "attacker", manzanillo)
    assert s.projection_bp == 8500
    assert s.members_term == pytest.approx(sum(m.value for m in s.members) * 0.85)
    explained = explain_strength(state, data, war.id, manzanillo)
    assert any("home region" in line.label for line in explained.lines)
    assert sum(line.value for line in explained.lines) == explained.base
    game.advance(12)  # the war runs, and control moves


def _offered(data: GameData) -> tuple[Game, int]:
    """Every region entered, and a rival whose relation is high enough to offer."""
    game = everything_entered(data)
    rivals = game.state.sub(Rivals)
    for r in rivals.active():
        rivals = rivals.put(r.with_relation(PLAYER_ORG_ID, 60))
    game.state = game.state.with_sub(rivals)
    for turn in range(0, 240, 12):
        state = replace(game.state, turn=turn)
        state, logs = alliance_offers_month(state, game.rng, data)
        if logs:
            game.state = state
            return game, state.sub(Corridors).offers[0].rival_id
    raise AssertionError("no rival offered in 20 Januaries")


@pytest.mark.parametrize("accept", [True, False])
def test_an_offer_of_alliance_is_answered(data: GameData, accept: bool) -> None:
    game, rival_id = _offered(data)
    game.act(AnswerAlliance(rival_id, accept))
    allied = game.state.sub(Conflict).allied(PLAYER_ORG_ID, rival_id)
    assert (allied is not None) == accept
    assert game.state.sub(Corridors).offer_from(rival_id) is None
    with pytest.raises(SimError):
        game.act(AnswerAlliance(rival_id, True))
    full = ally_toll_bp(game.state, data, rival_id, 10_000)
    assert full == (5000 if accept else 10_000)


def test_an_offer_of_alliance_lapses(data: GameData) -> None:
    game, rival_id = _offered(data)
    state = game.state
    offer = state.sub(Corridors).offer_from(rival_id)
    assert offer is not None
    kept, logs = alliance_offers_month(replace(state, turn=offer.until_turn), game.rng, data)
    assert kept.sub(Corridors).offer_from(rival_id) is not None and not logs
    late, logs = alliance_offers_month(replace(state, turn=offer.until_turn + 1), game.rng, data)
    assert late.sub(Corridors).offers == ()
    assert {i.template for i in logs} == {"alliance_offer_lapsed"}


def test_no_rival_offers_an_alliance_before_an_entry(data: GameData) -> None:
    state = started(data)
    rivals = state.sub(Rivals)
    for r in rivals.active():
        rivals = rivals.put(r.with_relation(PLAYER_ORG_ID, 100))
    state = state.with_sub(rivals)
    for turn in range(0, 120, 12):
        out, logs = alliance_offers_month(replace(state, turn=turn), rng_factory(7), data)
        assert not logs and not out.sub(Corridors).offers

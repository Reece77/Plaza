"""PL-M7c sub-tasks 4-6 and 14: producers, offers, buying, delivery, payment, lateness,
refusal, import stock and onward loading, tolls, and the draws that must not move."""

from __future__ import annotations

from dataclasses import replace

import pytest
from simcore.kernel.ledger import apply_entries
from simcore.state import CoreState

from plaza.sim.actions import apply_action
from plaza.sim.books import chart
from plaza.sim.data_models import GameData
from plaza.sim.decisions import Decisions
from plaza.sim.errors import ImportRuleError, ProducerNotFoundError
from plaza.sim.imports import (
    generate_producers,
    imports_month,
    lane_terms,
    refuses,
)
from plaza.sim.imports_actions import BuyImport
from plaza.sim.imports_state import ImportConsignment, Imports, Offer, Payable
from plaza.sim.logistics import route_terms
from plaza.sim.logistics_state import Logistics
from plaza.sim.rivals_state import Rivals
from plaza.sim.setup import new_game
from plaza.sim.streams import OWN_ROWS, rng_factory
from plaza.sim.supply_state import Supply
from plaza.sim.territory_state import Territory
from plaza.sim.turn import advance_turn
from tests.support import opening_balances, rivals_disabled, started

NOGALES = 13
MAZATLAN = 2
AGUA_PRIETA = 14
BIG = 10**12  # tunable-exempt: dirty cash that covers any toll in a test


def _imports_disabled(data: GameData) -> GameData:
    from simcore.data import DataSet

    imports = data.balance.imports.model_copy(update={"enabled": False})
    balance = data.balance.model_copy(update={"imports": imports})
    sections = dict(data._set._sections)
    sections["balance"] = balance
    return GameData(DataSet(sections))  # type: ignore[arg-type]


def _offer_state(state: CoreState, lots: int = 40, price: int = 100_000) -> CoreState:
    """Every producer offers this month (a fixed offer, for rule tests)."""
    imp = state.sub(Imports)
    offers = tuple(Offer(p.id, state.turn, lots, 6000, price) for p in imp.producers)
    return state.with_sub(replace(imp, offers=offers))


def _hold(state: CoreState, plaza_id: int) -> CoreState:
    terr = state.sub(Territory)
    home = terr.hold(terr.home_plaza_id)
    assert home is not None
    return state.with_sub(terr.put(replace(home, plaza_id=plaza_id, contested=False)))


def _buy(state: CoreState, data: GameData, action: BuyImport, cash: int = BIG) -> CoreState:
    return apply_action(state, action, data, rng_factory(7), 1, cash).state


# --- producers and offers ---------------------------------------------------------------------


def test_new_game_draws_three_producers_with_names_regions_and_first_offers(
    data: GameData,
) -> None:
    imp = started(data).sub(Imports)
    assert imp.started
    assert [p.region for p in imp.producers] == ["Colombia", "Peru", "Bolivia"]
    assert len({p.name for p in imp.producers}) == 3
    terms = data.balance.imports.producers
    for p in imp.producers:
        assert terms.reliability_bp[0] <= p.reliability_bp <= terms.reliability_bp[1]
        assert terms.price_bp[0] <= p.price_bp <= terms.price_bp[1]
    assert all(o.turn == 0 for o in imp.offers)


def test_producers_are_seeded(data: GameData) -> None:
    a = generate_producers(rng_factory(11), data, 0)
    assert a == generate_producers(rng_factory(11), data, 0)
    assert a != generate_producers(rng_factory(12), data, 0)


def test_the_producer_row_is_41() -> None:
    assert OWN_ROWS["producer"] == 41


def test_every_other_sub_state_is_unchanged_at_turn_0_when_producers_exist(
    data: GameData,
) -> None:
    on, off = started(data), _new(_imports_disabled(data))
    for name in on.subs:
        if name not in ("imports", "corridors"):  # PL-M14: the flows name the producers
            assert on.subs[name] == off.subs[name], name


def _new(data: GameData, seed: int = 7) -> CoreState:
    return new_game(
        name=f"s{seed}",
        master_seed=seed,
        org_name="The Organisation",
        leader_name="The Leader",
        background="smuggler",
        scenario_id=data.scenarios.default_scenario,
        difficulty=data.scenarios.default_difficulty,
        ironman=False,
        data=data,
    ).state


def test_offers_do_not_depend_on_play(data: GameData) -> None:
    state = _hold(_offer_state(started(data)), NOGALES)
    bought = _buy(state, data, BuyImport(1, "overland_south", NOGALES))
    balances = opening_balances(data)
    a = imports_month(state, rng_factory(7), data, balances).state.sub(Imports).offers
    b = imports_month(bought, rng_factory(7), data, balances).state.sub(Imports).offers
    assert a == b
    assert all(o.turn == state.turn + 1 for o in a)


def test_a_refusing_producer_makes_no_offer_but_takes_its_draws(data: GameData) -> None:
    state = started(data)
    imp = state.sub(Imports)
    line = data.balance.imports.payment.refuse_late_months
    p1 = replace(imp.producers[0], late_run=line, reliability_bp=10_000)
    state = state.with_sub(imp.put_producer(p1))
    out = imports_month(state, rng_factory(7), data, opening_balances(data)).state
    assert refuses(data, p1)
    assert out.sub(Imports).offer(p1.id, state.turn + 1) is None


# --- buying -------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("action", "error"),
    [
        (BuyImport(9, "overland_south", NOGALES), ProducerNotFoundError),
        (BuyImport(1, "no_lane", NOGALES), ImportRuleError),
        (BuyImport(1, "pacific_maritime", NOGALES), ImportRuleError),  # the lane goes elsewhere
        (BuyImport(1, "overland_south", MAZATLAN), ImportRuleError),
    ],
)
def test_a_refused_purchase_changes_nothing(
    data: GameData, action: BuyImport, error: type[Exception]
) -> None:
    state = _offer_state(started(data))
    with pytest.raises(error):
        _buy(state, data, action)


def test_no_offer_no_purchase(data: GameData) -> None:
    state = started(data)
    state = state.with_sub(replace(state.sub(Imports), offers=()))
    with pytest.raises(ImportRuleError):
        _buy(state, data, BuyImport(1, "overland_south", NOGALES))


def test_one_import_from_a_producer_at_a_time(data: GameData) -> None:
    state = _offer_state(_offer_state(started(data)))
    bought = _buy(state, data, BuyImport(1, "pacific_maritime", MAZATLAN))
    again = bought.with_sub(replace(bought.sub(Imports), offers=state.sub(Imports).offers))
    with pytest.raises(ImportRuleError):
        _buy(again, data, BuyImport(1, "pacific_maritime", MAZATLAN))


def test_a_refusing_producer_sells_nothing(data: GameData) -> None:
    state = _offer_state(started(data))
    imp = state.sub(Imports)
    line = data.balance.imports.payment.refuse_late_months
    state = state.with_sub(imp.put_producer(replace(imp.producers[0], late_run=line)))
    with pytest.raises(ImportRuleError):
        _buy(state, data, BuyImport(1, "overland_south", NOGALES))


def test_the_toll_must_be_covered(data: GameData) -> None:
    state = _offer_state(started(data))
    with pytest.raises(ImportRuleError):
        _buy(state, data, BuyImport(1, "overland_south", NOGALES), cash=0)


def test_a_purchase_is_a_consignment_from_the_logistics_counter(data: GameData) -> None:
    state = _offer_state(started(data))
    counter = state.sub(Logistics).next_shipment_id
    out = _buy(state, data, BuyImport(2, "overland_south", NOGALES))
    imp = out.sub(Imports)
    (c,) = imp.in_transit
    assert c.id == counter and out.sub(Logistics).next_shipment_id == counter + 1
    assert c.lots == 40 and c.price_cents == 100_000 and c.plaza_id == NOGALES
    assert imp.offer(2, state.turn) is None
    assert imp.producer(2).lots_bought == 40  # type: ignore[union-attr]


def test_the_toll_by_plaza_status(data: GameData) -> None:
    lane = data.routes.lane("overland_south")
    assert lane is not None
    toll_bp = data.balance.logistics.toll_bp
    plain = rivals_disabled(data)
    state = started(plain)
    unaligned = lane_terms(state, plain, lane, "nogales")
    assert unaligned.toll_bp == toll_bp and unaligned.toll_rival_id == 0
    held = lane_terms(_hold(state, NOGALES), plain, lane, "nogales")
    assert held.toll_bp == 0 and held.risk_bp < unaligned.risk_bp
    # with rivals, a rival-held plaza takes its personality's toll, paid to it (question 8)
    rival_state = started(data)
    for key in lane.plazas:
        terms = lane_terms(rival_state, data, lane, key)
        if terms.status == "rival":
            rival = rival_state.sub(Rivals).rival(terms.toll_rival_id)
            assert rival is not None
            factor = data.rivals.personality(rival.personality).toll_factor_bp
            assert terms.toll_bp == toll_bp * factor // 10_000


# --- the imports phase --------------------------------------------------------------------------


def _phase(state: CoreState, data: GameData, cash: int = BIG) -> tuple[CoreState, list]:
    """The imports phase alone, with `cash` cents of dirty cash at home."""
    out = imports_month(state, rng_factory(7), data, _with_cash(data, cash))
    return out.state, list(out.entries)


def _with_cash(data: GameData, cents: int) -> dict:  # type: ignore[type-arg]
    from simcore.kernel.ledger import LedgerEntry

    from plaza.sim.books import DIRTY, DIRTY_CASH, DIRTY_EQUITY

    entry = LedgerEntry.transfer(
        turn=0,
        entity_id=1,
        memo="cash",
        debit=DIRTY_CASH,
        credit=DIRTY_EQUITY,
        amount=cents,
        book=DIRTY,
    )
    return dict(apply_entries({}, (entry,), chart(data)))


def _consignment(plaza_id: int, due: int = 0, **kw: object) -> ImportConsignment:
    base = {
        "id": 900,
        "producer_id": 1,
        "lane_id": 103 if plaza_id != MAZATLAN else 101,
        "plaza_id": plaza_id,
        "product": "cocaine",
        "lots": 50,
        "quality_bp": 6000,
        "price_cents": 100_000,
        "departed_turn": -5,
        "due_turn": due,
        "named": False,
        "value_cents": 0,
        "toll_cents": 0,
    }
    base.update(kw)
    return ImportConsignment(**base)  # type: ignore[arg-type]


def _with_transit(state: CoreState, *cs: ImportConsignment) -> CoreState:
    return state.with_sub(replace(state.sub(Imports), in_transit=cs))


def test_lots_arriving_at_a_crossing_wait_there_and_are_owed(data: GameData) -> None:
    state = _with_transit(started(data), _consignment(NOGALES, lost_at_departure=2))
    out, entries = _phase(state, data)
    imp = out.sub(Imports)
    assert imp.stock_at(NOGALES, "cocaine").lots == 48
    assert imp.payables == (Payable(900, 1, 48 * 100_000, data.balance.imports.payment.due_months),)
    owed = [e for e in entries if e.memo == "Import owed"]
    assert len(owed) == 1 and owed[0].lines[0].amount == 48 * 100_000
    assert all(sum(line.amount for line in e.lines) == 0 for e in entries)
    p = imp.producer(1)
    assert p is not None and p.lots_delivered == 48 and p.lots_lost == 2


def test_lots_arriving_at_mazatlan_join_the_home_stock(data: GameData) -> None:
    state = _with_transit(started(data), _consignment(MAZATLAN))
    out, _ = _phase(state, data)
    assert out.sub(Supply).stock_of("cocaine").lots == 50
    assert not out.sub(Imports).stock


def test_a_seized_named_import_is_lost_and_owed_nothing(data: GameData) -> None:
    c = _consignment(NOGALES, named=True, outcome="seized")
    out, entries = _phase(_with_transit(started(data), c), data)
    assert not out.sub(Imports).stock and not out.sub(Imports).payables
    assert not [e for e in entries if e.memo == "Import owed"]


def test_a_delayed_named_import_is_held_back_once(data: GameData) -> None:
    c = _consignment(NOGALES, named=True, outcome="delayed")
    out, _ = _phase(_with_transit(started(data), c), data)
    (held,) = out.sub(Imports).in_transit
    assert held.delayed and held.due_turn == data.balance.logistics.outcomes.delay_months


def _owing(state: CoreState, cents: int, due: int = 0) -> CoreState:
    imp = state.sub(Imports)
    return state.with_sub(replace(imp, payables=(Payable(1, 1, cents, due),)))


def test_money_due_is_paid_in_full_when_cash_covers_it(data: GameData) -> None:
    out, entries = _phase(_owing(started(data), 5_000_000), data, cash=6_000_000)
    assert not out.sub(Imports).payables
    paid = [e for e in entries if e.memo == "Producer paid"]
    assert paid and paid[0].lines[0].account == "D2000_owed_to_suppliers"
    assert out.sub(Imports).producer(1).months_on_time == 1  # type: ignore[union-attr]


def test_a_bill_is_paid_whole_or_not_at_all_oldest_first(data: GameData) -> None:
    """Two bills due: the cash covers the older one only, so it is paid whole, the newer one
    stays owed whole, and the producer has a late month."""
    state = _owing(started(data), 3_000_000)
    imp = state.sub(Imports)
    old = imp.payables[0]
    newer = replace(old, consignment_id=old.consignment_id + 1, cents=2_500_000)
    state = state.with_sub(replace(imp, payables=(old, newer)))
    out, entries = _phase(state, data, cash=4_000_000)
    left = out.sub(Imports).payables
    assert [x.cents for x in left] == [2_500_000]
    paid = [e for e in entries if e.memo == "Producer paid"]
    assert len(paid) == 1 and paid[0].lines[0].amount == 3_000_000
    p = out.sub(Imports).producer(1)
    assert p is not None and p.months_late == 1 and p.late_run == 1


def test_money_due_is_not_paid_in_part(data: GameData) -> None:
    out, entries = _phase(_owing(started(data), 5_000_000), data, cash=4_000_000)
    p = out.sub(Imports).producer(1)
    assert p is not None and p.months_late == 1 and p.late_run == 1
    assert p.late_bp == data.balance.imports.payment.late_price_bp
    assert out.sub(Imports).payables[0].cents == 5_000_000
    assert not [e for e in entries if e.memo == "Producer paid"]


def test_late_months_bring_refusal_until_paid(data: GameData) -> None:
    state = _owing(started(data), 5_000_000)
    line = data.balance.imports.payment.refuse_late_months
    for _ in range(line):
        state, _ = _phase(state, data, cash=0)
    p = state.sub(Imports).producer(1)
    assert p is not None and refuses(data, p) and p.refused_turn == state.turn
    state, _ = _phase(state, data, cash=10**9)
    p = state.sub(Imports).producer(1)
    assert p is not None and not refuses(data, p) and p.late_run == 0


def test_the_late_step_decays(data: GameData) -> None:
    state = started(data)
    imp = state.sub(Imports)
    state = state.with_sub(imp.put_producer(replace(imp.producers[0], late_bp=1000)))
    out, _ = _phase(state, data)
    decay = data.balance.imports.payment.late_decay_bp
    assert out.sub(Imports).producer(1).late_bp == 1000 * (10_000 - decay) // 10_000  # type: ignore[union-attr]


def test_a_toll_to_a_rival_is_posted_in_the_departure_month(data: GameData) -> None:
    c = _consignment(NOGALES, departed_turn=0, due=1, toll_cents=12_345, toll_rival_id=1)
    _out, entries = _phase(_with_transit(started(data), c), data)
    tolls = [e for e in entries if e.memo == "Import toll"]
    assert len(tolls) == 1 and tolls[0].lines[0].amount == 12_345


# --- onward from a crossing ------------------------------------------------------------------


def test_routes_through_a_crossing_load_its_import_stock_first(data: GameData) -> None:
    state = started(data)
    imp = state.sub(Imports).add_stock(NOGALES, "cocaine", 30, 6000)
    state = state.with_sub(imp)
    rng = rng_factory(7)
    out = advance_turn(state, Decisions(), rng, data, opening_balances(data)).new_state
    assert out.sub(Imports).stock_at(NOGALES, "cocaine").lots == 0
    shipped, _cost = out.sub(Logistics).month.shipped("cocaine")
    assert shipped == 30


def test_terms_from_a_crossing_count_only_the_plazas_after_it(data: GameData) -> None:
    state = started(data)
    whole = route_terms(state, data, 1)
    rdef = data.routes.route(1)
    assert rdef is not None
    idx = rdef.path.index("nogales")
    part = route_terms(state, data, 1, idx)
    assert len(part.hops) == len(rdef.path) - 1 - idx
    assert "nogales" not in dict(part.statuses)
    assert part.hop_cents < whole.hop_cents and not part.smuggler


def test_the_whole_turn_balances_with_imports(data: GameData) -> None:
    state = _with_transit(_offer_state(started(data)), _consignment(NOGALES))
    result = advance_turn(state, Decisions(), rng_factory(7), data, opening_balances(data))
    for entry in result.ledger_entries:
        assert sum(line.amount for line in entry.lines) == 0
    assert apply_entries({}, result.ledger_entries, chart(data)) is not None

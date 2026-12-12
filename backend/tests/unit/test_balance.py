"""PL-M9c: the budget planner, the players on it and the package's place.

Unit: each tier in its order, a want granted only within the growth budget, shedding in its
order, the position read from shown values only (every hidden field of a played game changed
gives the same position); the players never import anything the game does not let a player
see, and nothing in the game imports them; each strategy is deterministic (seed 1, 24 months,
twice).
"""

from __future__ import annotations

import ast
import dataclasses
from pathlib import Path

import pytest
from simcore_testing.purity import find_violations

from plaza.balance.game import Game
from plaza.balance.planner import SHED_ORDER, Policy, Position, Want, plan, position_of
from plaza.balance.players import AgencyAggressive, ImportsPlayer
from plaza.balance.readings import GameReading
from plaza.balance.strategies import STRATEGIES
from plaza.sim.data_models import GameData

PLAZA = Path(__file__).resolve().parents[2] / "plaza"
BALANCE = PLAZA / "balance"
POLICY = Policy(buffer_months=2, reserve_months=3)


def _position(dirty: int = 100_000, **kw: int) -> Position:
    base = {"pay_owed": 0, "pay_bill": 10_000, "bills_due": 5_000, "other_costs": 5_000}
    base.update(kw)
    return Position(dirty_cash=dirty, **base)


def test_tiers_come_in_order_and_growth_is_what_is_left() -> None:
    b = plan(_position(), (), POLICY, (Want("lab", 20_000, 1_000),))
    assert (b.pay, b.bills) == (10_000, 10_000)
    assert b.reserves == 20_000 + 2 * 1_000
    assert b.buffer == (2 - 1) * (10_000 + 5_000)
    assert b.growth == 100_000 - 10_000 - 10_000 - 22_000 - 15_000
    assert b.shed == ()


def test_pay_owed_counts_before_bills_and_short_cash_sheds_in_order() -> None:
    b = plan(_position(19_999, pay_owed=0), (Want("hire", 0, 1),), POLICY)
    assert b.granted == () and b.shed == SHED_ORDER
    assert SHED_ORDER == ("war_spending", "plaza_spending", "laundering", "offers")
    owed = plan(_position(25_000, pay_owed=6_000), (Want("hire", 0, 1),), POLICY)
    assert owed.pay == 16_000 and owed.shed == SHED_ORDER  # 16,000 + 10,000 > 25,000


def test_a_want_is_granted_only_within_the_growth_left() -> None:
    growth = 100_000 - 20_000 - 15_000  # 65,000
    wants = (
        Want("big", 60_000, 3_000),  # 66,000: over
        Want("site", 40_000, 2_000),  # 44,000: granted, 21,000 left
        Want("hire", 0, 10_000),  # 20,000: granted, 1,000 left
        Want("front", 2_000, 0),  # over what is left
        Want("free", 0, 0),
    )
    b = plan(_position(), wants, POLICY)
    assert b.growth == growth
    assert b.granted == ("site", "hire", "free")


def test_reserves_come_before_growth() -> None:
    want = (Want("site", 40_000, 0),)
    assert plan(_position(), want, POLICY).grants("site")
    assert not plan(_position(), want, POLICY, (Want("lab", 30_000, 0),)).grants("site")


def _scrambled(obj: object) -> object:
    """`obj` with every hidden field (SC-0008) changed, through dataclasses and tuples."""
    from simcore.kernel.hidden import hidden_names

    if isinstance(obj, tuple):
        return tuple(_scrambled(x) for x in obj)
    if not dataclasses.is_dataclass(obj) or isinstance(obj, type):
        return obj
    hidden = hidden_names(type(obj))
    changes: dict[str, object] = {}
    for f in dataclasses.fields(obj):
        value = getattr(obj, f.name)
        if f.name not in hidden:
            new = _scrambled(value)
            if new is not value:
                changes[f.name] = new
        elif isinstance(value, bool):
            changes[f.name] = not value
        elif isinstance(value, int):
            changes[f.name] = value + 7_777
        elif isinstance(value, float):
            changes[f.name] = value + 3.3
        elif isinstance(value, str):
            changes[f.name] = value + "?"
    return dataclasses.replace(obj, **changes) if changes else obj  # type: ignore[type-var]


@pytest.mark.parametrize("player", [ImportsPlayer, AgencyAggressive])
def test_the_position_reads_no_hidden_value(player: type[Game], data: GameData) -> None:
    game = player(data, 1)
    for _ in range(24):
        game.month()
    state = game.state
    before = position_of(state, game.balances, data)
    other = state
    changed = 0
    for sub in state.subs.values():
        new = _scrambled(sub)
        changed += new != sub
        other = other.with_sub(new)
    assert changed, "a played game has hidden values"
    assert position_of(other, game.balances, data) == before
    assert before.pay_bill > 0 and before.other_costs > 0


def _imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text())
    out: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            out.add(node.module)
        elif isinstance(node, ast.Import):
            out.update(a.name for a in node.names)
    return out


def test_nothing_in_the_game_imports_the_players() -> None:
    for path in PLAZA.rglob("*.py"):
        if BALANCE in path.parents:
            continue
        assert not any(m.startswith("plaza.balance") for m in _imports(path)), path


def test_the_players_are_pure() -> None:
    """The players and readings are as pure as the sim (no clock, files, network or unseeded
    draws); only the runner (`calibrate.py`) writes files and reads the clock."""
    banned = ("plaza.db", "plaza.api", "plaza.llm", "plaza.config", "simcore_db", "simcore_llm")
    for name in ("game.py", "planner.py", "players.py", "strategies.py", "readings.py"):
        assert find_violations(BALANCE / name, BALANCE, banned) == [], name


@pytest.mark.parametrize("name", sorted(STRATEGIES))
def test_each_strategy_is_deterministic(name: str, data: GameData) -> None:
    def run() -> tuple[object, ...]:
        game = STRATEGIES[name](data, 1)
        for _ in range(24):
            game.month()
        return game.state, game.balances, tuple(game.actions)

    first, second = run(), run()
    assert first == second


def test_a_run_of_insolvent_months_is_classed_by_its_cause() -> None:
    r = GameReading("x", 1, 10)
    r.insolvent = [10, 11, 12, 30, 31, 32, 33, 50, 51, 52, 70, 71]
    r.losses = [(8, "raid")]
    r.granted = [(28, "hire:5")]
    assert r.failures() == [(10, 3, "shock"), (30, 4, "growth"), (50, 3, "running loss")]
    assert r.longest_insolvent_run == 4


def test_the_frozen_logistics_player_plays_pl_m3c_s_game(data: GameData) -> None:
    """Decision 2: PL-M3c's guard keeps its player; `plaza.balance`'s copy plays the same game
    as `tests.logistics_reference.ReferenceGame` under the guard's switches."""
    from plaza.balance.players import FrozenLogistics
    from tests.logistics_reference import ReferenceGame
    from tests.support import agency_disabled, events_disabled, rivals_disabled

    d = events_disabled(rivals_disabled(agency_disabled(data)))
    old, new = ReferenceGame(d, 2), FrozenLogistics(d, 2)
    for _ in range(36):
        old.month()
        new.month()
    assert new.state.with_meta(name="x") == old.state.with_meta(name="x")  # the name differs
    assert new.balances == old.balances

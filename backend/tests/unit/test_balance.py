"""PL-M9c: the budget planner, the players on it and the package's place.

Unit: each tier in its order, a want granted only within the growth budget, shedding in its
order, the position read from shown values only (every hidden field of a played game changed
gives the same position); the players never import anything the game does not let a player
see, and nothing in the game imports them; each strategy is deterministic (seed 1, 24 months,
twice).
"""

from __future__ import annotations

import ast
import contextlib
import dataclasses
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from simcore.kernel.errors import SimError
from simcore_testing.purity import find_violations

from plaza.balance.game import Game
from plaza.balance.planner import SHED_ORDER, Policy, Position, Want, plan, position_of
from plaza.balance.players import AgencyAggressive, ImportsPlayer
from plaza.balance.readings import GameReading
from plaza.balance.strategies import STRATEGIES
from plaza.sim.data_models import GameData
from plaza.sim.supply_actions import SetCut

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
    for name in (
        "game.py",
        "planner.py",
        "players.py",
        "frozen.py",
        "strategies.py",
        "readings.py",
    ):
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


def _cuts(level: str) -> Callable[[Any], None]:
    """`tests.quality_reference.sales_by_year`'s move before each month."""

    def move(game: Any) -> None:
        for p in game.data.products.products:
            for m in game.data.markets.markets:
                with contextlib.suppress(SimError):
                    game.state = game._act(game.state, SetCut(m.key, p.key, level))

    return move


def _frozen_pairs() -> list[tuple[str, str, str, tuple[str, ...], int, str | None]]:
    """(original in tests/, port in plaza.balance.frozen, switches off, months, cut)."""
    a_r_e = ("agency", "rivals", "events")
    a_c_e = ("agency", "conflict", "events")
    return [
        ("logistics_reference.ReferenceGame", "FrozenLogistics", a_r_e, 36, None),
        ("agency_reference.CautiousGame", "FrozenIdle", ("events",), 36, None),
        ("agency_reference.AggressiveGame", "FrozenAggressive", ("events",), 36, None),
        ("rivals_reference.PassiveGame", "FrozenPassive", ("events",), 36, None),
        ("rivals_reference.WarlordGame", "FrozenWarlord", ("events",), 36, None),
        ("rivals_reference.WarlordGame", "FrozenWarlord", (), 36, None),
        ("imports_reference.ImportsGame", "FrozenImports", a_c_e, 90, None),
        ("imports_reference.ImportsGame", "FrozenHeavyCut", a_c_e, 48, "heavy"),
    ]


@pytest.mark.parametrize(("original", "port", "off", "months", "cut"), _frozen_pairs())
def test_each_frozen_player_plays_its_original_s_game(
    data: GameData, original: str, port: str, off: tuple[str, ...], months: int, cut: str | None
) -> None:
    """Decisions 2 and 4: the earlier guards keep their players; each port in
    `plaza.balance.frozen` plays the same game as its original in `tests/`."""
    import importlib

    from plaza.balance import frozen
    from plaza.balance.switches import switched_off

    module, name = original.split(".")
    old_cls = getattr(importlib.import_module(f"tests.{module}"), name)
    new_cls = getattr(frozen, port)
    d = switched_off(data, off)
    old, new = old_cls(d, 2), new_cls(d, 2)
    before = _cuts(cut) if cut else (lambda _game: None)
    for _ in range(months):
        before(old)
        old.month()
        new.month()
    assert new.state.with_meta(name="x") == old.state.with_meta(name="x")  # the name differs
    assert new.balances == old.balances
    if port == "FrozenWarlord":
        assert (new.war_id, new.proposals) == (old.war_id, old.proposals)


def test_the_nightly_guard_names_each_guarded_row_that_misses(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """PL-M10 sub-task 18: `--guard` fails on a guarded row that misses, not on a known miss."""
    from plaza.balance import targets

    ids = {t.id for t in targets.TARGETS}
    assert ids >= targets.GUARDED
    monkeypatch.setattr(targets, "GUARDED", frozenset({"T-M10-1", "T-M10-2"}))
    verdicts: dict[str, dict[str, object]] = {
        "T-M10-1": {"reading": "40/40", "verdict": "met"},
        "T-M10-2": {"reading": "30/40", "verdict": "miss"},
        "T-M8-1": {"reading": "1 breach", "verdict": "miss"},  # not guarded: a reading
    }
    assert targets.guard_failures(verdicts) == ["T-M10-2: 30/40 (miss; met at PL-M10's merge)"]
    del verdicts["T-M10-2"]  # a guarded row the run did not read fails too
    assert len(targets.guard_failures(verdicts)) == 1


def test_a_trap_line_on_five_seeds_of_any_strategy_is_a_miss(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """T-M10-4: 36 of 40 for each strategy (its PL-M20 bound of 35 ended with phase 2)."""
    from plaza.balance import targets

    monkeypatch.setattr(targets, "MARGIN_LINES", ())
    monkeypatch.setattr(targets, "_of", lambda _rs, _key: [None] * 40)
    monkeypatch.setattr(targets, "_count", lambda rows, _ok: (next(hits), len(rows)))
    for worst, verdict in ((36, "met"), (35, "miss")):
        hits = iter([40, 40, worst, 40, 40])
        assert targets._no_trap_all({})[1] == verdict
    hits = iter([35, 40, 40, 40, 40])
    assert targets._no_trap_all({})[1] == "miss"


def test_named_shipments_are_judged_on_players_that_stay_solvent(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """PL-M20 question 8: T-M3c-1 on the solvent logistics player, whatever the frozen one reads;
    T-M3c-2 on the aggressive and warlord strategies, each in the band."""
    from plaza.balance import targets

    by: dict[str, dict[int, tuple[float, int]]] = {}
    monkeypatch.setattr(targets, "_named", lambda _rs, key: by.get(key, {}))
    by["m3c"] = {2: (1.5, 100)}
    assert targets._m3c_stage2({})[1] == "miss"  # the solvent player has no month at stage 2
    for mean, verdict in ((0.9, "miss"), (1.1, "met"), (2.1, "miss")):
        by["m3c/solvent"] = {2: (mean, 100)}
        assert targets._m3c_stage2({})[1] == verdict
    a, w = targets.STAGE_3_PLAYERS
    by[a] = {3: (4.7, 100)}
    assert targets._m3c_stage3({})[1] == "miss"  # the warlord reaches no stage 3
    for mean, verdict in ((2.9, "miss"), (4.8, "met"), (5.1, "miss")):
        by[w] = {3: (mean, 100)}
        assert targets._m3c_stage3({})[1] == verdict


def test_a_bounded_known_miss_passes_the_guard_only_down_to_its_bound(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """PL-M10c: T-M9c-1 is within noise, bounded at its reading; the guard fails a reading
    beyond a bound. PL-M20: T-M11-1 is a known miss down to 1.03x until sub-task 19."""
    from plaza.balance import targets

    for worst, verdict in (
        (2, "met"),
        (3, targets.WITHIN_NOISE),
        (4, "miss"),
    ):
        monkeypatch.setattr(targets, "_failures", lambda _rs, _p, w=worst: ("x", w))
        assert targets._solvency({}) == ("x", verdict)
    monkeypatch.setattr(targets, "_of", lambda _rs, key: [SimpleNamespace(survived=True)] * 40)
    for net, verdict in ((10_500, "met"), (10_300, targets.KNOWN_MISS), (10_290, "miss")):
        medians = iter([net, 10_000, 0])  # the researcher's, cautious's, and research spending
        monkeypatch.setattr(targets, "_median", lambda _rows, _what, m=medians: next(m))
        assert targets._m11_pays({})[1] == verdict
    monkeypatch.setattr(targets, "GUARDED", frozenset({"T-M11-1", "T-M9c-1"}))
    verdicts: dict[str, dict[str, object]] = {
        "T-M11-1": {"reading": "1.03x", "verdict": targets.KNOWN_MISS},
        "T-M9c-1": {"reading": "3 seeds", "verdict": targets.WITHIN_NOISE},
    }
    assert targets.guard_failures(verdicts) == []
    verdicts["T-M11-1"]["verdict"] = "miss"
    assert len(targets.guard_failures(verdicts)) == 1

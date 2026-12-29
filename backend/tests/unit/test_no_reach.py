"""No reach, no change (PL-M16 sub-task 2; acceptance criterion 3). With no reach bought, every
sub-state but `influence`, the ledger balances and the month's log lines equal `main`'s before
PL-M16 (`b501301`): `tests/fixtures/no_reach.json` holds each game's row (the sub-digests, a books
digest and a log digest) hashed at each year's end and at its last month. PL-M11 re-recorded it
for rivals' research (CHANGELOG.md); with that research off, the record is unchanged. PL-M14b's
price walk moves every game from January 2026, so the games are played with it switched off, and
one is played with it on up to then. PL-M20's strategies rebuild from January 2017 and appoint
plaza holders, changes to the players and not to the game, so they are played without them and the
record stays as it was.

The default suite plays the empty game on seeds 1-3 and the cautious strategy on seed 1, for
360 months; the nightly plays the five strategies on seeds 1-3 as well. A later milestone that
changes any result re-records it with `--update-no-reach` and the reason in CHANGELOG.md, as
the state cache is.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pytest
from simcore.kernel.ledger import LedgerBalances, apply_entries
from simcore.kernel.log import LogItem
from simcore.state import CoreState, sub_digests

from plaza.balance.strategies import STRATEGIES
from plaza.sim.books import chart
from plaza.sim.data_models import GameData
from plaza.sim.decisions import Decisions
from plaza.sim.influence_state import Influence
from plaza.sim.setup import new_game
from plaza.sim.streams import rng_factory
from plaza.sim.turn import advance_turn
from tests.support import prices_still

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "no_reach.json"
MONTHS = 360
FAST = ("empty/1", "empty/2", "empty/3", "cautious/1")


def _h(x: object) -> str:
    return hashlib.sha256(json.dumps(x, sort_keys=True, default=str).encode()).hexdigest()[:16]


def _row(
    state: CoreState, balances: LedgerBalances, logs: tuple[LogItem, ...], subs: list[str]
) -> str:
    digests = sub_digests(state)
    row = {
        "turn": state.turn,
        "status": state.meta.status,
        "subs": {k: digests[k] for k in subs},
        "books": _h(sorted([list(k), v] for k, v in balances.items())),
        "log": _h([(i.kind, i.template, list(i.params), i.link_kind, i.entity_id) for i in logs]),
    }
    return _h(row)


def play_rows(data: GameData, game: str, subs: list[str]) -> tuple[int, dict[str, str]]:
    """(months played, the row hash at each year's end and the last month)."""
    name, seed = game.split("/")
    rows: list[tuple[int, str]] = []
    if name == "empty":
        g = new_game(
            name="e",
            master_seed=int(seed),
            org_name="The Organisation",
            leader_name="The Leader",
            background="smuggler",
            scenario_id=data.scenarios.default_scenario,
            difficulty=data.scenarios.default_difficulty,
            ironman=False,
            data=data,
        )
        state, rng = g.state, rng_factory(int(seed))
        balances = apply_entries({}, g.ledger_entries, chart(data))
        for _ in range(MONTHS):
            if state.meta.status != "active":
                break
            r = advance_turn(state, Decisions(), rng, data, balances)
            state, balances = r.new_state, dict(r.balances)
            assert not state.sub(Influence).lines
            rows.append((state.turn, _row(state, balances, r.log_items, subs)))
    else:
        player: Any = STRATEGIES[name](data, int(seed))
        # PL-M20's changes to the players are off: the record tests the engine
        player.LONG_GAME = player.HOLDERS_FROM = MONTHS
        player.FIRST_HIRE = 0
        for _ in range(MONTHS):
            if not player.active:
                break
            r = player.month()
            assert not player.state.sub(Influence).lines  # the scripted players buy no reach
            rows.append((player.state.turn, _row(player.state, player.balances, r.log_items, subs)))
    out = {str(t): h for i, (t, h) in enumerate(rows) if i % 12 == 11 or i == len(rows) - 1}
    return len(rows), out


def _check(data: GameData, games: tuple[str, ...], request: pytest.FixtureRequest) -> None:
    recorded: dict[str, Any] = json.loads(FIXTURE.read_text(encoding="utf-8"))
    for game in games:
        want = recorded["games"][game]
        months, rows = play_rows(prices_still(data), game, want["subs"])
        if request.config.getoption("--update-no-reach"):
            recorded["games"][game] = {**want, "months": months, "rows": rows}
            continue
        first = next((t for t in want["rows"] if rows.get(t) != want["rows"][t]), None)
        assert first is None, f"{game}: differs from main by turn {first}"
        assert months == want["months"], game
    if request.config.getoption("--update-no-reach"):
        FIXTURE.write_text(json.dumps(recorded, indent=1, sort_keys=True) + "\n", "utf-8")


@pytest.mark.parametrize("game", FAST)
def test_no_reach_no_change(data: GameData, game: str, request: pytest.FixtureRequest) -> None:
    _check(data, (game,), request)


def test_the_price_walk_changes_nothing_before_2026(data: GameData) -> None:
    want = json.loads(FIXTURE.read_text(encoding="utf-8"))["games"]["empty/1"]
    _months, rows = play_rows(data, "empty/1", want["subs"])
    known = [t for t in want["rows"] if int(t) <= 240]
    assert len(known) == 20 and all(rows[t] == want["rows"][t] for t in known)


NIGHTLY = tuple(
    f"{name}/{seed}"
    for name in ("cautious", "aggressive", "launderer", "warlord", "importer")
    for seed in (1, 2, 3)
    if f"{name}/{seed}" not in FAST
)


@pytest.mark.nightly
@pytest.mark.parametrize("game", NIGHTLY)
def test_no_reach_no_change_strategies(
    data: GameData, game: str, request: pytest.FixtureRequest
) -> None:
    _check(data, (game,), request)

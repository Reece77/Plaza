"""The v1 window holds still (PL-M13, rule 1 of its brief): the state digest and every
sub-state's digest of each December from 2006 to 2016 (turns 11 to 131), seeds 1-3, in the
pure sim, recorded at `main` `3b58fe9` (Plaza v1.0.0) in tests/fixtures/v1_window.json.

History after 2016 and the seeded years must not reach back into v1's eleven years. Re-record
with `uv run pytest tests/unit/test_v1_window.py --update-v1-window` only for a change meant to
move v1, with the reason in CHANGELOG.md."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from simcore.state import state_digest, sub_digests

from plaza.sim.data_models import GameData
from tests.support import play

WINDOW = Path(__file__).resolve().parents[1] / "fixtures" / "v1_window.json"
SEEDS = (1, 2, 3)
DECEMBERS = tuple(range(11, 132, 12))  # tunable-exempt: December 2006 to December 2016


def decembers(data: GameData, seed: int) -> dict[str, object]:
    played = play(data, seed, DECEMBERS[-1] + 1, to_the_end=True)
    out: dict[str, object] = {}
    for t in DECEMBERS:
        if t < len(played.results):
            state = played.results[t].new_state
            out[str(t)] = {"digest": state_digest(state), "subs": dict(sub_digests(state))}
    return out


def test_v1_window_unchanged(data: GameData, request: pytest.FixtureRequest) -> None:
    got = {str(seed): decembers(data, seed) for seed in SEEDS}
    if request.config.getoption("--update-v1-window"):
        WINDOW.write_text(json.dumps(got, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    assert WINDOW.is_file(), "no v1 window: run with --update-v1-window"
    assert json.loads(WINDOW.read_text(encoding="utf-8")) == got

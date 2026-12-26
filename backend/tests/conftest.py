from __future__ import annotations

import json
import os
from collections.abc import Iterable, Mapping
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parent.parent
REPO_DIR = BACKEND_DIR.parent
DATA_DIR = BACKEND_DIR / "plaza" / "data"

# Never call the Anthropic API in tests (CLAUDE.md section 10).
os.environ["PLAZA_LLM_ADAPTER"] = "mock"
os.environ.pop("ANTHROPIC_API_KEY", None)
os.environ.setdefault("PLAZA_SQLITE_SYNC", "OFF")
# PL-M3a.1: every turn and action from a kept state also reads the save and compares
# (plaza.db.live); the timing tests turn it off.
os.environ.setdefault("PLAZA_STATE_CACHE_CHECK", "1")

from plaza.loader import load_game_data  # noqa: E402
from plaza.sim.data_models import GameData  # noqa: E402


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--update-state-cache",
        action="store_true",
        default=False,
        help="Re-record tests/fixtures/state_cache.json (record the reason in CHANGELOG.md)",
    )
    parser.addoption(
        "--update-v1-window",
        action="store_true",
        default=False,
        help="Re-record tests/fixtures/v1_window.json (record the reason in CHANGELOG.md)",
    )
    parser.addoption(
        "--update-no-reach",
        action="store_true",
        default=False,
        help="Re-record tests/fixtures/no_reach.json (PL-M16; record the reason in CHANGELOG.md)",
    )

    # PL-M19c: CI's `check (tests K/N)` jobs (docs/ci.md).
    parser.addoption(
        "--shard",
        metavar="K/N",
        default=None,
        help="Run the Kth of N parts of the selected tests, split by tests/durations.json",
    )
    parser.addoption(
        "--durations-out",
        metavar="FILE",
        default=None,
        help="Write each test's seconds (setup, call and teardown) to this JSON file",
    )


DURATIONS_FILE = BACKEND_DIR / "tests" / "durations.json"
SELECTED = pytest.StashKey[list[str]]()  # what was selected, before `--shard` took its part


def split(nodeids: Iterable[str], seconds: Mapping[str, float], shards: int) -> list[list[str]]:
    """The tests in `shards` parts: longest first (ties by name), each to the part with the
    least time so far. A test with no recorded time counts as the mean of the others."""
    nodeids = sorted(nodeids)
    known = [seconds[n] for n in nodeids if n in seconds]
    mean = sum(known) / len(known) if known else 1.0
    parts: list[list[str]] = [[] for _ in range(shards)]
    totals = [0.0] * shards
    for n in sorted(nodeids, key=lambda n: (-seconds.get(n, mean), n)):
        k = totals.index(min(totals))
        parts[k].append(n)
        totals[k] += seconds.get(n, mean)
    return parts


class _Durations:
    """Sums each test's reports; under xdist the controller sees every worker's."""

    def __init__(self, out: Path) -> None:
        self.out = out
        self.seconds: dict[str, float] = {}

    def pytest_runtest_logreport(self, report: pytest.TestReport) -> None:
        self.seconds[report.nodeid] = self.seconds.get(report.nodeid, 0.0) + report.duration

    def pytest_sessionfinish(self) -> None:
        rounded = {n: round(s, 2) for n, s in sorted(self.seconds.items())}
        self.out.write_text(json.dumps(rounded, indent=0) + "\n", encoding="utf-8")


def pytest_configure(config: pytest.Config) -> None:
    out = config.getoption("--durations-out")
    if out and not hasattr(config, "workerinput"):
        config.pluginmanager.register(_Durations(Path(out)))


@pytest.hookimpl(trylast=True)  # after `-m` has taken its tests out
def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    config.stash[SELECTED] = [i.nodeid for i in items]
    shard = config.getoption("--shard")
    if shard is None:
        return
    k, n = (int(x) for x in shard.split("/"))
    if not 1 <= k <= n:
        raise pytest.UsageError(f"--shard is K/N with 1 <= K <= N, not {shard}")
    seconds = json.loads(DURATIONS_FILE.read_text(encoding="utf-8"))
    mine = set(split(config.stash[SELECTED], seconds, n)[k - 1])
    config.hook.pytest_deselected(items=[i for i in items if i.nodeid not in mine])
    items[:] = [i for i in items if i.nodeid in mine]


@pytest.fixture(scope="session")
def data() -> GameData:
    return load_game_data(DATA_DIR)


@pytest.fixture
def save_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "saves"
    monkeypatch.setenv("PLAZA_SAVE_DIR", str(path))
    from plaza.config import get_settings

    get_settings.cache_clear()
    yield path
    get_settings.cache_clear()

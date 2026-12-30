"""PL-M9a: `tools/practice_save.py --all`, which replaced the Makefile's shell loop (Windows'
make ran it through cmd.exe). A stand-in `build` keeps these fast; the real builds are
`tests/integration/test_practice_saves.py`'s."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

import pytest

import tests.practice as practice
from plaza.db import saves

TOOL = Path(__file__).resolve().parents[3] / "tools" / "practice_save.py"


def _tool() -> ModuleType:
    spec = importlib.util.spec_from_file_location("practice_save_all", TOOL)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _stand_in(
    built: list[tuple[str, str, bool]], fail: str | None = None, error: type | None = None
) -> object:
    real_build = practice.build

    def build(key: str, data: object, save_dir: Path, name: str, *, replace: bool = False):  # type: ignore[no-untyped-def]
        built.append((key, name, replace))
        if key == fail:
            assert error is not None
            raise error(f"{key}: stand-in failure")
        return real_build("pt-start", data, save_dir, name, replace=replace)  # type: ignore[arg-type]

    return build


def test_all_builds_every_scenario_under_its_own_name(
    save_dir: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    built: list[tuple[str, str, bool]] = []
    monkeypatch.setattr(practice, "build", _stand_in(built))
    assert _tool().main(["--all", "--replace", "--save-dir", str(save_dir)]) == 0
    assert built == [(k, k, True) for k in practice.SCENARIOS]
    out = capsys.readouterr().out.splitlines()
    for key in practice.SCENARIOS:
        assert str(saves.save_path(save_dir, key).resolve()) in out
        assert saves.save_path(save_dir, key).exists()


@pytest.mark.parametrize(
    "error", [practice.PositionNotReachedError, saves.SaveExistsError], ids=["missed", "in-use"]
)
def test_all_stops_at_the_first_failure(
    error: type,
    save_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    built: list[tuple[str, str, bool]] = []
    monkeypatch.setattr(practice, "build", _stand_in(built, fail="pt-heat", error=error))
    assert _tool().main(["--all", "--save-dir", str(save_dir)]) == 1
    assert [k for k, _n, _r in built] == ["pt-start", "pt-growth", "pt-heat"]
    out = capsys.readouterr().out
    assert "stopped at pt-heat" in out
    assert saves.save_path(save_dir, "pt-growth").exists()  # the saves already built stay
    assert not saves.save_path(save_dir, "pt-council").exists()


@pytest.mark.parametrize("extra", [["pt-start"], ["pt-start", "x"], ["--list"]])
def test_all_takes_no_scenario_or_name(extra: list[str], save_dir: Path) -> None:
    assert _tool().main(["--all", *extra, "--save-dir", str(save_dir)]) == 2
    assert not save_dir.exists() or not any(save_dir.iterdir())


def test_a_missed_seeds_save_is_removed_only_after_its_backup(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """PL-M20: a seed that misses at a December limit is deleted while the periodic backup may
    still read it, which Windows refuses; the removal waits for it."""
    import threading

    from simcore_db import backup

    path = tmp_path / "missed.plaza.sqlite"
    path.write_bytes(b"save")
    reading, finish = threading.Event(), threading.Event()
    seen: list[bool] = []

    def slow_copy(src: Path, dst: Path) -> Path:
        reading.set()
        finish.wait(10)
        seen.append(src.exists())
        return dst

    monkeypatch.setattr(backup, "_copy", slow_copy)
    backup.periodic_backup_in_background(path, 12, 1, suffix=".plaza.sqlite")
    assert reading.wait(10)
    threading.Timer(0.05, finish.set).start()
    practice._remove(path)
    assert seen == [True] and not path.exists()

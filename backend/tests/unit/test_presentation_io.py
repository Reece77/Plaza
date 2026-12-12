"""PL-M9d sub-tasks 2 and 3: the rival record and the start record in the save, and the
profile file beside the saves."""

from __future__ import annotations

import json
from pathlib import Path

from plaza.db import saves
from plaza.db.presentation_io import STANDARD, read_rival_shown, shown_rivals
from plaza.presentation import profile
from plaza.sim.data_models import GameData
from plaza.sim.rivals_views import RivalRowView, rivals_view
from tests.support import make_save


def test_each_month_keeps_the_rivals_screen_record(save_dir: Path, data: GameData) -> None:
    path = make_save(save_dir, data, seed=3)
    expected = list(shown_rivals(saves.read_state(path)[0], data))
    for _ in range(3):
        result = saves.run_turn(path, data)
        expected += shown_rivals(result.new_state, data)
    with saves.session_for(path) as s:
        got = read_rival_shown(s)
    assert got == expected and {r.turn for r in got} == {0, 1, 2, 3}
    state = saves.read_state(path)[0]
    views = {v.id: v for v in rivals_view(state, data)}
    for r in (r for r in got if r.turn == 3):
        v = views[r.rival_id]
        assert (r.size_band, r.strength_low, r.strength_high, r.plazas) == (
            v.size_band, v.strength.low, v.strength.high, len(v.plazas))  # fmt: skip


def test_the_record_holds_only_view_fields() -> None:
    """Every field is one the Rivals screen's row view carries (SC-0008)."""
    from plaza.db.presentation_io import RivalShown

    extra = {"turn", "rival_id", "plazas", "strength_low", "strength_high"}
    view_fields = set(RivalRowView.__dataclass_fields__) | extra
    assert set(RivalShown.__dataclass_fields__) <= view_fields


def test_a_new_save_records_a_standard_start(save_dir: Path, data: GameData) -> None:
    path = make_save(save_dir, data, seed=11)
    start = saves.save_start(path)
    assert (start.start_id, start.handover_turn, start.seed_asked, start.seed_used) == (
        STANDARD, 0, 11, 11)  # fmt: skip
    assert len(start.token) == 16
    other = saves.save_start(make_save(save_dir, data, slug="u", seed=11))
    assert other.token != start.token  # a new file, a new token


def test_a_save_from_before_presentation_reads_as_standard(save_dir: Path, data: GameData) -> None:
    from sqlalchemy import text

    path = make_save(save_dir, data, seed=5)
    with saves.session_for(path) as s:
        s.execute(text("DELETE FROM save_start"))
        s.commit()
    start = saves.save_start(path)
    assert (start.start_id, start.token, start.seed_used) == (STANDARD, "", 5)


# --- the profile ---------------------------------------------------------------------------------


def test_the_profile_records_a_save_and_its_eligibility(tmp_path: Path) -> None:
    assert profile.first_game(tmp_path)
    profile.record_save(tmp_path, "g", token="abc", start="standard", handover_turn=0, guide=True)
    p = profile.load(tmp_path)
    assert not profile.first_game(tmp_path)
    assert p.eligible("g", "abc") is not None
    assert p.eligible("g", "other") is None and p.eligible("h", "abc") is None
    assert p.eligible("g", "") is None
    assert p.guide["abc"] == {"on": True, "done": [], "skips": [], "skipped": False}
    assert p.saves["g"]["checked_turn"] == -1


def test_the_profile_is_named_by_the_environment(tmp_path: Path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setenv("PLAZA_PROFILE", "Reece's/../x")
    assert profile.profile_path(tmp_path).name == "Reecesx.json"
    monkeypatch.delenv("PLAZA_PROFILE")
    assert profile.profile_path(tmp_path).name == "default.json"


def test_an_unreadable_profile_is_moved_aside(tmp_path: Path) -> None:
    path = profile.profile_path(tmp_path)
    path.parent.mkdir(parents=True)
    path.write_text("{not json")
    p = profile.load(tmp_path)
    assert p.earned == {} and not path.exists()
    assert len(list(path.parent.glob("default.bad-*.json"))) == 1


def test_an_unchanged_profile_is_not_written(tmp_path: Path) -> None:
    profile.update(tmp_path, lambda p: None)
    assert not profile.profile_path(tmp_path).exists()
    profile.mark_help_seen(tmp_path, "overview")
    before = profile.profile_path(tmp_path).stat().st_mtime_ns
    profile.mark_help_seen(tmp_path, "overview")
    assert profile.profile_path(tmp_path).stat().st_mtime_ns == before
    raw = json.loads(profile.profile_path(tmp_path).read_text())
    assert raw["help_seen"] == ["overview"] and raw["version"] == 1

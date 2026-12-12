"""PL-M9d sub-tasks 4, 5, 8: the Chronicle, the downfall page, statistics and achievements on a
played save, each condition kind of the achievements, award-once, and the hidden-value test:
every hidden field re-drawn gives the same rival record, Chronicle, statistics, downfall page,
achievements and guide (SC-0008; PL-M5c's printout test's pattern)."""

from __future__ import annotations

import dataclasses
import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from plaza.db import saves
from plaza.db.presentation_io import SaveStart, shown_rivals
from plaza.presentation import achievements as ach
from plaza.presentation import guide, history, profile
from plaza.presentation.data import Achievement, Presentation, load_presentation
from plaza.presentation.record import LogLine, SaveRecord, read_record
from plaza.sim.data_models import GameData
from tests.conftest import DATA_DIR
from tests.support import make_save
from tests.unit.test_prompts_hidden import redraw_state

SLUG = "logic"
MONTHS = 30


@pytest.fixture(scope="module")
def pres() -> Presentation:
    return load_presentation(DATA_DIR)


@pytest.fixture(scope="module")
def played(tmp_path_factory: pytest.TempPathFactory, data: GameData) -> Iterator[Path]:
    folder = tmp_path_factory.mktemp("saves")
    path = make_save(folder, data, slug=SLUG, seed=3, background="accountant")
    for _ in range(MONTHS):
        saves.run_turn(path, data)
    yield path


@pytest.fixture(scope="module")
def rec(played: Path) -> SaveRecord:
    return read_record(played, SLUG)


def _cond(raw: dict[str, Any]) -> Achievement:
    return Achievement.model_validate(
        {"key": "x", "title": "X", "description": "X.", "condition": raw}
    )


def _line(turn: int, template: str, **params: Any) -> LogLine:
    return LogLine(10_000 + turn, turn, template, params, None, None)


def _snaps(rec: SaveRecord, **kpis: dict[int, int]) -> SaveRecord:
    """`rec` with KPI values overridden at chosen turns."""
    out = []
    for t, k in rec.snapshots:
        k = dict(k)
        for key, by_turn in kpis.items():
            if t in by_turn:
                k[key] = by_turn[t]
        out.append((t, k))
    return dataclasses.replace(rec, snapshots=tuple(out))


# --- the record, the Chronicle, statistics ------------------------------------------------------


def test_the_record_reads_the_played_months(rec: SaveRecord) -> None:
    assert rec.turn == MONTHS
    assert [t for t, _k in rec.snapshots] == list(range(MONTHS))
    assert {r.turn for r in rec.rivals} == set(range(MONTHS + 1))
    assert rec.start.start_id == "standard" and rec.start.handover_turn == 0


def test_the_chronicle(rec: SaveRecord, pres: Presentation, data: GameData) -> None:
    entries = history.chronicle(rec, pres, data)
    assert entries
    assert [e.turn for e in entries] == sorted(e.turn for e in entries)
    keys = {c.key for c in pres.chronicle.categories}
    assert {e.category for e in entries} <= keys
    assert all(e.headline for e in entries)
    stage2 = [e for e in entries if e.source == "stage"]
    assert all(e.major for e in stage2)
    late = dataclasses.replace(rec, start=dataclasses.replace(rec.start, handover_turn=12))
    marked = history.chronicle(late, pres, data)
    assert all(e.before_handover == (e.turn < 12) for e in marked)


def test_lines_of_one_kind_in_a_month_are_one_entry(
    rec: SaveRecord, pres: Presentation, data: GameData
) -> None:
    """The agency's December warnings name each watched member on a line of its own; the
    Chronicle shows the month's first and counts the rest."""
    turn = MONTHS - 1
    lines = [
        LogLine(90_000 + i, turn, "agency_attention", {"subject": f"Member {i}"}, None, None)
        for i in range(4)
    ]
    other = LogLine(90_100, turn, "heat_org_band", {"band": "high"}, None, None)
    more = dataclasses.replace(rec, logs=(*rec.logs, *reversed(lines), other))
    warned = [e for e in history.chronicle(more, pres, data) if e.source == "agency_attention"]
    last = [e for e in warned if e.turn == turn]
    assert len(last) == 1
    assert last[0].headline == pres.chronicle.text.more_like_it.format(
        headline=lines[0].text(), count=3
    )
    assert any(
        e.source == "heat_org_band" and e.turn == turn for e in history.chronicle(more, pres, data)
    )


def test_statistics(rec: SaveRecord, data: GameData) -> None:
    s = history.statistics(rec, data)
    assert [m.turn for m in s.months] == list(range(MONTHS))
    assert all(m.members == rec.snapshots[m.turn][1]["members"] for m in s.months)
    assert s.rivals and all(p.strength_low is not None for r in s.rivals for p in r.points)
    assert [y.year for y in s.comparison] == [2006, 2007, 2008]


def test_the_downfall_page(rec: SaveRecord, pres: Presentation, data: GameData) -> None:
    assert history.downfall(rec, pres, data) is None
    end = MONTHS - 1
    over = dataclasses.replace(
        rec,
        status="game_over",
        ended_turn=end,
        logs=(
            *rec.logs,
            _line(end - 2, "member_lost", reason="captured"),
            _line(end, "no_successor"),
        ),
    )
    d = history.downfall(over, pres, data)
    assert d is not None
    assert pres.chronicle.text.reasons["no_successor"] in d.end_line
    assert d.end_turn == end
    assert all(end - pres.chronicle.downfall_months <= e.turn <= end for e in d.chain)
    assert all(e.category in pres.chronicle.downfall_categories for e in d.chain)
    assert [p.what for p in d.peaks] == ["Members", "Plazas held", "Monthly revenue"]
    assert any(x.reason == "captured" for x in d.losses)
    assert len(d.curves) == MONTHS
    unknown = dataclasses.replace(over, logs=rec.logs)
    d2 = history.downfall(unknown, pres, data)
    assert d2 is not None and pres.chronicle.text.unknown_reason in d2.end_line


# --- achievements: each condition kind ---------------------------------------------------------


def test_log_seen(rec: SaveRecord, data: GameData) -> None:
    r = dataclasses.replace(
        rec,
        logs=(
            _line(4, "case_dropped", subject="Someone else"),
            _line(6, "case_dropped", subject=rec.org_name),
            _line(7, "import_result", arrived=0),
            _line(9, "import_result", arrived=2),
        ),
    )
    assert (
        ach.first_turn(_cond({"kind": "log_seen", "templates": ["case_dropped"]}), r, data, 0, 29)
        == 4
    )
    org = _cond({"kind": "log_seen", "templates": ["case_dropped"], "subject_is_org": True})
    assert ach.first_turn(org, r, data, 0, 29) == 6
    imp = _cond(
        {"kind": "log_seen", "templates": ["import_result"], "param_at_least": {"arrived": 1}}
    )
    assert ach.first_turn(imp, r, data, 0, 29) == 9
    assert ach.first_turn(imp, r, data, 0, 8) is None


def test_kpi_kinds(rec: SaveRecord, data: GameData) -> None:
    r = _snaps(rec, plazas_held={3: 5, 8: 5}, mean_confidence_tenths={10: 800, 11: 800})
    assert (
        ach.first_turn(
            _cond({"kind": "kpi_at_least", "kpi": "plazas_held", "value": 5}), r, data, 0, 29
        )
        == 3
    )
    dec = _cond(
        {
            "kind": "kpi_at_least",
            "kpi": "mean_confidence_tenths",
            "value": 700,
            "calendar_month": 12,
        }
    )
    assert ach.first_turn(dec, r, data, 0, 29) == 11  # December 2006
    held = {t: 0 for t in range(MONTHS)}
    held[5] = 2
    r2 = _snaps(rec, org_heat_band=held, members={t: 30 for t in range(MONTHS)})
    quiet = _cond(
        {"kind": "kpi_held", "kpi": "org_heat_band", "at_most": 0, "months": 12, "min_stage": 2}
    )
    assert ach.first_turn(quiet, r2, data, 0, 29) == 17  # months 6-17 in a row
    small = _snaps(r2, members={t: 5 for t in range(MONTHS)})
    assert ach.first_turn(quiet, small, data, 0, 29) is None  # stage 1 does not count
    lines = _snaps(rec, **{f"sales_cents.p{i}": {20: 1} for i in range(5)})
    five = _cond({"kind": "kpi_prefix_count", "prefix": "sales_cents.p", "at_least": 5})
    assert ach.first_turn(five, lines, data, 0, 29) == 20
    stage = _snaps(rec, members={14: 61})
    assert ach.first_turn(_cond({"kind": "stage_at_least", "stage": 3}), stage, data, 0, 29) == 14


def test_time_status_and_leadership_kinds(rec: SaveRecord, data: GameData) -> None:
    assert ach.first_turn(_cond({"kind": "active_months", "months": 24}), rec, data, 0, 29) == 23
    at = _cond({"kind": "active_at", "ym": [2008, 1], "start": "standard"})
    assert ach.first_turn(at, rec, data, 0, 29) == 24
    other = _cond({"kind": "active_at", "ym": [2008, 1], "start": "network_2010"})
    assert ach.first_turn(other, rec, data, 0, 29) is None
    done = _cond({"kind": "status", "status": "campaign_complete"})
    assert ach.first_turn(done, rec, data, 0, 29) is None
    assert (
        ach.first_turn(done, dataclasses.replace(rec, status="campaign_complete"), data, 0, 29)
        == 29
    )
    succ = dataclasses.replace(rec, logs=(_line(12, "successor_chosen"),))
    assert ach.first_turn(_cond({"kind": "succession_on"}), succ, data, 0, 29) == 12
    ended = dataclasses.replace(
        succ, status="game_over", ended_turn=12, snapshots=rec.snapshots[:13]
    )
    assert ach.first_turn(_cond({"kind": "succession_on"}), ended, data, 0, 12) is None


def test_nothing_is_earned_before_the_handover(
    rec: SaveRecord, pres: Presentation, data: GameData
) -> None:
    late = dataclasses.replace(rec, start=dataclasses.replace(rec.start, handover_turn=20))
    got = ach.evaluate(late, pres, data, set(), 0, MONTHS - 1)
    assert all(e.turn >= 20 for e in got)
    assert ach.evaluate(late, pres, data, set(), 0, 19) == []


@settings(max_examples=15, deadline=None)
@given(st.lists(st.integers(0, MONTHS - 1), max_size=4))
def test_checking_in_any_steps_awards_the_same_once(
    rec: SaveRecord, pres: Presentation, data: GameData, cuts: list[int]
) -> None:
    """Checking month by month, or in any steps, awards each achievement once, in the same
    month, as checking every month at once (a reloaded month never awards twice)."""
    whole = {(e.key, e.turn) for e in ach.evaluate(rec, pres, data, set(), 0, MONTHS - 1)}
    have: dict[str, int] = {}
    lo = 0
    for hi in [*sorted(set(cuts)), MONTHS - 1]:
        for e in ach.evaluate(rec, pres, data, set(have), lo, hi):
            assert e.key not in have
            have[e.key] = e.turn
        lo = hi + 1
    assert set(have.items()) == whole
    again = ach.evaluate(rec, pres, data, set(have), 0, MONTHS - 1)
    assert again == []


def test_the_check_records_in_the_profile_once(
    played: Path, pres: Presentation, data: GameData, tmp_path: Path
) -> None:
    assert ach.check(played, SLUG, tmp_path, pres, data) == []  # not started from New game
    token = saves.save_start(played).token
    profile.record_save(tmp_path, SLUG, token=token, start="standard", handover_turn=0, guide=False)
    got = ach.check(played, SLUG, tmp_path, pres, data)
    assert got and {e.key for e in got} >= {"first_sale"}
    saved = json.loads(profile.profile_path(tmp_path).read_text())
    assert set(saved["earned"]) == {e.key for e in got}
    assert saved["saves"][SLUG]["checked_turn"] == MONTHS - 1
    assert ach.check(played, SLUG, tmp_path, pres, data) == []
    # A save that reuses the slug with another token is a new save: nothing earned for it.
    profile.update(tmp_path, lambda p: p.saves[SLUG].update(token="other"))
    assert ach.check(played, SLUG, tmp_path, pres, data) == []


# --- hidden values -------------------------------------------------------------------------------


@settings(max_examples=3, deadline=None)
@given(st.integers(0, 1_000))
def test_no_presentation_read_changes_when_hidden_values_change(
    played: Path, rec: SaveRecord, pres: Presentation, data: GameData, salt: int
) -> None:
    state, _ = saves.read_state(played)
    redrawn = redraw_state(state, salt)
    assert redrawn != state
    assert shown_rivals(redrawn, data) == shown_rivals(state, data)
    other = read_record(played, SLUG, redrawn)
    assert history.chronicle(other, pres, data) == history.chronicle(rec, pres, data)
    assert history.statistics(other, data) == history.statistics(rec, data)
    over = {"status": "game_over", "ended_turn": MONTHS - 1}
    assert history.downfall(dataclasses.replace(other, **over), pres, data) == history.downfall(
        dataclasses.replace(rec, **over), pres, data
    )
    assert ach.evaluate(other, pres, data, set(), 0, MONTHS - 1) == ach.evaluate(
        rec, pres, data, set(), 0, MONTHS - 1
    )
    prof = profile.Profile(name="t")
    prof.saves[SLUG] = {"token": rec.start.token, "handover_turn": 0, "checked_turn": -1}
    prof.guide[rec.start.token] = {"on": True, "done": [], "skips": [], "skipped": False}
    assert guide.view(other, pres, prof, True) == guide.view(rec, pres, prof, True)


def test_a_start_record_survives_a_reread(played: Path) -> None:
    start = saves.save_start(played)
    assert isinstance(start, SaveStart) and len(start.token) == 16

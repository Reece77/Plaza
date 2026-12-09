"""PL-M8 sub-task 10: the event service on a save, with `MockLLMAdapter` only.

- the template adapter makes no call and costs nothing, and still writes the month's texts;
- the mock adapter rewrites words (never effects), logs each call and adds it to the meter;
- a draft rejected twice leaves the template's words, and the rejection is logged with its rule;
- an exhausted budget falls back to templates.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from simcore.events.models import EventsState
from simcore_llm.base import EventPrompt
from simcore_llm.offline import MockLLMAdapter, TemplateAdapter
from simcore_llm.settings import LLMSettings, add_spend, month_spend
from sqlalchemy import select

from plaza.db import saves
from plaza.db.models import EventTextRow, LlmCallRow
from plaza.events.service import Meter, write_month
from plaza.loader import load_game_data
from tests.support import make_save

DATA = load_game_data(Path(__file__).resolve().parents[2] / "plaza" / "data")


def _played(tmp_path: Path, months: int) -> Path:
    path = make_save(tmp_path, DATA, seed=7)
    for _ in range(months):
        saves.run_turn(path, DATA)
    return path


def _month_events(path: Path) -> list[Any]:
    state, _ = saves.read_state(path)
    return [e for e in state.sub(EventsState).events if e.turn == state.turn]


def _played_to_events(tmp_path: Path) -> Path:
    path = _played(tmp_path, 2)
    for _ in range(24):
        if _month_events(path):
            return path
        saves.run_turn(path, DATA)
    raise AssertionError("no event in two years")


def test_the_template_adapter_calls_nothing_and_writes_texts(tmp_path: Path) -> None:
    path = _played(tmp_path, 12)  # December's turn: the year-end report lands in January
    meter = Meter(LLMSettings(adapter="templates"), tmp_path)
    before = _month_events(path)
    out = write_month(path, DATA, TemplateAdapter(), meter)
    assert out.calls == 0 and out.cents == 0.0
    assert _month_events(path) == before
    with saves.session_for(path) as s:
        kinds = set(s.scalars(select(EventTextRow.kind)))
        assert "year_end_report" in kinds
        assert not list(s.scalars(select(LlmCallRow)))
    assert month_spend(tmp_path).calls == 0


def test_the_mock_rewrites_words_and_the_meter_counts(tmp_path: Path) -> None:
    path = _played_to_events(tmp_path)
    before = _month_events(path)
    meter = Meter(LLMSettings(adapter="mock"), tmp_path)
    out = write_month(path, DATA, MockLLMAdapter(), meter)
    after = _month_events(path)
    assert out.events == len(before) and out.rejected == 0
    for old, new in zip(before, after, strict=True):
        assert new.title == f"[mock] {old.title}" and new.source == "mock"
        assert [c.effects for c in new.choices] == [c.effects for c in old.choices]
    with saves.session_for(path) as s:
        calls = list(s.scalars(select(LlmCallRow)))
    assert len(calls) == out.calls and {c.outcome for c in calls} <= {"ok"}
    assert month_spend(tmp_path).calls == out.calls
    again = write_month(path, DATA, MockLLMAdapter(), meter)  # nothing left to write
    assert again.calls == 0


def test_a_twice_rejected_draft_keeps_the_template(tmp_path: Path) -> None:
    path = _played_to_events(tmp_path)
    before = _month_events(path)

    def bad(prompt: EventPrompt) -> dict[str, Any]:
        draft = dict(prompt.fallback)
        draft["body"] = "There was blood on the floor."
        return draft

    out = write_month(path, DATA, MockLLMAdapter(bad), Meter(LLMSettings(), tmp_path))
    assert out.rejected == len(before) and out.calls == 2 * len(before)
    assert _month_events(path) == before
    with saves.session_for(path) as s:
        reasons = [c.reason for c in s.scalars(select(LlmCallRow))]
    assert reasons and all(r.startswith("draft-violence") for r in reasons)
    assert month_spend(tmp_path).events_rejected == len(before)


def test_an_exhausted_budget_falls_back(tmp_path: Path) -> None:
    path = _played_to_events(tmp_path)
    settings = LLMSettings(monthly_budget_cents=1)
    add_spend(tmp_path, 5.0, calls=1)
    out = write_month(path, DATA, MockLLMAdapter(), Meter(settings, tmp_path))
    assert out.calls == 0
    assert all(e.source == "template" for e in _month_events(path))

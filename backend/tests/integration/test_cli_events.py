"""PL-M8 sub-task 11: the CLI's events commands. `plaza advance` stops at a critical event and
prints it; `--auto-events` answers it with the first choice and plays on; `plaza inbox` lists
the month's events and `plaza answer` answers one."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Any

from simcore.events.models import EventsState, with_event
from simcore.state import CoreState
from sqlalchemy.orm import Session
from typer.testing import CliRunner

from plaza.cli import app
from plaza.db import saves


def _make_critical(path: Path) -> int:
    out: list[int] = []

    def change(_session: Session, state: CoreState) -> CoreState:
        es = state.sub(EventsState)
        event = es.events[-1]
        out.append(event.id)
        return state.with_sub(with_event(es, replace(event, severity="critical", status="open")))

    saves.update_state(path, change)
    return out[0]


def test_advance_stops_at_a_critical_event(save_dir: Path) -> None:
    runner = CliRunner()
    made = runner.invoke(app, ["new-game", "--name", "cev", "--seed", "3"])
    assert made.exit_code == 0, made.output
    played = runner.invoke(app, ["advance", "--save", "cev", "--turns", "9"])
    assert "9 turn(s) played" in played.output, played.output
    event_id = _make_critical(saves.open_save(save_dir, "cev"))
    shown = runner.invoke(app, ["inbox", "--save", "cev"])
    assert f"[{event_id}] critical (open)" in shown.output, shown.output
    stopped = runner.invoke(app, ["advance", "--save", "cev", "--turns", "3"])
    assert f"Stopped: answer event {event_id} first" in stopped.output
    assert "0 turn(s) played" in stopped.output
    auto = runner.invoke(app, ["advance", "--save", "cev", "--turns", "2", "--auto-events"])
    assert "2 turn(s) played" in auto.output, auto.output
    state, _ = saves.read_state(saves.open_save(save_dir, "cev"))
    done = state.sub(EventsState).event(event_id)
    assert done is not None and done.status == "auto" and done.chosen == "A"


def test_answer_from_the_cli(save_dir: Path) -> None:
    runner = CliRunner()
    runner.invoke(app, ["new-game", "--name", "cans", "--seed", "3"])
    path = saves.open_save(save_dir, "cans")
    open_: list[Any] = []
    for _ in range(12):  # continue until an event waits
        runner.invoke(app, ["advance", "--save", "cans", "--auto-events"])
        state, _ = saves.read_state(path)
        open_ = [e for e in state.sub(EventsState).events if e.status == "open"]
        if open_:
            break
    assert open_, "seed 3 has an event in its first year"
    e = open_[0]
    out = runner.invoke(
        app, ["answer", "--save", "cans", "--event", str(e.id), "--choice", e.choices[-1].key]
    )
    assert out.exit_code == 0, out.output
    assert f"Answered event {e.id}: {e.choices[-1].label}" in out.output

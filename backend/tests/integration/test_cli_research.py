"""PL-M11 sub-task 8: `plaza research`, `plaza research start` and `plaza research stop`."""

from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from plaza.cli import app


def test_research_commands(save_dir: Path) -> None:
    runner = CliRunner()
    made = runner.invoke(app, ["new-game", "--name", "cres", "--seed", "1"])
    assert made.exit_code == 0, made.output

    listed = runner.invoke(app, ["research", "--save", "cres"])
    assert listed.exit_code == 0, listed.output
    assert "Logistics: known none; can start routing_1" in listed.output

    started = runner.invoke(app, ["research", "--save", "cres", "start", "routing_1"])
    assert started.exit_code == 0, started.output
    assert "Research started in logistics: Routing I." in started.output

    again = runner.invoke(app, ["research", "--save", "cres", "start", "reliable_crews_1"])
    assert again.exit_code == 1 and "Refused:" in again.output

    shown = runner.invoke(app, ["research", "--save", "cres"])
    assert "Routing I (logistics, running, no researcher)" in shown.output

    stopped = runner.invoke(app, ["research", "--save", "cres", "stop", "logistics"])
    assert stopped.exit_code == 0, stopped.output
    assert "Its progress is kept." in stopped.output

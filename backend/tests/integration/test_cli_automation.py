"""PL-M17: the delegation commands (automation, automate, holiday)."""

from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from plaza.cli import app


def test_automate_list_and_holiday(save_dir: Path) -> None:
    runner = CliRunner()
    made = runner.invoke(app, ["new-game", "--name", "cauto", "--seed", "1"])
    assert made.exit_code == 0, made.output

    listed = runner.invoke(app, ["automation", "--save", "cauto"])
    assert listed.exit_code == 0, listed.output
    assert "Production" in listed.output and "Security" in listed.output

    told = runner.invoke(app, ["automate", "--save", "cauto"])
    assert told.exit_code != 0  # nothing said

    given = runner.invoke(app, ["automate", "--save", "cauto", "--all"])
    assert given.exit_code == 0, given.output
    shown = runner.invoke(app, ["automation", "--save", "cauto"])
    assert "run by" in shown.output

    away = runner.invoke(app, ["holiday", "--save", "cauto", "--until", "2006-04"])
    assert away.exit_code == 0, away.output
    assert "Stopped:" in away.output
    assert "While you were away:" in away.output
    assert "quality" not in away.output.lower()

    back = runner.invoke(
        app, ["automate", "--save", "cauto", "--area", "production", "--owner", "0"]
    )
    assert back.exit_code == 0, back.output

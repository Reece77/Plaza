"""PL-M9a: every Makefile recipe runs under cmd.exe as well as sh.

On Windows, GNU make runs a recipe through cmd.exe when it finds no `sh.exe` on the PATH, which
is how Reece's PowerShell runs it: PL-M5c's `practice-saves` loop failed there with "s was
unexpected at this time". cmd.exe runs `cd DIR && command` and double-quoted arguments as sh
does; it does not run these, so no recipe may use them:

- `for `, `while `, `if `, `case `: sh's control flow (cmd's own `for`/`if` differ);
- `$$`: a shell variable after make's escaping;
- `||` and `;`: cmd has `||`, but its `;` is no separator and their meaning after a loop differs;
- `export ` and `VAR=value command`: sh's environment syntax;
- a single quote: cmd does not quote with it;
- `/dev/null`, `2>&1 >`, backticks and `$(`: sh's devices and substitutions;
- a backslash at a line's end: a multi-line shell command.

Logic that needs any of these belongs in a Python tool, as `tools/practice_save.py --all`.
"""

from __future__ import annotations

import re
from pathlib import Path

MAKEFILE = Path(__file__).resolve().parents[3] / "Makefile"
FORBIDDEN = (
    re.compile(r"^\s*(for|while|if|case)\s"),
    re.compile(r"\$\$"),
    re.compile(r"\|\|"),
    re.compile(r";"),
    re.compile(r"(^|\s)export\s"),
    re.compile(r"^\s*[A-Z_][A-Z0-9_]*=\S*\s"),
    re.compile(r"'"),
    re.compile(r"/dev/null"),
    re.compile(r"`"),
    re.compile(r"\$\("),
    re.compile(r"\\$"),
)


def recipe_lines() -> list[tuple[int, str]]:
    return [
        (n, line[1:])
        for n, line in enumerate(MAKEFILE.read_text(encoding="utf-8").splitlines(), start=1)
        if line.startswith("\t")
    ]


def test_the_makefile_has_recipes() -> None:
    lines = [text for _n, text in recipe_lines()]
    assert any("practice_save.py --all" in text for text in lines)
    assert len(lines) >= 15


def test_no_recipe_uses_shell_only_syntax() -> None:
    bad = [
        f"line {n}: {text}" for n, text in recipe_lines() if any(p.search(text) for p in FORBIDDEN)
    ]
    assert not bad, "recipes cmd.exe cannot run:\n" + "\n".join(bad)


def test_the_guard_catches_the_old_loop() -> None:
    old = "for s in pt-start pt-growth; do \\"
    assert any(p.search(old) for p in FORBIDDEN)
    assert any(p.search("uv run x $$s $$s --replace || exit 1; \\") for p in FORBIDDEN)

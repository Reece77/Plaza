"""SC-0020 decision 6 (PL-M9b): Plaza draws with `RngFactory(..., exact=True)`, so no module of the
`plaza` package may call a numpy distribution that still uses the platform's C maths library,
or build a generator outside the factory (sim-core's `check_draws`). The whole package is
scanned, not only `plaza.sim` (brief question 2): anything that draws for a game draws exactly,
and nothing else should build a generator."""

from __future__ import annotations

from pathlib import Path

from simcore_testing.draw_guard import check_draws

PLAZA = Path(__file__).resolve().parents[2] / "plaza"
ROOT = PLAZA.parent
# "file:line" entries reviewed and accepted (none: every call Plaza makes is exact).
ALLOWED: frozenset[str] = frozenset()


def test_plaza_draws_only_exact_methods_through_its_factory() -> None:
    files = sorted(PLAZA.rglob("*.py"))
    assert len(files) > 100, "the scan found too few modules"
    assert check_draws(files, ROOT, allowed=ALLOWED) == []


def test_the_guard_catches_a_libm_draw_and_a_stray_generator(tmp_path: Path) -> None:
    pkg = tmp_path / "plaza"
    pkg.mkdir()
    bad = pkg / "bad.py"
    bad.write_text(
        "import numpy as np\n"
        "def month(gen):\n"
        "    a = gen.gamma(2.0)\n"
        "    b = gen.exponential(1.0)\n"
        "    c = np.random.default_rng(7).random()\n"
        "    return a + b + c + gen.normal(0.0, 1.0) + gen.random() + gen.integers(3)\n",
        encoding="utf-8",
    )
    problems = check_draws([bad], tmp_path)
    assert [p.split(": ", 1)[0] for p in problems] == [
        "plaza/bad.py:3",
        "plaza/bad.py:4",
        "plaza/bad.py:5",
    ], problems
    assert check_draws([bad], tmp_path, allowed={"plaza/bad.py:3", "plaza/bad.py:4"}) == [
        problems[2]
    ]

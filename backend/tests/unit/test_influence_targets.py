"""PL-M20 rows 8-11: T-M16-1 to T-M16-4 judged on the bands Reece approved, and the budget
bands the Agency screen shows (row 4)."""

from __future__ import annotations

from plaza.balance.influence_reference import InfluenceReading, judge, render
from plaza.sim.agency_views import BUDGET_BANDS, _band


def _pair(seed: int, **reach: object) -> list[InfluenceReading]:
    plain = InfluenceReading("aggressive", seed, 120, "active", 1000, 0, 100, 20, 10, 5)
    fields: dict[str, object] = {
        "months": 120,
        "status": "active",
        "dirty_spent": 1000,
        "protection": 100,
        "named": 100,
        "seized": 10,
        "convictions": 3,
        "exposed": 2,
    }
    return [plain, InfluenceReading("reach", seed, **{**fields, **reach})]  # type: ignore[arg-type]


def _verdicts(games: list[InfluenceReading]) -> list[str]:
    return [v for _t, _text, v in judge(games)]


def test_every_row_is_met_inside_its_band() -> None:
    games = [r for s in range(1, 41) for r in _pair(s)]
    assert _verdicts(games) == ["met"] * 4
    assert "| T-M16-1 | reach 10.0% of dirty spending (band 5-12%)" in render(games, 10)


def test_each_row_misses_on_its_own_reading() -> None:
    def of(**reach: object) -> list[str]:
        return _verdicts([r for s in range(1, 41) for r in _pair(s, **reach)])

    assert of(protection=130) == ["miss", "met", "met", "met"]
    assert of(protection=40) == ["miss", "met", "met", "met"]
    assert of(seized=20) == ["met", "miss", "met", "met"]
    assert of(convictions=5) == ["met", "met", "miss", "met"]
    assert of(exposed=5) == ["met", "met", "met", "miss"]
    assert of(exposed=0) == ["met", "met", "met", "miss"]


def test_the_paired_bands_count_seeds_of_forty() -> None:
    def games(lost: int, seized: int, convicted: int) -> list[InfluenceReading]:
        out = []
        for s in range(1, 41):
            out += _pair(
                s,
                status="over" if s <= lost else "active",
                seized=10 if s <= seized else 20,
                convictions=3 if s <= convicted else 5,
            )
        return out

    assert _verdicts(games(2, 28, 24)) == ["met"] * 4
    assert _verdicts(games(3, 27, 23)) == ["miss", "miss", "miss", "met"]
    assert judge([]) == []


def test_the_budget_label_moves_over_a_campaign() -> None:
    """The budget's medians over seeds 1-8 at December 2006, 2010, 2025 and 2035."""
    seen = [_band(c, BUDGET_BANDS) for c in (11_704, 15_847, 44_934, 88_226)]
    assert seen == ["lean", "steady", "growing", "lavish"]

"""PL-M9d sub-task 1: the presentation data loads, cross-checks against the game, and every
string in it passes the content-rules guard and the validator's text rules (ADR PL-0008)."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pytest

from plaza.config import REPO_DIR
from plaza.events.validator import allowed_words, text_problem
from plaza.presentation.data import (
    Presentation,
    check_presentation,
    load_presentation,
)
from plaza.sim.data_models import GameData
from tests.conftest import DATA_DIR
from tests.support import play

sys.path.insert(0, str(REPO_DIR / "tools"))
from content_rules.lint import lint_text, load_rules

# Interface words the presentation text names: the game's own screens, buttons and terms, and
# the one product it names (Settings' story-text writer, as the Settings screen already does).
UI_WORDS = frozenset(
    {"Continue", "Help", "Glossary", "Inbox", "Overview", "History", "Statistics", "Chronicle",
     "Explain", "Main", "Settings", "Saves", "Supply", "Territory", "Sites", "Shipments",
     "Markets", "Books", "Council", "Heat", "Agency", "Rivals", "World", "Claude", "New",
     "US", "Southwest", "Boss", "Kingpin", "Lieutenant", "Ironman"}
)  # fmt: skip


@pytest.fixture(scope="module")
def pres() -> Presentation:
    return load_presentation(DATA_DIR)


def templates() -> set[str]:
    from plaza.api import (
        agency_routes,
        books_routes,
        conflict_routes,
        council_routes,
        heat_routes,
        imports_routes,
        legitimacy_routes,
        logistics_routes,
        quality_routes,
        sitdowns_routes,
        supply_routes,
        territory_routes,
    )  # fmt: skip
    from plaza.api import recruitment_api as r

    mods = (r, territory_routes, supply_routes, books_routes, logistics_routes,
            council_routes, heat_routes, agency_routes, conflict_routes, imports_routes,
            quality_routes, legitimacy_routes, sitdowns_routes)  # fmt: skip
    return {k for m in mods for k in m.TEMPLATES}


def kpi_keys(data: GameData) -> set[str]:
    played = play(data, seed=3, turns=13)
    keys = {k for e in played.results[-1].snapshot.entities for k, _ in e.kpis}
    return keys | {k.split(".")[0] + "." for k in keys if "." in k}


def strings(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [s for v in value.values() for s in strings(v)]
    if isinstance(value, (list, tuple)):
        return [s for v in value for s in strings(v)]
    return []


def prose(p: Presentation) -> list[str]:
    """Every string a player reads (keys, paths and template names excluded)."""
    out: list[str] = []
    out += [s for t in p.glossary for s in (t.term, t.definition)]
    out += [s for h in p.help for s in (h.title, h.shows, h.decide)]
    out += [s for g in p.guide for s in (g.title, g.text)]
    out += [s for a in p.achievements for s in (a.title, a.description)]
    out += [c.label for c in p.chronicle.categories] + [s.label for s in p.chronicle.stages]
    out += strings(p.chronicle.text.model_dump())
    out += p.starts.standard.split("\n") + [s for st in p.starts.starts
                                            for s in (st.name, st.description)]  # fmt: skip
    return out


def test_the_data_loads(pres: Presentation) -> None:
    assert len(pres.guide) == 12 and [g.month for g in pres.guide] == list(range(12))
    assert len(pres.achievements) == 27  # Appendix A, and PL-M19's lawful_exit
    assert {s.id for s in pres.starts.starts} == {"network_2010", "organisation_2013"}
    assert len(pres.glossary) >= 60


def test_it_cross_checks_against_the_game(pres: Presentation, data: GameData) -> None:
    assert check_presentation(pres, templates(), kpi_keys(data)) == []


def test_a_bad_reference_is_found(pres: Presentation) -> None:
    bad = pres.model_copy(update={"help": pres.help[:1]})
    assert any("unknown screen" in p for p in check_presentation(bad, templates()))


def test_every_string_passes_the_guard(pres: Presentation) -> None:
    rules = load_rules()
    found = [f for i, s in enumerate(prose(pres)) for f in lint_text(s, f"#{i}", rules)]
    assert found == []


def test_every_string_passes_the_validator(pres: Presentation, data: GameData) -> None:
    names = [t.term for t in pres.glossary] + [h.title for h in pres.help]
    names += [a.title for a in pres.achievements] + [c.label for c in pres.chronicle.categories]
    allowed = allowed_words(data, names) | UI_WORDS
    problems = {s: text_problem((s,), allowed) for s in prose(pres)}
    assert {s: p for s, p in problems.items() if p} == {}


def test_a_broken_file_fails_at_start(tmp_path: Path) -> None:
    import shutil

    from simcore.kernel.errors import InvalidDataError

    shutil.copytree(DATA_DIR / "presentation", tmp_path / "presentation")
    (tmp_path / "presentation" / "guide.yaml").write_text("steps: [{month: 99}]\n")
    with pytest.raises(InvalidDataError):
        load_presentation(tmp_path)

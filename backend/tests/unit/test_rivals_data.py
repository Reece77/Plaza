"""Rival organisations' data (PL-M7a sub-task 1): rivals.yaml and balance.yaml's rivals section
load and agree with the other sections, every value carries a tag, and invalid data fails at
load (TST ADR-0008)."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import pytest
from simcore.kernel.errors import InvalidDataError

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools"))

from content_rules.lint import lint_text, load_rules
from plaza.loader import load_game_data
from plaza.sim.data_models import GameData
from plaza.sim.rivals_data import ACTIONS, INTENSITIES
from tests.unit.test_world_data import DATA, _untagged


def test_the_five_rivals_load(data: GameData) -> None:
    bal, defs = data.balance.rivals, data.rivals
    assert bal.enabled
    assert bal.generation.sizes == ("large", "medium", "medium", "small", "small")
    assert [defs.size(k).plazas for k in bal.generation.sizes] == [4, 2, 2, 1, 1]
    assert sum(defs.size("large").pools.values()) == 120
    assert sum(defs.size("medium").pools.values()) == 45
    assert sum(defs.size("small").pools.values()) == 15
    keys = {p.key for p in defs.personalities}
    assert {"expansionist", "trader", "hardline", "cautious", "opportunist", "aggrieved"} == keys
    assert defs.splinter_personality == "aggrieved"
    assert all(p.intensity in INTENSITIES for p in defs.personalities)
    assert set(bal.ai.cooldown_months) == set(ACTIONS)
    assert dict(bal.ai.difficulty) == {"lieutenant": 0.75, "boss": 1.0, "kingpin": 1.3}


def test_rivals_hold_about_two_fifths_of_cannabis_demand(data: GameData) -> None:
    """Question 4's default: rivals' capacity is about 40% of the market's base demand."""
    defs = data.rivals
    total = sum(
        defs.size(k).capacity.get("cannabis", 0) for k in data.balance.rivals.generation.sizes
    )
    market = next(m for m in data.markets.markets if m.key == "us_southwest")
    series = market.series("cannabis")
    assert series is not None
    base = series.base_lots
    assert 3_500 <= total * 10_000 // base <= 4_500


def test_every_value_in_rivals_yaml_is_tagged() -> None:
    missing = [
        line
        for line in _untagged(DATA / "rivals.yaml")
        if not any(f"{k}:" in line for k in ("label", "summary"))
    ]
    assert missing == [], "\n".join(missing)


def test_no_rival_name_part_is_a_real_organisation(data: GameData) -> None:
    rules = load_rules()
    names = data.rivals.names
    parts = [f.replace("{place}", p) for f in names.forms if "{place}" in f for p in names.places]
    found = [hit for text in parts for hit in lint_text(text, "rivals.yaml", rules)]
    assert found == []
    # The real-organisation rule bites on a real name and leaves generic words alone.
    assert lint_text("the Gulf cartel", "x", rules) != []
    assert lint_text("the cartel's plazas in Sierra Sinaloa", "x", rules) == []


@pytest.mark.parametrize(
    ("file", "old", "new"),
    [
        ("rivals.yaml", '"Grupo {place}"', '"Grupo {place} {surname}"'),
        ("rivals.yaml", '"Grupo {place}"', '"Grupo"'),
        ("rivals.yaml", "splinter_personality: aggrieved", "splinter_personality: vengeful"),
        ("rivals.yaml", "intensity: all_out", "intensity: total"),
        ("rivals.yaml", "go_quiet: 0.3, launder: 0.5 }", "go_quiet: 0.3, bribe: 0.5 }"),
        ("rivals.yaml", "producer: 50,", "smuggler: 50,"),
        ("rivals.yaml", "fentanyl: 60 }", "no_such_product: 60 }"),  # PL-M7c: heroin is a product
        ("rivals.yaml", "surname_pool: latin_america", "surname_pool: atlantis"),
        ("rivals.yaml", "toll_factor_bp: 10000", "toll_factor_bp: 9000"),
        ("balance.yaml", "sizes: [large, medium, medium, small, small]", "sizes: [large, huge]"),
        ("balance.yaml", "{ lieutenant: 0.75, boss: 1.0, kingpin: 1.3 }", "{ boss: 1.0 }"),
        ("balance.yaml", "violence_shock: mx_violence_2007_2010", "violence_shock: none"),
        ("balance.yaml", "strength_bands: [30, 80, 150]", "strength_bands: [80, 30, 150]"),
        ("balance.yaml", "cost_bp: { cannabis: 4000,", "cost_bp: {"),
        ("accounts.yaml", "code: D4200_tolls_received", "code: D4201_tolls"),
    ],
)  # fmt: skip
def test_invalid_rival_data_fails_at_load(tmp_path: Path, file: str, old: str, new: str) -> None:
    folder = tmp_path / "data"
    shutil.copytree(DATA, folder)
    text = (folder / file).read_text(encoding="utf-8")
    assert old in text
    (folder / file).write_text(text.replace(old, new, 1), encoding="utf-8")
    with pytest.raises(InvalidDataError):
        load_game_data(folder)

"""PL-M3b sub-task 1: the supply graph's data loads, links by "requires" only, carries its
tags, and fails at load when it is invalid (TST ADR-0008; ADR PL-0008)."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

import pytest
import yaml
from simcore.kernel.errors import InvalidDataError

from plaza.loader import load_game_data
from plaza.sim.data_models import GameData
from tests.unit.test_world_data import _untagged

DATA = Path(__file__).resolve().parents[2] / "plaza" / "data"
SUPPLY_FILES = (
    "precursors.yaml",
    "reagent_categories.yaml",
    "process_families.yaml",
    "equipment_tiers.yaml",
)


def test_the_three_products_carry_their_trade_terms(data: GameData) -> None:
    by_key = {p.key: p for p in data.products.products}
    assert set(by_key) == {"cannabis", "methamphetamine", "fentanyl"}
    for product in by_key.values():
        assert 1 <= product.bulk <= 5
        assert 1 <= product.heat <= 5
        assert product.ref_price_cents > 0
        assert product.requires
        assert "us_southwest" in product.quality_preference_bp
    assert by_key["fentanyl"].heat == max(p.heat for p in by_key.values())
    market = data.markets.markets[0]
    for series in market.demand:
        assert series.base_lots > 0


def test_the_graph_links_by_requires_only(data: GameData) -> None:
    precursors = {p.key for p in data.precursors.precursors}
    categories = {c.key for c in data.reagent_categories.categories}
    for family in data.process_families.families:
        assert set(family.accepts) <= precursors
    for product in data.products.products:
        assert set(product.requires) <= categories
        assert data.process_families.of_product(product.key)


def test_every_precursor_cites_a_control_list(data: GameData) -> None:
    for p in data.precursors.precursors:
        assert re.search(r"UN 1988 Convention|DEA List I|Schedule II", p.control_list), p.key


def test_no_precursor_names_another_and_no_family_lists_reagents() -> None:
    """ADR PL-0008: nodes link only as substitutes; reagents attach to products only."""
    raw = yaml.safe_load((DATA / "precursors.yaml").read_text(encoding="utf-8"))
    allowed = {"id", "key", "name", "control_list", "source_region", "cost_cents"} | {
        "scheduling_risk_bp",
        "tracking",
        "substitutes",
        "available_from",
    }
    for p in raw["precursors"]:
        assert set(p) <= allowed, p["key"]
    families = yaml.safe_load((DATA / "process_families.yaml").read_text(encoding="utf-8"))
    for f in families["families"]:
        assert "requires" not in f and "reagents" not in f, f["key"]
    categories = {c.key for c in load_game_data(DATA).reagent_categories.categories}
    for f in families["families"]:
        assert not categories.intersection(f["accepts"]), f["key"]


def test_fentanyl_and_its_family_and_precursors_open_in_2013(data: GameData) -> None:
    fam = data.process_families.by_key("synthetic_opioid_era")
    assert fam is not None and fam.available_from == (2013, 1)
    for key in fam.accepts:
        node = data.precursors.by_key(key)
        assert node is not None and node.available_from >= (2013, 1)


def test_four_equipment_tiers_lowest_first(data: GameData) -> None:
    tiers = data.equipment_tiers.tiers
    keys = [t.key for t in tiers]
    assert keys == ["makeshift", "small_lab", "industrial", "pharmaceutical_grade"]
    assert [t.capacity_lots for t in tiers] == sorted(t.capacity_lots for t in tiers)


def test_four_quality_tiers(data: GameData) -> None:
    sb = data.balance.supply
    assert [t.key for t in sb.quality_tiers] == ["low", "standard", "high", "premium"]
    assert sb.tier_index(0) == 1 and sb.tier_index(2500) == 2 and sb.tier_index(10_000) == 4


@pytest.mark.parametrize("name", SUPPLY_FILES)
def test_every_supply_value_is_tagged(name: str) -> None:
    missing = _untagged(DATA / name)
    assert missing == [], "\n".join(missing)


@pytest.mark.parametrize(
    ("file", "old", "new"),
    [
        ("precursors.yaml", "substitutes: [pseudoephedrine]", "substitutes: [unknown_node]"),
        ("precursors.yaml", "available_from: [2013, 1]", "available_from: [2013, 14]"),
        ("precursors.yaml", "tracking: 5", "tracking: 6"),
        ("reagent_categories.yaml", "key: bulk_solvents", "key: cultivation_inputs"),
        ("process_families.yaml", "accepts: [p2p]", "accepts: [unknown_node]"),
        ("process_families.yaml", "product: fentanyl", "product: heroin"),
        ("process_families.yaml", "available_from: [2013, 1]", "available_from: [2012, 1]"),
        ("equipment_tiers.yaml", "capacity_lots: 40,", "capacity_lots: 0,"),
        ("equipment_tiers.yaml", "{ id: 2, key: small_lab", "{ id: 9, key: small_lab"),
        ("products.yaml", "requires: [cultivation_inputs]", "requires: [fertile_soil]"),
        ("products.yaml", "bulk: 4", "bulk: 9"),
        ("products.yaml", "{ us_southwest: 4000 }", "{}"),
        ("markets.yaml", "base_lots: 3000", "base_lots: 0"),
        ("balance.yaml", "tiers: [industrial, pharmaceutical_grade]", "tiers: [industrial, mega]"),
        ("balance.yaml", "    family: field_cultivation", "    family: p2p_era"),
        ("balance.yaml", "{ producer: small_lab }", "{ producer: industrial_lab }"),
        ("balance.yaml", "quality_crew_bp: 4000", "quality_crew_bp: 5000"),
        ("balance.yaml", "    producer: 1.0\n    cell_leader: 0.5", "    chemist: 1.0\n"),
    ],
)  # fmt: skip
def test_invalid_supply_data_fails_at_load(tmp_path: Path, file: str, old: str, new: str) -> None:
    folder = tmp_path / "data"
    shutil.copytree(DATA, folder)
    text = (folder / file).read_text(encoding="utf-8")
    assert old in text
    (folder / file).write_text(text.replace(old, new, 1), encoding="utf-8")
    with pytest.raises(InvalidDataError):
        load_game_data(folder)

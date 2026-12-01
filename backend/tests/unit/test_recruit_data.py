"""PL-M1b's balance sections (sub-task 2): regions, pay, hiring, channels, morale and
desertion load through the DataRegistry and are checked across sections; invalid data fails
at load."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from simcore.kernel.errors import InvalidDataError

from plaza.loader import load_game_data
from plaza.sim.data_models import GameData

DATA = Path(__file__).resolve().parents[2] / "plaza" / "data"


def test_regions_are_the_zones_and_home_is_the_producing_region(data: GameData) -> None:
    regions = data.balance.regions
    assert [r.zone for r in regions.zones] == [z.id for z in data.plazas.zones]
    assert regions.home == "producing_region" and regions.home_id == 1
    assert [r.pay_index_bp for r in regions.zones] == [10_000, 13_000, 25_000]


def test_every_paid_rank_has_a_rate_and_the_leader_none(data: GameData) -> None:
    rates = data.balance.pay.rank_rate_cents
    assert list(rates) == ["associate", "member", "cell_leader", "lieutenant", "council"]
    assert "leader" not in rates


def test_channels(data: GameData) -> None:
    ch = data.balance.channels
    assert set(ch) == {"vouched", "recruiter"}
    assert ch["vouched"].role is None and ch["recruiter"].role == "recruiter"
    assert ch["vouched"].knowledge == ("reference_check",)
    assert ch["recruiter"].knowledge == ("interview",)


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("zone: transit_corridor, pay_index_bp", "zone: nowhere, pay_index_bp"),
        ("    council: 400000\n", ""),
        ("    lookout: 8000\n", "    lookout: 8000\n    smuggler: 9000\n"),
        ("knowledge: [reference_check]", "knowledge: [hunch]"),
        ("role: recruiter }", "role: banker }"),
        ("rank_mix: { associate: 4, member: 1 }", "rank_mix: { associate: 4, boss: 1 }"),
        ("policy_limits_bp: [7000, 15000]", "policy_limits_bp: [12000, 15000]"),
        ("home: producing_region", "home: moon"),
        ("prospects_levels: [associate, member]", "prospects_levels: [associate, boss]"),
    ],
)
def test_invalid_recruitment_data_fails_at_load(tmp_path: Path, old: str, new: str) -> None:
    folder = tmp_path / "data"
    shutil.copytree(DATA, folder)
    path = folder / "balance.yaml"
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    with pytest.raises(InvalidDataError):
        load_game_data(folder)

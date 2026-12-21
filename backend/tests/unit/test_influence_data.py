"""Influence's data (PL-M16 sub-task 1; ADR PL-0016): `influence.yaml` and the `influence`
balance section load and are cross-checked, and no label, summary or template names a real
agency, office, party, statute, rank or person (PL-0008 section 3)."""

from __future__ import annotations

import re

import pytest
from pydantic import ValidationError
from simcore.data import DataSet
from simcore.kernel.errors import InvalidDataError

from plaza.sim.data_models import GameData, check_consistency
from plaza.sim.influence_data import BP, RELIEF_KEYS, InfluenceBalance, InfluenceFile
from tests.unit.test_world_cycles import REAL_NAMES

# Office and rank words no influence string may carry: reach is the organisation's level, and
# no official is ever an actor (brief, "Content rules for this milestone"). For Reece's review.
OFFICE_WORDS = (
    r"\bsheriff", r"\bmayor", r"\bgovernor", r"\bjudge", r"\bprosecutor", r"\bcommander",
    r"\bchief\b", r"\bminister", r"\bsenator", r"\bdeputy", r"\bofficer", r"\bofficial",
    r"\bcaptain\b", r"\bcolonel\b", r"\bgeneral\b", r"\bcommissioner", r"\bmagistrate",
    r"\bcongress", r"\blegislat", r"\bmunicipal", r"\bfederal", r"\bpolic[ií]a\b",
    r"\baduana", r"\bbribe", r"\bpayoff", r"\bkickback", r"\benvelope", r"\bcontact\b",
)  # fmt: skip


def influence_strings(data: GameData) -> list[str]:
    """Every string the influence data shows."""
    out = list(data.influence.level_labels)
    for inst in data.influence.institutions:
        out += [inst.label, inst.summary]
    out += list(data.balance.influence.bands.labels)
    return out


def lint(texts: list[str]) -> None:
    for text in texts:
        for pattern in (*REAL_NAMES, *OFFICE_WORDS):
            assert not re.search(pattern, text, re.IGNORECASE), (pattern, text)


def _with(data: GameData, **sections: object) -> GameData:
    parts = dict(data._set._sections)
    parts.update(sections)
    return GameData(DataSet(parts))  # type: ignore[arg-type]


def test_the_data_loads_with_four_institutions(data: GameData) -> None:
    keys = [i.key for i in data.influence.institutions]
    assert keys == ["police", "customs", "courts", "politics"]
    assert data.influence.index_of("courts") == 2
    customs = data.influence.institution("customs")
    assert customs is not None and set(customs.kinds) == {"port", "crossing"}
    assert sorted(k for i in data.influence.institutions for k in i.lowers) == sorted(RELIEF_KEYS)
    assert data.influence.lowered_by("seizure").key == "customs"


def test_customs_exists_in_the_ports_and_crossings_only(data: GameData) -> None:
    kinds = set(data.influence.institution("customs").kinds)  # type: ignore[union-attr]
    plazas = [p.name for p in data.plazas.plazas if p.kind in kinds]
    assert len(plazas) == 5


def test_levels_and_reliefs(data: GameData) -> None:
    bal = data.balance.influence
    assert bal.points_per_level * bal.max_level == BP
    assert [bal.level_of(p) for p in (0, 1999, 2000, 9999, 10_000)] == [0, 0, 1, 4, 5]
    assert len(data.influence.level_labels) == bal.max_level + 1
    for key, term in bal.relief.items():
        assert term.at(0) == 0, key
        assert term.at(bal.max_level) <= term.cap_bp, key
    arrests = bal.relief["raid_arrests"]
    assert [arrests.at(lv) for lv in range(6)] == [0, 0, 0, 1, 1, 1]


def test_strings_name_no_real_body_office_rank_or_person(data: GameData) -> None:
    lint(influence_strings(data))


def test_the_lint_catches_an_office(data: GameData) -> None:
    with pytest.raises(AssertionError):
        lint(["The mayor's office"])
    with pytest.raises(AssertionError):
        lint(["Customs and Border Protection"])


def test_an_institution_missing_its_cost_is_refused(data: GameData) -> None:
    bal = data.balance.influence
    costs = {k: v for k, v in bal.cost_cents.items() if k != "courts"}
    broken = data.balance.model_copy(
        update={"influence": bal.model_copy(update={"cost_cents": costs})}
    )
    with pytest.raises(InvalidDataError, match="cost_cents"):
        check_consistency(_with(data, balance=broken))


def test_a_reset_for_an_unknown_institution_is_refused(data: GameData) -> None:
    bal = data.balance.influence
    reset = bal.reset.model_copy(update={"cycle": {"army": 5000}})
    broken = data.balance.model_copy(update={"influence": bal.model_copy(update={"reset": reset})})
    with pytest.raises(InvalidDataError, match="unknown institution"):
        check_consistency(_with(data, balance=broken))


def test_schemas_refuse_bad_shapes(data: GameData) -> None:
    raw = data.balance.influence.model_dump()
    raw["relief"]["seizure"] = {"per_level_bp": 800, "cap_bp": 100}
    with pytest.raises(ValidationError, match="cap"):
        InfluenceBalance.model_validate(raw)
    raw = data.balance.influence.model_dump()
    raw["points_per_level"] = 1000
    with pytest.raises(ValidationError, match="points_per_level"):
        InfluenceBalance.model_validate(raw)
    file = data.influence.model_dump()
    file["institutions"][1]["lowers"] = ["seizure", "case_late"]
    with pytest.raises(ValidationError, match="one institution only"):
        InfluenceFile.model_validate(file)
    file = data.influence.model_dump()
    file["institutions"][0]["kinds"] = ["harbour"]
    with pytest.raises(ValidationError, match="unknown plaza kinds"):
        InfluenceFile.model_validate(file)

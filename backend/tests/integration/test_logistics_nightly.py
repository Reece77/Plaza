"""Nightly: PL-M3c's named-shipment calibration (sub-task 10; ADR PL-0011). Over seeds 1-10,
the logistics reference player (`tests.logistics_reference`) averages 1 to 2 named shipments a
month in its stage-2 months and 3 to 5 in its stage-3 months, cargo and cash together."""

from __future__ import annotations

import pytest

from tests.logistics_reference import readings


@pytest.mark.nightly
@pytest.mark.xfail(
    strict=False,
    reason=(
        "PL-M10c (Reece, 2026-12-19): with every dirty-book cost gated on cash (ADR PL-0020 "
        "section 2) this player, which hires without a budget, reads 0.29 at stage 2 and 2.41 "
        "at stage 3. PL-M20 (question 8) reads T-M3c-1 and T-M3c-2 on players that stay "
        "solvent, in the guarded calibration"
    ),
)
def test_named_shipments_by_stage() -> None:
    by_stage = readings(range(1, 11))
    stage2, months2 = by_stage[2]
    stage3, months3 = by_stage[3]
    assert months2 > 0 and months3 > 0
    assert 1.0 <= stage2 <= 2.0, stage2
    assert 3.0 <= stage3 <= 5.0, stage3
    assert by_stage[1][0] == 0  # nothing is named at stage 1 (spec 3)

"""PL-M13's history to 2025 (brief sub-tasks 2-4; ADR PL-0019): v1's demand unchanged, the
2017-2025 demand points on dossier v2's stated rules, and the agency's answers dated after v1."""

from __future__ import annotations

import math

from plaza.sim.data_models import GameData

# v1's game indexes, 2006-2016, exactly as PL-M10 (v1.0.0) shipped them
V1 = {
    "cannabis": (100, 97, 109, 115, 124, 124, 124, 129, 113, 87, 66),
    "methamphetamine": (100, 82, 68, 73, 73, 68, 77, 95, 105, 132, 123),
    "fentanyl": (100, 180, 310, 620),  # from 2013
    "cocaine": (100, 83, 67, 60, 53, 50, 47, 41, 41, 41, 41),
    "heroin": (100, 94, 100, 116, 113, 113, 119, 129, 125, 111, 99),
}
# dossier v2 section 1.6: death rates, 2016 = 100, for 2017-2024
PSYCHOSTIMULANT = (133, 163, 208, 313, 417, 433, 442, 354)
COCAINE = (134, 141, 153, 188, 228, 256, 269, 197)
SYNTHETIC = (145, 160, 184, 287, 352, 366)  # to 2022; capped after
HEROIN_ROW = (87, 82, 76, 64, 53, 48, 45, 45)  # dossier v2 1.6's game row
# dossier v2 section 4.1: CBP marijuana seizures, pounds, FY2016-FY2025
CBP = (1809433, 1227858, 760449, 556399, 582413, 319447, 154797, 149582, 174991, 185004)


def _points(data: GameData, product: str) -> dict[int, int]:
    market = data.markets.market("us_southwest")
    assert market is not None
    series = market.series(product)
    assert series is not None
    return {p.year: p.index for p in series.points}


def test_v1_demand_is_unchanged(data: GameData) -> None:
    for product, row in V1.items():
        pts = _points(data, product)
        first = 2013 if product == "fentanyl" else 2006
        assert tuple(pts[y] for y in range(first, 2017)) == row, product


def test_methamphetamine_and_cocaine_rise_by_half_their_death_index_in_logs(
    data: GameData,
) -> None:
    for product, deaths in (("methamphetamine", PSYCHOSTIMULANT), ("cocaine", COCAINE)):
        pts = _points(data, product)
        base = pts[2016]
        for year, rate in zip(range(2017, 2025), deaths, strict=True):
            assert pts[year] == round(base * math.sqrt(rate / 100)), (product, year)
        assert pts[2025] == pts[2024]  # no 2025 split by drug


def test_fentanyl_follows_the_death_index_capped_from_2023(data: GameData) -> None:
    pts = _points(data, "fentanyl")
    for year, rate in zip(range(2017, 2023), SYNTHETIC, strict=True):
        assert pts[year] == round(pts[2016] * rate / 100), year
    assert pts[2023] == pts[2024] == pts[2025] == pts[2022]


def test_heroin_follows_the_dossier_row_and_bottoms_at_45(data: GameData) -> None:
    pts = _points(data, "heroin")
    assert tuple(pts[y] for y in range(2017, 2025)) == HEROIN_ROW
    assert pts[2025] == 45


def test_imported_cannabis_follows_cbp_seizures(data: GameData) -> None:
    pts = _points(data, "cannabis")
    for year, lb in zip(range(2017, 2026), CBP[1:], strict=True):
        assert pts[year] == round(pts[2016] * lb / CBP[0]), year


def test_fentanyl_overtakes_heroin_and_demand_ends_in_2025(data: GameData) -> None:
    assert data.markets.last_year == 2025
    fen, her = _points(data, "fentanyl"), _points(data, "heroin")
    shares = [fen[y] * 300 / (fen[y] * 300 + her[y] * 1200) for y in range(2016, 2026)]
    assert shares == sorted(shares)  # fentanyl's share of opioid lots never falls


def test_the_agency_answers_nothing_new_inside_v1(data: GameData) -> None:
    """PL-M13's answers are all dated 2017 or later; v1's are the 2006-2016 ones it shipped."""
    (agency,) = data.agencies.agencies
    v1 = [r for r in agency.responses if _year(data, r.shock) <= 2016]
    late = [r for r in agency.responses if _year(data, r.shock) >= 2017]
    assert len(v1) == 8  # v1.0.0's eight answers
    assert len(late) == 16  # brief section 3
    assert [r.shock for r in agency.responses[: len(v1)]] == [r.shock for r in v1]
    designation = [r for r in late if r.era == "designation"]
    assert [r.shock for r in designation] == ["us_border_emergency_2025"]


def _year(data: GameData, shock_id: str) -> int:
    shock = data.policy_shocks.shock(shock_id)
    assert shock is not None
    return shock.ym[0]

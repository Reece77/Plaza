"""The v1 world's seed data (PL-M0b): the map, products, market demand, route methods, the
agency and the policy timeline load and validate, agree with the dossier's figures, and carry
an S, D or A tag on every value."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

import pytest
import yaml
from simcore.kernel.errors import InvalidDataError

from plaza.loader import load_game_data
from plaza.sim.data_models import GameData

DATA = Path(__file__).resolve().parents[2] / "plaza" / "data"
WORLD_FILES = (
    "plazas.yaml",
    "products.yaml",
    "markets.yaml",
    "routes.yaml",
    "agencies.yaml",
    "policy_shocks.yaml",
    "front_types.yaml",  # PL-M4
)
# Keys whose values are labels or references, not facts: they need no S, D or A tag.
LABEL_KEYS = frozenset(
    {"id", "key", "name", "short_name", "title", "role", "source", "url"}
    | {"checked", "result", "note", "product", "shock", "dossier"}  # PL-M13: dossier, a reference
)
TAG = re.compile(r"\[(S|D|A)\]")
V1_LAST_YEAR = 2016  # v1's research span (dossier v1); PL-M13 extends it to 2025


# --- the map -------------------------------------------------------------------------------


def test_the_map_has_24_plazas_in_three_zones(data: GameData) -> None:
    m = data.plazas
    assert len(m.plazas) == 24
    assert [z.id for z in m.zones] == ["producing_region", "transit_corridor", "consumer_market"]
    counts = {z.id: sum(p.zone == z.id for p in m.plazas) for z in m.zones}
    assert all(n >= 6 for n in counts.values()), counts
    assert [p.id for p in m.plazas] == list(range(1, 25))
    assert {p.kind for p in m.plazas} == {"district", "crossing", "port", "corridor"}


def test_the_map_is_connected_and_crossings_join_mexico_and_the_us(data: GameData) -> None:
    m = data.plazas
    neighbours = m.neighbours()
    seen, todo = {m.plazas[0].key}, [m.plazas[0].key]
    while todo:
        for nxt in neighbours[todo.pop()]:
            if nxt not in seen:
                seen.add(nxt)
                todo.append(nxt)
    assert seen == {p.key for p in m.plazas}
    crossings = [p for p in m.plazas if p.kind == "crossing"]
    assert len(crossings) >= 4
    by_key = {p.key: p for p in m.plazas}
    for crossing in crossings:
        assert {by_key[n].country for n in neighbours[crossing.key]} == {"MX", "US"}
    # The border separates the zones: only crossings touch both countries.
    for edge in m.edges:
        a, b = by_key[edge.a], by_key[edge.b]
        if a.country != b.country:
            assert "crossing" in (a.kind, b.kind), edge


def test_the_market_plazas_are_market_districts(data: GameData) -> None:
    market = data.markets.market("us_southwest")
    assert market is not None
    for key in market.plazas:
        plaza = data.plazas.plaza(key)
        assert plaza is not None
        assert (plaza.zone, plaza.country) == ("consumer_market", "US")


# --- products and demand -------------------------------------------------------------------


def test_three_products_and_fentanyl_unlocks_in_2013(data: GameData) -> None:
    products = {p.key: p for p in data.products.products}
    # PL-M7c: heroin and cocaine join, always traded
    assert list(products) == ["cannabis", "methamphetamine", "fentanyl", "heroin", "cocaine"]
    assert products["heroin"].unlock_ym == products["cocaine"].unlock_ym == (2006, 1)
    assert products["cannabis"].unlock_ym == (2006, 1)
    assert products["methamphetamine"].unlock_ym == (2006, 1)
    assert products["fentanyl"].unlock_ym[0] == 2013


def test_demand_covers_2006_to_2025(data: GameData) -> None:
    """v1 covered 2006-2016; PL-M13 extends every series to 2025 (dossier v2)."""
    market = data.markets.market("us_southwest")
    assert market is not None
    for key, first in (("cannabis", 2006), ("methamphetamine", 2006), ("fentanyl", 2013)):
        series = market.series(key)
        assert series is not None
        assert [p.year for p in series.points] == list(range(first, 2026))


def test_national_indexes_are_derived_from_rand_spending(data: GameData) -> None:
    """Dossier section 2: each national index is RAND's spending over 2006's, rounded."""
    market = data.markets.market("us_southwest")
    assert market is not None
    for key in ("cannabis", "methamphetamine"):
        series = market.series(key)
        assert series is not None
        base = series.points[0].spend_bn
        assert base is not None
        for point in series.points:
            if point.year > V1_LAST_YEAR:  # RAND ends in 2016; later points: test_history.py
                continue
            assert point.spend_bn is not None
            national = point.national if point.national is not None else point.index
            assert national == round(100 * point.spend_bn / base), (key, point.year)


def test_imported_cannabis_follows_national_to_2013_then_falls_with_each_wave(
    data: GameData,
) -> None:
    market = data.markets.market("us_southwest")
    assert market is not None
    series = market.series("cannabis")
    assert series is not None
    points = {p.year: p for p in series.points}
    for year in range(2006, 2014):
        assert points[year].index == points[year].national
    # From 2014 the imported index compounds every wave already biting.
    level = 100 * points[2013].spend_bn / points[2006].spend_bn  # type: ignore[operator]
    for year in range(2014, 2017):
        for wave in market.legalisation_waves:
            if wave.decline_from_year <= year:
                level *= 1 - wave.annual_decline_bp / 10_000
        assert points[year].index == round(level), year
        assert points[year].index < points[year - 1].index
        assert points[year].national is not None
        assert points[year].index < points[year].national  # type: ignore[operator]
    waves = [w.shock for w in market.legalisation_waves]
    assert waves == ["us_cannabis_votes_2012", "us_cannabis_votes_2014", "us_cannabis_votes_2016"]


def test_fentanyl_demand_follows_the_cdc_rate(data: GameData) -> None:
    market = data.markets.market("us_southwest")
    shock = data.policy_shocks.shock("us_synthetic_opioids_2013")
    assert market is not None and shock is not None and shock.figures is not None
    series = market.series("fentanyl")
    assert series is not None
    base = shock.figures[2013]
    for point in series.points:
        if point.year > V1_LAST_YEAR:  # PL-M13's points follow dossier v2: test_history.py
            continue
        assert point.index == round(100 * shock.figures[point.year] / base)


# --- routes and the agency -----------------------------------------------------------------


def test_the_seven_route_methods_of_the_spec(data: GameData) -> None:
    keys = [m.key for m in data.routes.methods]
    assert keys == [
        "maritime",
        "semi_submersible",
        "tunnel",
        "cross_border_trucking",
        "mail_and_parcel",
        "air",
        "cash_smuggling",
    ]
    cash = {m.key for m in data.routes.methods if "cash" in m.carries}
    assert "cash_smuggling" in cash


def test_one_fictional_us_agency(data: GameData) -> None:
    (agency,) = data.agencies.agencies
    assert agency.fictional is True
    assert agency.country == "US"
    real = {"drug enforcement administration", "dea", "customs and border protection", "fbi"}
    assert agency.name.lower() not in real and agency.short_name.lower() not in real


# --- the policy timeline -------------------------------------------------------------------


def test_the_timeline_spans_2005_to_2025_in_date_order(data: GameData) -> None:
    shocks = data.policy_shocks.shocks
    assert shocks[0].ym[0] == 2005
    assert shocks[-1].ym[0] == 2025  # PL-M13: dossier v2 to 2025
    assert [s.ym for s in shocks] == sorted(s.ym for s in shocks)
    assert len([s for s in shocks if s.ym[0] <= 2016]) >= 15
    assert len([s for s in shocks if s.ym[0] >= 2017]) >= 40


def test_every_shock_carries_its_source_and_verification(data: GameData) -> None:
    sources = {s.key: s for s in data.policy_shocks.sources}
    for shock in data.policy_shocks.shocks:
        assert shock.source in sources
        if shock.ym[0] >= 2017:
            # PL-M13 re-opened dossier v2's sources on 2026-12-19. A source whose address is
            # left out (it carries an official's name) keeps the dossier's own check.
            assert shock.verification.checked == "2026-12-19"
            assert shock.dossier, shock.id
            url = sources[shock.source].url
            assert url.startswith("https://") or (
                "left out" in url and shock.verification.result == "dossier_checked"
            ), shock.id
        else:
            assert sources[shock.source].url.startswith("https://")
            # PL-M0b checked the timeline on 2026-12-01; PL-M7c's heroin shock on 2026-12-09
            added = "2026-12-09" if shock.id == "us_heroin_deaths_2010" else "2026-12-01"
            assert shock.verification.checked == added
            assert shock.dossier is None
        assert shock.verification.note


def test_the_2017_2025_entries_name_no_platform_or_organisation(data: GameData) -> None:
    """Dossier v2 section 9 (Reece, 2026-12-13): game data gives encrypted platforms and
    operations generic labels, and designated organisations as counts."""
    banned = ("encrochat", "sky ecc", "trojan shield", "anom", "ghost", "matrix", "southern spear")
    for shock in data.policy_shocks.shocks:
        text = f"{shock.title} {shock.effect} {shock.verification.note}".lower()
        for word in banned:
            assert word not in text, (shock.id, word)
    for source in data.policy_shocks.sources:
        for word in banned:
            assert word.replace(" ", "") not in source.url.lower().replace("-", ""), source.key


def test_an_unconfirmed_shock_dates_to_an_assumption() -> None:
    """A confirmed entry's date is S; where the source does not carry the entry, A. A partly
    confirmed entry may keep an S date (its note says which part is assumed)."""
    raw = yaml.safe_load((DATA / "policy_shocks.yaml").read_text(encoding="utf-8"))
    results = {s["id"]: s["verification"]["result"] for s in raw["shocks"]}
    current = None
    for line in (DATA / "policy_shocks.yaml").read_text(encoding="utf-8").splitlines():
        if line.startswith("  - id: "):
            current = line.split(": ", 1)[1]
        elif current and line.strip().startswith("ym:"):
            tag = TAG.search(line)
            assert tag is not None
            want = {"confirmed": "S", "not_in_source": "A"}.get(results[current])
            assert want in (None, tag.group(1)), current


# --- tags ----------------------------------------------------------------------------------


def _untagged(path: Path) -> list[str]:
    """Every line holding a value that is not a label and carries no [S], [D] or [A] tag."""
    missing = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        body, _, comment = line.partition(" #")
        body = body.strip().removeprefix("- ")
        if not body or body.startswith("#"):
            continue
        parsed = yaml.safe_load(body)
        if not isinstance(parsed, dict):
            continue
        facts = {k for k, v in parsed.items() if v is not None and k not in LABEL_KEYS}
        if facts and not TAG.search(comment):
            missing.append(f"{path.name}:{number}: {line.strip()}")
    return missing


@pytest.mark.parametrize("name", WORLD_FILES)
def test_every_value_is_tagged(name: str) -> None:
    missing = _untagged(DATA / name)
    assert missing == [], "\n".join(missing)


def test_the_tag_check_bites(tmp_path: Path) -> None:
    sample = tmp_path / "sample.yaml"
    sample.write_text(
        "a:\n  - { id: 1, name: X, kind: port }\n  - { id: 2, name: Y, kind: port }  # [A]\n"
        "  - { key: k, title: T, url: u }\nb: 3  # [S] sourced\n",
        encoding="utf-8",
    )
    assert _untagged(sample) == ["sample.yaml:2: - { id: 1, name: X, kind: port }"]


# --- invalid data fails at load ------------------------------------------------------------


@pytest.mark.parametrize(
    ("file", "old", "new"),
    [
        # plazas.yaml
        ("plazas.yaml", "{ a: el_paso, b: albuquerque }", "{ a: el_paso, b: santa_fe }"),
        ("plazas.yaml", "{ a: el_paso, b: albuquerque }", "{ a: el_paso, b: el_paso }"),
        ("plazas.yaml", "{ a: el_paso, b: albuquerque }", "{ a: el_paso, b: interstate_10 }"),
        ("plazas.yaml", "  - { a: el_paso, b: albuquerque }  # [A]\n", ""),  # disconnected
        ("plazas.yaml", "{ a: ciudad_juarez, b: el_paso }", "{ a: ciudad_juarez, b: durango }"),
        ("plazas.yaml", "kind: district, lat: 35.1", "kind: suburb, lat: 35.1"),
        ("plazas.yaml", "{ id: 24, key: albuquerque", "{ id: 23, key: albuquerque"),
        # products.yaml
        ("products.yaml", "unlock_ym: [2013, 1]", "unlock_ym: [2013, 13]"),
        ("products.yaml", "kind: emerging_synthetic", "kind: designer"),
        # markets.yaml
        ("markets.yaml", "national: 100, index: 100 }", "national: 100, index: 99 }"),
        ("markets.yaml", "- { year: 2010, spend_bn: 16, index: 73 }", "#"),
        ("markets.yaml", "plazas: [tucson,", "plazas: [hermosillo,"),
        ("markets.yaml", "- product: fentanyl", "- product: heroin"),
        ("markets.yaml", "shock: us_cannabis_votes_2016", "shock: us_cannabis_votes_2018"),
        ("markets.yaml", "national_share_bp: 1750", "national_share_bp: 0"),
        # routes.yaml
        ("routes.yaml", "capacity: 5, cost: 2", "capacity: 6, cost: 2"),
        ("routes.yaml", "carries: [cash]", "carries: [people]"),
        # agencies.yaml
        ("agencies.yaml", "fictional: true", "fictional: false"),
        ("agencies.yaml", "level_bp: 5500 }", "level_bp: 10500 }"),  # PL-M7c: a level above 10,000
        ("agencies.yaml", "product: fentanyl, level_bp", "product: heroin, level_bp"),  # twice
        # policy_shocks.yaml
        ("policy_shocks.yaml", "source: ndic_2010\n", "source: a_rumour\n"),
        ("policy_shocks.yaml", "ym: [2016, 11]", "ym: [2004, 11]"),  # out of date order
        ("policy_shocks.yaml", "result: partly", "result: probably"),
    ],
)  # fmt: skip
def test_invalid_world_data_fails_at_load(tmp_path: Path, file: str, old: str, new: str) -> None:
    folder = tmp_path / "data"
    shutil.copytree(DATA, folder)
    text = (folder / file).read_text(encoding="utf-8")
    assert old in text
    (folder / file).write_text(text.replace(old, new, 1), encoding="utf-8")
    with pytest.raises(InvalidDataError):
        load_game_data(folder)

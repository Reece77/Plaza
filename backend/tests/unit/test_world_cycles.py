"""PL-M13's generated years (brief sub-task 5; ADR PL-0019): the seeded calendar on row 36
`policy`, its fixed draws, its effects' bounds, the demand steps and the title lint."""

from __future__ import annotations

import itertools
import re
from dataclasses import dataclass, field, replace

from hypothesis import given, settings
from hypothesis import strategies as st
from simcore.kernel.calendar import ym_to_turn
from simcore.kernel.rng import RngFactory

from plaza.sim.agency import Answer, _answer, apply_shocks, ensure_agency
from plaza.sim.agency_state import AgencyState
from plaza.sim.data_models import GameData
from plaza.sim.streams import TABLE, rng_factory
from plaza.sim.world import (
    DRAWS_PER_KIND,
    WORLD_ENTRY,
    WORLD_NOTICE,
    WorldEntry,
    calendar,
    demand_factor_bp,
    entries_due,
    is_generated,
    world_month,
)
from plaza.sim.world_cycles_data import BP, DemandStep
from tests.support import play

START = (2006, 1)

# Real offices, bodies, statutes, parties and countries a generated title must never name
# (ADR PL-0019: no forecast of real policy is presented as fact). For Reece's review.
REAL_NAMES = (
    r"\bDEA\b", r"drug enforcement administration", r"\bFBI\b", r"\bCBP\b",
    r"customs and border protection", r"homeland security", r"\bcongress\b", r"\bsenate\b",
    r"white house", r"\bpresident\b", r"\bgovernor\b", r"republican", r"democrat",
    r"\bmorena\b", r"\bPRI\b", r"\bPAN\b", r"\bact\b", r"executive order", r"supreme court",
    r"united nations", r"\bUN\b", r"commission on narcotic drugs", r"europol", r"eurojust",
    r"national guard", r"guardia nacional", r"\bmexic\w*", r"united states", r"\bUS\b",
    r"\bamerica\w*", r"\bchina\b", r"\bchinese\b", r"\bcanad\w*", r"\bcolombia\w*",
    r"\bcalifornia\b", r"\barizona\b", r"\btexas\b", r"\bnew mexico\b", r"\bsinaloa\b",
)  # fmt: skip


def test_the_same_seed_gives_the_same_calendar_and_seeds_differ(data: GameData) -> None:
    one = calendar(rng_factory(1), data, START)
    assert one == calendar(rng_factory(1), data, START)
    others = {calendar(rng_factory(seed), data, START) for seed in range(2, 7)}
    assert len(others | {one}) > 1


def test_seed_1s_calendar_is_recorded(data: GameData) -> None:
    """Printed in the brief's Decisions made; a change to it is a change to every game. From
    PL-M18 the calendar runs on to 2065 for dynasty mode, and its years to 2035 are unchanged."""
    made = calendar(rng_factory(1), data, START)
    got = [(e.ym, e.kind, e.outcome) for e in made if e.ym <= (2035, 12)]
    assert any(e.ym[0] > 2035 for e in made)
    assert got == [
        ((2027, 8), "enforcement_surge", "start"),
        ((2027, 9), "network_takedown", "start"),
        ((2028, 8), "precursor_control", "start"),
        ((2029, 8), "enforcement_surge", "end"),
        ((2030, 1), "legalisation_debate", "failed"),
        ((2030, 2), "asset_tracing_era", "start"),
        ((2030, 7), "analytics_era", "start"),
        ((2033, 5), "legalisation_debate", "failed"),
        ((2033, 10), "enforcement_surge", "start"),
        ((2035, 10), "enforcement_surge", "end"),
    ]


@dataclass
class _Gen:
    log: list[str] = field(default_factory=list)

    def random(self) -> float:
        self.log.append("random")
        return 0.0  # every kind starts, in January, on its first variant, passing


@dataclass
class _Rng:
    streams: list[tuple[int, str, tuple[int, ...]]] = field(default_factory=list)
    gens: list[_Gen] = field(default_factory=list)

    def stream(self, turn: int, name: str, *key: int) -> _Gen:
        self.streams.append((turn, name, key))
        self.gens.append(_Gen())
        return self.gens[-1]


def test_one_policy_stream_a_year_and_four_uniforms_a_kind(data: GameData) -> None:
    """The draw count never depends on outcomes: each year from 2026 takes stream `policy`
    keyed (year,) at its January, and four uniforms for every kind."""
    rng = _Rng()
    calendar(rng, data, START)  # type: ignore[arg-type]
    wc = data.world_cycles
    years = range(wc.first_year, wc.last_year + 1)
    assert rng.streams == [(ym_to_turn(y, 1, START), "policy", (y,)) for y in years]
    assert {len(g.log) for g in rng.gens} == {DRAWS_PER_KIND * len(wc.kinds)}
    assert TABLE.id_of("policy") == 36  # PL-0009's reserved row


def test_nothing_is_drawn_before_the_generated_years(data: GameData) -> None:
    rng = _Rng()
    for year in range(2006, data.world_cycles.first_year):
        assert entries_due(rng, data, START, (year, 12)) == ()  # type: ignore[arg-type]
        world_month(rng, data, START, 0, (year, 6))  # type: ignore[arg-type]
    assert rng.streams == []


def test_kinds_keep_their_cooldowns_and_eras_start_once(data: GameData) -> None:
    kinds = {k.key: k for k in data.world_cycles.kinds}
    for seed in range(1, 41):
        starts: dict[str, list[int]] = {}
        for e in calendar(rng_factory(seed), data, START):
            if e.outcome != "end":
                starts.setdefault(e.kind, []).append(e.ym[0])
        for key, years in starts.items():
            k = kinds[key]
            assert years[0] >= k.first_year
            if k.once:
                assert len(years) == 1, (seed, key)
            for a, b in itertools.pairwise(years):
                assert b - a > k.lasts_years + k.cooldown_years, (seed, key, years)


@settings(max_examples=60, deadline=None)
@given(seed=st.integers(min_value=0, max_value=2**31 - 1))
def test_generated_entries_stay_in_bounds(data: GameData, seed: int) -> None:
    """Any seed: entries in the generated years, in date order with unique ids; the agency's
    levels stay in 0-10,000 whatever they start at; demand factors stay in (0, 1]."""
    rng = RngFactory(seed, TABLE, exact=True)
    entries = calendar(rng, data, START)
    wc = data.world_cycles
    assert [e.ym for e in entries] == sorted(e.ym for e in entries)
    assert len({e.id for e in entries}) == len(entries)
    ag = AgencyState(priorities=(("cannabis", BP), ("fentanyl", 0), ("methamphetamine", BP)))
    for e in entries:
        assert wc.first_year <= e.ym[0] <= wc.last_year and 1 <= e.ym[1] <= 12
        ag = _answer(ag, data, 0, e.id, Answer(0, e.pressure_bp, e.points, e.levels, None))
        assert all(0 <= v <= BP for _, v in ag.priorities)
        assert 0 <= ag.pressure_bp <= BP
    for year in range(wc.first_year, wc.last_year + 1):
        assert 0 < demand_factor_bp(entries, "cannabis", year) <= BP
        assert demand_factor_bp(entries, "fentanyl", year) == BP


def test_a_passing_debate_steps_demand_down_from_the_next_january() -> None:
    step = DemandStep(product="cannabis", annual_decline_bp=1000, years=3)
    e = WorldEntry("seeded:2027:legalisation_debate:0", (2027, 5), "legalisation_debate",
                   "legalisation", "passed", "t", demand=step)  # fmt: skip
    got = [demand_factor_bp((e,), "cannabis", y) for y in range(2026, 2033)]
    assert got == [BP, BP, 9000, 8100, 7290, 7290, 7290]


def test_generated_titles_name_no_real_body_and_fill_their_slots(data: GameData) -> None:
    texts = []
    for kind in data.world_cycles.kinds:
        texts += [*kind.variants, *kind.fail_variants, *kind.end_variants]
    for seed in range(1, 41):
        texts += [e.title for e in calendar(rng_factory(seed), data, START)]
    texts.append(data.world_cycles.notice)
    for text in texts:
        for pattern in REAL_NAMES:
            assert not re.search(pattern, text, re.IGNORECASE), (pattern, text)
    for seed in range(1, 41):
        for e in calendar(rng_factory(seed), data, START):
            assert "{" not in e.title and e.title[0].isupper(), e.title


def test_the_month_reports_dated_and_generated_entries(data: GameData) -> None:
    rng = rng_factory(1)
    logs = world_month(rng, data, START, 0, (2017, 10))
    assert [dict(i.params)["entry"] for i in logs] == ["us_opioid_emergency_2017"]
    assert all(i.template == WORLD_ENTRY and dict(i.params)["generated"] == 0 for i in logs)
    january = world_month(rng, data, START, 0, (2026, 1))
    assert january[0].template == WORLD_NOTICE
    first = calendar(rng, data, START)[0]
    logs = world_month(rng, data, START, 0, first.ym)
    made = [dict(i.params) for i in logs if dict(i.params).get("generated") == 1]
    assert {"entry": first.id, "title": first.title, "generated": 1} in made


def test_the_agency_applies_generated_entries_once(data: GameData) -> None:
    """In December 2035 every acting generated entry is applied once, in date order, and a
    second pass changes nothing."""
    state = ensure_agency(play(data, 1, 1).state, data)
    late = replace(state, turn=ym_to_turn(2035, 12, START))
    rng = rng_factory(1)
    once, logs = apply_shocks(late, data, rng)
    twice, again = apply_shocks(once, data, rng)
    applied = [s.shock_id for s in once.sub(AgencyState).shocks if is_generated(s.shock_id)]
    acting = [
        e.id
        for e in calendar(rng, data, START)
        if (e.points or e.levels or e.budget_bp or e.pressure_bp) and e.ym <= (2035, 12)
    ]
    assert applied == acting and acting
    assert again == [] and twice.sub(AgencyState) == once.sub(AgencyState)
    assert {dict(i.params)["shock"] for i in logs} >= set(acting)

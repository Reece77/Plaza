"""PL-M9c: the runs the calibration runner plays and the targets it reads from them.

Each target is a row of `docs/balance-targets.md` with the same id. A run names a player, the
switches its target's brief measured it with, and its horizon; a target reads its runs'
`GameReading`s and returns (reading, verdict). Verdicts: `met`, `miss`, or `reading` for a row
with no band (PL-M10 sets it) or one this runner does not measure (`not read`).
"""

from __future__ import annotations

import statistics
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Final

from plaza.balance.frozen import (
    FrozenAggressive,
    FrozenHeavyCut,
    FrozenIdle,
    FrozenImports,
    FrozenLogistics,
    FrozenNoCut,
    FrozenPassive,
    FrozenWarlord,
)
from plaza.balance.game import Game
from plaza.balance.players import AgencyAggressive, ImportsPlayer, LogisticsPlayer, Warlord7b
from plaza.balance.readings import GameReading
from plaza.balance.strategies import STRATEGIES
from plaza.sim.data_models import GameData

MONTHS_PER_YEAR: Final = 12  # tunable-exempt: the calendar
RAISED: Final = 20  # tunable-exempt: heat points where "raised" begins (PL-M5a's bands)
INVESTIGATION: Final = 1  # tunable-exempt: the case stage index of an investigation


@dataclass(frozen=True, slots=True)
class Run:
    player: Callable[[GameData, int], Game]
    off: tuple[str, ...] = ()  # switches off: agency, rivals, conflict, events
    years: int | None = None  # None: the runner's --years
    seeds: tuple[int, ...] | None = None  # None: the runner's --seeds (these, when given,
    # are cut to the runner's seeds' range so a short run stays short)

    def data(self, base: GameData) -> GameData:
        from plaza.balance.switches import switched_off

        return switched_off(base, self.off)

    def years_of(self, years: int) -> int:
        """The run's own horizon for a full run (`--years` 10 or more); a shorter run (a check)
        plays every game to `--years`."""
        if self.years is None or years < FULL_YEARS:
            return years
        return self.years

    def seeds_of(self, seeds: tuple[int, ...]) -> tuple[int, ...]:
        if self.seeds is None:
            return seeds
        return tuple(s for s in self.seeds if s in seeds) or seeds[:1]


FULL_YEARS: Final = 10  # tunable-exempt: the v1 horizon (brief question 7)
TEN: Final = tuple(range(1, 11))  # tunable-exempt: the seeds a target names
EV: Final = ("events",)

RUNS: Final[dict[str, Run]] = {
    # PL-M3c: the frozen player, 20 years, seeds 1-10, agency, rivals and events off
    "m3c": Run(FrozenLogistics, ("agency", "rivals", "events"), 20, TEN),
    "m3c/events-on": Run(FrozenLogistics, ("agency", "rivals"), 20, TEN),
    "m3c/rivals-on": Run(FrozenLogistics, ("agency", "events"), 20, TEN),
    # The earlier guards keep the players they were calibrated on, frozen (Reece, 2026-12-12:
    # PL-M9c decision 4). PL-M5a and PL-M5b: events off (PL-M8 question 7); on for PL-M8's caps
    "idle": Run(FrozenIdle, EV),
    "idle/events-on": Run(FrozenIdle),
    "agency_aggressive": Run(FrozenAggressive, EV),
    "agency_aggressive/events-on": Run(FrozenAggressive),
    # PL-M7b
    "passive": Run(FrozenPassive, EV),
    "passive/events-on": Run(FrozenPassive),
    "warlord_7b": Run(FrozenWarlord, EV),
    "warlord_7b/events-on": Run(FrozenWarlord),
    # PL-M7c: agency and conflict off, 11 years (2006-2016)
    "imports": Run(FrozenImports, ("agency", "conflict", "events"), 11),
    # PL-M7d: agency, conflict and events off
    "cut_none": Run(FrozenNoCut, ("agency", "conflict", "events")),
    "cut_heavy": Run(FrozenHeavyCut, ("agency", "conflict", "events")),
    # the same players rebuilt on the planner, as readings (T-M9c-2), events off
    "rebuilt/logistics": Run(LogisticsPlayer, EV),
    "rebuilt/agency_aggressive": Run(AgencyAggressive, EV),
    "rebuilt/warlord_7b": Run(Warlord7b, EV),
    "rebuilt/imports": Run(ImportsPlayer, ("agency", "conflict", "events"), 11),
}
STRATEGY_RUNS: Final[tuple[str, ...]] = tuple(
    f"{name}{suffix}" for name in STRATEGIES for suffix in ("", "/events-on")
)
for _name, _cls in STRATEGIES.items():
    RUNS[_name] = Run(_cls, EV)
    RUNS[f"{_name}/events-on"] = Run(_cls)

type Readings = dict[str, list[GameReading]]


@dataclass(frozen=True, slots=True)
class Target:
    id: str
    text: str
    runs: tuple[str, ...]
    read: Callable[[Readings], tuple[str, str]]


def _of(rs: Readings, key: str, seeds: Sequence[int] | None = None) -> list[GameReading]:
    out = rs.get(key, [])
    return [r for r in out if seeds is None or r.seed in seeds]


def _count(rows: list[GameReading], ok: Callable[[GameReading], bool]) -> tuple[int, int]:
    return sum(1 for r in rows if ok(r)), len(rows)


def _share_target(
    key: str, ok: Callable[[GameReading], bool], need: float, ten: bool = True
) -> Callable[[Readings], tuple[str, str]]:
    """At least `need` of seeds 1-10 (the target), with seeds 1-40 beside it."""

    def read(rs: Readings) -> tuple[str, str]:
        hit10, n10 = _count(_of(rs, key, TEN), ok)
        hit, n = _count(_of(rs, key), ok)
        text = f"{hit10}/{n10} (seeds 1-10); {hit}/{n} (all)"
        base_hit, base_n = (hit10, n10) if ten else (hit, n)
        if not base_n:
            return "no games", "reading"
        return text, "met" if base_hit >= need * base_n else "miss"

    return read


def _named(rs: Readings, key: str) -> dict[int, tuple[float, int]]:
    """Each stage's named shipments a month, pooled over the run's games, and its months."""
    named: dict[int, int] = {}
    months: dict[int, int] = {}
    for r in _of(rs, key):
        for stage, n in r.stage_months.items():
            months[stage] = months.get(stage, 0) + n
            named[stage] = named.get(stage, 0) + r.named[stage]
    return {s: (named[s] / months[s] if months[s] else 0.0, months[s]) for s in sorted(months)}


def _m3c(stage: int, lo: float, hi: float) -> Callable[[Readings], tuple[str, str]]:
    def read(rs: Readings) -> tuple[str, str]:
        by = _named(rs, "m3c")
        if stage not in by:
            return "no months at this stage", "miss"
        mean, months = by[stage]
        extra = []
        for k in ("m3c/events-on", "m3c/rivals-on"):
            if stage in (o := _named(rs, k)):
                extra.append(f"{k.split('/')[1]} {o[stage][0]:.2f}")
        text = f"{mean:.2f} a month over {months} months" + (
            f" ({', '.join(extra)})" if extra else ""
        )
        return text, "met" if lo <= mean <= hi else "miss"

    return read


def _stage1_none(rs: Readings) -> tuple[str, str]:
    by = _named(rs, "m3c")
    mean = by.get(1, (0.0, 0))[0]
    return f"{mean:.2f} named a month at stage 1", "met" if mean == 0 else "miss"


def _heat_year3(r: GameReading) -> bool:
    return len(r.heat) >= 3 and r.heat[2] >= RAISED


def _cautious_low(rs: Readings) -> tuple[str, str]:
    rows = _of(rs, "idle")
    peak = max((max(r.heat) for r in rows if r.heat), default=0)
    hit, n = _count(rows, lambda r: bool(r.heat) and max(r.heat) < RAISED)
    return f"{hit}/{n} stay under {RAISED} every December (peak {peak})", (
        "met" if hit == n else "miss"
    )


def _inv5(r: GameReading) -> bool:
    return r.first_investigation is not None and r.first_investigation <= 5


def _loss8(r: GameReading) -> bool:
    years = [y for y in (r.first_raid, r.first_leader_level_arrest) if y is not None]
    return bool(years) and min(years) <= 8


def _cautious_cases(r: GameReading) -> bool:
    return r.cases <= 2 and r.furthest_case <= INVESTIGATION


def _passive_loss(r: GameReading) -> bool:
    return r.first_plaza_lost is not None and r.first_plaza_lost <= 6


def _warlord_rule(r: GameReading) -> bool:
    if r.first_war is None:
        return False
    _opened, months, end = r.first_war
    by_rule = (end == "truce" and r.truce_proposals > 0) or end == "exhaustion"
    return bool(end) and months <= 24 and by_rule


def _war_lengths(rs: Readings, key: str) -> str:
    months = [r.first_war[1] for r in _of(rs, key) if r.first_war is not None]
    if not months:
        return "no war"
    return f"war months median {statistics.median(months):g}, longest {max(months)}"


def _cocaine_first(r: GameReading) -> bool:
    total: dict[str, int] = {}
    for row in r.revenue_by_product[:4]:
        for k, v in row.items():
            total[k] = total.get(k, 0) + v
    if not total:
        return False
    ranked = sorted(total.values(), reverse=True)
    return max(total, key=lambda k: total[k]) == "cocaine" and (
        len(ranked) == 1 or ranked[0] > ranked[1]
    )


def _fentanyl(r: GameReading) -> str:
    """PL-M7c decision 10: `rises`, `miss`, or `unscored` (fentanyl never opens)."""
    years = r.revenue_by_product
    if len(years) < 11 or not any(years[y].get("fentanyl", 0) for y in range(7, 11)):
        return "unscored"
    f13, h13 = years[7].get("fentanyl", 0), years[7].get("heroin", 0)
    f = sum(years[y].get("fentanyl", 0) for y in (8, 9, 10))
    h = sum(years[y].get("heroin", 0) for y in (8, 9, 10))
    if not h13:
        return "miss"
    return "rises" if (f * h13 > f13 * h if h else True) else "miss"


def _fentanyl_target(rs: Readings) -> tuple[str, str]:
    ten = [_fentanyl(r) for r in _of(rs, "imports", TEN)]
    every = [_fentanyl(r) for r in _of(rs, "imports")]
    misses = ten.count("miss")
    text = (
        f"seeds 1-10: rises on {ten.count('rises')} of {len(ten) - ten.count('unscored')}"
        f" scored ({misses} misses); all: {every.count('rises')} of "
        f"{len(every) - every.count('unscored')}"
    )
    return text, "met" if ten and misses <= 3 else "miss"


def _cut_target(rs: Readings) -> tuple[str, str]:
    none = {r.seed: r.revenue for r in _of(rs, "cut_none")}
    heavy = {r.seed: r.revenue for r in _of(rs, "cut_heavy")}
    met = 0
    seeds = sorted(set(none) & set(heavy))
    for s in seeds:
        n, h = none[s], heavy[s]
        if len(n) >= 4 and len(h) >= 4 and h[0] > n[0] and sum(h[3:]) < sum(n[3:]):
            met += 1
    need = -(-34 * len(seeds) // 40)  # 34 of 40, scaled to a shorter run
    return f"{met}/{len(seeds)}", "met" if seeds and met >= need else "miss"


EVENT_RUNS: Final = (
    "idle/events-on",
    "agency_aggressive/events-on",
    "warlord_7b/events-on",
    "passive/events-on",
    *(f"{n}/events-on" for n in STRATEGIES),
)


def _caps(rs: Readings) -> tuple[str, str]:
    breaches = 0
    games = 0
    for key in EVENT_RUNS:
        for r in _of(rs, key):
            games += 1
            breaches += r.over_cap + r.gap_breaches + r.storyline_breaches
    return f"{breaches} breaches over {games} games", "met" if breaches == 0 else "miss"


def _events_a_year(rs: Readings) -> tuple[str, str]:
    parts = []
    for key in EVENT_RUNS:
        rows = _of(rs, key)
        if not rows:
            continue
        per = [r.events * MONTHS_PER_YEAR / r.months for r in rows if r.months]
        crit = sum(r.criticals for r in rows)
        parts.append(f"{key.split('/')[0]} {statistics.fmean(per):.1f}/yr, {crit} critical")
    return "; ".join(parts), "reading"


REBUILT: Final = (
    "rebuilt/logistics",
    "rebuilt/agency_aggressive",
    "rebuilt/warlord_7b",
    "rebuilt/imports",
)


def _failures(rs: Readings, keys: Sequence[str]) -> tuple[str, int]:
    """Each player's seeds by the cause of their runs of insolvent months, and the most
    seeds any one player has whose insolvency follows the planner's own growth."""
    parts = []
    worst = 0
    for key in keys:
        causes: dict[str, set[int]] = {}
        for k in (key, f"{key}/events-on"):
            for r in _of(rs, k):
                for _start, _len, cause in r.failures():
                    causes.setdefault(cause, set()).add(r.seed)
        worst = max(worst, len(causes.get("growth", ())))
        listed = ", ".join(f"{c} {sorted(s)}" for c, s in sorted(causes.items()))
        parts.append(f"{key.removeprefix('rebuilt/')}: {listed or 'none'}")
    return "; ".join(parts), worst


def _solvency(rs: Readings) -> tuple[str, str]:
    """PL-M9c sub-task 5 as Reece decided on 2026-12-12: for the five strategies, a run of
    three insolvent months that follows the planner's own growth is a miss (at most two seeds a
    player); one that follows a loss it could not see is recorded; one in an operation already
    losing money is a known miss owned by PL-M10."""
    text, worst = _failures(rs, tuple(STRATEGIES))
    return text, "met" if worst <= 2 else "miss"


def _rebuilt(rs: Readings) -> tuple[str, str]:
    """The earlier players rebuilt on the planner: their insolvency, as a reading (their
    guards are read on the frozen players)."""
    return _failures(rs, REBUILT)[0], "reading"


def _s18_survive(rs: Readings) -> tuple[str, str]:
    hit, n = _count(_of(rs, "cautious"), lambda r: r.survived and not r.game_over)
    need = -(-24 * n // 40)
    return f"{hit}/{n} survive to December 2015", "met" if n and hit >= need else "miss"


def _median(rows: list[GameReading], f: Callable[[GameReading], int]) -> float:
    return statistics.median(f(r) for r in rows) if rows else 0


def _s18_grows(rs: Readings) -> tuple[str, str]:
    c, a = _of(rs, "cautious"), _of(rs, "aggressive")

    def last(xs: list[int]) -> int:
        return xs[-1] if xs else 0

    cm, am = _median(c, lambda r: last(r.members)), _median(a, lambda r: last(r.members))
    cr, ar = _median(c, lambda r: last(r.revenue)), _median(a, lambda r: last(r.revenue))
    lost_c = sum(1 for r in c if r.captured or r.deposed)
    lost_a = sum(1 for r in a if r.captured or r.deposed)
    text = (
        f"median members {am:g} against {cm:g}; median revenue ${ar / 100:,.0f} against "
        f"${cr / 100:,.0f}; captured or deposed {lost_a} against {lost_c}"
    )
    ok = am > cm and ar > cr and lost_a > lost_c
    return text, "met" if ok else "miss"


def _s18_heat(rs: Readings) -> tuple[str, str]:
    hit, n = _count(_of(rs, "aggressive"), _heat_year3)
    return f"aggressive raised by December 2008 on {hit}/{n}", (
        "met" if n and hit >= -(-24 * n // 40) else "miss"
    )


def _not_read(why: str) -> Callable[[Readings], tuple[str, str]]:
    return lambda _rs: (why, "not read")


TARGETS: Final[tuple[Target, ...]] = (
    Target(
        "T-M3c-1",
        "named shipments a month at stage 2: 1 to 2",
        ("m3c", "m3c/events-on", "m3c/rivals-on"),
        _m3c(2, 1.0, 2.0),
    ),
    Target("T-M3c-2", "named shipments a month at stage 3: 3 to 5", ("m3c",), _m3c(3, 3.0, 5.0)),
    Target("T-M3c-3", "nothing named at stage 1", ("m3c",), _stage1_none),
    Target(
        "T-M3c-4",
        "the named threshold rises with stage",
        (),
        _not_read("replaced (Reece, 2026-12-05, PL-M3c decision 6): it falls for now"),
    ),
    Target(
        "T-M5a-1",
        "heat bites by year 3: the aggressive organisation raised by December 2008",
        ("agency_aggressive",),
        _share_target("agency_aggressive", _heat_year3, 1.0, ten=False),
    ),
    Target("T-M5a-2", "the cautious player stays low", ("idle",), _cautious_low),
    Target(
        "T-M5a-3",
        "a crewed small lab reaches high in about two years; the start field stays low to raised",
        (),
        _not_read("a worked figure from the decay curve (PL-M5a decision 7), no player"),
    ),
    Target(
        "T-M5b-1",
        "aggressive: an investigation by December of year 5 on at least 6 of 10",
        ("agency_aggressive",),
        _share_target("agency_aggressive", _inv5, 0.6),
    ),
    Target(
        "T-M5b-2",
        "aggressive: a site or a leader-level member lost by December of year 8 on at least 6"
        " of 10",
        ("agency_aggressive",),
        _share_target("agency_aggressive", _loss8, 0.6),
    ),
    Target(
        "T-M5b-3",
        "cautious: at most 2 cases a seed in 10 years, none past investigation",
        ("idle",),
        _share_target("idle", _cautious_cases, 1.0, ten=False),
    ),
    Target(
        "T-M7b-1",
        "passive: a plaza lost to a rival by December of year 6 on at least 6 of 10",
        ("passive",),
        _share_target("passive", _passive_loss, 0.6),
    ),
    Target(
        "T-M7b-2",
        "warlord: its all-out war ended within 24 months by its own rule on at least 6 of 10",
        ("warlord_7b",),
        lambda rs: (
            _share_target("warlord_7b", _warlord_rule, 0.6)(rs)[0]
            + f"; {_war_lengths(rs, 'warlord_7b')}",
            _share_target("warlord_7b", _warlord_rule, 0.6)(rs)[1],
        ),
    ),
    Target(
        "T-M7b-3",
        "the nightly campaign: seeds 1-10 reach December 2035",
        (),
        _not_read("a nightly guard (tests/integration/test_campaign_nightly.py); seed 6 xfail"),
    ),
    Target(
        "T-M7c-1",
        "cocaine the largest revenue line over 2006-2009, on each of seeds 1-10",
        ("imports",),
        _share_target("imports", _cocaine_first, 1.0),
    ),
    Target(
        "T-M7c-2",
        "heroin's share of revenue lower in 2014-2016 than in 2010-2012, on each seed",
        (),
        _not_read("replaced by T-M7c-3 (Reece, 2026-12-09, PL-M7c decision 10)"),
    ),
    Target(
        "T-M7c-3",
        "fentanyl over heroin higher in 2014-2016 than in 2013, at most 3 misses on seeds 1-10",
        ("imports",),
        _fentanyl_target,
    ),
    Target(
        "T-M7d-1",
        "heavy cut above none in year 1 and below over years 4-10, on at least 34 of 40",
        ("cut_none", "cut_heavy"),
        _cut_target,
    ),
    Target(
        "T-M7d-2",
        "heavy cut below none in every year 4-10",
        (),
        _not_read("replaced by T-M7d-1's total (Reece, 2026-12-10, PL-M7d decision 13)"),
    ),
    Target("T-M8-1", "the director within its caps", EVENT_RUNS, _caps),
    Target("T-M8-2", "events a year and criticals, by player", EVENT_RUNS, _events_a_year),
    Target(
        "T-M9c-1",
        "solvency: at most 2 seeds a strategy whose insolvency follows the planner's own growth",
        STRATEGY_RUNS,
        _solvency,
    ),
    Target(
        "T-M9c-2",
        "the earlier players rebuilt on the planner: insolvency by cause",
        REBUILT,
        _rebuilt,
    ),
    Target(
        "T-S18-1",
        "a competent cautious strategy survives in most seeds",
        ("cautious",),
        _s18_survive,
    ),
    Target(
        "T-S18-2",
        "an aggressive strategy grows faster but is captured or deposed more often",
        ("cautious", "aggressive"),
        _s18_grows,
    ),
    Target("T-S18-3", "heat bites by the third year", ("aggressive",), _s18_heat),
    Target(
        "T-G-1",
        "turn-time budgets: year-30 months under 500 ms, 360-month mean under 250 ms",
        (),
        _not_read("a timing guard (make check-timing, nightly-timing)"),
    ),
)


def strategy_table(rows: list[GameReading]) -> tuple[str, list[str], dict[str, object]]:
    """One strategy's table: a row a seed, and a summary."""
    head = (
        "| Seed | Survived | Captured | Deposed | Insolvent months | Members | Revenue "
        "| Dirty | Clean | Heat by year | First case | Plazas | Named | Events/yr |\n"
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"
    )
    body = []
    for r in rows:
        last = len(r.members) - 1
        body.append(
            f"| {r.seed} | {'yes' if r.survived else 'no'} | {r.captured or '-'} | "
            f"{r.deposed or '-'} | {len(r.insolvent)} | {r.members[last] if r.members else 0} | "
            f"${(r.revenue[-1] if r.revenue else 0) // 100:,} | "
            f"${(r.dirty[-1] if r.dirty else 0) // 100:,} | "
            f"${(r.clean[-1] if r.clean else 0) // 100:,} | {' '.join(map(str, r.heat))} | "
            f"{r.first_case or '-'} | {r.plazas[-1] if r.plazas else 0} | "
            f"{sum(r.named.values())} | "
            f"{(r.events * MONTHS_PER_YEAR / r.months) if r.months else 0:.1f} |"
        )
    summary: dict[str, object] = {
        "games": len(rows),
        "survived": sum(r.survived for r in rows),
        "captured": sum(1 for r in rows if r.captured),
        "deposed": sum(1 for r in rows if r.deposed),
        "median_members": _median(rows, lambda r: r.members[-1] if r.members else 0),
        "median_revenue_cents": _median(rows, lambda r: r.revenue[-1] if r.revenue else 0),
        "wars": sum(1 for r in rows if r.wars),
    }
    return head, body, summary

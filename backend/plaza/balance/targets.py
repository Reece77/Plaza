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

from plaza.balance.delegation import (
    AUTOMATE_FROM,
    Delegator,
    DelegatorOne,
    DelegatorStrong,
    DelegatorWeak,
)
from plaza.balance.frozen import (
    CannabisOnly,
    FrozenAggressive,
    FrozenHeavyCut,
    FrozenIdle,
    FrozenImports,
    FrozenLogistics,
    FrozenNoCut,
    FrozenPassive,
    FrozenWarlord,
    MethOnly,
)
from plaza.balance.game import Game
from plaza.balance.life import AggressiveNeglect, CautiousFamily, DelegatorCautious
from plaza.balance.players import AgencyAggressive, ImportsPlayer, LogisticsPlayer, Warlord7b
from plaza.balance.readings import GameReading
from plaza.balance.research import Researcher
from plaza.balance.strategies import STRATEGIES, LaundererOver
from plaza.balance.substitution import Substituter
from plaza.balance.world_players import WORLD_PLAYERS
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


MIX_SEEDS: Final = 4  # tunable-exempt: sub-task 3's product-mix band (brief, Reece 2026-12-12)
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
    # PL-M10 sub-task 3: the same instrument making one product (T-M10-9's second reading)
    "agency_aggressive/cannabis": Run(CannabisOnly, EV),
    "agency_aggressive/methamphetamine": Run(MethOnly, EV),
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
# PL-M10: the over-plausible launderer, a probe for T-M10-3 (events on, as played)
RUNS["launderer_over/events-on"] = Run(LaundererOver)
# PL-M17: the delegator and its contrasts (events on: owners answer routine events), against
# the cautious strategy as played with events on
RUNS["delegator"] = Run(Delegator)
RUNS["delegator/weak"] = Run(DelegatorWeak)
RUNS["delegator/strong"] = Run(DelegatorStrong)
RUNS["delegator/one"] = Run(DelegatorOne)
# PL-M18: the leader's life (events on, as played): the family player, the neglectful
# aggressive player, and the delegator with every owner cautious
RUNS["cautious/family"] = Run(CautiousFamily)
RUNS["aggressive/neglect"] = Run(AggressiveNeglect)
RUNS["delegator/cautious"] = Run(DelegatorCautious)
# PL-M11: the researcher (events on, as played), against the cautious strategy as played
RUNS["researcher/events-on"] = Run(Researcher)

# PL-M13 sub-task 9: the five strategies to December 2035, events on, as readings for PL-M20.
# Played only by `--years 30` (the 30-year mode), which plays these and nothing else.
THIRTY_YEARS: Final = 30  # tunable-exempt: the campaign's length (spec §18)
THIRTY_RUNS: Final[dict[str, Run]] = {
    f"{name}/30y": Run(cls, (), THIRTY_YEARS) for name, cls in STRATEGIES.items()
}
# PL-M12: the substituter, read only by its own rows (the five strategies' rows are unchanged)
SUBSTITUTER: Final = "substituter/30y"
FIVE_30: Final[tuple[str, ...]] = tuple(THIRTY_RUNS)
THIRTY_RUNS[SUBSTITUTER] = Run(Substituter, (), THIRTY_YEARS)
# PL-M14b: the two players of the wider world, played by `--years 30` beside the others and read
# only by the T-M14 rows (the earlier rows read `FIVE_30` and the substituter)
ANDEAN: Final = 2  # tunable-exempt: corridors.yaml's region id
EUROPE: Final = 4  # tunable-exempt: export_markets.yaml's market id
WORLD_RUNS: Final[dict[str, Run]] = {
    f"{name}/30y": Run(cls, (), THIRTY_YEARS) for name, cls in WORLD_PLAYERS.items()
}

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


# PL-M10c (Reece, 2026-12-19, brief decision 12): gating every dirty-book cost on cash (ADR
# PL-0020 section 2) moves T-M3c-1 and T-M3c-2 below their bands: the frozen logistics player
# hires without a budget, and its supply and haulage had run on dirty cash below zero. They are
# known misses owned by PL-M20, bounded at PL-M10c's reading (floored to the shown precision):
# a reading below the floor is a miss again. T-M9c-1 read one seed over its band, within noise
# (PL-M10 decision 12); its bound is that reading.
KNOWN_MISS: Final = "known miss (PL-M20)"
WITHIN_NOISE: Final = "met within noise (PL-M20)"
ACCEPTED: Final[frozenset[str]] = frozenset({"met", KNOWN_MISS, WITHIN_NOISE})
KNOWN_FLOORS: Final[dict[str, float]] = {  # tunable-exempt: PL-M10c's readings, floored
    "T-M3c-1": 0.29,
    "T-M3c-2": 2.41,
}
SOLVENCY_NOISE_BOUND: Final = 3  # tunable-exempt: seeds a strategy, PL-M10c's reading


def _named(rs: Readings, key: str) -> dict[int, tuple[float, int]]:
    """Each stage's named shipments a month, pooled over the run's games, and its months."""
    named: dict[int, int] = {}
    months: dict[int, int] = {}
    for r in _of(rs, key):
        for stage, n in r.stage_months.items():
            months[stage] = months.get(stage, 0) + n
            named[stage] = named.get(stage, 0) + r.named[stage]
    return {s: (named[s] / months[s] if months[s] else 0.0, months[s]) for s in sorted(months)}


def _m3c(
    stage: int, lo: float, hi: float, floor: float | None = None
) -> Callable[[Readings], tuple[str, str]]:
    """`floor` (PL-M10c): a known miss's bound; a reading below the band but at or above it is
    a `KNOWN_MISS`, below it a miss."""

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
        if lo <= mean <= hi:
            return text, "met"
        known = floor is not None and floor <= mean < lo
        return text, KNOWN_MISS if known else "miss"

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
        # years 4-10 (PL-M7d decision 13), whatever the run's horizon
        if len(n) >= 4 and len(h) >= 4 and h[0] > n[0] and sum(h[3:10]) < sum(n[3:10]):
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
    if worst <= 2:
        return text, "met"
    return text, WITHIN_NOISE if worst <= SOLVENCY_NOISE_BOUND else "miss"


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


# --- PL-M10: every band a share of seeds 1-40 (PT CLAUDE.md §12 rule 1 by analogy) ----------

SEEDS: Final = 40  # tunable-exempt: the seeds a band is written on
V1_YEAR: Final = 11  # tunable-exempt: December 2016, spec §18's horizon (brief question 5)


def _need(of40: int, n: int) -> int:
    """`of40` of 40 seeds, scaled to a shorter run (rounded up)."""
    return -(-of40 * n // SEEDS)


def _of40(
    key: str, ok: Callable[[GameReading], bool], of40: int, beside: str | None = None
) -> Callable[[Readings], tuple[str, str]]:
    """At least `of40` of seeds 1-40 on run `key` (seeds 1-10 shown beside, for history; and
    the same count on run `beside`, when given, for information)."""

    def read(rs: Readings) -> tuple[str, str]:
        rows = _of(rs, key)
        hit, n = _count(rows, ok)
        hit10, n10 = _count(_of(rs, key, TEN), ok)
        text = f"{hit}/{n} (band {of40}/40); seeds 1-10 {hit10}/{n10}"
        if beside is not None and (other := _of(rs, beside)):
            text += f"; {beside} {_count(other, ok)[0]}/{len(other)}"
        if not n:
            return "no games", "reading"
        return text, "met" if hit >= _need(of40, n) else "miss"

    return read


START_LINES: Final = (  # T-M10-10: what the starting position earns and spends making and moving
    ("D4000_sales", "D4100_plaza_tax"),
    ("D5100_supply", "D5800_site_running", "D5200_logistics", "D5600_plaza_upkeep"),
)


def start_margin(r: GameReading) -> int | None:
    """T-M10-10: the first year's home-plaza tax and sales, less the cost of making and moving
    the sales (supply, site running, logistics, plaza upkeep) and the payroll; tolls received
    are left out. None when the game did not reach its first December."""
    if not r.first_year:
        return None
    gain, cost = START_LINES
    lines = r.first_year
    return (
        sum(lines.get(k, 0) for k in gain)
        - sum(lines.get(k, 0) for k in cost)
        - lines.get("D5000_payroll", 0)
    )


def _start_covers_payroll(rs: Readings) -> tuple[str, str]:
    rows = _of(rs, "idle")
    if not rows:
        return "no games", "reading"
    margins = {r.seed: start_margin(r) for r in rows}
    short = sorted(s for s, m in margins.items() if m is None or m < 0)
    low = min((m for m in margins.values() if m is not None), default=0)
    text = f"{len(rows) - len(short)}/{len(rows)} (band 40/40); least margin ${low // 100:,}"
    if short:
        text += f"; short on {short}"
    return text, "met" if not short else "miss"


def _cautious_low_v1(r: GameReading) -> bool:
    return bool(r.heat) and max(r.heat) < RAISED


def _cautious_cases_10(r: GameReading) -> bool:
    """At most 2 cases opened in the first 10 years, none past investigation."""
    ten = [stage for _kind, year, stage in r.case_log if year <= FULL_YEARS]
    return len(ten) <= 2 and max(ten, default=-1) <= INVESTIGATION


def _fentanyl_v1(rs: Readings) -> tuple[str, str]:
    every = [_fentanyl(r) for r in _of(rs, "imports")]
    scored = len(every) - every.count("unscored")
    rises = every.count("rises")
    text = f"rises on {rises} of {scored} scored (band 70%)"
    return text, "met" if scored and rises * 10 >= 7 * scored else "miss"


def _paired(
    rs: Readings, a: str, b: str, ok: Callable[[GameReading, GameReading], bool]
) -> tuple[int, int]:
    """Seeds where `ok(a's game, b's game)` holds, of the seeds both runs played."""
    left = {r.seed: r for r in _of(rs, a)}
    right = {r.seed: r for r in _of(rs, b)}
    seeds = sorted(set(left) & set(right))
    return sum(1 for s in seeds if ok(left[s], right[s])), len(seeds)


CAUTIOUS_ON: Final = "cautious/events-on"
AGGRESSIVE_ON: Final = "aggressive/events-on"


def _survives(r: GameReading) -> bool:
    return r.months >= min(r.years, V1_YEAR) * MONTHS_PER_YEAR and not r.lost_by(V1_YEAR)


def _year3(xs: list[int]) -> int:
    return xs[2] if len(xs) >= 3 else (xs[-1] if xs else 0)


def _grows(a: GameReading, c: GameReading) -> bool:
    """By December 2008: more members and more revenue to date than the cautious game."""
    return _year3(a.members) > _year3(c.members) and sum(a.revenue[:3]) > sum(c.revenue[:3])


def _s18_grows_v1(rs: Readings) -> tuple[str, str]:
    hit, n = _paired(rs, AGGRESSIVE_ON, CAUTIOUS_ON, _grows)
    off, n_off = _paired(rs, "aggressive", "cautious", _grows)
    text = f"{hit}/{n} paired seeds (band 32/40); events off {off}/{n_off}"
    return text, "met" if n and hit >= _need(32, n) else "miss"


def _s18_lost(rs: Readings) -> tuple[str, str]:
    """Aggressive convicted or deposed by December 2016 on 12-28 of 40, and on at least 8 more
    seeds than cautious."""
    a = sum(1 for r in _of(rs, AGGRESSIVE_ON) if r.lost_by(V1_YEAR))
    c = sum(1 for r in _of(rs, CAUTIOUS_ON) if r.lost_by(V1_YEAR))
    n = len(_of(rs, AGGRESSIVE_ON))
    if not n:
        return "no games", "reading"
    ok = _need(12, n) <= a <= 28 * n // SEEDS and a - c >= _need(8, n)
    off_a = sum(1 for r in _of(rs, "aggressive") if r.lost_by(V1_YEAR))
    off_c = sum(1 for r in _of(rs, "cautious") if r.lost_by(V1_YEAR))
    text = (
        f"aggressive {a}/{n} against cautious {c}/{n} (band 12-28, at least 8 more); "
        f"events off {off_a} against {off_c}"
    )
    return text, "met" if ok else "miss"


def _clean_end(r: GameReading) -> int:
    return r.clean[-1] if r.clean else 0


def _laundering_pays(rs: Readings) -> tuple[str, str]:
    def ok(lr: GameReading, cr: GameReading) -> bool:
        return _clean_end(lr) > _clean_end(cr)

    hit, n = _paired(rs, "launderer/events-on", CAUTIOUS_ON, ok)
    return f"{hit}/{n} paired seeds (band 28/40)", ("met" if n and hit >= _need(28, n) else "miss")


ACTION: Final = 2  # tunable-exempt: the case stage index of the action


def _no_front_action(r: GameReading) -> bool:
    return not any(k == "front" and stage >= ACTION for k, _y, stage in r.case_log)


def _front_drawn_by_2011(r: GameReading) -> bool:
    case = any(k == "front" and year <= 6 for k, year, _s in r.case_log)
    return case or (r.first_audit is not None and r.first_audit <= 6)


MARGIN_LINES: Final = ("cannabis", "methamphetamine", "heroin", "fentanyl", "cocaine")


def _no_trap(r: GameReading) -> bool:
    """Every line the game sold has a positive margin a lot over the game."""
    margins = [r.margin_a_lot(p) for p in MARGIN_LINES]
    return all(m > 0 for m in margins if m is not None)


def _no_trap_all(rs: Readings) -> tuple[str, str]:
    parts = []
    ok_all = True
    for name in STRATEGIES:
        rows = _of(rs, f"{name}/events-on")
        hit, n = _count(rows, _no_trap)
        worst: dict[str, int] = {}
        for r in rows:
            for p in MARGIN_LINES:
                m = r.margin_a_lot(p)
                if m is not None and m <= 0:
                    worst[p] = worst.get(p, 0) + 1
        bad = ", ".join(f"{p} {k}" for p, k in sorted(worst.items()))
        parts.append(f"{name} {hit}/{n}" + (f" (losing: {bad})" if bad else ""))
        ok_all = ok_all and bool(n) and hit >= _need(36, n)
    return "; ".join(parts) + " (band 36/40 each)", "met" if ok_all else "miss"


def _war_lasts(r: GameReading) -> bool:
    return r.first_war is not None and r.first_war[1] >= 3


def _events_band(rs: Readings) -> tuple[str, str]:
    bands = {
        "cautious": (4.0, 9.0),
        "launderer": (4.0, 9.0),
        "aggressive": (7.0, 14.0),
        "warlord": (7.0, 14.0),
        "importer": (7.0, 14.0),
    }
    parts = []
    ok_all = True
    for name, (lo, hi) in bands.items():
        rows = [r for r in _of(rs, f"{name}/events-on") if r.months]
        hit = sum(1 for r in rows if lo <= r.events * MONTHS_PER_YEAR / r.months <= hi)
        per = [r.events * MONTHS_PER_YEAR / r.months for r in rows]
        mean = statistics.fmean(per) if per else 0.0
        parts.append(f"{name} {hit}/{len(rows)} in {lo:g}-{hi:g} (mean {mean:.1f})")
        ok_all = ok_all and bool(rows) and hit >= _need(36, len(rows))
    return "; ".join(parts), "met" if ok_all else "miss"


def _criticals_ok(r: GameReading) -> bool:
    by_year: dict[int, int] = {}
    for t in r.critical_turns:
        by_year[t // MONTHS_PER_YEAR] = by_year.get(t // MONTHS_PER_YEAR, 0) + 1
    return len(r.critical_turns) <= 5 and max(by_year.values(), default=0) <= 2


def _criticals_band(rs: Readings) -> tuple[str, str]:
    parts = []
    ok_all = True
    for name in STRATEGIES:
        rows = _of(rs, f"{name}/events-on")
        hit, n = _count(rows, _criticals_ok)
        most = max((len(r.critical_turns) for r in rows), default=0)
        parts.append(f"{name} {hit}/{n} (most {most})")
        ok_all = ok_all and bool(n) and hit >= _need(38, n)
    return "; ".join(parts) + " (band 38/40 each)", "met" if ok_all else "miss"


def _weighting(rs: Readings) -> tuple[str, str]:
    """Sub-task 3: over the December rows at or above the open line, the heat terms carry at
    least twice the product-level term's utility; and the aggressive instrument making only
    methamphetamine or only cannabis gives T-M5b-1 within `MIX_SEEDS` seeds of each other."""
    heat = prio = 0
    for key in ("agency_aggressive", "idle"):
        for r in _of(rs, key):
            heat += r.utility_heat
            prio += r.utility_priority
    if not heat and not prio:
        return "no rows over the line", "reading"
    ratio = heat / prio if prio else float("inf")
    meth = sum(_inv5(r) for r in _of(rs, "agency_aggressive/methamphetamine"))
    weed = sum(_inv5(r) for r in _of(rs, "agency_aggressive/cannabis"))
    ok = ratio >= 2 and abs(meth - weed) <= MIX_SEEDS
    return (
        f"heat {heat:,} against product level {prio:,} ({ratio:.2f}x; band 2x); T-M5b-1 making"
        f" only methamphetamine {meth}, only cannabis {weed} (band: within {MIX_SEEDS})"
    ), ("met" if ok else "miss")


# --- PL-M17: delegation (brief question 4; TST §40.10 adapted) -------------------------------


def _to_date(r: GameReading) -> int:
    """Revenue to date: every year's sales, in cents."""
    return sum(r.revenue)


def _ratio(rs: Readings, key: str, base: str) -> tuple[float, float, float]:
    a, b = _median(_of(rs, key), _to_date), _median(_of(rs, base), _to_date)
    return a, b, (a / b if b else 0.0)


def _m17_works(rs: Readings) -> tuple[str, str]:
    d, c = _of(rs, "delegator"), _of(rs, "cautious/events-on")
    if not d or not c:
        return "no games", "reading"
    dm, cm, ratio = _ratio(rs, "delegator", "cautious/events-on")
    ds, cs = sum(1 for r in d if r.survived), sum(1 for r in c if r.survived)
    text = (
        f"median revenue to date ${dm / 100:,.0f} against cautious ${cm / 100:,.0f}"
        f" ({ratio:.2f}x, band 0.85-1.2x); survived {ds}/{len(d)} against {cs}/{len(c)}"
    )
    ok = 0.85 <= ratio <= 1.2 and ds >= cs - _need(4, len(d))
    return text, "met" if ok else "miss"


def _worse(weak: GameReading, strong: GameReading) -> bool:
    return len(weak.losses) > len(strong.losses) or weak.raised_months > strong.raised_months


def _m17_staff(rs: Readings) -> tuple[str, str]:
    weak, strong = _of(rs, "delegator/weak"), _of(rs, "delegator/strong")
    if not weak or not strong:
        return "no games", "reading"
    wm, sm, ratio = _ratio(rs, "delegator/weak", "delegator/strong")
    by_seed = {r.seed: r for r in strong}
    pairs = [(w, by_seed[w.seed]) for w in weak if w.seed in by_seed]
    worse = sum(1 for w, st in pairs if _worse(w, st))
    text = (
        f"score-8 median ${wm / 100:,.0f} against score-15 ${sm / 100:,.0f}"
        f" ({1 - ratio:.0%} below, band 20%); seizures or heat months worse on"
        f" {worse}/{len(pairs)} (band 24/40)"
    )
    ok = ratio <= 0.8 and worse >= _need(24, len(pairs))
    return text, "met" if ok else "miss"


def _m17_workload(rs: Readings) -> tuple[str, str]:
    if not _of(rs, "delegator/one") or not _of(rs, "delegator"):
        return "no games", "reading"
    om, dm, ratio = _ratio(rs, "delegator/one", "delegator")
    text = f"one owner ${om / 100:,.0f} against spread ${dm / 100:,.0f} ({1 - ratio:.0%} less)"
    return text, "met" if ratio <= 0.9 else "miss"


def _m17_inbox(rs: Readings) -> tuple[str, str]:
    rows = _of(rs, "delegator")
    if not rows:
        return "no games", "reading"
    proposals = [x for r in rows for x in r.proposals[AUTOMATE_FROM:]]
    other = [
        e + n
        for r in rows
        for e, n in zip(r.shown_events[AUTOMATE_FROM:], r.inbox_lines[AUTOMATE_FROM:], strict=True)
    ]
    pm, om = statistics.median(proposals or [0]), statistics.median(other or [0])
    text = f"median {pm:g} proposals a month (band 2); median {om:g} other items (band 10)"
    return text, "met" if pm <= 2 and om <= 10 else "miss"


def _m17_actions(rs: Readings) -> tuple[str, str]:
    rows = _of(rs, "delegator")
    if not rows:
        return "no games", "reading"
    before = sum(sum(r.own_actions[:AUTOMATE_FROM]) for r in rows)
    after = sum(sum(r.own_actions[AUTOMATE_FROM:]) for r in rows)
    months_b = sum(min(r.months, AUTOMATE_FROM) for r in rows)
    months_a = sum(max(0, r.months - AUTOMATE_FROM) for r in rows)
    rate_b, rate_a = before / max(1, months_b), after / max(1, months_a)
    fall = 1 - rate_a / rate_b if rate_b else 0.0
    text = f"{rate_b:.2f} own actions a month before, {rate_a:.2f} after ({fall:.0%} fewer)"
    return text, "met" if fall >= 0.8 else "miss"


# --- PL-M13's 30-year readings (T-M13-1 to T-M13-5): readings for PL-M20, no bands ---------

V1_YEARS: Final = 11  # tunable-exempt: 2006-2016, the v1 window
HISTORY_YEARS: Final = 20  # tunable-exempt: 2006-2025, the dated history
NOT_THIRTY: Final = "not in this run (uv run python -m plaza.balance.calibrate --years 30)"


def _thirty(rs: Readings) -> list[tuple[str, list[GameReading]]]:
    return [(key.split("/")[0], rs[key]) for key in FIVE_30 if rs.get(key)]


def _calendar(rs: Readings) -> tuple[str, str]:
    """T-M13-1: the calendar is the seed's, so one strategy's games read it for every seed."""
    runs = _thirty(rs)
    if not runs:
        return NOT_THIRTY, "not read"
    rows = runs[0][1]
    kinds = sorted({k for r in rows for k in r.world_kinds})
    parts = []
    for k in kinds:
        xs = [r.world_kinds.get(k, 0) for r in rows]
        parts.append(f"{k} {statistics.fmean(xs):.1f} ({min(xs)}-{max(xs)})")
    total = [sum(r.world_kinds.values()) for r in rows]
    parts.append(f"all {statistics.fmean(total):.1f} ({min(total)}-{max(total)})")
    return f"a game, 2026-2035, mean (range) over {len(rows)} seeds: " + "; ".join(parts), (
        "reading"
    )


def survived_to(r: GameReading, year: int) -> bool:
    """Reached December of `year` (1 = 2006) neither convicted nor deposed."""
    return r.months >= year * MONTHS_PER_YEAR and not r.lost_by(year)


def _survival_30(rs: Readings) -> tuple[str, str]:
    """T-M13-2."""
    runs = _thirty(rs)
    if not runs:
        return NOT_THIRTY, "not read"
    parts = []
    for name, rows in runs:
        a = sum(survived_to(r, HISTORY_YEARS) for r in rows)
        b = sum(survived_to(r, THIRTY_YEARS) for r in rows)
        parts.append(f"{name} {a}/{len(rows)} at 2025, {b}/{len(rows)} at 2035")
    return "; ".join(parts), "reading"


def _shares(rows: list[GameReading], first: int, last: int) -> dict[str, int]:
    """Revenue by product over years `first` to `last` (1 = 2006), summed over the games."""
    out: dict[str, int] = {}
    for r in rows:
        for by in r.revenue_by_product[first - 1 : last]:
            for product, cents in by.items():
                out[product] = out.get(product, 0) + cents
    return out


def _share_text(by: dict[str, int]) -> str:
    total = sum(by.values())
    if not total:
        return "no revenue"
    parts = [f"{p} {c * 100 // total}%" for p, c in sorted(by.items(), key=lambda x: -x[1]) if c]
    fent, her = by.get("fentanyl", 0), by.get("heroin", 0)
    ratio = f"{fent / her:.1f}" if her else ("-" if not fent else "heroin none")
    return f"{', '.join(parts)}; fentanyl/heroin {ratio}"


def _revenue_30(rs: Readings) -> tuple[str, str]:
    """T-M13-3."""
    runs = _thirty(rs)
    if not runs:
        return NOT_THIRTY, "not read"
    parts = []
    for name, rows in runs:
        hist = _share_text(_shares(rows, V1_YEARS + 1, HISTORY_YEARS))
        made = _share_text(_shares(rows, HISTORY_YEARS + 1, THIRTY_YEARS))
        parts.append(f"{name}: 2017-2025 {hist}; 2026-2035 {made}")
    return " | ".join(parts), "reading"


BAND_ORDER: Final = {
    "budget": ("lean", "steady", "growing", "lavish"),
    "pressure": ("low", "moderate", "high", "intense"),
}  # tunable-exempt: the Agency screen's bands, low to high


def _median_band(labels: list[str], order: tuple[str, ...]) -> str:
    if not labels:
        return "-"
    ranks = sorted(order.index(x) for x in labels)
    return order[ranks[(len(ranks) - 1) // 2]]  # the lower median: a band, not a mean


def _bands_30(rs: Readings) -> tuple[str, str]:
    """T-M13-4: median bands over the games still running that December."""
    runs = _thirty(rs)
    if not runs:
        return NOT_THIRTY, "not read"
    parts = []
    for name, rows in runs:
        cells = []
        for year in (HISTORY_YEARS, THIRTY_YEARS):
            at = [r.agency_bands[year - 1] for r in rows if len(r.agency_bands) >= year]
            budget = _median_band([b for b, _p in at], BAND_ORDER["budget"])
            pressure = _median_band([p for _b, p in at], BAND_ORDER["pressure"])
            cells.append(f"{2005 + year} budget {budget}, pressure {pressure} ({len(at)} games)")
        parts.append(f"{name}: {'; '.join(cells)}")
    return " | ".join(parts), "reading"


def _events_30(rs: Readings) -> tuple[str, str]:
    """T-M13-5: events and criticals a year over 2017-2035, a game's played years only."""
    runs = _thirty(rs)
    if not runs:
        return NOT_THIRTY, "not read"
    parts = []
    for name, rows in runs:
        years = events = crits = 0
        for r in rows:
            later = slice(V1_YEARS, THIRTY_YEARS)
            years += len(r.events_by_year[later])
            events += sum(r.events_by_year[later])
            crits += sum(r.criticals_by_year[later])
        if years:
            parts.append(f"{name} {events / years:.1f}/yr, {crits / years:.2f} critical/yr")
    return "; ".join(parts), "reading"


# --- PL-M18: the leader's life (brief question 12) ------------------------------------------

BOND_FLOOR: Final = 50.0  # tunable-exempt: T-M18-2's band


def _bond_held(r: GameReading) -> bool:
    lows = r.relationship_low[:V1_YEARS]
    return (
        r.partner_left is None or r.partner_left > V1_YEARS
        if not lows
        else (min(lows) > 50 and (r.partner_left is None or r.partner_left > V1_YEARS))
    )


def _left(r: GameReading) -> bool:
    return r.partner_left is not None and r.partner_left <= V1_YEARS


def _burnt(r: GameReading) -> bool:
    return any(y <= V1_YEARS for y in r.burnouts)


def _m18_family(rs: Readings) -> tuple[str, str]:
    fam, neg = _of(rs, "cautious/family"), _of(rs, "aggressive/neglect")
    if not fam or not neg:
        return "no games", "reading"
    held, n = _count(fam, _bond_held)
    left, m = _count(neg, _left)
    burnt, _ = _count(neg, _burnt)
    text = (
        f"bond above 50 on {held}/{n} (band 32/40); without family time the partner left on"
        f" {left}/{m} (band 24/40; {burnt} burned out)"
    )
    return text, "met" if held >= _need(32, n) and left >= _need(24, m) else "miss"


def _m18_stress(rs: Readings) -> tuple[str, str]:
    agg, cau = _of(rs, AGGRESSIVE_ON), _of(rs, CAUTIOUS_ON)
    if not agg or not cau:
        return "no games", "reading"
    a, n = _count(agg, _burnt)
    c, m = _count(cau, _burnt)
    text = f"aggressive burned out on {a}/{n} (band 16/40); cautious on {c}/{m} (at most 8/40)"
    return text, "met" if a >= _need(16, n) and c <= 8 * m // SEEDS else "miss"


def _m18_temper(rs: Readings) -> tuple[str, str]:
    c, d = _of(rs, "delegator/cautious"), _of(rs, "delegator")
    if not c or not d:
        return "no games", "reading"
    cm, dm, ratio = _ratio(rs, "delegator/cautious", "delegator")
    raised_c = statistics.median(r.raised_months for r in c)
    raised_d = statistics.median(r.raised_months for r in d)
    text = (
        f"cautious owners: median ${cm / 100:,.0f} ({ratio:.2f}x steady's ${dm / 100:,.0f});"
        f" raised months median {raised_c:g} against {raised_d:g}"
    )
    return text, "reading"


def _not_read(why: str) -> Callable[[Readings], tuple[str, str]]:
    return lambda _rs: (why, "not read")


# --- PL-M11: research (brief question 6) ---------------------------------------------------

M11_RATED: Final = 2  # tunable-exempt: Concealment I's rated interdiction level (research.yaml)
M11_HALF: Final = 2  # tunable-exempt: two levels above the rating, at decay_bp 2,500, is half
M11_YEAR_2020: Final = 15  # tunable-exempt: December 2020 is the 15th December


def _net(r: GameReading) -> int:
    """Revenue to date less what research cost."""
    return sum(r.revenue) - r.research_spent


def _m11_pays(rs: Readings) -> tuple[str, str]:
    res, c = _of(rs, "researcher/events-on"), _of(rs, "cautious/events-on")
    if not res or not c:
        return "no games", "reading"
    rm, cm = _median(res, _net), _median(c, _to_date)
    ratio = rm / cm if cm else 0.0
    rs_, cs = sum(1 for r in res if r.survived), sum(1 for r in c if r.survived)
    spent = _median(res, lambda r: r.research_spent)
    text = (
        f"median revenue to date less research ${rm / 100:,.0f} against cautious"
        f" ${cm / 100:,.0f} ({ratio:.2f}x, band 1.05x); research ${spent / 100:,.0f};"
        f" survived {rs_}/{len(res)} against {cs}/{len(c)}"
    )
    ok = ratio >= 1.05 and rs_ >= cs - _need(4, len(res))
    return text, "met" if ok else "miss"


def _m11_decay(rs: Readings) -> tuple[str, str]:
    """One game a seed: the first 30-year strategy's (cautious, nearest the researcher). The
    level differs between strategies before 2018 on some seeds, never at December 2020."""
    runs = _thirty(rs)
    by_seed = {
        r.seed: r for r in (runs[0][1] if runs else []) if len(r.interdiction) >= M11_YEAR_2020
    }
    if not by_seed:
        return NOT_THIRTY, "not read"
    hit = sum(
        1 for r in by_seed.values() if r.interdiction[M11_YEAR_2020 - 1] >= M11_RATED + M11_HALF
    )
    levels = sorted(r.interdiction[M11_YEAR_2020 - 1] for r in by_seed.values())
    text = (
        f"interdiction at level {M11_RATED + M11_HALF} or more by December 2020 on"
        f" {hit}/{len(by_seed)} seeds (band 30/40); median level {statistics.median(levels):g}"
    )
    return text, "met" if hit >= _need(30, len(by_seed)) else "reading"


def _nodes_at(rows: list[GameReading], year: int) -> str:
    """Median nodes per live rival (the median of the games' medians), the mean, and the share
    of live rivals that know a node, at December of `year`."""
    rows = [r for r in rows if len(r.rival_nodes) >= year]
    if not rows:
        return "no games"
    median = statistics.median(r.rival_nodes[year - 1] for r in rows)
    mean = statistics.fmean(r.rival_nodes_mean[year - 1] for r in rows)
    knowing = sum(r.rival_researched[year - 1][0] for r in rows)
    live = sum(r.rival_researched[year - 1][1] for r in rows)
    return f"median {median:g}, mean {mean:.1f}; {knowing} of {live} live rivals know a node"


def _m11_rivals_30(rs: Readings) -> tuple[str, str]:
    rows = [r for key in FIVE_30 for r in _of(rs, key)]
    if not rows:
        return NOT_THIRTY, "not read"
    return (
        f"nodes per rival at December 2016: {_nodes_at(rows, V1_YEAR)}; at December 2035:"
        f" {_nodes_at(rows, THIRTY_YEARS)}",
        "reading",
    )


# --- PL-M12's readings (T-M12-1 to T-M12-4): for PL-M20, no bands ---------------------------


def _num(row: dict[str, object], key: str) -> int | None:
    value = row.get(key)
    return value if isinstance(value, int) else None


def _mid(xs: Sequence[int | float]) -> str:
    return f"{statistics.median(xs):g}" if xs else "-"


def _m12_revenue(rs: Readings) -> tuple[str, str]:
    """T-M12-1: synthetic revenue from 2017, over the years both players' games still ran."""
    mine = {r.seed: r for r in _of(rs, SUBSTITUTER)}
    base = {r.seed: r for r in _of(rs, "aggressive/30y")}
    if not mine or not base:
        return NOT_THIRTY, "not read"
    ratios, years, totals = [], 0, [0, 0]
    for seed in sorted(mine.keys() & base.keys()):
        both = min(len(mine[seed].revenue_by_product), len(base[seed].revenue_by_product))
        sums = [
            sum(by.get(p, 0) for by in r.revenue_by_product[V1_YEARS:both] for p in SYNTHETICS)
            for r in (mine[seed], base[seed])
        ]
        years += max(0, both - V1_YEARS)
        totals = [a + b for a, b in zip(totals, sums, strict=True)]
        if sums[1]:
            ratios.append(sums[0] / sums[1])
    pooled = f"{totals[0] / totals[1]:.2f}x" if totals[1] else "-"
    return (
        f"pooled {pooled} (${totals[0] // 100:,} against ${totals[1] // 100:,}) over {years}"
        f" game-years from 2017; median of {len(ratios)} seeds {_mid(ratios)}x",
        "reading",
    )


def _m12_share(rs: Readings) -> tuple[str, str]:
    """T-M12-2: the first through's share of lots sold, the year before and the year after."""
    parts = []
    for who, keys, player in (
        ("a rival first", FIVE_30, False),
        ("the substituter first", (SUBSTITUTER,), True),
    ):
        pairs = [
            (a, b)
            for key in keys
            for r in _of(rs, key)
            for race in r.races
            if race["first_is_player"] is player
            and (a := _num(race, "share_before_bp")) is not None
            and (b := _num(race, "share_after_bp")) is not None
        ]
        rose = sum(b > a for a, b in pairs)
        parts.append(
            f"{who}: {_pc([a for a, _ in pairs])} before, {_pc([b for _, b in pairs])} after"
            f" (medians of {len(pairs)} races; rose in {rose})"
        )
    if not any(_of(rs, key) for key in FIVE_30):
        return NOT_THIRTY, "not read"
    return "; ".join(parts), "reading"


def _pc(xs: list[int]) -> str:
    return f"{statistics.median(xs) / 100:.1f}%" if xs else "-"


def _m12_rivals(rs: Readings) -> tuple[str, str]:
    """T-M12-3: over the five strategies' games, which races a rival ran and by how far."""
    rows = [r for key in FIVE_30 for r in _of(rs, key)]
    if not rows:
        return NOT_THIRTY, "not read"
    parts = []
    for family in sorted({f for r in rows for f in r.races_opened}):
        opened = sum(family in r.races_opened for r in rows)
        runs = [race for r in rows for race in r.races if race["family"] == family]
        through = [n for race in runs if (n := _num(race, "rivals_through")) is not None]
        margins = [m for race in runs if (m := _num(race, "margin_months")) is not None]
        parts.append(
            f"{family}: through early in {len(runs)}/{opened} games, rivals through"
            f" {_mid(through)}, margin {_mid(margins)} months"
        )
    return "; ".join(parts), "reading"


def _m12_squeezed(rs: Readings) -> tuple[str, str]:
    """T-M12-4: the five strategies never research a substitution: their lots around each
    control, in the games that worked the family through both years."""
    rows = [(r, c) for key in FIVE_30 for r in _of(rs, key) for c in r.controls]
    if not any(_of(rs, key) for key in FIVE_30):
        return NOT_THIRTY, "not read"
    parts = []
    for turn, family in sorted({(_num(c, "turn") or 0, str(c["family"])) for _r, c in rows}):
        if turn >= HISTORY_YEARS * MONTHS_PER_YEAR:
            continue  # the generated controls fall in other months on each seed
        at = [c for _r, c in rows if c["turn"] == turn and c["family"] == family]
        made = [sum(_num(c, k) or 0 for c in at) for k in ("made_before", "made_after")]
        want = [sum(_num(c, k) or 0 for c in at) for k in ("wanted_before", "wanted_after")]
        share = [100 * m / w if w else 0.0 for m, w in zip(made, want, strict=True)]
        parts.append(
            f"{2006 + turn // 12}-{turn % 12 + 1:02d} {family}: {made[0]} to {made[1]} lots,"
            f" {share[0]:.0f}% to {share[1]:.0f}% of those set out to make ({len(at)} games)"
        )
    return "; ".join(parts) or "no game worked through a control", "reading"


SYNTHETICS: Final = ("fentanyl", "methamphetamine")  # tunable-exempt: products with races

M12_TARGETS: Final[tuple[Target, ...]] = (
    Target(
        "T-M12-1",
        "the substituter's synthetic revenue against the aggressive strategy's, from 2017 over"
        " the years both still play",
        (SUBSTITUTER, "aggressive/30y"),
        _m12_revenue,
    ),
    Target(
        "T-M12-2",
        "the first through's share of its product's lots sold, the 12 months before and after",
        (*FIVE_30, SUBSTITUTER),
        _m12_share,
    ),
    Target(
        "T-M12-3",
        "rivals through each substitution before it opens to all, and the leader's margin",
        FIVE_30,
        _m12_rivals,
    ),
    Target(
        "T-M12-4",
        "lots made by a family that does not substitute, the 12 months before and after each"
        " dated control",
        FIVE_30,
        _m12_squeezed,
    ),
)


# --- PL-M14b: corridors and markets (readings for PL-M20) -----------------------------------

CORRIDORS_30: Final = "corridors/30y"
EXPORTER_30: Final = "exporter/30y"


def _by_year(rows: list[GameReading], pick: Callable[[GameReading], int], year: int) -> str:
    return f"{sum(1 for r in rows if 0 < pick(r) <= year)}/{len(rows)}"


def _survivors(rows: list[GameReading]) -> str:
    n = sum(1 for r in rows if survived_to(r, THIRTY_YEARS))
    return f"survive to December 2035 {n}/{len(rows)}"


def _corridors_entered(rs: Readings) -> tuple[str, str]:
    """T-M14-1: the regions the corridors player enters, and when."""
    rows = _of(rs, CORRIDORS_30)
    if not rows:
        return NOT_THIRTY, "not read"

    def first(r: GameReading) -> int:
        return min(r.regions_entered.values(), default=0)

    def andean(r: GameReading) -> int:
        return r.regions_entered.get(ANDEAN, 0)

    return (
        f"a first region by December 2016 {_by_year(rows, first, V1_YEAR)}, by December 2035"
        f" {_by_year(rows, first, THIRTY_YEARS)}; the Andean region by December 2035"
        f" {_by_year(rows, andean, THIRTY_YEARS)}; {_survivors(rows)}",
        "reading",
    )


def _exports(rs: Readings) -> tuple[str, str]:
    """T-M14-2: what the exporter sells in Europe, and the cash it cannot bring home."""
    rows = _of(rs, EXPORTER_30)
    if not rows:
        return NOT_THIRTY, "not read"
    shares = [r.revenue_by_market[EUROPE] / max(1, r.revenue_by_market.total()) for r in rows]
    left = [r.cash_abroad // 100 for r in rows]
    return (
        f"Europe opened by December 2016"
        f" {_by_year(rows, lambda r: r.markets_opened.get(EUROPE, 0), V1_YEAR)}; its share of"
        f" sales median {statistics.median(shares):.0%} ({min(shares):.0%}-{max(shares):.0%});"
        f" cash left in Europe at the end median ${statistics.median(left):,.0f};"
        f" {_survivors(rows)}",
        "reading",
    )


def _price_walks(rs: Readings) -> tuple[str, str]:
    """T-M14-3: how far each market's prices, all products together, have walked by December
    2035."""
    rows = [
        r
        for key in (*THIRTY_RUNS, *WORLD_RUNS)
        for r in _of(rs, key)
        if r.months >= THIRTY_YEARS * MONTHS_PER_YEAR
    ]
    parts = []
    for mid in sorted({m for r in rows for m, _p, _bp in r.price_walk}):
        at = [bp / 100 for r in rows for m, _p, bp in r.price_walk if m == mid]
        parts.append(
            f"market {mid} median {statistics.median(at):.0f}% ({min(at):.0f}-{max(at):.0f}%)"
        )
    return ("; ".join(parts), "reading") if parts else (NOT_THIRTY, "not read")


THIRTY_TARGETS: Final[tuple[Target, ...]] = (
    Target(
        "T-M14-1",
        "corridors: the seeds on which the corridors player enters a new region, and the"
        " Andean one (a reading)",
        (CORRIDORS_30,),
        _corridors_entered,
    ),
    Target(
        "T-M14-2",
        "markets: Europe's share of the exporter's sales, and the cash left there (a reading)",
        (EXPORTER_30,),
        _exports,
    ),
    Target(
        "T-M14-3",
        "the price walk: each market's price at December 2035 against the price without it"
        " (a reading)",
        (*THIRTY_RUNS, *WORLD_RUNS),
        _price_walks,
    ),
    Target(
        "T-M13-1",
        "the generated calendar: entries by kind a game, 2026-2035 (mean, range)",
        FIVE_30,
        _calendar,
    ),
    Target(
        "T-M13-2",
        "each strategy's survival, neither convicted nor deposed, at December 2025 and"
        " December 2035",
        FIVE_30,
        _survival_30,
    ),
    Target(
        "T-M13-3",
        "revenue share by product in 2017-2025 and 2026-2035, and fentanyl over heroin",
        FIVE_30,
        _revenue_30,
    ),
    Target(
        "T-M13-4",
        "the agency's budget and pressure bands at December 2025 and December 2035 (median)",
        FIVE_30,
        _bands_30,
    ),
    Target(
        "T-M13-5",
        "events a year and criticals, 2017-2035, by strategy",
        FIVE_30,
        _events_30,
    ),
    Target(
        "T-M11-2",
        "concealment decays: Concealment I has lost at least half its effect by December 2020"
        " (the agency's interdiction two levels above its rating) on at least 30 of 40 seeds",
        FIVE_30,
        _m11_decay,
    ),
    Target(
        "T-M11-3",
        "rivals research: nodes per live rival at December 2016 and December 2035 (a reading)",
        FIVE_30,
        _m11_rivals_30,
    ),
    *M12_TARGETS,
)


# --- PL-M16's readings (T-M16-1 to T-M16-4): read by their own runner, for PL-M20 ----------

NOT_INFLUENCE = "read by uv run python -m plaza.balance.influence_reference (PL-M16-readings.md)"
INFLUENCE_TARGETS: Final[tuple[Target, ...]] = (
    Target("T-M16-1", "reach's cost as a share of dirty spending", (), _not_read(NOT_INFLUENCE)),
    Target(
        "T-M16-2",
        "named shipments seized a month, with and without reach",
        (),
        _not_read(NOT_INFLUENCE),
    ),
    Target(
        "T-M16-3",
        "cases reaching action, and convictions, a game, with and without reach",
        (),
        _not_read(NOT_INFLUENCE),
    ),
    Target("T-M16-4", "lines turned and lines exposed a game", (), _not_read(NOT_INFLUENCE)),
)


# --- PL-M19's readings (T-M19-1 to T-M19-4): read by their own runner, for PL-M20 ----------

NOT_EXIT = "read by uv run python -m plaza.balance.exit_readings (PL-M19-readings.md)"
EXIT_TARGETS: Final[tuple[Target, ...]] = (
    Target(
        "T-M19-1",
        "lawful exits by December 2035, and the median year, by strategy",
        (),
        _not_read(NOT_EXIT),
    ),
    Target("T-M19-2", "failed reviews, by the condition that broke", (), _not_read(NOT_EXIT)),
    Target(
        "T-M19-3",
        "clean wealth retained at the end, median of the games that exit",
        (),
        _not_read(NOT_EXIT),
    ),
    Target("T-M19-4", "the score, median by strategy", (), _not_read(NOT_EXIT)),
)


# --- PL-M15's readings (T-M15-1 to T-M15-5): read by their own runner, for PL-M20 ----------

NOT_SITDOWNS = "read by uv run python -m plaza.balance.sitdown_readings (PL-M15-readings.md)"
SITDOWN_TARGETS: Final[tuple[Target, ...]] = (
    Target(
        "T-M15-1",
        "sit-downs held, and how they end, by counterpart",
        (),
        _not_read(NOT_SITDOWNS),
    ),
    Target(
        "T-M15-2",
        "months at war a game, and the median truce agreed at a sit-down",
        (),
        _not_read(NOT_SITDOWNS),
    ),
    Target(
        "T-M15-3",
        "supply cost a lot, import price a lot and rivals' toll, with and without sit-downs",
        (),
        _not_read(NOT_SITDOWNS),
    ),
    Target(
        "T-M15-4",
        "December tribute and expansion motions passed, lobbying by word and at sit-downs",
        (),
        _not_read(NOT_SITDOWNS),
    ),
    Target(
        "T-M15-5",
        "survival to December 2035, and the leader's mean heat",
        (),
        _not_read(NOT_SITDOWNS),
    ),
)


TARGETS: Final[tuple[Target, ...]] = (
    # Bands as Reece approved them for PL-M10 (2026-12-12; brief docs/tasks/PL-M10-v1-balance.md)
    Target(
        "T-M3c-1",
        "named shipments a month at stage 2: 1 to 2",
        ("m3c", "m3c/events-on", "m3c/rivals-on"),
        _m3c(2, 1.0, 2.0, KNOWN_FLOORS["T-M3c-1"]),
    ),
    Target(
        "T-M3c-2",
        "named shipments a month at stage 3: 3 to 5",
        ("m3c",),
        _m3c(3, 3.0, 5.0, KNOWN_FLOORS["T-M3c-2"]),
    ),
    Target("T-M3c-3", "nothing named at stage 1", ("m3c",), _stage1_none),
    Target(
        "T-M3c-4",
        "the named threshold rises with stage (PL-M10 restores it; T-M3c-2 still met)",
        (),
        _not_read(
            "retired (Reece, 2026-12-13, PL-M10 decision 8): a means, not an end; the reference"
            " player's consignments do not grow with stage, so a rising value threshold cannot"
            " hold T-M3c-2, which stays the target"
        ),
    ),
    Target(
        "T-M5a-1",
        "heat bites by year 3: the aggressive organisation raised by December 2008, 34 of 40",
        ("agency_aggressive",),
        _of40("agency_aggressive", _heat_year3, 34),
    ),
    Target(
        "T-M5a-2",
        "the cautious player stays low every December to 2016, 36 of 40",
        ("idle",),
        _of40("idle", _cautious_low_v1, 36),
    ),
    Target(
        "T-M5a-3",
        "a crewed small lab reaches high in about two years; the start field stays low to raised",
        (),
        _not_read("a worked figure from the decay curve (PL-M5a decision 7), no player"),
    ),
    Target(
        "T-M5b-1",
        "aggressive: an investigation by December of year 5, 24 of 40",
        ("agency_aggressive",),
        _of40("agency_aggressive", _inv5, 24),
    ),
    Target(
        "T-M5b-2",
        "aggressive: a site or a leader-level member lost by December of year 8, 24 of 40",
        ("agency_aggressive",),
        _of40("agency_aggressive", _loss8, 24),
    ),
    Target(
        "T-M5b-3",
        "cautious: at most 2 cases a seed in 10 years, none past investigation, 40 of 40",
        ("idle",),
        _of40("idle", _cautious_cases_10, 40),
    ),
    Target(
        "T-M7b-1",
        "passive: a plaza lost to a rival by December of year 6, 24 of 40",
        ("passive",),
        _of40("passive", _passive_loss, 24),
    ),
    Target(
        "T-M7b-2",
        "warlord: its all-out war ended within 24 months by its own rule, 24 of 40",
        ("warlord_7b",),
        lambda rs: (
            _of40("warlord_7b", _warlord_rule, 24)(rs)[0] + f"; {_war_lengths(rs, 'warlord_7b')}",
            _of40("warlord_7b", _warlord_rule, 24)(rs)[1],
        ),
    ),
    Target(
        "T-M7b-3",
        "the nightly campaign: seeds 1-10 reach December 2035",
        (),
        _not_read("a nightly guard (tests/integration/test_campaign_nightly.py)"),
    ),
    Target(
        "T-M7c-1",
        "cocaine the largest revenue line over 2006-2009, 38 of 40",
        ("imports",),
        _of40("imports", _cocaine_first, 38),
    ),
    Target(
        "T-M7c-2",
        "heroin's share of revenue lower in 2014-2016 than in 2010-2012, on each seed",
        (),
        _not_read("replaced by T-M7c-3 (Reece, 2026-12-09, PL-M7c decision 10)"),
    ),
    Target(
        "T-M7c-3",
        "fentanyl over heroin higher in 2014-2016 than in 2013, on 70% of the seeds scored",
        ("imports",),
        _fentanyl_v1,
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
        "a competent cautious strategy survives to December 2016 (neither convicted nor"
        " deposed), 32 of 40",
        (CAUTIOUS_ON, "cautious"),
        _of40(CAUTIOUS_ON, _survives, 32, beside="cautious"),
    ),
    Target(
        "T-S18-2",
        "an aggressive strategy grows faster: more members and revenue to date than cautious at"
        " December 2008, 32 of 40 paired seeds",
        (AGGRESSIVE_ON, CAUTIOUS_ON),
        _s18_grows_v1,
    ),
    Target(
        "T-S18-3",
        "heat bites by the third year: the aggressive strategy raised by December 2008, 34 of 40",
        (AGGRESSIVE_ON, "aggressive"),
        _of40(AGGRESSIVE_ON, _heat_year3, 34, beside="aggressive"),
    ),
    Target(
        "T-S18-4",
        "an aggressive strategy is captured or deposed more often: 12-28 of 40 by December"
        " 2016, at least 8 more than cautious",
        (AGGRESSIVE_ON, CAUTIOUS_ON),
        _s18_lost,
    ),
    Target(
        "T-M10-1",
        "laundering pays: the launderer's clean wealth above cautious's at December 2016, 28 of"
        " 40 paired seeds",
        ("launderer/events-on", CAUTIOUS_ON),
        _laundering_pays,
    ),
    Target(
        "T-M10-2",
        "laundering at plausible is safe: no front case reaches action by December 2016, 36 of 40",
        ("launderer/events-on",),
        _of40("launderer/events-on", _no_front_action, 36),
    ),
    Target(
        "T-M10-3",
        "laundering above it is not: at 150% of plausible, a front case or audit by December"
        " 2011, 24 of 40",
        ("launderer_over/events-on",),
        _of40("launderer_over/events-on", _front_drawn_by_2011, 24),
    ),
    Target(
        "T-M10-4",
        "no product line is a trap: every line a strategy sells has a positive margin a lot"
        " over 2006-2016, 36 of 40 for each strategy",
        tuple(f"{n}/events-on" for n in STRATEGIES),
        _no_trap_all,
    ),
    Target(
        "T-M10-5",
        "a war lasts: the warlord strategy's first war runs at least 3 months, 24 of 40",
        ("warlord/events-on",),
        _of40("warlord/events-on", _war_lasts, 24),
    ),
    Target(
        "T-M10-6",
        "the council keeps a competent leader: cautious deposed by December 2016 on at most 4"
        " of 40",
        (CAUTIOUS_ON,),
        _of40(CAUTIOUS_ON, lambda r: r.deposed is None or r.deposed > V1_YEAR, 36),
    ),
    Target(
        "T-M10-7",
        "events a year: 4-9 for cautious and launderer, 7-14 for aggressive, warlord and"
        " importer, 36 of 40 each",
        tuple(f"{n}/events-on" for n in STRATEGIES),
        _events_band,
    ),
    Target(
        "T-M10-8",
        "critical events: at most 2 in a year and 5 in a game, 38 of 40 for each strategy",
        tuple(f"{n}/events-on" for n in STRATEGIES),
        _criticals_band,
    ),
    Target(
        "T-M10-9",
        "the December choice weights own heat over product level: over rows at the open line,"
        " heat terms carry at least twice the product-level term's utility; making only"
        " methamphetamine or only cannabis moves T-M5b-1 by at most 4 seeds",
        (
            "agency_aggressive",
            "idle",
            "agency_aggressive/methamphetamine",
            "agency_aggressive/cannabis",
        ),
        _weighting,
    ),
    Target(
        "T-M10-10",
        "on every seed 1-40 the starting position (the idle instrument, events off) covers its"
        " first year's payroll from home-plaza tax and sales, less the cost of making and moving"
        " them, with tolls received left out (Reece, 2026-12-13, PL-M10 decision 11)",
        ("idle",),
        _start_covers_payroll,
    ),
    Target(
        "T-M17-1",
        "automate everything works: the delegator's median revenue to date is 0.85x to 1.2x the"
        " cautious strategy's, and it survives on at least cautious's count less 4 of 40 seeds",
        ("delegator", "cautious/events-on"),
        _m17_works,
    ),
    Target(
        "T-M17-2",
        "staff matter: with score-8 owners median revenue is at least 20% below the score-15"
        " run's, and seizures or heat-band months are worse on at least 24 of 40 paired seeds",
        ("delegator/weak", "delegator/strong"),
        _m17_staff,
    ),
    Target(
        "T-M17-3",
        "workload matters: one owner for all five areas earns at least 10% less than the spread",
        ("delegator/one", "delegator"),
        _m17_workload,
    ),
    Target(
        "T-M17-4",
        "a calm inbox: at most 2 proposals a month (median) and at most 10 other items a month"
        " besides the digest",
        ("delegator",),
        _m17_inbox,
    ),
    Target(
        "T-M17-5",
        "the leader's own actions a month fall by at least 80% after automating",
        ("delegator",),
        _m17_actions,
    ),
    Target(
        "T-M18-1",
        "nothing breaks without a family: with the setting none the family phase draws nothing",
        (),
        _not_read("a test (tests/unit/test_family.py)"),
    ),
    Target(
        "T-M18-2",
        "family time matters: at default family time the relationship stays above 50 to"
        " December 2016 on 32 of 40; with none, the partner leaves on 24 of 40",
        ("cautious/family", "aggressive/neglect"),
        _m18_family,
    ),
    Target(
        "T-M18-3",
        "stress bites the reckless: aggressive burns out by December 2016 on 16 of 40,"
        " cautious on at most 8",
        (AGGRESSIVE_ON, CAUTIOUS_ON),
        _m18_stress,
    ),
    Target(
        "T-M18-4",
        "heirs succeed: an heir succeeds at least once in dynasty runs to 2065",
        (),
        _not_read("the nightly dynasty test (tests/integration/test_dynasty_nightly.py)"),
    ),
    Target(
        "T-M18-5",
        "the temper: delegator/cautious against delegator, raised months and revenue",
        ("delegator/cautious", "delegator"),
        _m18_temper,
    ),
    Target(
        "T-M18-6",
        "dynasty runs: seeds 1-10 reach December 2065 or end by a recorded game over",
        (),
        _not_read("the nightly dynasty test (tests/integration/test_dynasty_nightly.py)"),
    ),
    Target(
        "T-M11-1",
        "research pays: the researcher's median revenue to date less research spending is at"
        " least 1.05x the cautious strategy's, and it survives on at least cautious's count"
        " less 4 of 40 seeds",
        ("researcher/events-on", "cautious/events-on"),
        _m11_pays,
    ),
    Target(
        "T-M11-4",
        "year-30 months under 500 ms with research running (the researcher, every rival"
        " researching)",
        (),
        _not_read("a timing guard (make check-timing)"),
    ),
    Target(
        "T-G-1",
        "turn-time budgets: year-30 months under 500 ms, 360-month mean under 250 ms",
        (),
        _not_read("a timing guard (make check-timing, nightly-timing)"),
    ),
    *THIRTY_TARGETS,
    *INFLUENCE_TARGETS,  # PL-M16
    *EXIT_TARGETS,  # PL-M19
    *SITDOWN_TARGETS,  # PL-M15
)


# PL-M10 sub-task 18: the rows met at PL-M10's merge. The nightly `calibration` job runs the
# runner with `--guard`, which fails when one of these misses; known misses stay readings.
GUARDED: Final[frozenset[str]] = frozenset(
    {
        *("T-M3c-1", "T-M3c-2", "T-M3c-3", "T-M5a-1", "T-M5a-2", "T-M5b-1", "T-M5b-2", "T-M5b-3"),
        *("T-M7b-1", "T-M7b-2", "T-M7c-1", "T-M7d-1", "T-M8-1", "T-M9c-1"),
        *("T-S18-1", "T-S18-2", "T-S18-3", "T-S18-4"),
        *(f"T-M10-{n}" for n in range(1, 11)),
    }
)  # T-M7c-3 is met within noise (two seeds short), so it stays a reading (brief item 16)


def guard_failures(verdicts: dict[str, dict[str, object]]) -> list[str]:
    """Each guarded row whose verdict is not `met` (or, PL-M10c, a bounded known miss or a
    reading within noise, still inside its bound), as a line for the job's log."""
    out = []
    for tid in sorted(GUARDED):
        row = verdicts.get(tid, {"reading": "not in the run", "verdict": "not read"})
        if row.get("verdict") not in ACCEPTED:
            out.append(f"{tid}: {row.get('reading')} ({row.get('verdict')}; met at PL-M10's merge)")
    return out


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

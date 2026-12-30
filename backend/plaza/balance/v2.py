"""PL-M20's headline targets, T-M20-1 to T-M20-8 (Reece, 2026-12-27; the brief's H-1 to H-8),
and the 30-year runs they read (sub-task 1).

Every band is written on seeds 1-40, thirty years, events on; the same run with events off is
printed beside it when the full set was played. `HEADLINE` is the runs the nightly plays;
`FULL` adds events off, the eager and pushing sit-down players and the other exit players, for
the weekly run and each phase's close (question 12).

"Survives" is an active organisation (Reece, 2026-12-27, question 2): in December of the year
at least one active member, and revenue earned that year, successors included. The first leader
still in office (not convicted, deposed or dead) is printed beside it."""

from __future__ import annotations

import statistics
from collections import Counter
from collections.abc import Callable
from typing import Any, Final

from plaza.balance.delegation import Delegator, DelegatorOne
from plaza.balance.exit_reference import EXIT_PLAYERS
from plaza.balance.readings import GameReading
from plaza.balance.rows import (
    NOT_THIRTY,
    SEEDS,
    THIRTY_YEARS,
    V1_YEAR,
    Readings,
    Run,
    Target,
    in_office,
    median,
    need,
    net,
    of,
    paired,
    survives,
    to_date,
)
from plaza.balance.sitdown_reference import SAT, SITDOWN_PLAYERS, WORD
from plaza.balance.strategies import STRATEGIES
from plaza.balance.substitution import Substituter
from plaza.balance.v2_players import V2_PLAYERS
from plaza.balance.world_players import WORLD_PLAYERS

PLAIN: Final[tuple[str, ...]] = tuple(STRATEGIES)
EXITER: Final = "launderer-to-exit"
OFF: Final = "/off"  # the same run with events off


def key(player: str) -> str:
    return f"{player}/30y"


def _runs(players: dict[str, Any], off: tuple[str, ...] = ()) -> dict[str, Run]:
    end = OFF if off else ""
    return {f"{key(name)}{end}": Run(cls, off, THIRTY_YEARS) for name, cls in players.items()}


_RESEARCH: Final = {k: v for k, v in V2_PLAYERS.items() if k.endswith("/research")}
_SPARING: Final = {k: v for k, v in SITDOWN_PLAYERS.items() if k.endswith("/sparing")}
_WORLD: Final[dict[str, Any]] = {
    **WORLD_PLAYERS,
    "caribbean": V2_PLAYERS["caribbean"],
    "us_corridors": V2_PLAYERS["us_corridors"],
    "us_exporter": V2_PLAYERS["us_exporter"],
}
_DELEGATORS: Final[dict[str, Any]] = {"delegator": Delegator, "delegator/one": DelegatorOne}
_HEADLINE: Final[dict[str, Any]] = {
    **STRATEGIES,
    EXITER: EXIT_PLAYERS[EXITER],
    **_RESEARCH,
    **_WORLD,
    **_SPARING,
    SAT: SITDOWN_PLAYERS[SAT],
    **_DELEGATORS,
    "substituter": Substituter,  # for the guard on T-M12-1 and T-M12-2
}
_BESIDE: Final[dict[str, Any]] = {
    **{k: v for k, v in SITDOWN_PLAYERS.items() if k.endswith("/sitdowns")},
    WORD: SITDOWN_PLAYERS[WORD],
    **{k: v for k, v in V2_PLAYERS.items() if k.endswith("/pushing")},
    **{k: v for k, v in EXIT_PLAYERS.items() if k != EXITER},
}
HEADLINE: Final[dict[str, Run]] = _runs(_HEADLINE)
FULL: Final[dict[str, Run]] = {
    **HEADLINE,
    **_runs(_BESIDE),
    **_runs(_HEADLINE, ("events",)),
}


def _hits(rows: list[GameReading], ok: Callable[[GameReading], bool]) -> int:
    return sum(1 for r in rows if ok(r))


type Judged = tuple[str, bool]


def _both(read: Callable[[Readings, str], Judged | None]) -> Callable[[Readings], tuple[str, str]]:
    """The verdict on the runs with events on, and events off beside it when they were played."""

    def out(rs: Readings) -> tuple[str, str]:
        on = read(rs, "")
        if on is None:
            return NOT_THIRTY, "not read"
        off = read(rs, OFF)
        text = on[0] + (f"; events off: {off[0]}" if off else "")
        return text, "met" if on[1] else "miss"

    return out


def _cautious(rs: Readings, end: str) -> Judged | None:
    rows = of(rs, key("cautious") + end)
    if not rows:
        return None
    hit = _hits(rows, survives)
    text = f"{hit}/{len(rows)} (band 28/40); first leader in office {_hits(rows, in_office)}"
    return text, hit >= need(28, len(rows))


def _ahead_by(year: int) -> Callable[[GameReading, GameReading], bool]:
    return lambda x, y: sum(x.revenue[:year]) > sum(y.revenue[:year])


def _aggressive(rs: Readings, end: str) -> Judged | None:
    a_key, c_key = key("aggressive") + end, key("cautious") + end
    a, c = of(rs, a_key), of(rs, c_key)
    if not a or not c:
        return None
    ahead = []
    for year in (3, V1_YEAR, THIRTY_YEARS):
        hit, n = paired(rs, a_key, c_key, _ahead_by(year))
        ahead.append(hit)
    fell_a, fell_c = (len(rows) - _hits(rows, survives) for rows in (a, c))
    held_a, held_c = (_hits(rows, in_office) for rows in (a, c))
    text = (
        f"(a) ahead at 2008, 2016 and 2035 on {ahead[0]}, {ahead[1]}, {ahead[2]} of {n} (band"
        f" 32/40); (b) fell {fell_a} against {fell_c} (band 12 more); (c) {fell_a} (band at most"
        f" 34/40); first leader in office {held_a} against {held_c}"
    )
    ok = (
        min(ahead) >= need(32, n)
        and fell_a - fell_c >= need(12, n)
        and fell_a <= 34 * len(a) // SEEDS
    )
    return text, ok


SCRUTINY: Final = ("heat", "clean_years", "case", "hidden_case")  # question 7


def _exits(rs: Readings, end: str) -> Judged | None:
    rows = of(rs, key(EXITER) + end)
    if not rows:
        return None
    n = len(rows)
    hit = _hits(rows, lambda r: r.exit_year is not None)
    causes = Counter(c for r in rows for c in r.exit_failures)
    failed = sum(causes.values())
    ours = sum(causes[c] for c in SCRUTINY)
    share = f"{ours * 100 / failed:.0f}%" if failed else "none"
    named = ", ".join(f"{c} {k}" for c, k in causes.most_common()) or "-"
    text = f"exits {hit}/{n} (band 10-25); failed reviews on heat or scrutiny {share} of {failed}"
    ok = need(10, n) <= hit <= 25 * n // SEEDS and (not failed or ours * 10 >= 6 * failed)
    return f"{text} (band 60%): {named}", ok


def _research(rs: Readings, end: str) -> Judged | None:
    parts, ok = [], True
    for name in PLAIN:
        with_key, plain_key = key(f"{name}/research") + end, key(name) + end
        w, p = of(rs, with_key), of(rs, plain_key)
        if not w or not p:
            return None
        base = median(p, to_date)
        ratio = median(w, net) / base if base else 0.0
        hit, n = paired(rs, with_key, plain_key, lambda x, y: net(x) > to_date(y))
        lives = _hits(w, survives) - _hits(p, survives)
        first = _hits(w, in_office) - _hits(p, in_office)
        parts.append(
            f"{name} {ratio:.2f}x, ahead {hit}/{n}, survival {lives:+d} (first leader {first:+d})"
        )
        ok &= ratio > 1.0 and hit >= need(24, n) and lives >= -need(4, n)
    return "; ".join(parts) + " (band above 1.00x, 24/40, no more than 4 lower)", ok


REGIONS: Final = {2: "Andean", 3: "Pacific", 4: "Caribbean"}  # tunable-exempt: corridors.yaml
MARKETS: Final = {2: "US Midwest", 3: "US East", 4: "Europe"}  # tunable-exempt: ids, as named
CAMPAIGNERS: Final = ("corridors", "caribbean", "us_corridors")
FORCE_MONTHS: Final = 60  # tunable-exempt: the band's median (question 4)


def _corridors(rs: Readings, end: str) -> Judged | None:
    games = {name: of(rs, key(name) + end) for name in _WORLD}
    if not all(games.values()):
        return None
    n = len(games["corridors"])

    def best(wanted: Callable[[GameReading], dict[int, int]], where: int) -> tuple[int, str]:
        return max((_hits(rows, lambda r: where in wanted(r)), k) for k, rows in games.items())

    parts, ok = [], True
    for names, wanted in (
        (REGIONS, lambda r: r.regions_entered),
        (MARKETS, lambda r: r.markets_opened),
    ):
        for where, label in names.items():
            hit, who = best(wanted, where)
            parts.append(f"{label} {hit}" + (f" ({who})" if hit else ""))
            ok &= hit >= need(24, n)
    force = []
    won = False
    for name in CAMPAIGNERS:
        held = [r for r in games[name] if r.held_abroad and r.held_abroad[1]]
        by_2016 = [r for r in held if r.held_abroad and r.held_abroad[0] < V1_YEAR * 12]
        months = [
            r.held_abroad[0] - r.campaign_turn
            for r in by_2016
            if r.held_abroad and r.campaign_turn is not None
        ]
        mid = statistics.median(months) if months else None
        force.append(f"{name} {len(by_2016)}/{n}, median {'-' if mid is None else f'{mid:g}'}")
        won |= len(by_2016) >= need(20, n) and mid is not None and mid <= FORCE_MONTHS
    text = (
        f"(a) {', '.join(parts)} of {n} (band 24/40 each); (b) first plaza abroad taken by"
        f" 2016: {'; '.join(force)} months (band 20/40, {FORCE_MONTHS} months)"
    )
    return text, ok and won


def _sitdowns(rs: Readings, end: str) -> Judged | None:
    plain = [r for name in PLAIN for r in of(rs, key(name) + end)]
    sat = [r for name in PLAIN for r in of(rs, key(f"{name}/sparing") + end)]
    if not plain or len(plain) != len(sat):
        return None
    n = len(plain)
    lives, base = _hits(sat, survives), _hits(plain, survives)
    money, money_base = median(sat, to_date), median(plain, to_date)
    held: Counter[str] = Counter()
    for r in [*sat, *of(rs, key(SAT) + end)]:
        held.update(r.sitdowns)
    shares = {}
    for about in sorted({k.partition(".")[0] for k in held}):
        total = sum(c for k, c in held.items() if k.startswith(f"{about}."))
        shares[about] = held[f"{about}.agreed"] * 100 / total
    text = (
        f"(a) survive {lives} against {base} of {n} (band 4 of 200 below), first leader in"
        f" office {_hits(sat, in_office)} against {_hits(plain, in_office)}, median revenue"
        f" {money / money_base if money_base else 0:.2f}x (band 1.00x); (b) agreed "
        + ", ".join(f"{k} {v:.0f}%" for k, v in shares.items())
        + " (band 40-90%)"
    )
    ok = lives >= base - need(4, n // len(PLAIN)) and money >= money_base
    return text, ok and bool(shares) and all(40 <= v <= 90 for v in shares.values())


def _delegation(rs: Readings, end: str) -> Judged | None:
    d, one, c = (of(rs, key(k) + end) for k in ("delegator", "delegator/one", "cautious"))
    if not d or not one or not c:
        return None

    def at(rows: list[GameReading], year: int) -> float:
        return median(rows, lambda r: sum(r.revenue[:year]))

    parts, ok = [], True
    for year in (V1_YEAR, THIRTY_YEARS):
        base, spread = at(c, year), at(d, year)
        ratio = spread / base if base else 0.0
        less = 1 - at(one, year) / spread if spread else 0.0
        lives = sum(survives(r, year) for r in d) - sum(survives(r, year) for r in c)
        first = sum(in_office(r, year) for r in d) - sum(in_office(r, year) for r in c)
        parts.append(
            f"{2005 + year}: {ratio:.2f}x, survival {lives:+d} (first leader {first:+d}),"
            f" one owner {less:.0%} less"
        )
        if year == V1_YEAR:
            ok = 0.85 <= ratio <= 1.2 and lives >= -need(4, len(d)) and less >= 0.1
    return "; ".join(parts) + " (bands at 2016: 0.85-1.2x, 4 lower at most, 10%)", ok


def _turn_time(rs: Readings) -> tuple[str, str]:
    del rs
    return "read by make check-timing, run alone (every month under 500 ms)", "not read"


def _keys(*players: str) -> tuple[str, ...]:
    return tuple(key(p) for p in players)


# The 30-year guard: every row met at PL-M20's close, which must stay met.
GUARDED_30: Final[frozenset[str]] = frozenset(
    {
        *("T-M11-2", "T-M12-1", "T-M12-2", "T-M13-1", "T-M13-5"),
        *(f"T-M20-{n}" for n in range(1, 8)),  # T-M20-8 is `make check-timing`'s
    }
)

V2_TARGETS: Final[tuple[Target, ...]] = (
    Target(
        "T-M20-1",
        "a cautious strategy survives: an active organisation in December 2035, 28 of 40",
        _keys("cautious"),
        _both(_cautious),
    ),
    Target(
        "T-M20-2",
        "an aggressive strategy grows faster but falls more often: ahead of cautious on 32 of"
        " 40, fallen by 2035 on at least 12 more seeds and on at most 34 of 40",
        _keys("aggressive", "cautious"),
        _both(_aggressive),
    ),
    Target(
        "T-M20-3",
        "launderer-to-exit exits on 10-25 of 40, and at least 60% of failed reviews break on"
        " heat or scrutiny",
        _keys(EXITER),
        _both(_exits),
    ),
    Target(
        "T-M20-4",
        "each strategy with research beats itself without it, net of research, on 24 of 40",
        _keys(*_RESEARCH, *PLAIN),
        _both(_research),
    ),
    Target(
        "T-M20-5",
        "every corridor and market within some player's reach on 24 of 40, and a first plaza"
        " abroad taken by force by 2016 on 20 of 40 within 60 months",
        _keys(*_WORLD),
        _both(_corridors),
    ),
    Target(
        "T-M20-6",
        "one sit-down a quarter costs no more than 4 of 200 organisations and no revenue, and each"
        " counterpart agrees on 40-90%",
        _keys(*_SPARING, SAT, *PLAIN),
        _both(_sitdowns),
    ),
    Target(
        "T-M20-7",
        "delegation: 0.85x-1.2x cautious's revenue by 2016, survival within 4, one owner earns"
        " at least 10% less",
        _keys(*_DELEGATORS, "cautious"),
        _both(_delegation),
    ),
    Target(
        "T-M20-8",
        "year 30 stays fast: every month under 500 ms, everything live, fastest of three",
        (),
        _turn_time,
    ),
)

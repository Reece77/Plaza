"""PL-M8 sub-task 13: the events' calibration readings (decisions made, seeds 1-10, 10 years).

PL-M5b's two reference players (`tests.agency_reference`): *cautious* (no action) and
*aggressive* (the logistics reference player with heavy tax). Neither answers an event: every
event resolves to its first choice at the next Continue, as a headless run does
(`auto_resolve(critical=True)`), so the readings are of what the director offers.

For each seed it records events a year (all, and by severity), the most critical events in any
year, drawn events against `max_slots` (months the cap bound), storylines opened and how each
ended, texts by kind, and checks the caps: drawn events a month, the critical gap, active
storylines. PL-M8b adds PL-M7b's two reference players (`tests.rivals_reference`): the
*warlord*, who opens an all-out war in its third year, and the *passive* player, on whom the
rivals' wars fall; and a column of the conflict category's templates.

Run `uv run python -m tests.events_reference [years] [seeds] [players] > file` (CLAUDE.md rule 7).
"""

from __future__ import annotations

import sys
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from itertools import pairwise
from typing import Final

from simcore.events.models import EventsState
from simcore.kernel.errors import SimError

from plaza.loader import game_data
from plaza.sim.data_models import GameData
from plaza.sim.events_catalog import CRISES, ENGINE_QUEUED
from plaza.sim.events_state import EventNotes
from plaza.sim.events_story import PROGRESS
from tests.agency_reference import AggressiveGame, CautiousGame
from tests.load import PureGame
from tests.rivals_reference import PassiveGame, WarlordGame

YEARS = 10  # tunable-exempt: the v1 horizon (2006-2015)
MONTHS_PER_YEAR = 12  # tunable-exempt: the calendar
NOT_DRAWN = frozenset(ENGINE_QUEUED) | frozenset(PROGRESS.values())


@dataclass
class EventsReading:
    years: int = 0
    events: int = 0
    by_severity: Counter[str] = field(default_factory=Counter)
    by_category: Counter[str] = field(default_factory=Counter)
    critical_max_year: int = 0
    cap_months: int = 0  # months whose drawn events reached max_slots
    over_cap: int = 0  # months over max_slots (must be 0)
    gap_breaches: int = 0  # critical events closer than critical_gap_turns (must be 0)
    storyline_breaches: int = 0  # months with more than max_storylines active (must be 0)
    storylines: Counter[str] = field(default_factory=Counter)  # key -> opened
    endings: Counter[str] = field(default_factory=Counter)  # ending template -> count
    texts: Counter[str] = field(default_factory=Counter)
    conflict: Counter[str] = field(default_factory=Counter)  # PL-M8b: conflict templates shown

    @property
    def per_year(self) -> float:
        return self.events / self.years if self.years else 0.0


def _drawn(template_id: str, storyline_id: int | None) -> bool:
    return template_id not in NOT_DRAWN and storyline_id is None


def play(make: Callable[[GameData, int], PureGame], seed: int, years: int) -> EventsReading:
    data = game_data()
    bal = data.balance.events
    game = make(data, seed)
    r = EventsReading()
    for _ in range(years * MONTHS_PER_YEAR):
        try:
            game.month()
        except SimError:
            break
        r.years = (game.state.turn + MONTHS_PER_YEAR - 1) // MONTHS_PER_YEAR
        es = game.state.sub(EventsState)
        active = sum(1 for s in es.storylines if s.status == "active")
        if active > bal.max_storylines:
            r.storyline_breaches += 1
    es = game.state.sub(EventsState)
    last = game.state.turn
    shown = [e for e in es.events if e.turn <= last and e.status != "pending"]
    r.events = len(shown)
    r.by_severity = Counter(e.severity for e in shown)
    r.by_category = Counter(e.category for e in shown)
    per_year = Counter(e.turn // MONTHS_PER_YEAR for e in shown if e.severity == "critical")
    r.critical_max_year = max(per_year.values(), default=0)
    drawn = Counter(e.turn for e in shown if _drawn(e.template_id, e.storyline_id))
    r.cap_months = sum(1 for n in drawn.values() if n >= bal.max_slots)
    r.over_cap = sum(1 for n in drawn.values() if n > bal.max_slots)
    crit = sorted(e.turn for e in shown if e.severity == "critical" and e.template_id in CRISES)
    r.gap_breaches = sum(1 for a, b in pairwise(crit) if b - a < bal.critical_gap_turns)
    r.storylines = Counter(s.key for s in es.storylines)
    for s in es.storylines:
        if s.status != "ended":
            r.endings["(running)"] += 1
            continue
        mine = [e for e in es.events if e.storyline_id == s.id]
        r.endings[mine[-1].template_id if mine else "(none)"] += 1
    r.texts = Counter(n.kind for n in game.state.sub(EventNotes).texts)
    r.conflict = Counter(e.template_id for e in shown if e.category == "conflict")
    return r


def _counter(c: Counter[str]) -> str:
    return ", ".join(f"{k} {v}" for k, v in sorted(c.items())) or "-"


PLAYERS: Final = {
    "cautious": CautiousGame,
    "aggressive": AggressiveGame,
    "warlord": WarlordGame,  # PL-M8b
    "passive": PassiveGame,
}


def main(
    years: int = YEARS, seeds: range = range(1, 11), players: tuple[str, ...] = tuple(PLAYERS)
) -> None:
    w = sys.stdout.write
    for label in players:
        make = PLAYERS[label]
        w(f"\n## {label}\n\n")
        cols = (
            "seed", "events/yr", "minor", "major", "critical", "crit max/yr", "cap months",
            "breaches", "storylines", "endings", "texts", "categories", "conflict",
        )  # fmt: skip
        w("| " + " | ".join(cols) + " |\n")
        w("|" + " --- |" * len(cols) + "\n")
        for seed in seeds:
            r = play(make, seed, years)  # type: ignore[arg-type]
            breaches = r.over_cap + r.gap_breaches + r.storyline_breaches
            w(
                f"| {seed} | {r.per_year:.1f} | {r.by_severity['minor']} | "
                f"{r.by_severity['major']} | {r.by_severity['critical']} | "
                f"{r.critical_max_year} | {r.cap_months} | {breaches} | "
                f"{_counter(r.storylines)} | {_counter(r.endings)} | {_counter(r.texts)} | "
                f"{_counter(r.by_category)} | {_counter(r.conflict)} |\n"
            )
            sys.stdout.flush()


if __name__ == "__main__":
    args = sys.argv[1:]
    years = int(args[0]) if args else YEARS
    chosen = tuple(args[2].split(",")) if len(args) > 2 else tuple(PLAYERS)
    main(years, range(1, int(args[1]) + 1) if len(args) > 1 else range(1, 11), chosen)

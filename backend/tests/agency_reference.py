"""PL-M5b sub-task 15: the agency's calibration readings (decisions made, seeds 1-10).

Two reference players, as PL-M5a's 30-year heat reading used:

- *cautious*: no action (the start field and the start route only);
- *aggressive*: PL-M3c's logistics reference player (`tests.logistics_reference`), setting
  heavy tax in every held plaza each January.

For each seed it records the year (1 = 2006) of the first case opened, the first
investigation reached, the first site lost to a raid, the first leader-level member arrested (rank
lieutenant or above, or the leader taken into custody), the leader taken into custody and
captured, the cases by the furthest
stage they reached, informants flipped, and organisation heat each December.

Run `uv run python -m tests.agency_reference [years] [seeds] > file` (CLAUDE.md rule 7: write
long runs to a file). The output is the tables recorded in the brief's Decisions made.
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from dataclasses import dataclass, field

from simcore.kernel.errors import SimError
from simcore.state import CoreState

from plaza.loader import game_data
from plaza.sim.agency_data import STAGES
from plaza.sim.agency_state import Enforcement
from plaza.sim.data_models import GameData
from plaza.sim.heat_state import Heat
from plaza.sim.members import Members
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.territory_actions import SetTaxLevel
from plaza.sim.territory_state import Territory
from tests.load import PureGame
from tests.logistics_reference import ReferenceGame

YEARS = 10  # tunable-exempt: the v1 horizon (2006-2015)
MONTHS_PER_YEAR = 12  # tunable-exempt: the calendar
LEADER_LEVELS = ("lieutenant", "council", "leader")  # tunable-exempt: leader-level ranks


class CautiousGame(PureGame):
    """No action: the start field and the start route only."""

    target = 0

    def month(self):  # type: ignore[no-untyped-def]
        from simcore.kernel.ledger import apply_entries  # noqa: F401

        from plaza.sim.decisions import Decisions
        from plaza.sim.turn import advance_turn

        result = advance_turn(self.state, Decisions(), self.rng, self.data, self.balances)
        self.state, self.balances = result.new_state, dict(result.balances)
        self.log.extend(result.log_items)
        return result


class AggressiveGame(ReferenceGame):
    """The logistics reference player, with heavy tax in every held plaza each January."""

    def month(self):  # type: ignore[no-untyped-def]
        if self.state.turn % MONTHS_PER_YEAR == 0:
            for hold in self.state.sub(Territory).holds:
                if hold.held:
                    self.state = self._try(self.state, SetTaxLevel(hold.plaza_id, "heavy"))
        return super().month()


@dataclass
class Reading:
    first_case: int | None = None
    first_investigation: int | None = None
    first_raid: int | None = None
    first_leader_level_arrest: int | None = None
    first_custody: int | None = None
    captured: int | None = None
    furthest: dict[str, int] = field(default_factory=dict)
    cases_10y: int = 0
    furthest_10y: int = -1
    flipped: int = 0
    org_heat: list[int] = field(default_factory=list)


def _year(turn: int) -> int:
    return turn // MONTHS_PER_YEAR + 1


def play(make: Callable[[GameData, int], PureGame], seed: int, years: int) -> Reading:
    data = game_data()
    game = make(data, seed)
    r = Reading()
    for _ in range(years * MONTHS_PER_YEAR):
        try:
            game.month()
        except SimError:
            break
        state: CoreState = game.state
        enf = state.sub(Enforcement)
        mine = [c for c in enf.cases if c.kind != "rival"]  # PL-M7a: the player's cases only
        turn = state.turn - 1
        year = _year(turn)
        if mine and r.first_case is None:
            r.first_case = year
        for c in mine:
            if c.case.stage_index >= 1 and r.first_investigation is None:
                r.first_investigation = year
        for item in game.log[-200:]:
            if item.turn != turn:
                continue
            if (
                item.template == "site_raided"
                and dict(item.params).get("equipment") == 1
                and r.first_raid is None
            ):
                r.first_raid = year  # the site is lost: its equipment seized, the site closed
            if item.template == "leader_custody" and r.first_custody is None:
                r.first_custody = year
                if r.first_leader_level_arrest is None:
                    r.first_leader_level_arrest = year  # the leader's arrest is custody
            if item.template in ("successor_chosen", "no_successor") and r.captured is None:
                r.captured = year
        members = state.sub(Members)
        for e in members.employments:
            if e.entity_id == PLAYER_ORG_ID and e.end_reason == "arrested" and e.end_turn == turn:
                p = members.person(e.person_id)
                lead = p is not None and p.level in LEADER_LEVELS
                if lead and r.first_leader_level_arrest is None:
                    r.first_leader_level_arrest = year
        if state.turn % MONTHS_PER_YEAR == 0:
            r.org_heat.append(state.sub(Heat).org_bp // 100)
    enf = game.state.sub(Enforcement)
    for c in enf.cases:
        if c.kind == "rival":  # PL-M7a: rivals' cases are World news, not the player's
            continue
        name = c.case.outcome or STAGES[c.case.stage_index]
        r.furthest[name] = r.furthest.get(name, 0) + 1
        if _year(c.case.opened_turn) <= YEARS:
            r.cases_10y += 1
            r.furthest_10y = max(r.furthest_10y, c.case.stage_index)
    r.flipped = len(enf.informants)
    return r


def main(years: int = 30, seeds: range = range(1, 11)) -> None:
    w = sys.stdout.write
    for label, make in (("cautious", CautiousGame), ("aggressive", AggressiveGame)):
        w(f"\n## {label}\n\n")
        cols = (
            "seed", "case", "inv.", "raid", "leader-level arrest", "custody", "captured",
            "cases (10y)", "furthest (10y)", "flipped", "stages reached", "org heat by year",
        )  # fmt: skip
        w("| " + " | ".join(cols) + " |\n")
        w("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |\n")
        for seed in seeds:
            r = play(make, seed, years)  # type: ignore[arg-type]
            far = "-" if r.furthest_10y < 0 else STAGES[r.furthest_10y]
            stages = ", ".join(f"{k} {v}" for k, v in sorted(r.furthest.items()))
            w(
                f"| {seed} | {r.first_case or '-'} | {r.first_investigation or '-'} | "
                f"{r.first_raid or '-'} | {r.first_leader_level_arrest or '-'} | "
                f"{r.first_custody or '-'} | {r.captured or '-'} | {r.cases_10y} | {far} | "
                f"{r.flipped} | {stages} | {' '.join(str(h) for h in r.org_heat)} |\n"
            )
            sys.stdout.flush()


if __name__ == "__main__":
    args = sys.argv[1:]
    years = int(args[0]) if args else 30
    main(years, range(1, int(args[1]) + 1) if len(args) > 1 else range(1, 11))

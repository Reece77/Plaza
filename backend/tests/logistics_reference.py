"""PL-M3c sub-task 10: the logistics reference player, for calibrating the named threshold
(ADR PL-0011: about four named shipments a month at stage 3).

PL-M3a.1's load player (recruitment, crews, claims), recruiting to `TARGET` members so it
passes stage 3 (60). It has three sites in the home plaza: the start field worked by the root,
a greenhouse worked by a crew of two, and a small methamphetamine lab worked by a crew of the
two producers. It has four open routes: the start route carrying cash home, and Sonora to
Yuma, Sierra to Juárez and Air to Phoenix carrying cargo only. It spreads its cargo over the
four routes (`SHARE`), as PL-0011's stage-3 player plans several shipments a month rather
than one.

Run `uv run python -m tests.logistics_reference` for the readings by stage over seeds 1-10.
"""

from __future__ import annotations

import statistics
import sys
from collections import defaultdict

from simcore.kernel.errors import SimError
from simcore.state import CoreState

from plaza.loader import game_data
from plaza.sim.actions import Action
from plaza.sim.data_models import GameData
from plaza.sim.logistics_actions import OpenRouteAction, SetRouteCash, SetRouteLoad
from plaza.sim.logistics_state import Logistics
from plaza.sim.org_actions import CreateUnit, MoveMember
from plaza.sim.supply_actions import AssignSiteCrew, OpenSite
from tests.load import PureGame

TARGET = 90  # tunable-exempt: the reference's headcount, past stage 3
MONTHS = 240  # tunable-exempt: twenty years, so most seeds spend years at stage 3
HOME = 4
SHARE = 10  # tunable-exempt: the reference's load a product on each truck route, in lots
START: tuple[Action, ...] = (
    OpenSite(HOME, "field", "makeshift", "cannabis", "greenhouse_cultivation"),
    OpenSite(HOME, "small_lab", "small_lab", "methamphetamine", "ephedrine_era"),
    CreateUnit("crew", "Growers"),  # unit 1
    CreateUnit("crew", "Lab"),  # unit 2
    MoveMember(8, 1),
    MoveMember(9, 1),
    MoveMember(3, 2),
    MoveMember(4, 2),
    AssignSiteCrew(2, 1),
    AssignSiteCrew(3, 2),
    OpenRouteAction(3),
    OpenRouteAction(5),
    OpenRouteAction(8),
    SetRouteCash(3, False),
    SetRouteCash(5, False),
    # spread the cargo: each truck route takes at most SHARE lots of a product a month, and the
    # air route takes the rest (routes run in id order: 1, 3, 5, then 8)
    *(SetRouteLoad(r, p, SHARE) for r in (1, 3, 5) for p in ("cannabis", "methamphetamine")),
)


class ReferenceGame(PureGame):
    target = TARGET

    def __init__(self, data: GameData, seed: int) -> None:
        super().__init__(data, seed)
        for action in START:
            self.state = self._try(self.state, action)

    def _try(self, state: CoreState, action: Action) -> CoreState:
        try:
            return self._act(state, action)
        except SimError:
            return state


def named_by_stage(data: GameData, seed: int, months: int = MONTHS) -> dict[int, list[int]]:
    """Named shipments (cargo and cash) each month, grouped by the month's stage. From PL-M5b a
    game can end early, its leader captured with no successor (the reference names none): its
    months end there."""
    game = ReferenceGame(data, seed)
    out: dict[int, list[int]] = defaultdict(list)
    for _ in range(months):
        if game.state.meta.status != "active":
            break
        game.month()
        month = game.state.sub(Logistics).month
        out[month.stage].append(month.named)
    return dict(out)


def readings(seeds: range = range(1, 11), events: bool = False) -> dict[int, tuple[float, int]]:
    """Each stage's mean named shipments a month over the seeds, with its month count.

    PL-M5b (Reece, 2026-12-05): measured with the agency disabled (`agency.enabled: false`,
    the equivalence switch). The reference calibrates the named thresholds by stage, not
    survival under enforcement, and the agency raids its sites.

    PL-M7a (Reece, 2026-12-08): measured with rivals disabled too (`rivals.enabled: false`,
    the same switch), for the same reason; rivals' effect on named shipments is PL-M10's.

    PL-M8 (Reece, 2026-12-09, question 7): measured with events disabled too
    (`events.enabled: false`); `events=True` reads it with events on (PL-M10's input)."""
    from tests.support import agency_disabled, events_disabled, rivals_disabled

    data = rivals_disabled(agency_disabled(game_data()))
    if not events:
        data = events_disabled(data)
    pooled: dict[int, list[int]] = defaultdict(list)
    for seed in seeds:
        for stage_no, counts in named_by_stage(data, seed).items():
            pooled[stage_no].extend(counts)
    return {s: (statistics.fmean(c), len(c)) for s, c in sorted(pooled.items())}


if __name__ == "__main__":
    for stage_no, (mean, n) in readings(events="--events-on" in sys.argv).items():
        sys.stdout.write(f"stage {stage_no}: {mean:.2f} named a month over {n} months\n")

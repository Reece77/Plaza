"""PL-M12: the `substituter` balance player and the race's readings (brief sub-task 6).

`Substituter` plays the aggressive strategy. It also starts each substitution of a product it
makes, funded as PL-M11's researcher funds a project: the last of the planner's wants, granted
only when cash at home covers its whole cost after everything else, with a running project's
unpaid cost held back. When a family opens to it, by its research or to everyone, its sites
move to the open family whose precursors the controls have pressed least (the Supply chain
screen shows each one's terms against their base), counting its own lead.

`RaceLog` watches a game for T-M12-2 to T-M12-4. It is a measurement, not a player: it reads
rivals' research and lots, which no player and no screen sees.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable
from typing import Final

from simcore.state import CoreState

from plaza.balance.planner import Want
from plaza.balance.players import Move
from plaza.balance.strategies import Aggressive
from plaza.sim.data_models import GameData
from plaza.sim.precursors.race import lead_bp, squeeze, substitutions
from plaza.sim.precursors.timeline import era_now, timeline, ym_of
from plaza.sim.research.actions import StartResearch
from plaza.sim.research.config import Node
from plaza.sim.research.projects import family_open
from plaza.sim.research.state import Research
from plaza.sim.research.views import research_view
from plaza.sim.rivals_state import Rivals
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.supply_actions import SetSitePlan
from plaza.sim.supply_state import Supply

WINDOW: Final = 12  # tunable-exempt: the months read before and after (brief sub-task 6)


class Substituter(Aggressive):
    """Aggressive play, plus each substitution of what it makes, from spare cash."""

    def reserves(self) -> tuple[Want, ...]:
        running: list[Want] = []
        for p in self.state.sub(Research).projects_of(PLAYER_ORG_ID):
            node = self.data.research.by_key(p.node)
            if p.active and node is not None:
                running.append(Want(f"research:{p.node}", node.project_cost()[0] - p.paid_cents))
        return (*super().reserves(), *running)

    def wants(self) -> list[Move]:
        return [*super().wants(), *self.substitution_moves()]

    def substitution_moves(self) -> list[Move]:
        made = self._made()
        for node in substitutions(self.state, self.data, PLAYER_ORG_ID, rival=False):
            assert node.founding is not None and node.founding.family is not None
            family = self.data.process_families.by_key(node.founding.family)
            if family is not None and family.product in made:
                return [(Want(f"research:{node.key}", node.project_cost()[0]), self._start(node))]
        return []

    def _start(self, node: Node) -> Callable[[], None]:
        def run() -> None:
            idle = [
                (max((s.lo + s.hi) / 2 for s in m.skills if s.branch == node.branch), -m.id, m.id)
                for m in research_view(self.state, self.data).members
                if m.researching is None
            ]
            pick = max(idle, default=None)
            self.attempt(StartResearch(node.key, None if pick is None else pick[2]))

        return run

    def before_turn(self) -> None:
        super().before_turn()
        self.switch_families()

    def switch_families(self) -> None:
        """Each site to the best family open to it (`worth`), if that beats the one it runs."""
        for site in self.state.sub(Supply).sites:
            best = max(
                (
                    f.key
                    for f in self.data.process_families.of_product(site.product)
                    if family_open(self.state, self.data, f.key)
                ),
                key=self.worth,
                default=site.family,
            )
            if self.worth(best) > self.worth(site.family):
                self.attempt(SetSitePlan(site.id, site.plan_pct, best))

    def worth(self, key: str) -> tuple[int, int]:
        """What controls leave of the family's deliveries, times the player's own lead, then
        the lower cost."""
        family = self.data.process_families.by_key(key)
        assert family is not None, key
        pressed = squeeze(self.data, era_now(self.state, self.data), family)
        lead = lead_bp(self.state, self.data, PLAYER_ORG_ID, key)
        return pressed.delivery_bp * lead, -pressed.cost_bp


class RaceLog:
    """A game's substitutions, each organisation's lots sold and the player's lots by family,
    month by month from the first announcement less a year."""

    def __init__(self, data: GameData) -> None:
        self.data = data
        self.through: dict[tuple[str, int], int] = {}  # (family, organisation) -> turn
        self.opens: dict[str, int] = {}  # family -> the turn it opens to everyone
        self.lands: dict[int, set[str]] = {}  # turn a control landed -> products it reached
        self.sold: dict[tuple[str, int], Counter[int]] = {}  # (product, turn) -> lots by org
        self.made: dict[tuple[str, int], tuple[int, int]] = {}  # (family, turn) -> made, wanted

    def watch(self, state: CoreState) -> None:
        """Read the month just played (`state.turn - 1`)."""
        turn = state.turn - 1
        line = timeline(state, self.data)
        nodes = {}
        for key, window in line.windows.items():
            node = self.data.research.founding_family(key)
            if node is None or not line.announced(key, ym_of(state)):
                continue
            nodes[node.key] = key
            if window.opens is not None:
                self.opens[key] = _turn(window.opens, state.meta.start_ym)
        research = state.sub(Research)
        for known in (*research.known, *research.rival_known):
            if known.node in nodes:
                self.through.setdefault((nodes[known.node], known.org_id), known.turn)
        supply = state.sub(Supply)
        products = {w.product for w in line.windows.values()}
        for product in products:
            lots: Counter[int] = Counter()
            for m in supply.markets:
                if m.turn == turn and m.product == product:
                    lots[PLAYER_ORG_ID] += m.sold_lots
            for rival in state.sub(Rivals).active():
                lots[rival.id] += dict(rival.last_sold).get(product, 0)
            self.sold[(product, turn)] = lots
        for site in supply.sites:
            if site.product in products and site.last_turn == turn and site.last_wanted_lots:
                made, wanted = self.made.get((site.family, turn), (0, 0))
                self.made[(site.family, turn)] = (
                    made + site.last_output_lots,
                    wanted + site.last_wanted_lots,
                )
        for node_key in line.steps:
            for step in line.steps_of(node_key):
                if _turn(step.lands, state.meta.start_ym) == turn and step.kind != "shown":
                    for f in self.data.process_families.families:
                        if node_key in f.accepts:
                            self.lands.setdefault(turn, set()).add(f.key)

    def _share_bp(self, product: str, org: int, turns: range) -> int | None:
        rows = [self.sold[(product, t)] for t in turns if (product, t) in self.sold]
        total = sum(sum(r.values()) for r in rows)
        if len(rows) < WINDOW or not total:
            return None
        return sum(r[org] for r in rows) * 10_000 // total

    def races(self) -> list[dict[str, object]]:
        """A row for each family some organisation completed before it opened to everyone."""
        out: list[dict[str, object]] = []
        for key in sorted({f for f, _org in self.through}):
            opens = self.opens.get(key)
            rows = sorted(
                (turn, org)
                for (f, org), turn in self.through.items()
                if f == key and (opens is None or turn < opens)
            )
            family = self.data.process_families.by_key(key)
            if not rows or family is None:
                continue
            first, org = rows[0]
            out.append(
                {
                    "family": key,
                    "first_is_player": org == PLAYER_ORG_ID,
                    "turn": first,
                    "rivals_through": sum(1 for _t, o in rows if o != PLAYER_ORG_ID),
                    "margin_months": rows[1][0] - first if len(rows) > 1 else None,
                    "share_before_bp": self._share_bp(
                        family.product, org, range(first - WINDOW + 1, first + 1)
                    ),
                    "share_after_bp": self._share_bp(
                        family.product, org, range(first + 1, first + WINDOW + 1)
                    ),
                }
            )
        return out

    def announced(self) -> list[str]:
        """The families whose race this game saw open."""
        return sorted(self.opens)

    def controls(self) -> list[dict[str, object]]:
        """For each control that reached a family the player worked in through the year before
        and the year after: the lots it made of those it set out to make."""
        out: list[dict[str, object]] = []
        for turn, families in sorted(self.lands.items()):
            for key in sorted(families):
                before = [self.made.get((key, t)) for t in range(turn - WINDOW, turn)]
                after = [self.made.get((key, t)) for t in range(turn, turn + WINDOW)]
                a, b = [x for x in before if x], [x for x in after if x]
                if len(a) < WINDOW or len(b) < WINDOW:
                    continue
                out.append(
                    {
                        "turn": turn,
                        "family": key,
                        "made_before": sum(x[0] for x in a),
                        "wanted_before": sum(x[1] for x in a),
                        "made_after": sum(x[0] for x in b),
                        "wanted_after": sum(x[1] for x in b),
                    }
                )
        return out


def _turn(ym: tuple[int, int], start: tuple[int, int]) -> int:
    return (ym[0] - start[0]) * 12 + ym[1] - start[1]

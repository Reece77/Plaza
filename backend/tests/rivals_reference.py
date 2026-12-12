"""PL-M7b sub-task 25: the conflict calibration readings (decisions made, seeds 1-10).

Two reference players (brief question 18):

- *passive*: in January of year 1 it forms a crew of `PASSIVE_CREW` starting members for each
  unaligned plaza next to its home and claims it; then it takes no action at all (no recruiting,
  any war left at pressure, no truce).
- *warlord*: PL-M5b's aggressive player (`tests.agency_reference.AggressiveGame`). From January
  of year 2, once a rival holds a plaza next to one it holds, it forms a crew of `WAR_CREW`
  members from those directly under the leader, sends it there (a war opens) and sets the war
  all-out; from then on it proposes a truce each month its months of cash at the war's cost
  fall under `CASH_MONTHS` or organisation heat reaches severe (its own cost rule).

Targets: the passive player loses at least one plaza to a rival by December of year 6 on at
least 6 of 10 seeds; the warlord's all-out war ends within 24 months, by its own cost rule (a
truce it proposed under the rule, or its own exhaustion), on at least 6 of 10.

Run `uv run python -m tests.rivals_reference [years] [seeds] > file` (CLAUDE.md rule 7: write
long runs to a file).
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field

from simcore.kernel.errors import SimError
from simcore.org.models import OrgState
from simcore.state import CoreState

from plaza.loader import game_data
from plaza.sim.books import cash
from plaza.sim.conflict_actions import ProposeTruce, SetWarIntensity
from plaza.sim.conflict_state import EXHAUSTION, TRUCE, Conflict, War
from plaza.sim.conflict_views import player_cost
from plaza.sim.data_models import GameData
from plaza.sim.heat import band_of
from plaza.sim.heat_state import Heat
from plaza.sim.members import LEADER_ID, Members
from plaza.sim.org_actions import CreateUnit, MoveMember
from plaza.sim.rivals_state import Rivals
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.territory import neighbour_ids
from plaza.sim.territory_actions import AssignUnit
from plaza.sim.territory_state import Territory
from tests.agency_reference import AggressiveGame
from tests.load import PureGame

YEARS = 10  # tunable-exempt: the readings' horizon (2006-2015)
MONTHS_PER_YEAR = 12  # tunable-exempt: the calendar
PASSIVE_CREW = 2  # tunable-exempt: starting members in each of the passive player's crews
WAR_CREW = 6  # tunable-exempt: members the warlord sends to its war (the load player's crew)
WAR_TURN = 12  # tunable-exempt: January of year 2
CASH_MONTHS = 3  # tunable-exempt: the warlord's truce line, months of cash at the war's cost
SEVERE = 3  # tunable-exempt: heat band index of "severe"
LOSS_YEAR = 6  # tunable-exempt: the passive target's year
WAR_MONTHS = 24  # tunable-exempt: the warlord target's months


def _try(game: PureGame, action: object) -> bool:
    try:
        game.state = game._act(game.state, action)  # type: ignore[arg-type]
    except SimError:
        return False
    return True


class PassiveGame(PureGame):
    def __init__(self, data: GameData, seed: int) -> None:
        super().__init__(data, seed)
        state = self.state
        terr = state.sub(Territory)
        rivals = state.sub(Rivals)
        rival_plazas = {h.plaza_id for r in rivals.active() for h in r.holdings}
        free = [
            p
            for p in sorted(neighbour_ids(data, terr.home_plaza_id))
            if terr.hold(p) is None and p not in rival_plazas
        ]
        crew = [p for p in state.sub(Members).active_ids(PLAYER_ORG_ID) if p != LEADER_ID]
        for plaza in free:
            if len(crew) < PASSIVE_CREW:
                break
            unit_id = self.state.sub(OrgState).next_unit_id
            if not _try(self, CreateUnit("crew", f"Crew {unit_id}")):
                break
            for pid in crew[:PASSIVE_CREW]:
                _try(self, MoveMember(pid, unit_id))
            crew = crew[PASSIVE_CREW:]
            _try(self, AssignUnit(unit_id, plaza))

    def month(self):  # type: ignore[no-untyped-def]
        from plaza.sim.decisions import Decisions
        from plaza.sim.turn import advance_turn

        result = advance_turn(self.state, Decisions(), self.rng, self.data, self.balances)
        self.state, self.balances = result.new_state, dict(result.balances)
        self.log.extend(result.log_items)
        return result


class WarlordGame(AggressiveGame):
    war_id: int | None = None
    proposals: int = 0
    rule_fired_turn: int | None = None

    def month(self):  # type: ignore[no-untyped-def]
        if self.war_id is None and self.state.turn >= WAR_TURN:
            self._open_war()
        war = self._war()
        if war is not None and war.active and war.months > 0 and self._rule(war):
            if self.rule_fired_turn is None:
                self.rule_fired_turn = self.state.turn
            self.proposals += 1
            _try(self, ProposeTruce(war.id))
        return super().month()

    def _war(self) -> War | None:
        return None if self.war_id is None else self.state.sub(Conflict).war(self.war_id)

    def _target(self) -> int | None:
        terr = self.state.sub(Territory)
        rivals = self.state.sub(Rivals)
        near = sorted({n for p in terr.held_ids() for n in neighbour_ids(self.data, p)})
        return next((p for p in near if rivals.holder_of(p) is not None), None)

    def _open_war(self) -> None:
        ready = self.form_crew()
        if ready is None:
            return
        unit_id, target = ready
        before = {w.id for w in self.state.sub(Conflict).wars}
        if not _try(self, AssignUnit(unit_id, target)):
            return
        new = [w for w in self.state.sub(Conflict).wars if w.id not in before]
        if new:
            self.war_id = new[0].id
            _try(self, SetWarIntensity(new[0].id, "all_out"))

    def form_crew(self) -> tuple[int, int] | None:
        """The war crew of `WAR_CREW` root members, formed but not yet sent, and its target:
        (unit id, plaza id); None while no rival holds a plaza next to one it holds."""
        target = self._target()
        if target is None:
            return None
        org = self.state.sub(OrgState)
        in_unit = {m.person_id for m in org.members}
        root = [
            p
            for p in self.state.sub(Members).active_ids(PLAYER_ORG_ID)
            if p != LEADER_ID and p not in in_unit
        ]
        if len(root) < WAR_CREW:
            return None
        unit_id = org.next_unit_id
        if not _try(self, CreateUnit("crew", "War crew")):
            return None
        for pid in sorted(root, reverse=True)[:WAR_CREW]:
            _try(self, MoveMember(pid, unit_id))
        return unit_id, target

    def _rule(self, war: War) -> bool:
        dirty, _clean = cash(self.balances, PLAYER_ORG_ID)
        cost = player_cost(self.state, self.data, war)
        short = cost > 0 and dirty < CASH_MONTHS * cost
        heat = band_of(self.data.balance.heat, self.state.sub(Heat).org_bp) >= SEVERE
        return short or heat


@dataclass
class PassiveReading:
    first_loss: tuple[int, str] | None = None  # (year, the rival that took it)
    wars: list[str] = field(default_factory=list)  # "intensity/end" of each player war
    months_at_war: int = 0
    members_lost: int = 0


@dataclass
class WarlordReading:
    opened: int | None = None  # turn
    months: int | None = None
    end: str = ""
    by_rule: bool = False
    rule_turn: int | None = None
    proposals: int = 0
    cost_cents: int = 0
    heat_bp: int = 0
    members_lost: int = 0
    plazas_taken: int = 0


def _rival_name(state: CoreState, org_id: int) -> str:
    r = state.sub(Rivals).rival(org_id)
    return "?" if r is None else r.name


def passive(data: GameData, seed: int, years: int = YEARS) -> PassiveReading:
    game = PassiveGame(data, seed)
    out = PassiveReading()
    held = set(game.state.sub(Territory).held_ids())
    for _ in range(years * MONTHS_PER_YEAR):
        if game.state.meta.status != "active":
            break
        game.month()
        now = set(game.state.sub(Territory).held_ids())
        lost = held - now
        if lost and out.first_loss is None:
            for w in game.state.sub(Conflict).wars:
                taker = next((o for p, o in w.taken if p in lost), None)
                if taker is not None and taker != PLAYER_ORG_ID:
                    year = game.state.turn // MONTHS_PER_YEAR + 1
                    out.first_loss = (year, _rival_name(game.state, taker))
                    break
        held = now
    for w in game.state.sub(Conflict).wars:
        side = w.side_of(PLAYER_ORG_ID)
        if side is None:
            continue
        out.wars.append(f"{w.attacker_intensity}-{w.defender_intensity}/{w.end_reason or 'on'}")
        out.months_at_war += w.months
        out.members_lost += w.totals(side).members_lost
    return out


def warlord(data: GameData, seed: int, years: int = YEARS) -> WarlordReading:
    game = WarlordGame(data, seed)
    out = WarlordReading()
    for _ in range(years * MONTHS_PER_YEAR):
        if game.state.meta.status != "active":
            break
        game.month()
        war = game._war()
        if war is not None and not war.active:
            break
    war = game._war()
    if war is None:
        return out
    side = war.side_of(PLAYER_ORG_ID)
    assert side is not None
    t = war.totals(side)
    out.opened, out.months, out.end = war.opened_turn, war.months, war.end_reason
    out.rule_turn, out.proposals = game.rule_fired_turn, game.proposals
    out.by_rule = (war.end_reason == TRUCE and game.proposals > 0) or war.end_reason == EXHAUSTION
    out.cost_cents, out.heat_bp, out.members_lost = t.cost_cents, t.heat_bp, t.members_lost
    out.plazas_taken = sum(1 for _p, o in war.taken if o == PLAYER_ORG_ID)
    return out


def main() -> None:
    years = int(sys.argv[1]) if len(sys.argv) > 1 else YEARS
    seeds = range(1, int(sys.argv[2]) + 1) if len(sys.argv) > 2 else range(1, 11)
    if len(sys.argv) > 3:
        seeds = range(int(sys.argv[2]), int(sys.argv[3]) + 1)
    data = game_data()
    print("passive: seed, first plaza lost (year, to), wars, months at war, members lost")
    hits = 0
    for seed in seeds:
        r = passive(data, seed, years)
        hit = r.first_loss is not None and r.first_loss[0] <= LOSS_YEAR
        hits += hit
        print(seed, r.first_loss, r.wars, r.months_at_war, r.members_lost, flush=True)
    print(f"passive target: {hits}/{len(seeds)} lose a plaza by December of year {LOSS_YEAR}")
    print("warlord: seed, opened, months, end, by rule, rule turn, proposals, cost, heat, lost")
    hits = 0
    for seed in seeds:
        w = warlord(data, seed, years)
        hit = w.months is not None and w.months <= WAR_MONTHS and w.end != "" and w.by_rule
        hits += hit
        print(
            seed, w.opened, w.months, w.end or "on", w.by_rule, w.rule_turn, w.proposals,
            w.cost_cents // 100, w.heat_bp, w.members_lost, w.plazas_taken, flush=True,
        )  # fmt: skip
    print(f"warlord target: {hits}/{len(seeds)} end the all-out war by its rule in {WAR_MONTHS}")


if __name__ == "__main__":
    main()

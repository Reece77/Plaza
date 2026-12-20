"""What an answered event does (PL-M8 sub-task 4; sim-core `EffectHandlers`; TST ADR-0005).

The resolver clamps each effect to its cap (`events.caps`, by severity) and hands it here with
its target parsed; every change goes through one checked door:

- `morale` (person, other, pair, unit, organisation): a one-off morale nudge (sim-core's
  `add_nudge`) for each member concerned, applied by the next people phase;
- `heat` (person, other, organisation): `add_heat` on the person's record, source `events`;
  the organisation's lands on the player's own record (Decisions made);
- `press`: `add_heat` on the press record, source `events`;
- `plaza_control`, `plaza_loyalty` (plaza): PL-M5a's types (no change if the plaza is no
  longer held or claimed);
- `confidence` (person, organisation): a holder's council confidence, or every holder's,
  clamped to 0-100;
- `relation` (rival): the rival's relation to the organisation, clamped to -100..100;
- `colleagues` (pair, PL-M10c): the pair's relationship, clamped to -100..100; a pair named
  by one person is that person and the leader (`rising_star`'s "learn from the leader"), and a
  pair not yet formed forms at its start value first;
- `cash` (organisation): a dirty-book entry, costs to `D5970_event_costs` (never more than the
  dirty cash the month holds), gains to `D4300_event_income`;
- `member_leaves` (person): PL-M5b's expel, so an informant may be revealed on the way out
  (its own stream, `informant`, keyed by the member). Never the player.
- PL-M8b's war effects (organisation; the war is the event's `area`, `war:<id>`), each one of
  PL-M7b's own actions: `accept_truce` and `decline_truce` (`answer_truce`), `escalate_war`
  (`set_war_intensity` one step up) and `calm_war` (`set_war_intensity` to pressure, then
  `set_war_spending` to 0). If the war has ended or the offer has lapsed, nothing changes.

Every value is in its effect's units (`plaza.sim.events_data`); heat, press, control and
loyalty in basis points, money in cents.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Final

from simcore.events.effects import Applied, EffectHandlers
from simcore.events.models import Effect as EventEffect
from simcore.events.models import GameEvent
from simcore.interfaces import EffectRegistry
from simcore.kernel.errors import InvalidEffectError
from simcore.kernel.ledger import LedgerEntry
from simcore.kernel.log import LogItem
from simcore.kernel.rng import RngFactory
from simcore.org.actions import add_nudge
from simcore.org.models import OrgState
from simcore.state import CoreState

from plaza.sim.books import DIRTY, DIRTY_CASH
from plaza.sim.colleagues import nudge_pair
from plaza.sim.conflict_actions import (
    AnswerTruce,
    ConflictAction,
    Handler,
    SetWarIntensity,
    SetWarSpending,
    answer_truce,
    set_war_intensity,
    set_war_spending,
)
from plaza.sim.conflict_state import Conflict
from plaza.sim.council import clamp_confidence
from plaza.sim.council_state import Council
from plaza.sim.data_models import GameData
from plaza.sim.effects import PLAZA_CONTROL, PLAZA_LOYALTY, heat_effect, heat_effects
from plaza.sim.errors import ConflictRuleError, WarNotFoundError
from plaza.sim.events_catalog import (
    ACCEPT_TRUCE,
    CALM_WAR,
    CASH,
    COLLEAGUES,
    CONFIDENCE,
    CONTROL,
    DECLINE_TRUCE,
    ESCALATE_WAR,
    HEAT,
    LOYALTY,
    MEMBER_LEAVES,
    MORALE,
    ORGANISATION,
    PRESS,
    RELATION,
)
from plaza.sim.fronts import entry
from plaza.sim.heat_state import EVENTS_SOURCE, PRESS_ID, Heat
from plaza.sim.rivals_data import INTENSITIES
from plaza.sim.rivals_state import Rivals
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.structure import org_view, player_person, staff

EVENT_COSTS: Final = "D5970_event_costs"
EVENT_INCOME: Final = "D4300_event_income"
RELATION_MIN: Final = -100  # tunable-exempt: the relation scale
RELATION_MAX: Final = 100  # tunable-exempt: the relation scale

type Out = Applied[CoreState, LedgerEntry, LogItem]


def _people(state: CoreState, kind: str, ids: tuple[int, ...]) -> tuple[int, ...]:
    """The members a person, pair, unit or organisation target names (active ones only)."""
    active = staff(state)
    if kind in ("person", "pair"):
        return tuple(p for p in ids if p in active)
    if kind == "unit" and ids:
        view = org_view(state)
        return tuple(p for p in active if ids[0] in view.unit_chain(view.unit_of.get(p)))
    if kind == ORGANISATION:
        return active
    return ()


@dataclass
class EventEffects:
    """The month's handlers: the data, the generator factory (for an expel), and the dirty
    cash still available to spend this month (lowered by each cost)."""

    data: GameData
    rng: RngFactory
    dirty_cash: int
    registry: EffectRegistry = field(init=False)

    def __post_init__(self) -> None:
        self.registry = heat_effects(self.data.balance.heat)

    def handlers(self) -> EffectHandlers[CoreState, LedgerEntry, LogItem]:
        h: EffectHandlers[CoreState, LedgerEntry, LogItem] = EffectHandlers()
        h.register(MORALE, self.morale)
        h.register(HEAT, self.heat)
        h.register(PRESS, self.press)
        h.register(CONTROL, self.plaza_value)
        h.register(LOYALTY, self.plaza_value)
        h.register(CONFIDENCE, self.confidence)
        h.register(RELATION, self.relation)
        h.register(COLLEAGUES, self.colleagues)  # PL-M10c
        h.register(CASH, self.cash)
        h.register(MEMBER_LEAVES, self.member_leaves)
        for name in (ACCEPT_TRUCE, DECLINE_TRUCE, ESCALATE_WAR, CALM_WAR):
            h.register(name, self.war)
        return h

    # --- the handlers -------------------------------------------------------------------------

    def morale(
        self, s: CoreState, e: GameEvent, f: EventEffect, kind: str, ids: tuple[int, ...], v: float
    ) -> Out:
        org = s.sub(OrgState)
        for pid in _people(s, kind, ids):
            org = add_nudge(org, pid, s.turn, v, f"event:{e.template_id}")
        return Applied(s.with_sub(org))

    def _heat(self, s: CoreState, level: str, target: int, points: int) -> CoreState:
        if points == 0 or s.sub(Heat).record(level, target) is None:
            return s
        return self.registry.apply(s, (heat_effect(level, target, EVENTS_SOURCE, points),))

    def heat(
        self, s: CoreState, e: GameEvent, f: EventEffect, kind: str, ids: tuple[int, ...], v: float
    ) -> Out:
        if kind == ORGANISATION:
            return Applied(self._heat(s, "person", player_person(s), round(v)))
        for pid in _people(s, kind, ids):
            s = self._heat(s, "person", pid, round(v))
        return Applied(s)

    def press(
        self, s: CoreState, e: GameEvent, f: EventEffect, kind: str, ids: tuple[int, ...], v: float
    ) -> Out:
        return Applied(self._heat(s, "press", PRESS_ID, round(v)))

    def plaza_value(
        self, s: CoreState, e: GameEvent, f: EventEffect, kind: str, ids: tuple[int, ...], v: float
    ) -> Out:
        from simcore.interfaces import Effect

        name = PLAZA_CONTROL if f.type == CONTROL else PLAZA_LOYALTY
        if not ids or round(v) == 0:
            return Applied(s)
        try:
            return Applied(self.registry.apply(s, (Effect.of(name, ids[0], delta_bp=round(v)),)))
        except InvalidEffectError:  # the plaza has been lost since the event was queued
            return Applied(s)

    def confidence(
        self, s: CoreState, e: GameEvent, f: EventEffect, kind: str, ids: tuple[int, ...], v: float
    ) -> Out:
        council = s.sub(Council)
        who = set(ids) if kind == "person" else {h.person_id for h in council.holders}
        for holder in council.holders:
            if holder.person_id in who:
                council = council.put_holder(
                    replace(holder, confidence=clamp_confidence(holder.confidence + v))
                )
        return Applied(s.with_sub(council))

    def colleagues(
        self, s: CoreState, e: GameEvent, f: EventEffect, kind: str, ids: tuple[int, ...], v: float
    ) -> Out:
        """PL-M10c: a working pair's relationship."""
        active = set(staff(s))
        people = [p for p in ids if p in active]
        if len(people) == 1:
            people.append(player_person(s))
        if len(people) != 2 or v == 0:
            return Applied(s)
        return Applied(nudge_pair(s, self.data, people[0], people[1], v))

    def relation(
        self, s: CoreState, e: GameEvent, f: EventEffect, kind: str, ids: tuple[int, ...], v: float
    ) -> Out:
        rivals = s.sub(Rivals)
        rival = rivals.rival(ids[0]) if ids else None
        if rival is None or not rival.active:
            return Applied(s)
        value = min(RELATION_MAX, max(RELATION_MIN, rival.relation(PLAYER_ORG_ID) + round(v)))
        rest = [(o, r) for o, r in rival.relations if o != PLAYER_ORG_ID]
        relations = tuple(sorted((*rest, (PLAYER_ORG_ID, value))))
        return Applied(s.with_sub(rivals.put(replace(rival, relations=relations))))

    def cash(
        self, s: CoreState, e: GameEvent, f: EventEffect, kind: str, ids: tuple[int, ...], v: float
    ) -> Out:
        cents = round(v)
        memo = f"event {e.id}: {e.template_id}"
        if cents < 0:
            cost = min(-cents, max(0, self.dirty_cash))
            if cost == 0:
                return Applied(s)
            self.dirty_cash -= cost
            return Applied(s, (entry(s.turn, memo, EVENT_COSTS, DIRTY_CASH, cost, DIRTY),))
        if cents == 0:
            return Applied(s)
        self.dirty_cash += cents
        return Applied(s, (entry(s.turn, memo, DIRTY_CASH, EVENT_INCOME, cents, DIRTY),))

    def member_leaves(
        self, s: CoreState, e: GameEvent, f: EventEffect, kind: str, ids: tuple[int, ...], v: float
    ) -> Out:
        from plaza.sim.enforcement_actions import Expel, expel

        if not ids or ids[0] == player_person(s) or ids[0] not in staff(s):
            return Applied(s)
        state, entries, logs = expel(s, Expel(ids[0]), self.data, self.rng, self.dirty_cash)
        return Applied(state, tuple(entries), tuple(logs))

    def war(
        self, s: CoreState, e: GameEvent, f: EventEffect, kind: str, ids: tuple[int, ...], v: float
    ) -> Out:
        """PL-M8b: one of PL-M7b's war actions on the event's war (no draw: seq 0 is unused)."""
        area = e.area or ""
        raw = area.partition(":")[2]
        if not area.startswith("war:") or not raw.isdigit():
            return Applied(s)
        war = s.sub(Conflict).war(int(raw))
        side = None if war is None else war.side_of(PLAYER_ORG_ID)
        if war is None or side is None or not war.active:
            return Applied(s)
        steps: list[tuple[ConflictAction, Handler]] = []
        if f.type in (ACCEPT_TRUCE, DECLINE_TRUCE):
            steps.append((AnswerTruce(war.id, f.type == ACCEPT_TRUCE), answer_truce))
        elif f.type == ESCALATE_WAR:
            level = INTENSITIES.index(war.intensity(side))
            if level + 1 < len(INTENSITIES):
                steps.append((SetWarIntensity(war.id, INTENSITIES[level + 1]), set_war_intensity))
        else:  # calm_war
            if war.intensity(side) != INTENSITIES[0]:
                steps.append((SetWarIntensity(war.id, INTENSITIES[0]), set_war_intensity))
            if war.spending(side):
                steps.append((SetWarSpending(war.id, 0), set_war_spending))
        logs: list[LogItem] = []
        for action, handler in steps:
            try:
                s, items = handler(s, action, self.data, self.rng, 0)
            except (ConflictRuleError, WarNotFoundError):  # the offer lapsed or the war ended
                break
            logs += items
        return Applied(s, (), tuple(logs))

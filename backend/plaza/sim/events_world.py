"""Plaza's answers to the event director (PL-M8 sub-task 3; sim-core's `DirectorWorld`).

Each month the director asks what holds: Plaza's triggers read **shown values only** (Reece's
decision on question 5): morale as its band, ratings as shown, the head of security's suspicion
range, the player's own plazas' control and loyalty, attention warnings, rivals' size bands,
the holders' confidence, and the month's report items (`TurnContext.log_items`) and World news.
A hit names who and what an event is about, never why. The informant storyline's ending is the
one exception: it reads whether a member was truly an informant (`plaza.sim.events_story`).

Things that are not targets (a site, a route, a front, a case, a supplier) travel in the
subject's `area` as `kind:id`, and `item` renders their name. Names seen in this month's report
(a raided site that has closed, say) are kept in `labels`, so they render after the thing has
gone. No draw: `draws` is empty, so the director's stream holds the count, one uniform per pick
and one tone draw per event (sim-core's order).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from typing import Final

import numpy as np
from simcore.events.director import Subject, TriggerHit
from simcore.kernel.log import LogItem
from simcore.state import CoreState

from plaza.sim.agency import target_name
from plaza.sim.agency_state import WATCHED, AgencyState, Enforcement
from plaza.sim.cases import ACTION
from plaza.sim.council import name_of, plaza_name
from plaza.sim.council_state import Council
from plaza.sim.data_models import GameData
from plaza.sim.events_catalog import ORGANISATION, PLAZA, RIVAL
from plaza.sim.events_state import EventNotes
from plaza.sim.member_views import morale_band, summary_view
from plaza.sim.members import Members
from plaza.sim.recruitment import Recruitment
from plaza.sim.rivals_holdings import strength_band
from plaza.sim.rivals_state import Rivals
from plaza.sim.state import PLAYER_ORG_ID, Organisation
from plaza.sim.structure import org_view, player_person
from plaza.sim.supply_state import Supply
from plaza.sim.territory_state import Territory

MORALE_BANDS: Final = ("very low", "low", "steady", "high")  # member_views.morale_band, in order
SHIPMENT_LOST: Final = frozenset({"seized", "stolen", "partly_seized"})
MONTHS_PER_YEAR: Final = 12  # tunable-exempt: calendar


def money_text(cents: int) -> str:
    """A sum as the player reads it: whole dollars with separators."""
    sign = "-" if cents < 0 else ""
    return f"{sign}${abs(cents) // 100:,}"


def _param(item: LogItem, key: str) -> int | str | None:
    for k, v in item.params:
        if k == key:
            return v if isinstance(v, int | str) else str(v)
    return None


def _labels_of(logs: tuple[LogItem, ...]) -> dict[str, str]:
    """Names this month's report gave things that may not outlive the month."""
    out: dict[str, str] = {}
    for item in logs:
        if item.link_id is None or item.link_kind is None:
            continue
        name = _param(item, "site") or _param(item, "supplier") or _param(item, "route")
        name = name or _param(item, "subject")
        if isinstance(name, str) and name:
            out[f"{item.link_kind}:{item.link_id}"] = name
    return out


@dataclass
class PlazaWorld:
    """The director's view of one month, bound to the month-end state, the month's report
    items and the state the month began from (for "this month" comparisons)."""

    state: CoreState
    data: GameData
    logs: tuple[LogItem, ...] = ()
    start: CoreState | None = None
    labels: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.labels = {**_labels_of(self.logs), **self.labels}
        self._view = org_view(self.state)

    # --- helpers ------------------------------------------------------------------------------

    @property
    def turn(self) -> int:
        return self.state.turn

    def _logs(self, *kinds: str) -> list[LogItem]:
        return [i for i in self.logs if i.kind in kinds and i.entity_id in (PLAYER_ORG_ID, None)]

    def _terms(self, trigger: str) -> tuple[float | None, ...]:
        t = self.data.balance.events.trigger[trigger]
        return (t.at_least, t.at_most, t.span, t.strength)

    def _fixed(self, trigger: str) -> float:
        return self.data.balance.events.fixed(trigger)

    def active_ids(self) -> tuple[int, ...]:
        return self.state.sub(Members).active_ids(PLAYER_ORG_ID)

    def plaza_of(self, person_id: int) -> int | None:
        """The plaza a member holds for the council, else the plaza their unit works."""
        council = self.state.sub(Council)
        held = next((h.plaza_id for h in council.holders if h.person_id == person_id), None)
        if held is not None:
            return held
        territory = self.state.sub(Territory)
        assigned = dict(territory.assignments)
        for unit_id in self._view.unit_chain(self._view.unit_of.get(person_id)):
            if unit_id in assigned:
                return assigned[unit_id]
        return None

    def item_name(self, area: str) -> str:
        if area in self.labels:
            return self.labels[area]
        kind, _, raw = area.partition(":")
        if not raw.lstrip("-").isdigit():
            return area
        ident = int(raw)
        if kind == "case":
            pc = self.state.sub(Enforcement).case(ident)
            return "" if pc is None else target_name(self.state, self.data, pc.kind, pc.target_id)
        if kind == "supplier":
            supplier = self.state.sub(Supply).supplier(ident)
            return "" if supplier is None else supplier.name
        return target_name(self.state, self.data, kind, ident)

    # --- DirectorWorld ------------------------------------------------------------------------

    @property
    def head_id(self) -> int | None:
        return player_person(self.state)

    def trigger_hits(self) -> list[TriggerHit]:
        hits: list[TriggerHit] = []
        hits += self._desertion()
        hits += self._rising_star()
        hits += self._suspected()
        hits += [
            TriggerHit("plaza_contest", self._fixed("plaza_contest"), project_id=i.link_id)
            for i in self._logs("plaza_contested")
        ]
        hits += self._loyal()
        hits += [
            TriggerHit(
                "supply_shortage", self._fixed("supply_shortage"), area=f"supplier:{i.link_id}"
            )
            for i in self._logs("supplier_short")
        ]
        for i in self._logs("shipment_result"):
            outcome = _param(i, "outcome")
            trigger = (
                "named_result"
                if outcome == "arrived"
                else "named_loss"
                if outcome in SHIPMENT_LOST
                else None
            )
            if trigger is not None:
                hits.append(TriggerHit(trigger, self._fixed(trigger), area=f"shipment:{i.link_id}"))
        hits += [
            TriggerHit("front_audit", self._fixed("front_audit"), area=f"front:{i.link_id}")
            for i in self._logs("front_audited")
        ]
        for i in self._logs("cash_stolen"):
            amount = _param(i, "amount")
            hits.append(
                TriggerHit(
                    "cash_theft",
                    self._fixed("cash_theft"),
                    amount_cents=amount if isinstance(amount, int) else None,
                )
            )
        hits += self._warnings()
        enf = self.state.sub(Enforcement)
        seen: set[int] = set()
        for i in self._logs("case_discovered", "case_stage"):
            pc = None if i.link_id is None else enf.case(i.link_id)
            if pc is not None and pc.open and pc.case.stage_index < ACTION and pc.id not in seen:
                seen.add(pc.id)
                hits.append(
                    TriggerHit("case_stage", self._fixed("case_stage"), area=f"case:{i.link_id}")
                )
        hits += self._challenger()
        hits += self._rival_news()
        if not hits:
            hits.append(TriggerHit("quiet_month", self._fixed("quiet_month")))
        return hits

    def crisis_hits(self) -> list[TriggerHit]:
        """The fixed order: a capture, then a split, then a removal vote (question 2)."""
        out: list[TriggerHit] = []
        if self._logs("leader_custody"):
            out.append(
                TriggerHit("leader_captured", 1.0, (player_person(self.state),), critical_ok=True)
            )
        council = self.state.sub(Council)
        for i in self._logs("crew_split"):
            ch = next(
                (
                    c
                    for c in sorted(council.challenges, key=lambda c: -c.id)
                    if c.plaza_id == i.link_id
                ),
                None,
            )
            if ch is not None:
                out.append(
                    TriggerHit(
                        "crew_split",
                        1.0,
                        (ch.challenger_id,),
                        project_id=ch.plaza_id,
                        critical_ok=True,
                    )
                )
        for i in self._logs("challenger_rises"):
            if i.link_id is None:
                continue
            plaza = next(
                (
                    c.plaza_id
                    for c in council.challenges
                    if c.challenger_id == i.link_id and c.status == "open"
                ),
                self.plaza_of(i.link_id),
            )
            out.append(
                TriggerHit("removal_vote", 1.0, (i.link_id,), project_id=plaza, critical_ok=True)
            )
        return out

    def draws(self, gen: np.random.Generator) -> list[TriggerHit]:
        return []

    def fill(self, needs: frozenset[str], subject: Subject) -> Subject | None:
        filled = subject
        if PLAZA in needs and filled.project_id is None:
            plaza = self.plaza_of(filled.person_ids[0]) if filled.person_ids else None
            if plaza is None:
                return None
            filled = replace(filled, project_id=plaza)
        if RIVAL in needs and filled.party_id is None:
            return None
        if "item" in needs and not filled.area:
            return None
        return filled

    def unit_of(self, person_id: int) -> int | None:
        return self._view.unit_of.get(person_id)

    def names(self, subject: Subject) -> dict[str, str]:
        org = self.state.sub(Organisation).name or "the organisation"
        names = {ORGANISATION: org}
        if subject.person_ids:
            names["person"] = name_of(self.state, subject.person_ids[0])
        if len(subject.person_ids) > 1:
            names["other"] = name_of(self.state, subject.person_ids[1])
        if subject.unit_id is not None and subject.unit_id in self._view.units:
            names["unit"] = self._view.units[subject.unit_id].name
        if subject.project_id is not None:
            names[PLAZA] = plaza_name(self.data, subject.project_id)
        if subject.party_id is not None:
            rival = self.state.sub(Rivals).rival(subject.party_id)
            names[RIVAL] = f"rival {subject.party_id}" if rival is None else rival.name
        if subject.area:
            names["item"] = self.item_name(subject.area)
        if subject.amount_cents is not None:
            names["amount"] = money_text(subject.amount_cents)
        if subject.months is not None:
            names["months"] = str(subject.months)
        return names

    # --- the triggers -------------------------------------------------------------------------

    def _roster(self) -> list[tuple[int, int, float, str | None, int]]:
        """(id, age, shown rating, morale band, months served) for every member but the player."""
        members = self.state.sub(Members)
        recruitment = self.state.sub(Recruitment)
        head = self.head_id
        out = []
        for pid in self.active_ids():
            if pid == head:
                continue
            v = summary_view(members, PLAYER_ORG_ID, pid, self.turn, self.data, recruitment)
            out.append((pid, v.age, v.rating, v.morale_band, self.turn - v.start_turn))
        return out

    def _desertion(self) -> list[TriggerHit]:
        t = self.data.balance.events.trigger["desertion_talk"]
        at_most, span = t.at_most or 0.0, t.span or 1.0
        hits = []
        for pid, _age, _rating, band, _served in self._roster():
            if band is None:
                continue
            idx = MORALE_BANDS.index(band)
            if idx <= at_most:
                strength = min(1.0, max(0.0, (at_most + 1 - idx) / span))
                hits.append(TriggerHit("desertion_talk", strength, (pid,)))
        return hits

    def _rising_star(self) -> list[TriggerHit]:
        t = self.data.balance.events.trigger["rising_star"]
        roster = self._roster()
        if not roster:
            return []
        ratings = sorted((r for _p, _a, r, _b, _s in roster), reverse=True)
        top = max(1, math.ceil(len(ratings) * (t.top_fraction or 0.0)))
        line = ratings[top - 1]
        return [
            TriggerHit("rising_star", t.strength or 0.0, (pid,))
            for pid, age, rating, _b, served in roster
            if rating >= line and age < (t.age or 0) and served >= (t.tenure_months or 0)
        ]

    def _suspected(self) -> list[TriggerHit]:
        t = self.data.balance.events.trigger["suspected_informant"]
        enf = self.state.sub(Enforcement)
        active = set(self.active_ids())
        gone = set(enf.revealed) | set(enf.cut_out)
        head = self.head_id
        return [
            TriggerHit("suspected_informant", t.strength or 0.0, (s.person_id,))
            for s in enf.suspicions
            if s.turn == self.turn
            and s.low >= (t.at_least or 0)
            and s.person_id in active
            and s.person_id not in gone
            and s.person_id != head
        ]

    def _loyal(self) -> list[TriggerHit]:
        t = self.data.balance.events.trigger["loyal_plaza"]
        return [
            TriggerHit("loyal_plaza", t.strength or 0.0, project_id=h.plaza_id)
            for h in self.state.sub(Territory).holds
            if h.held and not h.contested and h.loyalty_bp >= (t.at_least or 0)
        ]

    def _warnings(self) -> list[TriggerHit]:
        """Attention warnings that rose this month (the December target table)."""
        if self.start is None:
            return []
        before = {(r.kind, r.target_id): r.attention for r in self.start.sub(AgencyState).targets}
        return [
            TriggerHit("heat_warning", self._fixed("heat_warning"), area=f"{r.kind}:{r.target_id}")
            for r in self.state.sub(AgencyState).targets
            if r.attention >= WATCHED
            and r.kind != RIVAL
            and r.attention > before.get((r.kind, r.target_id), 0)
        ]

    def _challenger(self) -> list[TriggerHit]:
        council = self.state.sub(Council)
        if council.months_low < 1 or council.standing != "leader":
            return []
        if any(c.status == "open" for c in council.challenges):
            return []
        head = self.head_id
        seated = [h for h in council.holders if h.seated and h.person_id != head]
        if not seated:
            return []
        doubter = min(seated, key=lambda h: (h.confidence, h.person_id))
        return [
            TriggerHit(
                "challenger",
                self._fixed("challenger"),
                (doubter.person_id,),
                project_id=doubter.plaza_id,
            )
        ]

    def _rival_news(self) -> list[TriggerHit]:
        rivals = self.state.sub(Rivals)
        notes = self.state.sub(EventNotes)
        bal = self.data.balance.rivals
        hits: list[TriggerHit] = []
        for action, trigger in (("poach", "poaching_offer"), ("inform", "rival_tip_off")):
            seen: set[int] = set()
            for move in rivals.news:
                if move.turn == self.turn and move.action == action and move.rival_id not in seen:
                    seen.add(move.rival_id)
                    hits.append(TriggerHit(trigger, self._fixed(trigger), party_id=move.rival_id))
        for rival in rivals.rivals:
            if not rival.active:
                continue
            last = notes.band_of(rival.id)
            if last is not None and strength_band(bal, rival) > last:
                hits.append(TriggerHit("rival_rise", self._fixed("rival_rise"), party_id=rival.id))
        return hits


def rival_bands(state: CoreState, data: GameData) -> tuple[tuple[int, int], ...]:
    """Each active rival's shown size band, for next month's rise check."""
    return tuple(
        (r.id, strength_band(data.balance.rivals, r)) for r in state.sub(Rivals).rivals if r.active
    )


def morale_band_of(state: CoreState, data: GameData, person_id: int) -> str | None:
    """A member's shown morale band (for tests and the context builder)."""
    recruitment = state.sub(Recruitment)
    ps = next((p for p in recruitment.person_states if p.person_id == person_id), None)
    return morale_band(None if ps is None else ps.morale, data)


__all__: Final = ["PlazaWorld", "money_text", "rival_bands"]

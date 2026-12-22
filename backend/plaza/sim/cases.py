"""Cases (PL-M5b sub-tasks 5, 7 and 10; ADR PL-0006 section 3; spec 13.3) on sim-core's
`simcore.cases`.

A case targets the organisation, a member, a site, an open route or a front, and runs five
stages: surveillance, investigation, action, indictment and trial (or a plea). Its true odds
are hidden (sim-core's `Case.true_odds_bp`), recomputed each month from the kind's base, the
target's heat, the agency's matching capability, informants' intel on the target and the
head of security's counter-intelligence, plus the player's responses; the shown range moves
with them and always contains them.

Each month every open case draws on row 26 `case`, key `(case_id,)`, in a fixed order: the
discovery uniform; then, at a stage's end, the progress uniform (surveillance, investigation,
indictment) or the action's two uniforms (equipment, the leader); then sim-core's own draws
(the next stage's length, or the trial's outcome). A case at surveillance or investigation is
hidden until discovered; from the action on it is always visible. Nothing about a hidden case
reaches the log.

Outcomes are effects (`plaza.sim.enforcement_effects`): raids, arrests, interdiction, asset
seizure, custody, press and heat. Log lines are outcomes, never scenes (PL-0008 section 4).
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Final

import numpy as np
from simcore.cases import Case, CaseKind, OutcomeDef, ResponseDef, StageDef, advance, open_case
from simcore.interfaces import Effect
from simcore.kernel.ledger import LedgerBalances, LedgerEntry
from simcore.kernel.log import LogItem
from simcore.kernel.rng import RngFactory
from simcore.state import CoreState

from plaza.sim.abroad import agency_for
from plaza.sim.agency import own_heat_bp, target_name
from plaza.sim.agency_data import BP, STAGES
from plaza.sim.agency_state import (
    EXTRADITION_ERAS,
    AgencyState,
    Enforcement,
    PlazaCase,
    TargetRow,
)
from plaza.sim.books_state import Books
from plaza.sim.data_models import GameData
from plaza.sim.effects import PLAZA_CONTROL, PLAZA_LOYALTY, heat_effect
from plaza.sim.enforcement_effects import (
    ARREST,
    CUSTODY,
    INTERDICT_ROUTE,
    RAID_SITE,
    SEIZE_ASSETS,
    apply_outcome,
    enforcement_effects,
)
from plaza.sim.heat_state import ENFORCEMENT_SOURCE, PRESS_ID, Heat
from plaza.sim.influence_relief import case_reach_bp, discovery_bp, raid_cuts  # PL-M16
from plaza.sim.inventory import money_text
from plaza.sim.logistics_state import Logistics
from plaza.sim.members import Members
from plaza.sim.research.modifiers import player_factor_bp, scale
from plaza.sim.rivals_state import Rivals
from plaza.sim.state import PLAYER_ORG_ID
from plaza.sim.supply import log_item
from plaza.sim.supply_state import Supply
from plaza.sim.territory_state import Territory

CONVICTED: Final = "convicted"
ACQUITTED: Final = "acquitted"
PLEA: Final = "plea"
DROPPED: Final = "dropped"
COUNSEL: Final = "retain_counsel"
PLEAD: Final = "plead"
ACTION: Final = STAGES.index("action")
PROGRESS_STAGES: Final = ("surveillance", "investigation", "indictment")
CAPABILITY_OF: Final[dict[str, tuple[str, ...]]] = {
    "organisation": ("surveillance",),
    "person": ("surveillance",),
    "site": ("surveillance", "interdiction"),
    "route": ("interdiction",),
    "front": ("financial_intelligence",),
    "rival": ("surveillance",),  # PL-M7a
}


# --- the kinds ------------------------------------------------------------------------------


def case_kind(data: GameData, kind: str, era: str = "") -> CaseKind:
    """A target kind's `CaseKind`: five stages from the balance (the trial shorter in the
    extradition era), counsel at indictment and a plea at trial."""
    terms = data.balance.agency.cases
    custody = data.balance.agency.custody
    stages = []
    for name in STAGES:
        st = terms.stages[name]
        lo, hi = st.min_months, st.max_months
        if name == "trial" and era in EXTRADITION_ERAS:
            lo, hi = custody.extradition_trial_min, custody.extradition_trial_max
        responses: tuple[ResponseDef, ...] = ()
        if name == "indictment":
            responses = (ResponseDef(COUNSEL, odds_shift_bp=-terms.counsel_shift_bp),)
        elif name == "trial":
            responses = (ResponseDef(PLEAD, ends_with=PLEA),)
        stages.append(StageDef(name, lo, hi, responses))
    return CaseKind(
        key=kind,
        stages=tuple(stages),
        win=OutcomeDef(CONVICTED),
        lose=OutcomeDef(ACQUITTED),
        settled=(OutcomeDef(PLEA), OutcomeDef(DROPPED)),
        odds_band_bp=terms.odds_band_bp,
        warn_months=terms.warn_months,
    )


def kind_of(state: CoreState, data: GameData, kind: str, target_id: int) -> CaseKind:
    """The case kind in the era of the agency whose target it is (PL-M14b)."""
    return case_kind(data, kind, agency_for(state, data, kind, target_id).era)


def case_gen(rng: RngFactory, turn: int, case_id: int) -> np.random.Generator:
    """The one call site of row 26 `case` (PL-0009: key `(case_id,)`)."""
    return rng.stream(turn, "case", case_id)


# --- the odds -------------------------------------------------------------------------------


def target_exists(state: CoreState, kind: str, target_id: int) -> bool:
    if kind == "organisation":
        return True
    if kind == "person":
        return target_id in state.sub(Members).active_ids(PLAYER_ORG_ID)
    if kind == "site":
        return state.sub(Supply).site(target_id) is not None
    if kind == "route":
        return any(r.route_id == target_id for r in state.sub(Logistics).routes)
    if kind == "rival":  # PL-M7a
        rival = state.sub(Rivals).rival(target_id)
        return rival is not None and rival.active
    return state.sub(Books).front(target_id) is not None


def counter_effect(state: CoreState, data: GameData) -> float:
    """The head of security's effect, 0-1 (0 with the seat vacant)."""
    from plaza.sim.structure import HEAD_OF_SECURITY, seat_effect, seat_score

    if seat_score(state, data, HEAD_OF_SECURITY) is None:
        return 0.0
    return max(0.0, min(1.0, seat_effect(state, data, HEAD_OF_SECURITY)))


@dataclass(frozen=True, slots=True)
class OddsTerms:
    """A case's odds by term, in basis points (hidden; Explain shows each by band)."""

    base: int
    heat: int
    capability: int
    intel: int
    counter: int
    gone: int
    responses: int
    reach: int = 0  # PL-M16: politics or courts reach at the venue, by stage (against)
    research: int = 0  # PL-M11: the player's `case.odds` shift on the rest (signed)

    @property
    def raw(self) -> int:
        return (
            self.base + self.heat + self.capability + self.intel - self.counter - self.gone
            + self.responses
            - self.reach
            + self.research
        )  # fmt: skip


def response_shift_bp(kind: CaseKind, case: Case) -> int:
    total = 0
    for index, name in case.responses:
        st = kind.stages[index]
        total += next((r.odds_shift_bp for r in st.responses if r.name == name), 0)
    return total


def odds_terms(
    state: CoreState, data: GameData, kind: str, target_id: int, case: Case | None
) -> OddsTerms:
    terms = data.balance.agency.cases
    ag = agency_for(state, data, kind, target_id)
    caps = CAPABILITY_OF[kind]
    level = sum(ag.level(c) for c in caps) // len(caps)
    exists = target_exists(state, kind, target_id)
    t = OddsTerms(
        base=terms.base_bp[kind],
        heat=terms.heat_weight_bp * own_heat_bp(state, kind, target_id) // BP,
        capability=terms.capability_bp * max(0, level - 1),
        intel=state.sub(Enforcement).intel_on(kind, target_id),
        counter=0 if kind == "rival" else round(terms.counter_max_bp * counter_effect(state, data)),
        gone=0 if exists else terms.gone_shift_bp,
        responses=0
        if case is None
        else response_shift_bp(kind_of(state, data, kind, target_id), case),
        reach=case_reach_bp(state, data, kind, target_id, 0 if case is None else case.stage_index),
    )
    factor = BP if kind == "rival" else player_factor_bp(state, data, "case.odds")
    if factor == BP:
        return t
    raw = t.raw
    return t if raw <= 0 else replace(t, research=scale(raw, factor) - raw)


def clamp_odds(data: GameData, raw: int) -> int:
    terms = data.balance.agency.cases
    return min(terms.max_odds_bp, max(terms.min_odds_bp, raw))


def true_odds_bp(
    state: CoreState, data: GameData, kind: str, target_id: int, case: Case | None = None
) -> int:
    return clamp_odds(data, odds_terms(state, data, kind, target_id, case).raw)


def with_odds(case: Case, odds: int) -> Case:
    """The case at new true odds; the shown range moves with them and still contains them."""
    moved = odds - case.true_odds_bp
    if moved == 0:
        return case
    low = min(max(case.shown_low_bp + moved, 0), BP)
    high = min(max(case.shown_high_bp + moved, 0), BP)
    return replace(
        case, true_odds_bp=odds, shown_low_bp=min(low, odds), shown_high_bp=max(high, odds)
    )


# --- opening --------------------------------------------------------------------------------


def open_cases(
    state: CoreState, rng: RngFactory, data: GameData, rows: tuple[TargetRow, ...]
) -> CoreState:
    """A case on each chosen row, at surveillance and hidden; the row records it."""
    if not rows:
        return state
    enf = state.sub(Enforcement)
    ag = state.sub(AgencyState)
    table = list(ag.targets)
    for row in rows:
        cid = enf.next_case_id
        gen = case_gen(rng, state.turn, cid)
        odds = true_odds_bp(state, data, row.kind, row.target_id)
        case = open_case(
            kind_of(state, data, row.kind, row.target_id),
            case_id=cid,
            entity_id=PLAYER_ORG_ID,
            subject_id=row.target_id,
            turn=state.turn,
            true_odds_bp=odds,
            gen=gen,
        )
        enf = replace(enf.put_case(PlazaCase(case)), next_case_id=cid + 1)
        table = [
            replace(t, case_id=cid) if (t.kind, t.target_id) == (row.kind, row.target_id) else t
            for t in table
        ]
    state = state.with_sub(enf)
    return state.with_sub(replace(ag, targets=tuple(table)))


# --- the month ------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class CasesMonth:
    state: CoreState
    entries: tuple[LedgerEntry, ...]
    log: tuple[LogItem, ...]


class _Month:
    def __init__(self, state: CoreState, data: GameData, balances: LedgerBalances) -> None:
        self.state = state
        self.data = data
        self.balances = balances
        self.entries: list[LedgerEntry] = []
        self.logs: list[LogItem] = []
        self.registry = enforcement_effects(data)

    def apply(self, effects: list[Effect]) -> tuple[int, ...]:
        out = apply_outcome(self.state, effects, self.registry, self.data, self.balances)
        self.state = out.state
        self.entries += out.entries
        self.logs += out.log
        return out.arrested

    def log(self, template: str, link_kind: str, link_id: int, **params: int | str) -> None:
        self.logs.append(log_item(self.state.turn, template, link_kind, link_id, **params))

    def put(self, pc: PlazaCase) -> None:
        self.state = self.state.with_sub(self.state.sub(Enforcement).put_case(pc))


def _subject(m: _Month, pc: PlazaCase) -> str:
    return target_name(m.state, m.data, pc.kind, pc.target_id)


def _heat(m: _Month, level: str, target_id: int) -> list[Effect]:
    """Enforcement heat on a target that still has a record."""
    if m.state.sub(Heat).record(level, target_id) is None:
        return []
    pts = m.data.balance.agency.outcomes.enforcement_heat_bp
    return [heat_effect(level, target_id, ENFORCEMENT_SOURCE, pts)]


def _press(m: _Month, points: int) -> list[Effect]:
    if points <= 0 or m.state.sub(Heat).record("press", PRESS_ID) is None:
        return []
    return [heat_effect("press", PRESS_ID, "cases", points)]


def _plaza_hit(m: _Month, plaza_id: int | None) -> list[Effect]:
    if plaza_id is None:
        return []
    hold = m.state.sub(Territory).hold(plaza_id)
    if hold is None:
        return []
    o = m.data.balance.agency.outcomes
    return [
        Effect.of(PLAZA_CONTROL, plaza_id, delta_bp=-o.control_bp),
        Effect.of(PLAZA_LOYALTY, plaza_id, delta_bp=-o.loyalty_bp),
    ]


def arrestable(state: CoreState, person_id: int) -> bool:
    """An active member (not one serving notice: they are leaving, and PL-M1b's losses
    refuse them)."""
    return any(
        e.person_id == person_id and e.entity_id == PLAYER_ORG_ID and e.status == "active"
        for e in state.sub(Members).employments
    )


def _hottest(m: _Month, people: list[int], n: int) -> list[int]:
    from plaza.sim.structure import root_leader

    leader = root_leader(m.state)
    heat = m.state.sub(Heat)
    pool = [p for p in people if p != leader and arrestable(m.state, p)]
    pool.sort(key=lambda p: (-heat.value("person", p), p))
    return pool[: max(0, min(n, m.data.balance.agency.effects.max_arrests))]


def _site_crew(m: _Month, site_id: int) -> list[int]:
    from plaza.sim.structure import org_view
    from plaza.sim.supply_crews import site_of_members

    return sorted(p for p, s in site_of_members(m.state, org_view(m.state)).items() if s == site_id)


def _member_plaza(m: _Month, person_id: int) -> int | None:
    from plaza.sim.structure import org_view
    from plaza.sim.territory import plaza_of_members

    return plaza_of_members(m.state.sub(Territory), org_view(m.state)).get(person_id)


def _raid(
    m: _Month, site_id: int, equipment: bool
) -> tuple[list[Effect], list[Effect], int | None]:
    """A site raid's effects, and its arrests (applied after the raid), and its plaza."""
    o = m.data.balance.agency.outcomes
    site = m.state.sub(Supply).site(site_id)
    if site is None:
        return [], [], None
    fx = [
        *_heat(m, "site", site_id),
        Effect.of(
            RAID_SITE,
            site_id,
            equipment=1 if equipment else 0,
            paused_months=o.paused_months,
            product_share_bp=o.product_share_bp,
        ),
    ]
    spared = raid_cuts(m.state, site.plaza_id)[1]  # PL-M16: police reach
    crew = _hottest(m, _site_crew(m, site_id), o.crew_arrests - spared)
    arrests = [e for p in crew for e in (*_heat(m, "person", p), Effect.of(ARREST, p))]
    return fx, arrests, site.plaza_id


def _equipment(m: _Month, site_id: int, u_equipment: float, equipment: bool) -> bool:
    """PL-M16: police reach in the site's plaza lowers the equipment chance (the same draw)."""
    site = m.state.sub(Supply).site(site_id)
    cut = raid_cuts(m.state, None if site is None else site.plaza_id)[0]
    if cut <= 0:
        return equipment
    return u_equipment * BP < max(0, m.data.balance.agency.outcomes.equipment_bp - cut)


def _leader_check(m: _Month, pc: PlazaCase, u_leader: float) -> PlazaCase:
    """The action reaches the leader (custody) or names them (custody at indictment)."""
    from plaza.sim.structure import root_leader

    leader = root_leader(m.state)
    if leader is None or m.state.sub(Enforcement).in_custody:
        return pc
    chance = m.data.balance.agency.custody.leader_arrest_bp + m.state.sub(Enforcement).intel_on(
        "person", leader
    )
    if u_leader * BP < chance:
        _custody(m, pc, leader)
        return pc
    return replace(pc, leader_named=True)


def _custody(m: _Month, pc: PlazaCase, leader: int) -> None:
    m.apply([*_heat(m, "person", leader), Effect.of(CUSTODY, leader, case_id=pc.id)])
    m.log("leader_custody", "case", pc.id, name=target_name(m.state, m.data, "person", leader))


def run_action(m: _Month, pc: PlazaCase, u_equipment: float, u_leader: float) -> PlazaCase:
    """The action stage's outcome by kind (sub-task 7)."""
    from plaza.sim.structure import root_leader

    o = m.data.balance.agency.outcomes
    equipment = u_equipment * BP < o.equipment_bp
    arrested: tuple[int, ...] = ()
    if pc.kind == "site":
        equipment = _equipment(m, pc.target_id, u_equipment, equipment)  # PL-M16
        fx, arrests, plaza_id = _raid(m, pc.target_id, equipment)
        if fx:
            name = _subject(m, pc)
            m.apply([*fx, *_press(m, o.press_raid_bp), *_plaza_hit(m, plaza_id)])
            m.log("site_raided", "site", pc.target_id, site=name, equipment=int(equipment))
            arrested = m.apply([*arrests, *_press(m, o.press_arrest_bp * (len(arrests) // 2))])
    elif pc.kind == "person":
        if pc.target_id == root_leader(m.state):
            pc = _leader_check(m, pc, u_leader)
        elif arrestable(m.state, pc.target_id):
            plaza_id = _member_plaza(m, pc.target_id)
            arrested = m.apply(
                [
                    *_heat(m, "person", pc.target_id),
                    *_press(m, o.press_arrest_bp),
                    *_plaza_hit(m, plaza_id),
                    Effect.of(ARREST, pc.target_id),
                ]
            )
    elif pc.kind == "route":
        if target_exists(m.state, "route", pc.target_id):
            supply = m.state.sub(Supply)  # PL-M10c: the cargo's value at cost, before it goes
            cost = sum(
                c.lots * supply.stock_of(c.product).cost_cents
                for c in m.state.sub(Logistics).in_transit
                if c.route_id == pc.target_id and c.kind == "cargo"
            )
            lots = _seize_in_transit(m, pc.target_id)
            m.apply(
                [
                    *_heat(m, "route", pc.target_id),
                    *_press(m, o.press_raid_bp),
                    Effect.of(INTERDICT_ROUTE, pc.target_id, months=o.interdict_months),
                ]
            )
            m.log(
                "route_interdicted",
                "route",
                pc.target_id,
                route=_subject(m, pc),
                lots=lots,
                value=money_text(cost),
                value_cents=cost,
            )
    elif pc.kind == "rival":  # PL-M7a: a raid on its capacity, arrests from its pools, cash
        from plaza.sim.rivals_cases import rival_action

        m.state, entries = rival_action(m.state, m.data, m.balances, pc.target_id, equipment)
        m.entries += entries
    elif pc.kind == "front":
        if target_exists(m.state, "front", pc.target_id):
            m.apply(
                [
                    *_press(m, o.press_raid_bp),
                    Effect.of(SEIZE_ASSETS, pc.target_id, kind="front", share_bp=BP),
                ]
            )
    else:  # the organisation
        sites = m.state.sub(Supply).sites
        heat = m.state.sub(Heat)
        hottest = sorted(sites, key=lambda s: (-heat.value("site", s.id), s.id))
        if hottest:
            equipment = _equipment(m, hottest[0].id, u_equipment, equipment)  # PL-M16
            fx, _crew, plaza_id = _raid(m, hottest[0].id, equipment)
            name = target_name(m.state, m.data, "site", hottest[0].id)
            m.apply([*fx, *_press(m, o.press_raid_bp), *_plaza_hit(m, plaza_id)])
            m.log("site_raided", "site", hottest[0].id, site=name, equipment=int(equipment))
        members = list(m.state.sub(Members).active_ids(PLAYER_ORG_ID))
        picks = _hottest(m, members, o.org_arrests)
        arrested = m.apply(
            [
                *[e for p in picks for e in (*_heat(m, "person", p), Effect.of(ARREST, p))],
                *_press(m, o.press_arrest_bp * len(picks)),
            ]
        )
        pc = _leader_check(m, pc, u_leader)
    if arrested:
        pc = replace(pc, arrested=tuple(sorted({*pc.arrested, *arrested})))
    return replace(pc, action_turn=m.state.turn)


def _seize_in_transit(m: _Month, route_id: int) -> int:
    """Cargo in transit on the route is seized (lots; product moves no money, question 8)."""
    lg = m.state.sub(Logistics)
    lost = sum(c.lots for c in lg.in_transit if c.route_id == route_id and c.kind == "cargo")
    if lost:
        keep = tuple(c for c in lg.in_transit if not (c.route_id == route_id and c.kind == "cargo"))
        m.state = m.state.with_sub(replace(lg, in_transit=keep))
    return lost


def close_outcome(m: _Month, pc: PlazaCase) -> PlazaCase:
    """A closed case's outcome, once: conviction or plea seizes assets and, for the case
    holding the leader, ends in succession; acquittal and a dropped case release the leader;
    a trial reveals the informants who fed the case."""
    o = m.data.balance.agency.outcomes
    outcome = pc.case.outcome
    enf = m.state.sub(Enforcement)
    holding = enf.custody_case == pc.id
    if pc.kind == "rival":  # PL-M7a: seizures from the rival's books, World news
        from plaza.sim.rivals_cases import rival_outcome

        m.state, entries = rival_outcome(m.state, m.data, m.balances, pc.target_id, outcome or "")
        m.entries += entries
        return replace(pc, applied=True)
    if outcome in (CONVICTED, PLEA):
        share = o.conviction_dirty_bp if outcome == CONVICTED else o.plea_bp
        clean = o.conviction_clean_bp if outcome == CONVICTED else o.plea_bp
        fx = [
            *_press(m, o.press_trial_bp),
            Effect.of(SEIZE_ASSETS, 0, kind="dirty_cash", share_bp=share),
        ]
        if pc.kind in ("front", "organisation"):
            fx.append(Effect.of(SEIZE_ASSETS, 0, kind="clean_cash", share_bp=clean))
        m.apply(fx)
        m.log("case_closed", "case", pc.id, subject=_subject(m, pc), outcome=outcome)
        if holding:
            _capture(m)
    elif outcome == ACQUITTED:
        m.apply(_press(m, o.press_trial_bp))
        m.log("case_closed", "case", pc.id, subject=_subject(m, pc), outcome=outcome)
        if holding:
            _release(m)
    else:
        if pc.discovered:
            m.log("case_dropped", "case", pc.id, subject=_subject(m, pc))
        if holding:
            _release(m)
    if outcome in (CONVICTED, ACQUITTED):
        _reveal(m, pc)
    return replace(pc, applied=True)


def _reveal(m: _Month, pc: PlazaCase) -> None:
    enf = m.state.sub(Enforcement)
    new = [p for p in pc.fed_by if p not in enf.revealed]
    if not new:
        return
    m.state = m.state.with_sub(replace(enf, revealed=tuple(sorted({*enf.revealed, *new}))))
    for p in new:
        m.log("informant_revealed", "person", p, name=target_name(m.state, m.data, "person", p))


def _release(m: _Month) -> None:
    enf = m.state.sub(Enforcement)
    m.state = m.state.with_sub(replace(enf, custody_case=None, custody_since=-1))
    m.log("leader_released", "agency", m.state.sub(AgencyState).agency_id)


def _capture(m: _Month) -> None:
    """Conviction of the leader in custody: PL-M6's succession, and the chart's root moves."""
    from plaza.sim.council import leader_lost
    from plaza.sim.structure import player_person

    enf = m.state.sub(Enforcement)
    m.state = m.state.with_sub(replace(enf, custody_case=None, custody_since=-1))
    # PL-M5c: the person held is the chart's root (the player), who after a deposition is a
    # holder, not the council's leader
    state, logs = leader_lost(m.state, m.data, "capture", player_person(m.state))
    m.state = repoint_root(state)
    m.logs += logs


def repoint_root(state: CoreState) -> CoreState:
    """After a capture: the council's new leader becomes the chart's root (the founder mark
    moves), leaving any unit they led or belonged to (PL-M6 left this to PL-M5)."""
    from simcore.org.models import OrgState

    from plaza.sim.council import council_leader
    from plaza.sim.council_state import Council
    from plaza.sim.state import Organisation
    from plaza.sim.structure import root_leader

    council = state.sub(Council)
    if council.game_over:
        return state
    new = council_leader(state)
    if root_leader(state) == new:
        return state
    members = state.sub(Members)
    people = tuple(
        replace(p, is_founder=p.id == new) if (p.is_founder or p.id == new) else p
        for p in members.people
    )
    state = state.with_sub(replace(members, people=people))
    org = state.sub(OrgState)
    units = tuple(replace(u, leader_id=None) if u.leader_id == new else u for u in org.units)
    kept = tuple(mb for mb in org.members if mb.person_id != new)
    state = state.with_sub(replace(org, units=units, members=kept))
    person = state.sub(Members).person(new)
    if person is not None:
        organisation = state.sub(Organisation)
        name = f"{person.first_name} {person.last_name}".strip()
        state = state.with_sub(replace(organisation, leader_name=name))
    return state


def _person_gone(m: _Month, pc: PlazaCase) -> bool:
    return (
        pc.kind == "person"
        and pc.target_id not in pc.arrested
        and not target_exists(m.state, "person", pc.target_id)
    )


def process_case(m: _Month, rng: RngFactory, pc: PlazaCase) -> PlazaCase:
    """One open case's month (the draw order is the module docstring's)."""
    data = m.data
    turn = m.state.turn
    gen = case_gen(rng, turn, pc.id)
    u_discovery = float(gen.random())
    kind = kind_of(m.state, data, pc.kind, pc.target_id)
    case = with_odds(pc.case, true_odds_bp(m.state, data, pc.kind, pc.target_id, pc.case))
    pc = replace(pc, case=case)
    stage = STAGES[case.stage_index]
    if not pc.discovered and pc.kind != "rival":  # PL-M7a: a rival's case is news, not theirs
        st = data.balance.agency.cases.stages[stage]
        chance = st.discovery_bp + round(
            data.balance.agency.cases.discovery_security_bp * counter_effect(m.state, data)
        )
        chance += discovery_bp(m.state, data, pc.kind, pc.target_id)  # PL-M16: police reach
        if case.stage_index >= ACTION or u_discovery * BP < chance:
            pc = replace(pc, discovered_turn=turn)
            m.log("case_discovered", "case", pc.id, subject=_subject(m, pc), stage=stage)
    if turn < case.stage_until:
        return pc
    if stage in PROGRESS_STAGES:
        u_progress = float(gen.random())
        shift = data.balance.agency.cases.stages[stage].progress_shift_bp
        if _person_gone(m, pc) or u_progress * BP >= case.true_odds_bp + shift:
            return replace(pc, case=replace(case, outcome=DROPPED, closed_turn=turn))
        if stage == "indictment" and pc.leader_named:
            from plaza.sim.structure import root_leader

            leader = root_leader(m.state)
            if leader is not None and not m.state.sub(Enforcement).in_custody:
                _custody(m, pc, leader)
    elif stage == "action":
        u_equipment, u_leader = float(gen.random()), float(gen.random())
        m.put(pc)
        pc = run_action(m, pc, u_equipment, u_leader)
    case = advance(kind, pc.case, turn, gen)
    pc = replace(pc, case=case)
    if case.open:
        new_stage = STAGES[case.stage_index]
        if pc.kind == "rival":  # PL-M7a: World news from the action on, never discovered
            pass
        elif case.stage_index >= ACTION and not pc.discovered:
            pc = replace(pc, discovered_turn=turn)
            m.log("case_discovered", "case", pc.id, subject=_subject(m, pc), stage=new_stage)
        elif pc.discovered:
            m.log("case_stage", "case", pc.id, subject=_subject(m, pc), stage=new_stage)
    return pc


def cases_month(
    state: CoreState, rng: RngFactory, data: GameData, balances: LedgerBalances
) -> CasesMonth:
    """Every open case's month in id order, then each closed case's outcome once (a plea the
    player made is applied here)."""
    m = _Month(state, data, balances)
    for cid in [c.id for c in m.state.sub(Enforcement).cases if c.open]:
        pc = m.state.sub(Enforcement).case(cid)
        if pc is None or not pc.open:
            continue
        m.put(process_case(m, rng, pc))
    for cid in [c.id for c in m.state.sub(Enforcement).cases if not c.open and not c.applied]:
        pc = m.state.sub(Enforcement).case(cid)
        assert pc is not None
        m.put(close_outcome(m, pc))
    return CasesMonth(m.state, tuple(m.entries), tuple(m.logs))

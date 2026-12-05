"""The agency and enforcement mapper (PL-M5b, schema v11): Plaza's `AgencyState` and
`Enforcement` sub-states <-> their tables.

Rows are written only when they change (PL-M3b's rule, through `supply_io`'s sync), and a
state read back encodes exactly as the one written (SC-0003's mapper contract). Hidden values
(the budget, pressure, points, utilities, true odds, intel, informants, fed_by) are stored to
rebuild the state and never served (SC-0008).
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from typing import Any, Final

from simcore.cases import Case
from sqlalchemy.orm import Session

from plaza.db.models import (
    AgencyCapabilityRow,
    AgencyMetaRow,
    AgencyShockRow,
    AgencyTargetRow,
    Base,
    EnforcementCaseRow,
    EnforcementHoldRow,
    EnforcementInformantRow,
    EnforcementIntelRow,
    EnforcementMetaRow,
    EnforcementSuspicionRow,
)
from plaza.db.supply_io import _load, _sync
from plaza.sim.agency import KIND_ORDER
from plaza.sim.agency_state import (
    AgencyState,
    AppliedShock,
    CapabilityState,
    Enforcement,
    Hold,
    Informant,
    Intel,
    PlazaCase,
    Suspicion,
    TargetRow,
)
from plaza.sim.world_data import CAPABILITY_KEYS

META_ID: Final = 1  # tunable-exempt: the single meta row of each sub-state
SITE_PAUSED: Final = "site_paused"
ROUTE_INTERDICTED: Final = "route_interdicted"

type Row = dict[str, Any]


def _ints(text: str) -> tuple[int, ...]:
    return tuple(int(x) for x in json.loads(text))


# --- the agency ------------------------------------------------------------------------------


def agency_meta_row(ag: AgencyState) -> Row:
    return {
        "id": META_ID,
        "agency_id": ag.agency_id,
        "budget_c": ag.budget_c,
        "budget_prev_c": ag.budget_prev_c,
        "pressure_bp": ag.pressure_bp,
        "pressure_prev_bp": ag.pressure_prev_bp,
        "priorities_json": json.dumps([[p, w] for p, w in ag.priorities]),
        "era": ag.era,
        "targets_year": ag.targets_year,
        "last_turn": ag.last_turn,
        "started": ag.started,
    }


def capability_row(c: CapabilityState) -> Row:
    return {"key": c.key, "level": c.level, "points": c.points}


def shock_row(seq: int, s: AppliedShock) -> Row:
    return {"shock_id": s.shock_id, "seq": seq, "turn": s.turn}


def target_row(t: TargetRow) -> Row:
    return {
        "kind": t.kind,
        "target_id": t.target_id,
        "attention": t.attention,
        "case_id": t.case_id,
        "utility_bp": t.utility_bp,
        "terms_json": json.dumps([[k, v] for k, v in t.terms]),
    }


def agency_tables(ag: AgencyState) -> tuple[tuple[type[Base], Iterable[Row]], ...]:
    return (
        (AgencyMetaRow, (agency_meta_row(ag),)),
        (AgencyCapabilityRow, (capability_row(c) for c in ag.capabilities)),
        (AgencyShockRow, (shock_row(i, s) for i, s in enumerate(ag.shocks))),
        (AgencyTargetRow, (target_row(t) for t in ag.targets)),
    )


def load_agency(session: Session) -> AgencyState:
    meta = session.get(AgencyMetaRow, META_ID)
    if meta is None:
        return AgencyState()
    caps = _load(session, AgencyCapabilityRow, "key", lambda r: CapabilityState(**r))
    shocks = _load(session, AgencyShockRow, "seq", lambda r: AppliedShock(r["shock_id"], r["turn"]))
    targets = _load(
        session,
        AgencyTargetRow,
        "kind,target_id",
        lambda r: TargetRow(
            kind=r["kind"],
            target_id=r["target_id"],
            attention=r["attention"],
            case_id=r["case_id"],
            utility_bp=r["utility_bp"],
            terms=tuple((str(k), int(v)) for k, v in json.loads(r["terms_json"])),
        ),
    )
    return AgencyState(
        agency_id=meta.agency_id,
        budget_c=meta.budget_c,
        budget_prev_c=meta.budget_prev_c,
        pressure_bp=meta.pressure_bp,
        pressure_prev_bp=meta.pressure_prev_bp,
        priorities=tuple((str(p), int(w)) for p, w in json.loads(meta.priorities_json)),
        capabilities=tuple(sorted(caps, key=lambda c: CAPABILITY_KEYS.index(c.key))),
        shocks=shocks,
        era=meta.era,
        targets=tuple(sorted(targets, key=lambda t: (KIND_ORDER.index(t.kind), t.target_id))),
        targets_year=meta.targets_year,
        last_turn=meta.last_turn,
        started=meta.started,
    )


# --- enforcement -----------------------------------------------------------------------------


def enforcement_meta_row(enf: Enforcement) -> Row:
    return {
        "id": META_ID,
        "next_case_id": enf.next_case_id,
        "revealed_json": json.dumps(list(enf.revealed)),
        "cut_out_json": json.dumps(list(enf.cut_out)),
        "custody_case": enf.custody_case,
        "custody_since": enf.custody_since,
        "started": enf.started,
    }


def case_row(pc: PlazaCase) -> Row:
    c = pc.case
    return {
        "id": c.id,
        "kind": c.kind,
        "entity_id": c.entity_id,
        "subject_id": c.subject_id,
        "opened_turn": c.opened_turn,
        "stage_index": c.stage_index,
        "stage_until": c.stage_until,
        "shown_low_bp": c.shown_low_bp,
        "shown_high_bp": c.shown_high_bp,
        "true_odds_bp": c.true_odds_bp,
        "responses_json": json.dumps([[i, n] for i, n in c.responses]),
        "outcome": c.outcome,
        "closed_turn": c.closed_turn,
        "discovered_turn": pc.discovered_turn,
        "action_turn": pc.action_turn,
        "leader_named": pc.leader_named,
        "applied": pc.applied,
        "arrested_json": json.dumps(list(pc.arrested)),
        "fed_by_json": json.dumps(list(pc.fed_by)),
    }


def _case_of(r: Row) -> PlazaCase:
    case = Case(
        id=r["id"],
        kind=r["kind"],
        entity_id=r["entity_id"],
        subject_id=r["subject_id"],
        opened_turn=r["opened_turn"],
        stage_index=r["stage_index"],
        stage_until=r["stage_until"],
        shown_low_bp=r["shown_low_bp"],
        shown_high_bp=r["shown_high_bp"],
        true_odds_bp=r["true_odds_bp"],
        responses=tuple((int(i), str(n)) for i, n in json.loads(r["responses_json"])),
        outcome=r["outcome"],
        closed_turn=r["closed_turn"],
    )
    return PlazaCase(
        case=case,
        discovered_turn=r["discovered_turn"],
        action_turn=r["action_turn"],
        leader_named=bool(r["leader_named"]),
        applied=bool(r["applied"]),
        arrested=_ints(r["arrested_json"]),
        fed_by=_ints(r["fed_by_json"]),
    )


def hold_rows(enf: Enforcement) -> list[Row]:
    rows = [
        {"hold": SITE_PAUSED, "target_id": h.target_id, "until_turn": h.until_turn}
        for h in enf.paused_sites
    ]
    rows += [
        {"hold": ROUTE_INTERDICTED, "target_id": h.target_id, "until_turn": h.until_turn}
        for h in enf.interdicted
    ]
    return rows


def enforcement_tables(enf: Enforcement) -> tuple[tuple[type[Base], Iterable[Row]], ...]:
    return (
        (EnforcementMetaRow, (enforcement_meta_row(enf),)),
        (EnforcementCaseRow, (case_row(c) for c in enf.cases)),
        (
            EnforcementIntelRow,
            ({"kind": i.kind, "target_id": i.target_id, "bp": i.bp} for i in enf.intel),
        ),
        (
            EnforcementInformantRow,
            ({"person_id": i.person_id, "flipped_turn": i.flipped_turn} for i in enf.informants),
        ),
        (
            EnforcementSuspicionRow,
            (
                {"person_id": s.person_id, "turn": s.turn, "low": s.low, "high": s.high}
                for s in enf.suspicions
            ),
        ),
        (EnforcementHoldRow, hold_rows(enf)),
    )


def load_enforcement(session: Session) -> Enforcement:
    meta = session.get(EnforcementMetaRow, META_ID)
    if meta is None:
        return Enforcement()
    holds = _load(session, EnforcementHoldRow, "hold,target_id", lambda r: r)
    return Enforcement(
        cases=_load(session, EnforcementCaseRow, "id", _case_of),
        next_case_id=meta.next_case_id,
        intel=_load(session, EnforcementIntelRow, "kind,target_id", lambda r: Intel(**r)),
        informants=_load(session, EnforcementInformantRow, "person_id", lambda r: Informant(**r)),
        revealed=_ints(meta.revealed_json),
        suspicions=_load(session, EnforcementSuspicionRow, "person_id", lambda r: Suspicion(**r)),
        cut_out=_ints(meta.cut_out_json),
        paused_sites=tuple(
            Hold(h["target_id"], h["until_turn"]) for h in holds if h["hold"] == SITE_PAUSED
        ),
        interdicted=tuple(
            Hold(h["target_id"], h["until_turn"]) for h in holds if h["hold"] == ROUTE_INTERDICTED
        ),
        custody_case=meta.custody_case,
        custody_since=meta.custody_since,
        started=meta.started,
    )


def write_agency(session: Session, ag: AgencyState, enf: Enforcement) -> int:
    """Write the agency and enforcement sub-states, changed rows only. Returns rows written."""
    tables = (*agency_tables(ag), *enforcement_tables(enf))
    return sum(_sync(session, model, rows) for model, rows in tables)

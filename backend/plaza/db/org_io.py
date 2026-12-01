"""The structure mapper (PL-M2, schema v3): sim-core's `OrgState` and `LeadershipState` and
Plaza's `CellLevels` <-> Plaza's tables, and the decision log.

The structure is current state: each turn, and each player action, rewrites its rows (tens
of units at most). Order is kept where a tuple's order is not its sort order (nudges and
seat decisions, by position). A state read back encodes exactly as the one written (SC-0003's
mapper contract; tests/integration/test_saves.py).
"""

from __future__ import annotations

import json
from dataclasses import asdict
from typing import Any

from simcore.org.models import (
    HiringPlan,
    Membership,
    MoraleNudge,
    OrgPerson,
    OrgState,
    OrgUnit,
    PlanActivity,
)
from simcore.org.seat_models import (
    EntityLeadership,
    LeadershipState,
    Pitch,
    SeatAuthority,
    SeatDecision,
    SeatHolder,
)
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from plaza.db.models import (
    CellLevelRow,
    DecisionLogRow,
    EntityLeadershipRow,
    HiringPlanRow,
    OrgCountersRow,
    OrgMembershipRow,
    OrgNudgeRow,
    OrgPersonRow,
    OrgUnitRow,
    SeatAuthorityRow,
    SeatDecisionRow,
    SeatHolderRow,
    SeatPitchRow,
)
from plaza.sim.state import CellLevels

_TABLES = (
    OrgCountersRow,
    OrgUnitRow,
    OrgMembershipRow,
    OrgPersonRow,
    OrgNudgeRow,
    HiringPlanRow,
    SeatHolderRow,
    SeatAuthorityRow,
    SeatDecisionRow,
    SeatPitchRow,
    EntityLeadershipRow,
    CellLevelRow,
)


def _pairs(value: Any) -> tuple[tuple[str, int], ...]:
    return tuple((str(k), int(v)) for k, v in value)


def write_structure(
    session: Session, org: OrgState, ls: LeadershipState, levels: CellLevels
) -> None:
    """Replace every structure row with the given sub-states."""
    for table in _TABLES:
        session.execute(delete(table))
    session.add(
        OrgCountersRow(
            id=1,
            next_unit_id=org.next_unit_id,
            next_plan_id=org.next_plan_id,
            next_pitch_id=ls.next_pitch_id,
        )
    )
    session.add_all(OrgUnitRow(**asdict(u)) for u in org.units)
    session.add_all(OrgMembershipRow(**asdict(m)) for m in org.members)
    session.add_all(OrgPersonRow(**asdict(p)) for p in org.people)
    session.add_all(OrgNudgeRow(position=n, **asdict(x)) for n, x in enumerate(org.nudges))
    for plan in org.plans:
        fields = asdict(plan)
        activity = fields.pop("last_activity")
        hires = fields.pop("hires")
        session.add(
            HiringPlanRow(
                **fields,
                last_activity_json=None if activity is None else json.dumps(activity),
                hires_json=json.dumps(list(hires)),
            )
        )
    session.add_all(SeatHolderRow(**asdict(h)) for h in ls.holders)
    session.add_all(
        SeatAuthorityRow(
            entity_id=a.entity_id,
            seat=a.seat,
            slot=a.slot,
            enabled=a.enabled,
            guardrails_json=json.dumps([list(g) for g in a.guardrails]),
        )
        for a in ls.authorities
    )
    session.add_all(SeatDecisionRow(position=n, **asdict(d)) for n, d in enumerate(ls.decisions))
    session.add_all(SeatPitchRow(id=p.id, pitch_json=json.dumps(asdict(p))) for p in ls.pitches)
    session.add_all(EntityLeadershipRow(**asdict(e)) for e in ls.entities)
    session.add_all(CellLevelRow(unit_id=u, level=lv) for u, lv in levels.levels)


def _cols(row: object, names: tuple[str, ...]) -> dict[str, Any]:
    return {n: getattr(row, n) for n in names}


def load_structure(session: Session) -> tuple[OrgState, LeadershipState, CellLevels]:
    counters = session.get(OrgCountersRow, 1)
    next_unit, next_plan, next_pitch = (
        (1, 1, 1)
        if counters is None
        else (counters.next_unit_id, counters.next_plan_id, counters.next_pitch_id)
    )
    unit_cols = tuple(OrgUnit.__dataclass_fields__)
    units = tuple(
        OrgUnit(**_cols(r, unit_cols))
        for r in session.scalars(select(OrgUnitRow).order_by(OrgUnitRow.id))
    )
    members = tuple(
        Membership(r.person_id, r.unit_id)
        for r in session.scalars(select(OrgMembershipRow).order_by(OrgMembershipRow.person_id))
    )
    person_cols = tuple(OrgPerson.__dataclass_fields__)
    people = tuple(
        OrgPerson(**_cols(r, person_cols))
        for r in session.scalars(select(OrgPersonRow).order_by(OrgPersonRow.person_id))
    )
    nudges = tuple(
        MoraleNudge(r.person_id, r.turn, r.points, r.reason)
        for r in session.scalars(select(OrgNudgeRow).order_by(OrgNudgeRow.position))
    )
    plan_cols = tuple(
        n for n in HiringPlan.__dataclass_fields__ if n not in ("last_activity", "hires")
    )
    plans = tuple(
        HiringPlan(
            **_cols(r, plan_cols),
            last_activity=(
                None
                if r.last_activity_json is None
                else PlanActivity(**json.loads(r.last_activity_json))
            ),
            hires=tuple(json.loads(r.hires_json)),
        )
        for r in session.scalars(select(HiringPlanRow).order_by(HiringPlanRow.id))
    )
    org = OrgState(units, members, plans, people, nudges, next_unit, next_plan)

    holder_cols = tuple(SeatHolder.__dataclass_fields__)
    holders = tuple(
        SeatHolder(**_cols(r, holder_cols))
        for r in session.scalars(
            select(SeatHolderRow).order_by(
                SeatHolderRow.entity_id, SeatHolderRow.seat, SeatHolderRow.slot
            )
        )
    )
    authorities = tuple(
        SeatAuthority(r.entity_id, r.seat, r.slot, r.enabled, _pairs(json.loads(r.guardrails_json)))
        for r in session.scalars(
            select(SeatAuthorityRow).order_by(
                SeatAuthorityRow.entity_id, SeatAuthorityRow.seat, SeatAuthorityRow.slot
            )
        )
    )
    decision_cols = tuple(SeatDecision.__dataclass_fields__)
    decisions = tuple(
        SeatDecision(**_cols(r, decision_cols))
        for r in session.scalars(select(SeatDecisionRow).order_by(SeatDecisionRow.position))
    )
    pitches = tuple(
        _pitch(json.loads(r.pitch_json))
        for r in session.scalars(select(SeatPitchRow).order_by(SeatPitchRow.id))
    )
    entity_cols = tuple(EntityLeadership.__dataclass_fields__)
    entities = tuple(
        EntityLeadership(**_cols(r, entity_cols))
        for r in session.scalars(
            select(EntityLeadershipRow).order_by(EntityLeadershipRow.entity_id)
        )
    )
    ls = LeadershipState(holders, authorities, decisions, pitches, entities, next_pitch)
    levels = CellLevels(
        tuple(
            (r.unit_id, r.level)
            for r in session.scalars(select(CellLevelRow).order_by(CellLevelRow.unit_id))
        )
    )
    return org, ls, levels


def _pitch(raw: dict[str, Any]) -> Pitch:
    raw["params"] = _pairs(raw["params"])
    return Pitch(**raw)


def log_decision(session: Session, turn: int, kind: str, payload: dict[str, Any]) -> None:
    """Append one applied action to the decision log, after the turn's earlier ones."""
    seq = session.scalar(
        select(func.count()).select_from(DecisionLogRow).where(DecisionLogRow.turn == turn)
    )
    session.add(
        DecisionLogRow(turn=turn, seq=int(seq or 0), kind=kind, payload_json=json.dumps(payload))
    )


def decision_log(session: Session) -> list[tuple[int, int, dict[str, Any]]]:
    """(turn, seq, payload) of every logged action, in order."""
    rows = session.scalars(select(DecisionLogRow).order_by(DecisionLogRow.id))
    return [(r.turn, r.seq, json.loads(r.payload_json)) for r in rows]

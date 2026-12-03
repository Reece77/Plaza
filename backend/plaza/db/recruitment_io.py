"""The recruitment mapper (PL-M1b, schema v3): the recruitment sub-state <-> Plaza's tables,
and the action log.

Like the members, recruitment is current state; `write_recruitment` replaces every row (a new
save, and the reference for PL-M3a.1's changed-row writes, `plaza.db.rows`); the action log is
append-only. A state read back encodes exactly as the one written (SC-0003's mapper
contract; tests/integration/test_saves.py). Rows that point at people are deleted before the
members are rewritten (`clear_recruitment`) and written after them (`write_recruitment`).
"""

from __future__ import annotations

import json
from typing import Final

from simcore.hiring.models import Candidate, Offer, PayPolicy, PersonState, Search
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from plaza.db.models import (
    ActionLogRow,
    CandidateRow,
    OfferRow,
    PayPolicyRow,
    PersonStateRow,
    SearchRow,
    SponsorRow,
)
from plaza.sim.recruitment import Recruitment, SearchRegion, Sponsor
from plaza.sim.state import PLAYER_ORG_ID

_TABLES: Final = (
    SponsorRow,
    PersonStateRow,
    OfferRow,
    CandidateRow,
    SearchRow,
    PayPolicyRow,
)


def clear_recruitment(session: Session) -> None:
    for table in _TABLES:
        session.execute(delete(table))
    session.flush()


def write_recruitment(session: Session, rec: Recruitment) -> None:
    """Write every recruitment row (after `clear_recruitment` and the members)."""
    regions = {r.search_id: r.zone for r in rec.search_regions}
    session.add(
        PayPolicyRow(
            entity_id=PLAYER_ORG_ID, mode=rec.pay_policy.mode, pct_bp=rec.pay_policy.pct_bp
        )
    )
    session.add_all(
        SearchRow(
            id=s.id,
            entity_id=s.entity_id,
            role=s.role,
            channel=s.channel,
            actor_id=s.actor_id,
            opened_turn=s.opened_turn,
            status=s.status,
            closed_turn=s.closed_turn,
            level=s.level,
            tiers_json=json.dumps(list(s.tiers)),
            plan_id=s.plan_id,
            region=regions[s.id],
        )
        for s in rec.searches
    )
    session.flush()
    session.add_all(
        CandidateRow(
            person_id=c.person_id,
            entity_id=c.entity_id,
            search_id=c.search_id,
            channel=c.channel,
            ask_cents=c.ask_cents,
            created_turn=c.created_turn,
            expires_turn=c.expires_turn,
            status=c.status,
            resolved_turn=c.resolved_turn,
            interviewed_turn=c.interviewed_turn,
        )
        for c in rec.candidates
    )
    session.add_all(
        OfferRow(
            id=o.id,
            entity_id=o.entity_id,
            candidate_id=o.candidate_id,
            actor_id=o.actor_id,
            salary_cents=o.salary_cents,
            made_turn=o.made_turn,
            start_turn=o.start_turn,
            status=o.status,
            resolved_turn=o.resolved_turn,
            plan_id=o.plan_id,
            unit_id=o.unit_id,
        )
        for o in rec.offers
    )
    session.add_all(
        PersonStateRow(
            person_id=ps.person_id,
            energy=ps.energy,
            morale=ps.morale,
            pro_bono_ytd_tenths=ps.pro_bono_ytd_tenths,
        )
        for ps in rec.person_states
    )
    session.add_all(
        SponsorRow(person_id=s.person_id, sponsor_id=s.sponsor_id) for s in rec.sponsors
    )
    session.flush()


def load_recruitment(session: Session) -> Recruitment:
    policy_row = session.get(PayPolicyRow, PLAYER_ORG_ID)
    policy = (
        PayPolicy()
        if policy_row is None
        else PayPolicy(mode=policy_row.mode, pct_bp=policy_row.pct_bp)  # type: ignore[arg-type]
    )
    search_rows = list(session.scalars(select(SearchRow).order_by(SearchRow.id)))
    return Recruitment(
        searches=tuple(
            Search(
                id=r.id,
                entity_id=r.entity_id,
                role=r.role,
                channel=r.channel,
                actor_id=r.actor_id,
                opened_turn=r.opened_turn,
                status=r.status,  # type: ignore[arg-type]
                closed_turn=r.closed_turn,
                level=r.level,
                tiers=tuple(json.loads(r.tiers_json)),
                plan_id=r.plan_id,
            )
            for r in search_rows
        ),
        candidates=tuple(
            Candidate(
                person_id=r.person_id,
                entity_id=r.entity_id,
                search_id=r.search_id,
                channel=r.channel,
                ask_cents=r.ask_cents,
                created_turn=r.created_turn,
                expires_turn=r.expires_turn,
                status=r.status,  # type: ignore[arg-type]
                resolved_turn=r.resolved_turn,
                interviewed_turn=r.interviewed_turn,
            )
            for r in session.scalars(select(CandidateRow).order_by(CandidateRow.person_id))
        ),
        offers=tuple(
            Offer(
                id=r.id,
                entity_id=r.entity_id,
                candidate_id=r.candidate_id,
                actor_id=r.actor_id,
                salary_cents=r.salary_cents,
                made_turn=r.made_turn,
                start_turn=r.start_turn,
                status=r.status,  # type: ignore[arg-type]
                resolved_turn=r.resolved_turn,
                plan_id=r.plan_id,
                unit_id=r.unit_id,
            )
            for r in session.scalars(select(OfferRow).order_by(OfferRow.id))
        ),
        person_states=tuple(
            PersonState(
                person_id=r.person_id,
                energy=r.energy,
                morale=None if r.morale is None else float(r.morale),
                pro_bono_ytd_tenths=r.pro_bono_ytd_tenths,
            )
            for r in session.scalars(select(PersonStateRow).order_by(PersonStateRow.person_id))
        ),
        pay_policy=policy,
        search_regions=tuple(SearchRegion(r.id, r.region) for r in search_rows),
        sponsors=tuple(
            Sponsor(r.person_id, r.sponsor_id)
            for r in session.scalars(select(SponsorRow).order_by(SponsorRow.person_id))
        ),
    )


def next_seq(session: Session) -> int:
    return int(session.scalar(select(func.max(ActionLogRow.seq))) or 0) + 1


def append_action(
    session: Session, seq: int, turn: int, kind: str, payload: dict[str, object]
) -> None:
    session.add(
        ActionLogRow(
            seq=seq, turn=turn, kind=kind, payload_json=json.dumps(payload, sort_keys=True)
        )
    )

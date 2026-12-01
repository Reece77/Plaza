"""Schema v3 (PL-M1b): recruitment (search, candidate, offer, person_state, pay_policy,
sponsor) and the action log.

Revision ID: 0003_recruitment
Revises: 0002_members
Create Date: 2026-12-01
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0003_recruitment"
down_revision = "0002_members"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "search",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column(
            "entity_id", sa.Integer, sa.ForeignKey("organisation.id"), nullable=False, index=True
        ),
        sa.Column("role", sa.String(40), nullable=False),
        sa.Column("channel", sa.String(40), nullable=False),
        sa.Column("actor_id", sa.Integer, nullable=False),
        sa.Column("opened_turn", sa.Integer, nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("closed_turn", sa.Integer, nullable=True),
        sa.Column("level", sa.String(40), nullable=True),
        sa.Column("tiers_json", sa.Text, nullable=False),
        sa.Column("plan_id", sa.Integer, nullable=True),
        sa.Column("region", sa.String(40), nullable=False),
    )
    op.create_table(
        "candidate",
        sa.Column("person_id", sa.Integer, sa.ForeignKey("person.id"), primary_key=True),
        sa.Column(
            "entity_id", sa.Integer, sa.ForeignKey("organisation.id"), nullable=False, index=True
        ),
        sa.Column("search_id", sa.Integer, sa.ForeignKey("search.id"), nullable=False, index=True),
        sa.Column("channel", sa.String(40), nullable=False),
        sa.Column("ask_cents", sa.BigInteger, nullable=False),
        sa.Column("created_turn", sa.Integer, nullable=False),
        sa.Column("expires_turn", sa.Integer, nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("resolved_turn", sa.Integer, nullable=True),
        sa.Column("interviewed_turn", sa.Integer, nullable=True),
    )
    op.create_table(
        "offer",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column(
            "entity_id", sa.Integer, sa.ForeignKey("organisation.id"), nullable=False, index=True
        ),
        sa.Column(
            "candidate_id", sa.Integer, sa.ForeignKey("person.id"), nullable=False, index=True
        ),
        sa.Column("actor_id", sa.Integer, nullable=False),
        sa.Column("salary_cents", sa.BigInteger, nullable=False),
        sa.Column("made_turn", sa.Integer, nullable=False),
        sa.Column("start_turn", sa.Integer, nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("resolved_turn", sa.Integer, nullable=True),
        sa.Column("plan_id", sa.Integer, nullable=True),
        sa.Column("unit_id", sa.Integer, nullable=True),
    )
    op.create_table(
        "person_state",
        sa.Column("person_id", sa.Integer, sa.ForeignKey("person.id"), primary_key=True),
        sa.Column("energy", sa.Integer, nullable=True),
        sa.Column("morale", sa.Float, nullable=True),
        sa.Column("pro_bono_ytd_tenths", sa.Integer, nullable=False),
    )
    op.create_table(
        "pay_policy",
        sa.Column("entity_id", sa.Integer, sa.ForeignKey("organisation.id"), primary_key=True),
        sa.Column("mode", sa.String(10), nullable=False),
        sa.Column("pct_bp", sa.Integer, nullable=False),
    )
    op.create_table(
        "sponsor",
        sa.Column("person_id", sa.Integer, sa.ForeignKey("person.id"), primary_key=True),
        sa.Column("sponsor_id", sa.Integer, sa.ForeignKey("person.id"), nullable=False),
    )
    op.create_table(
        "action_log",
        sa.Column("seq", sa.Integer, primary_key=True),
        sa.Column("turn", sa.Integer, nullable=False, index=True),
        sa.Column("kind", sa.String(40), nullable=False),
        sa.Column("payload_json", sa.Text, nullable=False),
    )


def downgrade() -> None:
    for table in (
        "action_log",
        "sponsor",
        "pay_policy",
        "person_state",
        "offer",
        "candidate",
        "search",
    ):
        op.drop_table(table)

"""Schema v3 (PL-M2): the organisation's structure and seats (org_counters, org_unit,
org_membership, org_person, org_nudge, hiring_plan, seat_holder, seat_authority,
seat_decision, seat_pitch, entity_leadership, cell_level) and the decision log.

Revision ID: 0003_structure
Revises: 0002_members
Create Date: 2026-12-01
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0003_structure"
down_revision = "0002_members"
branch_labels = None
depends_on = None

TABLES = (
    "decision_log",
    "cell_level",
    "entity_leadership",
    "seat_pitch",
    "seat_decision",
    "seat_authority",
    "seat_holder",
    "hiring_plan",
    "org_nudge",
    "org_person",
    "org_membership",
    "org_unit",
    "org_counters",
)


def upgrade() -> None:
    op.create_table(
        "org_counters",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("next_unit_id", sa.Integer, nullable=False),
        sa.Column("next_plan_id", sa.Integer, nullable=False),
        sa.Column("next_pitch_id", sa.Integer, nullable=False),
    )
    op.create_table(
        "org_unit",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column(
            "entity_id", sa.Integer, sa.ForeignKey("organisation.id"), nullable=False, index=True
        ),
        sa.Column("kind", sa.String(20), nullable=False),
        sa.Column("name", sa.String(64), nullable=False),
        sa.Column("parent_id", sa.Integer, nullable=True),
        sa.Column("leader_id", sa.Integer, nullable=True),
        sa.Column("created_turn", sa.Integer, nullable=False),
        sa.Column("area", sa.String(40), nullable=True),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("dissolved_turn", sa.Integer, nullable=True),
    )
    op.create_table(
        "org_membership",
        sa.Column("person_id", sa.Integer, primary_key=True),
        sa.Column("unit_id", sa.Integer, nullable=False),
    )
    op.create_table(
        "org_person",
        sa.Column("person_id", sa.Integer, primary_key=True),
        sa.Column("last_raise_turn", sa.Integer, nullable=True),
        sa.Column("accelerated_years", sa.Integer, nullable=False),
        sa.Column("last_promoted_turn", sa.Integer, nullable=True),
    )
    op.create_table(
        "org_nudge",
        sa.Column("position", sa.Integer, primary_key=True),
        sa.Column("person_id", sa.Integer, nullable=False),
        sa.Column("turn", sa.Integer, nullable=False),
        sa.Column("points", sa.Float, nullable=False),
        sa.Column("reason", sa.String(80), nullable=False),
    )
    op.create_table(
        "hiring_plan",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column(
            "entity_id", sa.Integer, sa.ForeignKey("organisation.id"), nullable=False, index=True
        ),
        sa.Column("owner_id", sa.Integer, nullable=False),
        sa.Column("unit_id", sa.Integer, nullable=True),
        sa.Column("role", sa.String(40), nullable=False),
        sa.Column("target", sa.Integer, nullable=False),
        sa.Column("channel", sa.String(40), nullable=False),
        sa.Column("ratio_bp", sa.Integer, nullable=False),
        sa.Column("created_turn", sa.Integer, nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("hired", sa.Integer, nullable=False),
        sa.Column("closed_turn", sa.Integer, nullable=True),
        sa.Column("last_activity_json", sa.Text, nullable=True),
        sa.Column("focus", sa.String(20), nullable=False),
        sa.Column("level", sa.String(40), nullable=True),
        sa.Column("hires_json", sa.Text, nullable=False),
    )
    op.create_table(
        "seat_holder",
        sa.Column("entity_id", sa.Integer, primary_key=True),
        sa.Column("seat", sa.String(40), primary_key=True),
        sa.Column("slot", sa.Integer, primary_key=True),
        sa.Column("person_id", sa.Integer, nullable=False),
        sa.Column("appointed_turn", sa.Integer, nullable=False),
    )
    op.create_table(
        "seat_authority",
        sa.Column("entity_id", sa.Integer, primary_key=True),
        sa.Column("seat", sa.String(40), primary_key=True),
        sa.Column("slot", sa.Integer, primary_key=True),
        sa.Column("enabled", sa.Boolean, nullable=False),
        sa.Column("guardrails_json", sa.Text, nullable=False),
    )
    op.create_table(
        "seat_decision",
        sa.Column("position", sa.Integer, primary_key=True),
        sa.Column("turn", sa.Integer, nullable=False),
        sa.Column("entity_id", sa.Integer, nullable=False),
        sa.Column("seat", sa.String(40), nullable=False),
        sa.Column("slot", sa.Integer, nullable=False),
        sa.Column("person_id", sa.Integer, nullable=False),
        sa.Column("action", sa.String(40), nullable=False),
        sa.Column("text", sa.Text, nullable=False),
        sa.Column("mistake", sa.Boolean, nullable=False),
    )
    op.create_table(
        "seat_pitch",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("pitch_json", sa.Text, nullable=False),
    )
    op.create_table(
        "entity_leadership",
        sa.Column("entity_id", sa.Integer, primary_key=True),
        sa.Column("committee_elected", sa.Boolean, nullable=True),
        sa.Column("committee_proposed", sa.Boolean, nullable=True),
        sa.Column("last_meeting_turn", sa.Integer, nullable=True),
    )
    op.create_table(
        "cell_level",
        sa.Column("unit_id", sa.Integer, primary_key=True),
        sa.Column("level", sa.String(20), nullable=False),
    )
    op.create_table(
        "decision_log",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("turn", sa.Integer, nullable=False, index=True),
        sa.Column("seq", sa.Integer, nullable=False),
        sa.Column("kind", sa.String(40), nullable=False),
        sa.Column("payload_json", sa.Text, nullable=False),
    )
    # Saves made before PL-M2 have their organisation's counters at sim-core's start values.
    op.execute("INSERT INTO org_counters (id, next_unit_id, next_plan_id, next_pitch_id) VALUES (1, 1, 1, 1)")


def downgrade() -> None:
    for table in TABLES:
        op.drop_table(table)

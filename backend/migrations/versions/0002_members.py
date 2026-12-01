"""Schema v2 (PL-M1a): the members (person, person_attribute, employment, reveal_state,
reveal_record).

Revision ID: 0002_members
Revises: 0001_initial
Create Date: 2026-12-01
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0002_members"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "person",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("first_name", sa.String(80), nullable=False),
        sa.Column("last_name", sa.String(80), nullable=False),
        sa.Column("birth_turn", sa.Integer, nullable=False),
        sa.Column("role", sa.String(40), nullable=False),
        sa.Column("level", sa.String(40), nullable=False),
        sa.Column("potential_ability", sa.Float, nullable=False),
        sa.Column("interests_json", sa.Text, nullable=False),
        sa.Column("work_style", sa.String(40), nullable=False),
        sa.Column("tags_json", sa.Text, nullable=False),
        sa.Column("tier", sa.String(40), nullable=True),
        sa.Column("admissions_json", sa.Text, nullable=False),
        sa.Column("city", sa.String(80), nullable=False),
        sa.Column("strain", sa.Float, nullable=False),
        sa.Column("burnout_since", sa.Integer, nullable=True),
        sa.Column("last_burnout_turn", sa.Integer, nullable=True),
        sa.Column("book_cents", sa.BigInteger, nullable=False),
        sa.Column("portability_bp", sa.Integer, nullable=True),
        sa.Column("is_founder", sa.Boolean, nullable=False),
        sa.Column("founding_member", sa.Boolean, nullable=False),
        sa.Column("background", sa.String(40), nullable=True),
        sa.Column("real", sa.Boolean, nullable=False),
    )
    op.create_table(
        "person_attribute",
        sa.Column("person_id", sa.Integer, sa.ForeignKey("person.id"), primary_key=True),
        sa.Column("kind", sa.String(20), primary_key=True),
        sa.Column("key", sa.String(40), primary_key=True),
        sa.Column("position", sa.Integer, nullable=False),
        sa.Column("value", sa.Float, nullable=False),
    )
    op.create_table(
        "employment",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("person_id", sa.Integer, sa.ForeignKey("person.id"), nullable=False, index=True),
        sa.Column(
            "entity_id", sa.Integer, sa.ForeignKey("organisation.id"), nullable=False, index=True
        ),
        sa.Column("start_turn", sa.Integer, nullable=False),
        sa.Column("end_turn", sa.Integer, nullable=True),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("end_reason", sa.String(40), nullable=True),
        sa.Column("salary_cents", sa.BigInteger, nullable=False),
    )
    op.create_table(
        "reveal_state",
        sa.Column("observer_id", sa.Integer, primary_key=True),
        sa.Column("person_id", sa.Integer, sa.ForeignKey("person.id"), primary_key=True),
        sa.Column("profile_revealed_turn", sa.Integer, nullable=True),
        sa.Column("revealed_tags_json", sa.Text, nullable=False),
    )
    op.create_table(
        "reveal_record",
        sa.Column("observer_id", sa.Integer, primary_key=True),
        sa.Column("person_id", sa.Integer, sa.ForeignKey("person.id"), primary_key=True),
        sa.Column("key", sa.String(60), primary_key=True),
        sa.Column("position", sa.Integer, nullable=False),
        sa.Column("hw", sa.Float, nullable=False),
        sa.Column("offset", sa.Float, nullable=False),
        sa.Column("last_updated_turn", sa.Integer, nullable=False),
    )


def downgrade() -> None:
    for table in ("reveal_record", "reveal_state", "employment", "person_attribute", "person"):
        op.drop_table(table)

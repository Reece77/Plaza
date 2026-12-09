"""Schema v13 (PL-M7b): wars and alliances (conflict_meta, war, alliance).

A save made before this revision is brought forward without a draw: it gains no rows, so its
conflict sub-state reads as no wars and no alliances. The revision reads no data file.

Revision ID: 0013_conflict
Revises: 0012_rivals
Create Date: 2026-12-08
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0013_conflict"
down_revision = "0012_rivals"
branch_labels = None
depends_on = None

TABLES = ("alliance", "war", "conflict_meta")


def upgrade() -> None:
    op.create_table(
        "conflict_meta",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("next_war_id", sa.Integer, nullable=False),
        sa.Column("next_alliance_id", sa.Integer, nullable=False),
        sa.Column("betrayals_json", sa.Text, nullable=False),
        sa.Column("truces_json", sa.Text, nullable=False),
        sa.Column("offers_json", sa.Text, nullable=False),
    )
    op.create_table(
        "war",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("status", sa.String(15), nullable=False),
        sa.Column("record_json", sa.Text, nullable=False),
    )
    op.create_table(
        "alliance",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("a", sa.Integer, nullable=False),
        sa.Column("b", sa.Integer, nullable=False),
        sa.Column("since_turn", sa.Integer, nullable=False),
    )


def downgrade() -> None:
    for table in TABLES:
        op.drop_table(table)

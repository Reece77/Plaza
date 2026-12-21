"""Schema v22 (PL-M11): research.

`research` holds the `research` sub-state as one record (the nodes the player and each rival
know, with the month each completed, and their projects with progress, payments and the
player's researchers). A save made before this revision gains no row and reads as nothing
researched. No draw, no data read. The `unpaid_cost.kind` column already holds any short key;
PL-M11 adds the kind `research` to it without a schema change.

Revision ID: 0022_research
Revises: 0021_leader_life
Create Date: 2026-12-20
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0022_research"
down_revision = "0021_leader_life"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "research",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("record_json", sa.Text, nullable=False),
    )


def downgrade() -> None:
    op.drop_table("research")

"""Schema v12 (PL-M7a): rival organisations (rivals_meta, rival, rival_news, rival_history).

A save made before this revision is brought forward without a draw: it gains no rows, so its
rivals sub-state reads as not yet generated. Its next rivals phase generates the five rivals
with the same keyed draws as New game (`org_gen`, key `(org_index,)` at the save's first
turn), turns PL-M6's splinter records into splinter rivals, and writes each rival's
organisation row. The revision reads no data file.

Revision ID: 0012_rivals
Revises: 0011_agency
Create Date: 2026-12-08
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0012_rivals"
down_revision = "0011_agency"
branch_labels = None
depends_on = None

TABLES = ("rival_history", "rival_news", "rival", "rivals_meta")


def upgrade() -> None:
    op.create_table(
        "rivals_meta",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("generated", sa.Boolean, nullable=False),
        sa.Column("next_id", sa.Integer, nullable=False),
        sa.Column("next_splinter", sa.Integer, nullable=False),
        sa.Column("next_move_id", sa.Integer, nullable=False),
        sa.Column("next_motion_id", sa.Integer, nullable=False),
        sa.Column("last_splinter_id", sa.Integer, nullable=False),
    )
    op.create_table(
        "rival",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("status", sa.String(15), nullable=False),
        sa.Column("record_json", sa.Text, nullable=False),
    )
    op.create_table(
        "rival_news",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("turn", sa.Integer, nullable=False, index=True),
        sa.Column("rival_id", sa.Integer, nullable=False, index=True),
        sa.Column("action", sa.String(20), nullable=False),
        sa.Column("target_kind", sa.String(15), nullable=False),
        sa.Column("target_id", sa.Integer, nullable=False),
        sa.Column("line", sa.Text, nullable=False),
    )
    op.create_table(
        "rival_history",
        sa.Column("year", sa.Integer, primary_key=True),
        sa.Column("org_id", sa.Integer, primary_key=True),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("plazas", sa.Integer, nullable=False),
        sa.Column("members_band", sa.String(20), nullable=False),
        sa.Column("products_json", sa.Text, nullable=False),
        sa.Column("wars", sa.Integer, nullable=False),
        sa.Column("alliances", sa.Integer, nullable=False),
    )


def downgrade() -> None:
    for table in TABLES:
        op.drop_table(table)

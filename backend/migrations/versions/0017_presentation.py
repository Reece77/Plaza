"""Schema v17 (PL-M9d): presentation (rival_shown, save_start).

Neither table is part of the game's state: `rival_shown` keeps each month's shown rival record
for the Statistics screen, `save_start` how the save began. A save made before this revision
gains no rows: its statistics read PL-M7a's December rival history for earlier years, and it
reads as a standard start with no token (so it earns no achievements). No draw, no data read.

Revision ID: 0017_presentation
Revises: 0016_market_quality
Create Date: 2026-12-12
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0017_presentation"
down_revision = "0016_market_quality"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "rival_shown",
        sa.Column("turn", sa.Integer, primary_key=True),
        sa.Column("rival_id", sa.Integer, primary_key=True),
        sa.Column("name", sa.String(80), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("size_band", sa.String(20), nullable=False),
        sa.Column("strength_low", sa.String(20), nullable=False),
        sa.Column("strength_high", sa.String(20), nullable=False),
        sa.Column("plazas", sa.Integer, nullable=False),
    )
    op.create_table(
        "save_start",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("start_id", sa.String(40), nullable=False),
        sa.Column("handover_turn", sa.Integer, nullable=False),
        sa.Column("seed_asked", sa.BigInteger, nullable=True),
        sa.Column("seed_used", sa.BigInteger, nullable=False),
        sa.Column("token", sa.String(40), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("save_start")
    op.drop_table("rival_shown")

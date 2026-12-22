"""Schema v23 (PL-M14): corridors.

`corridors` holds the `corridors` sub-state as one record (the regions the player has entered
with the turn of each, the flow record of every other region, and open alliance offers). A save
made before this revision gains no row; its flows start in its next month. No data read.

Revision ID: 0023_corridors
Revises: 0022_research
Create Date: 2026-12-22
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0023_corridors"
down_revision = "0022_research"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "corridors",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("record_json", sa.Text, nullable=False),
    )


def downgrade() -> None:
    op.drop_table("corridors")

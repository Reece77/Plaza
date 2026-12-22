"""Schema v25 (PL-M14b): markets abroad.

`abroad` holds the `abroad` sub-state as one record (the export markets opened, the cash
waiting in each, their sell caps, each market's price factors after 2025, and Europe's agency).
A save made before this revision gains no row and has no export market open. No data read.

Revision ID: 0025_abroad
Revises: 0024_legitimacy
Create Date: 2026-12-22
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0025_abroad"
down_revision = "0024_legitimacy"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "abroad",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("record_json", sa.Text, nullable=False),
    )


def downgrade() -> None:
    op.drop_table("abroad")

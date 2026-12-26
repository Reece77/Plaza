"""Schema v26 (PL-M15): sit-downs.

`sitdowns` holds the `sitdowns` sub-state as one record (the open sit-down with its hidden draws,
the terms that run, the waits, the last results). A save made before this revision gains no row
and has held none. No data read.

Revision ID: 0026_sitdowns
Revises: 0025_abroad
Create Date: 2026-12-26
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0026_sitdowns"
down_revision = "0025_abroad"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "sitdowns",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("record_json", sa.Text, nullable=False),
    )


def downgrade() -> None:
    op.drop_table("sitdowns")

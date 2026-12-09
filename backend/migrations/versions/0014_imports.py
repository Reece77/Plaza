"""Schema v14 (PL-M7c): imports (imports_meta, producer, import_consignment, import_result).

A save made before this revision is brought forward without a draw: it gains no rows, so its
imports sub-state reads as not started, and its first imports phase draws the producers with
New game's draws. The revision reads no data file.

Revision ID: 0014_imports
Revises: 0013_conflict
Create Date: 2026-12-09
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0014_imports"
down_revision = "0013_conflict"
branch_labels = None
depends_on = None

TABLES = ("import_result", "import_consignment", "producer", "imports_meta")


def upgrade() -> None:
    op.create_table(
        "imports_meta",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("started", sa.Boolean, nullable=False),
        sa.Column("offers_json", sa.Text, nullable=False),
        sa.Column("payables_json", sa.Text, nullable=False),
        sa.Column("stock_json", sa.Text, nullable=False),
        sa.Column("month_json", sa.Text, nullable=False),
    )
    for table in ("producer", "import_consignment", "import_result"):
        op.create_table(
            table,
            sa.Column("id", sa.Integer, primary_key=True),
            sa.Column("record_json", sa.Text, nullable=False),
        )


def downgrade() -> None:
    for table in TABLES:
        op.drop_table(table)

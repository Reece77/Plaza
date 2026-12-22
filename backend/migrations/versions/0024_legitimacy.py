"""Schema v24 (PL-M19): the legitimacy exit.

`legitimacy` holds the `legitimacy` sub-state as one record (the lawful group's businesses with
their clean clocks and levels, the exit's review and past attempts, and the yearly marks the
traceable share is read from). A save made before this revision gains no row and reads as no
group founded. No draw, no data read.

Revision ID: 0024_legitimacy
Revises: 0023_corridors
Create Date: 2026-12-22
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0024_legitimacy"
down_revision = "0023_corridors"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "legitimacy",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("record_json", sa.Text, nullable=False),
    )


def downgrade() -> None:
    op.drop_table("legitimacy")

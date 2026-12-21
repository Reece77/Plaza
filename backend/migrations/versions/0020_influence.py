"""Schema v20 (PL-M16): influence and corruption.

- `influence`: Plaza's `influence` sub-state (reach lines, the month's relief, exposures) as
  one row of sim-core's canonical encoding (SC-0003), written whole when it changes, as
  PL-M17's `automation` row is. A save made before this revision has no row and reads as no
  reach bought.

Revision ID: 0020_influence
Revises: 0019_rule_fixes
Create Date: 2026-12-20
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0020_influence"
down_revision = "0019_rule_fixes"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "influence",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("record_json", sa.Text, nullable=False),
    )


def downgrade() -> None:
    op.drop_table("influence")

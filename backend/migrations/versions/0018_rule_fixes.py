"""Schema v18 (PL-M10c): v1 rule fixes.

- `unpaid_cost`: the month's costs a phase did not pay for want of dirty cash (`Books.unpaid`,
  ADR PL-0003 amended). Not owed; kept for Explain and the report. A save made before this
  revision has none.

Revision ID: 0018_rule_fixes
Revises: 0017_presentation
Create Date: 2026-12-19
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0018_rule_fixes"
down_revision = "0017_presentation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "unpaid_cost",
        sa.Column("kind", sa.String(20), primary_key=True),
        sa.Column("target", sa.Integer, primary_key=True),
        sa.Column("turn", sa.Integer, nullable=False),
        sa.Column("cents", sa.BigInteger, nullable=False),
    )


def downgrade() -> None:
    op.drop_table("unpaid_cost")

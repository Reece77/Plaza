"""Schema v18 (PL-M10c): v1 rule fixes.

- `unpaid_cost`: the month's costs a phase did not pay for want of dirty cash (`Books.unpaid`,
  ADR PL-0020 section 2). Not owed; kept for Explain and the report. A save made before this
  revision has none.
- `stock.cost_cents`: each product's mean cost a lot (ADR PL-0020 section 4). A save made
  before this revision starts at 0; lots made or imported later bring it up.
- `colleague_pair`: two members who work together and their relationship (sim-core's
  `ColleaguePair`; ADR PL-0020 section 6). A save made before this revision has none; pairs
  form in its next month.
- `plaza_holder.relationship_label`: the label the council's last step read for the holder's
  pair with the leader ("" before this revision: Explain then names the loyalty, as before).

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
    with op.batch_alter_table("stock") as batch:
        batch.add_column(
            sa.Column("cost_cents", sa.BigInteger, nullable=False, server_default="0")
        )
    op.create_table(
        "colleague_pair",
        sa.Column("a", sa.Integer, primary_key=True),
        sa.Column("b", sa.Integer, primary_key=True),
        sa.Column("value", sa.Float, nullable=False),
        sa.Column("start", sa.Float, nullable=False),
        sa.Column("since_turn", sa.Integer, nullable=False),
    )
    with op.batch_alter_table("plaza_holder") as batch:
        batch.add_column(
            sa.Column("relationship_label", sa.String(10), nullable=False, server_default="")
        )


def downgrade() -> None:
    with op.batch_alter_table("plaza_holder") as batch:
        batch.drop_column("relationship_label")
    op.drop_table("colleague_pair")
    with op.batch_alter_table("stock") as batch:
        batch.drop_column("cost_cents")
    op.drop_table("unpaid_cost")

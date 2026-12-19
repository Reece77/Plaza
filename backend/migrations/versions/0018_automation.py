"""Schema v18 (PL-M17): automation, holiday, holiday_summary; `turn_log.in_digest`.

`automation` holds the `automation` sub-state as one record (areas, owners, limits, proposals,
the digest's months and the owners' records). `holiday` and `holiday_summary` are not game
state: a Holiday in progress and the "While you were away" summaries. A save made before this
revision gains no rows and reads as nothing automated and no holiday. `turn_log.in_digest` marks
a line an area's owner caused (sim-core's `LogItem.in_digest`): the inbox shows it in the digest,
not among the month's lines; older lines read false. No draw, no data read.

Revision ID: 0018_automation
Revises: 0017_presentation
Create Date: 2026-12-19
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0018_automation"
down_revision = "0017_presentation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("turn_log") as batch:
        batch.add_column(
            sa.Column("in_digest", sa.Boolean, nullable=False, server_default=sa.false())
        )
    op.create_table(
        "automation",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("record_json", sa.Text, nullable=False),
    )
    op.create_table(
        "holiday",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("active", sa.Boolean, nullable=False),
        sa.Column("start_turn", sa.Integer, nullable=False),
        sa.Column("until_turn", sa.Integer, nullable=False),
        sa.Column("stop_severity", sa.String(10), nullable=False),
        sa.Column("stop_for_approvals", sa.Boolean, nullable=False),
        sa.Column("stop_for_council", sa.Boolean, nullable=False),
        sa.Column("stop_requested", sa.Boolean, nullable=False),
        sa.Column("cash_warned", sa.Boolean, nullable=False),
        sa.Column("start_json", sa.Text, nullable=False),
        sa.Column("reason", sa.String(20), nullable=False),
    )
    op.create_table(
        "holiday_summary",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("turn", sa.Integer, nullable=False, index=True),
        sa.Column("body_json", sa.Text, nullable=False),
    )


def downgrade() -> None:
    op.drop_table("holiday_summary")
    op.drop_table("holiday")
    op.drop_table("automation")
    with op.batch_alter_table("turn_log") as batch:
        batch.drop_column("in_digest")

"""Schema v10 (PL-M5a): heat (heat_meta, heat_record, heat_part) and the front's dirty
purchase (front.dirty_paid_cents).

A save made before this revision is brought forward without a draw: it gains a heat row not
yet started and no records, and its fronts a dirty purchase of 0 (a front bought before heat
existed adds no heat). The first heat phase after the migration makes a record at 0 for every
member, site and open route and the press, and takes its marks (the leader's account, the
plazas contested) without adding heat for them. The revision reads no data file.

Revision ID: 0010_heat
Revises: 0009_council
Create Date: 2026-12-05
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0010_heat"
down_revision = "0009_council"
branch_labels = None
depends_on = None

NEVER = -1
TABLES = ("heat_part", "heat_record", "heat_meta")


def upgrade() -> None:
    op.create_table(
        "heat_meta",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("org_bp", sa.Integer, nullable=False),
        sa.Column("org_prev_bp", sa.Integer, nullable=False),
        sa.Column("org_mean_bp", sa.Integer, nullable=False),
        sa.Column("leader_mark_cents", sa.BigInteger, nullable=False),
        sa.Column("sitdowns_seen", sa.Integer, nullable=False),
        sa.Column("contested_seen_json", sa.Text, nullable=False),
        sa.Column("last_turn", sa.Integer, nullable=False),
        sa.Column("started", sa.Boolean, nullable=False),
    )
    op.create_table(
        "heat_record",
        sa.Column("level", sa.String(10), primary_key=True),
        sa.Column("target_id", sa.Integer, primary_key=True),
        sa.Column("prev_bp", sa.Integer, nullable=False),
        sa.Column("mean_bp", sa.Integer, nullable=False),
        sa.Column("last_turn", sa.Integer, nullable=False),
    )
    op.create_table(
        "heat_part",
        sa.Column("level", sa.String(10), primary_key=True),
        sa.Column("target_id", sa.Integer, primary_key=True),
        sa.Column("source", sa.String(20), primary_key=True),
        sa.Column("bp", sa.Integer, nullable=False),
        sa.Column("added_bp", sa.Integer, nullable=False),
    )
    with op.batch_alter_table("front") as batch:
        batch.add_column(
            sa.Column("dirty_paid_cents", sa.BigInteger, nullable=False, server_default="0")
        )
    _bring_forward()


def _bring_forward() -> None:
    conn = op.get_bind()
    meta = conn.execute(sa.text("SELECT current_turn FROM save_meta")).first()
    if meta is None:
        return  # a new save: the game writes its own heat
    conn.execute(
        sa.text(
            "INSERT INTO heat_meta (id, org_bp, org_prev_bp, org_mean_bp, leader_mark_cents,"
            " sitdowns_seen, contested_seen_json, last_turn, started)"
            " VALUES (1, 0, 0, 0, 0, 0, '[]', :never, 0)"
        ),
        {"never": NEVER},
    )


def downgrade() -> None:
    with op.batch_alter_table("front") as batch:
        batch.drop_column("dirty_paid_cents")
    for table in TABLES:
        op.drop_table(table)

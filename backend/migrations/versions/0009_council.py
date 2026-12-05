"""Schema v9 (PL-M6): the council (council_meta, plaza_holder, holder_month, council_motion,
motion_seat, council_challenge, splinter, work_plaza, former_holder).

A save made before this revision is brought forward without a draw: it gains a council row
not yet started and no holders; the first council phase (or council action) after the
migration starts it with the balance's rule and mandate (`plaza.sim.council.ensure_council`).
The revision reads no data file.

Revision ID: 0009_council
Revises: 0008_logistics
Create Date: 2026-12-05
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0009_council"
down_revision = "0008_logistics"
branch_labels = None
depends_on = None

NEVER = -1
TABLES = (
    "former_holder",
    "work_plaza",
    "splinter",
    "council_challenge",
    "motion_seat",
    "council_motion",
    "holder_month",
    "plaza_holder",
    "council_meta",
)


def upgrade() -> None:
    op.create_table(
        "council_meta",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("started", sa.Boolean, nullable=False),
        sa.Column("rate_bp", sa.Integer, nullable=False),
        sa.Column("rate_set_turn", sa.Integer, nullable=False),
        sa.Column("mandate", sa.Integer, nullable=False),
        sa.Column("mandate_year", sa.Integer, nullable=False),
        sa.Column("claims_year", sa.Integer, nullable=False),
        sa.Column("claims", sa.Integer, nullable=False),
        sa.Column("months_low", sa.Integer, nullable=False),
        sa.Column("standing", sa.String(20), nullable=False),
        sa.Column("leader_id", sa.Integer, nullable=False),
        sa.Column("purse_cents", sa.BigInteger, nullable=False),
        sa.Column("sitdowns_used", sa.Integer, nullable=False),
        sa.Column("next_motion_id", sa.Integer, nullable=False),
        sa.Column("next_challenge_id", sa.Integer, nullable=False),
        sa.Column("next_splinter_id", sa.Integer, nullable=False),
        sa.Column("game_over", sa.String(20), nullable=False),
    )
    op.create_table(
        "plaza_holder",
        sa.Column("plaza_id", sa.Integer, primary_key=True),
        sa.Column("person_id", sa.Integer, nullable=False),
        sa.Column("since_turn", sa.Integer, nullable=False),
        sa.Column("confidence", sa.Float, nullable=False),
        sa.Column("seated", sa.Boolean, nullable=False),
        sa.Column("weight", sa.Integer, nullable=False),
        sa.Column("last_turn", sa.Integer, nullable=False),
        sa.Column("last_before", sa.Float, nullable=False),
        sa.Column("last_target", sa.Float, nullable=False),
        sa.Column("last_after", sa.Float, nullable=False),
        sa.Column("t_earnings", sa.Float, nullable=False),
        sa.Column("t_fairness", sa.Float, nullable=False),
        sa.Column("t_losses", sa.Float, nullable=False),
        sa.Column("t_relationship", sa.Float, nullable=False),
        sa.Column("t_appointed", sa.Float, nullable=False),
        sa.Column("t_heat", sa.Float, nullable=False),
        sa.Column("t_background", sa.Float, nullable=False),
        sa.Column("share_12_cents", sa.BigInteger, nullable=False),
        sa.Column("expected_12_cents", sa.BigInteger, nullable=False),
        sa.Column("months_counted", sa.Integer, nullable=False),
        sa.Column("lost_12", sa.Integer, nullable=False),
        sa.Column("owed", sa.Integer, nullable=False),
        sa.Column("loyalty_lo", sa.Integer, nullable=False),
        sa.Column("loyalty_hi", sa.Integer, nullable=False),
        sa.Column("earnings_cents", sa.BigInteger, nullable=False),
        sa.Column("share_cents", sa.BigInteger, nullable=False),
        sa.Column("tribute_cents", sa.BigInteger, nullable=False),
        sa.Column("rate_bp", sa.Integer, nullable=False),
    )
    op.create_table(
        "holder_month",
        sa.Column("person_id", sa.Integer, primary_key=True),
        sa.Column("turn", sa.Integer, primary_key=True),
        sa.Column("plaza_id", sa.Integer, nullable=False),
        sa.Column("earnings_cents", sa.BigInteger, nullable=False),
        sa.Column("share_cents", sa.BigInteger, nullable=False),
        sa.Column("lost", sa.Integer, nullable=False),
    )
    op.create_table(
        "council_motion",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("kind", sa.String(20), nullable=False),
        sa.Column("opened_turn", sa.Integer, nullable=False),
        sa.Column("proposal", sa.Integer, nullable=False),
        sa.Column("standing", sa.Integer, nullable=False),
        sa.Column("threshold_bp", sa.Integer, nullable=False),
        sa.Column("subject_id", sa.Integer, nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("yes_weight", sa.Integer, nullable=False),
        sa.Column("no_weight", sa.Integer, nullable=False),
        sa.Column("resolved_turn", sa.Integer, nullable=False),
    )
    op.create_table(
        "motion_seat",
        sa.Column("motion_id", sa.Integer, primary_key=True),
        sa.Column("person_id", sa.Integer, primary_key=True),
        sa.Column("weight", sa.Integer, nullable=False),
        sa.Column("paid", sa.Boolean, nullable=False),
        sa.Column("sitdown", sa.Boolean, nullable=False),
        sa.Column("fixed", sa.Integer, nullable=False),
        sa.Column("vote", sa.Integer, nullable=False),
        sa.Column("noise", sa.Float, nullable=False),
    )
    op.create_table(
        "council_challenge",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("challenger_id", sa.Integer, nullable=False),
        sa.Column("plaza_id", sa.Integer, nullable=False),
        sa.Column("opened_turn", sa.Integer, nullable=False),
        sa.Column("motion_id", sa.Integer, nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("resolved_turn", sa.Integer, nullable=False),
        sa.Column("split_chance_bp", sa.Integer, nullable=False),
    )
    op.create_table(
        "splinter",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("leader_id", sa.Integer, nullable=False),
        sa.Column("plaza_id", sa.Integer, nullable=False),
        sa.Column("members", sa.Integer, nullable=False),
        sa.Column("split_turn", sa.Integer, nullable=False),
        sa.Column("challenge_id", sa.Integer, nullable=False),
    )
    op.create_table(
        "work_plaza",
        sa.Column("person_id", sa.Integer, primary_key=True),
        sa.Column("plaza_id", sa.Integer, nullable=False),
    )
    op.create_table(
        "former_holder",
        sa.Column("person_id", sa.Integer, primary_key=True),
        sa.Column("confidence", sa.Float, nullable=False),
    )
    _bring_forward()


def _bring_forward() -> None:
    conn = op.get_bind()
    meta = conn.execute(sa.text("SELECT current_turn FROM save_meta")).first()
    if meta is None:
        return  # a new save: the game writes its own council
    conn.execute(
        sa.text(
            "INSERT INTO council_meta (id, started, rate_bp, rate_set_turn, mandate,"
            " mandate_year, claims_year, claims, months_low, standing, leader_id, purse_cents,"
            " sitdowns_used, next_motion_id, next_challenge_id, next_splinter_id, game_over)"
            " VALUES (1, 0, 0, :never, 0, 0, 0, 0, 0, 'leader', 0, 0, 0, 1, 1, 1, '')"
        ),
        {"never": NEVER},
    )


def downgrade() -> None:
    for table in TABLES:
        op.drop_table(table)

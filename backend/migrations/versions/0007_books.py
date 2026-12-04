"""Schema v7 (PL-M4): the books (books_meta, front, financier, loan, pay_owed, court_record).

A save made before this revision is brought forward without a draw: it gains an empty books
row and no fronts, financiers or loans (the Accountant's starting front is New game's only).
The first month played after the migration generates the financiers exactly as New game does
(drawn at the turn before the first month, whatever the save's turn;
`plaza.sim.books_month.ensure_books`). The revision reads no data file.

Revision ID: 0007_books
Revises: 0006_supply
Create Date: 2026-12-04
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0007_books"
down_revision = "0006_supply"
branch_labels = None
depends_on = None

NEVER = -1


def upgrade() -> None:
    op.create_table(
        "books_meta",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("next_front_id", sa.Integer, nullable=False),
        sa.Column("next_loan_id", sa.Integer, nullable=False),
        sa.Column("last_theft_turn", sa.Integer, nullable=False),
        sa.Column("last_theft_chance_bp", sa.Integer, nullable=False),
        sa.Column("last_theft_cents", sa.BigInteger, nullable=False),
        sa.Column("cost_mark_cents", sa.BigInteger, nullable=False),
        sa.Column("last_month_costs_cents", sa.BigInteger, nullable=False),
    )
    op.create_table(
        "front",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("type", sa.String(20), nullable=False),
        sa.Column("plaza_id", sa.Integer, nullable=False),
        sa.Column("opened_turn", sa.Integer, nullable=False),
        sa.Column("book_value_cents", sa.BigInteger, nullable=False),
        sa.Column("planned_cents", sa.BigInteger, nullable=False),
        sa.Column("exposure_bp", sa.Integer, nullable=False),
        sa.Column("frozen_until", sa.Integer, nullable=False),
        sa.Column("last_turn", sa.Integer, nullable=False),
        sa.Column("last_revenue_cents", sa.BigInteger, nullable=False),
        sa.Column("last_revenue_noise_bp", sa.Integer, nullable=False),
        sa.Column("last_costs_cents", sa.BigInteger, nullable=False),
        sa.Column("last_plausible_cents", sa.BigInteger, nullable=False),
        sa.Column("last_ceiling_cents", sa.BigInteger, nullable=False),
        sa.Column("last_available_cents", sa.BigInteger, nullable=False),
        sa.Column("last_taken_cents", sa.BigInteger, nullable=False),
        sa.Column("last_fee_cents", sa.BigInteger, nullable=False),
        sa.Column("last_leakage_cents", sa.BigInteger, nullable=False),
        sa.Column("last_arrived_cents", sa.BigInteger, nullable=False),
        sa.Column("last_exposure_delta_bp", sa.Integer, nullable=False),
        sa.Column("last_audit_chance_bp", sa.Integer, nullable=False),
        sa.Column("last_audited", sa.Boolean, nullable=False),
        sa.Column("last_penalty_cents", sa.BigInteger, nullable=False),
    )
    op.create_table(
        "financier",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("name", sa.String(80), nullable=False),
        sa.Column("rate_bp", sa.Integer, nullable=False),
        sa.Column("limit_cents", sa.BigInteger, nullable=False),
        sa.Column("term_months", sa.Integer, nullable=False),
        sa.Column("patience", sa.Integer, nullable=False),
        sa.Column("loans_made", sa.Integer, nullable=False),
        sa.Column("loans_repaid", sa.Integer, nullable=False),
        sa.Column("missed", sa.Integer, nullable=False),
        sa.Column("defaults", sa.Integer, nullable=False),
        sa.Column("last_default_turn", sa.Integer, nullable=False),
    )
    op.create_table(
        "loan",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("financier_id", sa.Integer, nullable=False),
        sa.Column("opened_turn", sa.Integer, nullable=False),
        sa.Column("principal_cents", sa.BigInteger, nullable=False),
        sa.Column("outstanding_cents", sa.BigInteger, nullable=False),
        sa.Column("principal_share_cents", sa.BigInteger, nullable=False),
        sa.Column("months_left", sa.Integer, nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("missed_in_row", sa.Integer, nullable=False),
        sa.Column("last_turn", sa.Integer, nullable=False),
        sa.Column("last_interest_cents", sa.BigInteger, nullable=False),
        sa.Column("last_principal_cents", sa.BigInteger, nullable=False),
        sa.Column("last_missed", sa.Boolean, nullable=False),
    )
    op.create_table(
        "pay_owed",
        sa.Column("person_id", sa.Integer, primary_key=True),
        sa.Column("owed_cents", sa.BigInteger, nullable=False),
        sa.Column("months_owed", sa.Integer, nullable=False),
    )
    op.create_table(
        "court_record",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("turn", sa.Integer, nullable=False),
        sa.Column("kind", sa.String(20), nullable=False),
        sa.Column("target", sa.Integer, nullable=False),
        sa.Column("amount_cents", sa.BigInteger, nullable=False),
    )
    _bring_forward()


def _bring_forward() -> None:
    conn = op.get_bind()
    meta = conn.execute(sa.text("SELECT current_turn FROM save_meta")).first()
    if meta is None:
        return  # a new save: the game writes its own books
    conn.execute(
        sa.text(
            "INSERT INTO books_meta (id, next_front_id, next_loan_id, last_theft_turn,"
            " last_theft_chance_bp, last_theft_cents, cost_mark_cents, last_month_costs_cents)"
            " VALUES (1, 1, 1, :never, 0, 0, 0, 0)"
        ),
        {"never": NEVER},
    )


def downgrade() -> None:
    for table in ("court_record", "pay_owed", "loan", "financier", "front", "books_meta"):
        op.drop_table(table)

"""Schema v11 (PL-M5b): the agency (agency_meta, agency_capability, agency_shock,
agency_target) and enforcement (enforcement_meta, enforcement_case, enforcement_intel,
enforcement_informant, enforcement_suspicion, enforcement_hold).

A save made before this revision is brought forward without a draw: it gains an agency and an
enforcement row not yet started and no other rows. The first agency phase after the migration
starts the agency at its data's levels and applies the shocks already dated (once each,
recorded), without opening a case before its first December. The revision reads no data file.

Revision ID: 0011_agency
Revises: 0010_heat
Create Date: 2026-12-05
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0011_agency"
down_revision = "0010_heat"
branch_labels = None
depends_on = None

NEVER = -1
TABLES = (
    "enforcement_hold",
    "enforcement_suspicion",
    "enforcement_informant",
    "enforcement_intel",
    "enforcement_case",
    "enforcement_meta",
    "agency_target",
    "agency_shock",
    "agency_capability",
    "agency_meta",
)


def upgrade() -> None:
    op.create_table(
        "agency_meta",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("agency_id", sa.Integer, nullable=False),
        sa.Column("budget_c", sa.Integer, nullable=False),
        sa.Column("budget_prev_c", sa.Integer, nullable=False),
        sa.Column("pressure_bp", sa.Integer, nullable=False),
        sa.Column("pressure_prev_bp", sa.Integer, nullable=False),
        sa.Column("priorities_json", sa.Text, nullable=False),
        sa.Column("era", sa.String(20), nullable=False),
        sa.Column("targets_year", sa.Integer, nullable=False),
        sa.Column("last_turn", sa.Integer, nullable=False),
        sa.Column("started", sa.Boolean, nullable=False),
    )
    op.create_table(
        "agency_capability",
        sa.Column("key", sa.String(30), primary_key=True),
        sa.Column("level", sa.Integer, nullable=False),
        sa.Column("points", sa.Integer, nullable=False),
    )
    op.create_table(
        "agency_shock",
        sa.Column("shock_id", sa.String(60), primary_key=True),
        sa.Column("seq", sa.Integer, nullable=False),
        sa.Column("turn", sa.Integer, nullable=False),
    )
    op.create_table(
        "agency_target",
        sa.Column("kind", sa.String(15), primary_key=True),
        sa.Column("target_id", sa.Integer, primary_key=True),
        sa.Column("attention", sa.Integer, nullable=False),
        sa.Column("case_id", sa.Integer, nullable=True),
        sa.Column("utility_bp", sa.Integer, nullable=False),
        sa.Column("terms_json", sa.Text, nullable=False),
    )
    op.create_table(
        "enforcement_meta",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("next_case_id", sa.Integer, nullable=False),
        sa.Column("revealed_json", sa.Text, nullable=False),
        sa.Column("cut_out_json", sa.Text, nullable=False),
        sa.Column("custody_case", sa.Integer, nullable=True),
        sa.Column("custody_since", sa.Integer, nullable=False),
        sa.Column("started", sa.Boolean, nullable=False),
    )
    op.create_table(
        "enforcement_case",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("kind", sa.String(15), nullable=False),
        sa.Column("entity_id", sa.Integer, nullable=False),
        sa.Column("subject_id", sa.Integer, nullable=False),
        sa.Column("opened_turn", sa.Integer, nullable=False),
        sa.Column("stage_index", sa.Integer, nullable=False),
        sa.Column("stage_until", sa.Integer, nullable=False),
        sa.Column("shown_low_bp", sa.Integer, nullable=False),
        sa.Column("shown_high_bp", sa.Integer, nullable=False),
        sa.Column("true_odds_bp", sa.Integer, nullable=False),
        sa.Column("responses_json", sa.Text, nullable=False),
        sa.Column("outcome", sa.String(15), nullable=True),
        sa.Column("closed_turn", sa.Integer, nullable=True),
        sa.Column("discovered_turn", sa.Integer, nullable=False),
        sa.Column("action_turn", sa.Integer, nullable=False),
        sa.Column("leader_named", sa.Boolean, nullable=False),
        sa.Column("applied", sa.Boolean, nullable=False),
        sa.Column("arrested_json", sa.Text, nullable=False),
        sa.Column("fed_by_json", sa.Text, nullable=False),
    )
    op.create_table(
        "enforcement_intel",
        sa.Column("kind", sa.String(15), primary_key=True),
        sa.Column("target_id", sa.Integer, primary_key=True),
        sa.Column("bp", sa.Integer, nullable=False),
    )
    op.create_table(
        "enforcement_informant",
        sa.Column("person_id", sa.Integer, primary_key=True),
        sa.Column("flipped_turn", sa.Integer, nullable=False),
    )
    op.create_table(
        "enforcement_suspicion",
        sa.Column("person_id", sa.Integer, primary_key=True),
        sa.Column("turn", sa.Integer, nullable=False),
        sa.Column("low", sa.Integer, nullable=False),
        sa.Column("high", sa.Integer, nullable=False),
    )
    op.create_table(
        "enforcement_hold",
        sa.Column("hold", sa.String(15), primary_key=True),
        sa.Column("target_id", sa.Integer, primary_key=True),
        sa.Column("until_turn", sa.Integer, nullable=False),
    )
    _bring_forward()


def _bring_forward() -> None:
    conn = op.get_bind()
    meta = conn.execute(sa.text("SELECT current_turn FROM save_meta")).first()
    if meta is None:
        return  # a new save: the game writes its own agency
    conn.execute(
        sa.text(
            "INSERT INTO agency_meta (id, agency_id, budget_c, budget_prev_c, pressure_bp,"
            " pressure_prev_bp, priorities_json, era, targets_year, last_turn, started)"
            " VALUES (1, 1, 0, 0, 0, 0, '[]', '', 0, :never, 0)"
        ),
        {"never": NEVER},
    )
    conn.execute(
        sa.text(
            "INSERT INTO enforcement_meta (id, next_case_id, revealed_json, cut_out_json,"
            " custody_case, custody_since, started) VALUES (1, 1, '[]', '[]', NULL, :never, 0)"
        ),
        {"never": NEVER},
    )


def downgrade() -> None:
    for table in TABLES:
        op.drop_table(table)

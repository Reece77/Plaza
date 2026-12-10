"""Schema v16 (PL-M7d): cut and quality (quality_meta, quality_brand, quality_sale,
quality_harm).

A save made before this revision is brought forward without a draw: it gains no rows, so every
cut reads as none, every reputation starts at its data's start value when first needed and
harm reads as 0. The revision reads no data file.

Revision ID: 0016_market_quality
Revises: 0015_imports
Create Date: 2026-12-09
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0016_market_quality"
down_revision = "0015_imports"
branch_labels = None
depends_on = None

TABLES = ("quality_harm", "quality_sale", "quality_brand", "quality_meta")


def upgrade() -> None:
    op.create_table(
        "quality_meta",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("started", sa.Boolean, nullable=False),
        sa.Column("record_json", sa.Text, nullable=False),
    )
    op.create_table(
        "quality_brand",
        sa.Column("owner_id", sa.Integer, primary_key=True),
        sa.Column("market_id", sa.Integer, primary_key=True),
        sa.Column("product", sa.String(40), primary_key=True),
        sa.Column("record_json", sa.Text, nullable=False),
    )
    op.create_table(
        "quality_sale",
        sa.Column("market_id", sa.Integer, primary_key=True),
        sa.Column("product", sa.String(40), primary_key=True),
        sa.Column("record_json", sa.Text, nullable=False),
    )
    op.create_table(
        "quality_harm",
        sa.Column("market_id", sa.Integer, primary_key=True),
        sa.Column("record_json", sa.Text, nullable=False),
    )


def downgrade() -> None:
    for name in TABLES:
        op.drop_table(name)

"""Schema v7 (PL-M3c): logistics (logistics_meta, open_route, consignment, shipment_result,
market_stock).

A save made before this revision is brought forward without a draw and without a row: with no
`logistics_meta` row it loads with no routes and the start route not yet opened, and its first
month played opens the start route exactly as New game does (`plaza.sim.logistics.
ensure_logistics`). Its home stock stays where it is; the market stock starts empty.

Revision ID: 0007_logistics
Revises: 0006_supply
Create Date: 2026-12-04
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0007_logistics"
down_revision = "0006_supply"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "logistics_meta",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("next_shipment_id", sa.Integer, nullable=False),
        sa.Column("started", sa.Boolean, nullable=False),
        sa.Column("ever_cash_home", sa.Boolean, nullable=False),
        sa.Column("month_turn", sa.Integer, nullable=False),
        sa.Column("lots_shipped", sa.BigInteger, nullable=False),
        sa.Column("lots_lost", sa.BigInteger, nullable=False),
        sa.Column("named", sa.Integer, nullable=False),
        sa.Column("cash_home_cents", sa.BigInteger, nullable=False),
        sa.Column("cash_lost_cents", sa.BigInteger, nullable=False),
        sa.Column("cost_cents", sa.BigInteger, nullable=False),
        sa.Column("stage", sa.Integer, nullable=False),
        sa.Column("by_product_json", sa.Text, nullable=False),
    )
    op.create_table(
        "open_route",
        sa.Column("route_id", sa.Integer, primary_key=True),
        sa.Column("crew_unit_id", sa.Integer, nullable=True),
        sa.Column("loads_json", sa.Text, nullable=False),
        sa.Column("cash", sa.Boolean, nullable=False),
        sa.Column("opened_turn", sa.Integer, nullable=False),
        sa.Column("last_turn", sa.Integer, nullable=False),
        sa.Column("last_crew_weight_c", sa.Integer, nullable=False),
        sa.Column("last_crew_bp", sa.Integer, nullable=False),
        sa.Column("last_coordination_bp", sa.Integer, nullable=False),
        sa.Column("last_capacity_lots", sa.Integer, nullable=False),
        sa.Column("last_cash_capacity_cents", sa.BigInteger, nullable=False),
        sa.Column("last_lots", sa.Integer, nullable=False),
        sa.Column("last_lost_lots", sa.Integer, nullable=False),
        sa.Column("last_cash_cents", sa.BigInteger, nullable=False),
        sa.Column("last_haul_cents", sa.BigInteger, nullable=False),
        sa.Column("last_toll_cents", sa.BigInteger, nullable=False),
        sa.Column("last_cash_cost_cents", sa.BigInteger, nullable=False),
        sa.Column("last_transit_months", sa.Integer, nullable=False),
        sa.Column("last_risk_bp", sa.Integer, nullable=False),
    )
    op.create_table(
        "consignment",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("route_id", sa.Integer, nullable=False),
        sa.Column("kind", sa.String(10), nullable=False),
        sa.Column("product", sa.String(30), nullable=False),
        sa.Column("lots", sa.BigInteger, nullable=False),
        sa.Column("quality_bp", sa.Integer, nullable=False),
        sa.Column("cents", sa.BigInteger, nullable=False),
        sa.Column("departed_turn", sa.Integer, nullable=False),
        sa.Column("due_turn", sa.Integer, nullable=False),
        sa.Column("named", sa.Boolean, nullable=False),
        sa.Column("crew_unit_id", sa.Integer, nullable=False),
        sa.Column("crew_weight_c", sa.Integer, nullable=False),
        sa.Column("crew_bp", sa.Integer, nullable=False),
        sa.Column("value_cents", sa.BigInteger, nullable=False),
        sa.Column("outcome", sa.String(20), nullable=False),
        sa.Column("loss_share_bp", sa.Integer, nullable=False),
        sa.Column("delayed", sa.Boolean, nullable=False),
    )
    op.create_table(
        "shipment_result",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("route_id", sa.Integer, nullable=False),
        sa.Column("kind", sa.String(10), nullable=False),
        sa.Column("product", sa.String(30), nullable=False),
        sa.Column("lots", sa.BigInteger, nullable=False),
        sa.Column("cents", sa.BigInteger, nullable=False),
        sa.Column("departed_turn", sa.Integer, nullable=False),
        sa.Column("resolved_turn", sa.Integer, nullable=False),
        sa.Column("outcome", sa.String(20), nullable=False),
        sa.Column("lost_lots", sa.BigInteger, nullable=False),
        sa.Column("lost_cents", sa.BigInteger, nullable=False),
        sa.Column("crew_unit_id", sa.Integer, nullable=False),
        sa.Column("value_cents", sa.BigInteger, nullable=False),
    )
    op.create_table(
        "market_stock",
        sa.Column("market_id", sa.Integer, primary_key=True),
        sa.Column("product", sa.String(30), primary_key=True),
        sa.Column("lots", sa.BigInteger, nullable=False),
        sa.Column("quality_bp", sa.Integer, nullable=False),
    )


def downgrade() -> None:
    for table in (
        "market_stock",
        "shipment_result",
        "consignment",
        "open_route",
        "logistics_meta",
    ):
        op.drop_table(table)

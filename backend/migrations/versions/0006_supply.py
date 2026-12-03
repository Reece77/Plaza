"""Schema v6 (PL-M3b): supply (supply_meta, site, supplier, stock, market_month, sell_cap).

A save made before this revision is brought forward without a draw: it gains the starting site
of PL-M3b's New game (a makeshift cannabis field in the home plaza under field cultivation,
worked by the root; a small lab for the producer background) and no suppliers. The first
month played after the migration generates the suppliers exactly as New game does (they are
drawn at the turn before the first month, whatever the save's turn) and gives the site its
default suppliers (`plaza.sim.supply.ensure_suppliers`). The start values are written here as
they stood at PL-M3b, so the revision reads no data file.

Revision ID: 0006_supply
Revises: 0005_territory
Create Date: 2026-12-03
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0006_supply"
down_revision = "0005_territory"
branch_labels = None
depends_on = None

START_KIND = "field"
START_TIER = "makeshift"
BACKGROUND_TIER = {"producer": "small_lab"}
START_PRODUCT = "cannabis"
START_FAMILY = "field_cultivation"
ROOT_CREW = 0
FULL_PLAN = 100


def upgrade() -> None:
    op.create_table(
        "supply_meta",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("next_site_id", sa.Integer, nullable=False),
    )
    op.create_table(
        "site",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("plaza_id", sa.Integer, nullable=False),
        sa.Column("kind", sa.String(20), nullable=False),
        sa.Column("tier", sa.String(30), nullable=False),
        sa.Column("product", sa.String(30), nullable=False),
        sa.Column("family", sa.String(40), nullable=False),
        sa.Column("crew_unit_id", sa.Integer, nullable=True),
        sa.Column("plan_pct", sa.Integer, nullable=False),
        sa.Column("suppliers_json", sa.Text, nullable=False),
        sa.Column("opened_turn", sa.Integer, nullable=False),
        sa.Column("book_value_cents", sa.BigInteger, nullable=False),
        sa.Column("last_turn", sa.Integer, nullable=False),
        sa.Column("last_crew_weight_c", sa.Integer, nullable=False),
        sa.Column("last_crew_bp", sa.Integer, nullable=False),
        sa.Column("last_coordination_bp", sa.Integer, nullable=False),
        sa.Column("last_wanted_lots", sa.Integer, nullable=False),
        sa.Column("last_supplied_bp", sa.Integer, nullable=False),
        sa.Column("last_output_lots", sa.Integer, nullable=False),
        sa.Column("last_output_noise_bp", sa.Integer, nullable=False),
        sa.Column("last_quality_bp", sa.Integer, nullable=False),
        sa.Column("last_quality_noise_bp", sa.Integer, nullable=False),
        sa.Column("last_supply_cents", sa.BigInteger, nullable=False),
        sa.Column("last_running_cents", sa.BigInteger, nullable=False),
    )
    op.create_table(
        "supplier",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("name", sa.String(80), nullable=False),
        sa.Column("node_kind", sa.String(20), nullable=False),
        sa.Column("node", sa.String(40), nullable=False),
        sa.Column("source_region", sa.String(40), nullable=False),
        sa.Column("price_bp", sa.Integer, nullable=False),
        sa.Column("reliability_bp", sa.Integer, nullable=False),
        sa.Column("available_turn", sa.Integer, nullable=False),
        sa.Column("months_ordered", sa.Integer, nullable=False),
        sa.Column("units_ordered", sa.BigInteger, nullable=False),
        sa.Column("units_delivered", sa.BigInteger, nullable=False),
        sa.Column("last_ordered", sa.Integer, nullable=False),
        sa.Column("last_delivered", sa.Integer, nullable=False),
    )
    op.create_table(
        "stock",
        sa.Column("product", sa.String(30), primary_key=True),
        sa.Column("lots", sa.BigInteger, nullable=False),
        sa.Column("quality_bp", sa.Integer, nullable=False),
        sa.Column("ever_sold", sa.Boolean, nullable=False),
    )
    op.create_table(
        "market_month",
        sa.Column("market_id", sa.Integer, primary_key=True),
        sa.Column("product", sa.String(30), primary_key=True),
        sa.Column("turn", sa.Integer, nullable=False),
        sa.Column("index", sa.Integer, nullable=False),
        sa.Column("demand_lots", sa.BigInteger, nullable=False),
        sa.Column("demand_noise_bp", sa.Integer, nullable=False),
        sa.Column("sold_lots", sa.BigInteger, nullable=False),
        sa.Column("quality_bp", sa.Integer, nullable=False),
        sa.Column("price_cents", sa.BigInteger, nullable=False),
        sa.Column("revenue_cents", sa.BigInteger, nullable=False),
        sa.Column("transit_cents", sa.BigInteger, nullable=False),
    )
    op.create_table(
        "sell_cap",
        sa.Column("product", sa.String(30), primary_key=True),
        sa.Column("lots", sa.BigInteger, nullable=False),
    )
    _bring_forward()


def _bring_forward() -> None:
    conn = op.get_bind()
    meta = conn.execute(sa.text("SELECT current_turn FROM save_meta")).first()
    if meta is None:
        return  # a new save: the game writes its own supply
    home = conn.execute(sa.text("SELECT home_plaza_id FROM territory")).first()
    org = conn.execute(sa.text("SELECT background FROM organisation WHERE id = 1")).first()
    tier = BACKGROUND_TIER.get(org[0] if org else "", START_TIER)
    conn.execute(sa.text("INSERT INTO supply_meta (id, next_site_id) VALUES (1, 2)"))
    conn.execute(
        sa.text(
            "INSERT INTO site (id, plaza_id, kind, tier, product, family, crew_unit_id, plan_pct,"
            " suppliers_json, opened_turn, book_value_cents, last_turn, last_crew_weight_c,"
            " last_crew_bp, last_coordination_bp, last_wanted_lots, last_supplied_bp,"
            " last_output_lots, last_output_noise_bp, last_quality_bp, last_quality_noise_bp,"
            " last_supply_cents, last_running_cents) VALUES (1, :plaza, :kind, :tier, :product,"
            " :family, :crew, :plan, '[]', :turn, 0, -1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0)"
        ),
        {
            "plaza": home[0] if home else 0,
            "kind": START_KIND,
            "tier": tier,
            "product": START_PRODUCT,
            "family": START_FAMILY,
            "crew": ROOT_CREW,
            "plan": FULL_PLAN,
            "turn": meta[0],
        },
    )


def downgrade() -> None:
    for table in ("sell_cap", "market_month", "stock", "supplier", "site", "supply_meta"):
        op.drop_table(table)

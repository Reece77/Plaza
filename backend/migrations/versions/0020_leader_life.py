"""Schema v20 (PL-M18): leader, family.

`leader` holds the `leader` sub-state as one record (each leader's persona, stress record,
energy, lifestyle and protection, and the dynasty's generations); `family` holds the `family`
sub-state as one record (the setting, the relationship, the relatives and adult heirs). A save
made before this revision gains no rows: it reads as a leader with no recorded life yet and no
family, which plays as v1 did. The `automation` record gains `tempers` (PL-M18's owner
temper; empty: every owner steady, PL-M17's rule). No draw, no data read.

Revision ID: 0020_leader_life
Revises: 0019_rule_fixes
Create Date: 2026-12-20
"""

from __future__ import annotations

import json

import sqlalchemy as sa
from alembic import op

revision = "0020_leader_life"
down_revision = "0019_rule_fixes"
branch_labels = None
depends_on = None


def _tempers(add: bool) -> None:
    conn = op.get_bind()
    rows = conn.execute(sa.text("SELECT id, record_json FROM automation")).fetchall()
    for ident, text in rows:
        record = json.loads(text)
        if add:
            record.setdefault("tempers", [])
        else:
            record.pop("tempers", None)
        conn.execute(
            sa.text("UPDATE automation SET record_json = :j WHERE id = :i"),
            {"j": json.dumps(record, sort_keys=True, separators=(",", ":")), "i": ident},
        )


def upgrade() -> None:
    for table in ("leader", "family"):
        op.create_table(
            table,
            sa.Column("id", sa.Integer, primary_key=True),
            sa.Column("record_json", sa.Text, nullable=False),
        )
    _tempers(add=True)


def downgrade() -> None:
    _tempers(add=False)
    op.drop_table("family")
    op.drop_table("leader")

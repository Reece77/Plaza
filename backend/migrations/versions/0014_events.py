"""Schema v14 (PL-M8): events (events_meta, event, event_storyline, event_queued, event_notes)
and the event service's tables (event_text, llm_call).

A save made before this revision is brought forward without a draw: it gains no rows, so its
events read as empty and its first events phase starts the director from there. The revision
reads no data file.

Revision ID: 0014_events
Revises: 0013_conflict
Create Date: 2026-12-09
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0014_events"
down_revision = "0013_conflict"
branch_labels = None
depends_on = None

TABLES = (
    "llm_call",
    "event_text",
    "event_notes",
    "event_queued",
    "event_storyline",
    "event",
    "events_meta",
)


def upgrade() -> None:
    op.create_table(
        "events_meta",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("next_event_id", sa.Integer, nullable=False),
        sa.Column("next_storyline_id", sa.Integer, nullable=False),
        sa.Column("next_queued_id", sa.Integer, nullable=False),
        sa.Column("next_modifier_id", sa.Integer, nullable=False),
    )
    op.create_table(
        "event",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("turn", sa.Integer, nullable=False, index=True),
        sa.Column("status", sa.String(10), nullable=False),
        sa.Column("record_json", sa.Text, nullable=False),
    )
    op.create_table(
        "event_storyline",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("status", sa.String(10), nullable=False),
        sa.Column("record_json", sa.Text, nullable=False),
    )
    op.create_table(
        "event_queued",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("done", sa.Boolean, nullable=False),
        sa.Column("record_json", sa.Text, nullable=False),
    )
    op.create_table(
        "event_notes",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("record_json", sa.Text, nullable=False),
    )
    op.create_table(
        "event_text",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("kind", sa.String(20), nullable=False, index=True),
        sa.Column("turn", sa.Integer, nullable=False, index=True),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("body", sa.Text, nullable=False),
        sa.Column("source", sa.String(10), nullable=False),
    )
    op.create_table(
        "llm_call",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("turn", sa.Integer, nullable=False, index=True),
        sa.Column("purpose", sa.String(40), nullable=False),
        sa.Column("model", sa.String(60), nullable=False),
        sa.Column("prompt_hash", sa.String(64), nullable=False),
        sa.Column("input_tokens", sa.Integer, nullable=False),
        sa.Column("output_tokens", sa.Integer, nullable=False),
        sa.Column("cost_cents", sa.Float, nullable=False),
        sa.Column("latency_ms", sa.Integer, nullable=False),
        sa.Column("outcome", sa.String(12), nullable=False),
        sa.Column("reason", sa.Text, nullable=False),
    )


def downgrade() -> None:
    for table in TABLES:
        op.drop_table(table)

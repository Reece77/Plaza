"""Schema v5 (PL-M3a): territory (territory, plaza_hold, plaza_assignment).

A save made before this revision is brought forward without a draw: it holds the start plaza
at the start control and loyalty; every member gains familiarity with each plaza (the people
areas from PL-M3a) at the minimum, with their home plaza (the start plaza) at the middle of
their rank's home range; and every reveal record set gains the familiarity records, at the
initial half-width (0 where the observer knows the person exactly) with no offset. The map,
the start values and the ranges are written here as they stood at PL-M3a, so the revision
reads no data file.

Revision ID: 0005_territory
Revises: 0004_structure
Create Date: 2026-12-02
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0005_territory"
down_revision = "0004_structure"
branch_labels = None
depends_on = None

# plazas.yaml's keys in id order at PL-M3a (ids 1-24).
PLAZA_KEYS = (
    "culiacan",
    "mazatlan",
    "los_mochis",
    "sierra_sinaloa",
    "sierra_durango",
    "sierra_chihuahua",
    "durango",
    "highway_15_sinaloa",
    "highway_15_sonora",
    "ciudad_obregon",
    "hermosillo",
    "chihuahua",
    "nogales",
    "agua_prieta",
    "san_luis",
    "ciudad_juarez",
    "interstate_19",
    "tucson",
    "phoenix_east",
    "phoenix_west",
    "yuma",
    "interstate_10",
    "el_paso",
    "albuquerque",
)
START_PLAZA_ID = 4  # sierra_sinaloa (balance territory.start_plaza)
START_CONTROL_BP = 6000
START_LOYALTY_BP = 5500
DEFAULT_TAX_LEVEL = "standard"
FAM_MIN = 1.0
FAM_HW = 1.5  # balance reveal.initial_hw.familiarity
HOME_MID = {  # the middle of each rank's home_familiarity range
    "associate": 10.0,
    "member": 12.0,
    "cell_leader": 13.0,
    "lieutenant": 14.0,
    "council": 15.0,
    "leader": 16.0,
}


def upgrade() -> None:
    op.create_table(
        "territory",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("home_plaza_id", sa.Integer, nullable=False),
    )
    op.create_table(
        "plaza_hold",
        sa.Column("plaza_id", sa.Integer, primary_key=True),
        sa.Column("holder", sa.Integer, nullable=False),
        sa.Column("claim", sa.Boolean, nullable=False),
        sa.Column("control_bp", sa.Integer, nullable=False),
        sa.Column("loyalty_bp", sa.Integer, nullable=False),
        sa.Column("contested", sa.Boolean, nullable=False),
        sa.Column("tax_level", sa.String(20), nullable=False),
        sa.Column("since_turn", sa.Integer, nullable=False),
        sa.Column("upkeep_cents", sa.BigInteger, nullable=False),
        sa.Column("patronage_cents", sa.BigInteger, nullable=False),
        sa.Column("yield_cents", sa.BigInteger, nullable=False),
        sa.Column("last_change_bp", sa.Integer, nullable=False),
        sa.Column("last_noise_bp", sa.Integer, nullable=False),
    )
    op.create_table(
        "plaza_assignment",
        sa.Column("unit_id", sa.Integer, primary_key=True),
        sa.Column("plaza_id", sa.Integer, nullable=False),
    )
    _bring_forward()


def _bring_forward() -> None:
    conn = op.get_bind()
    meta = conn.execute(sa.text("SELECT current_turn FROM save_meta")).first()
    if meta is None:
        return  # a new save: the game writes its own territory
    conn.execute(
        sa.text("INSERT INTO territory (id, home_plaza_id) VALUES (1, :home)"),
        {"home": START_PLAZA_ID},
    )
    conn.execute(
        sa.text(
            "INSERT INTO plaza_hold (plaza_id, holder, claim, control_bp, loyalty_bp, contested,"
            " tax_level, since_turn, upkeep_cents, patronage_cents, yield_cents,"
            " last_change_bp, last_noise_bp) VALUES (:pid, 1, 0, :c, :l, 0, :t, :turn,"
            " 0, 0, 0, 0, 0)"
        ),
        {
            "pid": START_PLAZA_ID,
            "c": START_CONTROL_BP,
            "l": START_LOYALTY_BP,
            "t": DEFAULT_TAX_LEVEL,
            "turn": meta[0],
        },
    )
    home_key = PLAZA_KEYS[START_PLAZA_ID - 1]
    people = conn.execute(sa.text("SELECT id, level FROM person ORDER BY id")).all()
    for person_id, level in people:
        for kind in ("familiarity", "familiarity_peak"):
            for position, key in enumerate(PLAZA_KEYS):
                value = HOME_MID.get(level, FAM_MIN) if key == home_key else FAM_MIN
                conn.execute(
                    sa.text(
                        "INSERT INTO person_attribute (person_id, kind, key, position, value)"
                        " VALUES (:p, :k, :key, :pos, :v)"
                    ),
                    {"p": person_id, "k": kind, "key": key, "pos": position, "v": value},
                )
    sets = conn.execute(
        sa.text(
            "SELECT observer_id, person_id, MAX(position), MAX(hw), MAX(last_updated_turn)"
            " FROM reveal_record WHERE key != 'potential_ability' GROUP BY observer_id, person_id"
        )
    ).all()
    for observer_id, person_id, last_position, max_hw, turn in sets:
        hw = 0.0 if max_hw == 0 else FAM_HW
        for n, key in enumerate(PLAZA_KEYS, start=1):
            conn.execute(
                sa.text(
                    "INSERT INTO reveal_record (observer_id, person_id, key, position, hw,"
                    ' "offset", last_updated_turn) VALUES (:o, :p, :k, :pos, :hw, 0.0, :t)'
                ),
                {
                    "o": observer_id,
                    "p": person_id,
                    "k": f"fam:{key}",
                    "pos": last_position + n,
                    "hw": hw,
                    "t": turn,
                },
            )


def downgrade() -> None:
    conn = op.get_bind()
    conn.execute(sa.text("DELETE FROM reveal_record WHERE key LIKE 'fam:%'"))
    conn.execute(
        sa.text("DELETE FROM person_attribute WHERE kind IN ('familiarity', 'familiarity_peak')")
    )
    for table in ("plaza_assignment", "plaza_hold", "territory"):
        op.drop_table(table)

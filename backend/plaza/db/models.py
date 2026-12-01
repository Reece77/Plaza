"""SQLAlchemy tables for one save file (TST ADR-0004). Column reference:
docs/data-dictionary.md. Schema v1 (migration 0001); v2 adds the members (0002, PL-M1a); v3 the
organisation's structure, seats and the decision log (0003, PL-M2).

History tables (ledger, snapshots, turn log) are append-only; current-state tables
(save_meta, organisation, and the members' person, person_attribute, employment,
reveal_state and reveal_record) are rewritten in place each turn.
"""

from __future__ import annotations

from sqlalchemy import BigInteger, Boolean, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class SaveMetaRow(Base):
    __tablename__ = "save_meta"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)  # always 1
    name: Mapped[str] = mapped_column(String(80))
    game: Mapped[str] = mapped_column(String(20))
    master_seed: Mapped[int] = mapped_column(BigInteger)  # stored minus 2**63; see state_io
    start_year: Mapped[int] = mapped_column(Integer)
    start_month: Mapped[int] = mapped_column(Integer)
    start_turn: Mapped[int] = mapped_column(Integer)
    current_turn: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(20))
    scenario_id: Mapped[str] = mapped_column(String(40))
    difficulty: Mapped[str] = mapped_column(String(20))
    ironman: Mapped[bool] = mapped_column(Boolean)
    campaign_turns: Mapped[int] = mapped_column(Integer)
    ended_turn: Mapped[int | None] = mapped_column(Integer, nullable=True)


class OrganisationRow(Base):
    __tablename__ = "organisation"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    leader_name: Mapped[str] = mapped_column(String(120))
    background: Mapped[str] = mapped_column(String(40))
    is_player: Mapped[bool] = mapped_column(Boolean)


class LedgerEntryRow(Base):
    __tablename__ = "ledger_entry"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    turn: Mapped[int] = mapped_column(Integer, index=True)
    entity_id: Mapped[int] = mapped_column(ForeignKey("organisation.id"), index=True)
    book: Mapped[str] = mapped_column(String(20), index=True)
    memo: Mapped[str] = mapped_column(Text)
    link: Mapped[str | None] = mapped_column(String(80), nullable=True)


class LedgerLineRow(Base):
    __tablename__ = "ledger_line"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    entry_id: Mapped[int] = mapped_column(ForeignKey("ledger_entry.id"), index=True)
    account: Mapped[str] = mapped_column(String(40), index=True)
    amount_cents: Mapped[int] = mapped_column(BigInteger)
    currency: Mapped[str] = mapped_column(String(3))
    dims_json: Mapped[str] = mapped_column(Text)


class TurnSnapshotRow(Base):
    __tablename__ = "turn_snapshot"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    turn: Mapped[int] = mapped_column(Integer, index=True)
    entity_id: Mapped[int] = mapped_column(ForeignKey("organisation.id"), index=True)
    kpis_json: Mapped[str] = mapped_column(Text)


class TurnLogRow(Base):
    __tablename__ = "turn_log"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    turn: Mapped[int] = mapped_column(Integer, index=True)
    entity_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    kind: Mapped[str] = mapped_column(String(60))
    message: Mapped[str] = mapped_column(Text)
    template: Mapped[str | None] = mapped_column(String(60), nullable=True)
    params_json: Mapped[str] = mapped_column(Text)
    link_kind: Mapped[str | None] = mapped_column(String(40), nullable=True)
    link_id: Mapped[int | None] = mapped_column(Integer, nullable=True)


# --- Members (schema v2, PL-M1a): sim-core's people tuples. Hidden values are stored here
# like every true value; only the API's views decide what is shown (SC-0008). Floats are
# SQLite REALs (IEEE doubles), so every value reads back exactly.


class PersonRow(Base):
    __tablename__ = "person"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    first_name: Mapped[str] = mapped_column(String(80))
    last_name: Mapped[str] = mapped_column(String(80))
    birth_turn: Mapped[int] = mapped_column(Integer)
    role: Mapped[str] = mapped_column(String(40))
    level: Mapped[str] = mapped_column(String(40))  # the rank
    potential_ability: Mapped[float] = mapped_column(Float)  # hidden
    interests_json: Mapped[str] = mapped_column(Text)
    work_style: Mapped[str] = mapped_column(String(40))
    tags_json: Mapped[str] = mapped_column(Text)  # hidden until revealed
    tier: Mapped[str | None] = mapped_column(String(40), nullable=True)
    admissions_json: Mapped[str] = mapped_column(Text)
    city: Mapped[str] = mapped_column(String(80))
    strain: Mapped[float] = mapped_column(Float)
    burnout_since: Mapped[int | None] = mapped_column(Integer, nullable=True)
    last_burnout_turn: Mapped[int | None] = mapped_column(Integer, nullable=True)
    book_cents: Mapped[int] = mapped_column(BigInteger)
    portability_bp: Mapped[int | None] = mapped_column(Integer, nullable=True)  # hidden
    is_founder: Mapped[bool] = mapped_column(Boolean)
    founding_member: Mapped[bool] = mapped_column(Boolean)
    background: Mapped[str | None] = mapped_column(String(40), nullable=True)
    real: Mapped[bool] = mapped_column(Boolean)


class PersonAttributeRow(Base):
    """One attribute value: `kind` is skill, personality, hidden, familiarity or
    familiarity_peak; `position` keeps the data file's order (the order of draws)."""

    __tablename__ = "person_attribute"
    person_id: Mapped[int] = mapped_column(ForeignKey("person.id"), primary_key=True)
    kind: Mapped[str] = mapped_column(String(20), primary_key=True)
    key: Mapped[str] = mapped_column(String(40), primary_key=True)
    position: Mapped[int] = mapped_column(Integer)
    value: Mapped[float] = mapped_column(Float)


class EmploymentRow(Base):
    __tablename__ = "employment"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    person_id: Mapped[int] = mapped_column(ForeignKey("person.id"), index=True)
    entity_id: Mapped[int] = mapped_column(ForeignKey("organisation.id"), index=True)
    start_turn: Mapped[int] = mapped_column(Integer)
    end_turn: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(20))
    end_reason: Mapped[str | None] = mapped_column(String(40), nullable=True)
    salary_cents: Mapped[int] = mapped_column(BigInteger)


class RevealStateRow(Base):
    __tablename__ = "reveal_state"
    observer_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    person_id: Mapped[int] = mapped_column(ForeignKey("person.id"), primary_key=True)
    profile_revealed_turn: Mapped[int | None] = mapped_column(Integer, nullable=True)
    revealed_tags_json: Mapped[str] = mapped_column(Text)


class RevealRecordRow(Base):
    __tablename__ = "reveal_record"
    observer_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    person_id: Mapped[int] = mapped_column(ForeignKey("person.id"), primary_key=True)
    key: Mapped[str] = mapped_column(String(60), primary_key=True)
    position: Mapped[int] = mapped_column(Integer)
    hw: Mapped[float] = mapped_column(Float)
    offset: Mapped[float] = mapped_column(Float)
    last_updated_turn: Mapped[int] = mapped_column(Integer)


# --- Schema v3 (migration 0003, PL-M2): the organisation's structure and seats -----------
# Current state (rewritten each turn and after each action): sim-core's OrgState and
# LeadershipState and Plaza's cell levels. History: the decision log (append-only).


class OrgCountersRow(Base):
    """The next ids sim-core's org and leadership sub-states hand out (one row, id 1)."""

    __tablename__ = "org_counters"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    next_unit_id: Mapped[int] = mapped_column(Integer)
    next_plan_id: Mapped[int] = mapped_column(Integer)
    next_pitch_id: Mapped[int] = mapped_column(Integer)


class OrgUnitRow(Base):
    __tablename__ = "org_unit"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    entity_id: Mapped[int] = mapped_column(ForeignKey("organisation.id"), index=True)
    kind: Mapped[str] = mapped_column(String(20))  # crew, cell or region
    name: Mapped[str] = mapped_column(String(64))
    parent_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    leader_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_turn: Mapped[int] = mapped_column(Integer)
    area: Mapped[str | None] = mapped_column(String(40), nullable=True)  # a region's zone
    status: Mapped[str] = mapped_column(String(20))
    dissolved_turn: Mapped[int | None] = mapped_column(Integer, nullable=True)


class OrgMembershipRow(Base):
    __tablename__ = "org_membership"
    person_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    unit_id: Mapped[int] = mapped_column(Integer)


class OrgPersonRow(Base):
    __tablename__ = "org_person"
    person_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    last_raise_turn: Mapped[int | None] = mapped_column(Integer, nullable=True)
    accelerated_years: Mapped[int] = mapped_column(Integer)
    last_promoted_turn: Mapped[int | None] = mapped_column(Integer, nullable=True)


class OrgNudgeRow(Base):
    """A one-off morale change recorded by a reorganisation, in the order recorded."""

    __tablename__ = "org_nudge"
    position: Mapped[int] = mapped_column(Integer, primary_key=True)
    person_id: Mapped[int] = mapped_column(Integer)
    turn: Mapped[int] = mapped_column(Integer)
    points: Mapped[float] = mapped_column(Float)
    reason: Mapped[str] = mapped_column(String(80))


class HiringPlanRow(Base):
    __tablename__ = "hiring_plan"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    entity_id: Mapped[int] = mapped_column(ForeignKey("organisation.id"), index=True)
    owner_id: Mapped[int] = mapped_column(Integer)
    unit_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    role: Mapped[str] = mapped_column(String(40))
    target: Mapped[int] = mapped_column(Integer)
    channel: Mapped[str] = mapped_column(String(40))
    ratio_bp: Mapped[int] = mapped_column(Integer)
    created_turn: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(20))
    hired: Mapped[int] = mapped_column(Integer)
    closed_turn: Mapped[int | None] = mapped_column(Integer, nullable=True)
    last_activity_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    focus: Mapped[str] = mapped_column(String(20))
    level: Mapped[str | None] = mapped_column(String(40), nullable=True)
    hires_json: Mapped[str] = mapped_column(Text)


class SeatHolderRow(Base):
    __tablename__ = "seat_holder"
    entity_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    seat: Mapped[str] = mapped_column(String(40), primary_key=True)
    slot: Mapped[int] = mapped_column(Integer, primary_key=True)
    person_id: Mapped[int] = mapped_column(Integer)
    appointed_turn: Mapped[int] = mapped_column(Integer)


class SeatAuthorityRow(Base):
    __tablename__ = "seat_authority"
    entity_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    seat: Mapped[str] = mapped_column(String(40), primary_key=True)
    slot: Mapped[int] = mapped_column(Integer, primary_key=True)
    enabled: Mapped[bool] = mapped_column(Boolean)
    guardrails_json: Mapped[str] = mapped_column(Text)  # [[key, value], ...] by key


class SeatDecisionRow(Base):
    """What a holder did under authority, in the order taken. `mistake` is engine-only: no
    view or response carries it (SC-0008)."""

    __tablename__ = "seat_decision"
    position: Mapped[int] = mapped_column(Integer, primary_key=True)
    turn: Mapped[int] = mapped_column(Integer)
    entity_id: Mapped[int] = mapped_column(Integer)
    seat: Mapped[str] = mapped_column(String(40))
    slot: Mapped[int] = mapped_column(Integer)
    person_id: Mapped[int] = mapped_column(Integer)
    action: Mapped[str] = mapped_column(String(40))
    text: Mapped[str] = mapped_column(Text)
    mistake: Mapped[bool] = mapped_column(Boolean)


class SeatPitchRow(Base):
    """sim-core's pitches, as JSON (Plaza makes none until a later milestone)."""

    __tablename__ = "seat_pitch"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    pitch_json: Mapped[str] = mapped_column(Text)


class EntityLeadershipRow(Base):
    __tablename__ = "entity_leadership"
    entity_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    committee_elected: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    committee_proposed: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    last_meeting_turn: Mapped[int | None] = mapped_column(Integer, nullable=True)


class CellLevelRow(Base):
    __tablename__ = "cell_level"
    unit_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    level: Mapped[str] = mapped_column(String(20))  # open, standard or tight


class DecisionLogRow(Base):
    """Each player action applied, in order (TST ADR-0014): replaying them on the same seed
    reproduces the save. Append-only."""

    __tablename__ = "decision_log"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    turn: Mapped[int] = mapped_column(Integer, index=True)
    seq: Mapped[int] = mapped_column(Integer)  # the action's order within the turn, from 0
    kind: Mapped[str] = mapped_column(String(40))
    payload_json: Mapped[str] = mapped_column(Text)

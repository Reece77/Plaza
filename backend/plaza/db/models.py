"""SQLAlchemy tables for one save file (TST ADR-0004). Column reference:
docs/data-dictionary.md. Schema v1 (migration 0001); v2 adds the members (0002, PL-M1a);
v3 recruitment and the action log (0003, PL-M1b).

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


# --- Recruitment (schema v3, PL-M1b): sim-core's hiring tuples, the pay policy, sponsors and
# the action log. Current state is rewritten each turn; the action log is append-only.


class SearchRow(Base):
    __tablename__ = "search"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    entity_id: Mapped[int] = mapped_column(ForeignKey("organisation.id"), index=True)
    role: Mapped[str] = mapped_column(String(40))
    channel: Mapped[str] = mapped_column(String(40))
    actor_id: Mapped[int] = mapped_column(Integer)  # the sponsor
    opened_turn: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(20))
    closed_turn: Mapped[int | None] = mapped_column(Integer, nullable=True)
    level: Mapped[str | None] = mapped_column(String(40), nullable=True)
    tiers_json: Mapped[str] = mapped_column(Text)
    plan_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    region: Mapped[str] = mapped_column(String(40))  # a zone key


class CandidateRow(Base):
    __tablename__ = "candidate"
    person_id: Mapped[int] = mapped_column(ForeignKey("person.id"), primary_key=True)
    entity_id: Mapped[int] = mapped_column(ForeignKey("organisation.id"), index=True)
    search_id: Mapped[int] = mapped_column(ForeignKey("search.id"), index=True)
    channel: Mapped[str] = mapped_column(String(40))
    ask_cents: Mapped[int] = mapped_column(BigInteger)  # a year
    created_turn: Mapped[int] = mapped_column(Integer)
    expires_turn: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(20))
    resolved_turn: Mapped[int | None] = mapped_column(Integer, nullable=True)
    interviewed_turn: Mapped[int | None] = mapped_column(Integer, nullable=True)


class OfferRow(Base):
    __tablename__ = "offer"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    entity_id: Mapped[int] = mapped_column(ForeignKey("organisation.id"), index=True)
    candidate_id: Mapped[int] = mapped_column(ForeignKey("person.id"), index=True)
    actor_id: Mapped[int] = mapped_column(Integer)
    salary_cents: Mapped[int] = mapped_column(BigInteger)  # a year
    made_turn: Mapped[int] = mapped_column(Integer)
    start_turn: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(20))
    resolved_turn: Mapped[int | None] = mapped_column(Integer, nullable=True)
    plan_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    unit_id: Mapped[int | None] = mapped_column(Integer, nullable=True)


class PersonStateRow(Base):
    __tablename__ = "person_state"
    person_id: Mapped[int] = mapped_column(ForeignKey("person.id"), primary_key=True)
    energy: Mapped[int | None] = mapped_column(Integer, nullable=True)
    morale: Mapped[float | None] = mapped_column(Float, nullable=True)
    pro_bono_ytd_tenths: Mapped[int] = mapped_column(Integer)


class PayPolicyRow(Base):
    __tablename__ = "pay_policy"
    entity_id: Mapped[int] = mapped_column(ForeignKey("organisation.id"), primary_key=True)
    mode: Mapped[str] = mapped_column(String(10))  # match, lag or lead
    pct_bp: Mapped[int] = mapped_column(Integer)


class SponsorRow(Base):
    __tablename__ = "sponsor"
    person_id: Mapped[int] = mapped_column(ForeignKey("person.id"), primary_key=True)
    sponsor_id: Mapped[int] = mapped_column(ForeignKey("person.id"))


class ActionLogRow(Base):
    """The player's immediate actions, in order (TST ADR-0014); append-only."""

    __tablename__ = "action_log"
    seq: Mapped[int] = mapped_column(Integer, primary_key=True)
    turn: Mapped[int] = mapped_column(Integer, index=True)
    kind: Mapped[str] = mapped_column(String(40))
    payload_json: Mapped[str] = mapped_column(Text)

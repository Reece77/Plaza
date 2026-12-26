"""SQLAlchemy tables for one save file (TST ADR-0004). Column reference:
docs/data-dictionary.md. Schema v1 (migration 0001); v2 adds the members (0002, PL-M1a);
v3 recruitment and the action log (0003, PL-M1b); v4 the organisation's structure and seats
(0004, PL-M2); v5 territory (0005, PL-M3a); v6 supply (0006, PL-M3b); v7 the books (0007,
PL-M4); v8 logistics (0008, PL-M3c); v9 the council (0009, PL-M6).

History tables (ledger, snapshots, turn log) are append-only; current-state tables
(save_meta, organisation, and the members' person, person_attribute, employment,
reveal_state and reveal_record) are current state: from PL-M3a.1 each turn and action
updates only the rows that changed (plaza/db/rows.py).
"""

from __future__ import annotations

from sqlalchemy import BigInteger, Boolean, Float, ForeignKey, Integer, String, Text, false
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
    # PL-M17: a line an area's owner caused; the inbox shows it in the digest
    in_digest: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())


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
# the action log. Current state (only changed rows written, PL-M3a.1); the action log is
# append-only.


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


# --- Schema v4 (migration 0004, PL-M2): the organisation's structure and seats -----------
# Current state (only changed rows written each turn and action, PL-M3a.1): sim-core's OrgState and
# LeadershipState and Plaza's cell levels. Actions go to the action log (v3).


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


# --- Territory (schema v5, PL-M3a): the player's holds and claims, unit assignments and the
# home plaza. Current state; only changed rows are written (PL-M3a.1; 24 plazas at most).


class TerritoryRow(Base):
    __tablename__ = "territory"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)  # always 1
    home_plaza_id: Mapped[int] = mapped_column(Integer)


class PlazaHoldRow(Base):
    """A plaza the player holds or claims (an unaligned plaza has no row)."""

    __tablename__ = "plaza_hold"
    plaza_id: Mapped[int] = mapped_column(Integer, primary_key=True)  # plazas.yaml id
    holder: Mapped[int] = mapped_column(Integer)  # organisation id
    claim: Mapped[bool] = mapped_column(Boolean)
    control_bp: Mapped[int] = mapped_column(Integer)  # 0-10,000
    loyalty_bp: Mapped[int] = mapped_column(Integer)  # 0-10,000
    contested: Mapped[bool] = mapped_column(Boolean)
    tax_level: Mapped[str] = mapped_column(String(20))
    since_turn: Mapped[int] = mapped_column(Integer)
    upkeep_cents: Mapped[int] = mapped_column(BigInteger)
    patronage_cents: Mapped[int] = mapped_column(BigInteger)
    yield_cents: Mapped[int] = mapped_column(BigInteger)
    last_change_bp: Mapped[int] = mapped_column(Integer)
    last_noise_bp: Mapped[int] = mapped_column(Integer)


class PlazaAssignmentRow(Base):
    __tablename__ = "plaza_assignment"
    unit_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    plaza_id: Mapped[int] = mapped_column(Integer)


# --- Supply (schema v6, PL-M3b): sites, generated suppliers (with their hidden reliability,
# never served), each product's stock, each market-product's last month and the sell caps.
# Current state, written by key only where a row changed (Reece, PL-M3b).


class SupplyMetaRow(Base):
    __tablename__ = "supply_meta"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)  # always 1
    next_site_id: Mapped[int] = mapped_column(Integer)


class SiteRow(Base):
    """A site in a held plaza (spec 7.3)."""

    __tablename__ = "site"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    plaza_id: Mapped[int] = mapped_column(Integer)  # plazas.yaml id
    kind: Mapped[str] = mapped_column(String(20))  # field, small_lab, industrial_lab
    tier: Mapped[str] = mapped_column(String(30))  # equipment_tiers.yaml key
    product: Mapped[str] = mapped_column(String(30))  # products.yaml key
    family: Mapped[str] = mapped_column(String(40))  # process_families.yaml key
    crew_unit_id: Mapped[int | None] = mapped_column(Integer, nullable=True)  # 0: the root
    plan_pct: Mapped[int] = mapped_column(Integer)  # 0-100
    suppliers_json: Mapped[str] = mapped_column(Text)  # [[slot, supplier id], ...] by slot
    opened_turn: Mapped[int] = mapped_column(Integer)
    book_value_cents: Mapped[int] = mapped_column(BigInteger)
    last_turn: Mapped[int] = mapped_column(Integer)
    last_crew_weight_c: Mapped[int] = mapped_column(Integer)  # hundredths
    last_crew_bp: Mapped[int] = mapped_column(Integer)
    last_coordination_bp: Mapped[int] = mapped_column(Integer)
    last_wanted_lots: Mapped[int] = mapped_column(Integer)
    last_supplied_bp: Mapped[int] = mapped_column(Integer)
    last_output_lots: Mapped[int] = mapped_column(Integer)
    last_output_noise_bp: Mapped[int] = mapped_column(Integer)
    last_quality_bp: Mapped[int] = mapped_column(Integer)
    last_quality_noise_bp: Mapped[int] = mapped_column(Integer)
    last_supply_cents: Mapped[int] = mapped_column(BigInteger)
    last_running_cents: Mapped[int] = mapped_column(BigInteger)


class SupplierRow(Base):
    """A generated supplier (spec 7.4). `reliability_bp` is hidden (SC-0008)."""

    __tablename__ = "supplier"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    node_kind: Mapped[str] = mapped_column(String(20))  # precursor or category
    node: Mapped[str] = mapped_column(String(40))
    source_region: Mapped[str] = mapped_column(String(40))
    price_bp: Mapped[int] = mapped_column(Integer)
    reliability_bp: Mapped[int] = mapped_column(Integer)  # hidden
    available_turn: Mapped[int] = mapped_column(Integer)
    months_ordered: Mapped[int] = mapped_column(Integer)
    units_ordered: Mapped[int] = mapped_column(BigInteger)
    units_delivered: Mapped[int] = mapped_column(BigInteger)
    last_ordered: Mapped[int] = mapped_column(Integer)
    last_delivered: Mapped[int] = mapped_column(Integer)


class StockRow(Base):
    __tablename__ = "stock"
    product: Mapped[str] = mapped_column(String(30), primary_key=True)
    lots: Mapped[int] = mapped_column(BigInteger)
    quality_bp: Mapped[int] = mapped_column(Integer)
    ever_sold: Mapped[bool] = mapped_column(Boolean)
    cost_cents: Mapped[int] = mapped_column(BigInteger, default=0)  # PL-M10c: mean cost a lot


class MarketMonthRow(Base):
    __tablename__ = "market_month"
    market_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    product: Mapped[str] = mapped_column(String(30), primary_key=True)
    turn: Mapped[int] = mapped_column(Integer)
    index: Mapped[int] = mapped_column(Integer)
    demand_lots: Mapped[int] = mapped_column(BigInteger)
    demand_noise_bp: Mapped[int] = mapped_column(Integer)
    sold_lots: Mapped[int] = mapped_column(BigInteger)
    quality_bp: Mapped[int] = mapped_column(Integer)
    price_cents: Mapped[int] = mapped_column(BigInteger)
    revenue_cents: Mapped[int] = mapped_column(BigInteger)
    transit_cents: Mapped[int] = mapped_column(BigInteger)


class SellCapRow(Base):
    __tablename__ = "sell_cap"
    product: Mapped[str] = mapped_column(String(30), primary_key=True)
    lots: Mapped[int] = mapped_column(BigInteger)


# --- PL-M4: the books (schema v7, 0007_books). `financier.patience` is hidden (SC-0008). ---


class BooksMetaRow(Base):
    __tablename__ = "books_meta"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    next_front_id: Mapped[int] = mapped_column(Integer)
    next_loan_id: Mapped[int] = mapped_column(Integer)
    last_theft_turn: Mapped[int] = mapped_column(Integer)
    last_theft_chance_bp: Mapped[int] = mapped_column(Integer)
    last_theft_cents: Mapped[int] = mapped_column(BigInteger)
    cost_mark_cents: Mapped[int] = mapped_column(BigInteger)
    last_month_costs_cents: Mapped[int] = mapped_column(BigInteger)


class FrontRow(Base):
    __tablename__ = "front"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    type: Mapped[str] = mapped_column(String(20))
    plaza_id: Mapped[int] = mapped_column(Integer)
    opened_turn: Mapped[int] = mapped_column(Integer)
    book_value_cents: Mapped[int] = mapped_column(BigInteger)
    planned_cents: Mapped[int] = mapped_column(BigInteger)
    exposure_bp: Mapped[int] = mapped_column(Integer)
    frozen_until: Mapped[int] = mapped_column(Integer)
    last_turn: Mapped[int] = mapped_column(Integer)
    last_revenue_cents: Mapped[int] = mapped_column(BigInteger)
    last_revenue_noise_bp: Mapped[int] = mapped_column(Integer)
    last_costs_cents: Mapped[int] = mapped_column(BigInteger)
    last_plausible_cents: Mapped[int] = mapped_column(BigInteger)
    last_ceiling_cents: Mapped[int] = mapped_column(BigInteger)
    last_available_cents: Mapped[int] = mapped_column(BigInteger)
    last_taken_cents: Mapped[int] = mapped_column(BigInteger)
    last_fee_cents: Mapped[int] = mapped_column(BigInteger)
    last_leakage_cents: Mapped[int] = mapped_column(BigInteger)
    last_arrived_cents: Mapped[int] = mapped_column(BigInteger)
    last_exposure_delta_bp: Mapped[int] = mapped_column(Integer)
    last_audit_chance_bp: Mapped[int] = mapped_column(Integer)
    last_audited: Mapped[bool] = mapped_column(Boolean)
    last_penalty_cents: Mapped[int] = mapped_column(BigInteger)
    dirty_paid_cents: Mapped[int] = mapped_column(BigInteger, server_default="0")  # PL-M5a


class FinancierRow(Base):
    __tablename__ = "financier"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    rate_bp: Mapped[int] = mapped_column(Integer)
    limit_cents: Mapped[int] = mapped_column(BigInteger)
    term_months: Mapped[int] = mapped_column(Integer)
    patience: Mapped[int] = mapped_column(Integer)  # hidden (SC-0008): stored, never served
    loans_made: Mapped[int] = mapped_column(Integer)
    loans_repaid: Mapped[int] = mapped_column(Integer)
    missed: Mapped[int] = mapped_column(Integer)
    defaults: Mapped[int] = mapped_column(Integer)
    last_default_turn: Mapped[int] = mapped_column(Integer)


class LoanRow(Base):
    __tablename__ = "loan"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    financier_id: Mapped[int] = mapped_column(Integer)
    opened_turn: Mapped[int] = mapped_column(Integer)
    principal_cents: Mapped[int] = mapped_column(BigInteger)
    outstanding_cents: Mapped[int] = mapped_column(BigInteger)
    principal_share_cents: Mapped[int] = mapped_column(BigInteger)
    months_left: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(20))
    missed_in_row: Mapped[int] = mapped_column(Integer)
    last_turn: Mapped[int] = mapped_column(Integer)
    last_interest_cents: Mapped[int] = mapped_column(BigInteger)
    last_principal_cents: Mapped[int] = mapped_column(BigInteger)
    last_missed: Mapped[bool] = mapped_column(Boolean)


class PayOwedRow(Base):
    __tablename__ = "pay_owed"
    person_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    owed_cents: Mapped[int] = mapped_column(BigInteger)
    months_owed: Mapped[int] = mapped_column(Integer)


class CourtRecordRow(Base):
    __tablename__ = "court_record"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    turn: Mapped[int] = mapped_column(Integer)
    kind: Mapped[str] = mapped_column(String(20))
    target: Mapped[int] = mapped_column(Integer)
    amount_cents: Mapped[int] = mapped_column(BigInteger)


# --- Logistics (schema v8, PL-M3c): open routes, consignments in transit (a named one's outcome
# is held until due and never served before), the named results, the stock that has reached a
# market, and the month's totals. Current state, written by key only where a row changed.


class LogisticsMetaRow(Base):
    """The single logistics row: counters, flags and the month's totals for the KPIs."""

    __tablename__ = "logistics_meta"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)  # always 1
    next_shipment_id: Mapped[int] = mapped_column(Integer)
    started: Mapped[bool] = mapped_column(Boolean)  # the start route has been opened
    ever_cash_home: Mapped[bool] = mapped_column(Boolean)
    month_turn: Mapped[int] = mapped_column(Integer)
    lots_shipped: Mapped[int] = mapped_column(BigInteger)
    lots_lost: Mapped[int] = mapped_column(BigInteger)
    named: Mapped[int] = mapped_column(Integer)
    cash_home_cents: Mapped[int] = mapped_column(BigInteger)
    cash_lost_cents: Mapped[int] = mapped_column(BigInteger)
    cost_cents: Mapped[int] = mapped_column(BigInteger)
    stage: Mapped[int] = mapped_column(Integer)
    by_product_json: Mapped[str] = mapped_column(Text)  # [[product, lots, cents], ...]


class OpenRouteRow(Base):
    """A catalogue route the player runs (routes.yaml id)."""

    __tablename__ = "open_route"
    route_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    crew_unit_id: Mapped[int | None] = mapped_column(Integer, nullable=True)  # 0: the root
    loads_json: Mapped[str] = mapped_column(Text)  # [[product, lots], ...] by product
    cash: Mapped[bool] = mapped_column(Boolean)
    opened_turn: Mapped[int] = mapped_column(Integer)
    last_turn: Mapped[int] = mapped_column(Integer)
    last_crew_weight_c: Mapped[int] = mapped_column(Integer)  # hundredths
    last_crew_bp: Mapped[int] = mapped_column(Integer)
    last_coordination_bp: Mapped[int] = mapped_column(Integer)
    last_capacity_lots: Mapped[int] = mapped_column(Integer)
    last_cash_capacity_cents: Mapped[int] = mapped_column(BigInteger)
    last_lots: Mapped[int] = mapped_column(Integer)
    last_lost_lots: Mapped[int] = mapped_column(Integer)
    last_cash_cents: Mapped[int] = mapped_column(BigInteger)
    last_haul_cents: Mapped[int] = mapped_column(BigInteger)
    last_toll_cents: Mapped[int] = mapped_column(BigInteger)
    last_cash_cost_cents: Mapped[int] = mapped_column(BigInteger)
    last_transit_months: Mapped[int] = mapped_column(Integer)
    last_risk_bp: Mapped[int] = mapped_column(Integer)


class ConsignmentRow(Base):
    """Cargo or cash in transit. `outcome` of a named one is drawn at departure and held."""

    __tablename__ = "consignment"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    route_id: Mapped[int] = mapped_column(Integer)
    kind: Mapped[str] = mapped_column(String(10))  # cargo or cash
    product: Mapped[str] = mapped_column(String(30))  # empty for cash
    lots: Mapped[int] = mapped_column(BigInteger)
    quality_bp: Mapped[int] = mapped_column(Integer)
    cents: Mapped[int] = mapped_column(BigInteger)
    departed_turn: Mapped[int] = mapped_column(Integer)
    due_turn: Mapped[int] = mapped_column(Integer)
    named: Mapped[bool] = mapped_column(Boolean)
    crew_unit_id: Mapped[int] = mapped_column(Integer)  # -1: no crew
    crew_weight_c: Mapped[int] = mapped_column(Integer)
    crew_bp: Mapped[int] = mapped_column(Integer)
    value_cents: Mapped[int] = mapped_column(BigInteger)
    outcome: Mapped[str] = mapped_column(String(20))
    loss_share_bp: Mapped[int] = mapped_column(Integer)
    delayed: Mapped[bool] = mapped_column(Boolean)


class ShipmentResultRow(Base):
    """A named shipment once resolved (the fixture list, kept whole)."""

    __tablename__ = "shipment_result"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    route_id: Mapped[int] = mapped_column(Integer)
    kind: Mapped[str] = mapped_column(String(10))
    product: Mapped[str] = mapped_column(String(30))
    lots: Mapped[int] = mapped_column(BigInteger)
    cents: Mapped[int] = mapped_column(BigInteger)
    departed_turn: Mapped[int] = mapped_column(Integer)
    resolved_turn: Mapped[int] = mapped_column(Integer)
    outcome: Mapped[str] = mapped_column(String(20))
    lost_lots: Mapped[int] = mapped_column(BigInteger)
    lost_cents: Mapped[int] = mapped_column(BigInteger)
    crew_unit_id: Mapped[int] = mapped_column(Integer)
    value_cents: Mapped[int] = mapped_column(BigInteger)


class MarketStockRow(Base):
    """Lots that have reached a market (a row only while lots remain)."""

    __tablename__ = "market_stock"
    market_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    product: Mapped[str] = mapped_column(String(30), primary_key=True)
    lots: Mapped[int] = mapped_column(BigInteger)
    quality_bp: Mapped[int] = mapped_column(Integer)


# --- PL-M6: the council (schema v9, 0009_council). Every field a plain value (council_state). ---


class CouncilMetaRow(Base):
    __tablename__ = "council_meta"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    started: Mapped[bool] = mapped_column(Boolean)
    rate_bp: Mapped[int] = mapped_column(Integer)
    rate_set_turn: Mapped[int] = mapped_column(Integer)
    mandate: Mapped[int] = mapped_column(Integer)
    mandate_year: Mapped[int] = mapped_column(Integer)
    claims_year: Mapped[int] = mapped_column(Integer)
    claims: Mapped[int] = mapped_column(Integer)
    months_low: Mapped[int] = mapped_column(Integer)
    standing: Mapped[str] = mapped_column(String(20))
    leader_id: Mapped[int] = mapped_column(Integer)
    purse_cents: Mapped[int] = mapped_column(BigInteger)
    sitdowns_used: Mapped[int] = mapped_column(Integer)
    next_motion_id: Mapped[int] = mapped_column(Integer)
    next_challenge_id: Mapped[int] = mapped_column(Integer)
    next_splinter_id: Mapped[int] = mapped_column(Integer)
    game_over: Mapped[str] = mapped_column(String(20))


class PlazaHolderRow(Base):
    __tablename__ = "plaza_holder"
    plaza_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    person_id: Mapped[int] = mapped_column(Integer)
    since_turn: Mapped[int] = mapped_column(Integer)
    confidence: Mapped[float] = mapped_column(Float)
    seated: Mapped[bool] = mapped_column(Boolean)
    weight: Mapped[int] = mapped_column(Integer)
    last_turn: Mapped[int] = mapped_column(Integer)
    last_before: Mapped[float] = mapped_column(Float)
    last_target: Mapped[float] = mapped_column(Float)
    last_after: Mapped[float] = mapped_column(Float)
    t_earnings: Mapped[float] = mapped_column(Float)
    t_fairness: Mapped[float] = mapped_column(Float)
    t_losses: Mapped[float] = mapped_column(Float)
    t_relationship: Mapped[float] = mapped_column(Float)
    t_appointed: Mapped[float] = mapped_column(Float)
    t_heat: Mapped[float] = mapped_column(Float)
    t_background: Mapped[float] = mapped_column(Float)
    share_12_cents: Mapped[int] = mapped_column(BigInteger)
    expected_12_cents: Mapped[int] = mapped_column(BigInteger)
    months_counted: Mapped[int] = mapped_column(Integer)
    lost_12: Mapped[int] = mapped_column(Integer)
    owed: Mapped[int] = mapped_column(Integer)
    loyalty_lo: Mapped[int] = mapped_column(Integer)
    loyalty_hi: Mapped[int] = mapped_column(Integer)
    relationship_label: Mapped[str] = mapped_column(String(10), default="")  # PL-M10c
    earnings_cents: Mapped[int] = mapped_column(BigInteger)
    share_cents: Mapped[int] = mapped_column(BigInteger)
    tribute_cents: Mapped[int] = mapped_column(BigInteger)
    rate_bp: Mapped[int] = mapped_column(Integer)


class HolderMonthRow(Base):
    __tablename__ = "holder_month"
    person_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    turn: Mapped[int] = mapped_column(Integer, primary_key=True)
    plaza_id: Mapped[int] = mapped_column(Integer)
    earnings_cents: Mapped[int] = mapped_column(BigInteger)
    share_cents: Mapped[int] = mapped_column(BigInteger)
    lost: Mapped[int] = mapped_column(Integer)


class CouncilMotionRow(Base):
    __tablename__ = "council_motion"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    kind: Mapped[str] = mapped_column(String(20))
    opened_turn: Mapped[int] = mapped_column(Integer)
    proposal: Mapped[int] = mapped_column(Integer)
    standing: Mapped[int] = mapped_column(Integer)
    threshold_bp: Mapped[int] = mapped_column(Integer)
    subject_id: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(20))
    yes_weight: Mapped[int] = mapped_column(Integer)
    no_weight: Mapped[int] = mapped_column(Integer)
    resolved_turn: Mapped[int] = mapped_column(Integer)


class MotionSeatRow(Base):
    __tablename__ = "motion_seat"
    motion_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    person_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    weight: Mapped[int] = mapped_column(Integer)
    paid: Mapped[bool] = mapped_column(Boolean)
    sitdown: Mapped[bool] = mapped_column(Boolean)
    fixed: Mapped[int] = mapped_column(Integer)
    vote: Mapped[int] = mapped_column(Integer)
    noise: Mapped[float] = mapped_column(Float)


class CouncilChallengeRow(Base):
    __tablename__ = "council_challenge"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    challenger_id: Mapped[int] = mapped_column(Integer)
    plaza_id: Mapped[int] = mapped_column(Integer)
    opened_turn: Mapped[int] = mapped_column(Integer)
    motion_id: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(20))
    resolved_turn: Mapped[int] = mapped_column(Integer)
    split_chance_bp: Mapped[int] = mapped_column(Integer)


class SplinterRow(Base):
    __tablename__ = "splinter"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    leader_id: Mapped[int] = mapped_column(Integer)
    plaza_id: Mapped[int] = mapped_column(Integer)
    members: Mapped[int] = mapped_column(Integer)
    split_turn: Mapped[int] = mapped_column(Integer)
    challenge_id: Mapped[int] = mapped_column(Integer)


class WorkPlazaRow(Base):
    __tablename__ = "work_plaza"
    person_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    plaza_id: Mapped[int] = mapped_column(Integer)


class FormerHolderRow(Base):
    __tablename__ = "former_holder"
    person_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    confidence: Mapped[float] = mapped_column(Float)


# --- PL-M5a: heat (schema v10, 0010_heat). Every value hidden: never served (SC-0008). ---


class HeatMetaRow(Base):
    __tablename__ = "heat_meta"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    org_bp: Mapped[int] = mapped_column(Integer)
    org_prev_bp: Mapped[int] = mapped_column(Integer)
    org_mean_bp: Mapped[int] = mapped_column(Integer)
    leader_mark_cents: Mapped[int] = mapped_column(BigInteger)
    sitdowns_seen: Mapped[int] = mapped_column(Integer)
    contested_seen_json: Mapped[str] = mapped_column(Text)
    last_turn: Mapped[int] = mapped_column(Integer)
    started: Mapped[bool] = mapped_column(Boolean)


class HeatRecordRow(Base):
    __tablename__ = "heat_record"
    level: Mapped[str] = mapped_column(String(10), primary_key=True)
    target_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    prev_bp: Mapped[int] = mapped_column(Integer)
    mean_bp: Mapped[int] = mapped_column(Integer)
    last_turn: Mapped[int] = mapped_column(Integer)


class HeatPartRow(Base):
    __tablename__ = "heat_part"
    level: Mapped[str] = mapped_column(String(10), primary_key=True)
    target_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source: Mapped[str] = mapped_column(String(20), primary_key=True)
    bp: Mapped[int] = mapped_column(Integer)
    added_bp: Mapped[int] = mapped_column(Integer)


# --- PL-M5b: the agency and enforcement (schema v11, 0011_agency). Budget, pressure, points,
# utilities, true odds, intel, informants and fed_by are hidden: never served (SC-0008). ---


class AgencyMetaRow(Base):
    __tablename__ = "agency_meta"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    agency_id: Mapped[int] = mapped_column(Integer)
    budget_c: Mapped[int] = mapped_column(Integer)
    budget_prev_c: Mapped[int] = mapped_column(Integer)
    pressure_bp: Mapped[int] = mapped_column(Integer)
    pressure_prev_bp: Mapped[int] = mapped_column(Integer)
    priorities_json: Mapped[str] = mapped_column(Text)
    era: Mapped[str] = mapped_column(String(20))
    targets_year: Mapped[int] = mapped_column(Integer)
    last_turn: Mapped[int] = mapped_column(Integer)
    started: Mapped[bool] = mapped_column(Boolean)


class AgencyCapabilityRow(Base):
    __tablename__ = "agency_capability"
    key: Mapped[str] = mapped_column(String(30), primary_key=True)
    level: Mapped[int] = mapped_column(Integer)
    points: Mapped[int] = mapped_column(Integer)


class AgencyShockRow(Base):
    __tablename__ = "agency_shock"
    shock_id: Mapped[str] = mapped_column(String(60), primary_key=True)
    seq: Mapped[int] = mapped_column(Integer)  # the order applied
    turn: Mapped[int] = mapped_column(Integer)


class AgencyTargetRow(Base):
    __tablename__ = "agency_target"
    kind: Mapped[str] = mapped_column(String(15), primary_key=True)
    target_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    attention: Mapped[int] = mapped_column(Integer)
    case_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    utility_bp: Mapped[int] = mapped_column(Integer)
    terms_json: Mapped[str] = mapped_column(Text)


class EnforcementMetaRow(Base):
    __tablename__ = "enforcement_meta"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    next_case_id: Mapped[int] = mapped_column(Integer)
    revealed_json: Mapped[str] = mapped_column(Text)
    cut_out_json: Mapped[str] = mapped_column(Text)
    custody_case: Mapped[int | None] = mapped_column(Integer, nullable=True)
    custody_since: Mapped[int] = mapped_column(Integer)
    started: Mapped[bool] = mapped_column(Boolean)


class EnforcementCaseRow(Base):
    __tablename__ = "enforcement_case"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    kind: Mapped[str] = mapped_column(String(15))
    entity_id: Mapped[int] = mapped_column(Integer)
    subject_id: Mapped[int] = mapped_column(Integer)
    opened_turn: Mapped[int] = mapped_column(Integer)
    stage_index: Mapped[int] = mapped_column(Integer)
    stage_until: Mapped[int] = mapped_column(Integer)
    shown_low_bp: Mapped[int] = mapped_column(Integer)
    shown_high_bp: Mapped[int] = mapped_column(Integer)
    true_odds_bp: Mapped[int] = mapped_column(Integer)
    responses_json: Mapped[str] = mapped_column(Text)
    outcome: Mapped[str | None] = mapped_column(String(15), nullable=True)
    closed_turn: Mapped[int | None] = mapped_column(Integer, nullable=True)
    discovered_turn: Mapped[int] = mapped_column(Integer)
    action_turn: Mapped[int] = mapped_column(Integer)
    leader_named: Mapped[bool] = mapped_column(Boolean)
    applied: Mapped[bool] = mapped_column(Boolean)
    arrested_json: Mapped[str] = mapped_column(Text)
    fed_by_json: Mapped[str] = mapped_column(Text)


class EnforcementIntelRow(Base):
    __tablename__ = "enforcement_intel"
    kind: Mapped[str] = mapped_column(String(15), primary_key=True)
    target_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    bp: Mapped[int] = mapped_column(Integer)


class EnforcementInformantRow(Base):
    __tablename__ = "enforcement_informant"
    person_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    flipped_turn: Mapped[int] = mapped_column(Integer)


class EnforcementSuspicionRow(Base):
    __tablename__ = "enforcement_suspicion"
    person_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    turn: Mapped[int] = mapped_column(Integer)
    low: Mapped[int] = mapped_column(Integer)
    high: Mapped[int] = mapped_column(Integer)


class EnforcementHoldRow(Base):
    __tablename__ = "enforcement_hold"
    hold: Mapped[str] = mapped_column(
        String(15), primary_key=True
    )  # site_paused, route_interdicted
    target_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    until_turn: Mapped[int] = mapped_column(Integer)


# --- PL-M7a: rival organisations (schema v12) ---------------------------------------------


class RivalsMetaRow(Base):
    __tablename__ = "rivals_meta"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    generated: Mapped[bool] = mapped_column(Boolean)
    next_id: Mapped[int] = mapped_column(Integer)
    next_splinter: Mapped[int] = mapped_column(Integer)
    next_move_id: Mapped[int] = mapped_column(Integer)
    next_motion_id: Mapped[int] = mapped_column(Integer)
    last_splinter_id: Mapped[int] = mapped_column(Integer)


class RivalRow(Base):
    """One rival organisation, its figures, council, pools, capacity, routes, holdings,
    relations, intel and cooldowns, as sim-core's canonical encoding (SC-0003)."""

    __tablename__ = "rival"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    status: Mapped[str] = mapped_column(String(15))
    record_json: Mapped[str] = mapped_column(Text)


class RivalNewsRow(Base):
    __tablename__ = "rival_news"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    turn: Mapped[int] = mapped_column(Integer, index=True)
    rival_id: Mapped[int] = mapped_column(Integer, index=True)
    action: Mapped[str] = mapped_column(String(20))
    target_kind: Mapped[str] = mapped_column(String(15))
    target_id: Mapped[int] = mapped_column(Integer)
    line: Mapped[str] = mapped_column(Text)


class RivalHistoryRow(Base):
    __tablename__ = "rival_history"
    year: Mapped[int] = mapped_column(Integer, primary_key=True)
    org_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    plazas: Mapped[int] = mapped_column(Integer)
    members_band: Mapped[str] = mapped_column(String(20))
    products_json: Mapped[str] = mapped_column(Text)
    wars: Mapped[int] = mapped_column(Integer)
    alliances: Mapped[int] = mapped_column(Integer)


# --- PL-M8: events (schema v14) --------------------------------------------------------------


class EventsMetaRow(Base):
    __tablename__ = "events_meta"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    next_event_id: Mapped[int] = mapped_column(Integer)
    next_storyline_id: Mapped[int] = mapped_column(Integer)
    next_queued_id: Mapped[int] = mapped_column(Integer)
    next_modifier_id: Mapped[int] = mapped_column(Integer)


class EventRow(Base):
    """One event, its words, choices and answer, as sim-core's canonical encoding (SC-0003)."""

    __tablename__ = "event"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    turn: Mapped[int] = mapped_column(Integer, index=True)
    status: Mapped[str] = mapped_column(String(10))
    record_json: Mapped[str] = mapped_column(Text)


class EventStorylineRow(Base):
    __tablename__ = "event_storyline"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    status: Mapped[str] = mapped_column(String(10))
    record_json: Mapped[str] = mapped_column(Text)


class EventQueuedRow(Base):
    __tablename__ = "event_queued"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    done: Mapped[bool] = mapped_column(Boolean)
    record_json: Mapped[str] = mapped_column(Text)


class EventNotesRow(Base):
    """Plaza's `event_notes` sub-state: text requests and the triggers' memory."""

    __tablename__ = "event_notes"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    record_json: Mapped[str] = mapped_column(Text)


class EventTextRow(Base):
    """A written text (field report, council minutes, informant tip, year-end report): not game
    state; written by the event service after the turn commits, keyed by its request's id."""

    __tablename__ = "event_text"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    kind: Mapped[str] = mapped_column(String(20), index=True)
    turn: Mapped[int] = mapped_column(Integer, index=True)
    title: Mapped[str] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(Text)
    source: Mapped[str] = mapped_column(String(10))


class LlmCallRow(Base):
    """One adapter call (TST ADR-0005 section 6): never the key, never a hidden value."""

    __tablename__ = "llm_call"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    turn: Mapped[int] = mapped_column(Integer, index=True)
    purpose: Mapped[str] = mapped_column(String(40))
    model: Mapped[str] = mapped_column(String(60))
    prompt_hash: Mapped[str] = mapped_column(String(64))
    input_tokens: Mapped[int] = mapped_column(Integer)
    output_tokens: Mapped[int] = mapped_column(Integer)
    cost_cents: Mapped[float] = mapped_column(Float)  # real-world spend, not game money
    latency_ms: Mapped[int] = mapped_column(Integer)
    outcome: Mapped[str] = mapped_column(String(12))
    reason: Mapped[str] = mapped_column(Text)  # a rejection's rule, or ""


class ConflictMetaRow(Base):  # PL-M7b
    """The conflict sub-state's counters, betrayals, truces and pending truce offers."""

    __tablename__ = "conflict_meta"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    next_war_id: Mapped[int] = mapped_column(Integer)
    next_alliance_id: Mapped[int] = mapped_column(Integer)
    betrayals_json: Mapped[str] = mapped_column(Text)
    truces_json: Mapped[str] = mapped_column(Text)
    offers_json: Mapped[str] = mapped_column(Text)


class WarRow(Base):  # PL-M7b
    """One war, its sides, fronts and totals, as sim-core's canonical encoding (SC-0003)."""

    __tablename__ = "war"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    status: Mapped[str] = mapped_column(String(15))
    record_json: Mapped[str] = mapped_column(Text)


class AllianceRow(Base):  # PL-M7b
    __tablename__ = "alliance"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    a: Mapped[int] = mapped_column(Integer)
    b: Mapped[int] = mapped_column(Integer)
    since_turn: Mapped[int] = mapped_column(Integer)


class ImportsMetaRow(Base):  # PL-M7c
    """The imports sub-state's small lists: the month's offers, money owed, import stock at
    crossings and the month's totals."""

    __tablename__ = "imports_meta"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    started: Mapped[bool] = mapped_column(Boolean)
    offers_json: Mapped[str] = mapped_column(Text)
    payables_json: Mapped[str] = mapped_column(Text)
    stock_json: Mapped[str] = mapped_column(Text)
    month_json: Mapped[str] = mapped_column(Text)


class ProducerRow(Base):  # PL-M7c
    """One producer and its memory, as sim-core's canonical encoding (SC-0003). Its
    reliability and base price factor are hidden: stored to rebuild the save, never served."""

    __tablename__ = "producer"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    record_json: Mapped[str] = mapped_column(Text)


class ImportConsignmentRow(Base):  # PL-M7c
    """One import in transit (a named one's drawn outcome is never served before it is due)."""

    __tablename__ = "import_consignment"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    record_json: Mapped[str] = mapped_column(Text)


class ImportResultRow(Base):  # PL-M7c
    """One import once it has arrived or been lost."""

    __tablename__ = "import_result"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    record_json: Mapped[str] = mapped_column(Text)


# --- PL-M7d: cut and quality (schema v16) -------------------------------------------------------


class QualityMetaRow(Base):  # PL-M7d
    """The cut levels, the harm parts of the agency's levels and their dated changes."""

    __tablename__ = "quality_meta"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    started: Mapped[bool] = mapped_column(Boolean)
    record_json: Mapped[str] = mapped_column(Text)


class QualityBrandRow(Base):  # PL-M7d
    """One organisation's reputation for a product in a market (hidden values encoded)."""

    __tablename__ = "quality_brand"
    owner_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    product: Mapped[str] = mapped_column(String(40), primary_key=True)
    record_json: Mapped[str] = mapped_column(Text)


class QualitySaleRow(Base):  # PL-M7d
    """A market-product's last month as the cut saw it."""

    __tablename__ = "quality_sale"
    market_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    product: Mapped[str] = mapped_column(String(40), primary_key=True)
    record_json: Mapped[str] = mapped_column(Text)


class QualityHarmRow(Base):  # PL-M7d
    """A market's harm index by source (hidden values encoded)."""

    __tablename__ = "quality_harm"
    market_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    record_json: Mapped[str] = mapped_column(Text)


# --- Presentation (schema v17, PL-M9d): outside `CoreState`, so no state digest reads them.


class RivalShownRow(Base):  # PL-M9d
    """A rival as the Rivals screen showed it at a month's end: size band, strength range and
    plazas held (`plaza.sim.rivals_views`), written in the turn's own transaction."""

    __tablename__ = "rival_shown"
    turn: Mapped[int] = mapped_column(Integer, primary_key=True)
    rival_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    status: Mapped[str] = mapped_column(String(20))
    size_band: Mapped[str] = mapped_column(String(20))
    strength_low: Mapped[str] = mapped_column(String(20))
    strength_high: Mapped[str] = mapped_column(String(20))
    plazas: Mapped[int] = mapped_column(Integer)


class SaveStartRow(Base):  # PL-M9d
    """How the save began: `standard`, or a scenario start played by the builder to its
    handover month; the seed asked for and the seed used; a token naming this save file (the
    profile records it, so a reused name is a new save)."""

    __tablename__ = "save_start"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    start_id: Mapped[str] = mapped_column(String(40))
    handover_turn: Mapped[int] = mapped_column(Integer)
    seed_asked: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    seed_used: Mapped[int] = mapped_column(BigInteger)
    token: Mapped[str] = mapped_column(String(40))


class AutomationRow(Base):  # PL-M17
    """Plaza's `automation` sub-state (areas, owners, limits, proposals, the digest's months and
    owners' records): one row holding sim-core's canonical encoding (SC-0003), written whole when
    it changes. A save made before PL-M17 has no row and reads as nothing automated."""

    __tablename__ = "automation"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    record_json: Mapped[str] = mapped_column(Text)


class LeaderRow(Base):  # PL-M18
    """Plaza's `leader` sub-state (each leader's persona, stress record, energy, lifestyle and
    protection, and the dynasty's generations): one row holding sim-core's canonical encoding
    (SC-0003), written whole when it changes. A save made before PL-M18 has no row."""

    __tablename__ = "leader"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    record_json: Mapped[str] = mapped_column(Text)


class FamilyRow(Base):  # PL-M18
    """Plaza's `family` sub-state (the setting, the relationship, the relatives, adult heirs'
    hidden records): one row, as `leader`. A save made before PL-M18 has no row and reads as no
    family."""

    __tablename__ = "family"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    record_json: Mapped[str] = mapped_column(Text)


class ResearchRow(Base):  # PL-M11
    """Plaza's `research` sub-state (known nodes and projects, the player's and the rivals'):
    one row holding sim-core's canonical encoding (SC-0003), written whole when it changes. A
    save made before PL-M11 has no row and reads as nothing researched."""

    __tablename__ = "research"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    record_json: Mapped[str] = mapped_column(Text)


class LegitimacyRow(Base):  # PL-M19
    """Plaza's `legitimacy` sub-state (the lawful group, the exit's review and attempts): one
    row holding sim-core's canonical encoding (SC-0003), written whole when it changes. A save
    made before PL-M19 has no row and reads as no group founded."""

    __tablename__ = "legitimacy"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    record_json: Mapped[str] = mapped_column(Text)


class HolidayRow(Base):  # PL-M17
    """A Holiday the player started (TST formulas.md 17.1): not game state. While `active`, each
    `step` plays one Continue; it ends at `until_turn` or at the first interruption, whose
    reason is kept. The start's shown figures (`start_json`) feed the summary."""

    __tablename__ = "holiday"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    active: Mapped[bool] = mapped_column(Boolean)
    start_turn: Mapped[int] = mapped_column(Integer)
    until_turn: Mapped[int] = mapped_column(Integer)
    stop_severity: Mapped[str] = mapped_column(String(10))
    stop_for_approvals: Mapped[bool] = mapped_column(Boolean)
    stop_for_council: Mapped[bool] = mapped_column(Boolean)
    stop_requested: Mapped[bool] = mapped_column(Boolean)
    cash_warned: Mapped[bool] = mapped_column(Boolean)  # the cash stop fires once a holiday
    start_json: Mapped[str] = mapped_column(Text)
    reason: Mapped[str] = mapped_column(String(20))


class HolidaySummaryRow(Base):  # PL-M17
    """'While you were away': one per finished holiday, for the inbox (not game state)."""

    __tablename__ = "holiday_summary"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    turn: Mapped[int] = mapped_column(Integer, index=True)  # the month it ended on
    body_json: Mapped[str] = mapped_column(Text)


# --- PL-M10c: v1 rule fixes (schema v19, 0019_rule_fixes). ---


class UnpaidRow(Base):  # PL-M10c
    """A cost a phase did not pay this month for want of dirty cash (`Books.unpaid`): not owed,
    kept for Explain and the month's report."""

    __tablename__ = "unpaid_cost"
    kind: Mapped[str] = mapped_column(String(20), primary_key=True)
    target: Mapped[int] = mapped_column(Integer, primary_key=True)
    turn: Mapped[int] = mapped_column(Integer)
    cents: Mapped[int] = mapped_column(BigInteger)


class ColleaguePairRow(Base):  # PL-M10c
    """Two members who work together (sim-core's `ColleaguePair`, a < b). `value` and `start`
    are true values: only the pair's label is ever shown."""

    __tablename__ = "colleague_pair"
    a: Mapped[int] = mapped_column(Integer, primary_key=True)
    b: Mapped[int] = mapped_column(Integer, primary_key=True)
    value: Mapped[float] = mapped_column(Float)
    start: Mapped[float] = mapped_column(Float)
    since_turn: Mapped[int] = mapped_column(Integer)


# --- PL-M16: influence and corruption (schema v20, 0020_influence). ---


class InfluenceRow(Base):  # PL-M16
    """Plaza's `influence` sub-state (reach lines, the month's relief, exposures): one row
    holding sim-core's canonical encoding (SC-0003), written whole when it changes. A save made
    before PL-M16 has no row and reads as no reach bought. A line's `turned` flag is hidden
    (SC-0008): stored here, never served."""

    __tablename__ = "influence"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    record_json: Mapped[str] = mapped_column(Text)


# --- PL-M14: corridors (schema v23, 0023_corridors). ---


class CorridorsRow(Base):
    """Plaza's `corridors` sub-state (regions entered, flows, alliance offers): one row holding
    sim-core's canonical encoding (SC-0003), written whole when it changes. A save made before
    PL-M14 has no row and starts its flows in its next month."""

    __tablename__ = "corridors"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    record_json: Mapped[str] = mapped_column(Text)


class AbroadRow(Base):
    """Plaza's `abroad` sub-state (PL-M14b, schema v25: export markets, cash and sell caps in
    each, price factors, Europe's agency): one row, as `CorridorsRow`."""

    __tablename__ = "abroad"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    record_json: Mapped[str] = mapped_column(Text)


class SitdownsRow(Base):  # PL-M15
    """Plaza's `sitdowns` sub-state (the open sit-down, terms, waits and results; schema v26): one
    row holding sim-core's canonical encoding (SC-0003), written whole when it changes. A save
    made before PL-M15 has no row and reads as none held. The record holds hidden values."""

    __tablename__ = "sitdowns"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    record_json: Mapped[str] = mapped_column(Text)

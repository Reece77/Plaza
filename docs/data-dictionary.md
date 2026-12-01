# Data dictionary

Every table and column in a Plaza save (`saves/<slug>.plaza.sqlite`), schema v1 (migration `0001_initial`, PL-M0). Money is integer cents (US dollars); turn 0 is the save's `start_year`/`start_month` (January 2006 for the standard campaign). Kept current with every migration.

## save_meta (one row, id 1; updated in place)

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer | Always 1 |
| name | string(80) | The save's name (its slug at creation) |
| game | string(20) | `plaza` (sim-core's `SaveMeta.game`) |
| master_seed | bigint | The master seed minus 2^63 (SQLite integers are signed 64-bit; seeds are 0..2^64-1) |
| start_year, start_month | integer | The month of turn 0 |
| start_turn | integer | The first turn played (0) |
| current_turn | integer | The next turn to play; after the campaign's last month, one past it |
| status | string(20) | `active` or `campaign_complete` |
| scenario_id | string(40) | The scenario in `scenarios.yaml` (`standard`) |
| difficulty | string(20) | `lieutenant`, `boss` or `kingpin` |
| ironman | boolean | Ironman mode (off by default; ADR PL-0011) |
| campaign_turns | integer | Months in the campaign (360) |
| ended_turn | integer, null | The last turn played once the campaign is complete |

## organisation (current state; the player's is id 1)

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer | The organisation's id; the ledger's `entity_id` |
| name | string(120) | The organisation's name |
| leader_name | string(120) | The leader's name |
| background | string(40) | The leader's background id in `scenarios.yaml` |
| is_player | boolean | True for the player's organisation |

## ledger_entry (append-only)

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer | Row id (posting order) |
| turn | integer, indexed | The turn the entry belongs to (turn 0 for the starting stake) |
| entity_id | integer, FK organisation.id | The organisation whose books it is in |
| book | string(20), indexed | `dirty` or `clean` (ADR PL-0003); every line's account is in this book |
| memo | text | What the entry records |
| link | string(80), null | Shared by the two entries of one laundering bridge transfer; null otherwise |

## ledger_line (append-only)

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer | Row id |
| entry_id | integer, FK ledger_entry.id | Its entry |
| account | string(40), indexed | An account code from `accounts.yaml` (D... dirty, C... clean) |
| amount_cents | bigint | Debit positive, credit negative; an entry's lines sum to zero |
| currency | string(3) | `USD` |
| dims_json | text | Reporting dimensions as a JSON list of [name, value] pairs (empty at PL-M0) |

## turn_snapshot (append-only; one row per organisation per turn)

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer | Row id |
| turn | integer, indexed | The turn played |
| entity_id | integer, FK organisation.id | The organisation |
| kpis_json | text | KPI name to value at the month's close: `dirty_cash_cents`, `clean_cash_cents` |

## turn_log (append-only)

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer | Row id |
| turn | integer, indexed | The turn |
| entity_id | integer, null | The organisation it concerns, if any |
| kind | string(60) | The item's kind |
| message | text | Plain text |
| template | string(60), null | Inbox template key; null for turn-log only |
| params_json | text | Template parameters as a JSON list of [name, value] pairs |
| link_kind, link_id | string(40) null, integer null | The screen and record the item links to |

No turn writes a log item at PL-M0.

## person (schema v2, PL-M1a; current state, rewritten each turn)

A member of the organisation: a sim-core `Person` (`simcore.people.models`). Hidden true values are stored here like every other value; only the API's views (`plaza.sim.member_views`) decide what is shown, and they never show the columns marked hidden (SC-0008).

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer | The person's id (the leader is 1) |
| first_name, last_name | string(80) | Generated names; the leader's is the player's |
| birth_turn | integer | The turn of birth (negative before January 2006) |
| role | string(40) | The role in `roles.yaml` (spec 5.2) |
| level | string(40) | The rank in `roles.yaml` (a sim-core level) |
| potential_ability | float | **Hidden.** Potential ability, 10-200 |
| interests_json | text | Interest keys, JSON list |
| work_style | string(40) | Work style key |
| tags_json | text | **Hidden until revealed.** Behaviour tag keys (none at PL-M1a) |
| tier | string(40), null | Unused by Plaza (sim-core's drawn tier) |
| admissions_json | text | Unused by Plaza (empty list) |
| city | string(80) | Unused at PL-M1a (empty) |
| strain | float | Strain, 0-100 |
| burnout_since, last_burnout_turn | integer, null | Current burnout's start, and the latest burnout's start |
| book_cents | bigint | Unused by Plaza (0) |
| portability_bp | integer, null | **Hidden.** Unused by Plaza (null) |
| is_founder | boolean | True for the leader |
| founding_member | boolean | True for the leader |
| background | string(40), null | The leader's background; null for others |
| real | boolean | Always false (no real people, ADR PL-0008 section 3) |

## person_attribute (schema v2; current state)

| Column | Type | Meaning |
| --- | --- | --- |
| person_id | integer, key | The person |
| kind | string(20), key | `skill`, `personality`, `hidden` (**hidden**: informant risk among them), `familiarity` or `familiarity_peak` |
| key | string(40), key | The attribute's key in its data file |
| position | integer | Its place in the data file's order (the order of draws) |
| value | float | The true value, 1-20 |

## employment (schema v2; current state)

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer | Row id |
| person_id | integer, indexed | The person |
| entity_id | integer, indexed | The organisation |
| start_turn | integer | The turn they joined |
| end_turn | integer, null | The turn they left |
| status | string(20) | `active`, `notice` or `ended` |
| end_reason | string(40), null | Why they left (from PL-M1b) |
| salary_cents | bigint | Unused until pay (PL-M1b) |

## reveal_state (schema v2; current state)

What one observer (an organisation) knows of one person.

| Column | Type | Meaning |
| --- | --- | --- |
| observer_id, person_id | integer, key | The observer and the person |
| profile_revealed_turn | integer, null | Interests and work style are shown from this turn |
| revealed_tags_json | text | Revealed tags, JSON list of [tag, turn] |

## reveal_record (schema v2; current state)

| Column | Type | Meaning |
| --- | --- | --- |
| observer_id, person_id, key | key | The observer, the person, the attribute (`potential_ability`, a skill or personality key; never a hidden trait) |
| position | integer | Its place in sim-core's reveal order |
| hw | float | Half-width of the shown range |
| offset | float | Centre offset, -0.5 to 0.5 |
| last_updated_turn | integer | The turn it last narrowed |

## Schema v3 (migration 0003, PL-M2): the structure, seats and the decision log

Current-state tables, rewritten each turn and after each player action, unless marked history.

### org_counters

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | Always 1 |
| next_unit_id, next_plan_id, next_pitch_id | integer | The next ids sim-core's org and leadership sub-states hand out |

### org_unit

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | Unit id |
| entity_id | integer, indexed | The organisation |
| kind | string(20) | `crew`, `cell` or `region` (org.yaml) |
| name | string(64) | Unique among the organisation's active units |
| parent_id | integer, null | The unit it sits under; null: under the leader |
| leader_id | integer, null | The member who leads it |
| created_turn | integer | The turn it was made |
| area | string(40), null | A region's zone (plazas.yaml zones) |
| status | string(20) | `active` or `dissolved` |
| dissolved_turn | integer, null | The turn it was dissolved |

### org_membership

| Column | Type | Meaning |
| --- | --- | --- |
| person_id | integer, key | The member |
| unit_id | integer | Their unit (members without a row report to the leader) |

### org_person

| Column | Type | Meaning |
| --- | --- | --- |
| person_id | integer, key | The member |
| last_raise_turn, last_promoted_turn | integer, null | sim-core's org facts (used from PL-M1b) |
| accelerated_years | integer | sim-core's org fact (unused by Plaza) |

### org_nudge

| Column | Type | Meaning |
| --- | --- | --- |
| position | integer, key | Order recorded |
| person_id, turn | integer | Who, and the turn recorded |
| points | float | Morale points (applied by morale from PL-M1b; cleared each month until then) |
| reason | string(80) | Why (moved, new leader, unit dissolved ...) |

### hiring_plan

sim-core's `HiringPlan` (delegated recruitment, PL-M2 sub-task 9): `id`, `entity_id`, `owner_id`, `unit_id` (null: the root), `role`, `target`, `channel`, `ratio_bp`, `created_turn`, `status`, `hired`, `closed_turn`, `last_activity_json` (the last month's activity, JSON or null), `focus`, `level` and `hires_json` (person ids hired, JSON list).

### seat_holder

| Column | Type | Meaning |
| --- | --- | --- |
| entity_id, seat, slot | key | The organisation, the seat's key (seats.yaml), slot 0 |
| person_id | integer | The holder |
| appointed_turn | integer | The turn appointed |

### seat_authority

| Column | Type | Meaning |
| --- | --- | --- |
| entity_id, seat, slot | key | The seat |
| enabled | boolean | Whether the holder acts under authority |
| guardrails_json | text | JSON list of [key, value], by key; keys left out are at the seat's default |

### seat_decision

| Column | Type | Meaning |
| --- | --- | --- |
| position | integer, key | Order taken |
| turn, entity_id, seat, slot, person_id | integer/string | When, where and by whom |
| action | string(40) | The action kind taken |
| text | text | What was done, as shown |
| mistake | boolean | Engine-only: never in a view or response (SC-0008) |

### seat_pitch

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | Pitch id |
| pitch_json | text | sim-core's `Pitch` as JSON (none until a later milestone) |

### entity_leadership

sim-core's `EntityLeadership`: `entity_id` (key), `committee_elected`, `committee_proposed`, `last_meeting_turn` (unused by Plaza).

### cell_level

| Column | Type | Meaning |
| --- | --- | --- |
| unit_id | integer, key | A cell |
| level | string(20) | `open`, `standard` or `tight` (ADR PL-0013) |

### decision_log (history, append-only)

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | Row id, in order applied |
| turn | integer, indexed | The turn the action was taken in |
| seq | integer | Its order within the turn, from 0 |
| kind | string(40) | The action kind |
| payload_json | text | sim-core's `action_payload` (replayed with `REGISTRY.from_payload`) |

## alembic_version

Alembic's own table: the save's schema revision.

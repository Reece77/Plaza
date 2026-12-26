# Data dictionary

Every table and column in a Plaza save (`saves/<slug>.plaza.sqlite`), schema v1 (migration `0001_initial`, PL-M0), v2 (`0002_members`, PL-M1a), v3 (`0003_recruitment`, PL-M1b), v4 (`0004_structure`, PL-M2) and v5 (`0005_territory`, PL-M3a), and the later versions in their sections below (v18: `0018_automation`, PL-M17; v19: `0019_rule_fixes`, PL-M10c). Money is integer cents (US dollars); turn 0 is the save's `start_year`/`start_month` (January 2006 for the standard campaign). Kept current with every migration.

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
| campaign_turns | integer | Months in the campaign (360; 720 in dynasty mode, PL-M18) |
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
| kpis_json | text | KPI name to value at the month's close: `dirty_cash_cents`, `clean_cash_cents`, `members` (PL-M1a), `payroll_cents` (the month's pay bill, PL-M1b) |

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

From PL-M1b the people phase and the player's actions write recruitment items (templates `recruits_arrived`, `recruit_joined`, `recruit_declined`, `member_deserted`, `member_left`, `member_lost`, `member_promoted`, `member_role_changed`); an action's items carry the turn it was taken in.

## person (schema v2, PL-M1a; current state, rewritten each turn)

A member of the organisation, or a recruit (from PL-M1b): a sim-core `Person` (`simcore.people.models`). Hidden true values are stored here like every other value; only the API's views (`plaza.sim.member_views`) decide what is shown, and they never show the columns marked hidden (SC-0008).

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
| city | string(80) | The member's region, a zone key of `plazas.yaml` (PL-M1b; empty in PL-M1a saves) |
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
| key | string(40), key | The attribute's key in its data file; for `familiarity` and `familiarity_peak`, a plaza key in `plazas.yaml` (the people areas from PL-M3a, 24 rows each, in plaza id order) |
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
| end_reason | string(40), null | Why they left: `deserted`, `arrested` or `conflict` (PL-M1b) |
| salary_cents | bigint | Pay a year (a whole number of cents a month); 0 for the leader (PL-M1b) |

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
| observer_id, person_id, key | key | The observer, the person, the attribute (`potential_ability`, a skill or personality key, or `fam:<plaza key>` from PL-M3a; never a hidden trait) |
| position | integer | Its place in sim-core's reveal order |
| hw | float | Half-width of the shown range |
| offset | float | Centre offset, -0.5 to 0.5 |
| last_updated_turn | integer | The turn it last narrowed |

## search (schema v3, PL-M1b; current state)

A recruitment search: one region's pool worked by a sponsor through a channel (sim-core's `Search`).

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer | The search's id |
| entity_id | integer, indexed | The organisation |
| role | string(40) | The role recruited for |
| channel | string(40) | `vouched` or `recruiter` (`balance.yaml` `channels`) |
| actor_id | integer | The sponsor (a member; their judgement of talent scouts the pool) |
| opened_turn | integer | When it opened |
| status | string(20) | `open` or `closed` |
| closed_turn | integer, null | When it closed |
| level | string(40), null | Unused by Plaza (recruits' ranks come from `hiring.rank_mix`) |
| tiers_json | text | Unused by Plaza (empty list) |
| plan_id | integer, null | Unused by Plaza |
| region | string(40) | The zone key it recruits in |

## candidate (schema v3; current state)

A recruit in a pool (sim-core's `Candidate`); the person is in `person`.

| Column | Type | Meaning |
| --- | --- | --- |
| person_id | integer, key | The recruit |
| entity_id | integer, indexed | The organisation |
| search_id | integer, indexed | The search that found them |
| channel | string(40) | The search's channel |
| ask_cents | bigint | Pay expected a year (shown a month) |
| created_turn, expires_turn | integer | When they came forward; when they leave the pool unless an offer is pending |
| status | string(20) | `open`, `hired`, `declined` or `expired` |
| resolved_turn | integer, null | When the status last changed |
| interviewed_turn | integer, null | First meeting (needed before an offer) |

## offer (schema v3; current state)

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer | The offer's id |
| entity_id | integer, indexed | The organisation |
| candidate_id | integer, indexed | The recruit (a person id) |
| actor_id | integer | Who made it (the sponsor while a member, else the leader) |
| salary_cents | bigint | Pay offered a year |
| made_turn, start_turn | integer | When made; when the recruit would join |
| status | string(20) | `pending`, `accepted`, `declined` or `withdrawn` |
| resolved_turn | integer, null | When it resolved |
| plan_id, unit_id | integer, null | Unused by Plaza |

## person_state (schema v3; current state)

| Column | Type | Meaning |
| --- | --- | --- |
| person_id | integer, key | The member or recruit |
| energy | integer, null | Unused by Plaza (null) |
| morale | float, null | Morale 0-100; shown only as a band. None for the leader |
| pro_bono_ytd_tenths | integer | Unused by Plaza (0) |

## pay_policy (schema v3; current state)

| Column | Type | Meaning |
| --- | --- | --- |
| entity_id | integer, key | The organisation |
| mode | string(10) | `match`, `lag` or `lead` |
| pct_bp | integer | Pay as basis points of the market rate (match: 10000) |

## sponsor (schema v3; current state)

| Column | Type | Meaning |
| --- | --- | --- |
| person_id | integer, key | A recruited member |
| sponsor_id | integer | The member who vouched for them |

## action_log (schema v3; append-only)

The player's immediate actions in order (TST ADR-0014).

| Column | Type | Meaning |
| --- | --- | --- |
| seq | integer, key | The action's sequence number (its draws use stream `actions` keyed by it) |
| turn | integer, indexed | The turn it was taken in |
| kind | string(40) | `open_search`, `close_search`, `meet`, `check`, `make_offer`, `withdraw_offer`, `set_pay_policy`, `promote` or `change_role` |
| payload_json | text | The action's fields, JSON object |
## Schema v4 (migration 0004, PL-M2): the structure and seats

Current-state tables, rewritten each turn and after each player action. The structure's and seats' actions go to `action_log` (v3) with PL-M1b's.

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

## Schema v5 (migration 0005, PL-M3a): territory

Current state, rewritten each turn and after each action. Only plazas the player holds or claims have a `plaza_hold` row; every other plaza is unaligned (until PL-M7's rivals). The migration brings a save made at v4 forward without a draw: it holds the start plaza at the start values, every person gains `familiarity` and `familiarity_peak` rows for the 24 plazas (1.0, the start plaza at the middle of the rank's home range) and every reveal record set gains `fam:` records (half-width 1.5, or 0 where the observer knows the person exactly; offset 0).

### territory

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | Always 1 |
| home_plaza_id | integer | The home plaza (`plazas.yaml` id): unassigned members work it, and it cannot be released |

### plaza_hold

| Column | Type | Meaning |
| --- | --- | --- |
| plaza_id | integer, key | The plaza (`plazas.yaml` id) |
| holder | integer | The holding organisation's id (the player, 1) |
| claim | boolean | A claim: contested from the start, not yet held; pays no tax (Reece's amendment, 2026-12-02) |
| control_bp | integer | Control, 0-10,000 basis points (shown 0-100) |
| loyalty_bp | integer | Local loyalty, 0-10,000 basis points (shown 0-100) |
| contested | boolean | Contested: a held plaza's control fell below the threshold (it keeps its holder), or a claim |
| tax_level | string(20) | `light`, `standard` or `heavy` (balance `territory.tax_levels`) |
| since_turn | integer | The turn the plaza was claimed, or became held |
| upkeep_cents | bigint | The player's monthly upkeep there (dirty book, `D5600_plaza_upkeep`) |
| patronage_cents | bigint | The player's monthly patronage there (dirty book, `D5700_patronage`) |
| yield_cents | bigint | Last month's plaza tax (dirty book, `D4100_plaza_tax`) |
| last_change_bp | integer | Last month's change in control |
| last_noise_bp | integer | Of that change, the month's noise (stream `plaza`), shown as "local events" in Explain |

### plaza_assignment

| Column | Type | Meaning |
| --- | --- | --- |
| unit_id | integer, key | A crew or cell (`org_unit.id`) |
| plaza_id | integer | The plaza it works; its members, and those of units below it without their own, work there |

## Schema v6 (migration 0006, PL-M3b): products and supply

Current state. The mapper (`plaza.db.supply_io`) writes only rows that change: it reads each table by key, inserts new rows, updates changed columns and deletes rows no longer in the state, so a quiet month writes only the sites, suppliers, stock and market months that moved (Reece, PL-M3b). The migration brings a save made at v5 forward without a draw: it opens the start site in the home plaza (a makeshift cannabis field, `small_lab` for the producer background, worked by the root, book value 0) with no suppliers; the first month played generates the suppliers (stream `supplier`, turn -1) and fills the site's inputs. Quantities are abstract lots and supply units; every number is a balance-tuned fiction (ADR PL-0008).

### supply_meta

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | Always 1 |
| next_site_id | integer | The id the next site opened takes |

### site

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | Site id, from 1 |
| plaza_id | integer | The held plaza it stands in (`plazas.yaml` id) |
| kind | string | `field`, `small_lab` or `industrial_lab` (balance `supply.site_kinds`) |
| tier | string | `equipment_tiers.yaml` key |
| product | string | `products.yaml` key |
| family | string | `process_families.yaml` key |
| crew_unit_id | integer, null | The unit that works it; 0 for the root (home plaza only); null for none |
| plan_pct | integer | The share of capacity the player plans, 0-100 |
| suppliers_json | text | JSON `[[slot, supplier id], ...]` sorted by slot: `precursor` and the product's reagent categories |
| opened_turn | integer | The turn it opened |
| book_value_cents | bigint | Setup capitalised in `D1200_sites` (0 for the start site) |
| last_turn | integer | The last month it worked; -1 before its first |
| last_crew_weight_c | integer | That month's crew weight by role, in hundredths |
| last_crew_bp | integer | The crew factor, 0-10,000 |
| last_coordination_bp | integer | The coordination factor as shown (ADR PL-0013) |
| last_wanted_lots | integer | What it set out to make |
| last_supplied_bp | integer | The share of the scarcest input delivered |
| last_output_lots | integer | Lots made |
| last_output_noise_bp | integer | The month's draw on output (stream `production`) |
| last_quality_bp | integer | Quality made, 0-10,000 |
| last_quality_noise_bp | integer | The month's draw on quality |
| last_supply_cents | bigint | Supply bought that month |
| last_running_cents | bigint | Running cost that month |

### supplier

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | Supplier id |
| name | string | A fictional trade name |
| node_kind | string | `precursor` or `category` |
| node | string | The precursor or reagent category key it supplies |
| source_region | string | The node's source region |
| price_bp | integer | Its price factor on the node's cost |
| reliability_bp | integer | **Hidden** (SC-0008): the chance it delivers an order in full. Stored, never served |
| available_turn | integer | The first turn it trades (its node's month); 1,000,000 once it stopped supplying the node when a control landed (PL-M12) |
| months_ordered | integer | Months the organisation has ordered from it |
| units_ordered | bigint | Supply units ordered, all months |
| units_delivered | bigint | Supply units delivered, all months |
| last_ordered | integer | Units ordered last month (0 if none) |
| last_delivered | integer | Units delivered last month |

### stock

| Column | Type | Meaning |
| --- | --- | --- |
| product | string, key | `products.yaml` key |
| lots | bigint | Lots on hand in the producing region (from PL-M3c, the **home** stock; lots that have reached a market are in `market_stock`) |
| quality_bp | integer | Their mean quality, weighted by lots |
| ever_sold | boolean | Whether the product has sold (the first-sale inbox item) |
| cost_cents | big integer | The mean cost a lot of every lot owned (PL-M10c, schema v19; see the v1 rule fixes section) |

### market_month

One row per market and product traded: the last month only (history is in `turn_snapshot`'s `production` KPIs).

| Column | Type | Meaning |
| --- | --- | --- |
| market_id | integer, key | `markets.yaml` id |
| product | string, key | `products.yaml` key |
| turn | integer | The month |
| index | integer | The demand index (held at its last year after it) |
| demand_lots | bigint | Demand that month |
| demand_noise_bp | integer | The month's draw on demand (stream `market`) |
| sold_lots | bigint | Lots the organisation sold |
| quality_bp | integer | Their quality (0 if none sold) |
| price_cents | bigint | The price a lot |
| revenue_cents | bigint | Sales, posted to `D4000_sales` (from PL-M3c against `D1050_cash_away`) |
| transit_cents | bigint | PL-M3b's placeholder transit cost; 0 from PL-M3c (the routes' haul and tolls replace it) |

### sell_cap

| Column | Type | Meaning |
| --- | --- | --- |
| product | string, key | `products.yaml` key |
| lots | bigint | The most lots to sell a month; no row means no cap |

## Schema v7 (migration 0007, PL-M4): two books

Current state. The mapper (`plaza.db.books_io`) writes only rows that change, as PL-M3b's does. The migration brings a save made at v6 forward without a draw: it writes the `books_meta` row with no fronts, financiers or loans; the first month played generates the financiers (stream `financier`, turn -1, the same draws as New game). Every amount is integer cents and every rate a balance-tuned fiction (ADR PL-0008). `-1` in a turn column means "not yet".

### books_meta

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | Always 1 |
| next_front_id | integer | The id the next front bought takes |
| next_loan_id | integer | The id the next loan takes |
| last_theft_turn | integer | The last month the theft draw ran (-1 before the first) |
| last_theft_chance_bp | integer | That month's theft chance on the dirty cash held |
| last_theft_cents | bigint | Dirty cash lost to theft that month (0 if none) |
| cost_mark_cents | bigint | Dirty costs posted, all time, at the last books phase (the transfer to the clean book excepted) |
| last_month_costs_cents | bigint | Dirty costs posted between the last two books phases (the months-of-cash KPI) |

### front

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | Front id |
| type | string | `front_types.yaml` key |
| plaza_id | integer | The held plaza it trades in |
| opened_turn | integer | The month it was bought |
| book_value_cents | bigint | Its value in `C1100_fronts` (0 for the Accountant's free front) |
| planned_cents | bigint | The dirty cash the player wants it to take a month |
| exposure_bp | integer | 0-10,000: stored for PL-M5's heat; shown as a band |
| frozen_until | integer | It takes nothing while the month is before this (an audit); -1 if never frozen |
| last_turn | integer | The last month it ran (-1 before the first) |
| last_revenue_cents | bigint | That month's lawful revenue (`C4000_front_revenue`) |
| last_revenue_noise_bp | integer | The month's draw on revenue (stream `laundering`) |
| last_costs_cents | bigint | Its lawful costs (`C5000_front_costs`) |
| last_plausible_cents | bigint | Revenue × the type's plausible share |
| last_ceiling_cents | bigint | Plausible × the type's ceiling: the most it could take |
| last_available_cents | bigint | Dirty cash available when it ran (0 when frozen) |
| last_taken_cents | bigint | Dirty cash it took |
| last_fee_cents | bigint | The fee, posted in the dirty book (`D5910_laundering_fees`) |
| last_leakage_cents | bigint | Lost crossing the type's bridge |
| last_arrived_cents | bigint | What arrived in clean cash: taken − fee − leakage |
| last_exposure_delta_bp | integer | The month's change in exposure |
| last_audit_chance_bp | integer | The month's audit chance |
| last_audited | boolean | Whether it was audited that month |
| last_penalty_cents | bigint | The audit penalty (`C5100_audit_penalties`) |
| dirty_paid_cents | bigint | Dirty cash bridged to buy it, 0 when bought with clean cash (v10, PL-M5a: a heat source in its first month) |

### financier

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | Financier id |
| name | string | Generated name |
| rate_bp | integer | Interest a month (after any rises for defaults) |
| limit_cents | bigint | The most it will have outstanding |
| term_months | integer | A loan's term |
| patience | integer | **Hidden** (SC-0008): missed instalments tolerated before it lends no more; stored, never served |
| loans_made | integer | Loans made to the organisation |
| loans_repaid | integer | Loans repaid |
| missed | integer | Instalments missed, all loans |
| defaults | integer | Loans defaulted |
| last_default_turn | integer | The month of the last default (-1 if none) |

### loan

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | Loan id |
| financier_id | integer | The lender |
| opened_turn | integer | The month it was taken |
| principal_cents | bigint | Borrowed |
| outstanding_cents | bigint | Owed now (`D2100_financier_loans`), with any interest added |
| principal_share_cents | bigint | Principal due a month (the borrowed amount over the term, rounded up) |
| months_left | integer | Months of the term left |
| status | string | `open`, `repaid` or `defaulted` |
| missed_in_row | integer | Instalments missed in a row |
| last_turn | integer | The last month an instalment fell due (-1 before the first) |
| last_interest_cents | bigint | That month's interest (paid, or added when missed) |
| last_principal_cents | bigint | That month's principal paid |
| last_missed | boolean | Whether that instalment was missed |

### pay_owed

| Column | Type | Meaning |
| --- | --- | --- |
| person_id | integer, key | The member owed |
| owed_cents | bigint | Pay owed (`D2200_pay_owed`) |
| months_owed | integer | Months in which pay went unpaid |

### court_record

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | Record number |
| turn | integer | The month of the seizure |
| kind | string | `dirty_cash`, `product`, `front` or `clean_cash` |
| target | integer | The front or product id; 0 for cash |
| amount_cents | bigint | The value seized |

## Schema v8 (migration 0008, PL-M3c): logistics

Current state, written through the row sync (`plaza.db.rows`, sections `logistics_meta`, `routes`, `in_transit`, `results`, `market_stock`); `plaza.db.logistics_io.write_logistics` is the reference writer, changed rows only. The migration adds no row: a save made at v7 loads with no routes and `started` false, and its first month played opens the start route (no draw). Lots and cents are balance-tuned fictions (ADR PL-0008).

### logistics_meta

One row (id 1): counters, flags and the month's totals for the `logistics` KPIs.

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | Always 1 |
| next_shipment_id | integer | The next consignment's id (the key of stream `shipment`) |
| started | boolean | The start route has been opened |
| ever_cash_home | boolean | Cash has come home once (the first-cash inbox item) |
| month_turn | integer | The month the totals below belong to (-1: none yet) |
| lots_shipped | bigint | Cargo lots that left home that month |
| lots_lost | bigint | Lots lost that month (flow's flat share and named results) |
| named | integer | Named shipments that left that month, cargo and cash |
| cash_home_cents | bigint | Cash that reached home |
| cash_lost_cents | bigint | Cash lost in flow or named results |
| cost_cents | bigint | Haul, tolls and cash runs, posted to `D5200_logistics` |
| stage | integer | The organisation's stage that month (1-4, spec 3) |
| by_product_json | text | `[[product, lots shipped, haul and tolls], ...]` for the margin Explain |

### open_route

| Column | Type | Meaning |
| --- | --- | --- |
| route_id | integer, key | `routes.yaml` catalogue id |
| crew_unit_id | integer, null | The unit crewing it (0: the root; null: uncrewed) |
| loads_json | text | `[[product, lots], ...]`: a set monthly load; a product not listed goes "all it can carry" |
| cash | boolean | Brings dirty cash home |
| opened_turn | integer | The month it opened |
| last_turn | integer | The last month it ran (-1: none) |
| last_crew_weight_c | integer | The crew's role weight, in hundredths |
| last_crew_bp | integer | The crew factor |
| last_coordination_bp | integer | The coordination factor (ADR PL-0013) |
| last_capacity_lots | integer | Lots it could carry |
| last_cash_capacity_cents | bigint | Cash it could carry |
| last_lots | integer | Lots that left on it |
| last_lost_lots | integer | Lots its flow lost |
| last_cash_cents | bigint | Cash that left on it |
| last_haul_cents, last_toll_cents, last_cash_cost_cents | bigint | Its costs that month |
| last_transit_months | integer | Months in transit |
| last_risk_bp | integer | The stored seizure risk (read from PL-M5) |

### consignment

Cargo or cash in transit. A named one's outcome is drawn when it leaves and not served until it is due.

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | The shipment id |
| route_id | integer | `routes.yaml` id |
| kind | string | `cargo` or `cash` |
| product | string | `products.yaml` key (empty for cash) |
| lots | bigint | Lots carried (after flow's loss) |
| quality_bp | integer | Their quality |
| cents | bigint | Cash carried (after flow's loss) |
| departed_turn | integer | The month it left |
| due_turn | integer | The month it arrives (moved on once by a delay) |
| named | boolean | A named shipment (a fixture) |
| crew_unit_id | integer | The crew at departure (-1: none; 0: the root) |
| crew_weight_c | integer | The crew's weight, hundredths |
| crew_bp | integer | The crew factor |
| value_cents | bigint | Value at the reference price (or the cash) |
| outcome | string | Drawn outcome: arrived, delayed, partly_seized, seized, stolen |
| loss_share_bp | integer | The share a partial seizure takes |
| delayed | boolean | Already held back by its delay |

### shipment_result

Every named shipment once resolved (the fixture list, kept whole).

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | The shipment id |
| route_id | integer | `routes.yaml` id |
| kind | string | `cargo` or `cash` |
| product | string | Product key (empty for cash) |
| lots, cents | bigint | What it carried |
| departed_turn, resolved_turn | integer | When it left and resolved |
| outcome | string | arrived, delayed, partly_seized, seized or stolen |
| lost_lots, lost_cents | bigint | What it lost |
| crew_unit_id | integer | The crew at departure (-1: none) |
| value_cents | bigint | Value at the reference price (or the cash) |

### market_stock

| Column | Type | Meaning |
| --- | --- | --- |
| market_id | integer, key | `markets.yaml` id |
| product | string, key | `products.yaml` key |
| lots | bigint | Lots that have arrived and not sold (no row at 0) |
| quality_bp | integer | Their mean quality, weighted by lots |

## Schema v9 (migration 0009, PL-M6): the council

Current state. The mapper (`plaza.db.council_io`) writes only rows that change. The migration brings a save made at v8 forward without a draw: it writes a `council_meta` row that has not started, with no holders; the first council phase or council action starts it with the balance's tribute rule and mandate. Confidences are floats in 0-100 (sim-core's governing body); amounts are integer cents; rates are basis points. `-1` in a turn column means "not yet", and `-1` in a vote column means "not given".

### council_meta

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | Always 1 |
| started | boolean | Whether the council has been started with the balance's rule |
| rate_bp | integer | The tribute rule: the organisation's share of a held plaza's earnings |
| rate_set_turn | integer | The month the rule was last set by a council vote |
| mandate | integer | Plazas the council has approved claiming this year |
| mandate_year | integer | The year the mandate applies to |
| claims_year | integer | The year `claims` counts |
| claims | integer | Plazas claimed this year |
| months_low | integer | Months in a row with mean confidence under the low mark |
| standing | string | The player's standing: `leader` or `holder` (deposed) |
| leader_id | integer | The council's leader: the player, or the challenger who deposed them |
| purse_cents | bigint | The deposed player's share as a holder (`D1400_holder_purse`) |
| sitdowns_used | integer | Sit-downs used before this meeting |
| next_motion_id | integer | The id the next motion takes |
| next_challenge_id | integer | The id the next challenge takes |
| next_splinter_id | integer | The id the next splinter takes |
| game_over | string | Empty, or `no_successor` when succession found nobody |

### plaza_holder

| Column | Type | Meaning |
| --- | --- | --- |
| plaza_id | integer, key | The plaza held |
| person_id | integer | The member who holds it |
| since_turn | integer | The month they were appointed |
| confidence | float | Their confidence in the leader, 0-100 |
| seated | boolean | Whether they hold one of the council's seats |
| weight | integer | Their vote's weight, fixed at the last full reseat |
| last_turn | integer | The month of the last monthly step |
| last_before, last_target, last_after | float | That step's confidence before, its target, and after |
| t_earnings, t_fairness, t_losses, t_relationship, t_appointed, t_heat, t_background | float | The target's terms (the Explain lines); `t_heat` is the organisation's heat band's points from PL-M5a |
| share_12_cents | bigint | The holder's share over the months counted (up to 12) |
| expected_12_cents | bigint | The expected share over the same months |
| months_counted | integer | Months counted (up to 12) |
| lost_12 | integer | Members working the plaza lost in 12 months |
| owed | integer | Members working the plaza owed pay |
| loyalty_lo, loyalty_hi | integer | The holder's loyalty as revealed to the player (1-20) |
| earnings_cents, share_cents, tribute_cents | bigint | The last month's plaza earnings, the holder's share and the tribute |
| rate_bp | integer | The rule that month |

### holder_month

| Column | Type | Meaning |
| --- | --- | --- |
| person_id | integer, key | The holder |
| turn | integer, key | The month |
| plaza_id | integer | The plaza held that month |
| earnings_cents | bigint | The plaza's earnings |
| share_cents | bigint | The share the holder kept (`D5450_holders_share`) |
| lost | integer | Members working the plaza lost that month |

### council_motion

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | Motion id |
| kind | string | `tribute`, `expansion` or `remove_leader` |
| opened_turn | integer | The month it was put on the agenda |
| proposal | integer | The proposed value (a rate in bp, or plazas to claim) |
| standing | integer | The value that holds if it fails |
| threshold_bp | integer | The share of weight needed to pass |
| subject_id | integer | The challenger, for a removal motion; otherwise 0 |
| status | string | `open`, `passed` or `failed` |
| yes_weight, no_weight | integer | The weighted tally |
| resolved_turn | integer | The month it was decided |

### motion_seat

| Column | Type | Meaning |
| --- | --- | --- |
| motion_id | integer, key | The motion |
| person_id | integer, key | The seat's holder |
| weight | integer | The seat's weight when the motion opened |
| paid | boolean | Whether the leader paid them (`D5460_council_payments`) |
| sitdown | boolean | Whether the leader sat down with them |
| fixed | integer | A vote given in advance (1 yes, 0 no, -1 none): the player's own as a holder |
| vote | integer | The vote cast (1 yes, 0 no, -1 not yet) |
| noise | float | The ballot's draw (stream `council_vote`) |

### council_challenge

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | Challenge id |
| challenger_id | integer | The holder who challenges the leader |
| plaza_id | integer | Their plaza |
| opened_turn | integer | The month it was raised |
| motion_id | integer | Its removal motion |
| status | string | `open`, `survived`, `deposed` or `split` |
| resolved_turn | integer | The month it was decided |
| split_chance_bp | integer | The chance the crew split away when the challenge failed |

### splinter

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | Splinter id |
| leader_id | integer | The challenger who led the crew away |
| plaza_id | integer | The plaza they took; it cannot be claimed until PL-M7 |
| members | integer | Members who left with them |
| split_turn | integer | The month they split |
| challenge_id | integer | The challenge that caused it |

### work_plaza

| Column | Type | Meaning |
| --- | --- | --- |
| person_id | integer, key | A member |
| plaza_id | integer | The plaza they worked at the last council phase (a loss counts against its holder) |

### former_holder

| Column | Type | Meaning |
| --- | --- | --- |
| person_id | integer, key | A member removed from a plaza |
| confidence | float | The confidence a later appointment starts from |

## Schema v10 (migration 0010, PL-M5a): heat

Current state. The mapper (`plaza.db.heat_io`) writes only rows that change. Every value here is hidden (SC-0008): the tables are read only to rebuild the state, and no response, Explain, KPI or log line carries one; the player sees bands, trends and shares. Heat is in basis points of the 0-10,000 scale (100 is heat 1). The migration brings a save made at v9 forward without a draw: it writes a `heat_meta` row that has not started and no records, and gives every front `dirty_paid_cents` 0; the first heat phase makes a record at 0 for every member, site, open route and the press, and takes its marks without adding heat for them.

### heat_meta

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | Always 1 |
| org_bp | integer | The organisation's heat as the last heat phase computed it (the council's term reads its band) |
| org_prev_bp | integer | The month before's, for the month's trend |
| org_mean_bp | integer | A moving mean over `heat.trend_months`, for the year's trend |
| leader_mark_cents | bigint | The leader's account at the last heat phase (its rise is a spending source) |
| sitdowns_seen | integer | The council's sit-downs counted at the last council phase |
| contested_seen_json | text | JSON list of plaza ids contested at the last heat phase (a newly contested plaza raises the press) |
| last_turn | integer | The month of the last heat phase, `-1` before the first |
| started | boolean | Whether the heat phase has run once (its marks taken) |

### heat_record

| Column | Type | Meaning |
| --- | --- | --- |
| level | string, key | `person`, `site`, `route` or `press` |
| target_id | integer, key | The member's, site's or route's id; 0 for the press |
| prev_bp | integer | The value before the last heat phase (the month's trend) |
| mean_bp | integer | A moving mean over `heat.trend_months` (the year's trend) |
| last_turn | integer | The month of the last heat phase |

### heat_part

| Column | Type | Meaning |
| --- | --- | --- |
| level | string, key | The record's level |
| target_id | integer, key | The record's id |
| source | string, key | The source (`plaza.sim.heat_state.SOURCES`): a record's value is the sum of its parts |
| bp | integer | The source's part of the present heat (every part decays at the record's rate) |
| added_bp | integer | What the source added last month (negative for relief) |

## Schema v11 (migration 0011, PL-M5b): the agency and enforcement

Current state. The mapper (`plaza.db.agency_io`) writes only rows that change. Hidden values (SC-0008), stored only to rebuild the state and never served: the budget, pressure, capability points, the target table's utilities and terms, a case's true odds, intel, informants and the members who fed a case. The player sees bands, levels, priority levels, warnings and each discovered case's shown range. The migration brings a save made at v10 forward without a draw: it writes an `agency_meta` and an `enforcement_meta` row that have not started and no other rows; the first agency phase starts the agency at its data's levels and applies the shocks already dated, once each.

### agency_meta

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | Always 1 |
| agency_id | integer | The agency (one in v1) |
| budget_c | integer | Hidden: the budget index in hundredths (2006 = 10,000), before the difficulty multiplier |
| budget_prev_c | integer | Hidden: last year's, for the trend |
| pressure_bp | integer | Hidden: political pressure, 0-10,000 |
| pressure_prev_bp | integer | Hidden: last month's |
| priorities_json | text | JSON list of [product key, level bp], each 0-10,000 and independent (PL-M7c), shown as levels 0-100 in 5-point steps |
| era | string | `""` or `extradition` (from the extraditions shock) |
| targets_year | integer | The year of the target table held in `agency_target` |
| last_turn | integer | The month of the last agency phase, `-1` before the first |
| started | boolean | Whether the agency has started |

### agency_capability

| Column | Type | Meaning |
| --- | --- | --- |
| key | string, key | `surveillance`, `informant_programmes`, `financial_intelligence` or `interdiction` |
| level | integer | 0-5, shown |
| points | integer | Hidden: research points |

### agency_shock

| Column | Type | Meaning |
| --- | --- | --- |
| shock_id | string, key | A `policy_shocks.yaml` id the agency has answered |
| seq | integer | The order applied |
| turn | integer | The month it applied |

### agency_target

| Column | Type | Meaning |
| --- | --- | --- |
| kind | string, key | `organisation`, `person`, `site`, `route` or `front` |
| target_id | integer, key | The target's id (the organisation's is 1) |
| attention | integer | 0 none, 1 watched (at or above the warn line), 2 targeted (at or above the open line) |
| case_id | integer, nullable | The case opened on it this December |
| utility_bp | integer | Hidden: the December utility, noise included |
| terms_json | text | Hidden: JSON list of [term, 0-10,000]; Explain shows each by band, never intel |

### enforcement_meta

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | Always 1 |
| next_case_id | integer | The next case's id |
| revealed_json | text | JSON list of member ids an event has revealed as informants |
| cut_out_json | text | JSON list of member ids cut out of the loop |
| custody_case | integer, nullable | The case holding the leader in custody |
| custody_since | integer | The month custody began, `-1` without custody |
| started | boolean | Whether enforcement has started |

### enforcement_case

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | The case (sim-core's `Case.id`) |
| kind | string | The target's kind |
| entity_id | integer | Whose case it is (the player's organisation, 1) |
| subject_id | integer | The target's id |
| opened_turn | integer | The month it opened (December) |
| stage_index | integer | 0 surveillance, 1 investigation, 2 action, 3 indictment, 4 trial |
| stage_until | integer | The stage's last month |
| shown_low_bp, shown_high_bp | integer | The shown odds range (it always contains the truth) |
| true_odds_bp | integer | Hidden: the true odds |
| responses_json | text | JSON list of [stage index, response] |
| outcome | string, nullable | `convicted`, `acquitted`, `plea` or `dropped`; null while open |
| closed_turn | integer, nullable | The month it closed |
| discovered_turn | integer | The month the player learned of it, `-1` while hidden |
| action_turn | integer | The month of its action, `-1` before |
| leader_named | boolean | The leader is named in it (custody at indictment if it progresses) |
| applied | boolean | Its closing outcome has been applied |
| arrested_json | text | JSON list of members it arrested |
| fed_by_json | text | Hidden: JSON list of informants who fed it |

### enforcement_intel

| Column | Type | Meaning |
| --- | --- | --- |
| kind | string, key | The target's kind |
| target_id | integer, key | The target's id |
| bp | integer | Hidden: the agency's intel on it, from informants and informing rivals (capped at `intel_max_bp`; loses `intel_decay_bp` a month, and the row goes at zero, from PL-M10) |

### enforcement_informant

| Column | Type | Meaning |
| --- | --- | --- |
| person_id | integer, key | Hidden: a member the agency has flipped |
| flipped_turn | integer | Hidden: the month they flipped |

### enforcement_suspicion

| Column | Type | Meaning |
| --- | --- | --- |
| person_id | integer, key | A member with a suspicion reading |
| turn | integer | The month of the latest reading |
| low, high | integer | The range, steps 0-4 (none, slight, some, strong, grave); never one step wide |

### enforcement_hold

| Column | Type | Meaning |
| --- | --- | --- |
| hold | string, key | `site_paused` (a raided site makes nothing) or `route_interdicted` (seizure odds raised) |
| target_id | integer, key | The site's or route's id |
| until_turn | integer | The last month it holds |

## Schema v12 (migration 0012, PL-M7a): rival organisations

Current state. The mapper (`plaza.db.rivals_io`) writes only rows that change. Each rival is one row holding sim-core's canonical encoding of its record (SC-0003), so a state read back encodes exactly as written; its figures, council (a sim-core `Body`), pools, capacity, routes, holdings, relations, intel and cooldowns live in that record. Hidden values (SC-0008), stored only to rebuild the state and never served: a rival's heat, morale, intel, last profit and costs, this month's offers, pending amounts and sales, its pools' security, its holdings' control and loyalty, and its figures' leadership and confidence. The player sees names, size and strength bands, plazas, products, moves and History. Each rival also has an `organisation` row (`is_player` false), written before any ledger entry names it; its entries post to the existing chart under its own entity id. The migration creates the tables empty: a save made at v11 gains its rivals at its next month, with the same keyed draws as a new game, and its PL-M6 splinter records become rivals then.

### rivals_meta

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | Always 1 |
| generated | boolean | The five rivals have been generated |
| next_id | integer | The next rival organisation's id (from 100) |
| next_splinter | integer | The next splinter rival's ordinal (its stream key) |
| next_move_id | integer | The next World news line's id |
| next_motion_id | integer | The next rival council motion's id (from 1,000,000) |
| last_splinter_id | integer | The last PL-M6 splinter record already made a rival |

### rival

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | The rival organisation's id (also its `organisation` row and ledger entity) |
| status | string | `active` or `collapsed` |
| record_json | text | The rival's record, sim-core's canonical JSON (includes hidden fields) |

### rival_news

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | The line's id (World news, the last `rivals.news_kept` kept) |
| turn | integer | The month |
| rival_id | integer | The rival it concerns (0: a line about the player's organisation) |
| action | string | The move or outcome: expand, poach, inform, go_quiet, launder, split, raided, convicted, ... |
| target_kind | string | `plaza`, `organisation`, `member`, `rival` or empty |
| target_id | integer | The target's id, or 0 |
| line | text | The outcome in words (outcomes only, ADR PL-0008) |

### rival_history

| Column | Type | Meaning |
| --- | --- | --- |
| year | integer, key | The December's year |
| org_id | integer, key | The organisation (the player's is 1) |
| name | string | Its name that year |
| plazas | integer | Plazas held |
| members_band | string | Size band: handful, crew, network, organisation, empire |
| products_json | text | JSON list of the products it made |
| wars, alliances | integer | Wars and alliances that year (from PL-M7b; 0 before) |

## Schema v13 (migration 0013, PL-M7b): wars and alliances

Current state. The mapper (`plaza.db.conflict_io`) writes only rows that change. Each war is one row holding sim-core's canonical encoding of its record (SC-0003): both sides, the contested plazas, each side's intensity and extra spending, its running totals (cost, members lost, heat, press, starting members, months short of cash) and last month's front on each plaza. Hidden values (SC-0008), stored only to rebuild the state and never served: a front's local-events noise and, on a rival's plaza, its control; a rival side's cost, heat, press and spending. The player sees intensities, the fronts' shift, its own side's figures and a rival's strength as a range. The migration creates the tables empty: a save made at v12 reads as no wars and no alliances, with no draw.

### conflict_meta

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | Always 1 |
| next_war_id | integer | The next war's id |
| next_alliance_id | integer | The next alliance's id |
| betrayals_json | text | JSON list of betrayals: (betrayer, betrayed, turn); an organisation refuses to ally with its betrayer for `alliance.betrayal_years` |
| truces_json | text | JSON list of truces: (a, b, until turn); no war between the two until then |
| offers_json | text | JSON list of a rival's truce offers to the player awaiting an answer: (war id, turn) |

### war

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | The war's id |
| status | string | `active` or `ended` |
| record_json | text | The war's record, sim-core's canonical JSON (includes hidden fields); its end reason is one of truce, exhaustion, collapse, agency, taken, withdrawn |

### alliance

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | The alliance's id |
| a, b | integer | The two organisations (a < b; the player's is 1) |
| since_turn | integer | The month it was formed |

## Schema v15 (migration 0015, PL-M7c): imports

Current state. The mapper (`plaza.db.imports_io`) writes only rows that change. Cocaine is imported: producers in the producing countries offer lots each month, the player buys an offer to a port or crossing over an import lane, and pays for the lots that arrive a month after they arrive, from dirty cash at home. Each producer, consignment in transit and resolved consignment is one row holding sim-core's canonical encoding of its record (SC-0003). Hidden values (SC-0008), stored only to rebuild the state and never served: a producer's reliability and price level, and a consignment's drawn outcome until it resolves. The player sees a producer's record (lots bought, delivered and lost, months paid on time and late), its late-payment step on prices, and the landed cost's range. The migration creates the tables empty: a save made at v13 generates its producers when it is next played, from their own stream, with no other draw.

### imports_meta

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | Always 1 |
| started | boolean | True once the producers have been generated |
| offers_json | text | JSON list of offers: (producer, turn, lots, quality bp, price a lot in cents) |
| payables_json | text | JSON list of money owed: (producer, consignment, cents, due turn) |
| stock_json | text | JSON list of import stock waiting at a delivery plaza: (plaza, product, lots, quality bp) |
| month_json | text | JSON of last month's totals (lots bought, arrived and lost; owed, paid and toll cents) |

### producer

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | The producer's id |
| record_json | text | The producer's record, sim-core's canonical JSON (includes hidden fields): name, region, late-payment step, lots bought, delivered and lost, months on time and late, the current late run and the month it stopped offering |

### import_consignment

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | The consignment's id (from the shipment counter) |
| record_json | text | An import in transit, sim-core's canonical JSON (includes the hidden outcome): producer, lane, delivery plaza, product, lots, quality, price, departure and due months, value, toll and its taker |

### import_result

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | The consignment's id |
| record_json | text | A resolved import, sim-core's canonical JSON: producer, lane, delivery plaza, lots and lots arrived, departure and resolution months, outcome, and whether it was named |

## alembic_version

Alembic's own table: the save's schema revision.

## Schema v14 (migration 0014, PL-M8): events

### events_meta (PL-M8)

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | Always 1 (one row) |
| next_event_id, next_storyline_id, next_queued_id, next_modifier_id | integer | sim-core `EventsState` id counters |

### event (PL-M8)

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | The event's id |
| turn | integer, indexed | The month it is shown in |
| status | string | `pending`, `open`, `answered` or `auto` |
| record_json | text | sim-core's `GameEvent`, canonical JSON: template, severity, subject, words, choices, the answer |

### event_storyline (PL-M8)

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | The storyline's id |
| status | string | `active` or `ended` |
| record_json | text | sim-core's `Storyline`, canonical JSON |

### event_queued (PL-M8)

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | The queued event's id |
| done | boolean | Shown already |
| record_json | text | sim-core's `QueuedEvent` (a raid, a follow-up, a storyline's ending), canonical JSON |

### event_notes (PL-M8)

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | Always 1 (one row) |
| record_json | text | `EventNotes`: the text notes' index, rivals' last size bands, informant clear quarters |

### event_text (PL-M8)

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | The text's id (an `EventNotes` text note) |
| kind | string, indexed | `field_report`, `council_minutes`, `informant_tip` or `year_end_report` |
| turn | integer, indexed | The month it lands |
| title | string | Its title |
| body | text | Its words (template, or an LLM draft that passed the validator) |
| source | string | `template`, `claude` or `mock` |

### llm_call (PL-M8)

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | Autoincrement |
| turn | integer, indexed | The month the call wrote words for |
| purpose | string | `event`, or a text kind |
| model | string | The adapter's model, or `template` |
| prompt_hash | string | SHA-256 of the prompt (the prompt itself is not stored) |
| input_tokens, output_tokens | integer | Token counts |
| cost_cents | real | Real-world spend in fractional cents (the budget meter; not game money) |
| latency_ms | integer | Call time |
| outcome | string | `ok`, `rejected`, `error`, `template` or `budget` |
| reason | text | Why a draft was rejected, or empty |

## Schema v16 (migration 0016, PL-M7d): cut and quality

A save made before v16 has no rows here: every cut reads as none, every reputation starts at `market_quality.reputation.start_bp` when first needed, and harm reads as 0. Reputation and harm values are hidden (SC-0008): the API serves bands, trends and 5% shares only.

### quality_meta (PL-M7d)

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | Always 1 (one row) |
| started | boolean | The sub-state has been started |
| record_json | text | The player's cut levels (`cuts`: market id, product, level; none is not stored), the harm part of each opioid's agency level (`agency_parts`) and the dated level changes (`level_changes`: turn, product, change, part after) |

### quality_brand (PL-M7d)

| Column | Type | Meaning |
| --- | --- | --- |
| owner_id, market_id, product | integer, integer, string; key | The organisation (1 the player, 100+ a rival), the market and the product |
| record_json | text | sim-core's canonical `Brand`: reputation 0-10,000, last month's value and the year's moving mean (hidden), the last turn |

### quality_sale (PL-M7d)

| Column | Type | Meaning |
| --- | --- | --- |
| market_id, product | integer, string; key | The market-product |
| record_json | text | The last month's `SaleMonth`: the player's level, lots taken from stock, lots sold, quality delivered and sold, the price before reputation, the reputation's price and demand factors, the month's demand, and each rival's level, lots sold and quality (hidden) |

### quality_harm (PL-M7d)

| Column | Type | Meaning |
| --- | --- | --- |
| market_id | integer, key | The market |
| record_json | text | sim-core's canonical `Harm`: the index 0-10,000 by source (`organisation`, `rivals`) with this month's rise, last month's value and the year's mean (hidden), the last turn |

## Presentation (schema v17, PL-M9d)

Neither table is part of the game's state: no state digest, golden record or state cache reads them. A save made before v17 has no rows here: its statistics read `rival_history`'s December rows for earlier years, and it reads as a standard start with no token, so it earns no achievements.

### rival_shown (PL-M9d)

One row a month per rival, written in the turn's own transaction (and at a new save's turn 0) from the Rivals screen's own views (`plaza.sim.rivals_views`): shown values only.

| Column | Type | Meaning |
| --- | --- | --- |
| turn, rival_id | integer, integer; key | The month's end and the rival (100+) |
| name | string | The rival's name |
| status | string | `active` or `collapsed`, as the screen shows it |
| size_band | string | The size band (handful, crew, network, organisation, empire) |
| strength_low, strength_high | string, string | The shown strength range's bands (weak, fair, strong, dominant) |
| plazas | integer | Plazas the rival held |

### save_start (PL-M9d)

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | Always 1 (one row) |
| start_id | string | `standard`, or a scenario start's id (`network_2010`, `organisation_2013`) |
| handover_turn | integer | The first month the player plays (0 for a standard start) |
| seed_asked | big integer, nullable | The seed asked for (stored as `seed - 2**63`, as `save_meta.master_seed`); null when none was given |
| seed_used | big integer | The save's master seed (the same encoding); a start may use a derived seed |
| token | string | A random token naming this save file; the profile records it, so a reused save name is a new save |

### The profile file (PL-M9d; not in a save)

`<save_dir>/profiles/<PLAZA_PROFILE or default>.json`, written atomically. `version` (1); `profile` (its name); `earned` (achievement key: save, token, turn, date label, real date, start, difficulty, seen); `saves` (save slug: token, start, handover turn, last month checked) for saves started from New game; `guide` (save token: on, step, done steps, skipped); `help_seen` (help keys opened); `games_started`. An unreadable file is moved aside as `<name>.bad-<date>.json`.

## Delegation (schema v18, migration 0018, PL-M17)

A save made before v18 has no rows in these tables and reads as nothing automated and no holiday; its `turn_log` lines read `in_digest` false.

### automation (PL-M17)

The `automation` sub-state (`plaza.sim.automation.state`), one row, rewritten only when it changed. Shown values and the player's settings only: no owner's quality, area score or right-or-mistake flag is stored (they live for the month in the engine).

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | Always 1 |
| record_json | text | sim-core's canonical `Automation`: `areas` (per area the player touched: owner, limit in cents, priority, whether the owner answers events, guardrails, the month it was given), `proposals` (id, area, owner, month made and month it lapses, the action's kind and fields, commitment in cents, one-off or over the limit, its text, status `waiting`/`approved`/`declined`/`expired`, month answered), `next_proposal_id`, `months` (per automated area and month: owner, decisions, cents committed, proposals made, the digest's lines with each one's commitment and action kind, events answered, "no time", "over budget"; the last `automation.months_kept` months) and `records` (per owner, area and campaign year: months, decisions, events answered, proposals, approved, declined, expired; the last `automation.record_years` years) |

### holiday (PL-M17)

Not game state: the Holiday in progress ("Continue until a date or an interruption"). One row, id 1, when a holiday has been started.

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | Always 1 |
| active | boolean | A holiday is running |
| start_turn | integer | The first month it played |
| until_turn | integer | The last month it may play (the end month the player chose) |
| stop_severity | string(10) | `minor`, `major` or `critical`: an event at or above it stops the holiday (critical always does) |
| stop_for_approvals | boolean | A new proposal stops it |
| stop_for_council | boolean | The December council stops it |
| stop_requested | boolean | The player pressed Stop |
| cash_warned | boolean | The low-cash stop has fired once |
| start_json | text | The figures at the start, for the summary: dirty and clean cash, revenue, members, heat band, and the ids of the members present (so the summary's hires count only those who joined while away) |
| reason | string(20) | Why it stopped (`game_over`, `event`, `proposal`, `cash`, `case`, `war`, `council`, `end`, `stopped`), or empty while running |

### holiday_summary (PL-M17)

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer, key | Autoincrement |
| turn | integer, indexed | The month the holiday stopped after |
| body_json | text | "While you were away": months played; dirty and clean cash, revenue, members and heat band at the start and the end; events answered for the player; proposals made; hires and departures; the stop reason |

### turn_log.in_digest (PL-M17)

| Column | Type | Meaning |
| --- | --- | --- |
| in_digest | boolean, default false | A line an area's owner caused (sim-core's `LogItem.in_digest`): the inbox shows it under the month's digest, not among the month's lines |

## v1 rule fixes (schema v19, PL-M10c)

`0019_rule_fixes` on `0018_automation`. A save made before v19 gains empty tables and a zero mean cost on each product.

### unpaid_cost (PL-M10c)

The month's costs a phase could not pay for want of dirty cash (`Books.unpaid`; ADR PL-0020 section 2). They are not owed: what they would have bought did not happen. Each gate replaces its own kinds' rows each month.

| Column | Type | Meaning |
| --- | --- | --- |
| kind, target | string, integer; key | `site_running` or `site_supply` (a site id), `cargo` (a route id), `upkeep` or `patronage` (a plaza id), `influence` (a plaza id; PL-M16) |
| turn | integer | The month the cost went unpaid |
| cents | big integer | What went unpaid |

### stock.cost_cents (PL-M10c)

| Column | Type | Meaning |
| --- | --- | --- |
| cost_cents | big integer | The product's mean cost a lot over every lot owned (home stock, cargo in transit, market stock, imports at a crossing): a site's supply and running cost over the lots it made, an import's price and toll over the lots that arrived (ADR PL-0020 section 4). 0 in a save made before v19 |

The month's end (phase `inventory`, after the events) sets `D1100_product_inventory` to the lots owned at their mean cost, against the dirty equity account `D3200_inventory_reserve`.

### colleague_pair (PL-M10c)

Two members who work together (sim-core's `ColleaguePair`; ADR PL-0020 section 6), written through the row sync. A save made before v19 has none; its pairs form in the next month played.

| Column | Type | Meaning |
| --- | --- | --- |
| a, b | integer, integer; key | The two people, a < b |
| value | float | The relationship (-100 to 100). A true value: only its label is shown |
| start | float | The value the pair formed at, from the two temperaments; it drifts back toward it |
| since_turn | integer | The month the pair formed |

### plaza_holder.relationship_label (PL-M10c)

| Column | Type | Meaning |
| --- | --- | --- |
| relationship_label | string | The label of the holder's pair with the leader that the council's last step read (hostile, strained, neutral, good, close); "" before v18, when Explain names the loyalty as before |

## Influence (schema v20, migration 0020, PL-M16)

`0020_influence` on `0019_rule_fixes`. A save made before v20 gains an empty `influence` table and loads with no reach bought (the empty sub-state).

### influence (PL-M16)

The `influence` sub-state (`plaza.sim.influence_state`; ADR PL-0016), one row, written through the row sync like PL-M17's `automation`.

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer; key | Always 1 |
| record_json | text | sim-core's canonical `Influence`: `lines` (per plaza and institution type the player has set: points 0-10,000, target level 0-5, the turn its cooldown ends or -1, last month's paid and unpaid cents, the month the target was set, and `turned`, a hidden fact never served), `relief` (the month's relief in force: plaza, odds key, points; `raid_arrests` a count) and `exposures` (each line lost to exposure: month, plaza, institution type, level, whether it had turned) |

### unpaid_cost.kind `influence` (PL-M16)

A new kind on PL-M10c's table: reach a line's cost could not pay for want of dirty cash, one row a plaza (`target` is the plaza id). The line builds nothing that month and decays.

## The leader's life (schema v21, migration 0021, PL-M18)

`0021_leader_life` on PL-M16's `0020_influence`. A save made before v21 gains no rows: it reads as a leader with no recorded life yet and no family, which plays as v1 did. Both sub-states are rewritten only when they changed, as one canonical record each (ADR PL-0021).

### leader (PL-M18)

| Column | Type | Meaning |
| --- | --- | --- |
| id | int | Always 1 |
| record_json | text | sim-core's canonical `Leader` (`plaza.sim.leader.state`): `lives` (one per person the player has played: person id, the months they led, the four persona traits 0-100 and the lean, the latest causes (month, trait, source, points; the last `leader.persona.causes_kept`), the source totals of the current campaign year, energy left, family time, lifestyle, protection, last month's stress parts and the strain before and after the leader phase, the burnout last told and whether it was answered, the month of a rest, warning months and the last answer, gone to ground until, how the term ended), `generations` (person id, from and to month, how it ended, whether an heir), `length` (`standard` or `dynasty`), whether the dynasty was declined, and whether the life has started. Shown values and the player's settings only: no mortality or risk chance is stored. |

### family (PL-M18)

| Column | Type | Meaning |
| --- | --- | --- |
| id | int | Always 1 |
| record_json | text | sim-core's canonical `Family` (`plaza.sim.family.state`): the setting (`none`, `partner`, `partner_children`), the head of the family (the leader's person id), the relationship 0-100 and its months below the floor, `relatives` (index, relation, birth month, parent, name, a partner's start and leaving month, the month an heir came of age, the generated adult heir and what the organisation knows of them before they join, their person id and the month they joined or went their own way), the next index, rival pressure months, the agency's last trace, and the month the family's record ended. A child below `family.adult_age` is an engine record only (a birth month and a parent): no API response, view, prompt or report line reads it (ADR PL-0021; `tests/unit/test_family.py`). |

### automation.tempers (PL-M18)

The `automation` record gains `tempers`: (owner's person id, `cautious`) pairs, sorted by id. An owner not listed is steady (PL-M17's rule); a save before v21 gains an empty list, so every owner stays steady.

### save_meta.campaign_turns and status (PL-M18)

No new column. `campaign_turns` is 360 for the standard campaign and 720 once dynasty mode is chosen (to December 2065). `status` is `campaign_complete` after December 2035 until the player continues as a dynasty (back to `active`) or ends the campaign. Both, with `ended_turn`, are now written after an immediate action as well as after a month (`state_io.write_save_info`), since the choice at the campaign's end is an action.

## Research (schema v22, migration 0022, PL-M11)

`0022_research` on PL-M18's `0021_leader_life`. A save made before v22 gains an empty table and reads as nothing researched. No draw and no data read.

### research (PL-M11)

Plaza's `research` sub-state (`plaza.sim.research.state.Research`; ADR PL-0014) as one record, written by `plaza.db.research_io` when it changed. The brief proposed two tables (`research_node`, `research_project`). One record follows the pattern of the other whole-record sub-states, and the row sync's digest covers it (Decisions made).

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer; key | Always 1 |
| record_json | text | The record: `known` (the player's nodes, each with the month its project completed; founding nodes known by date are not stored), `projects` (the player's, each with its node, branch, start month, progress in bp of the node's months × 10,000, cents paid, researcher id and whether it runs), and `rival_known` and `rival_projects` (the same for each rival, keyed by rival id; hidden values, never shown: the Rival screen reads bands) |

A research instalment the dirty cash cannot pay is an `unpaid_cost` row of kind `research` (target: the node's id), with no schema change. Research payments go to the dirty-book account `D5980_research` (`accounts.yaml`).

## Corridors (schema v23, migration 0023, PL-M14)

`0023_corridors` on PL-M11's `0022_research`. A save made before v23 gains an empty table; its flows start in its next month, named from the same keyed draws as a new game's. No draw and no data read in the migration.

### corridors

One row (id 1) holding the `corridors` sub-state (ADR PL-0015) as sim-core's canonical encoding (SC-0003), synced whole when it changes.

| Column | Type | Meaning |
| --- | --- | --- |
| id | INTEGER | Always 1 |
| record_json | TEXT | `entered`: (region id, turn) in the order entered; `flows`: one record per region not entered (its traffic index and each holder's kind, ordinal, name and share; the figures are hidden); `offers`: alliance offers from rivals (rival id, turn, last month open); `started` |

A region's rivals are ordinary `rivals` rows of kind `regional` or `producer`, written when it is entered.

## The legitimacy exit (schema v24, migration 0024, PL-M19)

`0024_legitimacy` on PL-M14a's `0023_corridors`. A save made before v24 gains an empty table and reads as no group founded; its yearly marks start when it is next played. No draw and no data read.

### legitimacy (PL-M19)

| Column | Type | Meaning |
| --- | --- | --- |
| id | integer; key | Always 1 |
| record_json | text | sim-core's canonical `Legitimacy` (`plaza.sim.legitimacy.state`; ADR PL-0018): the founding month, `businesses` (front id, joining month, clean months, levels with their cost and finishing month, the last reset and its cause), the review (first month, who declared it), the wait, `attempts` (months, outcome, broken conditions), `marks` (each December's laundered and lawful totals in the clean book, the last 11), nearness, the traceable share, the last trace and the exit month. **Hidden:** `trace_chance_bp` |

### Changed values (PL-M19)

- `save_meta.status` gains `lawful_exit`: the campaign ended in a lawful exit, with `ended_turn` its last month.
- `court_record.kind` gains `business`: a trace took part of a business in the lawful group (`target` is the front's id).
- `C1200_legitimate_assets` holds the levels of the group's businesses. No new account.

## Markets abroad (schema v25, migration 0025, PL-M14b)

`0025_abroad` on PL-M19's `0024_legitimacy`. A save made before v25 gains an empty table: no market but the US Southwest is open, and its prices start walking in January 2026 like any other's. No draw and no data read in the migration.

### abroad

One row (id 1) holding the `abroad` sub-state (ADR PL-0015) as sim-core's canonical encoding (SC-0003), synced whole when it changes.

| Column | Type | Meaning |
| --- | --- | --- |
| id | INTEGER | Always 1 |
| record_json | TEXT | `opened`: (market id, turn), in the order opened; `cash`: (market id, cents) of sales waiting there; `sell_caps`: (market id, product, lots); `prices`: (market id, product, basis points of the still price), from January 2026; `agency`: the Continental Narcotics Office's record, as `agency`'s, null until Europe opens (its budget and pressure figures are hidden) |

Stock, sales, rivals' shares, reputation and harm of an export market are ordinary rows of the existing tables, with its market id (2 US Midwest, 3 US East, 4 Europe). The ledger's `D1050_cash_away` stays one account: the total over every market and the road.

## Sit-downs (schema v26, migration 0026, PL-M15)

`0026_sitdowns` on PL-M14b's `0025_abroad`. A save made before v26 gains an empty table and reads as no sit-down held. No draw and no data read in the migration.

### sitdowns

One row (id 1) holding the `sitdowns` sub-state (ADR PL-0023) as sim-core's canonical encoding (SC-0003), synced whole when it changes.

| Column | Type | Meaning |
| --- | --- | --- |
| id | INTEGER | Always 1 |
| record_json | TEXT | `current`: the open sit-down, or null (what it is about, its subject and council member, the counterpart's name, the month, the rounds played with their moves, asks and answers, the facts named, the standing step); `terms`: the agreements that run (what about, subject, member, step, value, first and last month); `waits`: (rival, supplier, producer or member, id, the first month it sits down again); `results`: the last 40 that ended; `next_id`; `proposed_turn` and `proposed_wars`: the wars a truce was proposed in by word that month. **Hidden**, inside `current`: `talk` (sim-core's conversation with its draws), `bar_bp`, `patience`, `chances_bp` |

### Changed values (PL-M15)

- `event_text.kind` gains `sitdown_report`: the report of a sit-down that ended the month before.
- A term's `value` is basis points off a price or toll, or hundredths of support in a council vote. A truce leaves no term: its length is in the truce's own `until_turn`.

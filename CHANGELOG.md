# Changelog

Golden snapshots and the state cache are regenerated only with a line here saying why.

## PL-M3c (logistics)

- Logistics on sim-core v0.4.1 (no core change):
  - **Data:** the route catalogue (nine routes along plaza edges in `routes.yaml`; no maritime or semi-submersible route in v1; air direct), the `logistics` balance section, and the account `D1050_cash_away`. PL-M3b's `supply.transit_cents_per_lot` is removed.
  - **State, actions and phases:** the `logistics` sub-state (open routes, consignments in transit, named results, market stock, the month's totals); the route actions (open, close, crew, load, cash); the logistics phase. Cargo leaves the home stock along each open route, paying haul and tolls. Flow loses a flat share, with no draw. A named shipment draws its outcome when it leaves (stream row 22 `shipment`) and resolves when due. Cash away from home comes back as its own shipment. Sales now sell only the stock that has reached a market, into `D1050_cash_away`.
  - **Views and persistence:** `LogisticsKpis` and `CashAwayKpi`; Explain on a route's cost, transit time, stored risk and capacity; schema v7 (`0007_logistics`; an older save opens the start route in its first month, with no draw), written through the row sync.
  - **API and front end:** the routes, route Explain and Shipments endpoints; routes on the map; the Shipments screen; routes drawn on the Territory map with a route panel; a Logistics card on the Overview; e2e `m3c.spec.ts`, with a fixture save built by `tests/e2e_fixture.py`.
- **Golden snapshots (seeds 1-3) and the state cache re-recorded.** Three things change every month: the logistics sub-state joins the state, haul, tolls, cash runs and losses enter the dirty book, and sales wait for lots to reach the market.
  - **Check before re-recording.** Seeds 1-3 were played for 120 months on `main` (`2c0932f`) and on this branch, both with no player and with PL-M3a.1's load player. The members, recruitment, org, leadership, cell-level, territory and save sub-states were identical. Within `supply`, sites, suppliers, home stock and sell caps were identical. Only the market months moved: sales come a month later, net of the flat loss.
  - **Why other streams are unaffected.** Flow draws nothing. Named shipments draw only on row 22, keyed by shipment id.
- Named-shipment thresholds are calibrated by `tests/logistics_reference.py` and guarded nightly (`tests/integration/test_logistics_nightly.py`). `tests/load.py`'s player takes an optional headcount target, with an unchanged default.

## PL-M3a.1 (turn time)

- Turns and actions run from the save as this process last committed it (`plaza.db.live`: kept per save path and checked against the file's stamp; read once at `open_save`), and write only the current-state rows that changed (`plaza.db.rows`). The full rewrite is kept as the reference (`state_io.write_turn_full`, `write_people`). On PL-M3a decision 18's load (seed 1, 360 months, fsync on), the mean turn fell from 1,821 ms to 79 ms, and year 30's from 3,420 ms to 100 ms. No schema change, no sim-core change.
- **Golden snapshots (seeds 1-3) and the state cache unchanged, not re-recorded.** The golden seeds play through the new path, with `PLAZA_STATE_CACHE_CHECK=1` comparing the kept state with a cold read of the save every month. New equivalence tests compare every table with the full rewrite, month by month (`tests/integration/test_live_saves.py`). The raise-mid-turn and killed-process tests are unchanged.
- `make check-timing` (in `make check`, run alone): year 30 of decision 18's load, every month under 500 ms. `make nightly-timing` (in `make nightly`): the 360-month reading, mean under 250 ms.
- `tag-milestone` accepts a milestone id with digits after its letter (`pl-m3a1-done`), which it had refused after PR #9.

## PL-M3b (products and supply)

- Products and supply on sim-core v0.4.1 (no core change):
  - **Data:** the requires-graph (`precursors.yaml`, `reagent_categories.yaml`, `process_families.yaml`, `equipment_tiers.yaml`), product and market terms, the `supply` balance section, and the accounts `D5800_site_running` and `D5850_site_writeoffs`.
  - **State, actions and phases:** the `supply` sub-state (sites, generated suppliers with a hidden reliability, stock, market months, sell caps); the site actions; the production phase (stream rows 21 `production` and 31 `supplier`); the markets and sales phase (row 20 `market`) posting to the dirty book.
  - **Views and persistence:** `ProductionKpis`; Explain for output, quality and margin; site exposure (ADR PL-0013); schema v6 (`0006_supply`, bringing older saves forward without a draw) with a mapper that writes only changed rows.
  - **API and front end:** the supply chain, sites and markets API; the Supply chain, Sites and Markets screens; the map's site list and a Production card on the Overview; e2e `m3b.spec.ts`.
- **Golden snapshots (seeds 1-3) and the state cache re-recorded.** The supply sub-state joins the state, the start site's supply, running costs, sales and transit enter the dirty book each month, and the production KPIs enter every snapshot.
  - **Check before re-recording.** Seeds 1-3 were played for 120 months on `main` and on this branch with the start site removed. Every member, the org, leadership, cell levels, recruitment and territory sub-states, and every ledger balance, were identical; only the new production KPIs differed.
  - **Why other streams are unaffected.** Suppliers are drawn at turn -1, and production and demand on their own rows, so no earlier stream moves.
- `release_plaza` now refuses a plaza with a site (Reece's decision 10). PL-M3a's release test closes the start site first.

## PL-M3a (territory)

- Sub-task 1: sim-core pinned from v0.4.0 to v0.4.1 (`c974fdd`). 0.4.1 changes only sim-core's CI (SC-0018's downstream gate); its `ui/` and MANIFEST.json are byte-identical to v0.4.0's, so `frontend/src/core/` is not re-copied and `tools/check_ui.py` keeps the same manifest sha256 under the new tag. No result moves: golden snapshots and the state cache pass unchanged, not re-recorded.
- Territory (sub-tasks 2-12): the 24 plazas as live state (`plaza.sim.territory`, `territory_state`, `territory_actions`, `territory_views`): holder, control and local loyalty (0-100), tax level, contested status; claims on unaligned plazas next to a held one (Reece's amendment); the `territory` phase after `people` (stream row 23 `plaza`); plaza tax, upkeep and patronage in the dirty book (new accounts `D5600_plaza_upkeep`, `D5700_patronage`); the plazas as the people areas (familiarity); plaza exposure on the Organisation screen; Explain for control and yield; schema v5 (`0005_territory`, bringing older saves forward without a draw); the live map API, `GET /api/saves/{slug}/plazas/{id}/explain/{control|yield}`, the territory actions, `plaza inspect`'s plazas; the live Territory map and an Overview card; e2e `m3a.spec.ts`.
- **Golden snapshots (seeds 1-3) and the state cache re-recorded** because the territory sub-state joins the state, plaza tax enters the dirty book each month, and members now carry familiarity with the 24 plazas (drawn from sim-core's jumped sub-stream, so no earlier draw moves). Checked before re-recording, against `main` (`cb635b0`) over all 360 months of seeds 1-3 with members' hours held outside any area: every member's skills, personality, hidden traits, potential, strain, rank and role, every non-familiarity reveal record, every employment, the org, leadership, recruitment and cell-level digests, every ledger line other than the three territory accounts, and the payroll, members and coordination KPIs are identical. With hours in plazas (the shipped code), morale's hours term reads the hours worked instead of none (brief, Decisions made 3), so the recruitment digest moves from turn 0 and seed 2 keeps one more member from turn 65.
- Design pack: Reece's amendments of 2026-12-01 copied from the Claude docs, at Reece's instruction: ADR PL-0002 section 5 (the territory phase), PL-0003 section 6 (plaza upkeep and patronage), PL-0009 row 33's key, and spec sections 4.1 (the territory phase) and 9 (the amendment note). Only those passages changed; `test_design_pack.py` and `docs/README.md` carry the new sha256s. The ADR document's proposed PL-0012 is still not copied.

## PL-M2 (cells and structure)

- Sub-task 1: sim-core v0.4.0 taken from PL-M1b's upgrade commit (`66bcddb`, cherry-picked unchanged; the brief's sub-task 1 allows it), so the two lanes share one upgrade.
- The organisation's structure on `simcore.org` (sub-tasks 2-8): `org.yaml` (crews, cells, regions; compartment levels), `seats.yaml` (second-in-command, head of security, chief accountant, head of logistics), balance sections `org`, `compartments`, `seats` and `authority`; stream row 38 `seat_act`; the `org`, `leadership` and `cell_levels` sub-states; the structure's and seats' actions; span of control and manager quality (M_growth into the people phase); exposure and coordination (ADR PL-0013); seat holders acting under authority; the `coordination_bp` KPI.
- Delegated recruitment (sub-task 9): `open_plan` and `close_plan`; a crew or cell leader, or the second-in-command, works a plan each month through PL-M1b's recruitment (sim-core's `work_plans` over Plaza's `Delegation`), and hires join the plan's unit.
- Integration with PL-M1b (merged first): the structure's actions go through PL-M1b's dispatcher, action log and `POST /api/saves/{slug}/actions`; reorganisation nudges are added to PL-M1b's morale after each month (Reece's decision 6).
- Schema v4 (`0004_structure`): the structure and seats. The Organisation and seats API, the Organisation screen with the cell diagram and plans, Coordination on the Overview, and `plaza inspect`'s units and seats.
- **Golden snapshots (seeds 1-3) and the state cache re-recorded** because the structure joins the state and each member's supervisor now sets their growth multiplier (TST 13.5): the new `org`, `leadership` and `cell_levels` sub-states and the `coordination_bp` KPI enter every month, and the `members` digest moves with M_growth (the crew reports to the leader from turn 0). Checked before re-recording, against `main`'s recordings after PL-M1b: every December's balances and the dirty cash, clean cash, members and payroll KPIs are identical on all three seeds; only the `members`, `org`, `leadership` and `cell_levels` digests moved.

## PL-M1b (recruitment, pay and morale)

- Sub-task 1: sim-core upgraded from v0.3.0 to v0.4.0 (`94cb93d`, docs/adoption.md "0.4: Plaza"). The cash KPIs are a `LedgerKpiProvider` reading the closing balances (replacing PL-M0 decision 4's provider built inside the snapshot phase). The chart gives every book a prefix (`C` clean, `D` dirty) with `default_book="clean"`, so the chart itself refuses an account no prefix claims (replacing PL-M0 decision 5's guard); `check_declared` keeps only the accounts.yaml declaration check. `frontend/src/core/` re-copied from `ui/` at the tag (`toSaveSlug(name)`; `NewGameScreen.tsx` calls it unchanged) and `tools/check_ui.py` pins the new manifest. No result moves: golden snapshots and the state cache are unchanged, not re-recorded.
- Recruitment, pay and morale (sub-tasks 2-16) on `simcore.hiring`: regional pools with a sponsor who vouches, offers, monthly pay in dirty cash by role, rank and region (one dirty-book entry per region), morale with fairness and leadership terms, desertion (core row 11 as `desertion`), informant-risk drift when underpaid, promotion and role changes, the arrest and conflict hooks, the player's immediate actions with an action log, schema v3, the Recruitment API and screen, and a `payroll_cents` KPI.
- **Golden snapshots (seeds 1-3) and the state cache re-recorded** because payroll now spends dirty cash every month, the crew deserts over the years, and the new `recruitment` sub-state and `payroll_cents` KPI enter every month's snapshot and digest. Checked before re-recording: the `organisation` and `save` digests are unchanged; and at turns 12, 60 and 360 of seeds 1-3, every member still active has the same skills, personality, hidden traits other than informant risk, strain, rank and reveal ranges as on `main` (`06a8f65`), except three reveal records at turn 360, which narrow more slowly because the organisation's best judge of talent (the reveal's scout) had deserted.

## PL-M1a (members)

- Sub-task 1: sim-core upgraded from v0.1.0 to v0.3.0 (`520374d`, docs/adoption.md "0.2: Plaza" and "0.3: Plaza and Tech Startup Tycoon"). `frontend/src/core/` re-copied from `ui/` at the tag (ranges are `{lo, hi}`; no Plaza file used `attr.ts` or `byStrength`), and `tools/check_ui.py` pins the new manifest. No result moves: golden snapshots and the state cache are unchanged, not re-recorded.
- Members (sub-tasks 2-9): people data, stream row 37 `strain`, the leader and an eight-member starting crew on `simcore.people`, the monthly people phase (growth with learning, strain, the reveal), public member views, schema v2, the People and Person API and screens, and a `members` KPI.
- Design pack: Reece's amendments of 2026-11-30 copied from the Claude docs, at Reece's instruction: spec section 5.1 (stamina under Operations, judgement of talent under Leadership) and ADR PL-0009 (row 37 `strain`). Only those passages changed; `test_design_pack.py` and `docs/README.md` carry the new sha256s. The ADR doc's proposed PL-0012 (not accepted) is not copied.
- **Golden snapshots (seeds 1-3) and the state cache re-recorded** because people now exist: the new `members` sub-state and the `members` KPI enter every month's snapshot and state digest. Checked before re-recording: every month's balances, both cash KPIs and the `organisation` and `save` sub-state digests are identical to the PL-M0 recordings.

## PL-M0b (seed data and the territory map)

- The v1 world as validated data: `plazas.yaml` (24 plazas, 28 edges), `products.yaml`, `markets.yaml` (demand indexes 2006-2016), `routes.yaml`, `agencies.yaml` (one fictional agency) and `policy_shocks.yaml` (18 dated entries, each checked against its source), every value tagged S, D or A.
- `GET /api/saves/{slug}/map` and a read-only, keyboard-navigable Territory map screen.
- No simulation change: golden snapshots and the state cache unchanged.

## PL-M0 follow-up (2026-11-28)

- Content rules: the `lab-quantity` rule is removed at Reece's review of `terms.yaml`. Quantities are game numbers (balance-tuned fictions); the milestone reviewer still checks data files for real figures. The news-level fixture now carries quantities to keep them passing.

## PL-M0 (foundation)

- New repository on sim-core v0.1.0: the design pack copied into `docs/`, the content-rules guard, Plaza's stream table (20-36), the January 2006 calendar, the dirty and clean books with the laundering bridge, the twelve-phase turn, persistence (schema v1), the API and CLI, the LLM seam, the front-end shell and the launcher.
- Golden snapshots for seeds 1-3 (360 empty turns) and the state cache recorded for the first time.

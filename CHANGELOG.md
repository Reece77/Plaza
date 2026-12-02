# Changelog

Golden snapshots and the state cache are regenerated only with a line here saying why.

## PL-M3a (territory)

- Sub-task 1: sim-core pinned from v0.4.0 to v0.4.1 (`c974fdd`). 0.4.1 changes only sim-core's CI (SC-0018's downstream gate); its `ui/` and MANIFEST.json are byte-identical to v0.4.0's, so `frontend/src/core/` is not re-copied and `tools/check_ui.py` keeps the same manifest sha256 under the new tag. No result moves: golden snapshots and the state cache pass unchanged, not re-recorded.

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

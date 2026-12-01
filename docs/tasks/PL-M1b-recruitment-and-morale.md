# PL-M1b: Recruitment, pay and morale (brief)

Dec 1, 2026 · drafted by the PL-M1b session; **approved by Reece as written (2026-12-01)**

**Goal:** the organisation can grow and lose people. The player opens recruitment in a region with a member who vouches for the recruits; the sponsor's judgement of talent sets how much the organisation knows of each. Offers are made and accepted or declined. Every member is paid monthly in dirty cash, by role and rank against the region's rate, posted to the dirty book. Morale follows pay, fairness, prospects and leadership. Low morale and low loyalty lead to desertion. Underpaying raises desertion and the hidden informant risk. The player promotes members and changes their roles. Arrest and conflict can remove members through hooks that PL-M5 and PL-M7 will call. The Recruitment screen shows pools, recruits, offers and pay.

**ADRs:** PL-0001 (decision 1: the upgrade is its own sub-task), PL-0003 (payroll in the dirty book), PL-0009 (stream table), PL-0011 (questions 10, 11 and 16); `sim-core` SC-0002, SC-0004, SC-0006, SC-0008, SC-0015 · **Spec:** §5.2 (ranks and promotion), §5.3 (morale), §5.4 (pay), §5.5 (desertion; loyalty), §5.6 (recruitment), §10.3 (payroll KPI), §17 (Recruitment screen) · **Reuse map:** §1.2 (`hiring/` row), §4 (People, Person, recruitment) · **Core:** `sim-core` v0.4.0 (`94cb93d`) · **Depends on:** PL-M1a (merged) · **Lane:** A

## Out of scope

Defection to a rival with contacts (PL-M7) and flipping for the agency (PL-M5). The causes of arrest and conflict losses (PL-M5, PL-M7): only the hooks are built. Rivals and the agency working the same pools (PL-M5, PL-M7). Cuts and the year-end bonus: there is no income to cut until PL-M3a's plaza tax and PL-M3b's sales (question 6). Exposure from promotion and heat from conspicuous spending (PL-M5): noted, not built. Letting a member go, demotion and dealing with a suspect (PL-M5, questions 11). Cells, crews and delegated recruitment (PL-M2). Plazas as recruitment places (PL-M3a; regions are zones until then, question 2). The leader's energy (TST's model) and delegation (PL-M17). Tags and their reveals (Plaza has no tags yet). No stub modules for any of these.

## Sub-tasks (commit after each)

1. **Upgrade sim-core v0.3.0 to v0.4.0** (*done, `66bcddb`*). Pin `v0.4.0` and lock it.
   - The cash KPIs become a `LedgerKpiProvider` (`ledger_kpis(state, entity, balances)`), registered with the members KPI and built with the closing balances. This replaces PL-M0 decision 4's provider constructed inside the snapshot phase.
   - The chart gives every book a prefix (`C` clean, `D` dirty) and names `clean` as `default_book`. The chart itself now refuses an account no prefix claims, replacing PL-M0 decision 5's guard. `check_declared` keeps only the accounts.yaml declaration check.
   - `ui/` re-copied into `frontend/src/core/` (`toSaveSlug(name)`; `NewGameScreen.tsx` calls it unchanged) and the new manifest pinned in `tools/check_ui.py`.
   - Nothing moved. Golden snapshots and the state cache pass unchanged and were not re-recorded. The CHANGELOG line says so.
2. **Recruitment and pay data.** New `balance.yaml` sections, typed against `simcore.hiring`'s protocols (`RecruitingTerms`, `MoraleSettings`, `ResignTerms`, `ChannelTerms`) and Plaza's own models. All values are placeholders (A) until PL-M10, and the content-rules guard lints them.
   - `regions`: the three zones of `plazas.yaml` (producing region, transit corridor, US Southwest market), each with a pay index (question 2). The organisation's home region is the producing region.
   - `pay`: a monthly market rate by rank, a factor by role, the pay policy's limits (lag, match, lead) and the informant-risk drift (question 4).
   - `hiring`: offer terms (salary, fit and risk weights, the logistic's k and threshold), the lowball ratio, hint bands, the pitch per point of charisma, the recruit's ask noise and the months a recruit stays in the pool.
   - `channels` (question 5): `vouched` (any member vouches: 1-2 recruits, reference-check knowledge) and `recruiter` (a recruiter-role member works the pool: 2-4 recruits, interview knowledge).
   - `morale`: sim-core's terms, plus Plaza's fairness and leadership terms.
   - `desertion`: sim-core's resignation terms. Partner Track's `hiring`, `morale` and `resign` numbers are the starting placeholders, tuned only so a matched-pay crew keeps most members for several years.
3. **Streams.** Offers draw on core row `hiring` (2), key `(offer_id,)`. Morale draws on `morale` (3), key `(person_id,)`. Desertion draws on core row 11 under the alias `desertion`, as PL-0009 names it ("resign 11 → desertion"), key `(person_id,)`. Pools draw on Plaza's row 33 `recruit_pool`, with the key sim-core's batch step uses: `(search_id, 0)` for the batch size and `(search_id, n)` for the n-th recruit (question 1). Player actions draw on `actions` (13), key `(seq,)`. The call-site check covers every new site.
4. **The recruitment sub-state and the context.** A `recruitment` sub-state holds sim-core's searches, candidates, offers and person states (morale), the organisation's pay policy, each search's and each member's region, and each member's sponsor. Its tuples are sorted as `HiringHolder` documents.
   - The members and recruitment sub-states together satisfy `HiringHolder`, through an adapter like PL-M1a's `_Holder`.
   - `PlazaRecruiting` implements `RecruitingContext` in Plaza's words (`HiringText`: "organisation", "deserted", "joined"). `HiringKeys.recruiting` is `charisma`: Plaza has no recruiting skill. `HiringAccounts` uses dirty cash and payroll. `entry` builds dirty-book `LedgerEntry`s, with the region as a dimension. `inbox` builds sim-core `LogItem`s.
   - The leader is a founding member: never paid a salary, no morale, never deserts.
   - Energy is not tracked, so actions cost none. Intakes are not used: there is no yearly intake channel.
5. **Recruitment (spec 5.6).** The player opens a search in a region for a role, naming a sponsor: the leader or any active member. Recruiter-role members may also use the `recruiter` channel.
   - Each month an open search draws a batch from the region's pool (sim-core's `lateral_batches` on `recruit_pool`, with Plaza's `new_person` on the member name pool). The batch is scouted by the sponsor's `judgment_of_talent`, so a better sponsor narrows the recruits' revealed ranges. The channel's knowledge actions apply.
   - A recruit's ask is the region's rate for the role and rank, with noise.
   - The player meets a recruit (sim-core's interview, required before an offer), may check them (reference check), makes an offer, and may withdraw it.
   - An offer resolves the next month. The score comes from the salary against the ask, interests, risk appetite and the sponsor's charisma as pitch. Below the lowball ratio, a recruit always declines. On acceptance the recruit joins at that salary with new-hire morale, keeping their sponsor and region.
   - Recruits who are not hired leave the pool after the shelf months.
6. **Pay (spec 5.4; ADR PL-0003).** A member's market rate is the rank's monthly rate × the role's factor × the region's index. The organisation's pay policy (match, or lag or lead within limits; sim-core's `set_pay_policy`) sets every member's pay as a share of that rate.
   - Pay follows the policy through sim-core's `apply_scale`: it rises with a promotion or a better policy and is never cut.
   - Each month, payroll posts one dirty-book entry per region: debit `D5000_payroll`, credit `D1000_cash` (sim-core's `payroll` with Plaza's `cost_lines`).
   - The starting crew is paid from turn 0 at the match policy. With no income until PL-M3a, payroll runs the stake down (question 3).
   - A `payroll_cents` KPI gives the month's pay bill on the snapshot.
7. **Morale and desertion (spec 5.3, 5.5).** Each month, every member but the leader moves toward a morale target (sim-core's `morale_and_departures`). Its terms:
   - pay against the market rate;
   - interests the role favours;
   - hours against the rank's capacity;
   - prospects: associates and members without an active sponsor lose some;
   - Plaza's **fairness** term: pay below the average for the same rank lowers morale;
   - Plaza's **leadership** term: the leader's leadership against 10.
   Heat enters as `morale_factor` from PL-M5 (1.0 until then).
   Desertion is sim-core's resignation roll: low morale and low loyalty raise it, and burnout doubles it. A deserter leaves after the month's notice (`end_reason` `deserted`).
8. **Underpaying and informant risk (spec 5.4; questions 10).** Each month a member is paid below `pay.informant_floor_bp` of their market rate, their hidden informant risk rises by `pay.informant_drift` × the shortfall, clamped to 1-20.
   - No draw is made. The risk never falls in PL-M1b. PL-M5's agency reads it.
   - It stays a hidden trait (`Person.hidden`, SC-0008): no view, response or prompt sees it.
   - Overpaying costs more and raises nothing else until heat exists (PL-M5).
9. **Promotion and role changes (spec 5.2).** Two immediate actions:
   - **promote** a member one rank, up to council;
   - **change role** to any non-leader role whose minimum rank the member holds.
   Pay follows the policy at once, so a promotion raises the pay bill: the rank's rate is the higher "expectation" (question 7). Morale and growth then follow from the new role and rank.
10. **Members lost (hooks only).** `lose_member(state, person_id, reason)` with reasons `arrested` and `conflict` ends the employment at once and logs the loss as an outcome, with no scene (ADR PL-0008 section 4). It refuses the leader: capture and succession are PL-M18's. Nothing calls it until PL-M5 and PL-M7, and unit tests cover it.
11. **The people phase.** Plaza's `people` phase (PL-0002 section 5) runs, in this order:
    1. notices end;
    2. offers resolve;
    3. pay follows the policy;
    4. payroll is posted;
    5. growth, strain and the reveal (PL-M1a);
    6. morale and desertion;
    7. informant-risk drift;
    8. recruits leave the pool;
    9. new batches arrive.
    Every draw is keyed by its own record, so the order is fixed and documented, but no draw depends on another.
12. **Actions.** Plaza's own action dataclasses: open and close a search, meet, check, make and withdraw an offer, set the pay policy, promote, change role. A dispatcher calls `simcore.hiring.actions` and Plaza's promote and change-role bodies.
    - Each action is immediate (TST ADR-0014): its own transaction, appended to an action log with a sequence number. Its draws use `actions` keyed by that number.
    - Errors are sim-core's `SimError` codes, which the API maps to HTTP 4xx.
13. **Views (SC-0008).** `@view` models for a recruit (revealed ranges, the potential phrase, the ask exactly, sponsor, region, channel and status), a search, an offer with sim-core's hint band (`offer_preview`), and the member's pay and morale band. The member views gain pay, morale band, region and sponsor.
    - Guard tests: no view or response field is hidden.
    - A full API dump of a 24-turn game with searches, recruits, offers, a promotion and underpaid members contains no hidden key and no hidden true value, informant risk included.
14. **Persistence.** Alembic schema v3 adds tables for searches, candidates, offers, person states, the organisation's pay policy, regions and sponsors, and the action log, with mappers both ways. A state read back encodes exactly as the one written. Update `docs/data-dictionary.md`.
15. **API and CLI.**
    - `GET /api/saves/{slug}/recruitment` returns regions and rates, the pay policy, searches, recruits and offers.
    - `POST /api/saves/{slug}/actions` takes one action and returns the new state of what it touched.
    - People and Person gain pay, morale and sponsor.
    - `plaza inspect` prints the monthly payroll and morale bands.
    - Regenerate OpenAPI and the TypeScript client.
16. **Front end.**
    - **Recruitment** is a new screen. It shows the regions with their rates and the pay policy control, and an open-search form (region, role, channel, sponsor). Tables (TanStack) list searches, recruits with ranges and ask, and offers. A recruit's panel offers meet, check and an offer with its hint band.
    - **Person** gains pay, morale, sponsor and region, plus the promote and change-role actions.
    - **People** gains pay and morale columns.
    - The **Overview** gains the payroll.
    - The nav (appended after People, so earlier number keys stay), the palette, and a Playwright smoke test cover recruiting a member end to end: open a search, Continue, meet, offer, Continue, and the member is on People.
17. **Guards and snapshots.**
    - Unit tests: data and protocols, the context, each phase step, the fairness and leadership terms, the drift, the hooks, the actions and their errors, the views, the mappers.
    - Seeded tests: the same seed and actions give the same recruits, offers and desertions.
    - Hypothesis properties over 360 turns: morale stays in 0-100; pay is never negative; payroll entries balance in the dirty book; informant risk stays in 1-20 and never falls; every deserter's employment ends.
    - Golden seeds 1-3 and the state cache are re-recorded once, because payroll now moves dirty cash and morale enters the state. The reason goes in `CHANGELOG.md`, after checking that the members' growth, strain and reveal are unchanged where nobody left.

## Acceptance criteria

- [ ] Sub-task 1: Plaza runs on sim-core v0.4.0 with `LedgerKpiProvider` cash KPIs and a fully prefixed chart. The UI shell matches the v0.4.0 manifest, and nothing moved (*met: `make check` green with golden snapshots and the state cache unchanged*).
- [ ] The player opens a search with a sponsor in any region. Recruits arrive with ranges narrowed by the sponsor's judgement of talent: a better sponsor gives narrower ranges on the same seed (test). Every range contains the true value (property test).
- [ ] An offer is accepted or declined by sim-core's offer score, and a hired recruit appears on People with pay, sponsor and region.
- [ ] Every member but the leader is paid monthly from dirty cash by role, rank and region, in one balanced dirty-book entry per region, and the payroll KPI matches it (test).
- [ ] Morale moves with pay, fairness, prospects and leadership. A lag policy raises desertion and informant risk against match on the same seed (test).
- [ ] Promotion and role change work, respect the minimum ranks, and raise pay per the policy (tests).
- [ ] `lose_member` ends a member's employment for arrest or conflict and refuses the leader (tests).
- [ ] Informant risk and every other hidden value never appear in any API response or prompt input (guard tests and the full dump).
- [ ] The Recruitment screen works end to end in the Playwright smoke test.
- [ ] `make check`, `make e2e` and CI's `check`, `e2e` and `determinism` are green. Golden snapshots and the state cache are re-recorded once, with a CHANGELOG line.
- [ ] Merged through a pull request with `Milestone-Tag: pl-m1b-done`.

## Manual check (Reece)

1. Start a game and open Recruitment. Open a search in the producing region with the cell leader as sponsor, and another with the lookout.
2. Press Continue. The cell leader's recruits show narrower ranges.
3. Meet one recruit and make an offer at the ask. Press Continue. The recruit is on People with pay and a sponsor.
4. Set the pay policy to lag 80% and press Continue for 24 months. Morale falls and some members desert.
5. Promote a member and see their pay rise.
6. Close and reopen the save.

## Questions for Reece (as asked; every default accepted, 2026-12-01)

1. **The pool stream's key.** PL-0009 lists row 33 `recruit_pool` with key `(region, search_id)`. sim-core's batch step (`lateral_batches`) draws with the key `(search_id, 0)` and `(search_id, n)` and takes only the stream's name. A search id is unique, and its region is fixed when it opens.
   - *Default:* use row 33 with the core's key. You amend row 33's key in the PL-0009 Claude doc, as you did for row 37, and the next copy of the pack picks it up.
2. **Regions.** Plaza has no held plazas until PL-M3a.
   - *Default:* regions are the three zones of `plazas.yaml`, with pay indexes 100 (producing region), 130 (transit corridor) and 250 (US Southwest market). The home region is the producing region, where the crew starts.
   - A search may open in any region. PL-M3a may later limit recruitment to held plazas and their neighbours without moving earlier draws.
3. **Paying with no income.** Until PL-M3a's plaza tax, nothing earns. The $100,000 stake is PL-M0's.
   - *Default:* payroll posts in full and dirty cash may go below zero, shown in red on the Overview. The placeholder rates make the stake cover about two years of the starting crew (about $4,000 a month).
   - Missed pay and its morale shock arrive with financiers (PL-M4) or as a follow-up.
4. **Underpaying and informant risk.**
   - *Default:* a deterministic monthly drift of the hidden trait. Below 90% of the market rate, the trait rises by 0.5 × the shortfall's share, so 80% pay adds 0.05 a month, about 0.6 a year. It is clamped to 1-20 and never falls in PL-M1b.
   - Nothing about it is shown (questions 10).
5. **The sponsor.** The sponsor is the search's actor in sim-core: their `judgment_of_talent` scouts the batch, and their charisma is the offer's pitch (Plaza has no recruiting skill). The sponsor stays linked to the recruit. While the sponsor is active, the recruit keeps the prospects term ("a sponsor raises prospects").
   - Two channels: `vouched` (any member; 1-2 recruits, reference-check knowledge) and `recruiter` (recruiter role only; 2-4 recruits, interview knowledge).
   - *Default:* as written.
6. **Cuts.** The roadmap's PL-M1b line says "cuts and pay". Your scope for this session says pay.
   - *Default:* cuts (and sim-core's year-end bonus, which would be zero) wait for income: PL-M3a's tax yield, or PL-M6's tribute and splits.
7. **Promotion.** Spec 5.2: "promotion raises pay expectations and exposure".
   - *Default:* one rank at a time, at once, with pay rising to the new rank's policy rate. Exposure waits for heat (PL-M5).
   - Demotion and letting a member go are out of scope.

## Notes for the session

- `simcore.hiring` is used as released: its phases, actions, formulas, records and hook views. Plaza's rules are its `RecruitingContext`. sim-core files are never edited. A defect goes to Reece.
- `hidden_field()` works without a default at 0.4. If Plaza declares its own hidden field (none is planned: informant risk lives in sim-core's `Person.hidden`), it takes no default, and `simcore.kernel.hidden.hidden_field` joins ruff's `extend-immutable-calls`.
- `simcore.hiring` reads tags `job_hopper` and `lifer`. Plaza has no tags, so both are inert.
- No Inbox screen exists yet (PL-M8/PL-M9). The month's recruitment log items go to `turn_log` as now, and the Recruitment screen lists the latest ones (joined, declined, deserted).

## Decisions made

1. **Upstream commit.** sim-core `v0.4.0` (`94cb93d`), locked in `backend/uv.lock`. Its "0.4: Plaza" adoption steps for books, KPIs and the UI are applied at sub-task 1. The hidden-field step needs nothing until a Plaza hidden field exists. The recruiting step is this milestone.
2. **No result moved at the upgrade.** `make check` passed on v0.4.0 with golden snapshots and the state cache unchanged, so neither was re-recorded at sub-task 1.
3. **The chart's guard (sub-task 1).** With every book prefixed and `default_book="clean"`, sim-core's `Chart.book_of` refuses any account no prefix claims (`BookError: no book for ...`), and `Chart.check` refuses a line outside its entry's book. `check_declared` now only refuses accounts accounts.yaml does not list (a test shows a declared-looking `D1999_unlisted` passes the chart and fails `check_declared`). The data model still requires `D`/`C` prefixes by book.

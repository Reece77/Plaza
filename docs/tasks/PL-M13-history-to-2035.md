# PL-M13: history to 2025, then seeded to 2035 (brief)

Dec 19, 2026 · drafted by the PL-M13 session from Reece's instructions of 2026-12-19; **approved by Reece on 2026-12-19: all eleven defaults accepted**

**Goal:** Plaza's world goes on after 2016. The dossier v2's dated policy and enforcement entries for 2017-2025 are pinned in data at news level, each one tagged S, D or A and verified against its source. Demand for all five products runs to 2025 on the dossier's series, and fentanyl's displacement of heroin follows dossier v2 sections 1.3 and 1.6. From January 2026 to December 2035 the world is **generated**: seeded cycles of enforcement surges, precursor controls, legalisation debates and technology eras, with every probability in data, drawn on the reserved stream row 36 `policy`. No generated entry is presented as a forecast of real policy. ADR PL-0019 is recorded. Nothing in the v1 window (2006-2016) moves, and no target in `docs/balance-targets.md` moves. The 30-year readings PL-M20 will need are added. Year 30 stays under 500 ms a month. The milestone merges as `pl-m13-done`.

**ADRs:** PL-0019 (history to 2035; recorded here), PL-0008 (content rules, in full), PL-0009 (streams: row 36 `policy`, key `(year,)`, already reserved for this), PL-0002 (time model: phase 1 is "world and policy shocks"), PL-0006 (the fictional agency), PL-0011 (setting decisions: "seeded shocks only after 2025"), SC-0002 and SC-0011 (derivation and determinism) · **Spec:** §13 (heat and the agency), §16 (events), §18 (balance) · **Research:** `docs/research/dossier-v2.md` sections 1, 5, 7, 8 and 9 · **Design pack:** "Plaza v2 Design Pack v0.1", sections 2-4 · **Precedent:** PT-M10's dated-then-seeded history, as the roadmap names it; PL-M0b's verification of every policy entry · **Core:** sim-core v1.0.0 with `exact=True`, as pinned; no core change · **Depends on:** v1.0 (`pl-m10-done`), merged · **Lane:** C (runs beside PL-M17, delegation)

## Preconditions (state on 2026-12-19)

| Needed | State |
| --- | --- |
| v1.0.0 merged (`pl-m10-done`) | `main` at `3b58fe9`, merged |
| sim-core pinned at v1.0.0 | `backend/pyproject.toml` pins `@v1.0.0` |
| Stream row for seeded shocks | Row 36 `policy`, key `(year,)`, is in `OWN_ROWS` and PL-0009's table ("seeded policy and enforcement shocks after 2025, v2"). It has no call site yet. |
| The world phase | `turn.world_and_policy_shocks` is a no-op whose docstring already reads "Dated policy and enforcement shocks to 2025, seeded after (PL-M13)" |
| Dated shocks | `policy_shocks.yaml` holds 29 entries from 2005 to 2016. The agency applies the ones it answers (`agency.apply_shocks`, `agencies.yaml` `responses`), and the rivals' violence series reads one entry. |
| Demand | `markets.yaml` ends in 2016. `DemandSeries.index_held` holds each series at its 2016 value "until PL-M13". |

## Rules this milestone works under

- **The v1 window does not move.** The state digest of every December from 2006 to 2016 stays byte-identical for seeds 1-3. So do the state cache's turns 0, 11, 59 and 119, and every golden record from turn 11 to turn 131. A new guard test (sub-task 1) pins these, so the check is a test, not a promise.
- **No target moves.** Each row of `docs/balance-targets.md` is re-read on this branch, on the same players, seeds, horizons and switches, and compared with PL-M10's "Now" column. No band and no way of measuring changes. Only T-M3c-1 to T-M3c-3 read past 2016 (question 1).
- **Data, not code.** Every dated entry, demand point, agency response, cycle probability and effect is in data with its tag. New tunables are in `balance.yaml` or the new `world_cycles.yaml`, each with a comment giving its unit and intent. S and D values are dossier facts, or are derived from them by a stated rule. A values are proposals for PL-M20 to tune.
- **Content rules (PL-0008) bind every new line.**
  - No person is named.
  - No criminal organisation is named. Designations appear as counts only.
  - Encrypted platforms and police operations get generic labels, by Reece's decision recorded in dossier section 9. Their real names stay in the dossier.
  - Precursors are named only as a public control list names them, and are linked to products only by "requires". In PL-M13's titles they appear as "fentanyl precursors" and "amphetamine-type-stimulant precursors" (question 10).
  - Violence appears as an outcome only.
  - Every new data file is listed for content review.
- **Lane C.** PL-M13 owns:
  - the 2017-2025 entries in `policy_shocks.yaml`, and their sources;
  - `markets.yaml`'s points from 2017 and its `last_year`;
  - the agency's responses to entries from 2017;
  - the new `world_cycles.yaml`;
  - `plaza/sim/world.py` (new);
  - the world phase;
  - the seeded branch of `agency.apply_shocks`.

  It shares `turn.py`, `CHANGELOG.md`, `docs/tasks/README.md` and `docs/balance-targets.md` with whichever lanes run beside it. It does not retune any v1 key (PT CLAUDE.md §12 rule 6, by analogy).

## Out of scope

- **Precursor supply effects:** scheduling timelines on named precursors, substitution races, supplier squeezes. These are PL-M12's (precursor eras). PL-M13 pins the dated precursor-control entries as news with agency effects only. PL-M12 attaches its supply effects to the same entry ids.
- **Influence, corruption and political cycles beyond the agency's existing four-year cycle:** PL-M16's.
- **Laundering eras** (dossier section 6): PL-M19's.
- **New corridors, producing regions, Europe and the Andean series** (dossier sections 2-4): PL-M14's.
- **The price walk after 2025** (stream 35 `price`): not in this milestone's roadmap row. Prices keep v1's rules (follow-up 1).
- **Extending the rivals' violence series past 2010** (`rivals.ai.violence_until_year`, a v1 key). Mexico's homicide figures for 2017-2025 are pinned as data that no system reads (follow-up 2).
- **Tuning.** The 30-year readings are readings. PL-M20 sets their bands and tunes.
- **No new screen and no new API route.** The changes to presentation are a report line, a field on the agency's shock list, and the "Generated" badge (sub-task 7).

## The model

### 1. Dated history, 2017-2025 (`policy_shocks.yaml`)

About 40 entries are added after v1's 29, in date order, each in v1's shape:

- `id`, `ym`, `precision`, `kind`, `title`, `effect`, `source`;
- a `verification` block (`checked`, `result`, `note`);
- `figures` where the dossier gives a series.

Two optional fields are new: `in_force_ym`, where the dossier gives a later date in force, and `dossier`, the section reference (for example `5.1`).

| Group (dossier) | Entries |
| --- | --- |
| Precursor and substance scheduling (5.1) | UN listing of two fentanyl precursors, Mar 2017 (in force Oct 2017); US class-wide scheduling of fentanyl-related substances, Feb 2018; UN listing of three amphetamine-type-stimulant precursors, Mar 2019 (in force date A); China's class-wide control, Apr 2019 (effective May); UN listing of a methamphetamine precursor, Mar 2020; US extensions of the class-wide order, Feb 2020 to Mar 2025 (one entry); UN listing of three fentanyl precursors, Mar 2022 (in force Nov 2022); Mexico's precursor-law reform, May 2023; US-China counternarcotics cooperation, Nov 2023; UN listing of 18 precursors including the first pre-emptive family listing, Mar 2024 (in force about Dec 2024, A); China's export-licence catalogue, Apr 2024; China's domestic listing of two fentanyl precursors, Jun 2025; the US law making class-wide scheduling permanent, Jul 2025; China's export licences for 13 precursor chemicals to North America, Nov 2025; Mexico's Senate approves its health-law reform, Dec 2025; US duties citing drug flows, Feb to Nov 2025 |
| Cannabis legalisation (5.2) | Uruguay's pharmacy sales, Jul 2017; California's first sales, Jan 2018; Canada's Cannabis Act in force, Oct 2018; Mexico's Supreme Court rulings, Oct 2018 and Jun 2021; the Michigan vote, Nov 2018; the Illinois law, Jun 2019; four state votes, Nov 2020; four state laws, 2021; Maryland and Missouri, Nov 2022; first sales in the East and Midwest, Dec 2022 to Jan 2023; Ohio, Nov 2023; the federal rescheduling proposal, May 2024; three ballots rejected, Nov 2024 |
| Enforcement and security (5.3) | the US opioid public-health emergency, Oct 2017; Mexico's National Guard (strategy Nov 2018, reform Mar 2019, operations Jun 2019, under the defence ministry Sep 2024); encrypted networks taken down: "a European encrypted-phone network dismantled" (Jul 2020), "a second encrypted service blocked" (Mar 2021), "an encrypted-device company revealed as a police operation" (Jun 2021), "two smaller encrypted platforms taken down" (Sep and Dec 2024); US sanctions order on the drug trade, Dec 2021; El Salvador's state of exception, Mar 2022; Mexico extends the armed forces' public-security period, Nov 2022; Ecuador's internal armed conflict, Jan 2024; the US border emergency and designation order, Jan 2025; eight organisations designated, Feb 2025 (count only); Mexico transfers 29 and then 26 people to US custody, Feb and Aug 2025; seven more designations, May to Dec 2025 (count only); maritime strikes from Sep 2025 (counts only); the "failed demonstrably" determination, Sep 2025; fentanyl designated a weapon of mass destruction, Dec 2025 |
| Series (1.2, 1.3, 5.3) | US overdose death rates 2017-2024 by drug (`figures`); fentanyl's erosion of heroin 2017-2024 (`figures`); Mexico's registered homicides 2017-2025 (`figures`, 2025 preliminary) |

- **Verification.** Each entry is re-opened at its dossier source where this session's network reaches it, and the result is recorded as v1 did: `confirmed`, `partly` or `not_in_source`. Where the source refuses the session, the result is `dossier_checked`: the note gives the dossier's own check and date, and the date's tag follows the dossier (question 11). The dossier's section 8 gaps keep their A tags: the 2019 and 2024 dates in force, and Mexico's December 2025 publication date.
- **Effects.** Each entry's `effect` line gives the dossier's game reading with its tag. Only the entries the agency answers (below) and the demand series act on the game. Every other entry is news.

### 2. Demand to 2025 (`markets.yaml`)

`last_year` becomes 2025. Each series gains nine points, and every row from 2006 to 2016 is unchanged. The rules come from dossier v2 sections 1.6 and 7:

- **Heroin:** dossier v2's game row, 139 × (1 − erosion), which continues v1's own rule (D). 2025 holds at 45, the bottom of section 7 (A).
- **Fentanyl:** v1's 2016 value of 620 (2013 = 100) times the synthetic-opioid death index (D). It is capped from 2023 at its 2022 value, where the death rate stops rising (section 1.6, A). 2024's fall is treated as a supply and enforcement shock, not a demand collapse, so the index holds at the cap (section 1.6, A; question 3). The fall arrives through the agency's responses to the 2023-2025 entries.
- **Methamphetamine and cocaine:** 2016's value × √(death index / 100). This is section 1.6's "halve the logarithmic rise" (A), and it eases in 2024 as section 7 says. 2025 holds at 2024's value, because the 2025 provisional data give no split by drug (A).
- **Cannabis (imported):** 2016's 66 × the CBP marijuana seizure ratio to FY2016 (dossier 4.1, D). This continues v1's calibration on seizures. Its 2017 step, 0.68, matches v1's three-wave rule, 0.875³ = 0.67 (question 4). v1's `legalisation_waves` stay as recorded. The 2018, 2020-21 and 2022-23 waves are pinned as dated entries (news), not as further compounding.

| Year | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Heroin (2006 = 100) | 99 | 87 | 82 | 76 | 64 | 53 | 48 | 45 | 45 | 45 |
| Fentanyl (2013 = 100) | 620 | 899 | 992 | 1141 | 1779 | 2182 | 2269 | 2269 | 2269 | 2269 |
| Methamphetamine (2006 = 100) | 123 | 142 | 157 | 177 | 218 | 251 | 256 | 259 | 231 | 231 |
| Cocaine (2006 = 100) | 41 | 47 | 49 | 51 | 56 | 62 | 66 | 67 | 58 | 58 |
| Cannabis, imported (2006 = 100) | 66 | 45 | 28 | 20 | 21 | 12 | 6 | 5 | 6 | 7 |

From 2026 each index holds its 2025 value, as `index_held` does now. Only the seeded legalisation steps (section 4) move it (question 5). The economy after 2016 shifts sharply toward fentanyl and away from cannabis. That shift is the history. Tuning its scale is PL-M20's.

### 3. The agency's answers, 2017-2025 (`agencies.yaml`, tagged A)

These are the same kinds of response v1 uses: budget, pressure, research points and per-product levels. The magnitudes are in v1's range, 100-point grants and level steps of 500-1,000 bp:

| Entry | Response (A) |
| --- | --- |
| Opioid public-health emergency, Oct 2017 | fentanyl +1,000, heroin +500 |
| US class-wide scheduling, Feb 2018 | fentanyl +500 |
| California sales, Jan 2018; four state votes, Nov 2020; first eastern sales, Dec 2022 | cannabis −500 each (v1's step) |
| UN amphetamine-type-stimulant listing, Mar 2019 | methamphetamine +500 |
| Encrypted network dismantled, Jul 2020; second service blocked, Mar 2021; the covert company revealed, Jun 2021; two platforms taken down, Sep 2024 | surveillance +150, +100, +100 (and informant programmes +50), +100 |
| US sanctions order, Dec 2021 | financial intelligence +150 |
| Mexico extends the armed forces' period, Nov 2022 | pressure +500 |
| US-China cooperation, Nov 2023 | fentanyl +500 |
| US border emergency and designation order, Jan 2025 | budget +1,000, pressure +1,500, era `designation` (question 8) |
| Maritime strikes, Sep 2025 | interdiction +200, pressure +1,000 |
| Fentanyl designated a weapon of mass destruction, Dec 2025 | fentanyl +1,000 |

Levels stay clamped to 0-10,000 as now. No response is dated before 2017, so v1's agency is untouched.

### 4. Seeded cycles, 2026-2035 (`world_cycles.yaml`; stream row 36 `policy`)

- **The calendar.** The generated calendar is a pure function of the save's seed and the data. For each year from 2026 to 2035, in order, the generator draws on `rng.stream(<January of that year>, "policy", year)`. That is one call site, keyed `(year,)` as PL-0009 reserves it, and it uses only exact draws (`random`). Each cycle kind, in data order, always takes the same four uniforms (start, month, variant, outcome), so a year's draw count never depends on its outcomes. The state a kind carries from one year to the next (cooldowns, eras already reached) lives only inside the generation loop.
- **No state, no schema.** Nothing about the calendar is stored. The world phase and the agency recompute it, which costs about 160 uniforms. This keeps the state digest and the save schema unchanged. Applied seeded entries join `AgencyState.shocks` as today, with ids `seeded:<year>:<kind>:<n>`.

| Kind | Starts (A) | Effect (A) |
| --- | --- | --- |
| Enforcement surge | 3,000 bp a year; not within 2 years of the last one's end | the agency's budget +1,000 bp, pressure +1,500 bp, interdiction +100. Two years later an "eases" entry: budget −500 bp |
| Precursor control | 2,500 bp a year; 1-year cooldown | one synthetic product's level +500 (fentanyl 6,000 bp, methamphetamine 4,000 bp). PL-M12 later adds supply effects |
| Legalisation debate | 3,500 bp a year; 1-year cooldown | passes on 4,000 bp: imported cannabis demand −1,000 bp a year, compounding, for 3 years from the next January, and cannabis level −500. Fails: news only |
| Technology era | eras in a fixed order, each once, with an earliest year and a yearly chance: analytics (from 2026, 4,000 bp), digital-asset tracing (from 2028, 3,000 bp); and repeatable network takedowns (from 2027, 2,000 bp, 3-year cooldown) | surveillance +150; financial intelligence +150; surveillance +100 and informant programmes +50 |

A typical decade then holds about two surges, two or three precursor controls, three debates (one or two passing) and three or four technology entries. Each kind lists three to five title variants.

- **No forecast presented as fact.** This is ADR PL-0019 and question 6.
  - A generated entry names no real person, party, government office or statute, and no organisation.
  - Enforcement is the game's fictional agency (PL-0006). Lawmakers and voters are generic ("voters in a southwestern state", "lawmakers in the producer country"), and places are regions of the map.
  - Every generated entry carries `generated: true`. Wherever it is shown, it is marked **Generated**.
  - The first report line of January 2026 states: "From 2026 the world's events are generated for this game. They are not predictions."
  - A unit test lints every variant's title against a list of real offices, statutes and parties (the list is for Reece's review).

### 5. The world phase and its reports

Phase 1, `world_and_policy_shocks`, emits one report line (log item `world_entry`) for each entry that falls in the month. Dated entries are shown from 2017, or from 2006 if the v1 guard holds (question 7), and generated entries from 2026. These lines change no state. The agency goes on applying its responses in phase 2, now for seeded entries too. The agency screen's shock list gains `generated`, shown as the badge. Each line gets a template in the texts data. No event is added and no trigger reads `world_entry`.

## Sub-tasks (commit after each)

1. **The v1 guard and ADR.**
   - Add `tests/unit/test_v1_window.py`. It pins `state_digest` and `sub_digests` for every December from 2006 to 2016 on seeds 1-3, recorded from `main` at `3b58fe9`, and it is re-recorded only with a CHANGELOG line.
   - Record `docs/adr/PL-0019-history-to-2035.md` from the pack's text, with a README row marked "not part of the pack", as PL-0013 is. The pack-hash test joins only the pack's eleven ADRs, so it is unaffected.
   - Copy this brief's row into `docs/tasks/README.md`.
2. **Dated history.**
   - Add the 2017-2025 entries and their sources.
   - Add the optional `in_force_ym` and `dossier` fields in `world_data.py`, and the era `designation` in `ERA_LABELS`.
   - Verify each entry and record the result.
   - Run the content-rules guard over the file.
3. **Demand to 2025.** Add the points in the table above with their tags, set `last_year: 2025`, and update the file's header comments. Add unit tests that the 2006-2016 rows are unchanged and that 2017-2025 follow their stated rules.
4. **The agency's answers** in section 3. Add a test that no response is dated before 2017 beyond v1's.
5. **Seeded cycles.**
   - Write `world_cycles.yaml` with its schema and checks.
   - Write `plaza/sim/world.py` with `calendar(seed_rng, data)` and `entries_in(ym)`.
   - Add the seeded branch in `agency.apply_shocks` and the legalisation step in `index_held`'s caller.
   - Tests:
     - a seeded test: the same seed gives the same calendar, and seeds differ;
     - fixed draw counts;
     - nothing drawn before 2026;
     - Hypothesis: levels stay in 0-10,000, and demand factors stay in (0, 1];
     - the call-site test gains row 36's site;
     - the title lint.
6. **The world phase:** the `world_entry` log item, its text template and the January 2026 notice.
7. **Presentation:**
   - the `generated` field on the agency shock view, then `pnpm gen:api`;
   - the "Generated" badge on the Agency screen's shock list and on the report line;
   - a front-end unit test;
   - `make e2e` unchanged and green.
8. **Re-record and re-read.**
   - The v1 guard and the state cache's turns 0-119 must hold unchanged.
   - Golden snapshots and the state cache's turns 239 and 359 are re-recorded with the CHANGELOG reason.
   - Re-read every row of `docs/balance-targets.md` on seeds 1-40 with `make calibrate`, and give a before/after table (PL-M10's "Now" against this branch).
   - The nightly guard T-M7b-3: seeds 1-10 reach December 2035.
9. **30-year readings for PL-M20.**
   - Add a `--years 30` run of the five strategies, seeds 1-40, events on, to the calibration runner. Write `docs/reports/PL-M13-readings.md`. Add rows to `docs/balance-targets.md` with status "reading (PL-M20)":
     - **T-M13-1:** the generated calendar, entries by kind per game in 2026-2035 (mean, range);
     - **T-M13-2:** each strategy's survival, neither convicted nor deposed, at December 2025 and December 2035;
     - **T-M13-3:** revenue share by product in 2017-2025 and 2026-2035, and fentanyl over heroin;
     - **T-M13-4:** the agency's budget and pressure bands at December 2025 and December 2035 (median);
     - **T-M13-5:** events a year and criticals, 2017-2035, by strategy.
   - If the run takes more than an hour locally, dispatch it as a workflow on the branch (TST rule 7, by analogy).
10. **Timing and close.**
    - `make check-timing` alone: year 30 under 500 ms (seed 9 must still play to December 2035; if it does not, another seed that does, recorded).
    - `make check`, `make e2e`, CI's `check`, `e2e` and `determinism` green.
    - Data dictionary: no schema change expected; confirm.
    - CHANGELOG.
    - Decisions made.
    - Merge by pull request with a merge commit ending `Milestone-Tag: pl-m13-done`, then confirm the tag.

## Acceptance criteria

1. Every 2017-2025 entry in dossier v2 section 5, and the series in 1.2, 1.3 and 5.3, is in `policy_shocks.yaml`. Each has a tag on every value and a `verification` block. A test checks that every entry after 2016 carries `dossier` and `verification`.
2. All five demand series run to 2025 by the stated rules. 2006-2016 is unchanged (a test). `index_held` holds 2025's value from 2026, except for seeded legalisation steps.
3. Seeded cycles are drawn only on row 36 `policy`, only for 2026-2035, with fixed draw counts and every probability in data. The same seed gives the same calendar (a seeded test). Seed 1's calendar is printed in Decisions made.
4. No generated entry names a real person, office, statute, party or organisation (a lint test). Each one is shown as Generated, and the January 2026 notice appears.
5. ADR PL-0019 is in `docs/adr/` and in the README table. `test_design_pack.py` passes unchanged.
6. The v1 guard passes: December digests 2006-2016 on seeds 1-3 are identical to `3b58fe9`, and so are the state cache's turns 0-119.
7. Every row of `docs/balance-targets.md` reads as PL-M10's "Now" column, with T-M3c-1 to T-M3c-3 handled as question 1 settles. A before/after table is in Decisions made.
8. T-M13-1 to T-M13-5 are recorded as readings for PL-M20, with the report.
9. `make check-timing` alone: every year-30 month under 500 ms. T-M7b-3 holds.
10. The content-rules guard passes. New terms and the title-lint list are listed for Reece's review.
11. `make check` and `make e2e` pass, and CI's `check`, `e2e` and `determinism` are green. The merge carries `Milestone-Tag: pl-m13-done`.

## Questions for Reece (each with a proposed default)

1. **T-M3c-1 to T-M3c-3 read 20 years (2006-2025).** They use the frozen logistics player with agency, rivals and events off, so pinning demand to 2025 moves their readings, though not their measurement. *Default:* re-read them unchanged in method. They must stay met, and the before/after goes in Decisions made. If one leaves its band, I stop and report. *Alternative:* demand 2017-2025 must not change their readings, which would mean leaving the history out of their runs: a change of measurement, so yours.
2. **Stream.** *Default:* the reserved row 36 `policy`, key `(year,)`. It is new in use (no call site yet), and PL-0009 reserved it for exactly this. *Alternative:* a fresh row 42, leaving 36 unused.
3. **Fentanyl in 2024-2025.** *Default:* capped at its 2022 value, 2,269, as section 1.6 proposes. The 2024 fall arrives as enforcement (the agency's answers). *Alternative:* follow the death index down, to 1,432 in 2024.
4. **Imported cannabis.** *Default:* the CBP seizure ratio (D), which falls to 5-7 from 2022. *Alternative:* v1's wave rule with a floor (A).
5. **Demand 2026-2035.** *Default:* hold 2025's values, and only seeded legalisation steps move cannabis. *Alternative:* a seeded yearly drift per product (another A key set for PL-M20).
6. **Generated entries.** *Default:* section 4's rule: the fictional agency, generic lawmakers and voters, places as regions, the Generated badge and the January 2026 notice. *Alternative:* allow real country names in generated titles, still badged.
7. **Report lines for v1's entries.** *Default:* show every dated entry from 2006 as a report line, provided the v1 guard holds (report lines change no state); otherwise from 2017 only. *Alternative:* from 2017 only.
8. **A `designation` era** from the January 2025 order. It is a label on the agency screen and has no rule. *Default:* yes. *Alternative:* keep `extradition`.
9. **30-year readings.** *Default:* a manual run with a report, and rows marked "reading (PL-M20)". It is not added to the nightly job. *Alternative:* add it to the nightly job now.
10. **Precursors.** *Default:* PL-M13 titles say "fentanyl precursors" and "amphetamine-type-stimulant precursors" and give counts. The chemical names stay in the dossier and in PL-M12's `precursors.yaml`. *Alternative:* name each one as its control list does, which content rule 1 allows.
11. **Verification.** *Default:* re-open every source this session reaches. Where a site refuses, record `dossier_checked` with the dossier's check, as PL-M0b recorded its refusals. *Alternative:* hold an entry back until its source opens.

## Notes for the session

- The v1 guard is sub-task 1, before any data changes, so every later commit is checked against it.
- A report line's text must not include a real organisation's or platform's name, even inside `figures` notes. The content-rules guard reads data and comments.
- If the agency's answers end seed 9's campaign before 2035, the timing test loses its year 30. Try the response magnitudes first. Change the seed only with a recorded reason.

## Decisions made

Reece approved the brief with every default on 2026-12-19 ("default"). Questions 1-11 are settled as their defaults; what follows is what the session decided or found within them.

1. **Verification (question 11).** The 50 entries for 2017-2025 were checked on 2026-12-19:
   - **45 `confirmed`:** each source was re-opened in this session, and its note says what it carries.
   - **5 `dossier_checked`**, each with its own reason:

     | Entry | Reason |
     | --- | --- |
     | `us_overdose_deaths_2017_2024` | cdc.gov answered HTTP 403 |
     | `ca_cannabis_act_2018` | canada.ca did not answer |
     | `us_cannabis_sales_east_2022` | address left out: it carries an official's name |
     | `us_cn_cooperation_2023` | address left out: it carries an official's name |
     | `cn_domestic_listing_2025` | a Word file, not read here |

   - Federal Register pages answer automated clients with a stub, so those entries cite govinfo.gov's copy of the same document.
   - Encrypted platforms are named generically (dossier v2 section 7's rule).
2. **Seed 1's calendar, 2026-2035** (`test_seed_1s_calendar_is_recorded`):

   | Date | Entry |
   | --- | --- |
   | August 2027 | enforcement surge starts |
   | September 2027 | network takedown |
   | August 2028 | precursor control |
   | August 2029 | surge ends |
   | January 2030 | legalisation debate fails |
   | February 2030 | asset-tracing era |
   | July 2030 | analytics era |
   | May 2033 | debate fails |
   | October 2033 | surge starts |
   | October 2035 | surge ends |

   Across seeds 1-40 a game has 9.5 entries (7-12; T-M13-1).
3. **The draws** (ADR PL-0019): one stream a year, `policy` (row 36) keyed `(year,)` at that January, and four uniforms a kind in the file's order, whatever happens. The calendar is recomputed from the save's seed wherever it is needed and never stored. A generated entry's id (`seeded:<year>:<kind>:<n>`) is what the agency records among its applied shocks, so no schema change was needed and `docs/data-dictionary.md` is unchanged.
4. **The designation era (question 8)** keeps the extradition era's rules (trials, the council's custody influence) through `EXTRADITION_ERAS`, so nothing that held from 2009 lapses in 2025.
5. **The v1 window:**
   - `tests/unit/test_v1_window.py` pins every December digest 2006-2016 on seeds 1-3 at `main` 3b58fe9, and it passed after every commit.
   - The re-recorded golden snapshots are identical through December 2016 on seeds 1-3; the first difference is December 2017.
   - The state cache changes only at turns 239 and 359.
6. **The LLM validator (a fix, not a rule change).**
   - The validator allows any capitalised word the game data carries in a name field.
   - Dossier v2's citations brought "Global Times", and the history's titles bring "New York", which together let a draft name a real newspaper. `test_validator` caught this.
   - The validator now leaves every data file's `sources` list (its bibliography) out of the allowed words. This makes it stricter and weakens no test.
7. **The timing gate moves to seed 7 (brief note).**
   - Under the load, seed 9 is captured with no successor on turn 295 (August 2030).
   - With none of the agency's 2017-2025 answers it still ends, on turn 307. With no generated years it is the same as the full run. So the cause is the demand history from questions 3-5, not a response's size, and changing the magnitudes cannot keep year 30.
   - Of seeds 6, 7 and 11-16, only 7 and 12 play all 360 months, so the gate uses 7.
   - `make check-timing` alone: year 30 mean 115 ms, max 151 ms (seed 9 read 118 and 155 ms at PL-M10). The nightly's 360-month mean moves with it.
8. **30-year readings (question 9):**
   - `--years 30` is a mode of the calibration runner (`make calibrate-30`). It plays only the five strategies to December 2035 with events on, and reads only T-M13-1 to T-M13-5.
   - The 11-year run lists those rows as `not read`.
   - Readings, observations for PL-M20 and the run's timing (200 games in 1,159 s on 3 jobs) are in `docs/reports/PL-M13-readings.md`.
   - The agency's budget band reads "lavish" from 2010 for every strategy. That is v1's saturation, not PL-M13's.
9. **Title lint (question 6), for Reece's review.**
   - `test_world_cycles.REAL_NAMES` lists what a generated title may never contain: real agencies (DEA, FBI, CBP, Homeland Security, Europol, Eurojust, the UN and its drug commission), offices (president, governor, Congress, Senate, White House, Supreme Court, National Guard and its Mexican counterpart), parties (Republican, Democrat, Morena, PRI, PAN), statutes ("act", "executive order"), and countries and places (Mexico, the United States, America, China, Canada, Colombia, California, Arizona, Texas, New Mexico, Sinaloa).
   - It runs over every variant and over seeds 1-40's calendars.
   - No term was added to `tools/content_rules/terms.yaml`.
10. **Before and after (acceptance 7).** The calibration runner was run on seeds 1-40, 11 years:
   - **Before:** `main` 3b58fe9, locally: 1,150 games in 1,795 s on 3 jobs.
   - **After:** this branch at 0db3eac, in the nightly workflow's `calibration` job with `--guard`: 1,150 games in 1,449 s on 4 jobs. The guard passed.

   Every row of `docs/balance-targets.md` reads the same before and after, reading and verdict, except the 20-year rows of question 1:

   | Id | Before (`main`) | After (branch) | Verdict |
   | --- | --- | --- | --- |
   | T-M3c-1 | 1.28 a month over 1329 months (events-on 1.18, rivals-on 0.69) | 1.28 a month over 1329 months (events-on 1.18, rivals-on 0.68) | met, met |
   | T-M3c-2 | 3.97 a month over 868 months (events-on 3.91, rivals-on 2.52) | 3.96 a month over 868 months (events-on 3.90, rivals-on 2.33) | met, met |
   | T-M3c-3 | 0.00 named a month at stage 1 | 0.00 named a month at stage 1 | met, met |

   - T-M7c-3 reads as it does on `main`: 26 of 40, met within noise (PL-M10 decision 16).
   - T-M7b-3, the campaign to December 2035 on seeds 1-10, is the nightly workflow's: see 11.
   - The new rows T-M13-1 to T-M13-5 are `not read` in the 11-year run, by design.
11. **T-M7b-3.** The nightly workflow on this branch (run 50524219535, at 6bd6c11) passed. Its 21 nightly tests include `test_campaign` for seeds 1-10, which reach December 2035, and the 360-month reading on seed 7: mean 119 ms, p95 336 ms, slowest month 468 ms, under the 250 ms mean and 500 ms year-30 budgets. Its `calibration` job's `--guard` passed again.

## Follow-ups

1. **The price walk after 2025** (stream 35 `price`, PL-0011). It is not in any v2 roadmap row, so it needs an owner, probably PL-M14 or PL-M20.
2. **The rivals' violence series after 2010.** Mexico's 2017-2025 homicides are pinned as data and read by no system.
3. **A History-screen world timeline** built from `world_entry` lines.

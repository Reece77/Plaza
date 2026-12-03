# PL-M3a.1: Turn time (brief)

Dec 3, 2026 · drafted by the PL-M3a.1 session from Reece's instructions of 2026-12-03; **approved by Reece as written (2026-12-03)**: questions 1-4 at their defaults

**Goal:** a 360-month campaign under PL-M3a decision 18's load (seed 1, recruitment open up to 60 members, every recruit met and offered their ask, a crew of the newest root members claiming a plaza next to one held each January) averages **under 250 ms a turn** and **never exceeds 500 ms in year 30**, with results unchanged. Decision 18 measured a mean of 2.05 s and 4.11 s in year 30. The pure simulation took 34 ms of that; persistence took the rest. Each turn reloads every person on record and rewrites them all (543 people for 60 members by year 30, most of them never hired). Each turn also sums the whole ledger.

**ADRs:** TST ADR-0004 (one turn, one transaction), SC-0003 (the mapper contract: a state read back encodes as the one written), SC-0009 (`simcore_db`), SC-0011 (determinism is the contract) · **Precedent:** TST M6 sub-task 0, M7a and M8r (`tst/db/repository.py`: the state and balances of the last commit, kept per save and checked against the file's on-disk stamp; `tst/db/state_io.py`: write only the differences); Partner Track PT-M5 T12 and `make check-timing` (budgets run alone; CLAUDE.md §9 rule 6 of TST by analogy) · **PL-M3a:** decision 18 (the load and the profile), decision 19 (the follow-up) · **Core:** sim-core v0.4.1, unchanged · **Depends on:** PL-M3a (merged) · **Lane:** A

## Out of scope

- **Pruning recruits who were never hired.** Pruning changes the state. It waits for an opt-in rule in sim-core 0.5.
- Any change to the pure simulation's results, the schema (no migration) or sim-core.
- Caching for read-only API routes (`read_state` on GET): turns and actions only (follow-up).
- Speeding up the pure simulation, unless the gate still fails once persistence is proportional.
- Moving the row-sync helper into sim-core (a follow-up for sim-core under the rule of two: TST and Plaza would both run it).

## Sub-tasks (commit after each)

1. **The decision-18 load as test support.** Add `tests/load.py`: a deterministic player that drives a save, or the pure simulation, through PL-M1b's and PL-M2's actions (open a search and keep it open up to 60 members; meet every recruit and offer their ask; each January form a crew of the newest root members and assign it to the lowest-id unaligned plaza next to a held one). It makes no draws of its own. **Before:** on unchanged code, record the 360-month reading (mean, p95, max, and the mean for years 1, 5, 10, 20 and 30) and a cProfile of a year-30 turn, here under Decisions made.
2. **The reference and the comparison.** Add a test helper that dumps every table of a save as sorted rows. The current full rewrite (`write_people`, unchanged) stays as the reference writer: `insert_new` still uses it, and the equivalence tests compare against it.
3. **Load once: the open save.** For each save path, the process keeps the state, the ledger balances and the row caches of its last commit, with the save file's stamp (the size and mtime of the file and its WAL, as in TST). `run_turn` and `run_action` use what is kept when the stamp matches; otherwise they load from the database, as now. Each turn runs from the state in memory and writes inside its transaction. What is kept is replaced only after the commit, while the save's write lock is still held. If the transaction raises, what is kept is dropped, so the next turn reloads. `PLAZA_STATE_CACHE_CHECK=1` also loads from the database and fails on any difference (on in the test suite's equivalence tests). The balances come from the turn's result, not a sum over the ledger.
4. **Write only what changed.** Each current-state table is synced by primary key against the encoded rows of the last commit: rows that are gone are deleted, changed rows are updated and new rows are inserted. Deletes go child-first and inserts parent-first, so foreign keys hold. This covers person, person attributes, employment, reveal state and records, the recruitment tables, the org and seat tables, cell levels, territory, plaza holds and assignments. A person whose object is the same immutable instance as last turn's is not even encoded. Recruits whose records no longer change therefore cost nothing after their last change.
5. **The timing gate.** Add `make check-timing`, which runs `pytest -m timing -n 0` alone after the parallel suite, in `make check` and in CI's `check` (Partner Track's T12 pattern). The fixture plays the decision-18 load in the pure simulation to December 2034 (turn 347) and writes that state and its entries into a new save through the reference writer. It then plays year 30 (turns 348-359) through `run_turn` three times from copies of that file. The gate reads each month's **minimum of the three runs**, and fails if any month is at or over **500 ms**. It also prints the year's mean. The budget is a test constant marked tunable-exempt, as with T12.
6. **The nightly reading.** Add a `nightly` test that plays the decision-18 load for 360 months through the save. It asserts a mean under 250 ms and a year-30 maximum under 500 ms, and prints the same table as decision 18.
7. **Profile after, docs.** Record the after reading and the year-30 profile under Decisions made, and add a CHANGELOG line (golden snapshots and state cache unchanged, not re-recorded). Update the module docstrings of `saves.py`, `state_io.py` and the `*_io.py` mappers ("each turn rewrites its rows" no longer holds). `docs/data-dictionary.md` is unchanged, because there is no schema change.

## Acceptance criteria

- [x] **Results unchanged:** golden seeds 1-3 (played through the save) and `tests/fixtures/state_cache.json` pass byte-identical. They are never re-recorded, and `git diff main -- backend/tests/golden/snapshots backend/tests/fixtures` is empty. *Met: empty against `origin/main` after the merge; golden seeds 1-3 play through the new path in `check` and `determinism` (green on `2eef12b`).*
- [x] **Equivalence:** for the decision-18 load over 120 months, and for golden seed 1 over 360 months, the table dump of a save written by the new path equals the dump written by the reference full rewrite, every month. A cold `load_state` encodes as the state in memory every month (`PLAZA_STATE_CACHE_CHECK=1`). *Met: `test_the_load_matches_the_full_rewrite_for_ten_years` (nightly; passed locally on the merged code and in the CI nightly), `..._for_three_years` (in `check`) and `test_golden_seed_1_matches_the_full_rewrite_for_the_campaign`; check mode is on for the whole suite (decision 4).*
- [x] **Actions:** a turn after an action, and actions interleaved with turns, give the same dumps as the reference. *Met: the load tests compare the dumps after each month's actions and after each turn.*
- [x] **Crash safety:** the killed-process test and the raise-mid-turn test pass unchanged. A new test raises mid-turn, then plays the turn again, and gets the same dump as a save that never failed (what was kept was dropped). A save changed by another process (another connection's commit) is reloaded, not overwritten from stale memory. *Met: `test_saves.py`'s two tests unchanged and passing (they hook the new `write_turn`, decision 6); `test_a_failed_turn_then_played_again...`, `test_a_failed_action_then_the_month...`, `test_another_connections_commit_is_read_not_overwritten` (check mode off).*
- [x] **Proportional writes:** a test shows that a never-hired recruit's rows are not written in months where their record does not change. The statement count of a quiet month does not grow with the people on record. *Met: `test_a_month_writes_only_the_rows_that_changed_and_encodes_no_quiet_record` (rows written equal rows differing; no never-hired recruit encoded or written; people encoded at most the members + 10). Decision 5 gives the year-30 counts.*
- [x] **Gate:** `make check-timing` passes run alone: every year-30 month under 500 ms on the decision-18 save. *Met: slowest month 96-106 ms locally, 144 ms on CI's `check` (decisions 10 and 11).*
- [x] **Nightly:** the 360-month reading averages under 250 ms, with a year-30 maximum under 500 ms, read locally and on a dispatched `nightly.yml` run on the branch. *Met: locally mean 82 ms, year-30 slowest 107 ms; CI run 47199520747 mean 124 ms, max 280 ms (decision 11).*
- [x] **Profile:** before and after recorded under Decisions made. *Met: decisions 2, 10 and 11.*
- [x] `make check` (now with `check-timing`) and `make e2e` pass. CI's `check`, `e2e` and `determinism` are green on the branch. *Met: locally (`make check` 5 min 13 s; `make e2e` 6 of 6) and on PR #9 at `2eef12b`.*
- [ ] Merged through a pull request with a merge commit ending `Milestone-Tag: pl-m3a1-done`.

## Reece's decisions (2026-12-03)

All four defaults accepted.

## Questions for Reece (as asked; answered above)

1. **How the year-30 gate reads "never exceeds".** One timed run of a month is noisy, especially on CI's shared runners. *Default:* each year-30 month is replayed three times from the same file, and the gate takes each month's minimum, then requires the largest of those minima to be under 500 ms (Partner Track's minimum-of-runs rule of 2026-11-26, applied per month). *Alternative:* a single run, where every month must be under 500 ms.
2. **The gate's fixture.** *Default:* reach December 2034 in the pure simulation (about 15 s), then write it into a save. The timed months then run through the real save path, and the equivalence tests show the two routes give the same save. *Alternative:* play all 348 months through the save (about 70-90 s once this is fixed), which is too slow for `make check`.
3. **The nightly's 250 ms mean.** CI's runner shares cores, and Partner Track prints its runner's T12 without gating on it. *Default:* the nightly asserts both numbers, and a miss there is investigated under rule 6. *Alternative:* the nightly prints only, and the local reading recorded here is the evidence for the 250 ms goal.
4. **Recording the design.** *Default:* the open-save rule (kept per path, checked against the file stamp, replaced only after commit under the lock, dropped on failure) is recorded under Decisions made and in `saves.py`'s docstring. *Alternative:* a new ADR, PL-0014.

## Notes for the session

- sim-core is used as released. `simcore_db.turns.run_in_transaction`, `SaveLocks` and `shared_engine` are unchanged; a defect goes to Reece.
- The file stamp must be taken while the lock is held, with no connection open, because opening a connection can create the WAL (TST M8r's finding).
- Floats round-trip through SQLite REAL exactly, so an encoded row compared before writing equals what a reload reads. The equivalence tests prove it.
- No new dependency.

## Decisions made

1. **The load (sub-task 1).** Decision 18's player was not committed, so `tests/load.py` rebuilds it from decision 18's words. The search stays open all campaign, as decision 18's 543 people on record show it did. Offers are made only while members and pending offers are under 60, so the rest are never hired. Each January from the second year, a crew of the **6** newest root members claims the lowest-id unaligned plaza next to one held. Decision 18 did not record its crew size. Six matches its people exactly and comes closest on holdings:

    | Year 30, seed 1 | Decision 18 | Crew of 3 | Crew of 6 (chosen) | Crew of 8 | Every root member |
    | --- | --- | --- | --- | --- | --- |
    | Members / people on record | 60 / 543 | 60 / 543 | 60 / 543 | 60 / 543 | 60 / 543 |
    | Plazas held (worked: held and claimed) | 21 | 5 (8) | 17 (22) | 15 (18) | 12 (16) |
    | Crews | 23 | 7 | 21 | 17 | 15 |

    The cost is in the people rows (41,811 attribute rows at year 30, decision 18's figure exactly), so the load reproduces decision 18's persistence. The player uses the game's own actions and makes no draws.
2. **Before** (unchanged code, this machine, fsync NORMAL; decision 18 read 2.05 s and 4.11 s on its machine):

    | Year | 1 | 5 | 10 | 20 | 30 |
    | --- | --- | --- | --- | --- | --- |
    | Mean turn | 125 ms | 575 ms | 1,243 ms | 2,333 ms | 3,420 ms |

    Mean 1,821 ms, p95 3,494 ms, max 3,952 ms, total 654 s over 359 months. cProfile of the year-30 turn: 6.57 s under the profiler, of which `write_people` took 5.31 s (`write_members` 5.21 s, building and flushing 71,071 ORM rows) and `load_state` 1.31 s (`load_members` 1.21 s). The simulation was the rest.
3. **The open save** (`plaza/db/live.py`; question 4: recorded here and in `saves.py`'s docstring). The process keeps, per save path, the state, the ledger balances and the current-state rows of its last commit, with the file's stamp (TST's `_stamp`: the size and mtime of the file and of a non-empty WAL). `run_turn` and `run_action` start from what is kept when the stamp matches, and otherwise read the save. The kept record is replaced after the commit, under the write lock, with the session closed, and is dropped on any exception. Up to 8 saves are kept. `open_save` reads the save into memory once when nothing is kept: that is "loading reads the save once at open". If a writer holds the save, the preload is skipped rather than raising. Opening a year-30 save costs about **1.2 s, once** (three cold opens: 1,254, 1,189 and 1,275 ms). The balances come from the turn's result, normalised to read as `ledger_balances` does (zeros dropped, currency named, sorted), so the ledger is no longer summed each turn.
4. **Check mode on for the whole suite.** `tests/conftest.py` sets `PLAZA_STATE_CACHE_CHECK=1`. Every turn and action that starts from a kept state also reads the save, and fails if the state digest, the balances (in order) or the rows differ. Golden seeds 1-3, the killed-process test and every integration test therefore check the kept state against a cold read every month. The timing tests turn it off.
5. **Writing only what changed** (`plaza/db/rows.py`). The 26 current-state tables (32 with PL-M3b's supply tables, decision 11) are split into sections and groups, one group per record: a person with their attribute rows, a reveal with its records, one candidate, unit or plaza hold, and so on. Searches, the counters, the pay policy and the territory row are each one small group. A group whose record is the same immutable object as at the last commit is skipped without encoding. Any other group is encoded and compared by primary key. Deletes run child-first, then updates and inserts parent-first, through Core `executemany`. At open, the rows are read from the tables themselves, not encoded from the loaded state, so the comparison is always against what is stored. In the year-30 month, 210 groups are encoded (the members, their reveals and person states, and an open recruit), about 3,600 rows are updated and about 130 inserted; never-hired recruits are untouched.
6. **The writer's names.** `state_io.write_turn` is now the changed-rows writer, and the old full rewrite is `write_turn_full`. The raise-mid-turn and killed-process tests hook `saves.write_turn`, so they pass **unchanged** and now exercise the new path. `write_people` and the `*_io` writers are unchanged: they write a new save and are the reference.
7. **Equivalence tests** (`tests/integration/test_live_saves.py`, against `tests/reference.py`, which plays as PL-M3a did). In `check`:
    - the load for 36 months, with the dumps compared after each month's actions and after each turn;
    - golden seed 1 for 360 months;
    - a failed turn played again, and a failed action, each against a save that never failed;
    - two commits by another connection, with the check off, so only the stamp can tell;
    - the quiet-month test: rows written equal rows differing, and no never-hired recruit encoded or written.

    The brief's 120 months took 645 s on six busy workers (about 10 minutes alone), so it runs in `nightly`. In `check` the file takes 81 s (36 months) and 55 s (golden seed 1) on 6 workers.
8. **The gate** (`tests/timing/test_turn_time.py`, `make check-timing`, now in `make check` after the parallel suite). The decision-18 load is played in the pure simulation to turn 348 and written into a save by the reference writer. Three copies are each opened (read once, not timed), and year 30 is played through `run_turn` with the player's actions between turns (not timed). Each month reads its fastest of three; budget 500 ms, fsync NORMAL, check off. The fixture takes about 15 s and the test about 65 s.
9. **The nightly reading** runs alone in `make nightly-timing` (a prerequisite of `make nightly`, so `nightly.yml` runs it unchanged): 360 months through one save, asserting a mean under 250 ms and a year-30 maximum under 500 ms (question 3). `make nightly` runs the other nightly tests after it, in parallel.
10. **After**, before merging PL-M3b (same machine, fsync NORMAL, one process for 359 months; decision 11 re-reads both sides on the merged base):

    | Year | 1 | 5 | 10 | 20 | 30 |
    | --- | --- | --- | --- | --- | --- |
    | Mean turn | 27 ms | 62 ms | 71 ms | 90 ms | 100 ms |

    Mean **79 ms** (before: 1,821), p95 132 ms, max 213 ms (month 293; the slowest months are scattered spikes, consistent with fsync), year 30's slowest 120 ms, total 28.5 s (before: 654 s). cProfile of the year-30 turn: **0.149 s** under the profiler (before: 6.57 s). `sync` took 70 ms (encoding 29 ms, SQL 33 ms), the simulation 53 ms (the people and recruitment month 49 ms), and the ledger entries 14 ms. `make check-timing` alone: year 30 fastest-of-three 83-106 ms a month, slowest 106 ms. Inside `make check`: slowest 100 ms.
11. **Merging PL-M3b** (merged to `main` while this ran; `e7d080c`). PL-M3b added six supply tables, written by its own changed-rows mapper (`supply_io.write_supply`), which reads each table back on every write. They join the row sync as six sections (`supply_meta`, `site`, `supplier`, `stock`, `market_month`, `sell_cap`), with `write_supply` kept as their reference. PL-M3b's `run_action` read dirty cash from a ledger sum; it now reads it from the kept balances. `tests/reference.py` and the load player pass dirty cash as PL-M3b does. PL-M3b has merged, so its ownership of these files has lapsed (TST rule 8 by analogy). Re-read on the merged base, one run at a time on the same machine:

    | Seed 1, fsync on | Mean | Year 1 | Year 5 | Year 10 | Year 20 | Year 30 | Year 30 slowest | Max | Total |
    | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
    | `main` (`e7d080c`), before | 1,878 ms | 132 | 650 | 1,413 | 2,529 | 3,542 | | 4,139 | 674 s |
    | This branch, after | **82 ms** | 37 | 69 | 75 | 94 | **98** | 107 | 221 | 29.6 s |

    `main`'s year-30 profile: `write_people` 5.77 s (`write_members` 5.65 s), `load_state` 1.38 s. On CI's runner (run 47199520747, the nightly dispatched on `2eef12b`): mean 124 ms, years 1/5/10/20/30 at 38/102/119/136/147 ms, max 280 ms. The `check` run's gate read year 30 at 134-144 ms a month. Locally, `make check-timing` after the merge read 85-96 ms.
12. **No change to results, schema or sim-core.** The golden snapshots and state cache are byte-identical and were not re-recorded. There is no migration, `docs/data-dictionary.md` is unchanged, and the sim-core pin is unchanged.
13. **The tag.** PR #9 merged as `66b786b` with `Milestone-Tag: pl-m3a1-done`, and `check` passed on `main`. `tag-milestone` then refused the name, because its pattern `^pl-m[0-9]+[a-z]*-done$` allows no digit after the milestone's letter. A follow-up PR widens the pattern to `[a-z0-9]*` in both places, so `pl-m3a1-done` is accepted and a name like `pl-mx-done` is still refused. That PR's merge commit carries the trailer instead (CLAUDE.md: a post-merge failure is fixed at once through another pull request).
14. **Follow-ups.**
    - Read-only API routes still call `read_state`, which reads the whole save. They could serve the kept state (TST's `read_session`), which would make screens fast at year 30 too.
    - The row sync could move into sim-core under the rule of two, since TST's `state_io.sync_state` does the same job.
    - The year-30 turn is now about half simulation, mostly recruitment's morale terms (`fairness_term`, 59 members a month). That is the next place to look if PL-M10's balance runs need faster turns.
    - Pruning never-hired recruits still waits for sim-core 0.5's opt-in rule. It is no longer needed for turn time, but saves still grow with them: 7.3 MB at year 30 on the new path, 7.1 MB on the old one. The difference is page layout, since the old path rewrote rows into fresh pages each turn.

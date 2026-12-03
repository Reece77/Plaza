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

- [ ] **Results unchanged:** golden seeds 1-3 (played through the save) and `tests/fixtures/state_cache.json` pass byte-identical. They are never re-recorded, and `git diff main -- backend/tests/golden/snapshots backend/tests/fixtures` is empty.
- [ ] **Equivalence:** for the decision-18 load over 120 months, and for golden seed 1 over 360 months, the table dump of a save written by the new path equals the dump written by the reference full rewrite, every month. A cold `load_state` encodes as the state in memory every month (`PLAZA_STATE_CACHE_CHECK=1`).
- [ ] **Actions:** a turn after an action, and actions interleaved with turns, give the same dumps as the reference.
- [ ] **Crash safety:** the killed-process test and the raise-mid-turn test pass unchanged. A new test raises mid-turn, then plays the turn again, and gets the same dump as a save that never failed (what was kept was dropped). A save changed by another process (another connection's commit) is reloaded, not overwritten from stale memory.
- [ ] **Proportional writes:** a test shows that a never-hired recruit's rows are not written in months where their record does not change. The statement count of a quiet month does not grow with the people on record.
- [ ] **Gate:** `make check-timing` passes run alone: every year-30 month under 500 ms on the decision-18 save.
- [ ] **Nightly:** the 360-month reading averages under 250 ms, with a year-30 maximum under 500 ms, read locally and on a dispatched `nightly.yml` run on the branch.
- [ ] **Profile:** before and after recorded under Decisions made.
- [ ] `make check` (now with `check-timing`) and `make e2e` pass. CI's `check`, `e2e` and `determinism` are green on the branch.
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

*(filled in as the session works)*

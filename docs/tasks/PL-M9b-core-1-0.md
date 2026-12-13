# PL-M9b: sim-core 1.0.0 and platform-exact draws (brief)

Dec 12, 2026 · drafted by the PL-M9b session from Reece's instructions of 2026-12-12; **approved by Reece on 2026-12-12: all six defaults accepted**

**Goal:** Plaza runs on sim-core **v1.0.0** (the interface freeze, SC-0022) and draws with **`RngFactory(..., exact=True)`** (SC-0020), so one seed gives the same game on Linux and Windows. **(1)** The pin moves from v0.5.0 to v1.0.0 and the factory opts in to exact draws. **(2)** sim-core's draw guard (`simcore_testing.draw_guard.check_draws`) runs over Plaza's package in `make check`, and any call it flags is fixed. **(3)** Golden snapshots, the state cache and the practice saves' seeds are re-recorded **once**, with v1.0.0 and exact draws as the reason. **(4)** A Windows determinism job proves Linux and Windows give the same game. **(5)** PL-M9c's calibration runner is re-run and every target in `docs/balance-targets.md` is recorded before and after.

**No balance changes.** No key in `backend/plaza/data/balance.yaml`, no data file and no game rule changes. The only change under `backend/plaza/sim/` is the factory's `exact=True` (and any line the draw guard flags, sub-task 3). Results move only at draws where glibc's C maths library was not correctly rounded (SC-0020 decision 2).

**ADRs:** SC-0020 (platform-exact draws, the draw guard), SC-0021 (share markets: nothing for Plaza), SC-0022 (the 1.x promise), SC-0011 (determinism is the contract), SC-0002 (the derivation never changes), PL-0001 (sim-core by tag only), PL-0009 (Plaza's stream table, unchanged) · **Core:** v0.5.0 → v1.0.0; sim-core's CHANGELOG 0.6.0 to 1.0.0 and `docs/adoption.md` §§0.6, 0.7, 1.0 · **Precedent:** TST M67r-A's adoption of v0.6.0 with `exact=True` (its `determinism` workflow: per-month digests on Linux and Windows, then `compare`) · **Depends on:** PL-M9a (merged, `main` at `dd9abc6`); **PL-M9c for sub-task 9 (question 1)** · **Lane:** A

## What sim-core says this costs Plaza

- **0.6:** "Plaza: nothing to change; it calls only `normal`, `random` and `integers`, so it can opt in whenever it chooses." Confirmed on `main`: `plaza/sim` calls `.normal(` at 11 sites, `.random(` at 27, `.integers(` at 12, all scalar; no libm-backed method; the one factory is `plaza/sim/streams.py:rng_factory`. sim-core's own machinery (people, hiring, governance, events) draws on the generator Plaza passes, so it becomes exact with Plaza's opt-in.
- **0.7:** nothing (`simcore.markets` is new and experimental; Plaza does not use it).
- **1.0:** nothing required; no result moves on the default path. sim-core's exit test ran Plaza `dd9abc6` with 1.0.0 in place of its pin: golden snapshots and state cache unchanged twice, 943 tests passed, mypy clean on 153 files. The UI shell (`ui/`) is unchanged from v0.5.0 to v1.0.0, so `frontend/src/core/` and its manifest do not move.
- **Optional 1.0 adoptions** (`Effect.with_source`, `require_param`, `EffectRegistry.check`, `RivalHolding` as a frozen dataclass) are not in this milestone (question 5).

## Out of scope

- Any tuning, even where a target moves out of its band (question 4).
- sim-core's optional 1.0 adoptions (question 5) and any later 1.x candidate (exact `beta`, the director's severity relaxation).
- Changes to PL-M9c's players, planner, runner or targets document beyond recording PL-M9b's readings in it.
- Schema changes, API routes, screens, new streams.

## Sub-tasks (commit after each)

### Part 1: the upgrade

1. **The pin, alone.** `backend/pyproject.toml` pins `simcore[db,llm] @ git+https://github.com/Reece77/sim-core@v1.0.0`; `uv lock` records the tag's commit (`895cf68`, the release commit; merged to sim-core's `main` as `cc1f22d`). `tests/unit/test_core_pin.py` passes unchanged. With `exact=False` still in force, run `make check`: golden snapshots and the state cache must be **byte-identical** (sim-core's exit test predicts it). If anything moves here, that is a sim-core defect: stop and report to Reece.
2. **Exact draws.** `rng_factory` returns `RngFactory(master_seed, TABLE, exact=True)`. Tests (`tests/unit/test_streams.py`): the factory reports `exact`, every stream it hands out is an `ExactGenerator`, and a seeded test that the same seed gives identical draws twice. `test_rng_call_sites.py` is unchanged (no stream is added).

### Part 2: the draw guard

3. **Turn it on.** A new `tests/unit/test_draw_guard.py` runs `check_draws` over every module of the `plaza` package (question 2), with an empty `allowed`, and fails on any line it returns. Expected on `main`: no libm-backed draw and no generator built outside the factory. Any line it does flag is fixed by changing the call to an exact method on the same stream (a result change, recorded in Decisions made) or, if it is not a generator call that shares a method name, listed in `allowed` with a reviewed reason. A seeded failure (a temporary file calling `gen.gamma(...)` and `np.random.default_rng(...)`) shows the test bites. Runs in `make check` (`check-backend`).

### Part 3: re-record once

4. **Golden snapshots and the state cache.** On the branch at sub-task 3, run `uv run pytest tests/golden --update-golden` and `uv run pytest tests/unit/test_state_cache.py --update-state-cache` once each. Record in Decisions made, per seed: whether the file moved, the first turn that differs from v0.5.0's recording, and the sub-state that moved first (`sub_digests`). If neither moves (possible: Plaza's draws are scalar normals, and only tail and wedge draws can differ), the files stay byte-identical and the CHANGELOG says they were re-recorded with no change (question 3). `make golden-twice` passes on the result.
5. **Practice saves and pinned seeds.** Rebuild all seven practice saves (`make practice-saves`) and the e2e fixtures (`tests/e2e_fixture.py`: seed 1 and the war fixture's seed 10, whose war opens in month 14). A scenario whose pinned seed no longer reaches its position is re-pinned in `backend/tests/practice.py` by `docs/playtest.md`'s procedure; a fixture seed that misses is re-pinned likewise. Every scenario's seed used, before and after, goes in Decisions made; each re-pin gets a CHANGELOG line.
6. **CHANGELOG.** One entry: "sim-core v1.0.0 with exact draws (SC-0020, SC-0022)", naming each re-recorded file and whether it moved, and each re-pinned seed.

### Part 4: Linux and Windows agree

7. **The Windows determinism job** (question 6). `.github/workflows/determinism.yml` gains, beside `golden`:
   - **`digests (ubuntu-latest)` and `digests (windows-latest)`:** `tools/platform_digests.py run OUT` plays, in memory on the pure sim, seeds 1-3 for 360 empty months (the state cache's games) and three reference players on seeds 1-3 for 120 months (`agency_aggressive`, `warlord_7b`, `imports`: the players that draw most, with agency, rivals, conflict and events on), and writes every month's `state_digest` to a JSON file, uploaded as an artifact.
   - **`compare`:** downloads both and fails on the first differing month, naming the game, the turn and the sub-states that differ (`sub_digests`).
   - **`golden (windows-latest)`:** `make golden-twice` on Windows against the Linux-recorded snapshots and state cache, which is the strict check that the saved game (SQLite, the save layer) agrees too.
   The tool has unit tests (a differing month is named; identical files pass) and runs in `check` on seed 1 for 12 months. Estimated cost: the Windows runner about 15 minutes, measured and recorded.
8. **A proof that the job bites.** One dispatched run of the workflow on a throwaway commit (not merged) with `exact=False` must fail `compare` or the Windows golden step **if** v0.5.0's draws ever differ on Windows for these games; if they never do, Decisions made records that the job passed on both settings and that SC-0020's corpus, not Plaza's games, is the evidence that the opt-in matters. The throwaway commit is reverted before the merge.

### Part 5: readings, timing, merge

9. **Calibration.** Run PL-M9c's runner (`make calibrate`, seeds 1-40, 10 years, events off and on) on `main` (v0.5.0) and on the branch (v1.0.0, exact), in separate worktrees, by dispatching the nightly `calibration` job on each (TST rule 7 by analogy). Commit the branch's output as `docs/reports/PL-M9b-calibration.md`. In `docs/balance-targets.md`, fill the "Now" column from the branch's reading and add a section **"Moved at PL-M9b"**: one row per target id with its reading before and after, the seeds that moved, and whether its status changed. Every strategy table (survival, captured, deposed, insolvent months, revenue, heat band) is compared the same way in the report.
10. **Timing.** `make check-timing` alone: year 30 of the load, every month under **500 ms** (the gate is unchanged); and the nightly 360-month reading (mean under 250 ms). Both before and after are recorded. Expected cost of exact draws: about 0.5-1 µs more per scalar normal (sim-core's CHANGELOG 0.6.0), small against PL-M9a's year-30 maximum of 204 ms.
11. **Merge.** `make check` and `make e2e` pass; CI's `check`, `e2e`, `determinism` (with the new jobs) and `windows` are green on a branch up to date with `main`. Merge with a merge commit ending `Milestone-Tag: pl-m9b-done`; confirm the tag. `docs/tasks/README.md` and `docs/roadmap.md` list PL-M9b.

## Acceptance criteria

- [x] Pinned to `v1.0.0` by tag (pin test); with `exact=False`, golden snapshots and the state cache byte-identical on 1.0.0 (sub-task 1). *Met: Decisions made 1.*
- [x] `rng_factory` builds an exact factory; every stream is an `ExactGenerator`; seeded repeat test. *Met: `test_streams.py`, Decisions made 2.*
- [x] The draw guard runs over `plaza` in `make check`, clean or with every allowed line reviewed; a seeded break fails it. *Met: clean with nothing allowed, `plaza/balance` included after the merge (Decisions made 3, 10).*
- [x] Golden snapshots, the state cache and practice and fixture seeds re-recorded once, each move (or no move) recorded with its first turn; CHANGELOG entry with v1.0.0 and exact draws as the reason. *Met: no file and no seed moved (Decisions made 4, 5).*
- [x] Windows determinism: `compare` and `golden (windows-latest)` green on the branch; Linux and Windows give identical digests for every month of every game in sub-task 7. *Met: runs 49018419493 and 49020319771 (Decisions made 6, 8), and again on the pull request.*
- [x] Calibration on seeds 1-40 read on `main` and on the branch; every target in `docs/balance-targets.md` has a before and after row; the report is committed. *Met: 0 of 1,030 games moved (Decisions made 10).*
- [x] No balance change: `git diff main --stat` on `backend/plaza/data/` is empty, and on `backend/plaza/sim/` shows only `streams.py` (and any guard fix, recorded). *Met: only `streams.py`; no guard fix was needed.*
- [x] Year-30 months under 500 ms (`make check-timing`), before and after recorded. *Met: max 172 ms before, 170 ms after (Decisions made 7).*
- [x] `make check`, `make e2e`, CI `check`, `e2e`, `determinism`, `windows` green; merged with `Milestone-Tag: pl-m9b-done`. *Met locally (Decisions made 7, 9); CI on the pull request.*

## Manual check (Reece)

Open the `determinism` run on the merge commit: `compare` reports every month equal for every game, and `golden (windows-latest)` passes. Read "Moved at PL-M9b" in `docs/balance-targets.md`: every target's before and after. Build `make practice-saves` on Windows: every save reaches its position.

## Questions for Reece (each with a proposed default)

1. **PL-M9c has not merged.** `docs/balance-targets.md` and the calibration runner exist only on `claude/pl-m9c-balance-groundwork` (last commit `ed06937`, 2026-12-11, "work in progress"); `main` has neither. *Default:* build sub-tasks 1-8 and 10 now; hold sub-task 9 and the merge until `pl-m9c-done`, then merge `main` into this branch and run the runner on both sides. PL-M9c keeps v0.5.0 (its brief says so), so its readings are the "before". *Alternative A:* merge PL-M9b first, and record how each target listed in PL-M9c's brief moved on its existing guard player (seeds 1-40, the switches its row names); PL-M9c then rebases onto 1.0 and its readings are on exact draws. *Alternative B:* pause PL-M9c until PL-M9b merges.
2. **What the guard scans.** *Default:* the whole `plaza` package (sim, events, db, api, llm, cli, balance once PL-M9c merges), since anything that draws for a game must draw exactly and none of the rest should build a generator. *Alternative:* `plaza/sim` only, as SC-0020 decision 6 describes the minimum.
3. **"Re-record once" when nothing moves.** *Default:* the recorders are run once on 1.0.0 with exact draws; files that come out byte-identical are not touched, and the CHANGELOG says so with the reason. *Alternative:* none; the files are re-recorded by definition and an unchanged file is the result.
4. **A target whose status changes.** Exact draws move only rare tail and wedge draws, so a status change (met to miss, or the reverse) would be a seed or two crossing a band edge. *Default:* no tuning; such a change is reported to you with both readings (seeds 1-40 and 11-40) before the merge, as PL-M9c's sub-task 9 does; you decide whether it becomes a known miss owned by PL-M10. *Alternative:* record it as a known miss owned by PL-M10 without stopping (PT §12 rule 2 by analogy).
5. **sim-core's optional 1.0 adoptions** (`with_source`, `require_param`, `check`, a frozen `RivalHolding`). *Default:* not in PL-M9b; listed as follow-ups, since each touches the effects and conflict code and none is needed for 1.0. *Alternative:* adopt them here (sim-core says results do not move).
6. **The Windows job's shape and whether it is required.** *Default:* as sub-task 7 (per-month digests of the three golden games for 360 months and three reference players for 120, a `compare` job, and `golden-twice` on Windows), inside the `determinism` workflow; you add `compare` and `golden (windows-latest)` to `main`'s required checks (a cloud session cannot change branch protection). *Alternative:* only `golden-twice` on Windows (cheaper; it names no differing month or sub-state).

## Notes for the session

- sim-core is used as released. If 1.0.0 moves a result with `exact=False`, or `ExactGenerator` misbehaves, report to Reece for a sim-core session; no workaround here.
- `tests/determinism/` belongs to sim-core and is not touched; Plaza's evidence is its own golden files, state cache and the Windows job.
- Long runs (40-seed calibration, the 360-month nightly) are dispatched to the nightly workflow on the branch and their output written to files.
- The content rules bind every new file: comments in the guard test and the digest tool describe draws and digests only.

## Decisions made

Reece approved the brief on 2026-12-12 with all six defaults.

1. **The pin (sub-task 1).** `simcore[db,llm] @ ...@v1.0.0`; the lock records the tag's commit, `895cf681`. On v1.0.0 with `exact=False`:
   - `make check-lint` is clean (mypy: 153 files);
   - the backend suite passes, with the golden snapshots and the state cache unchanged;
   - the UI shell's files and `MANIFEST.json` (sha256 `36ef6ccc...`) are byte-identical to v0.5.0's, so only `tools/check_ui.py`'s tag name changed.
2. **Exact draws (sub-task 2).** `rng_factory` gives `RngFactory(seed, TABLE, exact=True)`, the only change under `backend/plaza/sim/`. Two new tests in `test_streams.py`:
   - every stream, own rows, aliases and the core names Plaza passes, is an `ExactGenerator`, and its `integers` and `random` equal numpy's on the same words;
   - seeded: 24 months of `normal`, `random` and `integers` draws repeat for one seed and differ for another.
   The derivation test now derives with `exact=True`.
3. **The draw guard (sub-task 3; question 2's default).** `tests/unit/test_draw_guard.py` scans all of `plaza`, with nothing allowed. It found no problem, so no call was changed. A seeded file (`gamma`, `exponential`, `default_rng`) fails it at exactly those three lines, and `allowed` clears the lines it names.
4. **Re-recorded once, unchanged (sub-task 4; question 3's default).** `--update-golden` and `--update-state-cache` each ran once with exact draws, and `git diff` on `tests/golden/` and `tests/fixtures/` was empty. No seed moved, so there is no first moved turn to report.
   - Measured why: over the 12 games of `tools/platform_digests.py`, every `ExactGenerator.normal` call was checked against numpy's own `Generator.normal` on a copy of the same bit generator state (a scratch probe, not committed).

     | Game | Seeds | Months | Normal draws | Exact ≠ numpy |
     | --- | --- | --- | ---: | ---: |
     | empty | 1, 2, 3 | 360 each | 22,289 / 25,307 / 25,782 | 0 |
     | agency_aggressive | 1, 2, 3 | 120 / 120 / 102 (captured) | 27,788 / 28,163 / 20,886 | 0 |
     | warlord_7b | 1, 2, 3 | 66 (captured) / 120 / 120 | 12,703 / 28,258 / 24,858 | 0 |
     | imports | 1, 2, 3 | 120 each | 28,810 / 27,832 / 25,922 | 0 |
     | **total** |  | 2,088 | **298,598** | **0** |

     At about 2.6 tail draws per 10,000 normals, these games make roughly 80 tail draws. glibc misrounds `log1p` on about 7% of tail inputs (SC-0020), and these games happened to hit none.
5. **Practice saves and fixture seeds (sub-task 5).** `practice_save.py --all` with exact draws (41 s): every scenario reaches its position on its first pinned seed:

   | Scenario | Seed |
   | --- | --- |
   | `pt-start` | 1 |
   | `pt-growth` | 1 |
   | `pt-heat` | 10 |
   | `pt-council` | 21 |
   | `pt-captured` | 4 |
   | `pt-war` | 1 |
   | `pt-import` | 1 |

   No seed is re-pinned. The e2e fixtures (seed 1; the war fixture's seed 10) play the same games, because no draw differs.
6. **The Windows job (sub-task 7; question 6's default).** `determinism` gains `golden (windows-latest)`, `digests (ubuntu-latest)`, `digests (windows-latest)` and `compare`. The existing job `golden` keeps its name, so `main`'s required check is unchanged.
   - `golden (windows-latest)` runs `make golden-twice`'s two pytest calls directly, so the runner does not have to install make.
   - `digests` records three digests for each month: the state digest, a digest of the books' balances, and every sub-state's digest.
   - Dispatched run 49018419493 on `f9a94e1` was green:
     - `golden (windows-latest)` took 7 min 30 s;
     - `digests (windows-latest)` took 4 min 48 s, and `digests (ubuntu-latest)` 3 min 38 s;
     - `compare` reported "every month of 12 games agrees (2088 months)".
   - Reece adds `golden (windows-latest)` and `compare` to `main`'s required checks.
7. **Timing (sub-task 10).** `make check-timing` alone, year 30 of the load (fastest of three runs, each month):

   | Run | Mean | Max |
   | --- | ---: | ---: |
   | v0.5.0 | 129 ms | 172 ms |
   | v1.0.0 with exact draws | 131 ms | 170 ms |
   | Inside `make check` | 127 ms | 163 ms |

   The limit is 500 ms.
8. **The proof run (sub-task 8): the job passes without exact draws too.** A throwaway commit `1d218b5` set `exact=False`. Run 49020319771 dispatched on it was green, with `compare` reporting "every month of 12 games agrees (2088 months)". The commit was then reverted (`e5a3cfe`).
   - So, as the brief foresaw, Plaza's own games are not yet evidence that exact draws matter on Windows: at about 80 tail draws, they never reach an input where MSVC and glibc round `log1p` differently.
   - The evidence is SC-0020's: TST's `full_integrator/2` changed after turn 97 on Windows, and sim-core's exact corpus is checked on Windows on every release.
   - The opt-in is what keeps the job green as Plaza's games grow. Their tail draws grow with them: 40 seeds × five strategies in PL-M9c's runner make several thousand.
9. **e2e:** `make e2e` passed locally, 18 of 18 (2.3 min), with `PLAYWRIGHT_CHROMIUM_PATH=/opt/pw-browsers/chromium`.
10. **Calibration (sub-task 9; question 1's default).** PL-M9c merged to `main` as `a16f718` while this branch was open. `main` was merged in (`1ba1f31`; the CHANGELOG conflict was resolved by keeping both sections), and the draw guard passed over PL-M9c's new `plaza/balance/`.
    - The runner ran with `--jobs 4` on the same machine: on `main` in its own worktree (v0.5.0; 1,030 games in 800 s) and on the branch (v1.0.0 with exact draws; 845 s).
    - **0 of 1,030 games moved.** The `calibration.json` files are equal apart from `commit` and `timing`, and the `calibration.md` files differ only in those two lines. No target's reading or verdict, no strategy table and no game changed.
    - Question 4's stop did not arise: no target changed status.
    - `docs/reports/PL-M9b-calibration.md` is the branch's output. `docs/balance-targets.md` gains "Moved at PL-M9b", one row per target id, before and after. Its "Now" column needed no change.
    - The nightly `calibration` job, dispatched on `1ba1f31` (run 49039744096), passed in 35 min against its 45-minute limit. Its artifact equals the local branch run, apart from the timing line (CI: 2,097 s on four jobs). The `nightly` job in the same run passed too: the 360-month campaign and its turn time.
11. **The roadmap is not edited.** `docs/roadmap.md` is a hashed design-pack copy (`test_design_pack.py`; CLAUDE.md §5: never edit a copied file). PL-M9b is therefore listed in `docs/tasks/README.md` only. Adding it to the roadmap's Claude doc, and copying the doc again, is a follow-up for Reece.

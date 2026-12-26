# PL-M19c: CI capacity and v2 fixes (brief)

Dec 26, 2026 · drafted by the PL-M19c session from Reece's instructions of 2026-12-26; **approved by Reece on 2026-12-26 with both defaults**

**Goal:** the nightly calibration finishes on GitHub again and its guard reports; `check` is split into parallel jobs, each comfortably inside 30 minutes; and three small v2 defects are fixed. No game rule and no balance key changes. Merges as `pl-m19c-done`.

**ADRs:** TST ADR-0002 (determinism), ADR-0004 (one turn, one transaction), ADR-0009 (generated client), SC-0008 (hidden values) · **Sources:** follow-ups of PL-M12, PL-M14 and PL-M19; Tech Startup Tycoon's `docs/ci.md` (read only) · **Core:** sim-core v1.0.0, as pinned · **Depends on:** `pl-m12-done`, `pl-m14-done`, `pl-m19-done`, all merged · **Lane:** alone

## State on `main` (`d59a417`)

| Item | What I found |
| --- | --- |
| 1. Calibration | 1470 games in one job with a 45-minute limit. The scheduled runs on `main` of 2026-12-21 and 2026-12-22 were both cancelled at it. The last run to finish took 38 minutes (`65891d4`, PL-M19's branch), so **the guard has not reported on `main` as merged**. One seed of every run, timed here, puts the whole at about 145 CPU-minutes. The cost is uneven: a `warlord/events-on` game takes 20 s, a `warlord_7b` game 1 s. |
| 2. `check` | One job. Runs that passed took 18 to 28 minutes; three were cancelled at 30, one of them PL-M19's merge on `main`. In four runs read step by step, the backend tests took 10 to 16 minutes, the timing tests 8 to 10, and everything else under 1. |
| 3. Refused action | `run_action` drops the kept state on any exception. A refusal is raised by `apply_action`, before anything is written, so nothing kept is out of date. |
| 4. People list | Reproduced. The list uses `Members.active_ids`, which despite its name also counts an employment on **notice**: a deserter in their last month. The actions ask for status `active`, so promoting that person is refused. In March 2006 this happens on seeds 8, 9, 10, 18 and 19 of 1-20 (accountant). PL-M19 had reported 10 and 18. |
| 5a. Duplicate ids | Not two routes with one name. `org_routes.py` keeps its router at module level, so each `create_app()` after the first registers both routes again. The other route modules build theirs inside `register()`. The exported schema is already right; only the warning is wrong. |
| 5b. Help drawer | Mantine puts a drawer's title in an `h2`; `HelpLayer.tsx` passes an `h3` inside it. It is the only drawer that does. |

## The work

### 1. Calibration in shards

- `plaza.balance.calibrate` gains `--shard K/N`, which plays every Nth game of the same job list and saves its readings, and `--merge DIR`, which reads the shards and writes `calibration.md` and `.json` through the code that writes them now.
- **Split by game, not by strategy or by a plain seed range.** Interleaving gives each shard some seeds of every run, so their costs match. By strategy, the warlord and aggressive shards would be far longer than the rest. By plain range, a shard without seeds 1-10 would play extra games: `Run.seeds_of` falls back to the shard's first seed for the three `m3c` runs.
- `nightly.yml`: five `calibration (shard K/5)` jobs, then one `calibration` job that merges them, applies `--guard`, uploads the artifact and prints **one table of every target** in the run's summary. Expected: 8 to 12 minutes a shard. The 45-minute limit stays.
- The merge fails, naming the cause, if a shard is missing, a game is missing or doubled, the shards' commits differ, or a game raised an error. A partial calibration can never read as green.
- `make calibrate` is unchanged locally.

### 2. `check` in parallel jobs

| Job | Runs | Expected |
| --- | --- | --- |
| `check (tests K/3)`, K = 1-3 | a third of the backend tests, split by measured duration | 5 to 8 min |
| `check (timing)` | `make check-timing`, alone on its runner | 9 to 12 min |
| `check (static)` | lint, format, types, API sync, UI shell, front end | 2 min |
| `check` | needs all five; fails unless every one succeeded | under 1 min |

- The summary job keeps the name `check`, which branch protection requires, so no repository setting changes. `tag-milestone` still waits for the whole workflow.
- As in Tech Startup Tycoon, `tests/conftest.py` gains `--shard K/N`: longest tests first, each to the lightest shard, from `tests/durations.json`. A test missing from the file counts as the mean and still runs.
- `make check` still runs everything on one machine. No test is dropped, skipped or loosened, and no limit is raised.

### 3. A refused action keeps the save's kept state

Only a `SimError` raised by `apply_action` itself counts as a refusal. Any other exception, and any error once writing has begun, still drops what was kept. The kept state stays under its original file stamp, so another process's commit is still noticed.

### 4. The People list

`roster_view` lists members whose employment is `active`. `Members.active_ids` does **not** change: the engine uses it for headcount, heat, council and draws, and changing it would change results. Recruitment's sponsor list reads the same endpoint, so it also stops offering a deserter, whom the engine already refuses.

### 5. The small ones

The router moves inside `register()`. The Help drawer's title becomes plain text in Mantine's own `h2`, styled as it looks now.

## Sub-tasks (commit after each)

1. Refused action (3), with tests.
2. People list (4), with tests.
3. Operation ids and Help heading (5), with tests.
4. Calibration shards, the merge and `nightly.yml`.
5. `check` split, the durations file and its guard test.
6. `docs/ci.md` (new, short), `CHANGELOG.md`, CLAUDE.md's merging and command lines where they describe `check` as one job, and the task index.
7. Dispatch `nightly` on the branch and record the readings and job times here; then the pull request and merge.

## Acceptance criteria

1. Merged shards give the same `calibration.md` and `.json` as an unsharded run, apart from the timing line: a test on a small run, and the full `main` readings compared where they exist. Tests cover a missing shard, a doubled game and mixed commits.
2. **A full `nightly` run is green on GitHub** on the branch before the merge, and again on `main` after it, with every calibration shard under 25 minutes and one summary table.
3. Every `check` job finishes under 20 minutes on the pushed branch. A test proves that the shards together hold every collected test exactly once, and that the workflow's matrix matches its shard count and its summary job needs every other job.
4. After a refused action the same kept state is still held, and the next action reads nothing cold. A crash after writing still drops it (the existing tests, unchanged). A save with refusals equals one without, table by table.
5. On seeds 10 and 18 in March 2006 the People list holds exactly the members with active employment, and each listed associate can be promoted.
6. `create_app()` twice, then `openapi()`, gives no duplicate-id warning; the generated client does not change. The Help drawer has one heading with no heading inside it (browser test).
7. Golden snapshots, the state cache, the v1 window and the no-reach record are **byte-identical** to `d59a417`: `git diff` on those files is empty.
8. `make check`, `make e2e` and CI's `check`, `e2e`, `determinism` and `windows` are green; the tag `pl-m19c-done` appears.

## Out of scope

- Any balance key, rule, target or band. **If the guard fails on GitHub, I check it against a clean `main`, stop and bring you the table.** Nothing is retuned here.
- The other `nightly` job (28 to 41 minutes of its 60 this week), `e2e`, `determinism` and `windows`.

## Questions for Reece

1. **Should the Overview's member count follow the People list?** The Overview counts a deserter in their last month, as the engine's rules do, so for that month it can read one or more higher than the People list. *Default: leave it; you asked for the list only.* *Alternative: the Overview's shown figure counts active members too, with no rule reading it.*
2. **Should a cancelled nightly be retried the next night?** The schedule skips when `main` has no commit in 25 hours. After the 2026-12-22 cancellation it therefore skipped the next three nights, and the guard stayed silent. *Default: leave it as a follow-up.* *Alternative: skip only if `main`'s head has already had a completed nightly, as Tech Startup Tycoon does; about 15 lines in `nightly.yml`.*

## Decisions made

1. **Approval (Reece, 2026-12-26).** The brief is approved with the defaults of questions 1 and 2: the Overview's count stays as it is, and the nightly's skip rule is a follow-up.
2. **The shard code has its own module,** `plaza/balance/shards.py`: a class pickled by `python -m plaza.balance.calibrate` would otherwise be stored under `__main__`.
3. **CI runs `pytest --shard` directly,** not through a Makefile target, because PL-M9a's guard bars `$(` from recipes. `tests/unit/test_ci_shards.py` holds the workflow's command to the Makefile's instead.
4. **A refusal is a `SimError` from `apply_action`.** A `SimError` raised later (while the rows are written) still drops the kept state; a test covers both.
5. **`e2e/m12.spec.ts` waits for the refreshed answer.** It failed in the cloud session, on clean `main` too (3 of 3 on each): a full read of its 2017 save takes 4 to 5 s there, and the assertion waited 5 s. It now waits for the response, as its first step does. No assertion or time limit changed.
6. **`e2e/m16.spec.ts` reads the loaded pages.** It checks that no page tells a police line has turned, but it looked before the page's data arrived, so it passed on the loading spinner. On this pull request a fast runner loaded the Inbox first, and the check met "turned down the offer to work as", a public recruitment line that is always on this fixture. No hidden value was shown. It now waits for each screen's heading and applies the same pattern to the page without that one sentence, so it is stricter than before.

## Readings (2026-12-26, branch at `a2fbc8c`)

- **Calibration on GitHub** (run 51889095112): 1470 games, no errors, **guard passed**. Shards took 10 to 13 minutes of their 45 and the merge 1 minute; one job had needed 38 to more than 45.
- **Against the last unsharded run** (`65891d4`, before PL-M14 was merged in): the same 1470 games in the same order. 1440 are equal in every field both runs have. The other 30 are the three `m3c` runs, whose 20 years reach 2026 and so PL-M14b's price walk. Every verdict both runs read is the same.
- **`check` on GitHub** (run 51889096607): tests 7 to 8 minutes a shard, timing 11, static 1, in place of 18 to 30 in one job.

## Follow-ups

- **Reads after an action are slow in long games.** The API's reads go to the save file (`saves.read_state`), not to the state the process keeps, so each screen's first read of a 2017 save takes 3 to 5 s in the cloud session.
- **A cancelled nightly is not retried** until `main` moves again (question 2).
- **The Overview's member count** includes a deserter in their last month; the People list does not (question 1).
- **The `nightly` job** (28 to 41 minutes of its 60) is the next to need shards.

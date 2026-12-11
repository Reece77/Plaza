# PL-M9a: Playtest tools (brief)

Dec 10, 2026 · drafted by the PL-M9a session from Reece's instructions of 2026-12-10; **approved by Reece on 2026-12-11: all five defaults accepted**

**Goal:** Reece can build every practice save on Windows, and has two more positions to play. **(1)** `make practice-saves` fails in PowerShell ("s was unexpected at this time"): the recipe is a POSIX `for` loop, and Windows' GNU make, finding no `sh.exe`, runs it through `cmd.exe`. The loop moves into `tools/practice_save.py --all`; every other Makefile target is checked for shell syntax; a Windows CI job runs `make practice-saves` and the launcher's smoke test under `cmd.exe`, as Reece's machine does. **(2)** Two new scenarios through the real save path (`saves.create_save`, `saves.run_action`, `saves.run_turn`), as PL-M5c's five: `pt-war` and `pt-import`, documented in `docs/playtest.md`.

**ADRs:** TST ADR-0004 (one turn, one transaction), SC-0008 (hidden fields), PL-0008 (content rules), PL-0010 (conflict) · **Precedent:** PL-M5c (`tools/practice_save.py`, `backend/tests/practice.py`, `tests/integration/test_practice_saves.py`); PL-M7b's warlord player (`tests/rivals_reference.py`); PL-M7c's imports player (`tests/imports_reference.py`); TST's `determinism.yml` (a `windows-latest` matrix leg) · **Core:** sim-core v0.5.0, unchanged (already pinned) · **Depends on:** PL-M5c, PL-M7b, PL-M7c, PL-M7d (merged) · **Lane:** C (tools and screens)

## Out of scope

- **Any balance change.** `git diff main -- backend/plaza/data/balance.yaml` stays empty. PL-M10 owns tuning.
- **The five existing scenarios' positions** (players, stop conditions, limits). Their seeds are re-pinned only if a build on `main` no longer reaches its pinned seed, with a CHANGELOG line.
- Any change under `backend/plaza/` (the game). The tool and its players stay under `tools/` and `backend/tests/`; nothing in `plaza` imports them.
- New screens, API routes or a "load practice save" button; a Windows installer (TST's `release.yml` route); the whole `make check` on Windows (question 3).
- Schema changes (none expected).

## Sub-tasks (commit after each)

### Part 1: Windows

1. **`--all`.** `tools/practice_save.py --all [--save-dir DIR] [--replace]` builds every scenario in `SCENARIOS` order, each saved under its own key (`pt-start` ... `pt-import`), printing each save's path and position as one build does now. It stops at the first failure (a name in use without `--replace`, or a position not reached) and exits 1 naming the scenario; the saves already built stay. `--all` with a scenario or name is a usage error (exit 2). The `practice-saves` target becomes one line: `uv run --project backend python tools/practice_save.py --all --replace`.
2. **The other targets.** Read every recipe for syntax `cmd.exe` does not run: loops, `$$` variables, `||`/`;` chains, `export`, `VAR=value cmd`, single quotes, globbing, `/dev/null`, backslash continuations. The survey now: every other recipe is `cd DIR && command`, and `cmd.exe` runs `cd` and `&&` the same way; the double-quoted `-m "not nightly and not timing"` arguments pass through unchanged; `git diff --exit-code -- src/api` and `../tools/dev.py` are plain arguments. Any target found not to work under `cmd.exe` is fixed the same way (the logic moves into a Python tool) or listed with the reason in Decisions made. The Makefile's header comment (it already promises sh and cmd.exe) gains a line naming the Windows job that holds it to that.
3. **A Windows CI job.** `.github/workflows/windows.yml`, on every pull request and push to `main`, `windows-latest`, Python 3.12, uv, pnpm and Node 22 as `check.yml`:
    - **Under `cmd.exe`.** The runner's PATH carries Git's `sh.exe`, with which GNU make would use sh and hide the failure Reece saw. The job removes every PATH entry holding an `sh.exe` before calling make, prints `make --version` and the shell make will use, and runs `make practice-saves` (the seven saves, into the runner's `saves/`).
    - `make check-ui` and `make check-lint` (cheap, and they exercise the `cd DIR && command` pattern under `cmd.exe`).
    - **The launcher's smoke test:** `backend/tests/unit/test_launcher.py` under pytest, then a real launch (question 2): `tools/launcher.py --smoke` builds the front end, starts the API serving it on its port, waits for the Main menu, fetches `/api/saves` and checks the seven practice saves are listed, stops the server and exits 0 (any step's failure exits 1 and prints `saves/launcher.log`).
    - Before the job is trusted, one run on the branch with the old loop recipe must fail with cmd.exe's message (recorded in Decisions made), so the job is known to catch the defect.
4. **Tests for part 1.** Unit (`tests/unit/test_practice_tool.py`): `--all` builds every scenario in order into a temporary folder (with a stand-in `build` so `check` stays fast), stops at the first failure with exit 1 and the scenario's name, refuses `--all` with a scenario; `--list` names seven. Unit, the Makefile guard: no recipe line contains `for `, `$$`, `||`, `;`, `export `, a single quote or `/dev/null` (a list of the forms `cmd.exe` does not run, with the reason in the test's docstring). Unit, `--smoke` with the launcher's fakes: a ready server, the saves listed, a clean stop, exit 0; a missing save, exit 1.

### Part 2: two scenarios

5. **`pt-war`.** Background smuggler, the aggressive player (PL-M5b) with PL-M7b's warlord move, changed in two ways only: it does not move before **January 2010** (turn 48), and it sets its side to **`open_conflict`**, not all-out; it never proposes a truce (that is left to Reece). From turn 48, once a rival holds a plaza next to one it holds, it forms the war crew of six root members and sends it there, which opens a war (`AssignUnit`), then `SetWarIntensity(war, "open_conflict")`. **Stops at** the first month in 2010 (limit turn 59, December 2010) when: the player is in an active war over at least one contested plaza; the player's side is at `open_conflict`; the war has been fought at least one month (its fronts show a shift); no truce is between the two; and a truce sit-down is available, read as `propose_truce` being legal now (the war active, the player in it, conflict enabled; question 1). The rival's chance of saying yes is hidden and neither checked nor printed.
6. **`pt-import`.** Background accountant (the logistics player's), PL-M7c's imports player (PL-M3c's logistics player that buys the cheapest cocaine offer each month). **Stops at** the first month in **2007** (turn 12 to 23) when: a cocaine consignment bought by the player is in transit (`Imports.in_transit`, not yet due) to a plaza of kind `port` or `crossing` (every import lane ends at one: Mazatlán, Nogales, Agua Prieta, San Luis, Ciudad Juárez); and this month an offer is open from a second producer, one with nothing in transit to the player. The consignment's drawn outcome is hidden and never read or printed.
7. **Seeds.** Each new scenario gets a pinned seed and three fallbacks found on seeds 1-20 (the first seed that reaches it is pinned; the next three that reach it are the fallbacks), recorded with the readings. The five existing scenarios are built from `main` first; their seeds are re-pinned only if one no longer reaches its position on its pinned seed, with a CHANGELOG line naming it.
8. **The printout.** `describe` gains two lines, from views only: the player's war (rival, contested plaza(s), months fought, the player's intensity, "a truce offer is pending" when one is), and imports in transit (producer, lots, delivery plaza, due month) with the month's open offers (producer, lots, price a lot). The PL-M5c hidden-field test is extended: the printout of `pt-war` carries no rival strength, noise or control figure, and that of `pt-import` no producer reliability, price factor or consignment outcome (each printout identical with those hidden values changed).
9. **Tests for part 2.** Nightly (`tests/integration/test_practice_saves.py`'s parametrisation): both build from their pinned seed, meet the stop condition, open through `GET /api/saves/{name}`, play one more month through the API, and take under 180 s. In `pt-war`'s save the API's `POST` of `propose_truce` is accepted (a 200 with the rival's answer, either way) on a copy of the save. In `check`: `--list` and the scenario table (seven, each with a seed tuple of four).
10. **`docs/playtest.md`.** Two new rows and "What to try" entries: `pt-war` (the war report and its Explain, the Shipments and Territory screens under war, spending, the truce sit-down: propose one and read the answer; or set all-out and watch the cost); `pt-import` (the Imports panel: the producer's record, the consignment due, the second producer's offer; buy it or let it lapse; pay on time or late and watch the price). The building section names `--all`, and a Windows line: `make practice-saves` works in PowerShell and cmd; without make, run `uv run --project backend python tools/practice_save.py --all --replace`. The table's seeds are corrected (they still read PL-M5c's pins; `backend/tests/practice.py` has PL-M7's), and the count "five" becomes seven throughout.
11. **Readings, decisions, merge.** Each scenario's seed, stop turn, build time locally, on Linux CI and on the Windows job. CHANGELOG entry. Merge with a merge commit ending `Milestone-Tag: pl-m9a-done`.

## Acceptance criteria

- [ ] `make practice-saves` builds all seven saves under `cmd.exe` on the Windows job, and its log shows make using `cmd.exe`; a run with the old recipe failed there first.
- [ ] `tools/practice_save.py --all` builds every scenario, stops at the first failure with exit 1 naming it, and prints each path.
- [ ] Every Makefile target is free of shell syntax `cmd.exe` does not run, guarded by a unit test, or listed in Decisions made with the reason.
- [ ] The Windows job runs the launcher's unit tests and a real `--smoke` launch, green on the branch.
- [ ] `pt-war` and `pt-import` build through the real save path on their pinned seeds, meet their stop conditions, open and play a month through the API, and take under three minutes (nightly, local and CI).
- [ ] Neither new printout carries a hidden value (tests).
- [ ] `docs/playtest.md` documents both scenarios and the Windows route.
- [ ] No `balance.yaml` change; the five existing scenarios' positions unchanged; any re-pinned seed has a CHANGELOG line. Golden and state cache unchanged.
- [ ] `make check` and `make e2e` pass; CI's `check`, `e2e`, `determinism` and `windows` are green on the branch.
- [ ] Merged through a pull request with a merge commit ending `Milestone-Tag: pl-m9a-done`.

## Manual check (Reece)

On Windows, in PowerShell from the repository's folder: `make practice-saves` (seven paths printed). Start `Plaza.cmd`, load `pt-war` (the war report, then propose a truce) and `pt-import` (the Imports panel: one consignment on the way, a second producer's offer open).

## Reece's decisions (2026-12-11)

Approved as written: all five defaults accepted.

## Questions for Reece (as asked; answered above)

1. **"A truce sit-down available"** (`pt-war`). The game has no separate sit-down limit for wars: `propose_truce` may be sent any month of an active war, and the rival answers at once. *Default:* "available" means the action is legal now (stated in sub-task 5); the save does not require a pending offer from the rival. *Alternative:* also require that the rival has offered a truce this month (`truce_offered` on the war report), which is rarer (a losing rival offers 15% of months) and would push the stop later than 2010 on many seeds.
2. **The launcher's smoke test.** The launcher has unit tests with fakes, but no real-launch mode. *Default:* add `--smoke` to `tools/launcher.py` (a ported file: its header gains the change), which launches for real without a browser, checks the Main menu and `/api/saves`, stops the server and exits; the Windows job runs it. *Alternative:* the Windows job runs only `test_launcher.py`.
3. **How much of the Makefile runs on Windows.** *Default:* the job runs `practice-saves`, `check-ui`, `check-lint` and the launcher; the full test suite, `check-api`, `check-frontend` and `e2e` stay Linux-only (they would double CI time, and Windows-specific test failures are not in this brief). Every target's recipe is still held to `cmd.exe`'s syntax by the guard test. *Alternative:* the Windows job runs `make check` in full, and any Windows-only failures become part of this milestone.
4. **"Around 2010"** (`pt-war`). *Default:* the war opens from January 2010 and the save stops in 2010. *Alternative:* any month from July 2009 to June 2011.
5. **Background for `pt-war`.** *Default:* smuggler, as the aggressive player's other scenarios (`pt-heat`, `pt-captured`). `pt-import` uses accountant, as the logistics player always has.

## Notes for the session

- The tool reads hidden state only where a stop condition needs it (none of the new ones do); it prints views only.
- If the warlord move cannot find a rival neighbour in 2010 on seeds 1-20, stop and report before changing the player.
- Content rules: positions in the game's words (war, contested plaza, intensity, truce, lots, producer, lane, crossing); no procedural text in docs, comments or printouts.
- `_remove` unlinks a save and its `-wal`/`-shm` files; on Windows an open SQLite handle blocks that, so `--replace` is exercised by the Windows job.

## Decisions made

(filled in as the work goes)

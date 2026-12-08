# PL-M5c: Playtest readiness (brief)

Dec 5, 2026 · drafted by the PL-M5c session from Reece's instructions of 2026-12-05; **approved by Reece on 2026-12-05: all six defaults accepted**

**Goal:** Reece can play Plaza from prepared positions. Two PL-M5b follow-ups are fixed first, because a playtest reaches them: **(a)** after a capture and succession, every council view, vote and confidence term reads the player's current person and the council's current leader, never the founding leader's id `LEADER_ID`; **(c)** an expulsion counts as a council loss in the holder's plaza. Then **practice saves**, as Tech Startup Tycoon's `tools/e2e_*_save.py` and `tools/quickstart_saves.py`: `tools/practice_save.py <scenario> <name>` plays a scenario forward with a reference player through the real save path (`saves.create_save`, `saves.run_action`, `saves.run_turn`), stops at the scenario's position and leaves an ordinary save for Reece to load from the launcher. Five scenarios: `pt-start`, `pt-growth`, `pt-heat`, `pt-council`, `pt-captured`. Each prints the save's path and takes under three minutes. `docs/playtest.md` documents them with the launcher steps.

**ADRs:** PL-0007 (council and succession: "the player may play the successor"), PL-0006 (the agency; hidden values stay hidden), TST ADR-0004 (one turn, one transaction), SC-0008 (hidden fields) · **Precedent:** TST `tools/quickstart_saves.py` (M7c: reference strategies played through `repository`, an ordinary save left in the save folder), `tools/e2e_*_save.py`; Plaza `tests/e2e_fixture.py`, `tests/load.py` (`save_act`, `save_month`) · **PL-M5b:** decisions 4, 7 and 11, follow-ups (a) and (c) · **Core:** sim-core v0.5.0, unchanged · **Depends on:** PL-M5b (merged) · **Lane:** A, beside PL-M7 (rivals and conflict)

## Out of scope

- **Any balance change.** No key in `balance.yaml` moves; PL-M10 owns tuning. PL-M5b follow-ups (b), (d), (e), (f) and (g) stay with PL-M10.
- **Rival and conflict code** (PL-M7's lane): splinters as rivals, `conflict`, rival organisations. `council.split_away` changes only the one line that reads `LEADER_ID` (sub-task 1), landed before PL-M7 builds on it.
- New screens, new API routes, a "load practice save" button in the game, or practice saves made by the game itself. The tool is a developer and playtest tool, never imported by `plaza`.
- State surgery: no practice save is edited after play. Every position is reached by actions and months the game accepts from a player.
- Schema changes (no migration expected).

## Sub-tasks (commit after each)

### Part 1: the council fixes (merged first, so PL-M7 builds on them)

1. **One name for the player's person.** Add `player_person(state)` to `plaza/sim/structure.py` (the organisation chart's root, else `LEADER_ID` for a game with no root yet), and make `actions.player_id` call it. In `council.py`, `council_actions.py` and `council_views.py`, every use of `LEADER_ID` that means "the player" reads `player_person(state)`: `is_player_holder`, `choose_challenger`, `resolve_challenge` (the player as challenger), `depose` (the player restored, or seated as the home plaza's holder), `split_away` (the player never leaves), `check_standing` (the player's own plaza), `appoint_holder` (the leader is refused as a holder), `cast_vote` (the player's seat; the player as challenger), the council view's eligible holders, `start_council`, and `leader_id_of`'s fallback. Functions that take only a `Council` get the state or the person passed in. After this, `LEADER_ID` appears in council code nowhere, and in `plaza/sim` only where a new game creates the founding leader (`members.py`) and in `player_person`'s fallback. The same fallback in `recruitment_views.offer_hint` and `actions._offer_maker`'s default (the pitch is the leader's) reads `player_person` too (question 2).
2. **The wrong person convicted (found while surveying).** `cases._capture` calls `leader_lost`, which ends `leader_id_of(council)`, while the agency takes into custody the chart's root (`root_leader`). The two differ when the player has been deposed and plays on as a holder: the agency holds the player, and a conviction would end the council's leader instead, then repoint the player's founder mark to that leader's successor. `leader_lost` gains the person actually convicted. Question 1 asks what happens when that person is the player as a deposed holder.
3. **An expulsion counts as a council loss (follow-up c).** `council.LOSS_REASONS` gains `"expelled"`, as `recruitment.LOSS_REASONS` already has it, so a member expelled through the suspect actions counts in `_losses_this_month` against the plaza they worked at the last council phase, and in the holder's 12-month losses term. The Explain line ("losses") needs no change.
4. **Tests for part 1.**
    - Unit, capture then succession (`tests/unit/test_council.py`): a game whose leader is convicted with a seated holder; then the successor's council view (`leader_id`, `leader_name`, eligible holders exclude the successor), `appoint_holder` refusing the successor, the successor's lobbying counted at full influence once custody ends, and a holder's confidence terms read as before the capture.
    - Unit, the successor deposed: the same game driven to a passed removal; the successor (not person 1) is seated as the home plaza's holder, has a seat on the next motion, may cast a vote, is the challenger chosen in holder standing, and stays in the organisation in a split. Each assertion fails on `main`.
    - Unit, the wrong person (sub-task 2): the player deposed, then convicted; the council's leader stays, and question 1's outcome holds.
    - Unit, expulsion: a holder's plaza member expelled; the month's `HolderMonth.lost` is 1 and the losses term moves by `loss_per_member`. Fails on `main`.
    - Property (`tests/property/test_council.py`): over random seeds, after any capture and succession no council view, motion seat or holder names the person who was captured, and the player's person is never a seated holder in leader standing.
    - A source guard: `LEADER_ID` is not imported by `council*.py`.
5. **Golden, state cache, CHANGELOG; merge part 1.** Run golden seeds 1-3 and the state cache. If they move, re-record once with a CHANGELOG line naming the fix that moved them; otherwise record "unchanged". Open a pull request for part 1 and merge it with a merge commit **without** a milestone trailer (as PL-M5b's fixes), so PL-M7 can merge `main`.

### Part 2: practice saves

6. **A save-driven game.** `backend/tests/practice.py`: a `SaveDriven` mixin that runs the existing reference players (PL-M3a.1's load player, PL-M3c's logistics player, PL-M5b's cautious and aggressive players) through a save instead of memory: each action through `saves.run_action`, each month through `saves.run_turn`, the state read back from the save. The players' decisions are unchanged; a player only adds the few actions its scenario needs (seating a head of security, appointing holders, a tribute proposal). The tool sets `PLAZA_LLM_ADAPTER=templates`, so no network call is made.
7. **The scenarios.** Each has a pinned seed, a turn limit and a stop condition read from the save's state; it plays month by month and stops at the first month that meets the condition. If the pinned seed fails, it tries the next seeds in a short list, then exits non-zero naming the condition that was not met (a later balance change in PL-M10 can move a seed; the nightly test below catches that).

    | Scenario | Background | Player | Stops at (the save's month) |
    | --- | --- | --- | --- |
    | `pt-start` | accountant | none | turn 0, January 2006: a new game made by `create_save`, nothing played |
    | `pt-growth` | accountant (its free retail front) | PL-M3c's logistics player | a month in 2009 at stage 2 (20-59 active members) with at least one cell, two open sites, an open route, a front and at least one named shipment in transit |
    | `pt-heat` | smuggler | PL-M5b's aggressive player, with a head of security seated (as `tests/e2e_fixture.py`'s `cases`) | a month in 2011 with the organisation's heat in the **raised** band, a discovered case at investigation stage, and exactly one member under suspicion (question 4) |
    | `pt-council` | smuggler | the load player, appointing a holder in each held plaza it can, and proposing tribute rises that depress confidence until it is near the line | December 2012 (turn 83), after November's council phase opened the agenda: at least two seated holders, their mean confidence in **30-40** (the deposition line is 30; question 3) |
    | `pt-captured` | smuggler | the aggressive player, promoting a lieutenant and appointing them a holder | the first month the leader is in custody (`Enforcement.custody_case` set, not yet convicted) with a successor candidate: a seated holder, or an active member of holder rank |

8. **`tools/practice_save.py`.** `uv run --project backend python tools/practice_save.py <scenario> <name> [--save-dir DIR] [--replace]`. It writes `<save dir>/<name>.db` (the API's save folder by default, `PLAZA_SAVE_DIR` respected), refuses an existing name unless `--replace` (question 5), prints the save's path and the scenario's one-line position (date, members, heat band, open cases and so on, from views only), and prints nothing hidden. `--list` names the scenarios. A `make practice-saves` target builds all five as `pt-start` ... `pt-captured`.
9. **Tests for part 2.** In `check`: `pt-start` builds, opens through the API, and its first month plays. In `nightly`: every scenario builds from its pinned seed (not a fallback), meets its stop condition, opens through `GET /api/saves/{name}`, plays one more month through the API without error, and each build takes under 180 s on the runner (each build's time is printed). A unit test checks that the tool's printout carries no hidden field (the informant flags, true odds or intel), as PL-M5b's view guards do.
10. **`docs/playtest.md`.** For each scenario: what it sets up, what to try first, and what to look at. The launcher steps (build the saves, double-click `Plaza.cmd` or run `tools/launcher.py`, Main menu → Load → the save), the command line route (`make dev`), how to rebuild a save, and that the saves are ordinary games (playing one changes it; rebuild to start again). Linked from `docs/README.md`'s task list and the root README.
11. **Readings, decisions, merge.** Record each scenario's seed, stop turn, build time locally and on CI, and the position it reached. CHANGELOG entry. Merge with a merge commit ending `Milestone-Tag: pl-m5c-done`.

## Acceptance criteria

- [x] **(a)** After a capture and succession, the council view, motion seats, votes, deposition, splits and confidence terms read the successor as the player and the council's leader; no council module imports `LEADER_ID`. The new unit tests fail on `main` and pass here. *Met: `test_after_a_capture_the_successor_deposed_plays_on_as_holder` and the property test fail with `main`'s reads (decision 2); the source guard passes.*
- [x] **(c)** An expelled member counts as a loss in their holder's plaza that month and in the 12-month losses term. The test fails on `main` and passes here. *Met: `test_an_expulsion_counts_as_a_loss_in_the_holders_plaza` (decision 4).*
- [x] Part 1 merged to `main` before part 2's pull request, with green `check`, `e2e` and `determinism`. *Met: PR #18, `55dcc77` (decision 8).*
- [x] Each of the five scenarios builds through the real save path with its pinned seed, meets its stop condition, opens and plays a month through the API, and takes under three minutes (nightly reading, local and CI). *Met: decision 12's table locally; CI's nightly passed (decision 13).*
- [x] `docs/playtest.md` lists the five saves and the launcher steps. *Met, linked from the root README and `docs/README.md`.*
- [x] No `balance.yaml` value changes (`git diff main -- backend/plaza/data/balance.yaml` empty). Golden and state cache unchanged, or re-recorded once with a CHANGELOG line naming the fix. *Met: both unchanged through both parts, not re-recorded.*
- [x] `make check` and `make e2e` pass; CI's `check`, `e2e` and `determinism` are green on the branch. *Met: locally (year-30 gate max 136 ms; e2e 13 of 13) and on PR #19.*
- [ ] Merged through a pull request with a merge commit ending `Milestone-Tag: pl-m5c-done`.

## Manual check (Reece)

Build the five saves, start the launcher, load each, and play a few months: the Council screen in `pt-council` (the agenda open, confidence near the line), the Investigations and Agency screens in `pt-heat` (one suspect), and the custody notice on the Overview and Agency screens in `pt-captured` (Continue until conviction or release; on conviction the successor leads and the Council screen names them).

## Reece's decisions (2026-12-05)

Approved as written: all six defaults accepted.

## Questions for Reece (as asked; answered above)

1. **The player convicted while a deposed holder** (sub-task 2). PL-0007 covers the leader's capture, not the player's after a deposition. *Default:* the player's person is ended, the council's leader stays, and the game ends with a new reason, `player_captured` ("you were convicted while a plaza holder"); the save keeps its history. *Alternative A:* the player plays on as the council's leader, as a capture of a leader would let them. *Alternative B:* the player plays on as the member of holder rank the council would choose for their plaza.
2. **The recruitment fallback** (sub-task 1). `recruitment_views.offer_hint` and `actions._offer_maker` fall back to `LEADER_ID` when a search's sponsor has left. They are not council code but are the same defect: after a capture the pitch's preview reads the convicted leader. *Default:* fix both here. *Alternative:* leave them for PL-M10 as a follow-up.
3. **"Near the deposition line"** for `pt-council`. *Default:* the seated holders' mean confidence is 30-40 (above the line of 30, so December's vote and the months after decide whether a challenger rises), at least two holders seated, with the agenda open. *Alternative:* already below 30 for some months, so a challenger rises within the next months.
4. **"One suspected informant"** for `pt-heat`. *Default:* exactly one member whose suspicion reading's lower end is above "none", as the Agency screen shows it. The tool neither checks nor prints whether that member has truly flipped (hidden). *Alternative:* require that the suspect has truly flipped, checked by the tool from the hidden state and never printed.
5. **An existing save of the same name.** *Default:* refused unless `--replace`, so a practice name can never overwrite a game in progress by accident. *Alternative:* replaced always, as TST's `quickstart_saves.py`.
6. **Pinned seeds and fallbacks.** *Default:* each scenario has one pinned seed and three fallbacks; the nightly requires the pinned seed, so a PL-M10 change that moves it is noticed and re-pinned there. *Alternative:* the pinned seed only, failing at once.

## Notes for the session

- PL-M7 runs at the same time. Touch no rival, conflict or splinter-as-rival code; in `council.py` change only `LEADER_ID` reads. Land part 1 first and tell Reece when it is on `main`.
- The tool reads hidden state only to test its stop conditions (custody, heat band, suspicion), and prints views only.
- The players live under `backend/tests/` beside the reference players they reuse; `tools/practice_save.py` puts `backend` on the path, as `tools/e2e_*` in TST do. Nothing under `plaza/` imports them.
- Content rules: the docs and printouts describe positions in the game's own words (sites, routes, cases, heat); no procedural text.

## Decisions made

1. **Part 1's shape.** `player_person(state)` lives in `structure.py` beside `root_leader`; `actions.player_id` calls it. Council helpers that took only a `Council` now take the player's person as an argument (`leader_id_of`, `is_player_holder`, `council_body`, `mean_confidence`), and `council_leader(state)` reads the council's leader from a state. `LEADER_ID` remains only in `members.py` (the founding leader at New game) and in `player_person`'s fallback.
2. **Where the defect showed.** In leader standing the council stores its leader, so a successor already led correctly. The founder's id surfaced once the successor was deposed: `depose` seated the captured founder as the home plaza's holder, the player's view, seat, vote and challenge then pointed at that ghost, and the successor was no holder at all. `test_after_a_capture_the_successor_deposed_plays_on_as_holder` and the new property test fail against `main`'s behaviour (checked by patching `player_person` to return 1); the view and split tests guard the rule and pass either way, because `main` happened to read the right person there. Splits only arise in leader standing, where the player is the leader, so the split change is consistency, not a live defect.
3. **The player convicted as a deposed holder (question 1).** `cases._capture` passes `player_person`, the person actually in custody. When that person is not the council's leader, `player_lost` ends their employment, drops their holder seat and ends the game with `player_captured` (`Council.game_over`, 15 characters, within the column's 20; no migration). `leader_lost` refuses a person who is neither the leader nor the player.
4. **Expulsion (follow-up c).** `"expelled"` joined `council.LOSS_REASONS`. The test sets the worker's last-phase plaza (`Council.work`) directly and a suspicion, so the expulsion is legal, and fails with `main`'s reasons.
5. **An inherited flake: `test_recruitment_invariants`.** Twice in this session it failed with `GameOverError`: a no-promotion game whose leader is captured with no successor (PL-M5b decision 14), then the next month's action refused. Both examples fail identically on `main` (`c22e8cf`):

    | Example (seed, turns, policy, zone, factor) | `main` | Branch before the fix | Branch after |
    | --- | --- | --- | --- |
    | 854, 227, lag 9,000, transit corridor, 197 | GameOverError | GameOverError | pass |
    | 242, 242, match 10,000, producing region, 138 | GameOverError | GameOverError | pass |

    The fixture was at fault (TST rule 5 by analogy): the loop now stops when the game ends, as PL-M5b did for `test_members.py`. The final check is not dropped: a running game's player's person is a member, and an ended game must have ended by capture with no successor. Every per-month invariant is unchanged. The cause (a no-action game captured) stays PL-M10's follow-up (d).
6. **Golden and state cache.** Unchanged and not re-recorded: `make check` passed with both byte-identical (no golden or cached game reaches a capture or an expulsion).
7. **Part 1's readings.** `make check` passed locally (year-30 timing gate: mean 104 ms, max 114 ms); `make e2e` 13 of 13.
8. **Part 1 merged** as PR #18 (`55dcc77`, merge commit, no milestone trailer) on 2026-12-06, with `check`, `e2e` and `golden` green on its head.
9. **`pt-heat`'s informant (Reece, 2026-12-06, changing question 4's default).** The approved test, exactly one member whose suspicion reading starts above "none", is never met. Once a head of security is seated every member is read, and the ranges are two steps wide. On seeds 1-6 through 2010-2011, about 20 members read above "none" each month and 5-7 start at the second step. Reece chose question 4's alternative: exactly one active member has truly turned. The tool reads that from the hidden state to stop, and prints only the number of members under suspicion, as the Agency screen shows. A test checks that the printout is the same when nobody has turned. In 2011 (aggressive player, seeds 1-6), truly turned members, with raised heat and an open investigation:

    | Seed | 1 | 2 | 3 | 4 | 5 | 6 |
    | --- | --- | --- | --- | --- | --- | --- |
    | Turned in 2011 | 2 | 0-1 | 0 | 1 | **1** | 0-2 |
    | Investigation open | from turn 65 | no | no | turn 62 only | **turn 60** | to turn 68 |
    | Heat band | raised | raised | raised | low | raised | raised |

    Seed 5 is pinned (January 2011), with seeds 1, 2 and 6 as fallbacks.
10. **The players.** `tests/practice.py` runs PL-M3a.1's load player, PL-M3c's logistics player and PL-M5b's aggressive player through a save (`SaveDriven`: `saves.run_action` and `saves.run_turn`), their decisions unchanged. What the scenarios add, and why:
    - `pt-growth`: one cell, with three root members, once cells unlock.
    - `pt-heat`: a head of security, as PL-M5b's e2e fixture.
    - `pt-council`: a holder in every held plaza that may have one, each a member promoted to lieutenant, **from February 2012** (`COUNCIL_APPOINT_TURN = 73`). A new holder's confidence drifts from about 54 to under 30 in about 11 months (seed 1), and six months under 30 depose the leader. Holders appointed earlier (from 2008) deposed the leader long before 2012; appointed in February, three holders average 34.3 at December's council.
    - `pt-captured`: one lieutenant, the successor candidate. Holders are left out for the same reason (the leader was deposed before any capture).
11. **An inherited defect found by the practice saves: shipment results out of id order.** Building `pt-heat` under the test suite's cache check failed at turn 21: the kept state differed from the save. A consignment that leaves and lands within one month (id 97, turn 19) was appended after older ones still on the road (id 93, landing in turn 20). The save reads results back by id, so the two orders differed. This happens on `main` too (PL-M3c's logistics). It changed no result: PL-M5a's `heat.named_this_month` walks the results from the end, and the month's own results are always appended last in memory. But the kept state's digest no longer matched a reload. Fix (rule 8, both lanes merged): the month keeps `results` sorted by id, as every tuple of state, and `named_this_month` reads every result of the month instead of stopping at the first older one, which gives the same set in every case. Two tests: one checks results are read when kept by id; one (aggressive player, seed 5, 24 months) fails without the sort and passes with it.
12. **Readings, locally** (the nightly test, without the cache check, as the tool runs; `make practice-saves` gives the same):

    | Save | Seed | Stops at | Build |
    | --- | --- | --- | --- |
    | `pt-start` | 1 | turn 0, January 2006 | 0.3 s |
    | `pt-growth` | 1 | turn 36, January 2009: 24 members, a cell, 3 sites, 4 routes, a front, named shipments in transit | 5.1 s |
    | `pt-heat` | 5 | turn 60, January 2011: raised heat, an investigation, one member turned | 6.1 s |
    | `pt-council` | 1 | turn 83, December 2012: 3 seated holders, mean confidence 34.3, agenda open | 8.1 s |
    | `pt-captured` | 5 | turn 90, July 2013: the leader held, a lieutenant to succeed | 9.5 s |

    **The cache check and the time budget.** The suite runs with `PLAZA_STATE_CACHE_CHECK=1`, which reads the whole save again after every action and month: `pt-council` then took about 165 s alone and over 180 s in a full run. The three-minute budget is the tool's, so the nightly test times each build with the check off. `pt-heat` is also built under the check, in `nightly` (90 s), since that is the build that found decision 11's defect. In `check`, the practice tests take 9 s: `pt-start` through the tool and the API, the refusal of a name in use, and `pt-heat`'s printout without the check.
13. **CI** (PR #19 at `cb2dc1d`): `check`, `e2e`, `golden` and `changed` green. The nightly dispatched on the branch (run 47980115516) passed all 18 nightly tests, including the five pinned-seed builds under the 180 s budget and `pt-heat` under the cache check. Its turn-time reading was mean 149 ms, p95 323 ms, max 1,004 ms on the shared runner.
14. **Follow-ups.**
    - PL-M10: `pt-council`'s organisation has lost its sites to the agency by December 2012 (the load player never reopens them), so it is short of cash. A council player with its own economics would make a richer save.
    - PL-M10: a new holder's confidence falls from about 54 to under 30 within a year with no action (decision 10). A competent leader keeps holders only by lobbying or cutting tribute; worth reading against spec §18 when the council's keys are tuned.
    - PL-M10 re-pins any practice seed its tuning moves; the nightly test names the scenario.
    - A "load practice save" entry in the game itself was out of scope; the tool and `make practice-saves` stand in for it.

# PL-M9c: Balance groundwork for PL-M10 (brief)

Dec 11, 2026 · drafted by the PL-M9c session from Reece's instructions of 2026-12-11; **approved by Reece on 2026-12-11: all nine defaults accepted**

**Goal:** PL-M10 starts from players it can trust, a list of every target it inherits, and one command that reads them all. **(1)** Every reference player spends through one small **budget planner**: pay first, then bills and debts, then reserves for planned sites, then growth. It replaces the ad-hoc rules (PL-M7c's hiring holds and lab reserve) and ends the inherited insolvency: PL-M7c's import player on seeds 7, 17, 21, 22 and 35, and PL-M3c's logistics player, which owes pay from year 2 (PL-M5b decision 17, PL-M7c decision 12). Five strategies for PL-M10 are added: **cautious, aggressive, launderer, warlord, importer**. **(2)** `docs/balance-targets.md`: every calibration target from PL-M3b to PL-M8b in one table, with its owner, its current 40-seed reading and its status, plus the drift of the agency's targets on `main` since PL-M5b and spec §18's targets. **(3)** A calibration runner: one command plays every strategy over seeds 1-40 for 10 years, events off and on, writes the table to a file, and runs in the nightly workflow.

**No game rule, balance key or data value changes.** Nothing under `backend/plaza/sim/`, `backend/plaza/data/`, `backend/plaza/events/`, `backend/plaza/db/`, `backend/plaza/api/`, `backend/plaza/llm/`, `backend/migrations/` or `backend/plaza/loader.py` changes; `git diff main --stat` on those paths is empty at merge.

**ADRs:** TST ADR-0002 (seeded, derived randomness), SC-0011 (determinism is the contract), PL-0008 (content rules) · **Spec:** §18 (TST's balance runner and strategy scripts: cautious, aggressive, launderer, warlord; v1 targets) · **Precedent:** TST `tst/balance/` (strategy scripts, the balance runner, `known_misses.py`); the reference players in `backend/tests/` (`load.py`, `logistics_reference.py`, `agency_reference.py`, `rivals_reference.py`, `imports_reference.py`, `quality_reference.py`, `events_reference.py`, `practice.py`) · **Core:** sim-core v0.5.0, unchanged (already pinned) · **Depends on:** PL-M9a (merged; `main` at `dd9abc6`) · **Lane:** A (the spine, ahead of PL-M10)

## Out of scope

- **Any tuning.** No balance key, data value or rule changes, even where a reading misses. Misses are recorded for PL-M10.
- **Setting PL-M10's bands.** Spec §18's targets and PL-M8's and PL-M8b's event readings are read and listed; their bands are PL-M10's to set.
- **The load player** (PL-M3a.1 decision 18's load in `tests/load.py`: the timing gate, the e2e fixture, the live-save equivalence tests). It is a load for measuring persistence, not a strategy, and stays as it is, so turn-time readings stay comparable.
- Fixing inherited defects the runner finds (PL-M8b follow-up 4's claim invariant, PL-M7b's nightly seed 6, and others). They are recorded with their owner.
- New screens, API routes, CLI commands in the game, or schema changes.

## Sub-tasks (commit after each)

### Part 1: the planner and the players

1. **The package** (question 1). `backend/plaza/balance/`, outside `plaza.sim`, which nothing in the game imports (a unit test checks that no module under `plaza/` other than `plaza/balance/` imports it):
   - `game.py`: a pure driver (state, balances, RNG factory, data; `act`, `month`), as `tests/load.py`'s `PureGame` but owned here. `PureGame` stays in `tests/load.py` for the load.
   - `planner.py`, `strategies.py`, `targets.py`, `calibrate.py` (below).
   The existing `tests/*_reference.py` modules keep their names, entry points and reading functions, so the guards that import them change only where a class moved. Their players are rebuilt on `plaza.balance`.
2. **The budget planner** (`planner.py`). A pure function, called once a month before the player acts: `plan(position, wants, policy) -> Budget`.
   - **Position**, read from what the screens show (the books, the months-of-cash KPI's cost base, pay owed, loans, producers' bills, cash away from home), never from a hidden field: dirty cash at home, clean cash, the month's pay bill, pay owed, instalments and producers' bills falling due, and the month's other dirty costs (supply, site running, upkeep, patronage, haul, tolls, war spending already set).
   - **Four tiers, in order.** (1) **Pay**: pay owed, then next month's pay bill. (2) **Bills and debts**: instalments and producers' bills due, then the other running costs. (3) **Reserves**: the setup cost of every site and front the strategy plans to open within `reserve_months`, and a war's cost for `war_months` if the strategy plans one. (4) **Growth**: what is left above a buffer of `buffer_months` of tiers 1 and 2.
   - **Wants.** Each strategy lists its growth wants in its own order (hire, open a site, open a route, buy a front, buy an import, raise war spending, pay the leader, launder). Each want carries its one-off cost and its monthly cost. The planner grants a want only if the growth budget left covers its one-off cost plus `buffer_months` of its monthly cost, then takes both from the budget.
   - **Shedding.** When tiers 1 and 2 exceed dirty cash at home, the planner grants no growth and returns cuts in a fixed order: war spending to 0, plaza spending and patronage to 0, laundering paused (it moves dirty cash out of reach of payroll), hiring offers withdrawn, then the newest members let go until the pay bill fits. The order is recorded in Decisions made.
   - **Policy** (question 2): `buffer_months`, `reserve_months`, `war_months` and the shedding switch are the strategy's, as named constants in `strategies.py` marked tunable-exempt (they describe a player, not the game).
3. **Players on the planner.** Each existing reference player keeps its moves and its switches and gains the planner in place of its own spending rules (question 3):

   | Player | From | Used by |
   | --- | --- | --- |
   | `idle` | PL-M5b's cautious (no action) | PL-M5b's cautious target; the nightly campaign's passive game is unchanged (it plays through the save with no player) |
   | `passive` | PL-M7b's passive (crews of two holding plazas) | PL-M7b's passive target |
   | `logistics` | PL-M3c's reference (recruits to 90, three sites, four routes) | PL-M3c's named-shipment guard |
   | `agency_aggressive` | PL-M5b's aggressive (logistics, heavy tax each January) | PL-M5b's aggressive targets; PL-M5a's heat reading; the events caps test |
   | `warlord_7b` | PL-M7b's warlord | PL-M7b's warlord target; the events caps test |
   | `imports` | PL-M7c's imports player; its hiring holds and lab reserve are removed, the planner's tiers 1-3 do their work | PL-M7c's targets; PL-M7d's quality reading (every cut at one level) |
   | `practice` players | PL-M5c's and PL-M9a's scenario players | the practice saves (re-pinned if a position moves, sub-task 10) |

4. **The five strategies for PL-M10** (`strategies.py`; question 4 lists each one's moves). Each plays one background, uses the planner, names a successor once a member is eligible (question 5), answers events with their first choice (the answers phase's default), and records nothing the screens do not show:
   - **cautious**: grows to stage 2 at the pace its budget allows; the start site plus one greenhouse; one route at a time; light or standard tax; when organisation heat reaches **raised** it stops growing and lowers its loads until heat falls; buys a retail front when the budget allows and launders at or below plausible; never opens a war and accepts any truce offer.
   - **aggressive**: `agency_aggressive`'s moves (recruit to 90, the three sites, four routes, heavy tax each January) at the pace its budget allows, plus heroin and fentanyl labs on PL-M7c's dates.
   - **launderer**: the Accountant background; the cautious strategy's production; buys fronts in held plazas as clean cash (or the bridge, PL-M4 question 1) allows, retail first; launders each at its plausible amount, never above; pays the leader from clean cash.
   - **warlord**: aggressive, plus PL-M7b's war move from January 2007, but only once tier 3 holds `war_months` of the war's all-out cost. It fights all-out while that reserve lasts, steps down to open conflict when it runs low, and proposes a truce when cash falls under PL-M7b's three months (the old rule, kept as the exit). This is PL-M7b decision 21's "richer warlord", so a war lasts.
   - **importer**: `imports`' moves with the planner, preferring a crossing lane over Mazatlán when its toll is within `crossing_margin_bp` (PL-M9a follow-up), so more lots travel.
5. **Solvency** (question 6). A game is **insolvent** in a month that ends with pay owed, with dirty cash at home below zero, or with a producer's bill overdue. **Target:** over seeds 1-40, 10 years, events off and on, no game of any planner-driven player (the five strategies and the rebuilt `logistics`, `agency_aggressive`, `warlord_7b` and `imports`) has three insolvent months in a row, and seeds 7, 17, 21, 22 and 35 of `imports` and `importer` have none. A run of three that follows an enforcement or war loss the planner could not have seen (a raid, a seizure, theft, a war's taken plaza, an audit) is recorded with that loss; more than two such seeds for one player is a stop and report.
6. **Tests.** Unit: each tier's order; a want granted only within the growth budget; shedding's order; the position built from views only (every hidden field of a played state re-drawn from another seed gives the same `Budget`, as PL-M5c's printout test). Property (Hypothesis): over random positions and wants, granted one-off costs never exceed dirty cash at home less tiers 1-3, and tiers are never cut for growth. Seeded: each strategy, seed 1, 24 months, twice gives identical states.

### Part 2: the targets document

7. **`docs/balance-targets.md`.** One table, a row per target, each with a stable id (`T-M5b-1`) that the runner uses:

   | Column | Content |
   | --- | --- |
   | Id, target | as its brief wrote it, and its band |
   | Owner | the milestone that set it, and the brief's decision |
   | Measured | player, seeds, years, switches (agency, rivals, conflict, events) |
   | At merge | the reading recorded when it merged |
   | Now (seeds 1-40) | this milestone's reading, on its own player as rebuilt, with seeds 1-10 beside it where the target names them |
   | Status | **met**; **known miss, owned by PL-M10** (with the decision that made it one); or **replaced** (by which target, why, and by whom) |

   Rows, as drafted from the briefs (the session adds any it finds and lists them in Decisions made):
   - **PL-M3b:** none set (placeholders only); its follow-up "read production against headcount" is listed for PL-M10.
   - **PL-M3c:** named shipments a month at stage 2 in 1-2 and at stage 3 in 3-5 (`logistics`, seeds 1-10, 20 years, agency, rivals and events off; ADR PL-0011's "about four at stage 3"); "the threshold rises with stage", **replaced** (Reece, 2026-12-05: it falls for now; PL-M10 restores it); the readings with events on (PL-M8 decision 18) and with rivals on (PL-M7a decision 18) as PL-M10's inputs.
   - **PL-M5a:** heat bites by year 3 (the aggressive organisation raised by December of year 3); cautious stays low; a crewed small lab reaches high in about two years while the start field stays low to raised.
   - **PL-M5b:** aggressive investigation by year 5 on at least 6 of 10; aggressive site lost or leader-level arrest by year 8 on at least 6 of 10 (**known miss, owned by PL-M10**: PL-M7b decision 25, PL-M7c decision 3); cautious at most 2 cases per seed with none past investigation.
   - **PL-M7a/b:** passive loses a plaza by year 6 on at least 6 of 10; warlord ends its all-out war within 24 months by its own rule on at least 6 of 10 (met, but on every seed in the first month: noted); the nightly campaign's seed 6 (**known miss, owned by PL-M10**, decision 28).
   - **PL-M7c:** cocaine the largest line 2006-2009 on each of seeds 1-10; heroin's share falling 2010-2012 to 2014-2016, **replaced** (Reece, 2026-12-09, decision 10) by fentanyl over heroin rising from 2013 to 2014-2016, at most three misses on seeds 1-10; the 7.5-point gap on PL-M5b's site-or-leader target over seeds 1-40 (**known miss, owned by PL-M10**, decision 3).
   - **PL-M7d:** heavy above none in year 1 and below none over years 4-10 on at least 34 of 40; "below none in every year 4-10" **replaced** (Reece, 2026-12-10, decision 13).
   - **PL-M8 and PL-M8b:** events a year by player, criticals, storylines: readings only, no band (PL-M10 sets them); the director's caps (no month over `max_slots`, no two crises inside `critical_gap_turns`, never more than `max_storylines`) as a guard.
   - **Guards that are not calibration targets:** the 360-month campaign (seeds 1-10 reach December 2035 with both books balanced) and the turn-time budgets (PL-M3a.1: year-30 months under 500 ms; 360-month mean under 250 ms). Listed so the document is complete; the runner does not read them.
   - **Spec §18** (read on the five strategies; question 7): a competent cautious strategy survives in most seeds; an aggressive one grows faster but is captured or deposed more often; heat bites by the third year.
8. **Drift** (question 8). A section reading PL-M5b's three targets on seeds 1-40 at each merge to `main` from PL-M5b (`pl-m5b-done`) to PL-M9a, each with the reference player of that commit, beside the readings recorded at the time (10/10 and 6/10 at PL-M5b; 6/10 and 6/10 at PL-M7a, `75e9fab`; 6/10 and 4/10 at PL-M7b, `89b30f6`; 22/40 and 14/40 at `89b30f6`; PL-M7c decision 5). Each step names the milestone whose merge moved it.
9. **A reading that misses and is not already a known miss** is not given a status by this session: it is reported to Reece with both readings (`main`'s and the branch's) before the merge, under CLAUDE.md §11's rules by analogy (seed luck read on seeds 11-40).

### Part 3: the runner

10. **`calibrate.py`** and `make calibrate`: `uv run python -m plaza.balance.calibrate [--seeds 1-40] [--years 10] [--jobs N] [--out DIR]`.
    - Plays every strategy and every instrument player its targets need, over the seeds, with events off and on (each target with the switches its row names; the five strategies with the agency, rivals and conflict on).
    - Games run in parallel processes (`concurrent.futures`, standard library; no new dependency), and each game is a pure function of (player, seed, years, switches), so the output is identical for any `--jobs`.
    - Writes `calibration.md` (the target table's "Now" column with each row's verdict, then a table per strategy: survival to the horizon, captured, deposed, insolvent months, members, revenue, clean and dirty wealth, organisation heat band by year, first case, plazas held, named shipments, events a year) and `calibration.json` (the same, by target id and strategy). Both carry the commit, the seeds and a timing line, and nothing else that varies by machine.
    - Exits 0 when every game ran, whatever the verdicts; exits 1 on an error (an exception, an unbalanced book). A miss is a reading, not a failure (question 9).
11. **Nightly.** `nightly.yml` gains a `calibration` job beside `nightly` (same trigger and `changed` gate, its own runner, `timeout-minutes: 45`), which runs `make calibrate` and uploads the two files as an artifact. Estimated cost, from a local reading (an aggressive 10-year game takes about 5 s, a no-action one about 1.3 s): about 70 core-minutes, so about 20 minutes on the runner's four cores, measured and recorded. The existing `nightly` job (about 22 minutes) is unchanged.
12. **In `check`:** the runner on seeds 1-2 for 1 year with every player, events off and on, asserting both files are written, the JSON has a verdict for every target id in `docs/balance-targets.md`, and two runs with different `--jobs` are byte-identical (timing line excluded).

### Part 4: earlier guards, saves, merge

13. **Earlier guards on the rebuilt players.** Each guard in `tests/` that plays a reference player (PL-M3c's nightly, PL-M5b's property test, PL-M5a's heat test, the events caps test) is run on the rebuilt player and on `main`'s, seeds 1-10 and 1-40, both readings recorded. A guard that leaves its band on the rebuilt player is a stop and report (question 3).
14. **Practice saves and pinned seeds.** Any practice scenario or pinned test seed that no longer reaches its position on the rebuilt players is re-pinned by `docs/playtest.md`'s procedure, with a CHANGELOG line.
15. **Golden snapshots and the state cache.** No golden seed and no cached game uses a reference player: the golden runs are seeds 1-3 advanced 360 empty months through the save, and the state cache records the same games' digests. Both must stay byte-identical, and are not re-recorded. If either moves, that is a rule change, and the session stops.
16. **Readings, decisions, merge.** The runner's full output on the merge commit is committed as `docs/reports/PL-M9c-calibration.md`, and `docs/balance-targets.md`'s "Now" column is filled from it. CHANGELOG entry. Merge with a merge commit ending `Milestone-Tag: pl-m9c-done`.

## Acceptance criteria

- [ ] No game change: `git diff main --stat` on the game's paths (above) is empty; golden snapshots and the state cache byte-identical and not re-recorded.
- [ ] The planner orders pay, bills and debts, reserves and growth; grants growth only within its budget; sheds in its order; reads views only (unit, property and hidden-value tests).
- [ ] Every reference player listed in sub-task 3 spends through the planner, with no hiring hold or lab reserve of its own left (code review; `grep` for the removed rules).
- [ ] The five strategies play 10 years on seeds 1-40, events off and on, without error, and each is deterministic (seeded test).
- [ ] Solvency (sub-task 5) met: no three insolvent months in a row for any planner-driven player on seeds 1-40, events off and on; seeds 7, 17, 21, 22 and 35 of `imports` and `importer` with none; every exception recorded with its loss.
- [ ] `docs/balance-targets.md` lists every target from PL-M3b to PL-M8b with its owner, its 40-seed reading and a status of met, known miss owned by PL-M10, or replaced with its reason; the drift section and spec §18's rows are filled.
- [ ] `make calibrate` writes the table to a file over seeds 1-40, 10 years, events off and on; identical output for any `--jobs`; its nightly job passes on a dispatched run on the branch within its time limit (time recorded).
- [ ] Earlier guards read on the rebuilt players, beside `main`'s readings, all within their bands (or stopped and reported).
- [ ] Practice saves build on their pinned seeds (re-pinned with a CHANGELOG line if moved).
- [ ] `make check`, `make e2e` and CI's `check`, `e2e` and `determinism` green.
- [ ] Merged through a pull request with `Milestone-Tag: pl-m9c-done`.

## Manual check (Reece)

Run `make calibrate --seeds 1-4 --years 3` (a few minutes) and read `calibration.md`: the target table's verdicts and one table per strategy. Read `docs/balance-targets.md` against the briefs' Decisions made. Open the nightly run's `calibration` artifact for the full 40 seeds. Build `make practice-saves`: every save still reaches its position.

## Questions for Reece (each with a proposed default)

1. **Where the players live.** *Default:* `backend/plaza/balance/`, as TST's `tst/balance/`, run as `python -m plaza.balance.calibrate`. The players become code the runner and PL-M10 own, not test helpers; nothing in the game imports them. *Alternative:* `backend/tests/strategies/`, beside today's reference players, run as `python -m tests.calibrate`.
2. **Planner settings.** *Default:* each strategy's `buffer_months`, `reserve_months` and `war_months` are named constants in `strategies.py`, marked tunable-exempt (they describe a player, not the game), so `balance.yaml` is untouched. Proposed: cautious 6, 6, none; launderer 6, 6, none; aggressive 2, 3, none; warlord 2, 3, 6; importer 3, 3, none; every instrument player 2, 3 (`warlord_7b`: 3 months, its old rule). *Alternative:* a `strategies` section in `balance.yaml` (a data change, so not in this milestone).
3. **The guards' players.** Rebuilding them on the planner changes how earlier targets are measured. *Default:* rebuild them, as instructed. Every earlier guard is re-read on seeds 1-10 and 1-40 beside `main`. A guard that stays in its band is recorded; one that leaves it stops the session for your decision (re-band, keep the old player as that guard's instrument, or a known miss for PL-M10). The likeliest to move is PL-M3c's: `logistics` hires only what it can pay, so it may spend fewer months at stage 3. *Alternative:* leave every guard's player as it is, and put the planner only in the five new strategies.
4. **The strategies' moves** (sub-task 4). *Default:* as drafted. Each is built from the nearest existing player, so its readings can be set beside the old ones. *Alternative:* name moves to add or drop.
5. **Successors.** A capture with no one of holder rank ends the game (PL-M5b decision 14), and no current reference player promotes a lieutenant. *Default:* all five strategies promote their most senior eligible member to lieutenant once they have one, as a competent leader would, so spec §18's "captured or deposed more often" compares how often each is caught, not whether it planned. The instrument players keep their behaviour (no successor), so their guards are unchanged by this. *Alternative:* no strategy names a successor.
6. **Solvency's measure** (sub-task 5). *Default:* insolvent = a month ending with pay owed, dirty cash at home below zero, or a producer's bill overdue; the target is no run of three, with losses the planner could not see recorded, and more than two such seeds for one player a stop. *Alternative:* no insolvent month at all, on any seed.
7. **Spec §18's readings.** You asked for 10 years; spec §18 says "to December 2016" (11 years). *Default:* the runner plays 10 years, and spec §18's rows are read at December 2015 and say so; PL-M7c's targets, which need 2016, are read on their own 11-year run. "Most seeds" is read as PL-M5b's convention (at least 6 in 10, so 24 of 40), "grows faster" as the aggressive strategy's median members and revenue in year 10 above the cautious strategy's, and "captured or deposed more often" as more captures plus depositions over 40 seeds. These are readings: PL-M10 sets the bands. *Alternative:* 11 years for every strategy (about 10% more time).
8. **Drift.** *Default:* re-read PL-M5b's targets on seeds 1-40 at each merge commit from `pl-m5b-done` to `main` (about eight commits, about 5 minutes each), in a separate worktree per commit. *Alternative:* only the readings already recorded in the briefs.
9. **Misses in the nightly.** *Default:* the `calibration` job fails only on an error; misses are in the file. *Alternative:* it fails when a target that is **met** today misses (a regression guard), leaving known misses as readings.

## Notes for the session

- sim-core is used as released. A defect goes to Reece.
- The players use only game actions and what the screens show, as a player would; where an existing player reads hidden state to decide (a stop condition in `practice.py` is the exception the tool already documents), the new planner does not.
- The content rules bind every new file: strategy names, comments and the table's text describe play in the game's terms only.
- Long runs write their output to files (TST rule 7 by analogy); a local run over 40 seeds is dispatched to the nightly workflow on the branch when it would pass an hour.

## Decisions made

1. **Approval (Reece, 2026-12-12).** The brief was approved with every proposed default (questions 1-9).
2. **PL-M3c's guard keeps its player (Reece, 2026-12-12).** On the planner the logistics player hires only what it can pay. With agency, rivals and events off its economy loses money on every seed, and it never passes stage 1 in 20 years on seeds 1-10. So PL-M3c's named-shipment guard could not be read on it. The old player is kept unchanged as that guard's instrument (`FrozenLogistics`).
3. **Solvency (Reece, 2026-12-12).** Sub-task 5's target was "no three insolvent months in a row for any planner player". On seeds 1-40 most such runs come in operations that lose money every month whatever the planner does (the start economy of the import and logistics players on seeds 8, 9, 17, 21, 22, 23, 26, 29, 35). Reece's decision:
   - each run of three or more insolvent months is classed by its cause:
     - **growth**: a want the planner granted in the three months before it;
     - **shock**: a loss it could not see (raid, seizure, theft, a war's taken plaza, an audit) in the three months up to its start;
     - **running loss**: otherwise;
   - the target (T-M9c-1) is at most 2 growth seeds a strategy;
   - running-loss seeds are known misses, owned by PL-M10.

   Reading: worst 2 (aggressive and warlord, seeds 23 and 29): **met**.
4. **The earlier guards keep their players (Reece, 2026-12-12, question 3's stop).** Rebuilt on the planner, the players grow more slowly and draw less heat. These guards left their bands against `main`'s readings (40 seeds, 10 years):

   | Guard | `main` | Rebuilt |
   | --- | --- | --- |
   | T-M5a-1 | 11/40 | 0/40 |
   | T-M5b-1 | 5/10; 19/40 | 2/10; 3/40 |
   | T-M7c-1 | 10/10; 36/40 | 7/10; 28/40 |
   | T-M7d-1 | 35/40 | 26/40 |

   Played by the planner players, the practice saves reached their positions only on a few seeds: `pt-heat` on 1 of 40, `pt-council` on 2, `pt-import` on 8 and not on its pinned seed.

   Reece chose option (a):
   - every earlier guard and the practice saves keep the pre-planner player, frozen and unchanged, in `plaza/balance/frozen.py` (idle, passive, logistics, aggressive, warlord, imports, the two cut players);
   - a parametrised unit test plays each port beside its original in `tests/` (36-90 months) and asserts identical state and balances;
   - `tests/*_reference.py` and `tests/practice.py` are `main`'s, unchanged, so no practice save or pinned seed moved (no re-pin);
   - the planner is used by the five strategies (spec §18 and T-M9c-1) and by the rebuilt players, which are readings only (T-M9c-2).
5. **The planner's design.**
   - Tiers: pay, then bills (the month's loan instalments and producers' bills due this month or next, kept whole), then reserves (wants the strategy plans within `reserve_months`), then a buffer of `buffer_months − 1` months of pay and running costs.
   - Growth is granted in the player's order while each want's one-off cost plus `buffer_months` of its monthly cost fits.
   - When dirty cash at home is below pay plus bills, nothing is granted, and the planner sheds, in order: war spending, plaza spending, laundering, pending offers.
   - Shedding stops at withdrawing offers. Letting members go is not a move a reference player makes: dismissing would lose crews and sites, and missed pay already costs morale and desertion through the game's own rules.
   - Planner players also re-plan production by their three-month margin (±25 a month), switch supplier below a record of 8,000 bp, and take one loan at a time when shedding. All of these are screen actions a player has.
6. **Drift** (sub-task 8), seeds 1-40, events off where present, each commit's own players (`docs/balance-targets.md`, Drift):
   - investigation 10/10 at PL-M5b, 6/10 at PL-M7a, 5/10 on `main`;
   - site-or-leader 6/10 at PL-M5b, 4/10 from PL-M7;
   - the cautious target never moved;
   - passive (T-M7b-1) 9/10 from PL-M7 to PL-M7c, then 4/10 at PL-M7d's merge.

   T-M5a-1, T-M5a-2, T-M5b-1 and T-M7b-1 miss on `main` exactly as on this branch. They are recorded as misses on `main` and reported to Reece for PL-M10, not given a status by this session (sub-task 9). The scripts were run in detached worktrees, outside the repository.
7. **The strategies.**
   - Every strategy crews each site it holds (`staff_sites`, two members a site). Without that, cautious sites lost their crews and the start field closed.
   - Cautious reopens its start field and greenhouse if lost.
   - The launderer buys a front of each type in held plazas, cheapest first, launders at plausible, and pays the leader in December the clean cash above the next front's price.
   - The warlord's war is a want of all-out cost × crew × `war_months`. It fights all-out while six months remain, open conflict while three remain, and otherwise proposes a truce.
   - The importer's import want is the toll plus the producer's whole bill (paid a month later, whole or not at all).
   - Successors: from 2007, the longest-serving member is promoted to holder rank when the pay rise is granted.
8. **Events on and off.** For every strategy the outcomes are identical; only event counts differ. A 60-month check (seed 3; cautious, aggressive, frozen logistics) shows events left to the answers phase's default change only the events, notes and recruitment sub-states, never a balance. This is how the game already behaves (it holds for the frozen player too), recorded as an input for PL-M10.
9. **Runner.**
   - Each target has a fixed run: player, switches, horizon and seeds. A run with its own horizon or seeds keeps it only for a full run (`--years` 10 or more), so `--years 1` stays short.
   - JSON keys are strings.
   - An unbalanced book, a stopped game or an exception is an error (exit 1); a miss is not.
   - Locally the full run took 1,030 games in 1,357 s on 4 jobs (about 53 core-minutes). On GitHub, the `calibration` job of a dispatched nightly run on the branch (run 49015769944, commit `1774b15`) passed in 18 min 9 s, inside its 45-minute limit; the `nightly` job beside it passed in 21 min 23 s.
10. **No game change.** `git diff main --stat` touches only `backend/plaza/balance/`, `backend/tests/unit/test_balance.py`, `backend/tests/integration/test_calibrate.py`, docs, the Makefile, `.gitignore` and `nightly.yml`. Golden snapshots and the state cache are unchanged and were not re-recorded.

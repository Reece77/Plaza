# PL-M19: the legitimacy exit (brief)

Dec 22, 2026 · drafted by the PL-M19 session from Reece's instructions of 2026-12-22; **approved by Reece on 2026-12-22 with all ten defaults**

**Goal:** the leader can win by leaving. Fronts and clean-book businesses grow into a **lawful group**: businesses that launder nothing, stand on their own revenue and build a clean record. When enough clean wealth has stood in businesses that have run clean for long enough, with organisation heat in the low band and no open case on the leader, the player declares the **exit** and spends a year under review. Scrutiny of the group's businesses and the risk of asset tracing rise as the exit nears, and the exit can fail. A successful exit ends the campaign as a win with its own result screen. The score adds clean wealth retained and years since the last case. The **Legitimacy** screen shows progress against each condition, with Explain. **Every v1 target keeps its verdict.**

**ADRs:** PL-0018 (written in sub-task 1 from `docs/v2-design-pack.md`, the pack's paragraph unchanged at its head, as PL-0016 and PL-0019 were), PL-0003 (two books; only the laundering bridges cross), PL-0005 (heat bands), PL-0006 (cases and custody), PL-0008 (content rules, in full), PL-0009 (streams, append-only), PL-0011, PL-0014 and PL-0016 (tree and reach effects), PL-0021 (the leader's account, death, dynasty); inherited: SC-0002, SC-0004, SC-0008, TST ADR-0005. **Spec:** §3 (score and stages), §6 (two books), §12 (heat), §13 (cases); pack §4 "Legitimacy" and §5. **Core:** sim-core **v1.0.0**, as pinned; no upgrade. **Depends on:** PL-M4, PL-M11, PL-M16, PL-M17 and PL-M18, all merged; `main` at `c3998ba`. **Runs beside:** PL-M12 (precursor eras) and PL-M14 (corridors and markets).

## Findings on `main`

Read-only probes at `c3998ba`, events on, the Accountant strategy (`Launderer`), seeds 1-40, 30 years. "Clean wealth" is clean cash, the leader's account and the fronts' book value.

| December | Still playing | Clean wealth, median (max) | In businesses, median (max) | Low heat | Person case on the leader open, discovered or not |
| --- | --- | --- | --- | --- | --- |
| 2010 | 40 | $0.82M ($2.33M) | $150k ($400k) | 11 | 2 |
| 2015 | 39 | $1.77M ($5.08M) | $150k ($400k) | 9 | 12 |
| 2020 | 37 | $2.76M ($7.54M) | $150k ($800k) | 25 | 6 |
| 2025 | 35 | $3.42M ($10.86M) | $150k ($800k) | 29 | 1 |
| 2030 | 34 | $4.20M ($14.29M) | $150k ($800k) | 29 | 1 |
| 2035 | 32 | $4.72M ($14.87M) | $150k ($400k) | 28 | 0 |

1. **The wealth exists but is not in businesses.** Almost all of it sits in the leader's account. A business needs a way to grow, which `main` does not have (question 2).
2. **Fronts compound without limit.** Nothing caps fronts per plaza. Buying retail fronts repeatedly in the home plaza from clean cash, laundering nothing, roughly doubled clean wealth each year ($36k in 2006 to $625k in 2010, median of seeds 1-4). Any wealth threshold would fall to that alone (question 3).
3. **There is no score.** PL-M18 left it out and spec §3's was never built, so the two new components have nothing to add to (question 7).
4. **The spec and the pack differ on a stage gate.** Spec §3 lists the exit as a stage 4 unlock (200 or more members); PL-0018 and these instructions set no such condition (question 4).
5. **`campaign_complete` cannot be reused.** It offers dynasty mode and awards the `full_term` achievement.
6. **A hidden case could leak.** "No open case on the leader" is false during a case the player has not discovered; showing that would reveal it (question 6).
7. **PL-M13 passed the laundering eras of dossier v2 §6 to PL-M19.** These instructions do not mention them (question 9).

## Rules for this milestone

- **No group, no change.** Until the player founds a group, every result equals `main`'s with the same decisions, except that the cap in question 3 refuses a purchase no reference strategy makes. A guard proves it (sub-task 9).
- **Laundering stays as it is.** No front fee, plausibility limit, audit base or existing key moves. New keys go in a new `legitimacy` section of `balance.yaml`.
- **Money:** group money lives in the clean book. The group creates no new bridge between the books.
- **Lanes:** PL-M12's and PL-M14's code is not touched. Shared files (`streams.py`, `state.py`, `turn.py`, `balance.yaml`, `accounts.yaml`, `help.yaml`, `nav.ts`, `App.tsx`, indexes) take appended lines only. `main` is merged by merge commit. Whichever lane merges later renumbers its own unmerged migration.
- **The LLM** gets no new prompt. Reports use offline templates.

**Content rules (PL-0008).** The group is described by revenue, cost, scrutiny and record. No text says how money is laundered, how an owner is concealed, or how tracing is avoided. The tracing Explain names abstract terms only. Businesses, agencies and officials are generated; no real person or firm appears.

## Out of scope

- Playing on as a lawful group (v3), and dynasty mode after an exit.
- Selling the dirty side, or handing it to a successor or rival. It is left behind and reported.
- A market model for lawful businesses, their staff, competitors or tax returns.
- Delegating the exit to a PL-M17 owner; the laundering owner leaves group businesses alone.
- Rival organisations taking an exit; score tuning; Hall of Fame. Balance across strategies is PL-M20's.
- No stubs for any of these.

## The model

All numbers are first values, tuned in sub-task 10 and recorded in "Decisions made".

### 1. The group

- **Found group:** needs one front that is not frozen. Founding is free. The player then **moves a front into the group**. Its laundering is set to 0 and locked, and its **clean clock** starts at 0. Moving it out is allowed and loses the clock.
- **Clean clock:** one month for each month in the group with no audit finding, no case opened on the business that the player knows of, no freeze and no seizure. Any of these resets it to 0.
- **Expansion:** a business grows from level 1 to 5, paid from clean cash into `C1200_legitimate_assets`. Each level costs the type's price, takes three months to build and adds a falling share of the type's revenue (60%, 40%, 25%, 15%), so growth slows and one retail front cannot become the whole group.
- **Counted wealth:** the book value of group businesses with a clean clock of 60 months or more. A level counts once it has stood 12 months, so cash cannot be poured in on the last day. Clean cash and the leader's account do not count, as PL-0018 asks for wealth *held in businesses*. The leader can pay their account back in with the existing action.

### 2. The conditions

| Condition | First value | Shown as |
| --- | --- | --- |
| Clean wealth held in lawful businesses | $3,000,000 counted | amount and share of the threshold |
| Years clean | 60 months, per business | each business's clock |
| Organisation heat | low band (`org_bp` below 2000) | the band |
| No open case on the leader | no person case on them, no case naming them, not in custody | "none known", or the known case |

### 3. Nearness, scrutiny and asset tracing

- **Nearness** (0-10,000 bp) is the group's book value over the threshold, times its value-weighted clean clock over 60 months, each capped at 1. It is 10,000 during a review.
- **Scrutiny:** a group business's monthly audit chance rises with nearness, up to twice its base. It uses the audit draw it already makes, so no draw moves. An audit of a business that launders nothing finds nothing wrong unless its past record is traceable: the chance of a finding falls as the clock runs.
- **Asset tracing:** each month one draw for the group. The chance rises with nearness, the agency's financial-intelligence level (which already carries PL-M13's 2028 tracing era) and the **traceable share**, the laundered part of the last ten years' clean inflow. A trace that lands seizes part of one business through `seizure.py`, with a court record, and resets its clock.
- Relief from the tree and from influence applies through the existing effects only.
- The player sees bands (low, raised, high, severe) and Explain's terms, never the chance or the draw.

### 4. The exit

1. **Declare** when every condition shown is met. A 12-month **review** starts and scrutiny peaks.
2. **Each month** every condition is checked. A lost condition fails the review, says which one, and starts a 24-month wait before the next declaration. The leader's death, capture or removal by the council also ends it.
3. **At the end** a case on the leader that the player had not discovered comes to light and fails the exit. Until then the screen says "none known", and Explain warns that an undiscovered case can still surface.
4. **Success** sets a new status, `lawful_exit`. The game ends on its result screen: the group, its record, wealth retained, what was left behind, and the score. The turn is final, as at a game over. `full_term` is not awarded; a new achievement, `lawful_exit`, is.

A review still open in December 2035 is unfinished, and the campaign completes as it does today.

### 5. The score

Computed at the end of a campaign by a pure function and never read by the simulation. Spec §3's five parts (revenue, territory, survival, clean wealth, the leader's legacy) and the two PL-M19 adds: **clean wealth retained** (group book value, clean cash and the leader's account at the end) and **years since the last case** (cases the player knew of). Points and caps are data in the `legitimacy` section, for PL-M20 to tune. The result screen shows each part.

## Sub-tasks (commit after each, checks green)

1. **ADR and keys.** `docs/adr/PL-0018-legitimacy-exit.md` and its index row; the `legitimacy` balance section; stream `asset_trace`, id 60, in PL-0009's table. (Id 45 is the next free one; 60 leaves room for the two lanes beside this one.)
2. **State.** `plaza/sim/legitimacy/` with its sub-state; migration `0023_legitimacy`; data dictionary. Older saves load with no group.
3. **The group.** Found, move in, move out, expand; the laundering lock; the clock; the cap on new purchases.
4. **Scrutiny and tracing,** with the seizure path.
5. **The exit.** Declare, withdraw, the review, failure, success, the `lawful_exit` status across the turn, API, exports and records.
6. **The score.**
7. **API and Explain.** Views only; a leak test for the hidden case, the chances and the draws.
8. **Front end.** The Legitimacy screen (conditions with progress, businesses, scrutiny and tracing bands, Explain, Declare), the result screen, help entry, navigation entry, e2e smoke.
9. **Guards.** Equivalence with `main` when no group is founded; Hypothesis properties: the ledger balances, clocks never exceed months in the group, counted wealth never exceeds book value.
10. **Calibration** (below), then documents, `CHANGELOG.md` and the merge.

## Calibration

- **New reference strategy, `launderer-to-exit`:** the Accountant until it holds a front, then founds a group, expands from surplus clean cash and the leader's account, keeps heat low and declares when it can.
- **Readings, seeds 1-40 to December 2035, events on.** The existing strategies never declare, so played plainly their exit rate is 0 by construction. Each is therefore read twice: plain, and with the same **exit overlay** (question 8). Recorded per strategy: exits by 2035, the median year, failures by cause, and wealth retained.
- Recorded in `docs/balance-targets.md` as `T-M19-*` **readings, not targets**, for PL-M20.
- **The first values must leave the exit possible and not certain:** `launderer-to-exit` exits on some seeds and fails on some. If no value in sub-task 10 does that, I stop and bring you the table.
- **v1 guard:** every v1 target on seeds 1-40, with the verdicts on `main` beside the branch's.

## Acceptance criteria

1. A group can be founded, grown and lost; each action's money balances in the clean book.
2. Laundering is impossible in a group business, by the player or an owner.
3. Each condition, when broken alone, blocks a declaration and fails a review; one test each.
4. Scrutiny and tracing rise with nearness, all else equal; a seeded test shows both.
5. An undiscovered case appears in no view, refusal or Explain before it surfaces.
6. A successful exit ends the campaign with its own screen, offers no dynasty and does not award `full_term`.
7. The score's parts sum to its total and never feed the simulation.
8. With no group, a 360-turn game equals `main`'s, and golden files change only where the new sub-state adds its fields, with the reason recorded.
9. Every v1 target keeps its verdict; the exit rates are recorded for each strategy.
10. `make check`, `make e2e` and CI's `check`, `e2e` and `determinism` are green; the merge carries `Milestone-Tag: pl-m19-done` and the tag appears.

## Manual check (Reece)

1. Open a game with a front, go to Legitimacy, found a group and move the front in. Its laundering reads 0 and cannot be changed.
2. Expand it, play three months and see the level finish.
3. Open Explain on each condition, on scrutiny and on tracing.
4. In the prepared save `exit-ready`, declare and play twelve months to the result screen.
5. In the prepared save `exit-fails`, declare and read which condition ended the review.

## Questions for Reece

1. **What are the bars?** *Default: $3,000,000 counted, 60 months clean, a 12-month review, tuned in sub-task 10 within $2M-$5M and 36-84 months.* On `main`, 31, 26, 18 and 9 of 40 Accountant games hold at least $2M, $3M, $4M and $5M of clean wealth of any kind at the end of 2029. *Alternative: fixed bars you name.*
2. **How does the group grow?** *Default: businesses expand in five levels with falling returns (model 1).* *Alternative: no levels; the player buys more fronts. One of each type in a plaza totals $1.66M, so a $3M exit would need at least two plazas.*
3. **Cap fronts?** *Default: one front of each type per plaza for new purchases; existing saves keep what they have.* This changes a v1 rule, so it needs your word. In 8 seeds over 11 years, neither the Accountant nor the delegating strategy ever held two of a type in one plaza, and the aggressive strategy held none; the full guard will confirm it. *Alternative: no cap, with only expansion levels limited; the compounding in finding 2 stays.*
4. **Stage gate?** *Default: none; the four conditions are the gate.* The Accountant targets 24 members and would never reach 200. *Alternative: spec §3's stage 4.*
5. **Declare and review, or automatic?** *Default: the player declares, then a 12-month review that can fail.* *Alternative: the exit happens in the first month all conditions hold; the only failure is not getting there.*
6. **A hidden case on the leader?** *Default: shown as "none known"; it surfaces at the end of the review and fails the exit.* *Alternative: only discovered cases count, so a hidden one never blocks an exit.*
7. **Build the score?** *Default: yes, small: spec §3's five parts plus the two new ones, shown on the result screens, with points in data.* *Alternative: record and show only the two new components, with no total, and leave the score to PL-M20.*
8. **How are the other strategies read?** *Default: each plain (0 by construction) and with the exit overlay.* *Alternative: plain only, plus `launderer-to-exit`.*
9. **Laundering eras (dossier v2 §6)?** *Default: they scale the group's scrutiny only (2006-2015, 2016-2020, 2021 onwards), leaving front fees and v1 untouched.* *Alternative: leave them out and give them to PL-M20.*
10. **What becomes of the dirty side?** *Default: it is left behind and listed on the result screen; it neither blocks the exit nor counts in wealth retained.* *Alternative: a fifth condition, that no front outside the group still launders.*

## Notes for the session

- Estimated calibration cost: 440 thirty-year games (five strategies read twice, and `launderer-to-exit`; 40 seeds each) in about 24 minutes on four processes (80 took 258 seconds), split into parts.
- `Launderer` pays surplus clean cash to the leader each December; the overlay must redirect that into businesses.
- A deposed player may take only holder actions, so the group's actions are refused then.
- Every new route needs a `help.yaml` entry (`test_help_routes.py`).

## Decisions made

1. **Two of the conditions read the same businesses from two sides.** *Wealth* counts seasoned book value whatever its record; *clean years* asks that the businesses holding the threshold, longest records first, have each run clean for 60 months. Both are met exactly when businesses with a full record hold the threshold, and each can break alone, which acceptance criterion 3 needs.
2. **An audit finding reuses the audit's own uniform**, so no v1 draw moved. An audit that finds nothing adds no press heat and is logged on its own line.
3. **Levels sit in `C1200_legitimate_assets`** (already in the chart, unused until now). Leaving the group sells them at book value; a front lost another way writes them off to `C5500_losses` in that month's phase.
4. **Yearly marks are kept in every game**, with or without a group, so that the traceable share can look back ten years. Only the `legitimacy` sub-state changes; an older save's marks start when it is next played.
5. **Withdrawing carries no wait.** Only a failed review does. A review still open in December 2035 stays unfinished, and the campaign completes as usual.
6. **Books still shows a front's audit chance as v1 does.** The trace's chance is hidden and shown as a band.
7. **The score keeps spec §3's clean wealth as "clean income, all time"**, beside clean wealth retained at the end, so the two are not counted twice. The units were widened once, because three parts sat at their caps in most games.
8. **The trace's base chance went from 200 to 600 bp** in sub-task 10: at 200 almost no trace landed in 30 years.
9. **`launderer-to-exit` winds its dirty side down for the last year of the clean record**, as `cautious` does when heat is raised. Without it the exit was reached and lost to heat more often than not.
10. **Two practice saves, `exit-ready` and `exit-fails`**, come from the same tool as the others. The browser tests build the same positions in memory, which takes seconds rather than over a minute.
11. **The practice builder checks a move in memory first.** The player tries moves the game may refuse, and a refused action drops the save's kept state, so the next one reads the whole save again. The two exit saves took 186 s and 271 s in CI against the 180 s budget; they now take about 40 s. The budget is unchanged, and every accepted move still goes through the save.
12. **Migration 0024, schema v24.** PL-M14a merged first with `0023_corridors`, so this lane's unmerged migration was renumbered, as the rules for this milestone say.

## Follow-ups

- **PL-M20:** the readings T-M19-1 to T-M19-4 (`docs/reports/PL-M19-readings.md`): heat as the main reason a review fails, no exit for the strategies that own no front, and the score's cap on wealth retained.
- **A refused action drops the save's kept state** (`plaza/db/saves.py`, `run_action`), so the player's next move in a long game waits for a full read. A refusal writes nothing, so the state could be kept. It is on `main` and outside this brief.
- **The Accountant's fronts earn far more lawfully than they launder** in long games; PL-M20 may want to look at front revenue.
- **The People list can show someone who is not an active member** (on `main` `c3998ba` too: accountant, seeds 10 and 18, March 2006; 2 of 60 seeds). Promoting them is refused, so `e2e/m1b.spec.ts`, whose game has a random seed, fails now and then.
- **The nightly calibration job runs close to its 45-minute limit** and was cancelled there on `main` and on all three lanes this week.

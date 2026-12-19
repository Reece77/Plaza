# PL-M17: delegation everywhere (brief)

Dec 19, 2026 · drafted by the PL-M17 session from Reece's instructions of 2026-12-19; **approved by Reece on 2026-12-19: all six defaults accepted**

**Goal:** the player can hand any of five areas of the organisation (**production, logistics, laundering, security, recruitment**) to a member and play at whatever depth he likes, as in TST's M27a. Each area has **one owner** (the player by default). Each owner works under a **money limit**. **One-offs always reach the player as proposals.** A **monthly digest** says what the owners did. **Holiday** plays on until a date the player picks, or until something interrupts. The **Automation screen** sets it all. A weak owner shows in the results. Hidden values never drive what a delegate shows. With nothing automated, Plaza plays exactly as v1.0.0 does: **no v1 target in `docs/balance-targets.md` moves**.

**ADRs:** PL-0017 (new, written in sub-task 1), PL-0002 (phase order), PL-0003 (two books), PL-0008 (content rules), PL-0009 (stream table; row 42 appended), PL-0013; inherited: TST ADR-0005 (the LLM proposes), ADR-0007 and SC-0008 (hidden values), ADR-0013 (one stream per call site), ADR-0014 (immediate actions and pending items), ADR-0015 (delegates act in the decisions phase), SC-0022 (the 1.x promise). **Model:** TST `docs/formulas.md` §40 (areas, owners, limits, one-offs, quality, workload, digest, routine events, screen, what must not move, printed targets) and §17.1 (Holiday); TST brief M27a and its Decisions made. **Design:** spec §11.3; v2 design pack §§2-4 (PL-M17 row; PL-0017; "Delegation (§11.3)"). **Core:** sim-core **v1.0.0**, pinned now; no upgrade (but see question 1). **Depends on:** v1.0 (`pl-m10-done`, `v1.0.0`; `main` at `3b58fe9`). **Lane:** C (pack §2), beside PL-M11 and PL-M13 when they start.

## Finding: sim-core v1.0.0 has no automation package

The pack's PL-0017 says Plaza "adopts sim-core's automation, founder and family modules (lifted in 0.6)". **No release contains them.** The lift moved from 0.5 to 0.6 (SC-0019 decision 11), from 0.6 to 0.7 (SC-0020), and from 0.7 to "the next minor release, with Plaza's PL-M17/M18 as its second caller" (SC-0021 decision 6). v1.0.0's CHANGELOG lists "the automation, founder and family lift" under *Not in this release (1.x candidates)*. v1.1.0 (2026-12-13) lifted conversations (`simcore.talks`), not automation. No sim-core branch carries the lift. PT's packages (`ptk/sim/automation/`, 2,550 lines; `founder/`; `family/`) and TST's (`tst/sim/automation/`, 3,917 lines) remain game-side.

**What v1.0.0 does offer, and this brief uses:**

| sim-core v1.0.0 | What it gives PL-M17 | Plaza already uses it in |
| --- | --- | --- |
| `simcore.interfaces.AreaRule`, `AreaContext`, `AreaOutcome`, `run_areas` | "An automated area's month": the owner's month quality (skill share plus seeded noise, 0..1) on a stream of the game's own, keyed (area index, entity id), with one rule per area | rivals' holdings (`plaza/sim/rivals_holdings.py`, stream `rival_org`) |
| `simcore.org.authority` (`run_holders`, `right_chance`), `org.seats`, `org.seat_models` | seats, seat scores, fit bands and authority with guardrails | `plaza/sim/seat_rules.py` (second-in-command, head of security) |
| `simcore.org.delegates.work_plans` and `simcore.hiring.hook` | delegated hiring plans worked by a delegate through the player's own actions, reading revealed ranges only | `plaza/sim/delegation.py` (PL-M2) |
| `simcore.people.reveal` (`revealed_range`, `shown_rating`) | the shown values a delegate decides from, and the fit band the screen shows | member views, recruitment |
| `simcore_llm` (adapters, prompt allowlist), the inbox render | the digest's opening paragraph and its template fallback | PL-M8's events and year-end report |

**The rest of TST §40 is not in sim-core** (money limits, commitments, one-offs and proposals, workload, the digest, routine events, Holiday). Question 1 asks where it lives. This brief is written to the **default**: Plaza builds it in a self-contained `plaza/sim/automation/` package on v1.0.0, with port headers naming TST's files, and laid out so that a sim-core session can lift it later with PT and Plaza as two real callers.

## Out of scope

- The leader's life, persona, family, heirs and succession: PL-M18, also unlifted in sim-core.
- Conflict (war intensity, war spending, truces, alliances), territory (tax levels, plaza spending, releasing a plaza, the home plaza), the council (holders, motions, lobbying, votes), cases against the organisation (`RespondCase`), and the leader's own account (`PayLeader`, `PayBack`). These stay the player's. None is an area, and none is ever automated.
- Research, corridors and influence as areas: they arrive with PL-M11, PL-M14 and PL-M16, which can each add an area to the data.
- Pay reviews, promotions and role changes (TST M27a follow-up 5).
- Any retuning of a v1 key. PL-M17 adds only `automation.*` and `holiday.*` keys and its own data file.
- sim-core's optional 1.0 adoptions (`with_source`, `require_param`, `check`): still follow-ups from PL-M9b.

## The areas

The order is fixed. Each area's index keys its draws, as TST decision 1 does.

| # | Area | Seat that owns it | Lead roles (`automation.yaml`) | The right rule each month, from shown values | The stated mistake | Ordinary decisions (under the limit) | One-offs (always proposals) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | production | none: the second-in-command or a lead | producer, cell leader | Keep each site's plan to the last three months' shown sales plus a cover guardrail. Buy its inputs, and import orders to the same shown demand (the importer strategy's rule). Fill site crews from idle members. The cut is held at the player's last setting unless the guardrail "may change cut" is on. | a plan 20% off target, or a month late | `SetSitePlan`, `SetSellCap`, `AssignSiteCrew`, `BuyImport`/`Purchase`; `SetCut` only within one level of the anchor | `OpenSite`, `UpgradeSite`, `CloseSite`; an import order above the limit |
| 1 | logistics | head of logistics | courier | Load routes to the volume the sites ship, in order of the shown seizure-odds band. Never load a route above the guardrail band (default "raised"). Bring cash home. Crew the routes. | the next-riskiest route, or a month late | `SetRouteLoad`, `SetRouteCash`, `AssignRouteCrew`; `OpenRoute` under the limit | `CloseRoute` |
| 2 | laundering | chief accountant | accountant | Keep each front's laundering at or below its shown plausible level, at the guardrail share (default 100%; T-M10-2 shows that plausible is safe). Pay loan instalments as they fall due. | one front a step above plausible, or a month late | `SetLaundering`, `Repay` | `BuyFront`, `SellFront`, `Borrow` |
| 3 | security | head of security | lookout, enforcer | The head of security's existing rule (tighten cells over the exposure limit), unchanged. In addition, reassign a member whose **shown** suspicion band is high to a cell that is cut off. | as the seat rule; for suspects, the second most suspected | `SetCompartment`, `ReassignSuspect` | `CutOut`, `Expel` |
| 4 | recruitment | second-in-command | recruiter, cell leader | The second-in-command's existing rule (leaders for leaderless units), unchanged. Hiring plans backfill leavers and fill site and route crews to their shown need. Plan delegates then work the plans as in PL-M2, unchanged. | a plan for the wrong role, or a month late | `OpenPlan`, `ClosePlan`, `SetUnitLeader` | cutting at least `automation.cut_share` (10%) of a unit in a month; changing pay policy; appointing or vacating a seat |

**Who may own an area** (TST §40.1, in Plaza's terms):
- A seat holder may own its seat's areas.
- The **second-in-command** may own any area (TST's CEO).
- An **area lead** may own an area: an active member at `automation.lead_min_rank` (default `member`, the seats' own minimum) whose role is in the area's lead list.
- **The leader is never an owner.**
- Giving a seat's area to its holder is the same setting as giving the seat its authority (TST decision 3). Authority given the old way creates no area row, so such a game plays as before.
- The chief accountant and head of logistics gain authority for the first time, through their areas. Their `seats.yaml` `authority.does` stays empty and is filled by the area (sub-task 3).

## Sub-tasks (commit after each)

### Part 1: model and data

1. **ADR PL-0017 and the brief's decisions.**
   - Write `docs/adr/PL-0017-delegation.md`. It records the pack's decision, the finding above, question 1's answer, the five areas, the money model, quality on `run_areas`, Holiday, and the rule on hidden values. It is a new file outside the pack's hashed set, as PL-0013 is.
   - Add a row to `docs/adr/README.md`.
   - Stream `automation` is row **42** in `plaza/sim/streams.py` `OWN_ROWS`, keyed (area index, entity id) as `run_areas` keys it, and recorded in PL-0017. `test_rng_call_sites.py` gains the call site.
2. **Data.**
   - `backend/plaza/data/automation.yaml` holds each area's: key, label, seat, lead roles, energy cost, skill weights (sum 1), KPIs (two or three of the shown KPI providers' keys), event categories it answers, guardrails, and the action kinds that are ordinary or one-off.
   - `balance.yaml` gains `automation.*` and `holiday.*`, each with a comment giving its unit and intent: `default_limit_bp` 200, `min_limit_cents` 500000, `monthly_limit_mult` 3, `proposal_months` 3, `cooloff_months` 6, `owner_energy` 100, `cut_share_bp` 1000, `lead_min_rank`, `spread` and `right_from` (question 3), `take_back_ego` and `take_back_morale`; `holiday.max_months` 24, `holiday.default_stop` major, `holiday.stop_cash_months` 3.
   - Pydantic validation through `DataRegistry` checks that weights sum to 1, that every area has a rule, that every listed action kind exists, and that no action is both ordinary and one-off.
   - The content-rules guard runs over the new file. Any term it needs is listed for Reece.
3. **State, save and schema.**
   - A new sub-state `automation` in `plaza/sim/automation/state.py` holds, per area: owner, limit, priority, settings, anchors, and this month's committed sum and energy. It also holds the proposals (with status, expiry and cool-offs) and each owner's record (decisions, proposals and their outcomes, and KPIs while owning, a year at a time).
   - Alembic migration `0018_automation`, which also adds a `holiday` table (outside the sim state, like `ui_settings`) and the inbox's `in_digest` flag. `docs/data-dictionary.md` is updated.
   - **Equivalence check before any re-record** (PL-M7a's precedent). Seeds 1-3 play 120 months with nothing automated, on the branch and on `main` (`3b58fe9`). Every month's sub-state digests (all but `automation`), the ledger balances and the log must be identical.

### Part 2: the engine

4. **Owners and eligibility** (§40.1): seat holders, the second-in-command, leads, and never the leader. Setting or taking back an owner is an immediate action. Taking an area back within 6 months from a high-ego owner costs that owner morale once. **Tests:** eligibility for each owner kind; the leader can never own an area.
5. **Limits, commitments and one-offs** (§40.2).
   - Commitment is measured in dirty cash at home: the decision's cost over the next 12 months plus each fixed obligation it creates. That covers a site's or front's price, an import order's bill, a plan's 12 months of pay at the role's shown market rate, and laundering's 12 months of shown fees and leakage.
   - An owner acts under its per-decision limit and under the monthly cap. At or above the limit, the decision becomes a proposal. One-offs are always proposals.
   - Proposals expire after 3 months and have a 6-month cool-off.
   - Approving a proposal runs the action through the ordinary action path, with the leader as actor (`check_standing` and every other existing check applies).
   - **Property tests (Hypothesis):** over random settings and states, no owner ever commits above its limit or its monthly cap, and no one-off ever runs without approval.
6. **Quality and workload** (§40.3, on sim-core's `run_areas`; question 3).
   - Each area-month runs through `run_areas` on stream `automation`. The owner's skill share is their **true** area score / 20, where a seat holder uses its seat score. One draw per area-month gives the month's quality `q`.
   - The rule takes the right course when `q >= automation.right_from`, and the area's stated mistake otherwise. `spread` and `right_from` are set so that P(right) follows TST's curve, about 0.79 at score 8 and 0.98 at score 15.
   - The existing seat rules keep stream `seat_act`, and plan delegates keep `delegate`, so their results do not move.
   - Workload: each owner has `owner_energy` a month, spent on their areas in the player's priority order. An area left over is logged "no time this month".
   - **Seeded tests:** the same seed gives the same decisions. Over 100 seeded trials, a score-8 owner leaves the area's KPIs worse than a score-15 owner does.
7. **The five area rules** (the table above), each with its right rule, its mistake, and unit tests. Every rule reads only shown values: the same views the screens and the balance planner (`plaza/balance/planner.py`) read. A rule that needs a value no screen shows is a stop for this brief, not a new view.
8. **Routine events** (§40.5). A non-critical event in an automated area's categories, still open at Continue, is answered by that area's owner. The rule picks the best displayed effect and breaks ties toward the cautious option; the mistake picks the second best.
   - Category mapping (default): `operations` goes to production or logistics, by the event's subject; `members` goes to recruitment; non-critical `enforcement` goes to security.
   - `council`, `conflict` and `rivals` events always stay with the player.
   - **Critical events always stay with the player.** Test: a critical event is never resolved by automation.
9. **The phase.**
   - Owners act in the decisions slot after `answers` (TST ADR-0015), so they see the month as the player does.
   - The digest's facts are gathered in the report slot.
   - With no area automated, the phase draws nothing and writes nothing: **no stream is touched** (test).

### Part 3: what the player sees

10. **The monthly digest** (§40.4).
    - One inbox item a month, of kind `digest` ("Your month: March 2009"), at minor severity. It never blocks Continue.
    - Per automated area: the owner; what they did (a count and up to three lines); money committed against the limit; proposals waiting, with links; the area's two or three KPIs against last month and against target; and any "no time" or "over budget" notes.
    - "Worth your attention": up to three lines.
    - The opening paragraph is written by the LLM within PL-M8's budget, from engine facts only, in the second-in-command's voice. Without the LLM, a template writes it. PL-0008's validator applies.
    - Items produced by automated areas are flagged `in_digest`. The inbox's default view hides them, and the digest links to them.
    - **Hidden-value test:** no true skill, area score, `q`, probability, mistake flag or informant risk appears in the digest's facts, its prompt, its API or the record views.
11. **Holiday** (§17.1, in Plaza's terms: "Continue until a date or an interruption").
    - The player picks an end month (at most `holiday.max_months` ahead) and a stop severity. Each month is exactly one Continue (one transaction, its events written after the commit), so a holiday of N months gives the same save as N presses of Continue.
    - Holiday stops after the month in which the first of these happened, and names it as the reason:
      1. the game is over;
      2. a critical event, or an event at or above the stop severity, arrived;
      3. a proposal arrived (setting `stop_for_approvals`, on by default);
      4. dirty cash at home fell below `stop_cash_months` of costs for the first time;
      5. a case against the leader, or against a seat holder, moved a stage;
      6. a war was declared on the organisation;
      7. the December council opens (setting, on by default);
      8. the end month was reached;
      9. the player pressed Stop.
    - Afterwards, one `holiday_summary` item, "While you were away": months played; the start and end of dirty and clean cash, revenue, members and heat band; events answered for the player; proposals; hires and departures; and the stop reason.
    - API: `POST /holiday` starts a holiday; `POST /holiday/step` plays one Continue and returns whether to go on, and why not; `POST /holiday/stop` ends it. The front end loops on `step` and decides nothing itself.
12. **The Automation screen** (§40.8), with its API and CLI.
    - One table: area; owner (a picker of eligible members with their displayed fit band); status (Manage myself, Automated, or **Can't automate yet**, with the reason and the fix, for example "fill the head of logistics seat or promote a courier to member"); money limit; priority; this month's decisions; proposals waiting; energy used.
    - **Automate everything:** each area goes to the best displayed fit (seat holders first, then the second-in-command, then leads), never giving anyone more areas than their energy covers. The result is shown for confirmation, with default limits.
    - Proposals have Approve, Modify and Decline.
    - The Sites and Supply chain, Shipments, Books, Organisation and Recruitment screens show "Run by <name> (<role>) · Take back" in their headers.
    - The H hotkey (already wired to `onHoliday`) opens the Holiday dialog.
    - The API client is regenerated (`pnpm gen:api`).
    - CLI: `plaza automation`, `plaza automate --area A --owner ID --limit N`, `plaza automate --all`, `plaza holiday --save S --until 2009-06`.

### Part 4: balance, guards and merge

13. **Automation off: nothing moves.**
    - After the equivalence check (sub-task 3), golden snapshots and the state cache are re-recorded **once**. The only reason is the new `automation` sub-state, which is empty. The CHANGELOG says so, with the check's evidence.
    - PL-M10's calibration runner (`make calibrate`, seeds 1-40, events off and on) runs on `main` and on the branch, in separate worktrees or as nightly dispatches (TST rule 7).
    - **Every v1 target's reading and verdict must be identical.** `docs/balance-targets.md` gains a section "Moved at PL-M17", one row per target with before and after, as PL-M9b's.
    - Any difference is a defect in PL-M17, to be fixed. It is never retuned.
14. **Automation on: the printed targets** (§40.10 adapted; question 4). Measurement:
    - A new balance player, `delegator` in `plaza/balance/`, plays the cautious strategy to December 2007.
    - It then automates every area, with owners spread over at least four members. From then on it only approves proposals whose shown case is positive, to December 2016.
    - It is read on seeds 1-40. As in TST decision 14, its owners' scores are set by a balance-only tool, never by the game.
    - Targets: T-M17-1 to T-M17-5 (question 4).
    - PL-M17 may tune only `automation.*`, under rule 1 by analogy. It records before and after values.
15. **Practice save, e2e and timing.**
    - New practice save `pt-auto`: stage 2, every seat filled, a lead in each area, nothing automated. Its seed is pinned by `docs/playtest.md`'s procedure.
    - Playwright tests:
      - (a) automate everything, Continue three months, then read the digest;
      - (b) a one-off proposal stops Holiday and is approved;
      - (c) take an area back;
      - (d) "Can't automate yet" names the fix;
      - (e) Holiday runs to its date on a quiet save.
    - `make check-timing` is run alone, with everything automated. Year-30 months must stay under **500 ms**, with before and after recorded.
16. **Close and merge.**
    - CHANGELOG, data dictionary, `docs/tasks/README.md` row, and this brief's Decisions made.
    - `make check` and `make e2e` pass. CI's `check`, `e2e` and `determinism` are green on a branch up to date with `main`.
    - Merge with a merge commit ending `Milestone-Tag: pl-m17-done`, and confirm the tag.
    - The roadmap and spec §11.3 are hashed pack copies and are not edited. Copying the v2 pack into `docs/` is a follow-up for Reece.

## Acceptance criteria

- [ ] All five areas can be automated from the Automation screen, and "Automate everything" works on `pt-auto` (e2e a).
- [ ] No owner commits above its limit or monthly cap, and no one-off runs without approval (Hypothesis properties).
- [ ] Critical events are never resolved by automation; council, conflict and rivals events never are (tests).
- [ ] The digest arrives every month in which at least one area is automated, and never blocks Continue (e2e a).
- [ ] Holiday runs to its date or stops at the first interruption and names it. N months of Holiday give the same save as N Continues (determinism test). A proposal stops Holiday when the setting is on (e2e b).
- [ ] A weak owner shows in results: target T-M17-2 is met, or carried with a recorded decision.
- [ ] Hidden values never reach what a delegate shows: no true score, `q`, probability, mistake flag or informant risk in the API, the digest or a prompt (hidden-value test). Changing any hidden value other than the owner's own true skill leaves a delegate's decisions unchanged (property test).
- [ ] Automation off: the equivalence check passes, and every v1 target's reading and verdict on seeds 1-40 is identical before and after ("Moved at PL-M17").
- [ ] Year-30 months stay under 500 ms with everything automated.
- [ ] ADR PL-0017 is written. Stream 42 is in `OWN_ROWS` and PL-0017. The content-rules guard passes, and any new term is listed for Reece.
- [ ] `make check`, `make e2e`, and CI `check`, `e2e` and `determinism` are green. Merged with `Milestone-Tag: pl-m17-done`.

## Manual check (Reece)

1. Load `pt-auto`, press **Automate everything**, and take a year's Holiday to a date of your choosing.
2. Read three digests, and approve or decline what reaches you.
3. Swap your head of logistics for the weakest courier and take another year: seizures and shipped volume in the Shipments screen should show it.

## Questions for Reece (each with a proposed default)

1. **sim-core v1.0.0 has no automation package** (the finding above). *Default:* build PL-M17 on v1.0.0. It uses what v1.0.0 offers (`run_areas` for owners' quality, `org.authority` and seats, `org.delegates` and the hiring hook, `simcore_llm`). The rest of TST §40 goes in a self-contained `plaza/sim/automation/` with no game nouns in its generic modules (`limits`, `proposals`, `workload`, `digest`), and port headers name TST's files. PL-0017 records this. A sim-core lift of automation, shaped by PT's and Plaza's packages as two real callers, is a follow-up for a sim-core session, and a later Plaza milestone adopts it. *Alternative:* pause PL-M17 until a sim-core session releases the lift as an additive 1.2.0 under SC-0022; PL-M17 then moves the pin to 1.2.0 as its own sub-task 0 (CLAUDE.md §4). This is closer to the pack's wording, but it blocks Plaza on a release sim-core has deferred four times, which also needs a local PT adoption showing PT's results unchanged.
2. **Are mistakes visible?** TST logs each mistake by name. Plaza's PL-M2 seat rules keep the mistake flag in the engine, and views never show it. *Default:* keep Plaza's rule. A weak owner shows in **results**: the area's KPIs against last month and target, its seizures, its heat, and the owner's record of KPIs while they owned the area. There is no "mistake" label, because a label would let the player read the hidden draw and, from it, the owner's true skill. *Alternative:* TST's visible mistakes.
3. **Decision quality on `run_areas`.** *Default:* one draw per area-month through sim-core's `run_areas`, the right rule when `q >= right_from`, with `spread` and `right_from` set so that P(right) is about 0.79 at score 8 and 0.98 at score 15 (TST's `0.55 + 0.03 s` curve, clamped 0.6-0.98). This is sim-core's own area machinery, it is cheaper, and the owner's whole month goes right or wrong together. *Alternative:* TST's draw per decision, on stream `automation` keyed (person, area, n).
4. **Targets with automation on** (new rows, on seeds 1-40, December 2016, the `delegator` player). *Default:* TST §40.10's bands, as shares of 40:
   - **T-M17-1, automate everything works:** median revenue to date between 0.85× and 1.2× the cautious strategy's, and survival at least cautious's less 4 seeds;
   - **T-M17-2, staff matter:** with score-8 owners, median revenue at least 20% below the score-15 run, and seizures or heat-band months worse on at least 24 of 40 paired seeds;
   - **T-M17-3, workload matters:** one owner for all five areas gives at least 10% less than the spread run;
   - **T-M17-4, a calm inbox:** at most 2 proposals a month (median), and at most 10 other items a month besides the digest;
   - **T-M17-5:** the leader's own actions fall by at least 80% after automating.

   *Alternative:* print readings only, and let PL-M20 set the bands.
5. **Holiday's interruptions.** *Default:* the nine reasons in sub-task 11, with the December council and proposals on by default. Both can be switched off as Interruptions settings in `ui_settings.json`, outside the save, as in TST decision 11. *Alternative:* TST's list only: game over, severity, runway, approvals, date, Stop.
6. **Routine events.** *Default:* in scope (TST §40.5), with sub-task 8's category mapping. *Alternative:* leave them out, and let events at Continue keep resolving to their first choice as now.

## Notes for the session

- Never write to sim-core, TST or PT. Their code is read in separate clones and ported with headers (CLAUDE.md §4).
- The content rules bind the digest's prompt, its templates, the area texts and comments. Laundering and security rules are described by effect only (PL-0008 rule 2).
- Long runs (calibration, nightly) are dispatched to the nightly workflow on the branch, and their output is written to files.
- Commit as `Claude <noreply@anthropic.com>` on `claude/cool-brahmagupta-sqy5rc`.

## Decisions made

Reece approved the brief on 2026-12-19 with all six defaults.

1. **Where it lives (question 1).** `plaza/sim/automation/`: `config.py` (data models), `state.py` (the sub-state), `owners.py` (who may own an area, true score, shown fit), `moves.py` (commitments, proposals' stored moves), `rules.py` (the five rules), `run.py` (the phase), `actions.py` (the Automation screen's actions). Each module names its TST pattern file in its header.
2. **The phase runs before `answers`, not after it.** Sub-task 9 said after. But `answers` resolves every still-open event to its first choice, which would leave owners no routine event to answer (sub-task 8). So `delegates` runs after `world_and_policy_shocks` and before `answers`, and `answers` is now registered after `delegates`. When nothing is automated, the order is the same as before (equivalence check). Owners read the same month either way, apart from the effects of the events they answer.
3. **Quality, in two passes.** `run_areas` is called with all five rules every month, so that each area's index is its position in key order (laundering 0, logistics 1, production 2, recruitment 3, security 4). The owners map holds only the areas the owners' energy reaches. Its rules only note each area's quality. The moves are then made in the player's priority order, with the month's running balances. No flag is stored in state.
4. **Mistakes, as the brief's table states them:**
   - production: each site's plan steps the wrong way, and the supplier review is skipped (the "off target" mistake);
   - logistics: a cash run is turned off instead of on;
   - laundering: one front (the first) is set a step above plausible (`over_plausible_bp` 12,500), and no repayment is made that month;
   - security: the least exposed cell is tightened instead of the most exposed; the second most suspected member is moved;
   - recruitment: the weakest member is made leader; a plan hires the wrong role (a lookout);
   - events: the second-best choice.

   The mistake "or a month late" is not used separately: a wrong month is always the stated wrong move.
5. **Seat authority.** Giving a seat's area to its holder enables the seat's authority, with the area's guardrails where the seat has the same keys. Taking the area back disables it. While the seat acts under authority, the area rule leaves the seat's part to the seat rule: the head of security's cells, and the second-in-command's leaders. The chief accountant and head of logistics have no seat authority (`does` is empty), so their areas run wholly through the area rules, and `seats.yaml` is not edited.
6. **Kinds left with the player in PL-M17:**
   - production: `SetSellCap`, `AssignSiteCrew`, `SetCut` (the cut stays at the player's setting);
   - logistics: `AssignRouteCrew`, `OpenRoute`;
   - recruitment: `ClosePlan`.

   Crews are filled through recruitment's plans, whose hires join the short unit directly. `set_route_load` stays an ordinary kind that no rule makes yet. Logistics' guardrail is the route method's shown seizure rating (1-5, default 3), not an odds band: a route above it is proposed for closing.
7. **Commitment and limits.** A move's commitment is its next 12 months' cost in dirty cash, read from shown figures (`moves.commitment`). A move that frees money commits nothing.
   - An ordinary move is made when its commitment is under the limit and the month's total stays within `monthly_limit_mult` x the limit. Past the cap it waits ("over budget").
   - At or above the limit, it becomes a proposal.
   - An area makes at most one new proposal a month. No proposal is made for a move the dispatcher would refuse (it is dry-run first), for a move already waiting, or for one declined or expired within `cooloff_months`.
   - An event answer whose cash effect reaches the limit is left to the player.
8. **Routine events.** Each choice is scored as the sum of `automation.event_weights` x each effect's shown share (cash, morale, confidence, plaza control and loyalty +1; heat and press -1). Ties go to the first choice (the cautious answer). `operations` events go to the production owner; `members` events to recruitment; `enforcement` events to security. `council`, `conflict` and `rivals` events, and every critical event, stay with the player.
9. **Owners' lines.** The dispatcher's log items for an owner's move are kept, flagged `in_digest` (sim-core's `LogItem` field), which is now stored in `turn_log.in_digest`. The move's own text is kept in the area's month for the digest.
10. **Records.** An owner's record counts months, decisions, events answered and proposals with their outcomes, per campaign year. The area's KPIs over the owner's time are read from the month-end snapshots by the API, not stored.
11. **Stream 42** is recorded in PL-0017, not in PL-0009, which is a hashed pack file (as PL-M7c recorded stream 41 in its brief). `test_streams.py` lists it.
12. **The `delegator` player** (`plaza/balance/delegation.py`, sub-task 14):
    - It fills the four seats in January 2008 before it automates (second-in-command, head of security, head of logistics, chief accountant), each with the member whose shown fit for the seat's area is best. Without them, two areas could not be automated ("Can't automate yet").
    - It spreads the areas over 4 owners, and each January it fills any seat left empty and gives any area left without an owner again (an owner arrested, expelled or cut out leaves the area unowned, and the player is told).
    - **What "positive" means** for a proposal: its price is within half the dirty cash on hand, and it does not remove (`cut_out`, `expel`, `vacate_seat`) a seat holder or an area owner. Without the second rule the first version approved its own second-in-command's cut-out and fell into a spiral of empty seats on 9 of 40 seeds.
    - The constants are the player's, not the game's, and are tunable-exempt.
13. **How the five targets are read** (`plaza/balance/targets.py`, runs `delegator`, `delegator/weak`, `delegator/strong`, `delegator/one`, events on, seeds 1-40, 11 years):
    - T-M17-1 compares `delegator` with `cautious/events-on`: the ratio of median revenue to date, and survivors (the brief's "less 4 seeds").
    - T-M17-2's "worse" is per paired seed: more seizures, or more months with the organisation's heat raised or worse (`raised_months`, heat at or above 20 on the 0-100 scale).
    - T-M17-4's "other items" are the events left to the player plus the month's inbox lines outside the digest, from January 2008.
    - T-M17-5 compares the same player before and after: own actions a month in 2006-2007 against 2008-2016. The cautious player is not the baseline, because its action rate falls by itself once it is built up (3.45 to 1.41 a month).
14. **The known misses (Reece, 2026-12-19: "defaults").** T-M17-1 and T-M17-3 miss on the briefed rules and are carried as known misses owned by the next balance milestone (PL-M20), with no guardrail added. Readings (seeds 1-40) and the tuning tried are in `docs/balance-targets.md`'s notes. In short:
    - **T-M17-1 is too good:** delegating earns 1.53x the cautious player's median revenue (band 0.85-1.2), and it runs hotter: the organisation's heat is raised or worse in a median 86.5 months of 132 against cautious's 45.
    - **T-M17-3 is too small:** one owner for every area earns only 3% less than the spread run (band 10%), because the five areas take 125 energy points and an owner has 100 (`owner_energy`): one owner still runs the first four areas in the priority order and loses only recruitment's month.
    - Tuning tried, `automation.*` only (rule 1 by analogy), each against the shipped values (`plan_step_pct` 25, `owner_energy` 100):
      - `plan_step_pct` 10: T-M17-1 1.45x, T-M17-3 19% less (seeds 1-10);
      - `owner_energy` 80: T-M17-1 1.48x, T-M17-3 7% less (seeds 1-10);
      - `owner_energy` 60: T-M17-1 1.50x, T-M17-3 7% more, T-M17-2 28% below and worse on 31/40 (seeds 1-40).
    - None brings T-M17-1 into its band. A prototype production guardrail on heat (plans held while the organisation's heat is raised) gave 1.24x on seeds 1-40, still above the band, while T-M17-2 fell out of its band (15% below) and T-M17-3 moved the wrong way (6% more). It is a rule, not a tuning, so it was reverted and is follow-up 3.
15. **The production KPIs** are lots made, lots sold and supply spend. The first version showed "capacity used", which reads the fronts' laundering capacity, not the sites'.
16. **The practice save `pt-auto`** (`tests/practice.py`): the accountant player to stage 2, then the four seats filled; seed 1 reaches it in August 2007 (21 members, 3 sites, 4 routes, 1 front). Its pin and three fallbacks follow `docs/playtest.md`'s rule.
17. **Timing with everything automated:** the year-29 save of the existing timing test (seed 7 since PL-M13) is copied, the four seats filled and every area automated on the copy, then 12 months are timed, `make check-timing` alone. Nothing automated: year-30 mean 121 ms, max 163 ms. Every area automated: mean 131 ms, max 160 ms (budget 500 ms).
18. **Holiday refuses to start while a critical event waits:** Continue would stop at once for it.
19. **After merging PL-M13** the golden snapshots, the state cache and PL-M13's v1 window are re-recorded for the empty `automation` sub-state alone (CHANGELOG).

## Follow-ups

1. A sim-core lift of automation from PT's and Plaza's packages (question 1), then a Plaza milestone to adopt it. Founder and family stay with PL-M18, which faces the same finding.
2. Copy the v2 design pack into `docs/`, with PL-0017's wording corrected to match the finding, and its roadmap row marked as done.
3. **Heat and delegation** (a design question for Reece and PL-M20): should a production owner hold plans back when the organisation's heat is raised? A prototype moved T-M17-1 from 1.53x to 1.24x, not into its band, at a cost to T-M17-2 (decision 14).
4. **T-M17-3's contrast:** one owner should lose more. Candidates for PL-M20: a smaller `owner_energy`, or a cost per extra area beyond the second.
5. The OpenAPI document has two duplicate operation ids (`getOrganisation`, `getSeats`) from before PL-M17; the generated client tolerates them.

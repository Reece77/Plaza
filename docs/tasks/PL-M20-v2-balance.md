# PL-M20: v2 balance (brief)

Dec 27, 2026 · drafted by the PL-M20 session from Reece's instructions; **approved by Reece on 2026-12-27: the table, the bands, the split and all twelve defaults**

**Goal:** Plaza's second balance pass. Every v2 system, and every v1 row left to this milestone, is tuned over the whole campaign, January 2006 to December 2035, on seeds 1-40, with events off and on, for every reference strategy, on sim-core v1.1.0 with exact draws. The order is Reece's: (1) the 30-year spine and the agency; (2) the economy; (3) conflict and forced entry; (4) people and governance; (5) v2's systems; (6) events. It ends with every row met, met within noise, or re-owned to v3 with a reason, and Plaza v2.0.0.

**ADRs:** PL-0005, PL-0006, PL-0007, PL-0010, PL-0013 to PL-0023, PL-0008 (content rules, in full), SC-0011 and SC-0022 · **Rules:** CLAUDE.md section 11 (Partner Track's section 12, by analogy) · **Precedent:** `PL-M10-v1-balance.md`

## State on 2026-12-27

| Item | State |
| --- | --- |
| `main` | `b6a1dc0` (PL-M15 merged): `check`, `e2e`, `golden`, `determinism` and `windows` green |
| Its scheduled nightly (run 51943216130) | **failed**: `test_the_campaign_averages_under_250_ms` read one year-30 month at 570 ms against 500. The nightly tests after it did not run on this commit. The five calibration shards and the v1 guard passed |
| sim-core | pinned at `v1.1.0`, exact draws on |
| `make calibrate` | 11 years, events off and on, sharded, guarded nightly |
| `make calibrate-30` | 8 players, **events on only**, manual, no guard. No researcher, delegator, exit or sit-down player is in it |

So the calibration Reece asked for does not exist yet. Sub-tasks 1 and 2 build it.

**Where the readings come from.** "Now" below means `b6a1dc0`, seeds 1-40. The v1 rows are its nightly artifact. The 30-year rows, the exit rows and the research comparison were played for this brief (30 years, events on); the research comparison and the informant reading used throwaway scripts that are not committed. "Report" means the figure is an earlier milestone's and was not played again.

## What Phase 0 found

1. **"Still running in 2035" is often an empty campaign.** Aggressive is still running on 16 of 40 seeds in December 2035, but on 11 of those it has no active member, and on 13 it earned nothing that year. Warlord: 21 running, 13 with no active member. Importer: 19 and 9. The bold games in effect end when the first leader is convicted (median 2019 for aggressive). Whether the script fails to rebuild or the rules prevent it is not known yet (question 3).
2. **Nobody is ever deposed.** In all 520 thirty-year games read here, no leader was deposed: these players never seat enough council to be voted out. "Captured or deposed" is in practice "captured".
3. **Survival has two measures.** The first leader still in office (cautious 34, aggressive 3), and the campaign still running, successors included (cautious 38, aggressive 16). Question 2 picks one.
4. **Informants cannot name the organisation.** `plaza/sim/informants.py:193` offers organisation 0, while cases and targets use organisation 1, so that intel is always dropped. The fix is one line, but **on its own it moves two met v1 rows out of band** (played for this brief, seeds 1-40, 11 years): T-S18-4, aggressive lost by 2016 on 33 of 40 against 14 (band 12-28); and T-M10-4, aggressive at 33 and warlord at 35 against 37 and 36 (band 36). Cautious's survival to 2016 falls from 38 to 33 (band 32). Every other v1 row I could read on it kept its verdict. Under Reece's rule this is a stop, so it is question 5.
5. **No player tries for the Caribbean, or for a US market region.** The corridors player aims at Manzanillo, Guayaquil and Callao. It enters only the Pacific (17 of 40). The Andean corridor is entered on 0 of 40.

## Headline targets (approved; `docs/balance-targets.md`, "PL-M20's headline targets")

Read over 2006-2035 with events on, and with events off beside them. They get runner ids (T-M20-1 to T-M20-8) in sub-task 1.

| Id | Target | Proposed band | Now (events on) | Against the band |
| --- | --- | --- | --- | --- |
| **H-1** | A cautious strategy survives to 2035 | the first leader still in office in December 2035 on ≥ 28/40 | 34/40 (campaign running: 38) | inside |
| **H-2** | An aggressive strategy grows faster but falls clearly more often | (a) revenue to date above cautious's at December 2008, 2016 and 2035 on ≥ 32/40 paired seeds; (b) captured or deposed by 2035 on at least 12 more seeds than cautious; (c) and on at most 34/40, so a bold game can be won (question 3) | (a) 40, 38, 38; (b) 37 against 6, 31 more; (c) 37 | (a), (b) inside; **(c) out** |
| **H-3** | The launderer-to-exit strategy exits, but not always | exits on 10-25 of 40; at least 60% of failed reviews break on heat or scrutiny (question 7) | 24 of 40; heat 9, clean years 3, hidden case 2, known case 1: 80% | inside, one seed from the top |
| **H-4** | Each strategy with research beats itself without it | per strategy: median revenue less research spending above 1.00x its plain self, ahead on ≥ 24/40 paired seeds, and first-leader survival no more than 4 seeds lower | cautious 1.05x, 29 seeds; aggressive 1.26x, **23**; launderer 1.15x, 26; warlord 1.24x, **23**; importer 1.20x, 26. Survival +3, -1, -4, 0, -2 | three inside; **aggressive and warlord out by one seed** |
| **H-5** | Every corridor is within reach, and force works | (a) Andean, Pacific and Caribbean each entered, and US Midwest, US East and Europe each opened, by December 2035 on ≥ 24/40 by at least one reference player; (b) by force: a first plaza held abroad by December 2016 on ≥ 20/40, within 60 months (median) of the first attack toward it (question 4) | (a) Pacific 17, Andean 0, Caribbean 0, US Midwest 0, US East 0, Europe 37 (exporter); (b) region entered by 2016 on 16; months and holds not read yet | **out**, Europe apart |
| **H-6** | Sit-downs are worth their heat, and no counterpart nearly always agrees | (a) over the five strategies at one sit-down a quarter, campaigns running in 2035 no more than 4 of 200 below plain play, and median revenue at least equal; (b) each counterpart agrees on 40-90% of sit-downs | (a) 103 of 200 against 124; revenue not read; (b) suppliers 97-100%, producers 97%, council 98%, tolls 76-79%, truces 82-88% (report) | **out**, tolls and truces apart |
| **H-7** | Delegation earns within its band | T-M17-1 (0.85x to 1.2x cautious's revenue, survival within 4) and T-M17-3 (one owner earns ≥ 10% less), both at December 2016 as Reece set them; December 2035 printed beside | 1.49x; 1% less | **out**, both |
| **H-8** | Year 30 stays fast | every month under 500 ms with every corridor, market and both agencies live, run alone, fastest of three | mean 285 ms, slowest month 369 ms (this container) | inside |

The H-6 (a) figures use "campaign running", because that is all PL-M15's report counts; sub-task 1 re-reads them on question 2's measure.

## The inventory

Every item that names PL-M20 in a brief, report, ADR, data file or `docs/balance-targets.md`. Dispositions: **tune here**, **rule fix here**, **retire** (with its reason), **v3**. "Retire" for a reading means it stays printed but gets no band.

### Phase 1: the spine and the agency

| # | Item | Source | Now | Proposed disposition |
| --- | --- | --- | --- | --- |
| 1 | T-M13-2, survival to 2025 and 2035 | targets; PL-M13 report 1 | first leader, 2025 / 2035: cautious 34/34, launderer 28/28, importer 11/7, warlord 10/3, aggressive 9/3 | **tune here** (H-1, H-2) |
| 2 | Empty campaigns after a conviction | Phase 0, finding 1 | aggressive 11 of 16, warlord 13 of 21, importer 9 of 19 | **tune here**, script first (question 3) |
| 3 | T-M13-1, generated calendar | targets; `world_cycles.yaml` | 9.5 entries a game (7-12) | **tune here**: band 7-12 a game on every seed; the sizes move only if H-1 or H-2 needs them |
| 4 | T-M13-4, budget and pressure bands | targets; PL-M13 report 2 | budget "lavish" for every strategy at 2025 and 2035 | **rule fix here**: re-cut the shown bands (`agency_views.BUDGET_BANDS`); a display change, no result moves |
| 5 | Agency responses 2017-2025 | `agencies.yaml:50` | placeholders | **tune here**, only where H-1 or H-2 needs it |
| 6 | Informant intel on the organisation | PL-M16 follow-up; `informants.py:193` | dropped every time | **rule fix here**, with a retune; it breaks two v1 rows on its own (question 5) |
| 7 | Influence and informants in Europe read the home agency | Reece's phase 1; PL-M14 decision 15 | reach, exposure and informants read the FND, never the CNO | **rule fix here** (question 6) |
| 8 | T-M16-1, reach's cost | targets; PL-M16 report | 17.9% of dirty spending; 35 games running against 39 (report; 10 years) | **tune here**: band 5-12%, running no more than 2 of 40 below plain |
| 9 | T-M16-2, seized share with reach | as above | 16.5% against 16.9%, lower on 21 of 40 (report) | **tune here**: lower on ≥ 28/40 |
| 10 | T-M16-3, cases with reach | as above | to action 17.55 against 20.25; convictions 7.60 against 8.75 (report) | **tune here**: convictions lower on ≥ 24/40 (21 now) |
| 11 | T-M16-4, lines turned and exposed | as above | 0.28 turned, 5.17 exposed a game (report) | **tune here**: exposed 1-4 a game |
| 12 | Every `influence.*` placeholder | `balance.yaml:970` | first values | **tune here**, through rows 8-11 |

### Phase 2: the economy

| # | Item | Source | Now | Proposed disposition |
| --- | --- | --- | --- | --- |
| 13 | T-M3c-1, named shipments at stage 2 | targets; PL-M10c decision 14 and follow-up | 0.29 a month (band 1-2) | **tune here**, read on a player that stays solvent (question 8) |
| 14 | T-M3c-2, at stage 3 | as above | 2.44 (band 3-5) | as row 13 |
| 15 | T-M9c-1, solvency | targets; PL-M10c decision 15 | growth failures on 3 seeds (band ≤ 2) for aggressive and warlord | **tune here**; otherwise met within noise |
| 16 | T-M13-3, revenue by product | targets; PL-M13 report 3 | cautious and launderer sell cannabis only; fentanyl/heroin 0.9-1.4 | **tune here**: P-1's "no line is a trap" (T-M10-5) read again over 2017-2035. A strategy that follows demand is **v3** |
| 17 | Cautious's revenue after the debates | PL-M13 report 4 | median year $26,280 in 2025, $16,962 in 2035 (report) | **tune here**, with row 16 |
| 18 | Demand ceilings for methamphetamine and cocaine | dossier v2, 1.6 and 5 | half the logarithmic rise | **tune here**, only if row 16 misses |
| 19 | T-M14-2, Europe | targets; PL-M14 report | share median 39%; $166,905 left there; first leader survives on 7 of 40 | **tune here**: share 20-50%; the cash left is **retired** (small against median revenue of $35.4 million) |
| 20 | T-M14-3, the price walk | targets | medians 99-100%, range 82-117% | **retire**: inside its designed 70-130% on every seed; a unit test already holds the bounds |
| 21 | The Accountant's lawful fronts earn far more than they launder | PL-M19 follow-up | not measured as a row | **tune here**, if H-3 or T-M10-1 (laundering pays) allows |
| 22 | Rivals' cash below zero for years; T-M11-3 | PL-M11 decision and follow-up 1 | at 2035 289 of 620 live rivals know a node, mean 2.2, median 0 | **tune here**: `rival_cash_months` and rivals' income; band 25-60% of live rivals at 2035 (47% now) |

### Phase 3: conflict and forced entry

| # | Item | Source | Now | Proposed disposition |
| --- | --- | --- | --- | --- |
| 23 | T-M14-1, new regions | targets; PL-M14 decision 19, follow-up 3 | Pacific by 2016 on 16, by 2035 on 17; Andean 0; first leader survives on 8 | **tune here** (H-5): `conflict.*`, `corridors.projection` |
| 24 | No player aims at the Caribbean or a US market region | Phase 0, finding 5 | 0 of 40 | **tune here**: goals added to the reference player's script |

### Phase 4: people and governance

| # | Item | Source | Now | Proposed disposition |
| --- | --- | --- | --- | --- |
| 25 | T-M17-1, delegation's revenue | targets; PL-M17 decision 14, follow-up 3 | 1.49x (band 0.85x-1.2x) | **tune here**, by owner settings first (question 9) |
| 26 | T-M17-3, one owner for everything | targets; PL-M17 follow-up 4 | 1% less (band ≥ 10%) | **rule fix here**: a cost for each area past the second (question 9) |
| 27 | T-M18-3, stress bites the reckless | targets; PL-M18 decision 14 | aggressive burns out on 2 of 40 (band ≥ 16), cautious 0 | **rule fix here**: a stress source from the organisation's heat (question 10) |
| 28 | T-M18-4, heirs succeed | targets | 5 of 40 dynasty runs; 13 of 40 end with no successor (report) | **tune here**: band ≥ 4/40, and no successor on ≤ 12/40 |
| 29 | T-M18-5, the cautious owner's temper | targets | 0.72x steady's revenue; raised months 82 against 86 (report) | **tune here**, with row 25: a band of ≥ 10% fewer raised months |
| 30 | T-M18-6, dynasty to 2065 | `test_dynasty_nightly.py` | guard: 7 of seeds 1-10 reach 2065 (report) | **retire** as a PL-M20 item; stays a guard |

### Phase 5: v2's systems

| # | Item | Source | Now | Proposed disposition |
| --- | --- | --- | --- | --- |
| 31 | Research pays over 30 years, tiers II and III, a richer researcher | PL-M11 follow-ups 2 and 7 | H-4's readings; median research spending $48,000 (cautious) and $1,008,000 (aggressive) | **tune here** (H-4); buying security and finance nodes is added to the script |
| 32 | T-M11-2, concealment decays | targets | 38 of 38 (band 30) | **met**; kept, and guarded |
| 33 | T-M12-1, substitution pays | targets; PL-M12 report | 1.21x pooled, median 1.11x of 29 seeds | **tune here**: band median ≥ 1.05x |
| 34 | T-M12-2, the first through gains share | as above | rivals 25.9% to 30.5%; the player 1.1% to 11.6% | **tune here**: band: the first through's share rises in ≥ 80% of rivals' races (95% now) |
| 35 | T-M12-3, rivals through early | as above | median 1-2 rivals, margin 1-5 months | **retire**: descriptive; row 34 carries the target |
| 36 | T-M12-4, lots without substituting | as above | 1 to 8 games a control | **retire**: too few games to judge at 40 seeds |
| 37 | Era sizes | ADR PL-0022 | first values | **tune here**, through rows 33-34 |
| 38 | T-M15-1, how sit-downs end | targets; PL-M15 report 3 | see H-6 (b) (report) | **tune here** (H-6) |
| 39 | T-M15-2, wars and truces | targets | months at war 0.5-1.8 against 2.7-7.8 (report) | **retire**: sit-downs shorten wars under every strategy, as intended |
| 40 | T-M15-3, prices and tolls | targets; report 5 | tolls 6-13% lower at one a quarter (report) | **retire**: descriptive; H-6 (a) carries the value |
| 41 | T-M15-4, lobbying | targets; report 4 | 54% passed at sit-downs, 64% by word (report) | **tune here**: sit-downs no worse than by word |
| 42 | T-M15-5, survival and heat | targets; report 1-2 | see H-6 (a) (report) | **tune here** (H-6) |
| 43 | A player that pushes for the higher steps | PL-M15 follow-up | none | **tune here**: added in sub-task 2, so H-6 reads both ends |
| 44 | T-M19-1 and T-M19-2, exits and failed reviews | targets; PL-M19 report | launderer-to-exit 24 (median 2026), cautious/exit 28 (2027); launderer/exit 21, the others 0 (report) | **tune here** (H-3). An exit for the bold strategies is **v3**: it needs a new kind of player |
| 45 | T-M19-3, clean wealth retained | targets | $11.2 million (launderer-to-exit) | **retire** as a target; it feeds row 46 |
| 46 | T-M19-4 and the score's caps | targets; ADR PL-0018; `balance.yaml:1208` | medians 470-488 with an exit, 328-402 without; wealth sits at its cap of 250 | **tune here**: the median exit scores below every cap |

### Phase 6 and the guards

| # | Item | Source | Now | Proposed disposition |
| --- | --- | --- | --- | --- |
| 47 | T-M13-5, events a year, 2017-2035 | targets; PL-M13 report 5 | cautious 6.4, launderer 6.2, aggressive 9.2, warlord 9.3, importer 9.8; 0.02-0.19 critical | **tune here**: T-M10-9's bands (4-9 and 7-14 a year) over 30 years; every strategy is inside today |
| 48 | T-G-1, the campaign's turn time | the failed nightly | one month at 570 ms; three earlier runs 347, 461 and 440 | **rule fix here** (test only): time each month as `check-timing` does (question 11) |

Every other v1-window row is **met** on `b6a1dc0` and keeps its verdict and band. The ones with no room, which the rule fixes are likeliest to move: T-M7b-1 (24, band 24), T-M10-5 (24, 24), T-M7c-1 (38, 38), T-M10-4 (warlord 36, 36), T-M11-1 (1.05x, 1.05x), T-M7d-1 (35, 34), T-M10-2 (37, 36), T-M5b-2 (26, 24).

Named by earlier briefs for other owners, so left where they are: holder confidence, T-M10-6's empty council and counting named shipments by rank (PL-M10b); rivals buying reach, influence and corridors as delegation areas, and rivals' violence after 2010 (v3); a sim-core lift of automation (a sim-core session).

## Rules this milestone works under

- Seeds 1-40, bands as shares of 40. Bands are Reece's; none is widened or measured differently without Reece.
- PL-M20 may change any value in `balance.yaml` and any value tagged **A** elsewhere. **S** and **D** values never change.
- A strategy that lacks what a sensible player would do is fixed in its script, never in the game.
- A rule fix goes in only with a test, and alone in its commit, followed by a full v1-window reading. **If it moves a met row out of its band, the work stops and comes to Reece.**
- A key that acts before 2017 can move v1 rows; one gated on 2017 or later cannot. Later keys are tried first.
- Each change is listed with its value before and after, its reading, and a CHANGELOG line.
- Playtest verdicts are not an input (PL-M10b).

## The split (question 1)

The work comes to **30 sub-tasks**, past the limit of about 18, so it is proposed in two parts.

### PL-M20a: the spine, the economy and conflict (14 sub-tasks, tag `pl-m20a-done`)

1. **The 30-year runner.** H-1 to H-8 as runner rows with ids; events off and on; both survival measures; months from first attack to first hold; the exit and sit-down runners' players in the one job list; nightly shards and a 30-year guard; `docs/ci.md`.
2. **The reference players.** Research on each of the five strategies; the richer researcher; Caribbean and US market goals; a sit-down player that pushes; the delegators at 30 years; a leader's successor who rebuilds.
3. **Rule fix:** informants name the organisation (row 6), with its retune, if question 5 approves it.
4. **Rule fix:** influence and informants read the agency whose ground they stand on (row 7).
5. **Baseline.** The full reading, events off and on, as `docs/reports/PL-M20-baseline.md`. Every row above gets its real "now".
6. **Phase 1, the spine:** rows 1-3 and 5.
7. **Phase 1, the agency's shown bands and influence:** rows 4 and 8-12.
8. **Close phase 1:** full reading and report.
9. **Phase 2, shipments and solvency:** rows 13-15.
10. **Phase 2, products, markets, fronts and rivals' income:** rows 16-19, 21 and 22.
11. **Close phase 2.**
12. **Phase 3, conflict and forced entry:** rows 23-24.
13. **Close phase 3.**
14. **Verify and merge PL-M20a:** golden snapshots, state caches and practice saves re-recorded once; nightly dispatched on the branch.

### PL-M20b: people, v2's systems, events and the release (16 sub-tasks, tag `pl-m20-done`)

15. **Phase 4, delegation:** rows 25, 26 and 29.
16. **Phase 4, the leader:** row 27.
17. **Phase 4, council and succession:** row 28.
18. **Close phase 4.**
19. **Phase 5, research:** rows 31-32.
20. **Phase 5, precursor eras:** rows 33, 34 and 37.
21. **Phase 5, sit-downs:** rows 38 and 41-43.
22. **Phase 5, the exit and the score:** rows 44 and 46.
23. **Close phase 5.**
24. **Phase 6, events:** row 47.
25. **Close phase 6.**
26. **Turn time:** H-8, T-M11-4 and T-G-1 (row 48).
27. **Snapshots and saves:** golden files, state caches and practice saves, once.
28. **The final reading:** `docs/reports/PL-M20-calibration.md`; "Now" and "Status" filled in; the guard set to every met row.
29. **Release documents:** CHANGELOG [2.0.0], versions, README, `docs/playtest.md`; the roadmap marked done (it is a hash-checked copy, so the Claude doc changes first).
30. **Merge** with `Milestone-Tag: pl-m20-done`, and tag v2.0.0.

## Acceptance criteria

- [ ] H-1 to H-8 and every inventory row end met, met within noise, or re-owned to v3 with a reason.
- [ ] Every v1-window row keeps its verdict, or is re-owned with a reason.
- [ ] Each phase closes with a committed 40-seed reading and a CHANGELOG line.
- [ ] Each rule fix has a test that fails without it.
- [ ] Golden snapshots and state caches are re-recorded once (once a part, if split).
- [ ] The nightly plays the 30-year rows and guards them, inside the job limits.
- [ ] No migration, new stream row, screen or API route.
- [ ] `make check` and `make e2e` pass; CI's `check`, `e2e` and `determinism` are green; the content-rules guard passes unweakened.

## Questions for Reece (each with a proposed default)

1. **The split.** *Default:* two parts, merged as `pl-m20a-done` and `pl-m20-done`, with snapshots re-recorded once in each; v2.0.0 comes only with the second. *Alternative:* one branch and one merge of 30 sub-tasks, with snapshots re-recorded once.
2. **What "survives" means.** *Default:* the first leader still in office, as spec section 18's v1 row counts it. *Alternative:* the campaign still running, which counts empty organisations as survivors.
3. **Can a bold game reach 2035?** *Default:* yes, sometimes: H-2 (c) caps aggressive's losses at 34 of 40, reached with keys gated on 2017 or later so the v1 rows hold. Successors' scripts are fixed first. If organisations still empty out, I bring you the cause before changing a rule. *Alternative:* drop (c) and accept that bold play ends before 2035 almost always.
4. **What "every corridor" and "a sensible time" mean.** *Default:* as H-5: the three new corridors are entered, the three markets are opened, and force takes at most 60 months at the median. *Alternative:* a plaza held in all six regions, which is much harder and would need easier wars.
5. **The informant fix.** *Default:* fix it in sub-task 3. The fix goes in together with a lower `agency.informants.intel_bp` (300 now), the monthly intel an informant gives, tuned until every v1 row is back in its band. If no value does that, I stop and report. *Alternative:* leave the rule as it is, record that informants never name the organisation, and re-own the fix to v3.
6. **Europe's agency.** *Default:* reach and informants on European ground read the CNO. This reverses part of PL-M14 decision 15, and changes only games that trade in Europe. *Alternative:* keep the FND everywhere and tune around it.
7. **"Scrutiny" in the exit.** The game has no failure called scrutiny. *Default:* it covers the clean-years condition (audits and asset traces) and open or hidden cases, beside heat. That leaves wealth as the only other way to fail, so the band can only miss if most failures are for money. *Alternative:* heat and clean years only (12 of 15 today, also 80%).
8. **T-M3c.** *Default:* read both rows on the rebuilt, solvent player with the bands unchanged, and tune the named thresholds to it. This changes how the target is measured. *Alternative:* retire both, and leave named shipments to PL-M10b's count by rank.
9. **Delegation.** *Default:* a cost for each area past an owner's second, for T-M17-3, and tuned owner energy for T-M17-1. PL-M17's prototype, in which owners hold production back when heat is raised, reached 1.24x but broke T-M17-2, so it stays out. *Alternative:* widen T-M17-1's top to 1.5x, on the ground that delegating well should beat cautious play.
10. **Stress.** *Default:* the organisation's heat adds to the leader's monthly stress, and the shared recovery key stays as it is. *Alternative:* re-own T-M18-3 to v3.
11. **T-G-1.** *Default:* each month is the fastest of three runs, as `check-timing` already does, with the 500 ms and 250 ms limits unchanged. This changes how the row is measured. *Alternative:* keep one run a month, and accept that a slow runner can fail the nightly.
12. **The nightly's cost.** Events off and on for some 24 players is about 1,900 thirty-year games, or 10 to 15 core-hours a night by this session's timings. *Default:* the full set runs at each phase's close and weekly; the nightly guards the headline players with events on. *Alternative:* the full set every night, in about 12 more shards.

## Decisions made

1. **Approval (Reece, 2026-12-27).** The inventory's dispositions, the bands H-1 to H-8, the split into PL-M20a and PL-M20b, and the defaults of questions 1-12.
2. **The 30-year job list (sub-task 1).** `headline` is the players the headline rows read, with events on (each night); `full` adds events off and the players shown beside them ( Sundays, on demand and at each phase's close). T-M20-7 reads the delegators' 30-year games at December 2016, which are the 11-year games.
3. **The strategies' long game (sub-task 2, script only).** From January 2017 the five strategies put a successor and hires first while they have fewer than 20 members, open sites at a plaza they hold rather than at the first home, reopen lost start sites, number each new crew's name (a second "Route" crew was refused), and do not count interest added to a missed loan as a cash cost. Before 2017 nothing changes: 24 games of 11 years are identical in every reading to `b6d0678`'s.
4. **Whose ground it is (sub-task 4, question 6; replaces part of PL-M14 decision 15).** On Europe's plazas a line of reach turns by the CNO's programmes, its exposure presses the CNO, and it resets with the CNO's political cycle and dated shocks; the FND's generated surges do not reach it. A member posted in Europe is approached at the CNO's level. Courts reach is scaled down by the extradition eras of the agency whose target it is, and the CNO has none. The Influence screen's Explain shows the same agency. A game with no European office reads the FND everywhere, as before.
5. **Two rule fixes for empty campaigns (Reece, 2026-12-27; question 3).** Late campaigns emptied out for reasons in the game, not only in the scripts. (a) Whoever leads now never deserts: only the founder was barred, and a successor who left had no succession after it. (b) A defaulted loan stays owed but gains no more interest: it compounded for ever and took the shown monthly costs into the billions. Probed on seeds 1-10 over 30 years, months without a leader fell from 372, 417 and 225 (aggressive, importer, launderer) to 8, 6 and 2, and the highest month's cost shown from $85 billion to $1.2 million. Some campaigns that drifted on without a leader now end.
6. **The no-reach record** plays the strategies without the long-game script: it tests the engine. The fixture is not re-recorded for the script.
7. **The headline run with the scripts alone** (`091b657`, before sub-task 4 and item 5; 920 games): T-M20-1 met at 30 of 40; T-M20-2 lost 38 against 10; T-M20-3 28 exits; T-M20-4 short only on cautious (ahead on 22); T-M20-5 US Midwest, US East and Europe 37 each, Pacific 16, Caribbean 8, Andean 0; T-M20-6 in office 40 against 68 of 200; T-M20-7 1.49x and 1% less. The baseline (sub-task 5) replaces it.
8. **Reece's amendments (2026-12-27).** Question 2: "survives" is an active organisation in December 2035, with at least one active member and revenue earned that year, successors included; the first leader in office is reported beside it for every strategy (T-M13-2, T-M20-1, 2, 4, 6 and 7). H-1 keeps 28 of 40 unless the reading shows it is the wrong scale. Sub-task 2 gains plaza holders: the reference players appoint them as a sensible player would, and T-M13-2 reports how often each strategy is deposed.
9. **When a sensible player appoints a holder.** Only where the Council screen shows a held plaza losing control for want of one (a leader holds two directly without loss), because a holder keeps most of the plaza's tax. The holder is the free member of rank whose shown loyalty is best; with none free, the longest-serving member is promoted. `cautious` and `launderer` hold only their home, so they never have a council.
10. **A fourth campaign player**, `us_corridors`, fights by the land border to Kansas City, Chicago, Baltimore and New York, beside `corridors` (Pacific, Andean), `caribbean` (Caribbean, Andean) and `us_exporter` (trade only). The nightly's headline set is now 24 players, 960 games.
11. **H-1, H-2 and H-6 re-read on the new measure** (the headline games of item 7, replayed from the record, so without plaza holders or the rule fixes). T-M20-1: 37 of 40 active, first leader in office on 30; 28 of 40 is the right scale and stays. T-M20-2: (a) 40, 38 and 38; (b) fallen 36 against 3; (c) 36, two over the cap. T-M20-6 (a): 66 active with sit-downs against 86 without, of 200, so still out. T-M20-4 stays short only on `cautious`.
12. **Delegated organisations stop trading.** The new measure shows what the first leader's survival hid. In the same games the delegator's median membership goes 19, 9 and 6 at December 2008, 2013 and 2016, against `cautious`'s 23, 21.5 and 22, and by 2016 it earns nothing on 28 of 38 seeds; T-M20-7 reads 27 fewer active organisations at 2016. The one-owner delegator does the same (21 of 38). Owned by sub-task 15 (delegation), which finds the cause first.
13. **The two rule fixes move no met v1 row** (item 5; the full v1 set, seeds 1-40, nightly run 52177842659 at `57f7f67`). Its two new misses, T-S18-4 and T-M10-4, are the plaza holders of item 14: the same 11-year games with both fixes and no holders read 14 against 2, and 37, 36 and 37 (aggressive, warlord, importer), as before.
14. **A player who appoints holders must also keep them.** Players that appointed and did no more were deposed by December 2016 on 23 of 40 seeds (aggressive), 17 (warlord) and 3 (importer), and T-S18-4 read 30 of 40 against a band of 12-28. Left alone a holder's confidence settles near 33, three points above the deposition line: a plaza short of full control earns about half the share the holder expects (-5 to -12), and high or severe heat takes 4 to 7. The players now answer what the Council screen shows. Below a confidence of 45 they propose a tribute rule one step lower in the agenda and have a word with each holder; after three of the six months below the line they take the least confident holder's plaza back and appoint another. This changes the player, not the game (seeds 1-40, 11 years, events on):

    | Player | Deposed (aggressive, warlord, importer) | T-S18-4 aggressive | T-M10-4 (same three) |
    |---|---|---|---|
    | no holders | 0, 0, 0 | 14 | 37, 36, 37 |
    | appoints only | 23, 17, 3 | 30, out | 36, 36, 35, out |
    | and lowers tribute, lobbies | 7, 9, 2 | 17 | 37, 36, 35, out |
    | and takes the plaza back (kept) | 0, 0, 0 | 12 | 37, 36, 37 |
15. **For Reece: taking a plaza back ends any threat of deposition.** The month before a challenger would rise, the leader can remove the least confident holder at no cost but that plaza's missing-holder penalty until another is appointed. A player who does so is never deposed, so the reference players do not exercise deposition. A rule change (a cost to removing a holder, felt by the rest of the council) is a design question for sub-task 17; nothing is changed here.
16. **Confirmed on the full v1 set** (seeds 1-40, nightly run 52181576653 at `e4020e6`): with both rule fixes and tended plaza holders every v1-window row keeps its verdict. T-S18-4 reads 12 against 2, on the bottom edge of its band. The run's one failure is the no-reach record of item 17.
17. **Five of the 15 long no-reach games differ from the record** (aggressive 1, 2 and 3, warlord 2, importer 2; nightly only). The two rule fixes are the whole cause: with both reverted all five match exactly, and with either kept some differ. The record is redone at PL-M20a's close, with the golden snapshots, so the nightly fails on these five until then.
18. **The headline rows after items 5, 8, 9, 10 and 14** (same run, 30 years, events on). T-M20-1 met: 37 of 40, first leader in office on 31. T-M20-2 met: ahead on 40, 38 and 38, fallen 34 against 3, on the cap of 34. T-M20-3 out: 30 exits (band 10-25). T-M20-4 short only on `cautious`, ahead on 22 of 24. T-M20-5 out: Andean 0, Pacific 16, Caribbean 8, each US region and Europe 37; a first plaza abroad by force by 2016 on 3, 0 and 0 of 40. T-M20-6 out: 67 active against 83 of 200. T-M20-7 out (item 12). Active at December 2035: cautious 37, launderer 25, importer 10, aggressive 6, warlord 5; no strategy is deposed (item 15).
19. **Sub-task 3 stopped: no `intel_bp` keeps every met v1 row in band** (question 5; seeds 1-40, 11 years, events on, on top of items 5 and 14). The fix is written and tested but not on the branch.

    | `intel_bp` | Aggressive lost by 2016 (T-S18-4, band 12-28) | T-M10-4, lowest player (band 36) | T-M9c-1, most growth failures (band 2, bounded at 3) | Out of band |
    |---|---|---|---|---|
    | no fix (300) | 12 | 36 | 3 | none |
    | 300 | 32 | 35 | 3 | T-S18-4, T-M10-4 |
    | 150 | 30 | 36 | 4 | T-S18-4, T-M9c-1 |
    | 75 | 28 | 35 | 3 | T-M10-4, T-M10-8 |
    | 40 | 26 | 35 | 4 | T-M10-4, T-M9c-1 |
    | 20 | 23 | 35 | 4 | T-M10-4, T-M9c-1 |
    | 10 | 21 | 34 | 4 | T-M10-4, T-M9c-1 |

    Lowering the key mostly delays the effect: intel fades 4% a month and an aggressive organisation has about 13 turned members by January 2014, so the organisation's intel reaches its 3,000 cap by 2010 at 300 and by 2014 at 20. On fresh seeds 41-80, 20 against no fix: T-S18-4 20 against 17; T-M9c-1 three growth failures both ways, so its extra seed is luck; T-M10-4 warlord 34 against 37, losing on fentanyl, so that one is a small real effect. Over all 80 seeds the warlord makes a margin on every line in 69 against 73.
20. **The informant fix goes in at `intel_bp` 20** (Reece, 2026-12-28; 300 before). T-M10-4 (35 of 40) and T-M9c-1 (four seeds) are known misses bounded at those readings, and sub-tasks 9 and 10 bring both back into band before phase 2 closes; if they cannot, I stop and report. The key acts on every target an informant can name, not only the organisation.
21. **Snapshots until PL-M20a closes.** The fix changes seeded games, so golden snapshots, the state cache and the no-reach record differ from `e4020e6` on, where all matched. They are redone once, at the close, so `check` is red on the branch until then; each push's failures are read against this list, and any other failure is a fault: `test_golden_seed[3]`, `test_state_cache`, `test_no_reach_no_change[cautious/1]` and `[empty/3]`, and the long no-reach games of item 17 with any more this fix moves (nightly only).
22. **The turn-time loads change seed** (7 to 34; every region live, 1 to 11), as PL-M10 and PL-M13 did, with the budgets unchanged. The load's player has no successor, so its campaign ends when the leader is convicted, which item 20 makes likelier; on the old seeds three `check-timing` tests and the nightly's campaign test stopped on turns 147 to 248. Of seeds 1-60 only 34 and 11 play all 360 months. If later tuning ends these too, the load needs a successor, which changes what it measures: a question for Reece.
23. **The late collapse was mostly the players' (sub-task 6, script only; question 3).** Every lost campaign of the five strategies ends as `no_successor`, many with 60 to 90 members and over $1 million in hand. After a first succession the players counted the new leader, who is of rank, as the successor in place, and never promoted anyone again. They now look past whoever leads. On seeds 1-6 of `aggressive` and `importer`, campaigns that reach December 2035 go from 0 to 7 of 12. The first full 30-year set (nightly run 52403484112 at `cff4474`, 2,480 games) was played before this, so the baseline report uses the set played after it. That run's v1 set stands for item 20: every row keeps its verdict but T-M10-4 (35) and T-M9c-1 (4), both at their bounds with events off included.
24. **The baseline** is `docs/reports/PL-M20-baseline.md` (run 52409125660 at `42c49a3`). H-1 and H-2 are met: cautious 32 of 40, aggressive fallen on 24 against 8. So rows 1, 2, 3 and 5 need no key: the scripts and two rule fixes settle them, and the agency's 2017-2025 responses keep their values. T-M13-1 is now judged in the runner on its band, 7-12 entries on every seed.
25. **The no-reach record: every difference is explained.** All 14 of the nightly's long games now differ. With the rule fixes undone eight match; the other six match once item 23's script is also undone.
26. **The shown budget** (row 4; display only). The budget runs from about 11,000 in 2006 to between 43,000 and 120,000 in 2035, and the top label began at 13,000. The cuts are now 14,000, 20,000 and 60,000: "lean" in 2006, "steady" by 2010, "growing" by 2025, and in 2035 "growing" against cautious and launderer but "lavish" against the bold strategies (seeds 1-8).
27. **The reach player gets a budget** (rows 8-11, script). It put a twelfth of its cash into reach whatever reach cost: at a quarter, half and twice the price T-M16-1 read 18.3%, 19.3% and 17.7%, so no key could move the row. It now keeps its bill under 8% of last month's costs, as a sensible player would. This decides most of T-M16-1's cost half, so the row's real test is the other half and rows 9 to 11: whether reach is worth having at that budget.
28. **Reach at that budget** (seeds 1-40, 10 years; before, then after):

    | Key (`influence.*`) | Before | After |
    |---|---|---|
    | `cost_cents` police, customs, courts, politics | $3,000, $6,000, $8,000, $8,000 | $1,000, $2,000, $2,500, $2,500 |
    | `relief.seizure` a level, cap | 800, 4,000 | 1,500, 6,000 |
    | `relief.case_late` a level, cap | 300, 1,500 | 1,500, 6,000 |
    | `exposure.scale_bp`, `max_bp` | 1,000, 1,500 | 150, 300 |

    | Row (band) | Before | With the budget only | After | After, seeds 41-80 |
    |---|---|---|---|---|
    | T-M16-1 cost (5-12%) | 19.0% | 10.7% | 11.0% | 11.5% |
    | T-M16-1 active (at most 2 below) | 38 against 39 | 36 against 39 | 38 against 39 | 38 against 39 |
    | T-M16-2 seized share lower (28) | 28 | 22 | 29 | 30 |
    | T-M16-3 convictions lower (24) | 25 | 20 | 25 | 28 |
    | T-M16-4 exposed a game (1-4) | 5.78 | 7.17 | 3.05 | 3.88 |

    Two old values did little: a bold organisation has about a dozen turned members, so a line sat at the 15% monthly exposure ceiling, and a level-3 courts line took 4.5 points off a trial in the extradition era. That era still halves courts relief (PL-M16 question 6). The keys not listed keep their values. A game that buys no reach is unchanged.
29. **Phase 1 is closed** (`docs/reports/PL-M20-phase-1.md`; run 52433458042 at `6cb05ae`): every row is met or settled, and no other row moved.
30. **Shipments are named from $5,000 at stage 2 and $7,000 at stage 3** (cash $10,000 and $14,000; before, $10,000 and $2,000, cash $20,000 and $5,000). The old stage 3 value was fitted to a player whose production had collapsed. Seeds 1-40; thresholds are stage 2 / stage 3 cargo, cash twice that; the first column is the values before:

    | Row (band) | $10,000 / $2,000 | $10,000 / $10,000 | $5,000 / $5,000 | $7,000 / $7,000 | **$5,000 / $7,000** |
    |---|---|---|---|---|---|
    | T-M3c-1, solvent player (1-2) | 0.68 | - | 1.10 | 1.03 | **1.10** |
    | Stage 3, aggressive and warlord | 6.6, 6.8 | 4.4, 4.5 | 5.1, 5.1 | 4.4, 4.6 | **4.7, 4.8** |
    | T-M10-4, lowest player (36) | 35 | 34 | 36 | 35 | **36** |
    | T-M7c-3 (70%) | 27 of 38 | - | 25 | 26 | **25** |

31. **The bold players hire from April 2006, not February** (script). In February the books show only a part-month's costs ($12,000 to $17,000, against $30,000 to $50,000 once supply, cash runs and an instalment run together), so with two months in hand seeds 17 and 23 hired themselves insolvent. T-M9c-1 is met: one growth failure a strategy at most (four before). On fresh seeds 41-80 T-M9c-1 is met too and T-M10-4 reads 38 or more.
32. **T-M7c-3 is out by two seeds** (25 of 38 scored; 27 needed), moved by item 30. It is mostly luck: on fresh seeds 41-80 it reads 25 of 40 on the old thresholds and 27 on the new, so its true rate is near 65%. Sub-task 10 tunes the fentanyl and heroin lines (rows 16 to 18) and must bring it back before phase 2 closes; if it cannot, I stop and report.
33. **T-S18-4 on fresh seeds.** It reads 22 of 40 on seeds 1-40, in its band of 12-28, and 29 on seeds 41-80, one above (20 before items 30 and 31). Bands are judged on 1-40. Phase 3 watches it.
34. **T-M3c-2 is read on the aggressive and warlord strategies** (Reece, 2026-12-30, left to me). The rebuilt solvent logistics player of question 8 never reaches stage 3 in 20 years on any of 40 seeds; these two do (4.70 and 4.83 a month), and each must be in the unchanged band of 3-5. T-M3c-1 stays on the solvent logistics player.
35. **The turn-time load keeps a successor** (Reece, 2026-12-30, left to me): `tests/load.py`, `succession`, off for every other user of the load. Seeds 1-10 then all play 360 months, and nine of ten with every region entered; before, one seed of 60 did. Both loads move to seed 9, the largest organisation in year 30. The budgets do not change.
36. **Year 30 is fast on the new load:** all six turn-time readings pass, alone (slowest month 235 ms, every region live; limit 500).
37. **Row 16: from 2017 cannabis is a trap.** Subtracting each seed's 11-year game from its 30-year one (run 52433458042) gives each line's margin over 2017-2035. Cannabis loses $40 to $70 a lot at the median, on 182 of 183 games that sell it; heroin, fentanyl, cocaine and methamphetamine earn on nearly all. When demand falls to 5-10% of its peak, rivals' lots fill it and `saturation_bp` 6000 takes the price below haulage. It is also part of row 17: cannabis is the only line cautious and launderer sell.
38. **Row 22 is met and keeps its values:** 43-46% of live rivals know a node at December 2035 (band 25-60%).
39. **Rejected for T-M7c-3 and row 16**, seeds 1-40 (the first two with cannabis `saturation_bp` 3000):

    | Setting | T-M7c-3 (27 of 38) | Why not |
    |---|---|---|
    | fentanyl `base_lots` 200, `saturation_bp` 9000 | 31 | fentanyl loses money: T-M10-4 17, 19 and 26 of 40 |
    | heroin `base_lots` 400, `saturation_bp` 9000 | 30 | heroin loses money: T-M10-4 0 of 40 |
    | cannabis `saturation_bp` 3000 alone | 25 | 2017-2035 earns again, but T-M9c-1 reads four growth failures (one before) |
40. **T-M7c-3: fentanyl's market is 250 lots (300) and its families' supply costs 6000 (8000)**, the later families included, as each replaces it. The bold players on seeds 1-40: T-M7c-3 27 of 38, T-M10-4 37, 38 and 37 of 40, growth failures 2, 1 and 0. All met.
41. **Row 16: cannabis's saturation falls to 3000 from January 2017** (6000 before then), in a new optional field, `later_saturation`, with a test. Changing it for the whole campaign (item 39) moved v1 rows; this leaves 2006-2016 as it was by construction. The reason: far fewer sellers stay in a market that has lost most of its demand.
    A lower value earns more a lot, but at 2000 fewer organisations reach 2035 (cautious 13 of 20 seeds against 17, launderer 11 against 14), which would press on H-1. At 3000 the line earns on 32 of 36 games over 2017-2035.
42. **The v1 window moves from 2013, for item 40 only.** `v1_window.json` differs in 2013-2016 on seeds 1-3; with the cannabis change alone all 33 records match. It is re-recorded with the other snapshots at PL-M20a's close.
43. **Row 21 keeps its values.** On the launderer-to-exit strategy (seeds 1-8) the fronts' lawful profit is about 2% of what they launder in 2008, 8% in 2015, 17% in 2020 and half in 2025, never more. It is lawful revenue, not profit, that passes the laundered sum in long games.
44. **A bug in the practice-save tool, found by the `windows` check:** a seed that misses was deleted while December's background backup still read it. It now waits, with a test. It showed because `exit-ready`'s pinned seed no longer reaches its position; practice seeds are pinned again at the close (sub-task 14).
45. **Phase 2 is closed** (`docs/reports/PL-M20-phase-2.md`; run 52665882652 at `4f6e73d`). T-M9c-1 and T-M10-4 are met, so their bounds of 2026-12-28 are removed. Over 2017-2035 cannabis earns at the median for every strategy but still loses on some seeds; no band was approved for those years.
46. **T-M11-1 is re-owned to sub-task 19**, a known miss bounded at 1.03x (band 1.05x): seeds 1-40 read 1.03x and seeds 41-80 1.07x. Research barely pays for a cautious player, which H-4 already tunes there.
47. **H-2 has no seed to spare after phase 2:** aggressive falls on 18 of 40 against cautious's 6 (12 more needed). Phase 3 watches it, with T-S18-4 (item 33).
48. **Row 23, first the script** (`CorridorsPlayer`, so all three campaigners). It fought with ten members and a sixth of its cash, where $2,000 of war spending buys the strength of about two members at $5,000 each a month; it left claims unstaffed, held a rich cash pile through slow wars and took every truce. It now claims and secures with ten, fights with four, buys twice the rival's strength as the War screen shows it, goes all-out while its cash carries six months of that, and refuses truces until its cash runs down. Tried and dropped: waiting to rebuild to 16, 20 or 24 members before a war (Andean 11, 4 and 4 of 20 seeds, against 12), 3 or 4 times the rival's strength (no better).
49. **Two rule fixes in the agency's stand-down, each with a test** (`tests/unit/test_conflict.py`). (a) A route or a site at trial no longer ends the organisation's wars; a case against the organisation, a member or a rival still does (new key `conflict.agency.stand_down_kinds`). One of the player's cases was at trial in 14-33% of months. (b) Attention "targeted" on both sides ends a war only when **both** fight all-out. Before, either side's choice was enough, so a losing rival ended the war by escalating, every third month, and kept its plaza.
50. **Row 24: `conflict.k_bp` 600 → 1000.** A won war took control about as fast as the rival recovered it. Seeds 1-40, `corridors`:

    | `k_bp` | Andean | Pacific | Force by 2016 (median months) | v1 rows |
    |---|---|---|---|---|
    | 900 | 22 | 36 | 33 (40s) | all met |
    | **1000** | **25** | **38** | **34 (47)** | all met |
    | 1100 | 27 | 38 | 35 (46) | T-M9c-1 only within noise; T-M10-4 on its line twice |

    `corridors.projection` is unchanged: it scales members only, and money is most of a campaign's strength.
51. **Phase 3 is closed** (`docs/reports/PL-M20-phase-3.md`; run 52680318624 at `93a4003`). H-5 is met on every count. H-2 is met at 13 more falls (12 needed) with events on, and reads 11 with events off, which is printed and not judged. PL-M20b watches it.
52. **Pinned again**, since campaigns moved: the Europe cases test (seed 7 → 1) and the director's caps (aggressive 3 → 4), whose games now end early; and the practice saves `pt-war` (1 → 2: on seed 1 a rival attacks first), `pt-research` (1 → 2: seed 1's project, "Consistency I", shares a word with a hidden trait that the printout test forbids), `exit-ready` (8 → 10: seed 8 no longer reaches it) and `exit-fails` (18 → 19: seed 18's review now succeeds). Every exit seed was played out. `docs/playtest.md` also listed `pt-heat`, `pt-captured` and `pt-sitdown` with out-of-date seeds or dates.
53. **The snapshots are re-recorded once for PL-M20a**: golden, state cache, v1 window and no-reach.
54. **Row 48 is done early** (from sub-task 26): the nightly's campaign timing takes each month of year 30 as the fastest of three plays, as question 11 approved, with both limits unchanged. The 360-month mean keeps one play of the first 29 years, which one stall cannot move. One month of the closing nightly took 567 ms on a slow runner (run mean 232 ms); alone in this container the same game's slowest month is 301 ms and its mean 139 ms.
55. **The game-over fixture ends in October 2013** (August 2014 before; seed 9 kept): `e2e` caught it. It still ends with no successor, so only the date in `m9d.spec.ts` changes.
56. **`m1b.spec.ts` plays a fixed seed.** It failed once in `e2e` with a random one: on 3 of 400 seeds the recruit accepts and deserts in the same month, so People leaves them out. Not caused by this milestone.
57. **Sub-task 15, delegation (rows 25, 26, 29).** Delegating was too good to 2016 only because it boomed and then died: median revenue was $236,000 in 2009 and nothing from 2014. Four causes, found by tracing games:
    - *a rule bug:* recruitment never opened a plan while the leader's own crew worked a site (it counted as empty and its plan was refused), so members drained away;
    - *a rule gap:* a raided site was never replaced, although `open_site` was listed as a move the production owner proposes;
    - *the player:* the delegator replaced a lost owner only in January, and never when nobody left had the rank. It now reappoints in the month, promoting the best fit if it must;
    - *upgrades:* owners proposed them within months of taking over, and larger sites brought the heat and the raids.
    With the first three fixed, delegation earned 2.76x cautious. Making upgrades an owner setting, off by default, brought it to 1.18x. Trials on seeds 1-24: holding plans back at high heat, with upgrades, 2.24x and T-M17-2 out of band; with upgrades off it is not needed (1.17x against 1.18x), so it stays out as question 9 ruled. `owner_energy` is unchanged (100).
    H-7 is **met** (seeds 1-40): 1.18x at 2016, survival equal to cautious's, one owner 17% less. At 2035, reported only: 0.80x, 21 of 40 surviving against 32, the first leader in office on 16 more seeds.
58. **T-M18-5 is judged on the band approved with row 29** (at least 10% fewer raised months). It was a reading.
59. **Sub-task 16, stress (row 27): T-M18-3 is met.** The organisation's heat strains its leader from the high band up (`leader.stress.org_heat_from_band` 2, `org_heat_band` 4.5 points a band), and the Leader screen names it. The recovery key is unchanged, as question 10 says. Leaders burnt out by 2016, seeds 1-40: aggressive 26, cautious 0 (band 16 at least, 8 at most). At 4 points aggressive read 11, at 5, 32 and at 6, 36. Every v1-window row keeps its verdict at 4.5 (at 6 too).
60. **Sub-task 17, succession (row 28).** With heirs and lieutenants lost to desertion, defection and arrest as anyone is, 19 of 40 dynasties ended with no successor (band 12 at most). The game is sound; the dynasty player kept one possible successor and raised an heir one rank a year. It now keeps two members of holder rank and raises heirs at once: **12 of 40**, on the line.
61. **For Reece: how T-M18-4 counts an heir.** `heir_successions` counts only heirs who inherit a *dead* leader's estate, so it misses every heir who takes over from a captured one. By that count an heir succeeds in 2 of 40 dynasties (band 4 at least: a miss). Counting every succession an heir wins, which is what the target's text says, it is **16 of 40**. Both are now read (`heirs_chosen` is the second); the measure is not changed without Reece's word.
62. **Sub-task 19, research (row 31).** Stronger yield (up to 1000, 2000 and 3000 bp) took T-M11-1 only to 1.042x, because a cautious player holds production down for its heat. Better quality and room on its routes sell more of what it already makes: Consistency 500 and 1000 → **1000 and 2000** bp, Throughput 1000 and 2000 → **2000 and 4000** bp. Seeds 1-40 (41-80 read 1.07x on T-M11-1 as well):

    | Reading | Before | After | Band |
    |---|---|---|---|
    | T-M11-1 (researcher, 11 years) | 1.02x | **1.09x** | 1.05x |
    | H-4 cautious, 30 years | 1.04x, ahead on 23 | **1.15x, 26** | above 1.00x, 24 |
    | H-4 launderer | - | **1.14x, 25** | the same |
    | H-4 aggressive, warlord, importer | passed | **1.52x, 35; 1.54x, 33; 1.18x, 32** | the same |

    Survival rises in all five (+1 to +11 of 40). Every v1-window row keeps its verdict, although rivals research too. The bounded known miss of item 46 is removed: T-M11-1 is judged on its band alone.
63. **Sub-task 20, eras (rows 33, 34, 37): the era sizes stay as they are.** On seeds 1-40 substituting pays 1.15x at the median seed (band 1.05x; 1.21x pooled), and a rival first through gains share in 95% of 175 races of the aggressive strategy (band 80%). Both rows now carry their approved bands.
64. **Sub-task 21, sit-downs (rows 38, 41-43; H-6b).** Suppliers, producers and council members agreed at 97-100% of sit-downs. Their chances fall: suppliers 8000/6000/3500/1500 → 5000/3500/2000/800, producers → 5500/3800/2200/900, the council 9500/7500/4500/2000 → 7000/5500/3300/1500. On seeds 1-20 suppliers agree at 76%, tolls at 80%, truces at 88%; council members at 76% on 1-40.
    Lobbying at a table then passed fewer motions than a word (61% against 64%), since its easiest ask was worth half a word and could be refused. Its values rise from 15/30/45/60 hundredths of a vote to **40/55/70/85**: 65.4% pass at sit-downs and 64.9% by word (T-M15-4 met).
65. **Sub-task 22, the exit (rows 44, H-3): seven clean years, not five** (`legitimacy.clean_months` 60 → 84, inside PL-M19's 36-84). Launderer-to-exit exits on **22 of 40** (28 before; band 10-25), and every failed review breaks on heat. Raising the threshold to $3.5 or $4 million left 27; six years gives 25, on the line; eight, 18. Cautious/exit exits on 17, launderer/exit on 5.
66. **Row 46, the score:** the median exit sat on the cap of clean wealth retained. It now earns 5 points for each $400,000 ($200,000 before) and scores 215 of 250; no part of the median exit is at its cap (total 499; cautious/exit 405, launderer/exit 518).
67. **Row 47, events, has its verdict:** T-M13-5 is judged on each strategy's mean, 4-9 a year for cautious and launderer and 7-14 for the other three, which is the reading the inventory called inside. No event key changes.
68. **Phases 5 and 6 are closed** on one reading (`docs/reports/PL-M20-phase-5.md`, `-6.md`; run 52743628813 at `043c708`): every row with a band is met, with events on and off. The final reading is `docs/reports/PL-M20-calibration.md`.
69. **Sub-task 26, turn time (H-8, T-M11-4): met.** `make check-timing`, alone: the slowest month of year 30 takes 301 ms with every region live (limit 500), 225 with research everywhere.
70. **Every met row is guarded** (sub-task 28): ten rows join the 11-year guard and ten the 30-year one. T-M12-1 and T-M12-2 need the substituter, so it joins the headline players (25, 1,000 games a night; the full set is 63 runs).
71. **Snapshots, once for PL-M20b:** golden, the state cache and the v1 window come out identical, and only the no-reach record changes (the nine strategy games, from sub-task 16's stress). The exit practice saves are pinned again for seven clean years: `exit-ready` 28, 16, 18, 14 and `exit-fails` 10, 40, 20, 5, each declared and played out.

## Follow-ups

- `docs/tasks/README.md` still showed PL-M8 and PL-M16 as in progress; both are merged. Corrected with this brief.

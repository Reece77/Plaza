# PL-M10c calibration (the merge candidate)

The runner's full output (`uv run python -m plaza.balance.calibrate --seeds 1-40 --years 11 --jobs 4 --guard`) on the merge candidate `15446c8` (`main` `1b669c4`, PL-M17, merged), 1,310 games in 1,425 s on 4 jobs. `--guard` exited 0: every row in `targets.GUARDED` is met, a known miss inside its bound, or within noise inside its bound. Later commits on the branch change snapshots, documents and versions only. The 30-year run (`--years 30`, PL-M13's T-M13 rows, 200 games) follows. Decisions are in the brief (`docs/tasks/PL-M10c-v1-rule-fixes.md`, Decisions made 13-17) and `docs/balance-targets.md`.

## Each fix's reading

One full reading after each fix (seeds 1-40, eleven years, events off and on), beside the baseline on `main` (`docs/reports/PL-M10c-baseline.md`). Only rows whose reading or verdict moved are listed; "same" repeats the cell to its left. Long readings are cut to 70 characters, so two cells that look alike can differ past the cut; the list below gives each fix's moves exactly, and the candidate's full text is further down.

- **Fix 1 (claim waits):** the warlord players, which send crews to plazas a rival claims. T-M10-4 warlord 37 to 36 of 40 (band 36; losing fentanyl 1 to 2); T-M8-2 `warlord_7b` 9.5 to 9.4 events a year, 62 to 59 critical, `warlord` 72 to 71 critical; T-M9c-2 `warlord_7b` growth [35, 38] to [35] (readings).
- **Fix 2a (costs gated):** every other row that moves, T-M3c-1 and T-M3c-2 out of band (the stop, decision 13) and T-M9c-1 one seed over (within noise, decision 15).
- **Fix 2b (leavers' pay):** T-M3c-2's months at stage 3 (847 to 864; 2.41 to 2.42), one critical event for `agency_aggressive`, two seeds in T-M9c-2's readings, and T-M10-9's ratio (10.70x to 10.77x).
- **Fix 3 (inventory) and fix 5 (relationships):** nothing.
- **Fix 4 (custody):** `agency_aggressive`'s events a year (9.4 to 9.5) and T-M10-9's heat total (by 35).
- **The candidate** differs from fix 5 only in the verdict labels of the bounded rows, and in PL-M17's five T-M17 rows, new with the merge.

| Row | main 323df40 | fix 1 5decd2b | fix 2a 09915dc | fix 2b 8f0b693 | fix 3 00a2b3b | fix 4 f4e49f6 | fix 5 1cc05fc | candidate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| T-M3c-1 | 1.28 a month over 1329 months (events-on 1.18, rivals-on 0.68) (met) | same | 0.29 a month over 1350 months (events-on 0.29, rivals-on 0.61) (miss) | 0.29 a month over 1333 months (events-on 0.29, rivals-on 0.61) (miss) | same | same | same | 0.29 a month over 1333 months (events-on 0.29, rivals-on 0.61) (known miss (PL-M20)) |
| T-M3c-2 | 3.96 a month over 868 months (events-on 3.90, rivals-on 2.33) (met) | same | 2.41 a month over 847 months (events-on 2.39, rivals-on 2.28) (miss) | 2.42 a month over 864 months (events-on 2.40, rivals-on 2.35) (miss) | same | same | same | 2.42 a month over 864 months (events-on 2.40, rivals-on 2.35) (known miss (PL-M20)) |
| T-M5a-1 | 36/40 (band 34/40); seeds 1-10 10/10 (met) | same | 35/40 (band 34/40); seeds 1-10 10/10 (met) | same | same | same | same | same |
| T-M5b-2 | 24/40 (band 24/40); seeds 1-10 6/10 (met) | same | 26/40 (band 24/40); seeds 1-10 6/10 (met) | same | same | same | same | same |
| T-M7c-1 | 40/40 (band 38/40); seeds 1-10 10/10 (met) | same | 38/40 (band 38/40); seeds 1-10 10/10 (met) | same | same | same | same | same |
| T-M7c-3 | rises on 26 of 40 scored (band 70%) (miss) | same | rises on 27 of 38 scored (band 70%) (met) | same | same | same | same | same |
| T-M7d-1 | 39/40 (met) | same | 35/40 (met) | same | same | same | same | same |
| T-M8-2 | idle 5.5/yr, 12 critical; agency_aggressive 9.4/yr, 81 critical; wa... (reading) | idle 5.5/yr, 12 critical; agency_aggressive 9.4/yr, 81 critical; wa... (reading) | idle 5.5/yr, 12 critical; agency_aggressive 9.4/yr, 85 critical; wa... (reading) | idle 5.5/yr, 12 critical; agency_aggressive 9.4/yr, 86 critical; wa... (reading) | same | idle 5.5/yr, 12 critical; agency_aggressive 9.5/yr, 86 critical; wa... (reading) | same | same |
| T-M9c-1 | cautious: running loss [7, 11, 22, 23, 26, 32, 35], shock [7, 23, 3... (met) | same | cautious: running loss [11, 22, 23, 26, 32, 35], shock [7, 23, 32];... (miss) | same | same | same | same | cautious: running loss [11, 22, 23, 26, 32, 35], shock [7, 23, 32];... (met within noise (PL-M20)) |
| T-M9c-2 | logistics: growth [8, 34, 35], running loss [1, 9, 21, 22, 23, 25, ... (reading) | logistics: growth [8, 34, 35], running loss [1, 9, 21, 22, 23, 25, ... (reading) | logistics: growth [34, 35], running loss [1, 7, 8, 9, 21, 22, 23, 2... (reading) | logistics: growth [34, 35], running loss [1, 7, 8, 9, 21, 22, 23, 2... (reading) | same | same | same | same |
| T-S18-2 | 35/40 paired seeds (band 32/40); events off 35/40 (met) | same | 36/40 paired seeds (band 32/40); events off 36/40 (met) | same | same | same | same | same |
| T-M10-4 | cautious 40/40; aggressive 37/40 (losing: fentanyl 1, methamphetami... (met) | cautious 40/40; aggressive 37/40 (losing: fentanyl 1, methamphetami... (met) | same | same | same | same | same | same |
| T-M10-7 | cautious 37/40 in 4-9 (mean 7.7); launderer 39/40 in 4-9 (mean 7.6)... (met) | same | cautious 37/40 in 4-9 (mean 7.7); launderer 39/40 in 4-9 (mean 7.6)... (met) | same | same | same | same | same |
| T-M10-8 | cautious 40/40 (most 3); aggressive 40/40 (most 4); launderer 40/40... (met) | same | cautious 40/40 (most 3); aggressive 40/40 (most 5); launderer 40/40... (met) | same | same | same | same | same |
| T-M10-9 | heat 17,489,048 against product level 1,636,509 (10.69x; band 2x); ... (met) | same | heat 16,532,553 against product level 1,545,316 (10.70x; band 2x); ... (met) | heat 16,631,194 against product level 1,544,791 (10.77x; band 2x); ... (met) | same | heat 16,631,159 against product level 1,544,791 (10.77x; band 2x); ... (met) | same | same |

## PL-M17's rows

T-M17-1 to T-M17-5 arrive with PL-M17's merge. Against PL-M17's own reading (`docs/balance-targets.md`): T-M17-1 1.49x (PL-M17 1.53x; a known miss, too good, owned by PL-M20), T-M17-2 27% below and worse on 31 of 40 (29% and 28; met), T-M17-3 1% less (3%; a known miss owned by PL-M20), T-M17-4 and T-M17-5 unchanged (met).

## The runner's output

commit 15446c8; seeds 1-40; 11 years (a run that names its own horizon or seeds says so)

## Targets

| Id | Target | Run | Reading | Verdict |
| --- | --- | --- | --- | --- |
| T-M3c-1 | named shipments a month at stage 2: 1 to 2 | m3c, m3c/events-on, m3c/rivals-on | 0.29 a month over 1333 months (events-on 0.29, rivals-on 0.61) | known miss (PL-M20) |
| T-M3c-2 | named shipments a month at stage 3: 3 to 5 | m3c | 2.42 a month over 864 months (events-on 2.40, rivals-on 2.35) | known miss (PL-M20) |
| T-M3c-3 | nothing named at stage 1 | m3c | 0.00 named a month at stage 1 | met |
| T-M3c-4 | the named threshold rises with stage (PL-M10 restores it; T-M3c-2 still met) |  | retired (Reece, 2026-12-13, PL-M10 decision 8): a means, not an end; the reference player's consignments do not grow with stage, so a rising value threshold cannot hold T-M3c-2, which stays the target | not read |
| T-M5a-1 | heat bites by year 3: the aggressive organisation raised by December 2008, 34 of 40 | agency_aggressive | 35/40 (band 34/40); seeds 1-10 10/10 | met |
| T-M5a-2 | the cautious player stays low every December to 2016, 36 of 40 | idle | 38/40 (band 36/40); seeds 1-10 9/10 | met |
| T-M5a-3 | a crewed small lab reaches high in about two years; the start field stays low to raised |  | a worked figure from the decay curve (PL-M5a decision 7), no player | not read |
| T-M5b-1 | aggressive: an investigation by December of year 5, 24 of 40 | agency_aggressive | 40/40 (band 24/40); seeds 1-10 10/10 | met |
| T-M5b-2 | aggressive: a site or a leader-level member lost by December of year 8, 24 of 40 | agency_aggressive | 26/40 (band 24/40); seeds 1-10 6/10 | met |
| T-M5b-3 | cautious: at most 2 cases a seed in 10 years, none past investigation, 40 of 40 | idle | 40/40 (band 40/40); seeds 1-10 10/10 | met |
| T-M7b-1 | passive: a plaza lost to a rival by December of year 6, 24 of 40 | passive | 24/40 (band 24/40); seeds 1-10 8/10 | met |
| T-M7b-2 | warlord: its all-out war ended within 24 months by its own rule, 24 of 40 | warlord_7b | 29/40 (band 24/40); seeds 1-10 7/10; war months median 3, longest 35 | met |
| T-M7b-3 | the nightly campaign: seeds 1-10 reach December 2035 |  | a nightly guard (tests/integration/test_campaign_nightly.py) | not read |
| T-M7c-1 | cocaine the largest revenue line over 2006-2009, 38 of 40 | imports | 38/40 (band 38/40); seeds 1-10 10/10 | met |
| T-M7c-2 | heroin's share of revenue lower in 2014-2016 than in 2010-2012, on each seed |  | replaced by T-M7c-3 (Reece, 2026-12-09, PL-M7c decision 10) | not read |
| T-M7c-3 | fentanyl over heroin higher in 2014-2016 than in 2013, on 70% of the seeds scored | imports | rises on 27 of 38 scored (band 70%) | met |
| T-M7d-1 | heavy cut above none in year 1 and below over years 4-10, on at least 34 of 40 | cut_none, cut_heavy | 35/40 | met |
| T-M7d-2 | heavy cut below none in every year 4-10 |  | replaced by T-M7d-1's total (Reece, 2026-12-10, PL-M7d decision 13) | not read |
| T-M8-1 | the director within its caps | idle/events-on, agency_aggressive/events-on, warlord_7b/events-on, passive/events-on, cautious/events-on, aggressive/events-on, launderer/events-on, warlord/events-on, importer/events-on | 0 breaches over 360 games | met |
| T-M8-2 | events a year and criticals, by player | idle/events-on, agency_aggressive/events-on, warlord_7b/events-on, passive/events-on, cautious/events-on, aggressive/events-on, launderer/events-on, warlord/events-on, importer/events-on | idle 5.5/yr, 12 critical; agency_aggressive 9.5/yr, 86 critical; warlord_7b 9.4/yr, 55 critical; passive 5.8/yr, 52 critical; cautious 7.7/yr, 13 critical; aggressive 10.7/yr, 71 critical; launderer 7.6/yr, 22 critical; warlord 10.7/yr, 69 critical; importer 10.4/yr, 40 critical | reading |
| T-M9c-1 | solvency: at most 2 seeds a strategy whose insolvency follows the planner's own growth | cautious, cautious/events-on, aggressive, aggressive/events-on, launderer, launderer/events-on, warlord, warlord/events-on, importer, importer/events-on | cautious: running loss [11, 22, 23, 26, 32, 35], shock [7, 23, 32]; aggressive: growth [17, 23, 39], running loss [21, 22, 23], shock [1, 2, 7, 16, 17, 19, 21, 26, 29, 30, 31, 32, 34, 35, 38]; launderer: running loss [11, 21, 22, 26, 32, 35], shock [7, 11, 23, 32]; warlord: growth [17, 23, 39], running loss [21, 22, 23], shock [2, 7, 8, 16, 19, 21, 30, 31, 32, 34, 35, 38]; importer: running loss [21, 22, 23, 35] | met within noise (PL-M20) |
| T-M9c-2 | the earlier players rebuilt on the planner: insolvency by cause | rebuilt/logistics, rebuilt/agency_aggressive, rebuilt/warlord_7b, rebuilt/imports | logistics: growth [34, 35], running loss [1, 7, 8, 9, 21, 22, 23, 25, 26, 28, 32, 34], shock [7, 8, 11, 25, 26, 28]; agency_aggressive: growth [22, 23, 35], running loss [7, 8, 21, 22, 23, 35], shock [7, 8, 28, 34]; warlord_7b: growth [22, 35], running loss [8, 9, 11, 21, 22, 26, 28, 35], shock [7, 8, 11]; imports: growth [35], running loss [21, 22] | reading |
| T-S18-1 | a competent cautious strategy survives to December 2016 (neither convicted nor deposed), 32 of 40 | cautious/events-on, cautious | 38/40 (band 32/40); seeds 1-10 9/10; cautious 38/40 | met |
| T-S18-2 | an aggressive strategy grows faster: more members and revenue to date than cautious at December 2008, 32 of 40 paired seeds | aggressive/events-on, cautious/events-on | 36/40 paired seeds (band 32/40); events off 36/40 | met |
| T-S18-3 | heat bites by the third year: the aggressive strategy raised by December 2008, 34 of 40 | aggressive/events-on, aggressive | 40/40 (band 34/40); seeds 1-10 10/10; aggressive 40/40 | met |
| T-S18-4 | an aggressive strategy is captured or deposed more often: 12-28 of 40 by December 2016, at least 8 more than cautious | aggressive/events-on, cautious/events-on | aggressive 13/40 against cautious 2/40 (band 12-28, at least 8 more); events off 13 against 2 | met |
| T-M10-1 | laundering pays: the launderer's clean wealth above cautious's at December 2016, 28 of 40 paired seeds | launderer/events-on, cautious/events-on | 40/40 paired seeds (band 28/40) | met |
| T-M10-2 | laundering at plausible is safe: no front case reaches action by December 2016, 36 of 40 | launderer/events-on | 37/40 (band 36/40); seeds 1-10 9/10 | met |
| T-M10-3 | laundering above it is not: at 150% of plausible, a front case or audit by December 2011, 24 of 40 | launderer_over/events-on | 35/40 (band 24/40); seeds 1-10 8/10 | met |
| T-M10-4 | no product line is a trap: every line a strategy sells has a positive margin a lot over 2006-2016, 36 of 40 for each strategy | cautious/events-on, aggressive/events-on, launderer/events-on, warlord/events-on, importer/events-on | cautious 40/40; aggressive 37/40 (losing: fentanyl 1, methamphetamine 2); launderer 40/40; warlord 36/40 (losing: fentanyl 2, methamphetamine 2); importer 37/40 (losing: methamphetamine 3) (band 36/40 each) | met |
| T-M10-5 | a war lasts: the warlord strategy's first war runs at least 3 months, 24 of 40 | warlord/events-on | 24/40 (band 24/40); seeds 1-10 7/10 | met |
| T-M10-6 | the council keeps a competent leader: cautious deposed by December 2016 on at most 4 of 40 | cautious/events-on | 40/40 (band 36/40); seeds 1-10 10/10 | met |
| T-M10-7 | events a year: 4-9 for cautious and launderer, 7-14 for aggressive, warlord and importer, 36 of 40 each | cautious/events-on, aggressive/events-on, launderer/events-on, warlord/events-on, importer/events-on | cautious 37/40 in 4-9 (mean 7.7); launderer 39/40 in 4-9 (mean 7.6); aggressive 38/40 in 7-14 (mean 10.7); warlord 38/40 in 7-14 (mean 10.7); importer 38/40 in 7-14 (mean 10.4) | met |
| T-M10-8 | critical events: at most 2 in a year and 5 in a game, 38 of 40 for each strategy | cautious/events-on, aggressive/events-on, launderer/events-on, warlord/events-on, importer/events-on | cautious 40/40 (most 3); aggressive 40/40 (most 5); launderer 40/40 (most 4); warlord 40/40 (most 5); importer 40/40 (most 4) (band 38/40 each) | met |
| T-M10-9 | the December choice weights own heat over product level: over rows at the open line, heat terms carry at least twice the product-level term's utility; making only methamphetamine or only cannabis moves T-M5b-1 by at most 4 seeds | agency_aggressive, idle, agency_aggressive/methamphetamine, agency_aggressive/cannabis | heat 16,631,159 against product level 1,544,791 (10.77x; band 2x); T-M5b-1 making only methamphetamine 40, only cannabis 40 (band: within 4) | met |
| T-M10-10 | on every seed 1-40 the starting position (the idle instrument, events off) covers its first year's payroll from home-plaza tax and sales, less the cost of making and moving them, with tolls received left out (Reece, 2026-12-13, PL-M10 decision 11) | idle | 40/40 (band 40/40); least margin $3,224 | met |
| T-M17-1 | automate everything works: the delegator's median revenue to date is 0.85x to 1.2x the cautious strategy's, and it survives on at least cautious's count less 4 of 40 seeds | delegator, cautious/events-on | median revenue to date $1,350,109 against cautious $904,619 (1.49x, band 0.85-1.2x); survived 38/40 against 38/40 | miss |
| T-M17-2 | staff matter: with score-8 owners median revenue is at least 20% below the score-15 run's, and seizures or heat-band months are worse on at least 24 of 40 paired seeds | delegator/weak, delegator/strong | score-8 median $1,499,280 against score-15 $2,067,008 (27% below, band 20%); seizures or heat months worse on 31/40 (band 24/40) | met |
| T-M17-3 | workload matters: one owner for all five areas earns at least 10% less than the spread | delegator/one, delegator | one owner $1,331,485 against spread $1,350,109 (1% less) | miss |
| T-M17-4 | a calm inbox: at most 2 proposals a month (median) and at most 10 other items a month besides the digest | delegator | median 0 proposals a month (band 2); median 4 other items (band 10) | met |
| T-M17-5 | the leader's own actions a month fall by at least 80% after automating | delegator | 3.45 own actions a month before, 0.61 after (82% fewer) | met |
| T-G-1 | turn-time budgets: year-30 months under 500 ms, 360-month mean under 250 ms |  | a timing guard (make check-timing, nightly-timing) | not read |
| T-M13-1 | the generated calendar: entries by kind a game, 2026-2035 (mean, range) | cautious/30y, aggressive/30y, launderer/30y, warlord/30y, importer/30y | not in this run (uv run python -m plaza.balance.calibrate --years 30) | not read |
| T-M13-2 | each strategy's survival, neither convicted nor deposed, at December 2025 and December 2035 | cautious/30y, aggressive/30y, launderer/30y, warlord/30y, importer/30y | not in this run (uv run python -m plaza.balance.calibrate --years 30) | not read |
| T-M13-3 | revenue share by product in 2017-2025 and 2026-2035, and fentanyl over heroin | cautious/30y, aggressive/30y, launderer/30y, warlord/30y, importer/30y | not in this run (uv run python -m plaza.balance.calibrate --years 30) | not read |
| T-M13-4 | the agency's budget and pressure bands at December 2025 and December 2035 (median) | cautious/30y, aggressive/30y, launderer/30y, warlord/30y, importer/30y | not in this run (uv run python -m plaza.balance.calibrate --years 30) | not read |
| T-M13-5 | events a year and criticals, 2017-2035, by strategy | cautious/30y, aggressive/30y, launderer/30y, warlord/30y, importer/30y | not in this run (uv run python -m plaza.balance.calibrate --years 30) | not read |

## cautious

| Seed | Survived | Captured | Deposed | Insolvent months | Members | Revenue | Dirty | Clean | Heat by year | First case | Plazas | Named | Events/yr |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | yes | - | - | 0 | 24 | $49,459 | $199,654 | $835,436 | 7 13 14 18 17 18 19 25 18 14 9 | 2 | 1 | 53 | 0.0 |
| 2 | yes | - | - | 0 | 19 | $51,295 | $108,974 | $700,767 | 7 9 10 12 19 26 24 18 26 23 21 | 4 | 1 | 44 | 0.0 |
| 3 | yes | - | - | 0 | 20 | $21,885 | $1,590,953 | $1,027,352 | 6 9 9 14 20 22 18 23 21 16 21 | 4 | 1 | 37 | 0.0 |
| 4 | yes | - | - | 0 | 20 | $25,058 | $204,771 | $898,975 | 6 10 12 17 19 18 23 19 18 26 22 | 2 | 1 | 67 | 0.0 |
| 5 | yes | - | - | 0 | 23 | $110,746 | $797,014 | $994,508 | 7 9 13 22 21 15 15 25 20 17 20 | 3 | 1 | 58 | 0.0 |
| 6 | yes | - | - | 0 | 24 | $57,845 | $591,124 | $929,325 | 7 11 14 16 19 22 18 17 12 12 9 | 3 | 1 | 42 | 0.0 |
| 7 | no | 9 | - | 19 | 11 | $31,789 | $52,655 | $285,582 | 6 8 10 20 20 19 26 25 | 3 | 1 | 32 | 0.0 |
| 8 | yes | - | - | 0 | 21 | $77,806 | $113,567 | $323,913 | 6 9 13 12 23 23 18 18 18 17 18 | 3 | 1 | 53 | 0.0 |
| 9 | yes | - | - | 0 | 20 | $46,574 | $55,322 | $0 | 6 9 10 13 22 19 30 24 19 15 13 | 3 | 1 | 43 | 0.0 |
| 10 | yes | - | - | 0 | 23 | $50,328 | $753,477 | $987,583 | 7 12 14 30 27 26 19 23 15 14 13 | 2 | 1 | 28 | 0.0 |
| 11 | yes | - | - | 11 | 17 | $18,089 | $158,075 | $699,631 | 7 9 13 13 15 17 15 19 19 27 20 | 4 | 1 | 35 | 0.0 |
| 12 | yes | - | - | 0 | 24 | $56,785 | $662,823 | $767,239 | 9 15 25 24 19 20 17 12 12 13 10 | 2 | 1 | 27 | 0.0 |
| 13 | yes | - | - | 0 | 19 | $23,802 | $1,348,767 | $851,324 | 6 9 10 13 13 17 19 18 19 21 21 | 3 | 1 | 71 | 0.0 |
| 14 | yes | - | - | 0 | 23 | $35,027 | $1,448,509 | $1,012,470 | 7 16 15 23 19 22 21 19 23 21 21 | 2 | 1 | 27 | 0.0 |
| 15 | yes | - | - | 0 | 18 | $0 | $933,867 | $819,625 | 7 9 12 21 16 22 28 25 24 15 9 | 2 | 0 | 36 | 0.0 |
| 16 | yes | - | - | 0 | 16 | $12,824 | $905,290 | $928,945 | 9 9 11 15 18 21 18 22 27 23 22 | 4 | 1 | 64 | 0.0 |
| 17 | yes | - | - | 0 | 22 | $40,699 | $85,966 | $0 | 6 13 14 21 19 22 27 23 19 19 30 | 2 | 1 | 56 | 0.0 |
| 18 | yes | - | - | 0 | 23 | $91,569 | $1,028,195 | $999,440 | 8 9 15 13 24 19 20 17 19 19 18 | 3 | 1 | 63 | 0.0 |
| 19 | yes | - | - | 0 | 24 | $76,877 | $198,573 | $983,140 | 6 10 11 11 17 17 17 18 17 17 16 | 3 | 1 | 52 | 0.0 |
| 20 | yes | - | - | 0 | 23 | $31,198 | $1,763,429 | $1,019,726 | 6 9 10 10 15 16 17 23 24 20 19 | 2 | 1 | 49 | 0.0 |
| 21 | yes | - | - | 0 | 8 | $62,614 | $17,700 | $0 | 6 9 11 12 13 15 16 18 19 20 27 | 5 | 1 | 0 | 0.0 |
| 22 | yes | - | - | 13 | 8 | $56,908 | $2,598 | $0 | 6 10 12 14 16 17 19 19 27 21 18 | 2 | 1 | 0 | 0.0 |
| 23 | yes | - | - | 27 | 8 | $39,836 | $36,611 | $0 | 6 14 22 29 21 20 17 19 19 27 25 | 2 | 1 | 17 | 0.0 |
| 24 | yes | - | - | 0 | 22 | $25,404 | $1,428,746 | $883,439 | 7 10 14 14 19 20 27 24 19 26 19 | 3 | 1 | 57 | 0.0 |
| 25 | yes | - | - | 0 | 23 | $57,654 | $108,759 | $598,738 | 7 11 15 14 19 20 19 30 24 21 27 | 2 | 1 | 45 | 0.0 |
| 26 | yes | - | - | 12 | 14 | $48,593 | $17,657 | $0 | 6 10 11 28 23 19 19 20 26 22 19 | 3 | 1 | 28 | 0.0 |
| 27 | yes | - | - | 0 | 24 | $53,891 | $308,697 | $905,755 | 7 11 12 18 26 20 23 21 17 18 15 | 2 | 1 | 37 | 0.0 |
| 28 | yes | - | - | 0 | 16 | $13,341 | $150,398 | $844,017 | 7 15 17 17 22 20 19 26 18 24 17 | 2 | 1 | 46 | 0.0 |
| 29 | yes | - | - | 0 | 14 | $24,894 | $74,383 | $0 | 6 9 10 13 15 21 19 20 29 27 26 | 3 | 1 | 62 | 0.0 |
| 30 | yes | - | - | 0 | 23 | $29,727 | $195,893 | $816,366 | 7 10 10 12 15 15 15 16 14 15 24 | 2 | 1 | 80 | 0.0 |
| 31 | yes | - | - | 0 | 19 | $70,618 | $146,833 | $841,839 | 7 10 13 23 23 18 22 30 26 20 19 | 3 | 1 | 49 | 0.0 |
| 32 | yes | - | - | 20 | 6 | $0 | $671,414 | $326,802 | 7 11 20 17 27 19 16 11 9 9 8 | 3 | 1 | 36 | 0.0 |
| 33 | yes | - | - | 0 | 22 | $72,681 | $2,072,172 | $1,019,760 | 7 10 15 16 22 24 23 19 20 20 21 | 2 | 1 | 38 | 0.0 |
| 34 | yes | - | - | 0 | 24 | $55,608 | $134,312 | $770,950 | 7 10 10 14 14 13 20 12 9 8 8 | 4 | 1 | 43 | 0.0 |
| 35 | yes | - | - | 10 | 9 | $98,398 | $2,263 | $0 | 6 9 10 12 14 15 16 17 19 19 18 | 2 | 1 | 0 | 0.0 |
| 36 | no | 9 | - | 0 | 15 | $26,444 | $665,594 | $767,685 | 7 12 14 17 18 23 23 19 19 24 24 | 2 | 1 | 46 | 0.0 |
| 37 | yes | - | - | 0 | 23 | $44,385 | $1,925,290 | $1,024,415 | 7 10 12 18 21 24 20 23 24 21 20 | 3 | 1 | 29 | 0.0 |
| 38 | yes | - | - | 0 | 23 | $31,495 | $135,053 | $753,969 | 7 14 16 20 18 16 23 19 18 24 21 | 2 | 1 | 41 | 0.0 |
| 39 | yes | - | - | 0 | 24 | $91,155 | $203,312 | $838,895 | 6 8 12 12 20 20 16 19 20 17 15 | 3 | 1 | 62 | 0.0 |
| 40 | yes | - | - | 0 | 23 | $47,893 | $2,376,372 | $1,024,745 | 6 8 10 14 19 17 17 19 20 20 23 | 2 | 1 | 62 | 0.0 |

## cautious/events-on

| Seed | Survived | Captured | Deposed | Insolvent months | Members | Revenue | Dirty | Clean | Heat by year | First case | Plazas | Named | Events/yr |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | yes | - | - | 0 | 24 | $49,459 | $199,654 | $835,436 | 7 13 14 18 17 18 19 25 18 14 9 | 2 | 1 | 53 | 8.4 |
| 2 | yes | - | - | 0 | 19 | $51,295 | $108,974 | $700,767 | 7 9 10 12 19 26 24 18 26 23 21 | 4 | 1 | 44 | 8.2 |
| 3 | yes | - | - | 0 | 20 | $21,885 | $1,590,953 | $1,027,352 | 6 9 9 14 20 22 18 23 21 16 21 | 4 | 1 | 37 | 8.3 |
| 4 | yes | - | - | 0 | 20 | $25,058 | $204,771 | $898,975 | 6 10 12 17 19 18 23 19 18 26 22 | 2 | 1 | 67 | 7.9 |
| 5 | yes | - | - | 0 | 23 | $110,746 | $797,014 | $994,508 | 7 9 13 22 21 15 15 25 20 17 20 | 3 | 1 | 58 | 7.6 |
| 6 | yes | - | - | 0 | 24 | $57,845 | $591,124 | $929,325 | 7 11 14 16 19 22 18 17 12 12 9 | 3 | 1 | 42 | 7.7 |
| 7 | no | 9 | - | 19 | 11 | $31,789 | $52,655 | $285,582 | 6 8 10 20 20 19 26 25 | 3 | 1 | 32 | 7.6 |
| 8 | yes | - | - | 0 | 21 | $77,806 | $113,567 | $323,913 | 6 9 13 12 23 23 18 18 18 17 18 | 3 | 1 | 53 | 8.0 |
| 9 | yes | - | - | 0 | 20 | $46,574 | $55,322 | $0 | 6 9 10 13 22 19 30 24 19 15 13 | 3 | 1 | 43 | 6.9 |
| 10 | yes | - | - | 0 | 23 | $50,328 | $753,477 | $987,583 | 7 12 14 30 27 26 19 23 15 14 13 | 2 | 1 | 28 | 7.6 |
| 11 | yes | - | - | 11 | 17 | $18,089 | $158,075 | $699,631 | 7 9 13 13 15 17 15 19 19 27 20 | 4 | 1 | 35 | 8.2 |
| 12 | yes | - | - | 0 | 24 | $56,785 | $662,823 | $767,239 | 9 15 25 24 19 20 17 12 12 13 10 | 2 | 1 | 27 | 7.8 |
| 13 | yes | - | - | 0 | 19 | $23,802 | $1,348,767 | $851,324 | 6 9 10 13 13 17 19 18 19 21 21 | 3 | 1 | 71 | 8.5 |
| 14 | yes | - | - | 0 | 23 | $35,027 | $1,448,509 | $1,012,470 | 7 16 15 23 19 22 21 19 23 21 21 | 2 | 1 | 27 | 7.2 |
| 15 | yes | - | - | 0 | 18 | $0 | $933,810 | $819,625 | 7 9 12 21 16 22 28 25 24 15 9 | 2 | 0 | 36 | 6.3 |
| 16 | yes | - | - | 0 | 16 | $12,824 | $905,290 | $928,945 | 9 9 11 15 18 21 18 22 27 23 22 | 4 | 1 | 64 | 7.7 |
| 17 | yes | - | - | 0 | 22 | $40,699 | $85,966 | $0 | 6 13 14 21 19 22 27 23 19 19 30 | 2 | 1 | 56 | 8.0 |
| 18 | yes | - | - | 0 | 23 | $91,569 | $1,028,195 | $999,440 | 8 9 15 13 24 19 20 17 19 19 18 | 3 | 1 | 63 | 8.2 |
| 19 | yes | - | - | 0 | 24 | $76,877 | $198,573 | $983,140 | 6 10 11 11 17 17 17 18 17 17 16 | 3 | 1 | 52 | 7.9 |
| 20 | yes | - | - | 0 | 23 | $31,198 | $1,763,429 | $1,019,726 | 6 9 10 10 15 16 17 23 24 20 19 | 2 | 1 | 49 | 8.4 |
| 21 | yes | - | - | 0 | 8 | $62,614 | $17,700 | $0 | 6 9 11 12 13 15 16 18 19 20 27 | 5 | 1 | 0 | 7.1 |
| 22 | yes | - | - | 13 | 8 | $56,908 | $2,598 | $0 | 6 10 12 14 16 17 19 19 27 21 18 | 2 | 1 | 0 | 5.7 |
| 23 | yes | - | - | 27 | 8 | $39,836 | $36,611 | $0 | 6 14 22 29 21 20 17 19 19 27 25 | 2 | 1 | 17 | 6.4 |
| 24 | yes | - | - | 0 | 22 | $25,404 | $1,428,746 | $883,439 | 7 10 14 14 19 20 27 24 19 26 19 | 3 | 1 | 57 | 9.4 |
| 25 | yes | - | - | 0 | 23 | $57,654 | $108,759 | $598,738 | 7 11 15 14 19 20 19 30 24 21 27 | 2 | 1 | 45 | 7.8 |
| 26 | yes | - | - | 12 | 14 | $48,593 | $17,657 | $0 | 6 10 11 28 23 19 19 20 26 22 19 | 3 | 1 | 28 | 7.3 |
| 27 | yes | - | - | 0 | 24 | $53,891 | $308,697 | $905,755 | 7 11 12 18 26 20 23 21 17 18 15 | 2 | 1 | 37 | 6.2 |
| 28 | yes | - | - | 0 | 16 | $13,341 | $150,398 | $844,017 | 7 15 17 17 22 20 19 26 18 24 17 | 2 | 1 | 46 | 7.5 |
| 29 | yes | - | - | 0 | 14 | $24,894 | $74,383 | $0 | 6 9 10 13 15 21 19 20 29 27 26 | 3 | 1 | 62 | 7.7 |
| 30 | yes | - | - | 0 | 23 | $29,727 | $195,893 | $816,366 | 7 10 10 12 15 15 15 16 14 15 24 | 2 | 1 | 80 | 9.4 |
| 31 | yes | - | - | 0 | 19 | $70,618 | $146,833 | $841,839 | 7 10 13 23 23 18 22 30 26 20 19 | 3 | 1 | 49 | 7.6 |
| 32 | yes | - | - | 20 | 6 | $0 | $671,414 | $326,802 | 7 11 20 17 27 19 16 11 9 9 8 | 3 | 1 | 36 | 6.8 |
| 33 | yes | - | - | 0 | 22 | $72,681 | $2,072,172 | $1,019,760 | 7 10 15 16 22 24 23 19 20 20 21 | 2 | 1 | 38 | 7.0 |
| 34 | yes | - | - | 0 | 24 | $55,608 | $134,312 | $770,950 | 7 10 10 14 14 13 20 12 9 8 8 | 4 | 1 | 43 | 7.7 |
| 35 | yes | - | - | 10 | 9 | $98,398 | $2,263 | $0 | 6 9 10 12 14 15 16 17 19 19 18 | 2 | 1 | 0 | 7.5 |
| 36 | no | 9 | - | 0 | 15 | $26,444 | $665,594 | $767,685 | 7 12 14 17 18 23 23 19 19 24 24 | 2 | 1 | 46 | 8.1 |
| 37 | yes | - | - | 0 | 23 | $44,385 | $1,925,290 | $1,024,415 | 7 10 12 18 21 24 20 23 24 21 20 | 3 | 1 | 29 | 7.5 |
| 38 | yes | - | - | 0 | 23 | $31,495 | $135,053 | $753,969 | 7 14 16 20 18 16 23 19 18 24 21 | 2 | 1 | 41 | 8.5 |
| 39 | yes | - | - | 0 | 24 | $91,155 | $203,312 | $838,895 | 6 8 12 12 20 20 16 19 20 17 15 | 3 | 1 | 62 | 9.2 |
| 40 | yes | - | - | 0 | 23 | $47,893 | $2,376,372 | $1,024,745 | 6 8 10 14 19 17 17 19 20 20 23 | 2 | 1 | 62 | 8.5 |

## aggressive

| Seed | Survived | Captured | Deposed | Insolvent months | Members | Revenue | Dirty | Clean | Heat by year | First case | Plazas | Named | Events/yr |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | yes | - | - | 7 | 59 | $963,678 | $56,756 | $0 | 19 25 31 38 48 65 84 70 63 60 50 | 1 | 1 | 682 | 0.0 |
| 2 | yes | - | - | 8 | 67 | $86,392 | $28,924 | $0 | 19 28 27 46 57 64 68 66 57 43 42 | 1 | 2 | 749 | 0.0 |
| 3 | yes | - | - | 0 | 89 | $754,934 | $2,144,690 | $0 | 17 28 47 50 61 67 76 74 50 46 44 | 1 | 2 | 822 | 0.0 |
| 4 | no | 7 | - | 0 | 88 | $515,320 | $526,893 | $0 | 18 29 37 39 58 55 61 65 68 42 40 | 1 | 4 | 653 | 0.0 |
| 5 | yes | - | - | 0 | 88 | $84,844 | $693,622 | $0 | 20 22 36 46 56 71 66 77 60 45 43 | 1 | 3 | 672 | 0.0 |
| 6 | yes | - | - | 0 | 86 | $1,923,211 | $497,819 | $0 | 18 27 42 46 67 77 70 77 81 63 51 | 1 | 3 | 904 | 0.0 |
| 7 | yes | - | - | 21 | 27 | $41,960 | $15,239 | $0 | 18 22 34 48 54 51 49 47 50 42 41 | 1 | 2 | 494 | 0.0 |
| 8 | yes | - | - | 1 | 57 | $1,359,848 | $60,809 | $0 | 20 28 33 34 38 45 57 72 77 76 50 | 1 | 3 | 571 | 0.0 |
| 9 | yes | - | - | 1 | 89 | $1,190,753 | $620,069 | $0 | 19 29 34 39 44 56 70 78 76 48 46 | 1 | 2 | 569 | 0.0 |
| 10 | yes | - | - | 3 | 85 | $2,102,995 | $849,801 | $0 | 19 28 36 52 64 62 72 51 41 44 46 | 1 | 3 | 652 | 0.0 |
| 11 | yes | - | - | 0 | 89 | $613,928 | $562,608 | $0 | 18 31 56 48 52 66 60 51 44 43 40 | 1 | 2 | 685 | 0.0 |
| 12 | yes | - | - | 0 | 88 | $73,150 | $549,191 | $0 | 19 25 41 46 50 63 69 80 51 50 49 | 1 | 3 | 739 | 0.0 |
| 13 | no | 9 | - | 0 | 89 | $344,810 | $1,072,145 | $0 | 17 26 48 71 80 67 64 54 43 43 40 | 1 | 3 | 767 | 0.0 |
| 14 | no | 8 | - | 0 | 89 | $459,958 | $1,469,640 | $0 | 16 30 34 51 64 77 82 56 55 52 51 | 1 | 3 | 885 | 0.0 |
| 15 | yes | - | - | 0 | 88 | $1,197,904 | $1,127,156 | $0 | 16 24 47 59 65 90 70 52 47 51 45 | 1 | 3 | 952 | 0.0 |
| 16 | no | 8 | - | 31 | 54 | $509,827 | $2,983 | $0 | 18 24 34 45 56 64 66 54 43 42 40 | 1 | 2 | 643 | 0.0 |
| 17 | yes | - | - | 11 | 73 | $203,016 | $62,227 | $0 | 15 28 30 39 49 55 65 62 68 51 41 | 2 | 3 | 525 | 0.0 |
| 18 | yes | - | - | 0 | 85 | $1,091,005 | $1,182,968 | $0 | 19 26 38 47 62 69 64 68 60 53 51 | 1 | 3 | 804 | 0.0 |
| 19 | yes | - | - | 3 | 81 | $2,329,451 | $38,209 | $0 | 21 36 36 49 48 65 77 75 80 81 56 | 1 | 3 | 665 | 0.0 |
| 20 | no | 6 | - | 0 | 84 | $93,569 | $1,264,033 | $0 | 17 23 37 48 67 70 75 60 51 48 45 | 1 | 3 | 648 | 0.0 |
| 21 | no | 5 | - | 85 | 0 | $0 | $627 | $0 | 21 32 43 59 37 30 24 23 9 10 10 | 1 | 1 | 0 | 0.0 |
| 22 | no | 7 | - | 63 | 1 | $11,697 | $2,492 | $0 | 20 27 32 42 21 25 | 2 | 1 | 0 | 0.0 |
| 23 | yes | - | - | 32 | 2 | $0 | $56 | $0 | 15 26 35 27 15 8 5 5 6 7 7 | 2 | 0 | 0 | 0.0 |
| 24 | yes | - | - | 0 | 89 | $1,221,052 | $1,609,160 | $0 | 17 20 34 52 62 71 77 68 60 46 47 | 1 | 3 | 619 | 0.0 |
| 25 | yes | - | - | 0 | 89 | $482,742 | $200,545 | $0 | 19 24 32 41 56 67 72 68 57 48 42 | 1 | 1 | 807 | 0.0 |
| 26 | no | 11 | - | 9 | 81 | $1,177,855 | $283,470 | $0 | 17 29 33 40 41 58 65 70 76 47 47 | 1 | 3 | 719 | 0.0 |
| 27 | yes | - | - | 2 | 86 | $1,731,199 | $1,016,334 | $0 | 19 22 41 42 56 64 63 71 85 75 59 | 1 | 4 | 478 | 0.0 |
| 28 | yes | - | - | 0 | 87 | $548,537 | $740,224 | $0 | 18 26 32 46 51 54 62 73 77 45 38 | 1 | 2 | 656 | 0.0 |
| 29 | yes | - | - | 21 | 55 | $533,426 | $4,070 | $0 | 20 29 37 38 56 65 72 66 71 77 42 | 1 | 3 | 529 | 0.0 |
| 30 | yes | - | - | 6 | 88 | $1,255,506 | $536,932 | $0 | 19 26 31 32 37 55 61 70 65 62 45 | 1 | 2 | 616 | 0.0 |
| 31 | no | 8 | - | 9 | 66 | $1,555,454 | $200,865 | $0 | 20 26 37 48 56 63 72 79 88 68 62 | 1 | 4 | 638 | 0.0 |
| 32 | yes | - | - | 11 | 85 | $1,694,106 | $583,622 | $0 | 19 33 53 56 61 61 57 65 49 45 48 | 1 | 2 | 535 | 0.0 |
| 33 | no | 10 | - | 0 | 83 | $591,922 | $1,684,917 | $0 | 18 24 39 43 55 71 83 85 65 53 48 | 1 | 3 | 854 | 0.0 |
| 34 | no | 9 | - | 28 | 38 | $205,670 | $3,727 | $0 | 19 26 36 56 71 51 44 40 37 39 37 | 1 | 2 | 472 | 0.0 |
| 35 | no | 6 | - | 53 | 20 | $33,192 | $3,404 | $0 | 18 27 34 39 40 43 46 54 59 56 49 | 2 | 3 | 247 | 0.0 |
| 36 | yes | - | - | 0 | 88 | $992,241 | $1,369,033 | $0 | 19 23 33 52 61 72 65 53 61 48 47 | 1 | 3 | 782 | 0.0 |
| 37 | no | 6 | - | 0 | 88 | $89,765 | $1,191,396 | $0 | 16 27 39 59 75 66 67 61 61 45 39 | 1 | 3 | 686 | 0.0 |
| 38 | yes | - | - | 46 | 48 | $192,853 | $3,372 | $0 | 19 29 37 42 50 65 63 48 42 43 38 | 1 | 2 | 638 | 0.0 |
| 39 | yes | - | - | 4 | 82 | $926,355 | $420,885 | $0 | 19 23 32 37 40 46 63 57 63 69 56 | 1 | 3 | 664 | 0.0 |
| 40 | yes | - | - | 0 | 89 | $1,236,407 | $695,510 | $0 | 17 28 39 56 65 71 69 72 52 43 40 | 1 | 3 | 502 | 0.0 |

## aggressive/events-on

| Seed | Survived | Captured | Deposed | Insolvent months | Members | Revenue | Dirty | Clean | Heat by year | First case | Plazas | Named | Events/yr |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | yes | - | - | 7 | 59 | $963,678 | $56,728 | $0 | 19 25 31 38 48 65 84 70 63 60 50 | 1 | 1 | 682 | 10.7 |
| 2 | yes | - | - | 8 | 67 | $86,392 | $28,924 | $0 | 19 28 27 46 57 64 68 66 57 43 42 | 1 | 2 | 749 | 10.5 |
| 3 | yes | - | - | 0 | 89 | $754,934 | $2,144,690 | $0 | 17 28 47 50 61 67 76 74 50 46 44 | 1 | 2 | 822 | 11.2 |
| 4 | no | 7 | - | 0 | 84 | $1,041,805 | $336,190 | $0 | 18 29 37 39 58 55 61 65 68 41 39 | 1 | 4 | 655 | 10.4 |
| 5 | yes | - | - | 0 | 88 | $84,844 | $693,621 | $0 | 20 22 36 46 56 71 66 77 60 45 43 | 1 | 3 | 672 | 10.5 |
| 6 | yes | - | - | 0 | 86 | $1,923,211 | $497,819 | $0 | 18 27 42 46 67 77 70 77 81 63 51 | 1 | 3 | 904 | 10.2 |
| 7 | yes | - | - | 18 | 45 | $41,781 | $60,808 | $0 | 18 22 34 48 54 51 49 47 49 42 40 | 1 | 2 | 502 | 10.4 |
| 8 | yes | - | - | 1 | 57 | $1,359,848 | $60,809 | $0 | 20 28 33 34 38 45 57 72 77 76 50 | 1 | 3 | 571 | 10.3 |
| 9 | yes | - | - | 1 | 89 | $1,190,753 | $620,069 | $0 | 19 29 34 39 44 56 70 78 76 48 46 | 1 | 2 | 569 | 10.6 |
| 10 | yes | - | - | 3 | 85 | $2,102,995 | $849,793 | $0 | 19 28 36 52 64 62 72 51 41 44 46 | 1 | 3 | 652 | 11.5 |
| 11 | yes | - | - | 0 | 89 | $613,928 | $562,608 | $0 | 18 31 56 48 52 66 60 51 44 43 40 | 1 | 2 | 685 | 10.9 |
| 12 | yes | - | - | 0 | 88 | $73,150 | $549,191 | $0 | 19 25 41 46 50 63 69 80 51 50 49 | 1 | 3 | 739 | 10.1 |
| 13 | no | 9 | - | 0 | 89 | $344,810 | $1,072,145 | $0 | 17 26 48 71 80 67 64 54 43 43 40 | 1 | 3 | 767 | 12.5 |
| 14 | no | 8 | - | 0 | 89 | $459,958 | $1,469,640 | $0 | 16 30 34 51 64 77 82 56 55 52 51 | 1 | 3 | 885 | 10.6 |
| 15 | yes | - | - | 0 | 88 | $1,197,904 | $1,127,090 | $0 | 16 24 47 59 65 90 70 52 47 51 45 | 1 | 3 | 952 | 12.0 |
| 16 | no | 8 | - | 31 | 54 | $509,827 | $2,818 | $0 | 18 24 34 45 56 64 66 54 43 42 40 | 1 | 2 | 643 | 10.2 |
| 17 | yes | - | - | 11 | 73 | $203,016 | $62,227 | $0 | 15 28 30 39 49 55 65 62 68 51 41 | 2 | 3 | 525 | 11.5 |
| 18 | yes | - | - | 0 | 85 | $1,091,005 | $1,182,968 | $0 | 19 26 38 47 62 69 64 68 60 53 51 | 1 | 3 | 804 | 11.2 |
| 19 | yes | - | - | 3 | 81 | $2,329,451 | $38,209 | $0 | 21 36 36 49 48 65 77 75 80 81 56 | 1 | 3 | 665 | 10.8 |
| 20 | no | 6 | - | 0 | 84 | $93,569 | $1,264,033 | $0 | 17 23 37 48 67 70 75 60 51 48 45 | 1 | 3 | 648 | 11.2 |
| 21 | no | 5 | - | 85 | 0 | $0 | $627 | $0 | 21 32 43 59 37 30 24 23 9 10 10 | 1 | 1 | 0 | 5.9 |
| 22 | no | 7 | - | 63 | 1 | $11,697 | $2,492 | $0 | 20 27 32 42 21 25 | 2 | 1 | 0 | 8.5 |
| 23 | yes | - | - | 32 | 2 | $0 | $56 | $0 | 15 26 35 27 15 8 5 5 6 7 7 | 2 | 0 | 0 | 6.0 |
| 24 | yes | - | - | 0 | 89 | $1,221,052 | $1,609,160 | $0 | 17 20 34 52 62 71 77 68 60 46 47 | 1 | 3 | 619 | 11.9 |
| 25 | yes | - | - | 0 | 89 | $482,742 | $200,545 | $0 | 19 24 32 41 56 67 72 68 57 48 42 | 1 | 1 | 807 | 12.1 |
| 26 | no | 11 | - | 9 | 80 | $1,149,399 | $362,098 | $0 | 17 29 33 40 41 58 65 70 76 47 47 | 1 | 3 | 718 | 11.6 |
| 27 | yes | - | - | 2 | 86 | $1,731,199 | $1,016,334 | $0 | 19 22 41 42 56 64 63 71 85 75 59 | 1 | 4 | 478 | 10.6 |
| 28 | yes | - | - | 0 | 87 | $548,537 | $740,224 | $0 | 18 26 32 46 51 54 62 73 77 45 38 | 1 | 2 | 656 | 10.5 |
| 29 | yes | - | - | 21 | 55 | $533,426 | $4,070 | $0 | 20 29 37 38 56 65 72 66 71 77 42 | 1 | 3 | 529 | 10.5 |
| 30 | yes | - | - | 6 | 87 | $1,255,506 | $539,176 | $0 | 19 26 31 32 37 55 61 70 65 62 45 | 1 | 2 | 616 | 12.0 |
| 31 | no | 8 | - | 9 | 66 | $1,555,454 | $200,865 | $0 | 20 26 37 48 56 63 72 79 88 68 62 | 1 | 4 | 638 | 11.1 |
| 32 | yes | - | - | 11 | 85 | $1,694,106 | $583,619 | $0 | 19 33 53 56 61 61 57 65 49 45 48 | 1 | 2 | 535 | 11.2 |
| 33 | no | 10 | - | 0 | 85 | $1,172,619 | $1,793,173 | $0 | 18 24 39 43 55 70 82 85 55 52 45 | 1 | 3 | 791 | 11.7 |
| 34 | no | 9 | - | 34 | 35 | $179,789 | $2,732 | $0 | 19 26 36 56 71 51 44 40 37 38 36 | 1 | 2 | 463 | 10.9 |
| 35 | no | 6 | - | 53 | 20 | $33,192 | $3,404 | $0 | 18 27 34 39 40 43 46 54 59 56 49 | 2 | 3 | 247 | 10.5 |
| 36 | yes | - | - | 0 | 88 | $992,241 | $1,369,033 | $0 | 19 23 33 52 61 72 65 53 61 48 47 | 1 | 3 | 782 | 10.6 |
| 37 | no | 6 | - | 0 | 88 | $89,765 | $1,191,396 | $0 | 16 27 39 59 75 66 67 61 61 45 39 | 1 | 3 | 686 | 11.4 |
| 38 | yes | - | - | 46 | 48 | $192,853 | $3,372 | $0 | 19 29 37 42 50 65 63 48 42 43 38 | 1 | 2 | 638 | 11.5 |
| 39 | yes | - | - | 4 | 82 | $926,355 | $420,885 | $0 | 19 23 32 37 40 46 63 57 63 69 56 | 1 | 3 | 664 | 11.8 |
| 40 | yes | - | - | 0 | 89 | $1,236,407 | $695,510 | $0 | 17 28 39 56 65 71 69 72 52 43 40 | 1 | 3 | 502 | 11.1 |

## launderer

| Seed | Survived | Captured | Deposed | Insolvent months | Members | Revenue | Dirty | Clean | Heat by year | First case | Plazas | Named | Events/yr |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | yes | - | - | 0 | 24 | $49,877 | $145,448 | $1,918,859 | 7 13 14 21 19 19 19 18 21 16 17 | 2 | 1 | 53 | 0.0 |
| 2 | yes | - | - | 0 | 24 | $93,955 | $183,954 | $1,783,111 | 6 10 11 13 24 20 28 26 26 20 18 | 2 | 1 | 32 | 0.0 |
| 3 | no | 9 | - | 0 | 18 | $15,627 | $235,504 | $4,827,869 | 7 10 14 25 24 25 20 24 28 32 25 | 4 | 1 | 20 | 0.0 |
| 4 | yes | - | - | 0 | 17 | $22,410 | $204,398 | $1,821,511 | 6 10 12 21 18 20 19 17 20 26 21 | 2 | 1 | 52 | 0.0 |
| 5 | yes | - | - | 0 | 18 | $6,195 | $219,073 | $2,425,966 | 7 10 15 22 21 18 22 20 20 31 22 | 2 | 1 | 50 | 0.0 |
| 6 | yes | - | - | 0 | 20 | $11,677 | $207,366 | $2,477,202 | 7 12 15 19 24 23 20 25 19 24 20 | 3 | 1 | 44 | 0.0 |
| 7 | yes | - | - | 26 | 9 | $29,972 | $485,043 | $1,244,956 | 6 9 13 17 24 28 25 26 25 24 20 | 2 | 1 | 28 | 0.0 |
| 8 | yes | - | - | 0 | 15 | $26,415 | $85,551 | $1,238,173 | 7 11 14 15 22 21 21 22 26 24 19 | 2 | 1 | 43 | 0.0 |
| 9 | yes | - | - | 0 | 14 | $23,220 | $89,264 | $1,082,654 | 6 10 11 15 25 23 23 29 27 30 30 | 2 | 1 | 27 | 0.0 |
| 10 | no | 8 | - | 0 | 16 | $15,568 | $156,377 | $1,521,586 | 8 11 16 29 29 31 22 | 2 | 1 | 22 | 0.0 |
| 11 | yes | - | - | 10 | 22 | $37,861 | $197,435 | $1,396,594 | 8 10 14 15 15 17 19 19 23 19 21 | 2 | 1 | 36 | 0.0 |
| 12 | yes | - | - | 0 | 19 | $50,261 | $248,075 | $2,426,524 | 10 15 28 31 29 22 27 20 19 19 24 | 2 | 1 | 29 | 0.0 |
| 13 | yes | - | - | 0 | 22 | $47,422 | $272,643 | $4,387,139 | 7 10 12 16 17 22 21 21 20 24 20 | 3 | 1 | 64 | 0.0 |
| 14 | yes | - | - | 0 | 10 | $29,624 | $293,988 | $3,364,549 | 7 18 21 28 29 28 28 31 32 32 29 | 2 | 1 | 14 | 0.0 |
| 15 | yes | - | - | 0 | 9 | $0 | $286,220 | $4,293,060 | 8 15 17 25 21 29 34 28 28 29 23 | 2 | 1 | 26 | 0.0 |
| 16 | yes | - | - | 0 | 15 | $9,539 | $200,334 | $2,054,739 | 9 10 12 21 21 23 21 21 29 30 26 | 2 | 1 | 29 | 0.0 |
| 17 | yes | - | - | 2 | 17 | $51,591 | $1,850 | $804,849 | 7 10 15 22 20 25 25 24 25 22 20 | 3 | 1 | 30 | 0.0 |
| 18 | yes | - | - | 0 | 18 | $18,265 | $224,229 | $3,903,692 | 8 10 12 14 19 20 18 20 20 28 28 | 2 | 1 | 60 | 0.0 |
| 19 | yes | - | - | 0 | 20 | $21,713 | $155,474 | $1,817,600 | 6 11 13 14 20 20 19 21 32 21 23 | 3 | 1 | 29 | 0.0 |
| 20 | yes | - | - | 0 | 24 | $61,459 | $388,300 | $5,204,220 | 8 9 12 15 17 18 21 24 23 21 23 | 2 | 1 | 54 | 0.0 |
| 21 | yes | - | - | 5 | 7 | $26,451 | $3,162 | $400,067 | 6 10 13 15 17 20 20 20 20 29 25 | 4 | 1 | 0 | 0.0 |
| 22 | yes | - | - | 42 | 4 | $21,692 | $2,079 | $743,619 | 7 11 14 16 20 20 19 19 26 25 19 | 2 | 1 | 0 | 0.0 |
| 23 | yes | - | - | 23 | 4 | $90,566 | $318,092 | $353,620 | 7 15 22 31 30 28 30 31 24 19 19 | 2 | 1 | 16 | 0.0 |
| 24 | yes | - | - | 0 | 19 | $23,046 | $343,606 | $4,846,073 | 8 11 17 19 20 22 22 21 21 27 30 | 2 | 1 | 66 | 0.0 |
| 25 | yes | - | - | 0 | 20 | $56,733 | $183,819 | $1,441,667 | 7 11 16 17 42 34 37 29 27 19 16 | 2 | 1 | 20 | 0.0 |
| 26 | yes | - | - | 67 | 10 | $17,767 | $3,809 | $364,247 | 7 11 17 27 26 26 26 27 32 37 29 | 2 | 1 | 22 | 0.0 |
| 27 | yes | - | - | 0 | 9 | $34,713 | $187,726 | $1,847,864 | 7 11 15 20 29 30 28 32 32 34 35 | 2 | 1 | 21 | 0.0 |
| 28 | yes | - | - | 0 | 5 | $15,879 | $176,164 | $2,171,209 | 7 18 21 23 23 30 30 30 32 23 25 | 2 | 1 | 16 | 0.0 |
| 29 | yes | - | - | 0 | 7 | $17,414 | $84,875 | $576,038 | 6 10 16 24 25 26 28 30 33 38 32 | 2 | 1 | 16 | 0.0 |
| 30 | yes | - | - | 0 | 21 | $43,211 | $147,620 | $1,611,001 | 9 10 18 28 25 28 23 18 20 17 21 | 2 | 1 | 15 | 0.0 |
| 31 | yes | - | - | 0 | 6 | $0 | $161,084 | $1,773,602 | 7 10 14 26 29 28 29 37 29 31 24 | 3 | 1 | 31 | 0.0 |
| 32 | yes | - | - | 18 | 6 | $0 | $746,540 | $1,016,257 | 7 13 21 18 24 15 12 9 8 9 8 | 2 | 1 | 31 | 0.0 |
| 33 | yes | - | - | 0 | 9 | $12,862 | $328,784 | $4,735,667 | 8 12 16 23 36 32 38 36 37 36 42 | 2 | 1 | 11 | 0.0 |
| 34 | yes | - | - | 0 | 23 | $72,729 | $138,758 | $1,709,909 | 7 11 11 15 15 15 24 21 19 21 19 | 4 | 1 | 64 | 0.0 |
| 35 | yes | - | - | 19 | 7 | $53,068 | $2,210 | $762,658 | 7 10 12 15 17 20 20 20 20 19 16 | 3 | 1 | 0 | 0.0 |
| 36 | yes | - | - | 0 | 11 | $17,805 | $189,967 | $2,400,311 | 7 13 15 20 20 30 31 28 37 27 22 | 2 | 1 | 32 | 0.0 |
| 37 | yes | - | - | 0 | 22 | $34,537 | $281,107 | $4,749,423 | 8 12 17 22 21 27 27 24 20 23 23 | 3 | 1 | 16 | 0.0 |
| 38 | yes | - | - | 0 | 24 | $121,908 | $170,171 | $1,782,989 | 7 12 16 16 16 20 30 25 21 19 19 | 3 | 1 | 55 | 0.0 |
| 39 | yes | - | - | 0 | 23 | $65,218 | $171,799 | $1,787,130 | 6 8 18 17 21 23 19 22 19 21 19 | 3 | 1 | 48 | 0.0 |
| 40 | yes | - | - | 0 | 23 | $57,927 | $364,536 | $5,027,051 | 8 9 15 17 19 28 25 22 21 21 23 | 3 | 1 | 37 | 0.0 |

## launderer/events-on

| Seed | Survived | Captured | Deposed | Insolvent months | Members | Revenue | Dirty | Clean | Heat by year | First case | Plazas | Named | Events/yr |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | yes | - | - | 0 | 24 | $49,877 | $145,448 | $1,918,859 | 7 13 14 21 19 19 19 18 21 16 17 | 2 | 1 | 53 | 8.9 |
| 2 | yes | - | - | 0 | 24 | $93,955 | $183,954 | $1,783,111 | 6 10 11 13 24 20 28 26 26 20 18 | 2 | 1 | 32 | 7.2 |
| 3 | no | 9 | - | 0 | 18 | $15,627 | $235,504 | $4,827,869 | 7 10 14 25 24 25 20 24 28 32 25 | 4 | 1 | 20 | 8.0 |
| 4 | yes | - | - | 0 | 17 | $22,410 | $204,398 | $1,821,511 | 6 10 12 21 18 20 19 17 20 26 21 | 2 | 1 | 52 | 7.5 |
| 5 | yes | - | - | 0 | 18 | $6,195 | $219,073 | $2,425,966 | 7 10 15 22 21 18 22 20 20 31 22 | 2 | 1 | 50 | 7.5 |
| 6 | yes | - | - | 0 | 20 | $11,677 | $207,366 | $2,477,202 | 7 12 15 19 24 23 20 25 19 24 20 | 3 | 1 | 44 | 7.9 |
| 7 | yes | - | - | 26 | 9 | $29,972 | $485,043 | $1,244,956 | 6 9 13 17 24 28 25 26 25 24 20 | 2 | 1 | 28 | 7.2 |
| 8 | yes | - | - | 0 | 15 | $26,415 | $85,551 | $1,238,173 | 7 11 14 15 22 21 21 22 26 24 19 | 2 | 1 | 43 | 8.1 |
| 9 | yes | - | - | 0 | 14 | $23,220 | $89,264 | $1,082,654 | 6 10 11 15 25 23 23 29 27 30 30 | 2 | 1 | 27 | 5.9 |
| 10 | no | 8 | - | 0 | 16 | $15,568 | $156,377 | $1,521,586 | 8 11 16 29 29 31 22 | 2 | 1 | 22 | 8.3 |
| 11 | yes | - | - | 10 | 22 | $37,861 | $197,431 | $1,396,594 | 8 10 14 15 15 17 19 19 23 19 21 | 2 | 1 | 36 | 8.0 |
| 12 | yes | - | - | 0 | 19 | $50,261 | $248,075 | $2,426,524 | 10 15 28 31 29 22 27 20 19 19 24 | 2 | 1 | 29 | 7.6 |
| 13 | yes | - | - | 0 | 22 | $47,422 | $272,643 | $4,387,139 | 7 10 12 16 17 22 21 21 20 24 20 | 3 | 1 | 64 | 8.5 |
| 14 | yes | - | - | 0 | 10 | $29,624 | $293,988 | $3,364,549 | 7 18 21 28 29 28 28 31 32 32 29 | 2 | 1 | 14 | 6.2 |
| 15 | yes | - | - | 0 | 9 | $0 | $286,131 | $4,293,060 | 8 15 17 25 21 29 34 28 28 29 23 | 2 | 1 | 26 | 7.0 |
| 16 | yes | - | - | 0 | 15 | $9,539 | $200,334 | $2,054,739 | 9 10 12 21 21 23 21 21 29 30 26 | 2 | 1 | 29 | 7.1 |
| 17 | yes | - | - | 2 | 17 | $51,591 | $1,850 | $804,849 | 7 10 15 22 20 25 25 24 25 22 20 | 3 | 1 | 30 | 8.3 |
| 18 | yes | - | - | 0 | 18 | $18,265 | $224,229 | $3,903,692 | 8 10 12 14 19 20 18 20 20 28 28 | 2 | 1 | 60 | 8.4 |
| 19 | yes | - | - | 0 | 20 | $21,713 | $155,474 | $1,817,600 | 6 11 13 14 20 20 19 21 32 21 23 | 3 | 1 | 29 | 7.5 |
| 20 | yes | - | - | 0 | 24 | $61,459 | $388,300 | $5,204,220 | 8 9 12 15 17 18 21 24 23 21 23 | 2 | 1 | 54 | 8.1 |
| 21 | yes | - | - | 5 | 7 | $26,451 | $3,162 | $400,067 | 6 10 13 15 17 20 20 20 20 29 25 | 4 | 1 | 0 | 5.5 |
| 22 | yes | - | - | 42 | 4 | $21,692 | $2,079 | $743,619 | 7 11 14 16 20 20 19 19 26 25 19 | 2 | 1 | 0 | 6.8 |
| 23 | yes | - | - | 23 | 4 | $90,566 | $318,085 | $353,620 | 7 15 22 31 30 28 30 31 24 19 19 | 2 | 1 | 16 | 7.2 |
| 24 | yes | - | - | 0 | 19 | $23,046 | $343,606 | $4,846,073 | 8 11 17 19 20 22 22 21 21 27 30 | 2 | 1 | 66 | 9.6 |
| 25 | yes | - | - | 0 | 20 | $56,733 | $183,819 | $1,441,667 | 7 11 16 17 42 34 37 29 27 19 16 | 2 | 1 | 20 | 8.2 |
| 26 | yes | - | - | 67 | 10 | $17,767 | $3,809 | $364,247 | 7 11 17 27 26 26 26 27 32 37 29 | 2 | 1 | 22 | 7.4 |
| 27 | yes | - | - | 0 | 9 | $34,713 | $187,726 | $1,847,864 | 7 11 15 20 29 30 28 32 32 34 35 | 2 | 1 | 21 | 7.8 |
| 28 | yes | - | - | 0 | 5 | $15,879 | $176,164 | $2,171,209 | 7 18 21 23 23 30 30 30 32 23 25 | 2 | 1 | 16 | 7.3 |
| 29 | yes | - | - | 0 | 7 | $17,414 | $84,875 | $576,038 | 6 10 16 24 25 26 28 30 33 38 32 | 2 | 1 | 16 | 7.1 |
| 30 | yes | - | - | 0 | 21 | $43,211 | $147,620 | $1,611,001 | 9 10 18 28 25 28 23 18 20 17 21 | 2 | 1 | 15 | 8.0 |
| 31 | yes | - | - | 0 | 6 | $0 | $161,084 | $1,773,602 | 7 10 14 26 29 28 29 37 29 31 24 | 3 | 1 | 31 | 7.6 |
| 32 | yes | - | - | 18 | 6 | $0 | $746,510 | $1,016,257 | 7 13 21 18 24 15 12 9 8 9 8 | 2 | 1 | 31 | 6.8 |
| 33 | yes | - | - | 0 | 9 | $12,862 | $328,784 | $4,735,667 | 8 12 16 23 36 32 38 36 37 36 42 | 2 | 1 | 11 | 5.5 |
| 34 | yes | - | - | 0 | 23 | $72,729 | $138,758 | $1,709,909 | 7 11 11 15 15 15 24 21 19 21 19 | 4 | 1 | 64 | 8.0 |
| 35 | yes | - | - | 19 | 7 | $53,068 | $2,210 | $762,658 | 7 10 12 15 17 20 20 20 20 19 16 | 3 | 1 | 0 | 7.5 |
| 36 | yes | - | - | 0 | 11 | $17,805 | $189,967 | $2,400,311 | 7 13 15 20 20 30 31 28 37 27 22 | 2 | 1 | 32 | 7.8 |
| 37 | yes | - | - | 0 | 22 | $34,537 | $281,107 | $4,749,423 | 8 12 17 22 21 27 27 24 20 23 23 | 3 | 1 | 16 | 7.5 |
| 38 | yes | - | - | 0 | 24 | $121,908 | $170,171 | $1,782,989 | 7 12 16 16 16 20 30 25 21 19 19 | 3 | 1 | 55 | 8.5 |
| 39 | yes | - | - | 0 | 23 | $65,218 | $171,799 | $1,787,130 | 6 8 18 17 21 23 19 22 19 21 19 | 3 | 1 | 48 | 8.8 |
| 40 | yes | - | - | 0 | 23 | $57,927 | $364,536 | $5,027,051 | 8 9 15 17 19 28 25 22 21 21 23 | 3 | 1 | 37 | 7.5 |

## warlord

| Seed | Survived | Captured | Deposed | Insolvent months | Members | Revenue | Dirty | Clean | Heat by year | First case | Plazas | Named | Events/yr |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | no | 8 | - | 0 | 80 | $910,404 | $282,727 | $0 | 19 25 31 38 48 66 46 | 1 | 2 | 403 | 0.0 |
| 2 | yes | - | - | 34 | 28 | $764,397 | $18,525 | $0 | 19 28 30 67 63 63 71 68 69 42 49 | 1 | 2 | 480 | 0.0 |
| 3 | yes | - | - | 0 | 87 | $593,791 | $2,589,260 | $0 | 17 29 61 79 75 72 70 68 59 57 45 | 1 | 2 | 838 | 0.0 |
| 4 | yes | - | - | 0 | 88 | $656,645 | $714,839 | $0 | 18 29 38 55 58 66 71 68 68 52 50 | 1 | 4 | 581 | 0.0 |
| 5 | yes | - | - | 0 | 88 | $84,702 | $694,506 | $0 | 20 22 36 46 57 71 66 77 60 45 44 | 1 | 3 | 672 | 0.0 |
| 6 | yes | - | - | 0 | 79 | $1,679,357 | $264,905 | $0 | 18 27 53 48 68 77 76 71 75 56 47 | 1 | 3 | 919 | 0.0 |
| 7 | no | 10 | - | 26 | 42 | $1,038,485 | $35,958 | $0 | 18 22 51 55 56 59 64 57 51 | 1 | 2 | 475 | 0.0 |
| 8 | no | 11 | - | 30 | 53 | $324,317 | $5,304 | $0 | 20 28 33 34 41 46 59 73 76 66 | 1 | 3 | 455 | 0.0 |
| 9 | yes | - | - | 3 | 61 | $1,682,773 | $14,316 | $0 | 19 29 34 39 45 57 71 82 87 49 49 | 1 | 2 | 657 | 0.0 |
| 10 | yes | - | - | 0 | 88 | $973,372 | $832,567 | $0 | 19 33 58 75 65 51 48 43 45 46 45 | 1 | 2 | 883 | 0.0 |
| 11 | yes | - | - | 0 | 89 | $1,043,745 | $769,471 | $0 | 18 31 56 48 52 65 60 51 43 44 43 | 1 | 2 | 712 | 0.0 |
| 12 | yes | - | - | 0 | 90 | $87,744 | $501,132 | $0 | 19 25 41 49 52 61 68 75 58 57 49 | 1 | 3 | 738 | 0.0 |
| 13 | yes | - | - | 0 | 88 | $628,653 | $1,948,741 | $0 | 17 36 50 74 82 80 76 49 45 45 43 | 1 | 3 | 797 | 0.0 |
| 14 | no | 8 | - | 0 | 89 | $460,267 | $1,460,477 | $0 | 16 30 35 51 64 77 82 56 55 52 52 | 1 | 3 | 885 | 0.0 |
| 15 | yes | - | - | 0 | 90 | $1,321,569 | $1,459,565 | $0 | 16 35 47 62 63 78 65 49 48 46 47 | 1 | 3 | 715 | 0.0 |
| 16 | no | 8 | - | 31 | 53 | $58,622 | $2,742 | $0 | 18 24 34 45 56 64 66 54 43 43 39 | 1 | 2 | 625 | 0.0 |
| 17 | yes | - | - | 6 | 77 | $1,068,469 | $230,785 | $0 | 15 28 30 52 53 55 61 74 69 59 50 | 2 | 3 | 488 | 0.0 |
| 18 | yes | - | - | 0 | 80 | $1,259,914 | $1,213,664 | $0 | 19 26 38 50 61 68 71 73 66 68 61 | 1 | 3 | 772 | 0.0 |
| 19 | yes | - | - | 4 | 87 | $1,437,191 | $493,962 | $0 | 21 36 36 49 64 66 80 68 75 71 48 | 1 | 3 | 636 | 0.0 |
| 20 | no | 9 | - | 0 | 82 | $96,180 | $795,027 | $0 | 17 23 50 50 66 72 71 53 52 49 49 | 1 | 3 | 746 | 0.0 |
| 21 | no | 5 | - | 85 | 0 | $0 | $627 | $0 | 21 32 43 59 37 30 24 23 9 10 10 | 1 | 1 | 0 | 0.0 |
| 22 | no | 7 | - | 63 | 1 | $11,697 | $2,492 | $0 | 20 27 32 42 21 25 | 2 | 1 | 0 | 0.0 |
| 23 | yes | - | - | 32 | 2 | $0 | $56 | $0 | 15 26 35 27 15 8 5 5 6 7 7 | 2 | 0 | 0 | 0.0 |
| 24 | yes | - | - | 0 | 90 | $1,018,058 | $1,891,613 | $0 | 17 20 53 75 73 68 77 92 68 50 47 | 1 | 3 | 671 | 0.0 |
| 25 | yes | - | - | 0 | 88 | $67,028 | $198,281 | $0 | 19 24 32 42 55 67 72 68 56 52 40 | 1 | 1 | 761 | 0.0 |
| 26 | no | 7 | - | 5 | 67 | $1,821,732 | $67,402 | $0 | 17 29 33 40 44 59 65 67 | 1 | 3 | 398 | 0.0 |
| 27 | yes | - | - | 2 | 85 | $1,086,403 | $945,306 | $0 | 19 22 41 42 57 64 63 71 73 67 59 | 1 | 4 | 468 | 0.0 |
| 28 | no | 8 | - | 0 | 83 | $529,869 | $466,356 | $0 | 18 26 32 47 51 52 65 72 79 58 45 | 1 | 2 | 768 | 0.0 |
| 29 | yes | - | - | 4 | 69 | $1,364,557 | $428,166 | $0 | 20 29 37 43 68 66 67 65 68 71 52 | 1 | 3 | 490 | 0.0 |
| 30 | no | 11 | - | 19 | 57 | $1,490,088 | $281,337 | $0 | 19 26 31 32 56 56 58 62 71 73 65 | 1 | 2 | 710 | 0.0 |
| 31 | no | 8 | - | 31 | 60 | $368,825 | $4,234 | $0 | 20 26 37 48 56 63 72 79 90 65 59 | 1 | 4 | 580 | 0.0 |
| 32 | no | 9 | - | 19 | 55 | $1,456,263 | $545,107 | $0 | 19 33 53 56 61 61 57 64 50 47 51 | 1 | 2 | 471 | 0.0 |
| 33 | no | 10 | - | 0 | 85 | $591,922 | $1,673,508 | $0 | 18 24 39 43 55 71 83 84 65 53 48 | 1 | 3 | 854 | 0.0 |
| 34 | no | 9 | - | 28 | 38 | $205,670 | $3,727 | $0 | 19 26 36 56 71 51 44 40 37 39 37 | 1 | 2 | 472 | 0.0 |
| 35 | no | 6 | - | 53 | 20 | $33,192 | $3,404 | $0 | 18 27 34 39 40 43 46 54 59 56 49 | 2 | 3 | 247 | 0.0 |
| 36 | yes | - | - | 0 | 86 | $684,758 | $638,912 | $0 | 19 23 44 53 60 77 69 67 60 47 46 | 1 | 3 | 797 | 0.0 |
| 37 | no | 9 | - | 0 | 87 | $675,452 | $820,780 | $0 | 16 27 52 56 72 79 82 64 62 66 43 | 1 | 3 | 882 | 0.0 |
| 38 | no | 10 | - | 29 | 60 | $704,024 | $4,086 | $0 | 19 29 37 42 50 65 65 61 43 | 1 | 2 | 618 | 0.0 |
| 39 | yes | - | - | 4 | 88 | $1,312,962 | $400,049 | $0 | 19 23 32 37 41 48 63 62 66 74 58 | 1 | 3 | 676 | 0.0 |
| 40 | yes | - | - | 0 | 88 | $638,029 | $1,362,449 | $0 | 17 28 40 56 65 72 69 78 73 57 42 | 1 | 3 | 532 | 0.0 |

## warlord/events-on

| Seed | Survived | Captured | Deposed | Insolvent months | Members | Revenue | Dirty | Clean | Heat by year | First case | Plazas | Named | Events/yr |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | no | 8 | - | 0 | 80 | $910,404 | $282,696 | $0 | 19 25 31 38 48 66 46 | 1 | 2 | 403 | 9.7 |
| 2 | yes | - | - | 34 | 28 | $764,397 | $18,525 | $0 | 19 28 30 67 63 63 71 68 69 42 49 | 1 | 2 | 480 | 10.4 |
| 3 | yes | - | - | 0 | 87 | $593,791 | $2,589,260 | $0 | 17 29 61 79 75 72 70 68 59 57 45 | 1 | 2 | 838 | 11.5 |
| 4 | yes | - | - | 0 | 88 | $656,645 | $714,839 | $0 | 18 29 38 55 58 66 71 68 68 52 50 | 1 | 4 | 581 | 9.9 |
| 5 | yes | - | - | 0 | 88 | $84,702 | $694,504 | $0 | 20 22 36 46 57 71 66 77 60 45 44 | 1 | 3 | 672 | 10.5 |
| 6 | yes | - | - | 0 | 79 | $1,679,357 | $264,905 | $0 | 18 27 53 48 68 77 76 71 75 56 47 | 1 | 3 | 919 | 10.7 |
| 7 | no | 10 | - | 26 | 42 | $1,038,485 | $35,958 | $0 | 18 22 51 55 56 59 64 57 51 | 1 | 2 | 475 | 10.8 |
| 8 | no | 11 | - | 30 | 53 | $324,317 | $5,304 | $0 | 20 28 33 34 41 46 59 73 76 66 | 1 | 3 | 455 | 10.4 |
| 9 | yes | - | - | 3 | 61 | $1,682,773 | $14,316 | $0 | 19 29 34 39 45 57 71 82 87 49 49 | 1 | 2 | 657 | 11.0 |
| 10 | yes | - | - | 0 | 88 | $973,372 | $832,566 | $0 | 19 33 58 75 65 51 48 43 45 46 45 | 1 | 2 | 883 | 11.4 |
| 11 | yes | - | - | 0 | 89 | $1,043,745 | $769,471 | $0 | 18 31 56 48 52 65 60 51 43 44 43 | 1 | 2 | 712 | 10.7 |
| 12 | yes | - | - | 0 | 90 | $87,744 | $501,132 | $0 | 19 25 41 49 52 61 68 75 58 57 49 | 1 | 3 | 738 | 10.3 |
| 13 | yes | - | - | 0 | 88 | $628,653 | $1,948,741 | $0 | 17 36 50 74 82 80 76 49 45 45 43 | 1 | 3 | 797 | 12.8 |
| 14 | no | 8 | - | 0 | 89 | $460,267 | $1,460,477 | $0 | 16 30 35 51 64 77 82 56 55 52 52 | 1 | 3 | 885 | 10.6 |
| 15 | yes | - | - | 0 | 90 | $1,364,266 | $1,449,494 | $0 | 16 35 47 62 63 78 65 49 48 46 47 | 1 | 3 | 715 | 11.9 |
| 16 | no | 8 | - | 31 | 53 | $58,622 | $2,740 | $0 | 18 24 34 45 56 64 66 54 43 43 39 | 1 | 2 | 625 | 10.1 |
| 17 | yes | - | - | 6 | 77 | $1,068,469 | $230,785 | $0 | 15 28 30 52 53 55 61 74 69 59 50 | 2 | 3 | 488 | 11.5 |
| 18 | yes | - | - | 0 | 80 | $1,259,914 | $1,213,664 | $0 | 19 26 38 50 61 68 71 73 66 68 61 | 1 | 3 | 772 | 10.7 |
| 19 | yes | - | - | 4 | 87 | $1,437,191 | $493,962 | $0 | 21 36 36 49 64 66 80 68 75 71 48 | 1 | 3 | 636 | 10.5 |
| 20 | no | 9 | - | 0 | 82 | $96,180 | $795,027 | $0 | 17 23 50 50 66 72 71 53 52 49 49 | 1 | 3 | 746 | 11.1 |
| 21 | no | 5 | - | 85 | 0 | $0 | $627 | $0 | 21 32 43 59 37 30 24 23 9 10 10 | 1 | 1 | 0 | 5.9 |
| 22 | no | 7 | - | 63 | 1 | $11,697 | $2,492 | $0 | 20 27 32 42 21 25 | 2 | 1 | 0 | 8.5 |
| 23 | yes | - | - | 32 | 2 | $0 | $56 | $0 | 15 26 35 27 15 8 5 5 6 7 7 | 2 | 0 | 0 | 6.0 |
| 24 | yes | - | - | 0 | 90 | $1,018,058 | $1,891,613 | $0 | 17 20 53 75 73 68 77 92 68 50 47 | 1 | 3 | 671 | 12.3 |
| 25 | yes | - | - | 0 | 88 | $67,028 | $198,281 | $0 | 19 24 32 42 55 67 72 68 56 52 40 | 1 | 1 | 761 | 12.0 |
| 26 | no | 7 | - | 5 | 67 | $1,821,732 | $67,402 | $0 | 17 29 33 40 44 59 65 67 | 1 | 3 | 398 | 10.7 |
| 27 | yes | - | - | 2 | 85 | $1,086,403 | $945,306 | $0 | 19 22 41 42 57 64 63 71 73 67 59 | 1 | 4 | 468 | 10.5 |
| 28 | no | 8 | - | 0 | 83 | $529,869 | $466,356 | $0 | 18 26 32 47 51 52 65 72 79 58 45 | 1 | 2 | 768 | 10.7 |
| 29 | yes | - | - | 4 | 69 | $1,364,557 | $428,166 | $0 | 20 29 37 43 68 66 67 65 68 71 52 | 1 | 3 | 490 | 10.5 |
| 30 | no | 11 | - | 19 | 57 | $1,490,088 | $281,337 | $0 | 19 26 31 32 56 56 58 62 71 73 65 | 1 | 2 | 710 | 12.0 |
| 31 | no | 8 | - | 31 | 60 | $368,825 | $4,234 | $0 | 20 26 37 48 56 63 72 79 90 65 59 | 1 | 4 | 580 | 11.0 |
| 32 | no | 9 | - | 19 | 55 | $1,456,263 | $545,104 | $0 | 19 33 53 56 61 61 57 64 50 47 51 | 1 | 2 | 471 | 11.3 |
| 33 | no | 10 | - | 0 | 82 | $446,990 | $1,612,042 | $0 | 18 24 39 43 56 70 81 85 55 52 45 | 1 | 3 | 778 | 11.6 |
| 34 | no | 9 | - | 34 | 35 | $179,789 | $2,732 | $0 | 19 26 36 56 71 51 44 40 37 38 36 | 1 | 2 | 463 | 10.9 |
| 35 | no | 6 | - | 53 | 20 | $33,192 | $3,404 | $0 | 18 27 34 39 40 43 46 54 59 56 49 | 2 | 3 | 247 | 10.5 |
| 36 | yes | - | - | 0 | 86 | $684,758 | $638,912 | $0 | 19 23 44 53 60 77 69 67 60 47 46 | 1 | 3 | 797 | 10.8 |
| 37 | no | 9 | - | 0 | 88 | $676,675 | $820,743 | $0 | 16 27 52 56 72 79 82 64 62 66 43 | 1 | 3 | 882 | 11.5 |
| 38 | no | 10 | - | 29 | 60 | $704,024 | $4,086 | $0 | 19 29 37 42 50 65 65 61 43 | 1 | 2 | 618 | 11.6 |
| 39 | yes | - | - | 4 | 88 | $1,312,962 | $400,049 | $0 | 19 23 32 37 41 48 63 62 66 74 58 | 1 | 3 | 676 | 11.7 |
| 40 | yes | - | - | 0 | 88 | $638,029 | $1,362,449 | $0 | 17 28 40 56 65 72 69 78 73 57 42 | 1 | 3 | 532 | 11.3 |

## importer

| Seed | Survived | Captured | Deposed | Insolvent months | Members | Revenue | Dirty | Clean | Heat by year | First case | Plazas | Named | Events/yr |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | yes | - | - | 0 | 37 | $1,154,985 | $666,299 | $0 | 11 18 31 42 44 42 45 43 45 42 40 | 1 | 3 | 562 | 0.0 |
| 2 | yes | - | - | 0 | 41 | $1,097,761 | $578,817 | $0 | 11 14 23 33 37 39 36 34 39 37 38 | 1 | 2 | 503 | 0.0 |
| 3 | yes | - | - | 0 | 46 | $1,335,783 | $2,403,737 | $0 | 10 15 29 35 38 42 39 43 45 42 40 | 1 | 3 | 587 | 0.0 |
| 4 | yes | - | - | 0 | 37 | $1,346,967 | $1,727,693 | $0 | 10 19 19 33 40 44 46 47 47 44 49 | 1 | 3 | 596 | 0.0 |
| 5 | yes | - | - | 0 | 45 | $1,657,841 | $1,110,500 | $0 | 11 15 33 36 44 43 50 42 43 39 37 | 1 | 3 | 583 | 0.0 |
| 6 | yes | - | - | 0 | 43 | $1,455,081 | $1,452,741 | $0 | 11 16 36 39 46 48 50 40 38 37 43 | 1 | 3 | 599 | 0.0 |
| 7 | yes | - | - | 0 | 32 | $1,344,194 | $377,791 | $0 | 10 18 19 35 36 45 42 47 49 38 37 | 2 | 2 | 525 | 0.0 |
| 8 | yes | - | - | 0 | 46 | $683,147 | $394,158 | $0 | 10 19 22 26 39 46 45 49 48 44 41 | 1 | 3 | 479 | 0.0 |
| 9 | yes | - | - | 0 | 38 | $1,406,528 | $489,941 | $0 | 10 19 27 35 41 43 45 39 37 40 39 | 2 | 3 | 552 | 0.0 |
| 10 | yes | - | - | 0 | 51 | $939,975 | $1,588,227 | $0 | 11 15 22 36 38 44 44 40 36 39 40 | 1 | 3 | 557 | 0.0 |
| 11 | yes | - | - | 0 | 47 | $1,475,752 | $940,269 | $0 | 11 17 30 35 36 38 42 38 40 39 38 | 1 | 3 | 557 | 0.0 |
| 12 | yes | - | - | 0 | 45 | $1,279,557 | $640,718 | $0 | 11 19 39 42 45 45 43 48 47 47 47 | 1 | 3 | 618 | 0.0 |
| 13 | yes | - | - | 0 | 39 | $1,178,026 | $931,501 | $0 | 12 24 30 46 41 38 43 38 41 39 39 | 1 | 3 | 637 | 0.0 |
| 14 | yes | - | - | 0 | 43 | $1,502,739 | $1,607,557 | $0 | 11 19 35 43 41 48 49 42 45 43 45 | 2 | 3 | 625 | 0.0 |
| 15 | yes | - | - | 0 | 41 | $1,960,906 | $1,705,319 | $0 | 11 26 37 41 41 46 41 50 49 46 47 | 1 | 3 | 752 | 0.0 |
| 16 | yes | - | - | 0 | 40 | $1,394,736 | $261,965 | $0 | 11 19 32 46 34 39 38 37 39 38 41 | 1 | 2 | 637 | 0.0 |
| 17 | yes | - | - | 0 | 44 | $1,748,154 | $535,899 | $0 | 10 19 22 27 33 38 40 36 40 41 35 | 1 | 3 | 486 | 0.0 |
| 18 | yes | - | - | 0 | 41 | $1,036,154 | $1,523,723 | $0 | 11 14 23 46 45 47 45 46 44 38 43 | 1 | 3 | 556 | 0.0 |
| 19 | yes | - | - | 0 | 47 | $1,721,352 | $978,428 | $0 | 11 22 24 31 34 40 46 49 44 44 47 | 1 | 3 | 470 | 0.0 |
| 20 | yes | - | - | 0 | 50 | $967,705 | $1,316,890 | $0 | 11 19 30 35 40 45 50 48 49 52 50 | 2 | 3 | 587 | 0.0 |
| 21 | yes | - | - | 107 | 2 | $19,931 | $1,968 | $0 | 10 12 9 8 7 6 5 7 10 12 12 | 1 | 1 | 0 | 0.0 |
| 22 | yes | - | - | 102 | 1 | $19,867 | $4,007 | $0 | 9 12 15 12 13 10 7 7 8 8 7 | 2 | 1 | 0 | 0.0 |
| 23 | yes | - | - | 38 | 20 | $0 | $2 | $0 | 11 20 25 20 18 23 19 19 18 13 13 | 1 | 0 | 52 | 0.0 |
| 24 | yes | - | - | 0 | 55 | $817,293 | $1,787,004 | $0 | 11 20 31 33 39 38 36 45 42 41 43 | 1 | 3 | 589 | 0.0 |
| 25 | yes | - | - | 0 | 43 | $953,044 | $848,480 | $0 | 11 14 19 29 41 38 39 40 38 40 40 | 1 | 3 | 526 | 0.0 |
| 26 | yes | - | - | 1 | 38 | $909,207 | $268,097 | $0 | 10 18 22 28 37 46 43 46 49 44 48 | 2 | 3 | 457 | 0.0 |
| 27 | no | 8 | - | 0 | 16 | $1,528,499 | $1,056,912 | $0 | 11 16 30 36 44 43 44 46 50 54 42 | 1 | 3 | 510 | 0.0 |
| 28 | no | 11 | - | 0 | 44 | $1,662,245 | $718,142 | $0 | 11 21 34 44 48 48 48 41 40 35 37 | 1 | 2 | 595 | 0.0 |
| 29 | no | 11 | - | 0 | 27 | $489,210 | $857,446 | $0 | 11 20 26 32 44 46 47 44 49 55 40 | 1 | 3 | 504 | 0.0 |
| 30 | yes | - | - | 0 | 42 | $1,413,673 | $530,360 | $0 | 11 19 27 32 41 46 44 41 45 42 40 | 1 | 3 | 525 | 0.0 |
| 31 | yes | - | - | 0 | 38 | $857,951 | $1,172,841 | $0 | 11 18 27 40 44 43 46 50 41 43 44 | 1 | 4 | 621 | 0.0 |
| 32 | yes | - | - | 0 | 50 | $1,468,937 | $690,224 | $0 | 11 21 32 31 40 36 35 37 37 36 38 | 1 | 3 | 508 | 0.0 |
| 33 | yes | - | - | 0 | 37 | $390,942 | $2,017,352 | $0 | 12 17 32 41 47 51 46 39 44 42 41 | 1 | 3 | 533 | 0.0 |
| 34 | no | 9 | - | 0 | 28 | $1,584,583 | $431,358 | $0 | 11 18 24 38 45 43 43 45 40 43 39 | 1 | 2 | 552 | 0.0 |
| 35 | yes | - | - | 8 | 22 | $1,729,841 | $218,679 | $0 | 9 11 13 15 14 17 19 23 25 36 41 | 1 | 1 | 129 | 0.0 |
| 36 | yes | - | - | 0 | 43 | $1,155,755 | $1,789,101 | $0 | 11 21 28 36 36 43 44 39 41 46 43 | 1 | 3 | 625 | 0.0 |
| 37 | yes | - | - | 0 | 53 | $641,398 | $1,544,450 | $0 | 12 16 26 34 45 46 46 50 51 51 52 | 1 | 3 | 537 | 0.0 |
| 38 | yes | - | - | 0 | 33 | $1,292,005 | $272,170 | $0 | 11 17 25 35 47 46 49 47 50 50 38 | 2 | 2 | 591 | 0.0 |
| 39 | yes | - | - | 0 | 52 | $747,833 | $850,047 | $0 | 11 20 23 37 44 48 51 44 47 41 36 | 1 | 3 | 495 | 0.0 |
| 40 | yes | - | - | 0 | 43 | $1,294,498 | $2,301,816 | $0 | 10 21 35 40 47 44 42 43 44 43 43 | 1 | 3 | 654 | 0.0 |

## importer/events-on

| Seed | Survived | Captured | Deposed | Insolvent months | Members | Revenue | Dirty | Clean | Heat by year | First case | Plazas | Named | Events/yr |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | yes | - | - | 0 | 37 | $1,154,985 | $666,292 | $0 | 11 18 31 42 44 42 45 43 45 42 40 | 1 | 3 | 562 | 11.0 |
| 2 | yes | - | - | 0 | 41 | $1,097,761 | $578,817 | $0 | 11 14 23 33 37 39 36 34 39 37 38 | 1 | 2 | 503 | 10.6 |
| 3 | yes | - | - | 0 | 46 | $1,335,783 | $2,403,737 | $0 | 10 15 29 35 38 42 39 43 45 42 40 | 1 | 3 | 587 | 10.4 |
| 4 | yes | - | - | 0 | 37 | $1,346,967 | $1,727,693 | $0 | 10 19 19 33 40 44 46 47 47 44 49 | 1 | 3 | 596 | 10.0 |
| 5 | yes | - | - | 0 | 44 | $1,624,916 | $951,539 | $0 | 11 15 33 36 44 43 48 43 41 39 37 | 1 | 3 | 577 | 10.4 |
| 6 | yes | - | - | 0 | 43 | $1,455,081 | $1,452,741 | $0 | 11 16 36 39 46 48 50 40 38 37 43 | 1 | 3 | 599 | 10.6 |
| 7 | yes | - | - | 0 | 32 | $1,344,194 | $377,769 | $0 | 10 18 19 35 36 45 42 47 49 38 37 | 2 | 2 | 525 | 10.1 |
| 8 | yes | - | - | 0 | 46 | $683,147 | $394,158 | $0 | 10 19 22 26 39 46 45 49 48 44 41 | 1 | 3 | 479 | 10.4 |
| 9 | yes | - | - | 0 | 38 | $1,406,528 | $489,941 | $0 | 10 19 27 35 41 43 45 39 37 40 39 | 2 | 3 | 552 | 10.3 |
| 10 | yes | - | - | 0 | 51 | $939,975 | $1,588,203 | $0 | 11 15 22 36 38 44 44 40 36 39 40 | 1 | 3 | 557 | 11.1 |
| 11 | yes | - | - | 0 | 47 | $1,475,752 | $940,255 | $0 | 11 17 30 35 36 38 42 38 40 39 38 | 1 | 3 | 557 | 10.7 |
| 12 | yes | - | - | 0 | 45 | $1,279,557 | $640,718 | $0 | 11 19 39 42 45 45 43 48 47 47 47 | 1 | 3 | 618 | 10.4 |
| 13 | yes | - | - | 0 | 39 | $1,178,026 | $931,501 | $0 | 12 24 30 46 41 38 43 38 41 39 39 | 1 | 3 | 637 | 12.1 |
| 14 | yes | - | - | 0 | 42 | $1,502,739 | $1,620,090 | $0 | 11 19 35 43 41 48 49 42 45 43 45 | 2 | 3 | 625 | 9.8 |
| 15 | yes | - | - | 0 | 41 | $2,127,273 | $2,291,508 | $0 | 11 26 37 41 41 46 41 50 46 48 47 | 1 | 3 | 761 | 11.9 |
| 16 | yes | - | - | 0 | 40 | $1,394,736 | $261,739 | $0 | 11 19 32 46 34 39 38 37 39 38 41 | 1 | 2 | 637 | 9.8 |
| 17 | yes | - | - | 0 | 44 | $1,748,154 | $535,899 | $0 | 10 19 22 27 33 38 40 36 40 41 35 | 1 | 3 | 486 | 11.3 |
| 18 | yes | - | - | 0 | 41 | $1,036,154 | $1,523,723 | $0 | 11 14 23 46 45 47 45 46 44 38 43 | 1 | 3 | 556 | 10.4 |
| 19 | yes | - | - | 0 | 47 | $1,721,352 | $978,428 | $0 | 11 22 24 31 34 40 46 49 44 44 47 | 1 | 3 | 470 | 10.1 |
| 20 | yes | - | - | 0 | 50 | $967,705 | $1,316,890 | $0 | 11 19 30 35 40 45 50 48 49 52 50 | 2 | 3 | 587 | 10.6 |
| 21 | yes | - | - | 107 | 2 | $19,931 | $1,968 | $0 | 10 12 9 8 7 6 5 7 10 12 12 | 1 | 1 | 0 | 5.8 |
| 22 | yes | - | - | 102 | 1 | $19,867 | $4,007 | $0 | 9 12 15 12 13 10 7 7 8 8 7 | 2 | 1 | 0 | 6.6 |
| 23 | yes | - | - | 38 | 20 | $0 | $2 | $0 | 11 20 25 20 18 23 19 19 18 13 13 | 1 | 0 | 52 | 7.2 |
| 24 | yes | - | - | 0 | 55 | $817,293 | $1,787,004 | $0 | 11 20 31 33 39 38 36 45 42 41 43 | 1 | 3 | 589 | 11.7 |
| 25 | yes | - | - | 0 | 43 | $953,044 | $848,480 | $0 | 11 14 19 29 41 38 39 40 38 40 40 | 1 | 3 | 526 | 11.9 |
| 26 | yes | - | - | 1 | 38 | $909,207 | $268,097 | $0 | 10 18 22 28 37 46 43 46 49 44 48 | 2 | 3 | 457 | 11.4 |
| 27 | no | 8 | - | 0 | 16 | $1,528,499 | $1,056,912 | $0 | 11 16 30 36 44 43 44 46 50 54 42 | 1 | 3 | 510 | 10.5 |
| 28 | no | 11 | - | 0 | 44 | $1,662,245 | $718,142 | $0 | 11 21 34 44 48 48 48 41 40 35 37 | 1 | 2 | 595 | 10.0 |
| 29 | no | 11 | - | 0 | 27 | $489,210 | $857,446 | $0 | 11 20 26 32 44 46 47 44 49 55 40 | 1 | 3 | 504 | 10.0 |
| 30 | yes | - | - | 0 | 42 | $1,413,673 | $530,360 | $0 | 11 19 27 32 41 46 44 41 45 42 40 | 1 | 3 | 525 | 11.5 |
| 31 | yes | - | - | 0 | 38 | $857,951 | $1,172,841 | $0 | 11 18 27 40 44 43 46 50 41 43 44 | 1 | 4 | 621 | 10.6 |
| 32 | yes | - | - | 0 | 50 | $1,468,937 | $690,224 | $0 | 11 21 32 31 40 36 35 37 37 36 38 | 1 | 3 | 508 | 10.9 |
| 33 | yes | - | - | 0 | 37 | $390,942 | $2,017,352 | $0 | 12 17 32 41 47 51 46 39 44 42 41 | 1 | 3 | 533 | 11.3 |
| 34 | no | 9 | - | 0 | 28 | $1,584,583 | $431,356 | $0 | 11 18 24 38 45 43 43 45 40 43 39 | 1 | 2 | 552 | 10.8 |
| 35 | yes | - | - | 8 | 22 | $1,729,841 | $218,679 | $0 | 9 11 13 15 14 17 19 23 25 36 41 | 1 | 1 | 129 | 9.0 |
| 36 | yes | - | - | 0 | 43 | $1,155,755 | $1,789,101 | $0 | 11 21 28 36 36 43 44 39 41 46 43 | 1 | 3 | 625 | 11.1 |
| 37 | yes | - | - | 0 | 53 | $641,398 | $1,544,450 | $0 | 12 16 26 34 45 46 46 50 51 51 52 | 1 | 3 | 537 | 10.7 |
| 38 | yes | - | - | 0 | 33 | $1,292,005 | $272,057 | $0 | 11 17 25 35 47 46 49 47 50 50 38 | 2 | 2 | 591 | 11.3 |
| 39 | yes | - | - | 0 | 52 | $747,833 | $850,047 | $0 | 11 20 23 37 44 48 51 44 47 41 36 | 1 | 3 | 495 | 11.3 |
| 40 | yes | - | - | 0 | 43 | $1,294,498 | $2,301,816 | $0 | 10 21 35 40 47 44 42 43 44 43 43 | 1 | 3 | 654 | 10.7 |

timing: 1310 games in 1425 s on 4 jobs


## The 30-year run

commit 15446c8; seeds 1-40; 30 years (a run that names its own horizon or seeds says so)

commit 15446c8; seeds 1-40; 30 years (a run that names its own horizon or seeds says so)

## Targets

| Id | Target | Run | Reading | Verdict |
| --- | --- | --- | --- | --- |
| T-M13-1 | the generated calendar: entries by kind a game, 2026-2035 (mean, range) | cautious/30y, aggressive/30y, launderer/30y, warlord/30y, importer/30y | a game, 2026-2035, mean (range) over 40 seeds: analytics_era 1.0 (0-1); asset_tracing_era 1.0 (0-1); enforcement_surge 1.7 (1-2); legalisation_debate (failed) 1.7 (0-3); legalisation_debate (passed) 1.1 (0-3); network_takedown 1.1 (0-2); precursor_control 1.9 (0-4); all 9.5 (7-12) | reading |
| T-M13-2 | each strategy's survival, neither convicted nor deposed, at December 2025 and December 2035 | cautious/30y, aggressive/30y, launderer/30y, warlord/30y, importer/30y | cautious 34/40 at 2025, 34/40 at 2035; aggressive 8/40 at 2025, 3/40 at 2035; launderer 28/40 at 2025, 27/40 at 2035; warlord 9/40 at 2025, 3/40 at 2035; importer 9/40 at 2025, 3/40 at 2035 | reading |
| T-M13-3 | revenue share by product in 2017-2025 and 2026-2035, and fentanyl over heroin | cautious/30y, aggressive/30y, launderer/30y, warlord/30y, importer/30y | cautious: 2017-2025 cannabis 100%; fentanyl/heroin -; 2026-2035 cannabis 100%; fentanyl/heroin - | aggressive: 2017-2025 fentanyl 53%, heroin 42%, cannabis 2%, methamphetamine 1%; fentanyl/heroin 1.3; 2026-2035 heroin 50%, fentanyl 49%, cannabis 0%; fentanyl/heroin 1.0 | launderer: 2017-2025 cannabis 100%; fentanyl/heroin -; 2026-2035 cannabis 100%; fentanyl/heroin - | warlord: 2017-2025 fentanyl 50%, heroin 44%, methamphetamine 2%, cannabis 1%; fentanyl/heroin 1.1; 2026-2035 heroin 51%, fentanyl 48%, cannabis 0%; fentanyl/heroin 1.0 | importer: 2017-2025 fentanyl 36%, cocaine 35%, heroin 28%, cannabis 0%, methamphetamine 0%; fentanyl/heroin 1.3; 2026-2035 cocaine 46%, fentanyl 34%, heroin 19%, cannabis 0%; fentanyl/heroin 1.7 | reading |
| T-M13-4 | the agency's budget and pressure bands at December 2025 and December 2035 (median) | cautious/30y, aggressive/30y, launderer/30y, warlord/30y, importer/30y | cautious: 2025 budget lavish, pressure moderate (38 games); 2035 budget lavish, pressure low (38 games) | aggressive: 2025 budget lavish, pressure high (25 games); 2035 budget lavish, pressure moderate (15 games) | launderer: 2025 budget lavish, pressure moderate (35 games); 2035 budget lavish, pressure low (32 games) | warlord: 2025 budget lavish, pressure high (26 games); 2035 budget lavish, pressure moderate (19 games) | importer: 2025 budget lavish, pressure high (32 games); 2035 budget lavish, pressure moderate (19 games) | reading |
| T-M13-5 | events a year and criticals, 2017-2035, by strategy | cautious/30y, aggressive/30y, launderer/30y, warlord/30y, importer/30y | cautious 6.4/yr, 0.02 critical/yr; aggressive 9.4/yr, 0.16 critical/yr; launderer 6.2/yr, 0.04 critical/yr; warlord 9.3/yr, 0.14 critical/yr; importer 10.1/yr, 0.20 critical/yr | reading |

## cautious/30y

| Seed | Survived | Captured | Deposed | Insolvent months | Members | Revenue | Dirty | Clean | Heat by year | First case | Plazas | Named | Events/yr |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | yes | - | - | 0 | 24 | $28,177 | $133,995 | $1,975,713 | 7 13 14 18 17 18 19 25 18 14 9 14 13 10 8 7 7 6 7 6 6 6 8 6 6 6 6 6 7 6 | 2 | 1 | 53 | 6.6 |
| 2 | yes | - | - | 0 | 21 | $27,634 | $84,974 | $1,326,960 | 7 9 10 12 19 26 24 18 26 23 21 16 11 20 15 12 9 7 7 6 6 6 6 6 6 6 6 5 6 6 | 4 | 1 | 44 | 7.2 |
| 3 | yes | - | - | 0 | 23 | $30,035 | $1,330,878 | $2,793,257 | 6 9 9 14 20 22 18 23 21 16 21 21 16 18 13 12 11 11 12 11 11 17 11 14 11 13 20 15 13 11 | 4 | 1 | 37 | 8.1 |
| 4 | yes | - | - | 0 | 23 | $25,711 | $126,081 | $2,327,196 | 6 10 12 17 19 18 23 19 18 26 22 25 21 18 16 14 23 21 25 18 24 15 11 8 8 14 11 12 9 16 | 2 | 1 | 95 | 7.1 |
| 5 | yes | - | - | 0 | 24 | $28,593 | $1,115,369 | $2,539,368 | 7 9 13 22 21 15 15 25 20 17 20 21 22 11 10 11 16 13 10 10 9 10 9 8 9 8 9 9 11 8 | 3 | 1 | 60 | 6.9 |
| 6 | yes | - | - | 0 | 23 | $7,989 | $966,963 | $2,392,090 | 7 11 14 16 19 22 18 17 12 12 9 7 7 5 5 11 4 7 5 4 4 4 6 4 5 4 4 4 4 4 | 3 | 1 | 42 | 7.4 |
| 7 | no | 9 | - | 19 | 11 | $31,789 | $52,655 | $285,582 | 6 8 10 20 20 19 26 25 | 3 | 1 | 32 | 7.6 |
| 8 | yes | - | - | 0 | 19 | $26,705 | $71,982 | $962,448 | 6 9 13 12 23 23 18 18 18 17 18 14 11 12 9 8 8 7 7 7 7 7 7 7 7 7 7 7 7 7 | 3 | 1 | 53 | 7.3 |
| 9 | yes | - | - | 114 | 3 | $0 | $359 | $0 | 6 9 10 13 22 19 30 24 19 15 13 11 9 8 7 7 7 7 8 8 8 9 9 13 7 4 3 3 2 2 | 3 | 0 | 43 | 6.0 |
| 10 | yes | - | - | 0 | 24 | $7,198 | $1,479,542 | $2,685,432 | 7 12 14 30 27 26 19 23 15 14 13 11 9 6 6 6 6 6 7 8 9 8 9 7 9 9 9 8 9 10 | 2 | 1 | 28 | 6.6 |
| 11 | no | 17 | - | 11 | 15 | $33,854 | $153,437 | $1,868,096 | 7 9 13 13 15 17 15 19 19 27 20 21 18 14 18 17 12 12 9 16 12 9 9 8 8 8 8 8 9 9 | 4 | 1 | 43 | 7.5 |
| 12 | yes | - | - | 0 | 24 | $6,541 | $1,195,819 | $2,534,052 | 9 15 25 24 19 20 17 12 12 13 10 9 13 13 19 12 11 8 7 7 5 6 6 8 6 6 7 8 7 6 | 2 | 1 | 27 | 7.0 |
| 13 | yes | - | - | 0 | 24 | $16,752 | $2,053,900 | $2,688,031 | 6 9 10 13 13 17 19 18 19 21 21 20 17 14 13 11 10 11 10 10 10 10 10 12 10 13 12 10 11 12 | 3 | 1 | 98 | 7.6 |
| 14 | yes | - | - | 0 | 24 | $8,674 | $1,561,599 | $2,610,200 | 7 16 15 23 19 22 21 19 23 21 21 25 20 26 20 14 12 13 13 19 18 16 23 18 15 13 13 11 11 13 | 2 | 1 | 27 | 7.4 |
| 15 | yes | - | - | 143 | 8 | $0 | $174 | $819,625 | 7 9 12 21 16 22 28 25 24 15 9 6 5 4 4 3 3 3 3 3 3 2 2 2 3 3 3 2 2 2 | 2 | 0 | 36 | 6.0 |
| 16 | yes | - | - | 0 | 24 | $7,204 | $993,824 | $2,671,107 | 9 9 11 15 18 21 18 22 27 23 22 22 15 12 10 9 8 8 12 9 19 15 11 12 11 7 7 5 6 5 | 4 | 1 | 64 | 7.0 |
| 17 | yes | - | - | 77 | 2 | $17,171 | $418,234 | $0 | 6 13 14 21 19 22 27 23 19 19 30 23 20 24 19 19 19 19 29 21 19 14 19 16 14 13 19 15 13 16 | 2 | 1 | 74 | 6.6 |
| 18 | yes | - | - | 0 | 24 | $24,255 | $1,145,167 | $2,754,774 | 8 9 15 13 24 19 20 17 19 19 18 24 26 21 14 11 10 9 16 20 16 14 20 17 10 8 8 7 8 8 | 3 | 1 | 64 | 7.1 |
| 19 | yes | - | - | 0 | 24 | $24,803 | $116,103 | $2,317,909 | 6 10 11 11 17 17 17 18 17 17 16 17 11 12 10 7 6 8 8 6 6 7 6 6 7 6 6 6 6 6 | 3 | 1 | 54 | 6.7 |
| 20 | no | 14 | - | 0 | 2 | $25,897 | $2,537,462 | $2,835,526 | 6 9 10 10 15 16 17 23 24 20 19 22 18 25 18 21 17 15 16 15 21 18 22 18 18 16 15 16 15 17 | 2 | 1 | 60 | 7.4 |
| 21 | yes | - | - | 222 | 1 | $2,028 | $1,107 | $0 | 6 9 11 12 13 15 16 18 19 20 27 21 16 20 15 11 9 7 7 7 7 7 7 7 7 7 7 7 7 5 | 5 | 1 | 0 | 6.4 |
| 22 | yes | - | - | 233 | 1 | $1,429 | $1,284 | $0 | 6 10 12 14 16 17 19 19 27 21 18 14 11 14 11 8 7 6 6 6 4 4 5 5 5 5 5 5 4 4 | 2 | 1 | 0 | 5.0 |
| 23 | yes | - | - | 27 | 1 | $0 | $96,888 | $0 | 6 14 22 29 21 20 17 19 19 27 25 19 29 21 13 8 5 4 3 3 3 3 3 3 3 3 3 3 3 3 | 2 | 0 | 17 | 4.7 |
| 24 | yes | - | - | 0 | 24 | $26,371 | $1,858,671 | $2,587,635 | 7 10 14 14 19 20 27 24 19 26 19 19 19 24 18 18 15 17 15 13 12 19 20 21 17 15 13 18 15 24 | 3 | 1 | 96 | 8.5 |
| 25 | yes | - | - | 0 | 24 | $32,101 | $95,749 | $1,210,670 | 7 11 15 14 19 20 19 30 24 21 27 27 26 25 24 21 14 11 9 8 7 7 7 7 7 6 6 7 7 7 | 2 | 1 | 45 | 6.7 |
| 26 | yes | - | - | 57 | 2 | $2,903 | $659,222 | $0 | 6 10 11 28 23 19 19 20 26 22 19 19 19 19 19 23 19 19 25 20 17 12 9 8 7 7 6 6 6 6 | 3 | 1 | 28 | 5.6 |
| 27 | yes | - | - | 0 | 22 | $7,895 | $175,989 | $2,594,951 | 7 11 12 18 26 20 23 21 17 18 15 12 11 10 9 6 7 6 5 6 8 6 6 8 7 5 5 5 5 5 | 2 | 1 | 37 | 6.1 |
| 28 | yes | - | - | 0 | 23 | $27,935 | $126,535 | $2,114,994 | 7 15 17 17 22 20 19 26 18 24 17 12 11 8 7 8 7 6 7 6 6 6 6 6 6 6 6 7 7 6 | 2 | 1 | 46 | 7.2 |
| 29 | no | 13 | - | 0 | 7 | $2,008 | $87,446 | $0 | 6 9 10 13 15 21 19 20 29 27 26 27 | 3 | 1 | 62 | 7.7 |
| 30 | yes | - | - | 0 | 23 | $29,004 | $133,741 | $2,079,118 | 7 10 10 12 15 15 15 16 14 15 24 15 27 24 21 22 18 13 10 8 7 7 7 7 6 6 6 6 6 6 | 2 | 1 | 88 | 8.0 |
| 31 | yes | - | - | 0 | 23 | $22,392 | $118,933 | $2,009,564 | 7 10 13 23 23 18 22 30 26 20 19 18 20 19 14 10 8 7 6 8 6 6 7 7 6 6 7 6 7 7 | 3 | 1 | 74 | 6.7 |
| 32 | yes | - | - | 20 | 2 | $0 | $590,486 | $454,036 | 7 11 20 17 27 19 16 11 9 9 8 7 7 12 11 7 5 4 4 4 4 4 4 4 4 4 4 4 4 4 | 3 | 0 | 36 | 4.7 |
| 33 | no | 14 | - | 0 | 6 | $37,377 | $1,786,426 | $2,852,308 | 7 10 15 16 22 24 23 19 20 20 21 27 26 24 18 20 16 15 16 16 15 15 16 15 14 15 15 15 14 16 | 2 | 1 | 38 | 6.5 |
| 34 | yes | - | - | 5 | 20 | $19,938 | $2,146 | $1,802,981 | 7 10 10 14 14 13 20 12 9 8 8 7 7 7 7 7 6 7 7 9 6 6 6 6 6 13 9 8 7 8 | 4 | 1 | 43 | 7.0 |
| 35 | yes | - | - | 234 | 2 | $2,043 | $1,417 | $0 | 6 9 10 12 14 15 16 17 19 19 18 15 12 9 7 6 6 6 5 6 6 6 6 6 6 6 6 6 6 6 | 2 | 1 | 0 | 7.1 |
| 36 | no | 9 | - | 0 | 3 | $2,272 | $1,054,712 | $2,405,202 | 7 12 14 17 18 23 23 19 19 24 24 24 17 16 17 23 28 23 17 16 19 17 26 31 24 19 19 21 18 9 | 2 | 0 | 46 | 6.9 |
| 37 | yes | - | - | 0 | 23 | $20,654 | $2,034,570 | $2,691,441 | 7 10 12 18 21 24 20 23 24 21 20 26 17 14 15 13 12 19 17 23 14 12 9 9 10 12 12 11 12 11 | 3 | 1 | 31 | 6.2 |
| 38 | yes | - | - | 0 | 24 | $28,816 | $132,862 | $1,671,898 | 7 14 16 20 18 16 23 19 18 24 21 18 25 18 18 27 19 24 21 18 15 18 16 13 11 9 9 9 8 8 | 2 | 1 | 88 | 7.8 |
| 39 | yes | - | - | 0 | 24 | $15,181 | $122,742 | $2,446,295 | 6 8 12 12 20 20 16 19 20 17 15 18 16 11 10 8 8 7 8 6 7 6 7 7 7 7 6 6 6 9 | 3 | 1 | 97 | 7.8 |
| 40 | yes | - | - | 0 | 24 | $16,220 | $1,890,465 | $2,545,726 | 6 8 10 14 19 17 17 19 20 20 23 18 22 17 19 18 14 12 13 13 14 13 16 11 12 11 12 14 12 12 | 2 | 1 | 71 | 8.3 |

## aggressive/30y

| Seed | Survived | Captured | Deposed | Insolvent months | Members | Revenue | Dirty | Clean | Heat by year | First case | Plazas | Named | Events/yr |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | no | 14 | - | 16 | 50 | $808,981 | $89,225 | $0 | 19 25 31 38 48 65 84 70 63 60 50 42 41 | 1 | 1 | 796 | 10.9 |
| 2 | no | 20 | - | 102 | 12 | $0 | $2,716 | $0 | 19 28 27 46 57 64 68 66 57 43 42 45 35 29 22 24 22 21 30 | 1 | 1 | 794 | 10.3 |
| 3 | no | 15 | - | 0 | 3 | $519,871 | $1,548,585 | $0 | 17 28 47 50 61 67 76 74 50 46 44 43 41 43 41 45 42 44 41 45 42 45 46 45 43 43 42 51 57 78 | 1 | 2 | 1423 | 10.9 |
| 4 | no | 7 | - | 26 | 37 | $1,095,373 | $319,770 | $0 | 18 29 37 39 58 55 61 65 68 41 39 40 41 41 41 36 35 41 45 | 1 | 4 | 910 | 10.4 |
| 5 | no | 12 | - | 8 | 61 | $1,482,575 | $580,065 | $0 | 20 22 36 46 56 71 66 77 60 45 43 42 40 43 45 46 45 45 46 43 44 42 46 | 1 | 3 | 1178 | 11.7 |
| 6 | yes | - | - | 17 | 36 | $949,874 | $356,089 | $0 | 18 27 42 46 67 77 70 77 81 63 51 43 47 43 38 31 34 40 40 35 33 39 35 40 42 43 44 44 44 46 | 1 | 3 | 1567 | 11.1 |
| 7 | no | 19 | - | 65 | 22 | $906,142 | $174,221 | $0 | 18 22 34 48 54 51 49 47 49 42 40 41 40 42 44 43 45 44 46 52 54 56 50 | 1 | 2 | 796 | 11.1 |
| 8 | no | 19 | - | 42 | 37 | $55,189 | $3,887 | $0 | 20 28 33 34 38 45 57 72 77 76 50 52 49 41 40 40 40 40 35 | 1 | 3 | 818 | 10.8 |
| 9 | no | 17 | - | 108 | 7 | $0 | $15,930 | $0 | 19 29 34 39 44 56 70 78 76 48 46 44 46 38 35 34 34 29 24 30 31 | 1 | 2 | 729 | 10.7 |
| 10 | no | 24 | - | 4 | 51 | $1,136,378 | $477,061 | $0 | 19 28 36 52 64 62 72 51 41 44 46 41 44 48 42 47 46 46 47 50 48 40 45 47 41 40 44 45 | 1 | 3 | 1456 | 12.1 |
| 11 | no | 14 | - | 7 | 70 | $1,213,098 | $320,867 | $0 | 18 31 56 48 52 66 60 51 44 43 40 38 39 38 41 43 46 | 1 | 2 | 908 | 11.0 |
| 12 | no | 13 | - | 0 | 22 | $1,379,057 | $468,802 | $0 | 19 25 41 46 50 63 69 80 51 50 49 41 44 44 43 42 43 42 43 44 38 43 43 41 42 44 43 41 44 43 | 1 | 3 | 1519 | 11.5 |
| 13 | no | 9 | - | 0 | 83 | $1,092,965 | $1,626,433 | $0 | 17 26 48 71 80 67 64 54 43 43 40 40 42 42 44 47 42 46 | 1 | 3 | 1125 | 12.9 |
| 14 | no | 8 | - | 0 | 73 | $63,651 | $1,153,652 | $0 | 16 30 34 51 64 77 82 56 55 52 51 50 42 | 1 | 3 | 1030 | 11.4 |
| 15 | no | 12 | - | 0 | 88 | $20,638 | $780,941 | $0 | 16 24 47 59 65 90 70 52 47 51 45 45 42 41 | 1 | 3 | 1105 | 11.9 |
| 16 | no | 8 | - | 72 | 0 | $0 | $1,947,632 | $0 | 18 24 34 45 56 64 66 54 43 42 40 36 38 33 30 29 25 38 64 9 8 6 5 6 7 9 9 9 9 9 | 1 | 2 | 645 | 7.4 |
| 17 | no | 24 | - | 109 | 2 | $0 | $265,605 | $0 | 15 28 30 39 49 55 65 62 68 51 41 41 35 40 41 36 31 32 29 32 32 53 79 | 2 | 3 | 647 | 10.6 |
| 18 | no | 15 | - | 0 | 80 | $947,616 | $612,079 | $0 | 19 26 38 47 62 69 64 68 60 53 51 50 43 44 41 42 42 48 | 1 | 3 | 1246 | 11.1 |
| 19 | no | 26 | - | 92 | 2 | $0 | $408,040 | $0 | 21 36 36 49 48 65 77 75 80 81 56 40 46 41 39 38 39 38 37 35 33 37 38 80 71 | 1 | 1 | 929 | 10.7 |
| 20 | no | 6 | - | 0 | 84 | $93,569 | $1,264,033 | $0 | 17 23 37 48 67 70 75 60 51 48 45 | 1 | 3 | 687 | 11.5 |
| 21 | no | 5 | - | 313 | 0 | $0 | $314 | $0 | 21 32 43 59 37 30 24 23 9 10 10 9 8 8 7 7 6 6 5 5 5 5 5 5 5 5 5 5 5 5 | 1 | 1 | 0 | 3.9 |
| 22 | no | 7 | - | 63 | 1 | $11,697 | $2,492 | $0 | 20 27 32 42 21 25 | 2 | 1 | 0 | 8.5 |
| 23 | yes | - | - | 175 | 1 | $0 | $56 | $0 | 15 26 35 27 15 8 5 5 6 7 7 7 7 6 6 6 5 5 5 5 5 5 3 3 3 3 3 3 3 3 | 2 | 0 | 0 | 4.8 |
| 24 | no | 15 | - | 0 | 86 | $1,330,415 | $1,314,923 | $0 | 17 20 34 52 62 71 77 68 60 46 47 45 46 45 46 44 44 47 | 1 | 3 | 991 | 12.5 |
| 25 | no | 18 | - | 118 | 3 | $0 | $114,975 | $0 | 19 24 32 41 56 67 72 68 57 48 42 44 42 42 40 34 26 24 25 26 29 34 63 | 1 | 1 | 948 | 10.9 |
| 26 | no | 11 | - | 113 | 0 | $0 | $576,845 | $0 | 17 29 33 40 41 58 65 70 76 47 47 45 44 41 39 40 38 36 31 28 25 39 61 60 59 8 7 6 5 4 | 1 | 2 | 973 | 9.1 |
| 27 | no | 14 | - | 2 | 87 | $1,076,593 | $648,262 | $0 | 19 22 41 42 56 64 63 71 85 75 59 54 44 40 39 37 | 1 | 3 | 769 | 12.1 |
| 28 | no | 13 | - | 93 | 0 | $0 | $1,182,926 | $0 | 18 26 32 46 51 54 62 73 77 45 38 39 36 40 41 39 39 38 37 32 37 32 26 20 12 6 6 4 3 4 | 1 | 2 | 829 | 8.7 |
| 29 | no | 16 | - | 62 | 21 | $38,397 | $60,390 | $0 | 20 29 37 38 56 65 72 66 71 77 42 41 41 43 42 | 1 | 3 | 559 | 10.4 |
| 30 | no | 17 | - | 6 | 77 | $1,745,839 | $276,737 | $0 | 19 26 31 32 37 55 61 70 65 62 45 43 37 35 41 39 40 40 37 43 | 1 | 2 | 1016 | 12.2 |
| 31 | no | 8 | - | 53 | 16 | $1,549,957 | $672,585 | $0 | 20 26 37 48 56 63 72 79 88 68 62 51 52 53 47 46 41 37 29 31 42 49 46 | 1 | 4 | 951 | 11.3 |
| 32 | no | 16 | - | 25 | 0 | $0 | $1,613,486 | $0 | 19 33 53 56 61 61 57 65 49 45 48 48 41 39 39 43 42 43 44 43 45 50 87 35 27 25 23 14 10 11 | 1 | 2 | 937 | 9.4 |
| 33 | no | 10 | - | 0 | 0 | $0 | $2,793,696 | $0 | 18 24 39 43 55 70 82 85 55 52 45 44 41 40 47 47 44 43 44 44 46 43 53 65 32 27 21 15 12 10 | 1 | 3 | 1206 | 11.2 |
| 34 | no | 9 | - | 67 | 0 | $0 | $277,910 | $0 | 19 26 36 56 71 51 44 40 37 38 36 28 23 30 32 46 28 15 12 7 4 2 2 2 2 2 2 2 2 2 | 1 | 0 | 463 | 7.2 |
| 35 | no | 6 | - | 80 | 0 | $0 | $119,183 | $0 | 18 27 34 39 40 43 46 54 59 56 49 43 34 33 21 9 8 6 4 3 3 3 3 3 3 3 3 3 3 3 | 2 | 3 | 247 | 6.7 |
| 36 | yes | - | - | 23 | 38 | $1,254,335 | $938,308 | $0 | 19 23 33 52 61 72 65 53 61 48 47 44 42 42 42 42 41 42 45 41 43 44 41 45 40 41 45 47 45 46 | 1 | 3 | 1515 | 11.3 |
| 37 | no | 6 | - | 0 | 0 | $0 | $3,893,987 | $0 | 16 27 39 59 75 66 67 61 61 45 39 45 46 43 48 45 50 51 52 56 75 86 34 25 19 13 11 10 10 10 | 1 | 3 | 1036 | 8.8 |
| 38 | no | 19 | - | 98 | 4 | $0 | $350,690 | $0 | 19 29 37 42 50 65 63 48 42 43 38 41 37 32 35 28 31 44 | 1 | 2 | 679 | 10.9 |
| 39 | no | 21 | - | 60 | 8 | $0 | $531,767 | $0 | 19 23 32 37 40 46 63 57 63 69 56 50 40 38 35 41 40 41 39 33 35 39 | 1 | 3 | 908 | 11.1 |
| 40 | no | 30 | - | 0 | 63 | $550,233 | $1,028,730 | $0 | 17 28 39 56 65 71 69 72 52 43 40 44 44 43 45 44 44 41 43 41 41 39 39 42 42 42 40 39 42 40 | 1 | 3 | 1287 | 11.7 |

## launderer/30y

| Seed | Survived | Captured | Deposed | Insolvent months | Members | Revenue | Dirty | Clean | Heat by year | First case | Plazas | Named | Events/yr |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | yes | - | - | 0 | 24 | $12,089 | $123,377 | $4,686,480 | 7 13 14 21 19 19 19 18 21 16 17 21 21 21 13 9 7 6 7 6 6 7 7 6 6 7 6 5 6 6 | 2 | 1 | 53 | 7.0 |
| 2 | yes | - | - | 0 | 24 | $19,339 | $110,644 | $4,596,980 | 6 10 11 13 24 20 28 26 26 20 18 17 22 15 11 8 8 7 6 6 8 7 8 8 8 7 7 6 7 6 | 2 | 1 | 65 | 7.2 |
| 3 | no | 9 | - | 0 | 8 | $9,396 | $232,689 | $7,174,232 | 7 10 14 25 24 25 20 24 28 32 25 32 30 30 20 28 | 4 | 1 | 20 | 7.8 |
| 4 | yes | - | - | 0 | 23 | $27,049 | $132,631 | $5,057,666 | 6 10 12 21 18 20 19 17 20 26 21 18 18 16 23 19 23 21 16 15 14 21 18 21 18 15 13 12 18 16 | 2 | 1 | 88 | 7.4 |
| 5 | yes | - | - | 0 | 24 | $10,661 | $190,383 | $5,544,051 | 7 10 15 22 21 18 22 20 20 31 22 21 25 18 17 14 9 8 7 6 6 7 6 7 7 9 7 8 8 8 | 2 | 1 | 50 | 7.2 |
| 6 | no | 13 | - | 0 | 8 | $10,276 | $203,488 | $7,398,120 | 7 12 15 19 24 23 20 25 19 24 20 17 12 8 5 6 3 3 4 4 4 5 4 4 4 5 4 4 4 4 | 3 | 1 | 44 | 6.9 |
| 7 | yes | - | - | 26 | 1 | $1,454 | $1,486,330 | $3,851,090 | 6 9 13 17 24 28 25 26 25 24 20 20 20 19 20 20 25 20 20 23 17 14 10 11 11 9 8 10 11 11 | 2 | 1 | 28 | 5.8 |
| 8 | yes | - | - | 19 | 6 | $53,485 | $488,590 | $3,668,884 | 7 11 14 15 22 21 21 22 26 24 19 20 18 18 16 26 20 24 20 20 20 20 20 19 29 23 19 20 18 18 | 2 | 1 | 70 | 7.3 |
| 9 | yes | - | - | 0 | 10 | $26,466 | $30,235 | $4,058,855 | 6 10 11 15 25 23 23 29 27 30 30 28 27 26 26 29 29 27 31 30 29 28 27 25 23 30 24 16 12 12 | 2 | 1 | 27 | 5.6 |
| 10 | no | 8 | - | 0 | 16 | $15,568 | $156,377 | $1,521,586 | 8 11 16 29 29 31 22 | 2 | 1 | 22 | 8.3 |
| 11 | yes | - | - | 10 | 24 | $20,485 | $126,939 | $4,319,975 | 8 10 14 15 15 17 19 19 23 19 21 22 20 17 19 24 21 18 14 12 11 9 19 17 15 13 12 12 19 17 | 2 | 1 | 60 | 7.2 |
| 12 | yes | - | - | 0 | 24 | $9,521 | $228,913 | $7,129,462 | 10 15 28 31 29 22 27 20 19 19 24 26 23 20 12 10 11 9 9 10 10 9 8 9 8 8 8 8 10 7 | 2 | 1 | 29 | 6.7 |
| 13 | no | 17 | - | 0 | 24 | $16,361 | $274,473 | $12,013,052 | 7 10 12 16 17 22 21 21 20 24 20 19 24 21 19 23 17 14 20 13 11 10 10 10 9 12 9 12 10 10 | 3 | 1 | 87 | 7.8 |
| 14 | yes | - | - | 0 | 20 | $43,888 | $246,107 | $10,486,754 | 7 18 21 28 29 28 28 31 32 32 29 35 31 28 25 30 23 29 25 29 30 30 24 28 20 25 21 17 21 24 | 2 | 1 | 30 | 6.2 |
| 15 | yes | - | - | 179 | 2 | $0 | $142 | $4,517,711 | 8 15 17 25 21 29 34 28 28 29 23 20 11 7 6 4 3 3 3 3 3 2 2 2 2 2 2 2 2 3 | 2 | 0 | 26 | 6.3 |
| 16 | no | 13 | - | 0 | 24 | $17,210 | $176,192 | $3,475,070 | 9 10 12 21 21 23 21 21 29 30 26 21 22 20 16 19 14 | 2 | 1 | 29 | 7.2 |
| 17 | yes | - | - | 68 | 4 | $19,681 | $340,399 | $3,250,570 | 7 10 15 22 20 25 25 24 25 22 20 18 23 18 16 19 23 20 17 16 15 19 17 22 17 16 22 19 16 21 | 3 | 1 | 30 | 6.8 |
| 18 | no | 12 | - | 0 | 22 | $12,966 | $242,149 | $8,661,814 | 8 10 12 14 19 20 18 20 20 28 28 20 18 23 19 18 17 17 22 18 16 23 19 | 2 | 1 | 60 | 7.5 |
| 19 | yes | - | - | 0 | 18 | $23,550 | $64,700 | $4,675,540 | 6 11 13 14 20 20 19 21 32 21 23 17 14 14 21 16 13 12 19 19 23 15 12 11 11 10 8 7 7 7 | 3 | 1 | 29 | 6.6 |
| 20 | no | 13 | - | 0 | 2 | $11,022 | $314,897 | $14,470,936 | 8 9 12 15 17 18 21 24 23 21 23 22 18 19 27 22 21 27 16 17 19 19 19 19 20 19 17 24 17 17 | 2 | 1 | 76 | 6.8 |
| 21 | yes | - | - | 207 | 1 | $1,020 | $1,005 | $905,058 | 6 10 13 15 17 20 20 20 20 29 25 19 24 16 19 16 11 9 8 7 7 7 7 5 5 5 6 5 5 5 | 4 | 1 | 0 | 5.6 |
| 22 | yes | - | - | 45 | 1 | $0 | $37,538 | $3,206,528 | 7 11 14 16 20 20 19 19 26 25 19 18 11 9 7 6 6 6 5 5 6 6 6 6 6 6 6 5 5 5 | 2 | 1 | 0 | 4.5 |
| 23 | yes | - | - | 23 | 1 | $0 | $675,297 | $752,208 | 7 15 22 31 30 28 30 31 24 19 19 18 16 14 13 10 8 7 7 7 4 5 4 3 3 3 3 3 3 3 | 2 | 0 | 16 | 5.1 |
| 24 | no | 20 | - | 0 | 16 | $74,210 | $348,697 | $12,519,484 | 8 11 17 19 20 22 22 21 21 27 30 27 21 19 31 27 21 30 26 20 20 32 24 20 12 24 17 20 17 17 | 2 | 1 | 98 | 8.5 |
| 25 | yes | - | - | 0 | 23 | $12,233 | $100,213 | $3,406,739 | 7 11 16 17 42 34 37 29 27 19 16 21 16 13 20 16 14 14 12 11 19 18 15 21 18 17 21 16 20 18 | 2 | 1 | 20 | 7.0 |
| 26 | no | 12 | - | 72 | 10 | $17,767 | $3,809 | $364,247 | 7 11 17 27 26 26 26 27 32 37 29 | 2 | 1 | 22 | 7.4 |
| 27 | yes | - | - | 0 | 23 | $15,172 | $181,433 | $5,314,464 | 7 11 15 20 29 30 28 32 32 34 35 32 34 32 27 18 17 12 10 9 11 8 11 8 8 8 10 9 8 8 | 2 | 1 | 29 | 6.7 |
| 28 | yes | - | - | 11 | 24 | $31,046 | $126,056 | $5,070,312 | 7 18 21 23 23 30 30 30 32 23 25 20 21 20 15 12 13 11 14 11 17 19 16 24 17 15 14 13 13 12 | 2 | 1 | 16 | 6.9 |
| 29 | no | 13 | - | 0 | 7 | $11,752 | $82,835 | $674,014 | 6 10 16 24 25 26 28 30 33 38 32 25 | 2 | 1 | 16 | 7.3 |
| 30 | yes | - | - | 0 | 23 | $6,335 | $186,178 | $4,265,491 | 9 10 18 28 25 28 23 18 20 17 21 20 18 11 14 10 7 6 6 5 6 6 7 7 6 5 6 6 5 5 | 2 | 1 | 15 | 7.6 |
| 31 | yes | - | - | 0 | 22 | $10,986 | $112,427 | $5,001,374 | 7 10 14 26 29 28 29 37 29 31 24 20 17 13 16 16 19 14 9 9 14 10 9 15 10 8 8 7 7 6 | 3 | 1 | 31 | 6.7 |
| 32 | yes | - | - | 18 | 2 | $0 | $587,408 | $1,521,359 | 7 13 21 18 24 15 12 9 8 9 8 8 9 13 13 8 5 4 4 4 4 4 4 4 4 4 4 4 4 4 | 2 | 0 | 31 | 4.7 |
| 33 | no | 21 | - | 0 | 22 | $27,137 | $216,213 | $13,491,363 | 8 12 16 23 36 32 38 36 37 36 42 38 26 19 16 18 17 20 26 20 18 16 17 17 12 | 2 | 1 | 11 | 6.9 |
| 34 | yes | - | - | 0 | 24 | $25,155 | $124,377 | $4,777,487 | 7 11 11 15 15 15 24 21 19 21 19 18 19 14 10 9 14 10 15 12 17 11 16 11 9 8 8 9 8 8 | 4 | 1 | 94 | 7.1 |
| 35 | yes | - | - | 234 | 1 | $1,532 | $1,548 | $2,903,883 | 7 10 12 15 17 20 20 20 20 19 16 12 10 9 8 8 8 7 7 7 7 6 4 5 5 5 5 5 5 6 | 3 | 1 | 0 | 5.8 |
| 36 | yes | - | - | 156 | 5 | $0 | $203 | $3,310,612 | 7 13 15 20 20 30 31 28 37 27 22 30 23 25 15 8 5 4 3 3 3 3 3 3 3 3 3 3 3 3 | 2 | 0 | 32 | 6.8 |
| 37 | no | 12 | - | 0 | 24 | $7,168 | $308,383 | $12,036,527 | 8 12 17 22 21 27 27 24 20 23 23 25 20 14 13 12 11 12 11 12 12 12 12 13 11 11 | 3 | 1 | 18 | 7.1 |
| 38 | yes | - | - | 0 | 23 | $8,286 | $113,107 | $4,596,373 | 7 12 16 16 16 20 30 25 21 19 19 21 18 20 24 18 15 12 18 16 22 17 23 18 12 16 13 10 8 9 | 3 | 1 | 78 | 6.9 |
| 39 | yes | - | - | 0 | 24 | $7,544 | $123,428 | $5,213,852 | 6 8 18 17 21 23 19 22 19 21 19 19 15 13 15 19 23 14 11 8 7 7 7 6 7 9 7 7 7 9 | 3 | 1 | 61 | 7.6 |
| 40 | no | 20 | - | 0 | 17 | $13,097 | $249,103 | $12,794,855 | 8 9 15 17 19 28 25 22 21 21 23 21 21 23 26 21 20 19 22 16 12 18 16 12 12 10 10 10 6 6 | 3 | 1 | 45 | 7.7 |

## warlord/30y

| Seed | Survived | Captured | Deposed | Insolvent months | Members | Revenue | Dirty | Clean | Heat by year | First case | Plazas | Named | Events/yr |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | no | 8 | - | 0 | 80 | $910,404 | $282,696 | $0 | 19 25 31 38 48 66 46 | 1 | 2 | 403 | 9.7 |
| 2 | no | 12 | - | 39 | 28 | $764,397 | $18,525 | $0 | 19 28 30 67 63 63 71 68 69 42 49 | 1 | 2 | 492 | 10.4 |
| 3 | no | 15 | - | 0 | 86 | $1,708,462 | $1,231,550 | $0 | 17 29 61 79 75 72 70 68 59 57 45 49 52 44 41 43 46 44 45 | 1 | 2 | 1261 | 11.8 |
| 4 | no | 14 | - | 43 | 24 | $1,172,500 | $328,513 | $0 | 18 29 38 55 58 66 71 68 68 52 50 40 39 37 40 36 30 33 41 42 44 44 46 44 40 39 44 46 51 53 | 1 | 4 | 1083 | 10.7 |
| 5 | no | 12 | - | 0 | 73 | $1,599,058 | $371,375 | $0 | 20 22 36 46 57 71 66 77 60 45 44 42 40 45 40 | 1 | 3 | 893 | 11.2 |
| 6 | no | 13 | - | 7 | 63 | $1,113,364 | $473,049 | $0 | 18 27 53 48 68 77 76 71 75 56 47 42 42 45 46 42 44 42 44 41 42 43 | 1 | 3 | 1490 | 11.6 |
| 7 | no | 10 | - | 26 | 42 | $1,038,485 | $35,958 | $0 | 18 22 51 55 56 59 64 57 51 | 1 | 2 | 475 | 10.8 |
| 8 | no | 11 | - | 30 | 53 | $324,317 | $5,304 | $0 | 20 28 33 34 41 46 59 73 76 66 | 1 | 3 | 455 | 10.4 |
| 9 | no | 17 | - | 72 | 20 | $41,342 | $4,086 | $0 | 19 29 34 39 45 57 71 82 87 49 49 44 47 45 34 42 | 1 | 2 | 720 | 10.9 |
| 10 | no | 29 | - | 7 | 28 | $1,102,900 | $328,764 | $0 | 19 33 58 75 65 51 48 43 45 46 45 44 45 46 43 40 41 39 44 48 41 41 44 45 43 43 44 47 42 43 | 1 | 2 | 1549 | 11.9 |
| 11 | no | 30 | - | 53 | 4 | $1,465,516 | $506,217 | $0 | 18 31 56 48 52 65 60 51 43 44 43 42 42 41 39 42 40 41 43 42 45 40 42 44 44 44 39 46 46 95 | 1 | 2 | 1316 | 11.1 |
| 12 | no | 13 | - | 25 | 47 | $912,861 | $68,519 | $0 | 19 25 41 49 52 61 68 75 58 57 49 44 42 41 42 37 42 43 39 37 42 41 42 40 | 1 | 3 | 1154 | 11.3 |
| 13 | no | 25 | - | 0 | 62 | $498,468 | $804,213 | $0 | 17 36 50 74 82 80 76 49 45 45 43 46 42 41 43 42 42 44 42 38 42 42 39 42 41 40 40 40 43 40 | 1 | 3 | 1729 | 12.8 |
| 14 | no | 8 | - | 0 | 73 | $63,666 | $1,152,694 | $0 | 16 30 35 51 64 77 82 56 55 52 52 50 42 | 1 | 3 | 1029 | 11.5 |
| 15 | yes | - | - | 0 | 71 | $1,299,242 | $581,966 | $0 | 16 35 47 62 63 78 65 49 48 46 47 48 46 47 45 46 47 41 45 46 46 45 47 45 45 47 42 39 43 40 | 1 | 3 | 1499 | 11.6 |
| 16 | no | 8 | - | 63 | 0 | $0 | $325,150 | $0 | 18 24 34 45 56 64 66 54 43 43 39 41 42 35 35 32 30 36 62 15 7 6 5 4 4 4 3 3 4 3 | 1 | 0 | 671 | 7.4 |
| 17 | yes | - | - | 120 | 19 | $833,363 | $296,139 | $0 | 15 28 30 52 53 55 61 74 69 59 50 40 35 39 37 28 23 20 21 21 23 28 45 54 47 48 47 47 43 45 | 2 | 3 | 802 | 10.6 |
| 18 | no | 25 | - | 0 | 17 | $1,636,234 | $1,106,793 | $0 | 19 26 38 50 61 68 71 73 66 68 61 50 36 40 37 37 40 41 49 39 44 42 39 43 44 42 43 39 40 46 | 1 | 3 | 1494 | 10.6 |
| 19 | no | 16 | - | 8 | 81 | $475,992 | $22,539 | $0 | 21 36 36 49 64 66 80 68 75 71 48 46 43 45 42 41 42 | 1 | 1 | 1049 | 11.6 |
| 20 | no | 9 | - | 0 | 0 | $0 | $4,391,148 | $0 | 17 23 50 50 66 72 71 53 52 49 49 44 46 48 45 48 50 51 53 79 88 83 30 21 18 15 12 11 11 10 | 1 | 3 | 1049 | 9.2 |
| 21 | no | 5 | - | 313 | 0 | $0 | $314 | $0 | 21 32 43 59 37 30 24 23 9 10 10 9 8 8 7 7 6 6 5 5 5 5 5 5 5 5 5 5 5 5 | 1 | 1 | 0 | 3.9 |
| 22 | no | 7 | - | 63 | 1 | $11,697 | $2,492 | $0 | 20 27 32 42 21 25 | 2 | 1 | 0 | 8.5 |
| 23 | yes | - | - | 175 | 1 | $0 | $56 | $0 | 15 26 35 27 15 8 5 5 6 7 7 7 7 6 6 6 5 5 5 5 5 5 3 3 3 3 3 3 3 3 | 2 | 0 | 0 | 4.8 |
| 24 | no | 20 | - | 0 | 83 | $1,429,037 | $990,900 | $0 | 17 20 53 75 73 68 77 92 68 50 47 45 48 48 42 39 43 42 43 43 43 | 1 | 3 | 1119 | 12.9 |
| 25 | no | 14 | - | 73 | 38 | $18,043 | $3,176 | $0 | 19 24 32 42 55 67 72 68 56 52 40 39 42 39 40 35 27 | 1 | 1 | 873 | 12.3 |
| 26 | no | 7 | - | 5 | 67 | $1,821,732 | $67,402 | $0 | 17 29 33 40 44 59 65 67 | 1 | 3 | 398 | 10.7 |
| 27 | no | 18 | - | 3 | 65 | $1,241,287 | $343,536 | $0 | 19 22 41 42 57 64 63 71 73 67 59 39 43 43 42 37 39 41 41 40 42 41 41 42 | 1 | 3 | 1056 | 11.9 |
| 28 | no | 8 | - | 43 | 0 | $0 | $1,099,040 | $0 | 18 26 32 47 51 52 65 72 79 58 45 43 38 42 39 40 41 44 43 44 61 33 22 19 11 8 5 4 4 4 | 1 | 2 | 1028 | 8.5 |
| 29 | no | 13 | - | 72 | 0 | $0 | $1,479,165 | $0 | 20 29 37 43 68 66 67 65 68 71 52 41 40 38 40 35 39 32 35 34 38 64 12 10 6 5 6 8 9 9 | 1 | 3 | 608 | 8.1 |
| 30 | no | 11 | - | 61 | 31 | $597,506 | $262,737 | $0 | 19 26 31 32 56 56 58 62 71 73 65 48 38 39 40 39 41 42 38 30 32 35 44 43 43 | 1 | 2 | 1254 | 11.9 |
| 31 | no | 8 | - | 76 | 19 | $25,858 | $183,124 | $0 | 20 26 37 48 56 63 72 79 90 65 59 48 51 44 41 38 | 1 | 4 | 594 | 10.2 |
| 32 | no | 9 | - | 28 | 0 | $0 | $2,154,247 | $0 | 19 33 53 56 61 61 57 64 50 47 51 47 49 40 37 38 40 46 47 47 54 34 23 16 13 10 10 10 10 10 | 1 | 2 | 704 | 8.7 |
| 33 | no | 10 | - | 0 | 0 | $0 | $2,913,314 | $0 | 18 24 39 43 56 70 81 85 55 52 45 43 42 38 38 36 42 44 43 41 47 49 51 83 30 22 17 12 11 10 | 1 | 3 | 1124 | 10.7 |
| 34 | no | 9 | - | 67 | 0 | $0 | $277,910 | $0 | 19 26 36 56 71 51 44 40 37 38 36 28 23 30 32 46 28 15 12 7 4 2 2 2 2 2 2 2 2 2 | 1 | 0 | 463 | 7.2 |
| 35 | no | 6 | - | 80 | 0 | $0 | $119,183 | $0 | 18 27 34 39 40 43 46 54 59 56 49 43 34 33 21 9 8 6 4 3 3 3 3 3 3 3 3 3 3 3 | 2 | 3 | 247 | 6.7 |
| 36 | no | 29 | - | 1 | 67 | $1,127,719 | $454,046 | $0 | 19 23 44 53 60 77 69 67 60 47 46 40 42 37 33 41 45 44 41 40 40 40 42 42 39 41 42 44 | 1 | 3 | 1479 | 11.6 |
| 37 | no | 9 | - | 0 | 0 | $0 | $3,816,650 | $0 | 16 27 52 56 72 79 82 64 62 66 43 43 41 41 41 42 43 52 52 49 59 72 41 38 29 24 22 16 12 10 | 1 | 3 | 1154 | 8.9 |
| 38 | no | 10 | - | 29 | 60 | $704,024 | $4,086 | $0 | 19 29 37 42 50 65 65 61 43 | 1 | 2 | 618 | 11.6 |
| 39 | no | 23 | - | 18 | 10 | $1,198,657 | $134,691 | $0 | 19 23 32 37 41 48 63 62 66 74 58 51 50 40 39 40 39 40 41 40 42 43 45 52 | 1 | 3 | 1169 | 11.6 |
| 40 | no | 12 | - | 0 | 0 | $0 | $2,115,225 | $0 | 17 28 40 56 65 72 69 78 73 57 42 39 37 38 39 36 35 31 39 47 43 47 42 51 39 34 24 27 19 17 | 1 | 3 | 885 | 10.4 |

## importer/30y

| Seed | Survived | Captured | Deposed | Insolvent months | Members | Revenue | Dirty | Clean | Heat by year | First case | Plazas | Named | Events/yr |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | no | 21 | - | 0 | 27 | $1,910,203 | $355,200 | $0 | 11 18 31 42 44 42 45 43 45 42 40 41 40 39 38 41 37 37 36 39 41 36 36 38 40 | 1 | 3 | 1219 | 11.8 |
| 2 | no | 19 | - | 54 | 12 | $0 | $22,841 | $0 | 11 14 23 33 37 39 36 34 39 37 38 38 36 34 39 39 35 36 30 21 18 | 1 | 2 | 769 | 11.2 |
| 3 | no | 17 | - | 0 | 24 | $1,195,064 | $952,802 | $0 | 10 15 29 35 38 42 39 43 45 42 40 42 43 44 44 46 43 41 45 42 42 43 42 40 | 1 | 3 | 1308 | 11.3 |
| 4 | no | 19 | - | 0 | 0 | $682,171 | $1,774,915 | $0 | 10 19 19 33 40 44 46 47 47 44 49 45 48 49 40 41 47 39 40 40 40 38 39 40 44 41 32 32 27 27 | 1 | 0 | 1210 | 9.7 |
| 5 | no | 13 | - | 0 | 17 | $1,112,043 | $697,707 | $0 | 11 15 33 36 44 43 48 43 41 39 37 39 39 39 39 41 38 38 41 40 | 1 | 3 | 1034 | 11.7 |
| 6 | no | 13 | - | 0 | 0 | $587,882 | $3,768,873 | $0 | 11 16 36 39 46 48 50 40 38 37 43 44 40 43 41 40 41 41 37 32 34 30 27 28 28 28 29 28 26 27 | 1 | 3 | 867 | 9.0 |
| 7 | no | 25 | - | 20 | 17 | $386,784 | $1,426 | $0 | 10 18 19 35 36 45 42 47 49 38 37 40 38 38 40 39 36 37 38 39 40 38 40 38 | 2 | 2 | 1119 | 11.3 |
| 8 | no | 19 | - | 49 | 13 | $141,301 | $3,633 | $0 | 10 19 22 26 39 46 45 49 48 44 41 38 40 44 38 36 36 33 34 | 1 | 3 | 625 | 11.4 |
| 9 | no | 13 | - | 0 | 37 | $921,902 | $841,362 | $0 | 10 19 27 35 41 43 45 39 37 40 39 40 36 38 39 39 | 2 | 3 | 889 | 10.5 |
| 10 | no | 20 | - | 0 | 22 | $584,309 | $876,318 | $0 | 11 15 22 36 38 44 44 40 36 39 40 43 41 44 42 41 38 40 38 41 38 39 38 39 42 41 38 | 1 | 3 | 1427 | 11.9 |
| 11 | no | 12 | - | 0 | 44 | $1,507,307 | $1,886,883 | $0 | 11 17 30 35 36 38 42 38 40 39 38 37 40 39 45 43 46 | 1 | 3 | 930 | 11.0 |
| 12 | no | 26 | - | 0 | 25 | $547,386 | $1,600,040 | $0 | 11 19 39 42 45 45 43 48 47 47 47 45 47 42 43 40 41 44 41 43 41 41 38 39 41 38 39 40 41 43 | 1 | 3 | 1656 | 11.8 |
| 13 | no | 20 | - | 0 | 0 | $669,121 | $2,857,353 | $0 | 12 24 30 46 41 38 43 38 41 39 39 41 43 44 43 46 44 44 46 37 39 39 43 42 44 40 40 39 39 32 | 1 | 3 | 1329 | 11.7 |
| 14 | no | 17 | - | 0 | 37 | $1,061,498 | $1,426,899 | $0 | 11 19 35 43 41 48 49 42 45 43 45 45 43 43 44 44 43 43 | 2 | 3 | 1047 | 10.8 |
| 15 | no | 23 | - | 0 | 0 | $552,038 | $1,848,242 | $0 | 11 26 37 41 41 46 41 50 46 48 47 44 48 43 43 44 44 42 45 43 45 47 46 42 44 39 46 48 35 31 | 1 | 1 | 1540 | 11.3 |
| 16 | no | 16 | - | 4 | 30 | $392,281 | $429,758 | $0 | 11 19 32 46 34 39 38 37 39 38 41 41 39 41 37 38 37 | 1 | 2 | 979 | 10.3 |
| 17 | no | 17 | - | 18 | 1 | $474,996 | $1,435,623 | $0 | 10 19 22 27 33 38 40 36 40 41 35 37 35 38 40 41 39 38 40 41 41 34 28 26 28 32 36 32 32 32 | 1 | 3 | 1008 | 10.7 |
| 18 | no | 23 | - | 0 | 16 | $1,675,847 | $2,187,166 | $0 | 11 14 23 46 45 47 45 46 44 38 43 39 40 45 39 39 41 44 44 40 43 46 39 41 40 41 41 45 45 43 | 1 | 3 | 1311 | 10.2 |
| 19 | no | 20 | - | 5 | 0 | $541,049 | $1,027,697 | $0 | 11 22 24 31 34 40 46 49 44 44 47 40 37 40 38 38 39 39 41 38 40 38 38 40 33 29 28 22 23 23 | 1 | 1 | 1018 | 10.0 |
| 20 | no | 19 | - | 0 | 0 | $547,193 | $4,053,345 | $0 | 11 19 30 35 40 45 50 48 49 52 50 42 46 45 44 43 44 45 42 42 44 42 45 42 44 40 39 34 30 30 | 2 | 3 | 1214 | 10.5 |
| 21 | yes | - | - | 330 | 1 | $921 | $650 | $0 | 10 12 9 8 7 6 5 7 10 12 12 10 9 9 8 8 7 7 7 7 7 7 7 7 7 7 7 6 7 7 | 1 | 1 | 0 | 4.8 |
| 22 | yes | - | - | 325 | 1 | $1,090 | $792 | $0 | 9 12 15 12 13 10 7 7 8 8 7 7 7 7 7 7 6 6 5 5 6 6 6 6 6 6 6 6 6 6 | 2 | 1 | 0 | 4.4 |
| 23 | yes | - | - | 229 | 1 | $0 | $2 | $0 | 11 20 25 20 18 23 19 19 18 13 13 8 9 7 5 5 4 4 4 4 3 3 4 4 4 4 3 3 3 3 | 1 | 0 | 52 | 6.6 |
| 24 | no | 14 | - | 0 | 41 | $1,168,295 | $1,615,514 | $0 | 11 20 31 33 39 38 36 45 42 41 43 42 42 40 42 43 42 48 46 47 44 45 40 44 | 1 | 3 | 1360 | 12.6 |
| 25 | no | 14 | - | 0 | 43 | $1,123,993 | $870,166 | $0 | 11 14 19 29 41 38 39 40 38 40 40 39 40 41 39 37 | 1 | 3 | 825 | 12.2 |
| 26 | no | 16 | - | 10 | 11 | $1,472,929 | $291,970 | $0 | 10 18 22 28 37 46 43 46 49 44 48 39 41 40 37 37 40 37 39 43 | 2 | 2 | 826 | 11.4 |
| 27 | no | 8 | - | 0 | 0 | $576,532 | $2,411,857 | $0 | 11 16 30 36 44 43 44 46 50 54 42 38 38 37 33 38 38 35 42 37 29 30 28 29 29 27 27 27 26 26 | 1 | 3 | 510 | 8.5 |
| 28 | no | 11 | - | 0 | 34 | $1,626,741 | $649,183 | $0 | 11 21 34 44 48 48 48 41 40 35 37 39 36 | 1 | 2 | 702 | 9.6 |
| 29 | no | 11 | - | 0 | 27 | $489,210 | $857,446 | $0 | 11 20 26 32 44 46 47 44 49 55 40 | 1 | 3 | 547 | 9.8 |
| 30 | no | 20 | - | 0 | 12 | $1,562,943 | $1,385,033 | $0 | 11 19 27 32 41 46 44 41 45 42 40 41 38 39 39 39 40 38 39 38 39 39 38 36 41 39 42 38 37 39 | 1 | 3 | 1330 | 11.3 |
| 31 | no | 15 | - | 1 | 43 | $733,638 | $197,655 | $0 | 11 18 27 40 44 43 46 50 41 43 44 48 45 39 39 40 37 40 41 41 40 | 1 | 4 | 1136 | 11.5 |
| 32 | no | 18 | - | 0 | 39 | $1,059,867 | $543,242 | $0 | 11 21 32 31 40 36 35 37 37 36 38 39 41 40 38 36 40 38 38 37 41 | 1 | 2 | 1099 | 11.3 |
| 33 | no | 18 | - | 0 | 20 | $1,467,607 | $1,770,369 | $0 | 12 17 32 41 47 51 46 39 44 42 41 43 43 40 44 43 43 41 44 44 45 | 1 | 3 | 1037 | 11.8 |
| 34 | no | 9 | - | 0 | 1 | $570,947 | $1,576,451 | $0 | 11 18 24 38 45 43 43 45 40 43 39 41 42 39 41 40 37 33 33 27 22 23 23 25 22 21 24 23 24 25 | 1 | 0 | 694 | 7.9 |
| 35 | no | 17 | - | 10 | 14 | $1,695,625 | $491,664 | $0 | 9 11 13 15 14 17 19 23 25 36 41 39 43 44 37 38 38 41 44 41 39 | 1 | 2 | 216 | 9.9 |
| 36 | no | 20 | - | 0 | 0 | $515,889 | $850,563 | $0 | 11 21 28 36 36 43 44 39 41 46 43 39 45 44 40 42 43 40 39 38 39 38 39 43 39 40 37 43 38 27 | 1 | 0 | 1336 | 10.9 |
| 37 | no | 20 | - | 0 | 21 | $1,015,458 | $947,357 | $0 | 12 16 26 34 45 46 46 50 51 51 52 53 44 46 45 42 44 43 46 40 41 39 37 | 1 | 3 | 1200 | 10.7 |
| 38 | no | 18 | - | 0 | 0 | $660,024 | $1,955,515 | $0 | 11 17 25 35 47 46 49 47 50 50 38 40 40 40 39 35 38 38 40 38 38 42 38 39 37 31 29 28 31 26 | 2 | 2 | 1131 | 10.6 |
| 39 | no | 23 | - | 2 | 0 | $533,653 | $1,320,267 | $0 | 11 20 23 37 44 48 51 44 47 41 36 37 40 37 35 38 36 38 40 38 41 40 41 37 38 41 46 39 37 31 | 1 | 3 | 1128 | 10.6 |
| 40 | no | 19 | - | 0 | 0 | $675,776 | $2,178,003 | $0 | 10 21 35 40 47 44 42 43 44 43 43 42 41 44 42 46 44 43 43 44 41 43 39 43 45 43 42 45 46 30 | 1 | 3 | 1313 | 10.8 |

timing: 200 games in 1485 s on 4 jobs


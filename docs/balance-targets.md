# Balance targets

PL-M9c (brief `docs/tasks/PL-M9c-balance-groundwork.md`, sub-tasks 7-9). Every calibration target set from PL-M3b to PL-M8b, spec §18's v1 targets and the guards that are not calibration targets, in one table. Each row's id is the calibration runner's (`plaza/balance/targets.py`): `make calibrate` reads every row it can measure and writes its reading and verdict to `calibration/calibration.md`. PL-M10 owns every band from here.

**Status** is one of:

- **met**: the row's current reading is inside its band;
- **known miss, owned by PL-M10**: a miss Reece recorded as PL-M10's, with the decision that made it one;
- **known miss, owned by PL-M20**: the same, for the next balance milestone (PL-M17's T-M17-1 and T-M17-3);
- **replaced**: by which row, why, and by whom;
- **reading**: no band was set (PL-M10 sets it);
- **guard**: an invariant checked by a test, listed for completeness; the runner does not read it.
- **reading (PL-M20)**: a 30-year reading PL-M13 recorded for PL-M20, which sets its band (`make calibrate-30`; report `docs/reports/PL-M13-readings.md`).

**Measured** names the player, seeds, horizon and switches (A agency, R rivals, C conflict, E events; "off" lists those turned off, everything else is on). The players are `plaza/balance/`'s: the earlier guards' frozen players and the five strategies. **Now** is PL-M10's reading on its merge candidate, from `docs/reports/PL-M10-calibration.md`, seeds 1-40; a row marked (PL-M10c) shows PL-M10c's merge candidate instead, from `docs/reports/PL-M10c-calibration.md` (section "Moved at PL-M10c" below) (PL-M9c's readings are in `docs/reports/PL-M9c-calibration.md`).

| Id | Target and band | Owner | Measured | At merge | Now (seeds 1-40) | Status |
| --- | --- | --- | --- | --- | --- | --- |
| T-M3c-1 | named shipments a month at stage 2: 1 to 2 | PL-M3c (sub-task 10; ADR PL-0011) | frozen logistics player; seeds 1-10; 20 years; off A R E | 1.04 (after PL-M4) | 0.29 a month over 1333 months (events-on 0.29, rivals-on 0.61) (PL-M10c) | known miss, owned by PL-M20 (Reece, 2026-12-19, PL-M10c decision 14): gating dirty costs on cash (ADR PL-0020 section 2) starves the frozen player, which hires without a budget; bounded at 0.29 in `targets.py`; the nightly test is a non-strict xfail |
| T-M3c-2 | named shipments a month at stage 3: 3 to 5 | PL-M3c (sub-task 10; ADR PL-0011) | as T-M3c-1 | 3.29 (after PL-M4) | 2.42 a month over 864 months (events-on 2.40, rivals-on 2.35) (PL-M10c) | known miss, owned by PL-M20 (Reece, 2026-12-19, PL-M10c decision 14): as T-M3c-1; bounded at 2.41 |
| T-M3c-3 | nothing named at stage 1 | PL-M3c | as T-M3c-1 | 0 | 0.00 named a month at stage 1 | met (PL-M10; guarded by the nightly calibration job) |
| T-M3c-4 | the named threshold rises with stage | PL-M3c (brief goal) | - | - | - | retired (Reece, 2026-12-13, PL-M10 decision 8): a means, not an end; the reference player's consignments do not grow with stage, so a rising value threshold cannot hold T-M3c-2, which stays the target. PL-M10b names each month's largest consignments by a count or percentile rule instead |
| T-M5a-1 | heat bites by year 3: the aggressive organisation raised (20 points) by December 2008, every seed | PL-M5a (decision 8; spec §18) | frozen aggressive player; 10 years; off E | 3/3 (seeds 1-3, 30 years) | 35/40 (band 34/40); seeds 1-10 10/10 (PL-M10c) | met (PL-M10; guarded by the nightly calibration job) |
| T-M5a-2 | the cautious player stays low (under 20 every December) | PL-M5a (decision 8) | frozen idle player; 10 years; off E | 3/3 (seeds 1-3, at most 18) | 38/40 (band 36/40); seeds 1-10 9/10 | met (PL-M10; guarded by the nightly calibration job) |
| T-M5a-3 | a crewed small lab reaches high in about two years; the start field stays low to raised | PL-M5a (decision 7) | a figure worked from the decay curve | about month 20; 16-20 at month 36 | not read | reading (no player) |
| T-M5b-1 | aggressive: an investigation by December of year 5 on at least 6 of 10 | PL-M5b (question 14) | frozen aggressive player; seeds 1-10; 10 years; off E | 10/10 | 40/40 (band 24/40); seeds 1-10 10/10 | met (PL-M10; guarded by the nightly calibration job) |
| T-M5b-2 | aggressive: a site or a leader-level member lost by December of year 8 on at least 6 of 10 | PL-M5b (question 14) | as T-M5b-1 | 6/10 | 26/40 (band 24/40); seeds 1-10 6/10 (PL-M10c) | met (PL-M10; guarded by the nightly calibration job) |
| T-M5b-3 | cautious: at most 2 cases a seed in 10 years, none past investigation | PL-M5b (question 14) | frozen idle player; 10 years; off E | 10/10 (0 cases) | 40/40 (band 40/40); seeds 1-10 10/10 | met (PL-M10; guarded by the nightly calibration job) |
| T-M7b-1 | passive: a plaza lost to a rival by December of year 6 on at least 6 of 10 | PL-M7 (sub-task 25; decision 21) | frozen passive player; seeds 1-10; 10 years; off E | 9/10; 37/40 | 24/40 (band 24/40); seeds 1-10 8/10 | met (PL-M10; guarded by the nightly calibration job) |
| T-M7b-2 | warlord: its all-out war ended within 24 months by its own rule on at least 6 of 10 | PL-M7 (sub-task 25; decision 21) | frozen warlord player; seeds 1-10; 10 years; off E | 10/10 | 29/40 (band 24/40); seeds 1-10 7/10; war months median 3, longest 35 | met (PL-M10; guarded by the nightly calibration job) |
| T-M7b-3 | the nightly campaign: seeds 1-10 reach December 2035 | PL-M7 (decision 28) | the nightly test, passive through the save | seed 6 fails | seeds 1-40 played in memory reach December 2035 (PL-M10 phase 1); the nightly reads seeds 1-10 | guard; seed 6's xfail removed (PL-M10 decision 6) |
| T-M7c-1 | cocaine the largest revenue line over 2006-2009, on each of seeds 1-10 | PL-M7c (decision 9) | frozen imports player; 11 years; off A C E | 10/10; 35/40 | 38/40 (band 38/40); seeds 1-10 10/10 (PL-M10c) | met (PL-M10; guarded by the nightly calibration job) |
| T-M7c-2 | heroin's share lower in 2014-2016 than in 2010-2012 | PL-M7c | - | 7/10 | - | replaced by T-M7c-3 (Reece, 2026-12-09, PL-M7c decision 10) |
| T-M7c-3 | fentanyl over heroin higher in 2014-2016 than in 2013, at most 3 misses on seeds 1-10 | PL-M7c (decision 10) | as T-M7c-1 | 1 miss of 9 scored | rises on 27 of 38 scored (band 70%) (PL-M10c) | met (PL-M10c: 27 of 38 scored, 71%; fix 2a moved it); at PL-M10 met within noise, two seeds short (PL-M10 decision 16); a reading in the nightly, PL-M10b's |
| T-M7d-1 | heavy cut above none in year 1 and below over years 4-10, on at least 34 of 40 | PL-M7d (decision 13) | frozen imports player, every cut at one level; off A C E | 35/40 | 35/40 (PL-M10c) | met (PL-M10; guarded by the nightly calibration job) |
| T-M7d-2 | heavy cut below none in every year 4-10 | PL-M7d | - | 3/40 | - | replaced by T-M7d-1 (Reece, 2026-12-10, PL-M7d decision 13) |
| T-M8-1 | the director within its caps (slots, critical gap, storylines) | PL-M8 | every player with events on | 0 breaches | 0 breaches over 360 games | met (PL-M10; guarded by the nightly calibration job) |
| T-M8-2 | events a year and criticals, by player | PL-M8, PL-M8b | every player with events on | readings | idle 5.5/yr, 12 critical; agency_aggressive 9.5/yr, 86 critical; warlord_7b 9.4/yr, 55 critical; passive 5.8/yr, 52 critical; cautious 7.7/yr, 13 critical; aggressive 10.7/yr, 71 critical; launderer 7.6/yr, 22 critical; warlord 10.7/yr, 69 critical; importer 10.4/yr, 40 critical (PL-M10c) | reading (PL-M10 sets the band) |
| T-M9c-1 | solvency: at most 2 seeds a strategy with three insolvent months after the planner's own growth | PL-M9c (Reece, 2026-12-12, decision 3) | the five strategies; 10 years; events off and on | - | cautious: running loss [11, 22, 23, 26, 32, 35], shock [7, 23, 32]; aggressive: growth [17, 23, 39], running loss [21, 22, 23], shock [1, 2, 7, 16, 17, 19, 21, 26, 29, 30, 31, 32, 34, 35, 38]; launderer: running loss [11, 21, 22, 26, 32, 35], shock [7, 11, 23, 32]; warlord: growth [17, 23, 39], running loss [21, 22, 23], shock [2, 7, 8, 16, 19, 21, 30, 31, 32, 34, 35, 38]; importer: running loss [21, 22, 23, 35] (PL-M10c) | met within noise (PL-M10c decision 15): aggressive and warlord read growth on 3 seeds (17, 23, 39), one over the band; bounded at 3 in `targets.py`; PL-M20's; from PL-M20 item 20 a known miss at 4 until its phase 2 closes |
| T-M9c-2 | the earlier players rebuilt on the planner: insolvency by cause | PL-M9c (decision 4) | rebuilt logistics, aggressive, warlord, imports; off E (imports A C E) | - | logistics: growth [34, 35], running loss [1, 7, 8, 9, 21, 22, 23, 25, 26, 28, 32, 34], shock [7, 8, 11, 25, 26, 28]; agency_aggressive: growth [22, 23, 35], running loss [7, 8, 21, 22, 23, 35], shock [7, 8, 28, 34]; warlord_7b: growth [22, 35], running loss [8, 9, 11, 21, 22, 26, 28, 35], shock [7, 8, 11]; imports: growth [35], running loss [21, 22] (PL-M10c) | reading |
| T-S18-1 | a competent cautious strategy survives in most seeds (24 of 40) | spec §18 | cautious strategy; 10 years; everything on | - | 38/40 (band 32/40); seeds 1-10 9/10; cautious 38/40 | met (PL-M10; guarded by the nightly calibration job) |
| T-S18-2 | an aggressive strategy grows faster but is captured or deposed more often | spec §18 | cautious and aggressive strategies | - | 36/40 paired seeds (band 32/40); events off 36/40 (PL-M10c) | met (PL-M10; guarded by the nightly calibration job) |
| T-S18-3 | heat bites by the third year | spec §18 | aggressive strategy | - | 40/40 (band 34/40); seeds 1-10 10/10; aggressive 40/40 | met (PL-M10; guarded by the nightly calibration job) |
| T-S18-4 | an aggressive strategy is captured or deposed more often: 12-28 of 40 by December 2016, at least 8 more than cautious | PL-M10 (brief question 5; spec §18) | cautious and aggressive strategies; 11 years; events on (off beside) | - | aggressive 13/40 against cautious 2/40 (band 12-28, at least 8 more); events off 13 against 2 | met (PL-M10; guarded by the nightly calibration job) |
| T-M10-1 | laundering pays: the launderer's clean wealth (clean cash and the leader's account) above cautious's at December 2016 on 28 of 40 paired seeds | PL-M10 (question 6) | launderer and cautious strategies; 11 years; events on | - | 40/40 paired seeds (band 28/40) | met (PL-M10; guarded by the nightly calibration job) |
| T-M10-2 | laundering at plausible is safe: no front case reaches action by December 2016 on 36 of 40 | PL-M10 (question 6) | launderer strategy; 11 years; events on | - | 37/40 (band 36/40); seeds 1-10 9/10 | met (PL-M10; guarded by the nightly calibration job) |
| T-M10-3 | laundering above it is not: at 150% of plausible, a front case or audit by December 2011 on 24 of 40 | PL-M10 (question 6) | `launderer_over` probe; 11 years; events on | - | 35/40 (band 24/40); seeds 1-10 8/10 | met (PL-M10; guarded by the nightly calibration job) |
| T-M10-4 | no product line is a trap: every line a strategy sells has a positive margin a lot over 2006-2016, 36 of 40 for each strategy | PL-M10 (question 6) | the five strategies; 11 years; events on | - | cautious 40/40; aggressive 37/40 (losing: fentanyl 1, methamphetamine 2); launderer 40/40; warlord 36/40 (losing: fentanyl 2, methamphetamine 2); importer 37/40 (losing: methamphetamine 3) (band 36/40 each) (PL-M10c) | met (PL-M10; guarded by the nightly calibration job); from PL-M20 item 20 a known miss at 35 of 40 until its phase 2 closes |
| T-M10-5 | a war lasts: the warlord strategy's first war runs at least 3 months on 24 of 40 | PL-M10 (question 6; PL-M7 decision 21) | warlord strategy; 11 years; events on | - | 24/40 (band 24/40); seeds 1-10 7/10 | met (PL-M10; guarded by the nightly calibration job) |
| T-M10-6 | the council keeps a competent leader: cautious deposed by December 2016 on at most 4 of 40 | PL-M10 (question 6) | cautious strategy; 11 years; events on | - | 40/40 (band 36/40); seeds 1-10 10/10 | met (PL-M10; guarded by the nightly calibration job) |
| T-M10-7 | events a year: a game's mean 4-9 for cautious and launderer, 7-14 for aggressive, warlord and importer, on 36 of 40 each | PL-M10 (question 6; T-M8-2's band) | the five strategies; 11 years; events on | - | cautious 37/40 in 4-9 (mean 7.7); launderer 39/40 in 4-9 (mean 7.6); aggressive 38/40 in 7-14 (mean 10.7); warlord 38/40 in 7-14 (mean 10.7); importer 38/40 in 7-14 (mean 10.4) (PL-M10c) | met (PL-M10; guarded by the nightly calibration job) |
| T-M10-8 | critical events: at most 2 in any year and 5 in a game, on 38 of 40 for each strategy | PL-M10 (question 6; PL-M8b follow-up 3) | the five strategies; 11 years; events on | - | cautious 40/40 (most 3); aggressive 40/40 (most 5); launderer 40/40 (most 4); warlord 40/40 (most 5); importer 40/40 (most 4) (band 38/40 each) (PL-M10c) | met (PL-M10; guarded by the nightly calibration job) |
| T-M10-9 | the December choice weights own heat over product level: over the rows at the open line, heat terms carry at least twice the product-level term's utility; and the frozen aggressive player making only methamphetamine or only cannabis gives T-M5b-1 within 4 seeds of each other | PL-M10 (sub-task 3) | frozen aggressive and idle players, and the aggressive one making one product (`CannabisOnly`, `MethOnly`); 11 years; off E | - | heat 16,631,159 against product level 1,544,791 (10.77x; band 2x); T-M5b-1 making only methamphetamine 40, only cannabis 40 (band: within 4) (PL-M10c) | met (PL-M10; guarded by the nightly calibration job) |
| T-M10-10 | the start pays its way: on every seed 1-40, the starting position covers its first year's payroll from home-plaza tax and sales, less supply, site running, logistics and plaza upkeep, with tolls received left out | PL-M10 (Reece, 2026-12-13, decision 11) | the idle instrument (`FrozenIdle`, no action); first year; off E | - | 40/40 (band 40/40); least margin $3,224 | met (PL-M10; guarded by the nightly calibration job) |
| T-M17-1 | automate everything works: the delegator's median revenue to date 0.85x to 1.2x the cautious strategy's, and survival at least cautious's less 4 of 40 | PL-M17 (question 4; TST §40.10) | `delegator` (cautious to December 2007, then every area automated, proposals answered) against `cautious`; seeds 1-40; 11 years; events on | 1.53x ($1,378,826 against $902,866); survived 38/40 against 38/40 | 1.53x ($1,378,826 against $902,866); survived 38/40 against 38/40 | known miss, owned by PL-M20 (Reece, 2026-12-19, PL-M17 decision 14): too good, not too weak |
| T-M17-2 | staff matter: with score-8 owners median revenue at least 20% below the score-15 run's, and seizures or heat-band months worse on at least 24 of 40 paired seeds | PL-M17 (question 4) | `delegator/weak` against `delegator/strong` (owners' true area scores set to 8 and 15 by a balance-only tool); as T-M17-1 | 29% below ($1,499,280 against $2,120,650); worse on 28/40 | 29% below ($1,499,280 against $2,120,650); worse on 28/40 | met (PL-M17) |
| T-M17-3 | workload matters: one owner for all five areas earns at least 10% less than the spread | PL-M17 (question 4) | `delegator/one` (every area to the second-in-command) against `delegator` (4 owners); as T-M17-1 | 3% less ($1,339,450 against $1,378,826) | 3% less ($1,339,450 against $1,378,826) | known miss, owned by PL-M20 (Reece, 2026-12-19, PL-M17 decision 14) |
| T-M17-4 | a calm inbox: at most 2 proposals a month (median), and at most 10 other items a month besides the digest | PL-M17 (question 4) | `delegator`, January 2008 to December 2016; as T-M17-1 | median 0 proposals; median 4 other items | median 0 proposals; median 4 other items | met (PL-M17) |
| T-M17-5 | the leader's own actions a month fall by at least 80% after automating | PL-M17 (question 4) | `delegator`, 2006-2007 against 2008-2016; as T-M17-1 | 3.45 a month before, 0.61 after (82% fewer) | 3.45 a month before, 0.61 after (82% fewer) | met (PL-M17) |
| T-M11-1 | research pays: the researcher's median revenue to date less its research spending at least 1.05x the cautious strategy's, and survival at least cautious's less 4 of 40 | PL-M11 (question 6) | `researcher` (cautious, plus research from January 2007 paid from spare cash: nodes reaching sales that a year's sales recoup) against `cautious`; seeds 1-40; 11 years; events on | 1.05x ($950,925 against $904,619; research $48,000); survived 39/40 against 38/40 | 1.05x ($950,925 against $904,619; research $48,000); survived 39/40 against 38/40 | met (PL-M11) |
| T-M11-2 | concealment decays: Concealment I has lost at least half its effect by December 2020 (the agency's interdiction two levels above its rating of 2) on at least 30 of 40 seeds; a reading for PL-M20 if it misses | PL-M11 (question 6) | the agency's interdiction level at December 2020, read from the first 30-year strategy's games (the level is the world's); seeds 1-40; 30 years | level 4 or more by December 2020 on 38/38 seeds still playing (band 30/40); median level 4 | level 4 or more by December 2020 on 38/38 seeds still playing (band 30/40); median level 4 | met (PL-M11) |
| T-M11-3 | rivals research: nodes per live rival at December 2016 and December 2035 (median, mean, and live rivals knowing a node) | PL-M11 (question 6) | the five strategies' 30-year games (`make calibrate-30`); seeds 1-40; at 2016 the 11-year games read the same | 2016: median 0, mean 0.1; 64 of 955 live rivals know a node; 2035: median 0, mean 0.1; 38 of 600 | 2016: median 0, mean 0.1; 64 of 955 live rivals know a node; 2035: median 0, mean 0.1; 38 of 600 | reading (PL-M20) |
| T-M11-4 | year-30 months under 500 ms with the player researching in every branch it can and the rivals researching as their cash allows | PL-M11 (question 6) | `make check-timing` alone: decision 18's load, seed 7, rivals' cash gate lifted from January 2026, a project in each branch the player can from the end of year 29 | year 30 mean 103 ms, max 134 ms with six projects running and one rival knowing 7 nodes (against 104 and 139 ms without research, the same run) | year 30 mean 103 ms, max 134 ms (`make check-timing` alone); after merging PL-M16, mean 110 ms, max 168 ms and mean 103 ms, max 143 ms in two runs | guard; met (PL-M11) |
| T-M18-1 | nothing breaks without a family: with the setting none the family phase draws nothing | PL-M18 (question 12) | a test (`tests/unit/test_family.py`) | - | - | guard |
| T-M18-2 | family time matters: at default family time the relationship stays above 50 to December 2016 on at least 32 of 40; with family time 0 the partner leaves on at least 24 of 40 | PL-M18 (question 12; TST §45.2) | `cautious/family` (partner and children, default time) and `aggressive/neglect` (a partner, family time 0); seeds 1-40; 11 years; events on | bond above 50 on 40/40; the partner left on 40/40 | bond above 50 on 40/40; the partner left on 40/40 | met (PL-M18) |
| T-M18-3 | stress bites the reckless: the aggressive strategy burns out by December 2016 on at least 16 of 40, the cautious strategy on at most 8 | PL-M18 (question 12; TST §32.1) | `aggressive` and `cautious`; seeds 1-40; 11 years; events on; a burnout counts only if it began in the leader's own term | aggressive 2/40; cautious 0/40 | aggressive 2/40; cautious 0/40 | miss, carried to PL-M20 (PL-M18 decision 14; for Reece's ruling): sim-core's recovery of 8 a month outruns the brief's sources; tuning them to 10/6/8/4 moved nothing |
| T-M18-4 | heirs succeed: an heir succeeds at least once in dynasty runs to 2065 | PL-M18 (question 12) | `DynastyFamily` (cautious with a family, heirs brought in and promoted, dynasty at New game); seeds 1-40; 60 years | heirs succeeded in 5 of 40 runs | heirs succeeded in 5 of 40 runs | reading (PL-M20) |
| T-M18-5 | the temper: `delegator/cautious` against `delegator`, months with heat raised or worse and median revenue to date | PL-M18 (question 12) | `delegator/cautious` (every owner cautious) against `delegator`; seeds 1-40; 11 years; events on | 0.72x steady's median revenue ($976,027 against $1,350,109); months raised or worse median 82 against 86 | 0.72x ($976,027 against $1,350,109); raised months 82 against 86 | reading (PL-M20) |
| T-M18-6 | dynasty runs: seeds 1-10 reach December 2065 or end by a recorded game over | PL-M18 (question 12) | the nightly `tests/integration/test_dynasty_nightly.py` | 7 reach 2065, 3 end with no successor | 7 reach 2065, 3 end with no successor | guard |
| T-G-1 | turn-time budgets: year-30 months under 500 ms, 360-month mean under 250 ms | PL-M3a.1 | `make check-timing`, nightly | met | year 30 mean 115 ms, max 151 ms (`make check-timing` alone, seed 7 from PL-M13: seed 9's load ends on turn 295 with the history to 2025; 118 and 155 ms on seed 9 at PL-M10); with every area automated (PL-M17), mean 131 ms, max 160 ms against 121 ms and 163 ms; with research running (PL-M11, T-M11-4), mean 103 ms, max 134 ms against 104 ms and 139 ms in the same run; the 360-month mean is the nightly's | guard; met at PL-M10, PL-M13, PL-M17 and PL-M11 |
| T-M13-1 | the generated calendar: entries by kind a game, 2026-2035 (mean, range) | PL-M13 (sub-task 9; ADR PL-0019) | the seed's calendar, read from the five strategies' games; seeds 1-40 | - | 9.5 entries a game (7-12): surge 1.7, precursor control 1.9, debate failed 1.7, passed 1.1, takedown 1.1, analytics era 1.0, asset-tracing era 1.0 (report `PL-M13-readings.md`) | reading (PL-M20) |
| T-M13-2 | each strategy's survival, an active organisation, at December 2025 and December 2035, with the first leader in office and how often it was deposed (PL-M20's measure; neither convicted nor deposed before) | PL-M13 (sub-task 9) | the five strategies; seeds 1-40; 30 years; everything on | - | 2025 / 2035: cautious 35/35, launderer 28/27, importer 10/3, warlord 10/2, aggressive 7/2 (of 40) | reading (PL-M20) |
| T-M13-3 | revenue share by product in 2017-2025 and 2026-2035, and fentanyl over heroin | PL-M13 (sub-task 9) | as T-M13-2 | - | 2017-2025 / 2026-2035: cautious and launderer cannabis 100%; aggressive fentanyl 53/50%, heroin 42/49% (fentanyl/heroin 1.2/1.0); warlord 1.2/1.1; importer cocaine 36/41%, fentanyl 36/35% (1.4/1.5) | reading (PL-M20) |
| T-M13-4 | the agency's budget and pressure bands at December 2025 and December 2035 (median) | PL-M13 (sub-task 9) | as T-M13-2; the games still running that December | - | budget lavish for every strategy at 2025 and 2035 (lavish from 2010: the band saturates); pressure 2025 / 2035: cautious and launderer moderate/low, aggressive, warlord and importer high/moderate | reading (PL-M20) |
| T-M13-5 | events a year and criticals, 2017-2035, by strategy | PL-M13 (sub-task 9) | as T-M13-2; the years each game played | - | cautious 6.3/yr, 0.02 critical; launderer 6.2, 0.04; aggressive 9.9, 0.19; warlord 9.6, 0.16; importer 10.0, 0.20 | reading (PL-M20) |
| T-M12-1 | the substituter's synthetic revenue against the aggressive strategy's, 2017 on, years both still play | PL-M12 (sub-task 6; ADR PL-0022) | `substituter` against `aggressive`; seeds 1-40; 30 years; everything on | pooled 1.36x ($146.5m against $108.1m, 433 game-years); median of 29 seeds 1.11x | pooled 1.36x ($146.5m against $108.1m, 433 game-years); median of 29 seeds 1.11x | reading (PL-M20) |
| T-M12-2 | the first through's share of its product's lots sold, the 12 months before and after | PL-M12 (sub-task 6; ADR PL-0022) | the five strategies (a rival first) and `substituter` (the player first); as above | a rival first 25.9% to 30.5% (medians of 961 races; rose in 910); the player first 4.5% to 13.8% (56 races; rose in 23; in 22 it sold none the year after) | a rival first 25.9% to 30.5% (medians of 961 races; rose in 910); the player first 4.5% to 13.8% (56 races; rose in 23; in 22 it sold none the year after) | reading (PL-M20) |
| T-M12-3 | rivals through each substitution before it opens to all, and the leader's margin | PL-M12 (sub-task 6; ADR PL-0022) | the five strategies; as above | a family completed early / races opened, median rivals through, median margin: fentanyl second 166/191, 2, 3 months; third 131/177, 1, 5; fourth 76/166, 1, 1; methamphetamine third 181/183, 2, 2; fourth 171/181, 2, 2; fifth 119/166, 2, 2; generated families in the report | a family completed early / races opened, median rivals through, median margin: fentanyl second 166/191, 2, 3 months; third 131/177, 1, 5; fourth 76/166, 1, 1; methamphetamine third 181/183, 2, 2; fourth 171/181, 2, 2; fifth 119/166, 2, 2; generated families in the report | reading (PL-M20) |
| T-M12-4 | lots made by a family that does not substitute, the 12 months before and after each dated control | PL-M12 (sub-task 6; ADR PL-0022) | the five strategies, labs that worked the family through both years; as above | Oct 2017: 74% to 75% of the lots set out to make (8 games); May 2024: 67% to 63% (5); Nov 2023 and Nov 2025: 1 and 3 games | Oct 2017: 74% to 75% of the lots set out to make (8 games); May 2024: 67% to 63% (5); Nov 2023 and Nov 2025: 1 and 3 games | reading (PL-M20) |
| T-M14-1 | the seeds on which the corridors player enters a new region, and the Andean one | PL-M14 (sub-tasks 22-23; ADR PL-0015) | `corridors` (`plaza/balance/world_players.py`); seeds 1-40; 30 years; everything on | a first region by December 2016 on 16/40 seeds, by December 2035 on 17/40; the Andean region on 0/40; survives to December 2035 on 8/40 | a first region by December 2016 on 16/40 seeds, by December 2035 on 17/40; the Andean region on 0/40; survives to December 2035 on 8/40 | reading (PL-M20) |
| T-M14-2 | Europe's share of the exporter's sales, and the cash left there | PL-M14 (sub-tasks 22-23; ADR PL-0015) | `exporter` (`plaza/balance/world_players.py`); as above | Europe opened by December 2016 on 37/40 seeds; its share of sales median 39% (0-86%); cash left in Europe at the end median $166,905; survives to December 2035 on 7/40 | Europe opened by December 2016 on 37/40 seeds; its share of sales median 39% (0-86%); cash left in Europe at the end median $166,905; survives to December 2035 on 7/40 | reading (PL-M20) |
| T-M14-3 | each market's price at December 2035 against the price without the walk | PL-M14 (sub-tasks 22-23; ADR PL-0015) | every 30-year game still running in December 2035 | median (range): US Southwest 100% (82-117%), US Midwest 99% (87-113%), US East 100% (85-113%), Europe 100% (87-116%) | median (range): US Southwest 100% (82-117%), US Midwest 99% (87-113%), US East 100% (85-113%), Europe 100% (87-116%) | reading (PL-M20) |
| T-M16-1 | reach's cost as a share of dirty spending | PL-M16 (sub-task 10; ADR PL-0016) | `influence/reach` (the aggressive strategy buying police and courts reach 3 where it holds, customs 3 at ports and crossings it may buy, while it holds 12 months of the bill) against `aggressive`; seeds 1-40; 10 years | - | 17.9% (median game 15.3%) against 0%; 35 of 40 active at December 2015 against 39 (report `PL-M16-readings.md`) | reading (PL-M20) |
| T-M16-2 | named shipments seized a month, with and without reach | PL-M16 (sub-task 10) | as T-M16-1 | - | 0.58 against 0.78 a month; seized of named 16.5% against 16.9% (lower on 21 of 40 seeds) | reading (PL-M20) |
| T-M16-3 | cases reaching action, and convictions, a game, with and without reach | PL-M16 (sub-task 10) | as T-M16-1 | - | to action 17.55 against 20.25; convictions and pleas 7.60 against 8.75 (fewer on 21 seeds, more on 9) | reading (PL-M20) |
| T-M16-4 | lines turned and lines exposed a game | PL-M16 (sub-task 10) | as T-M16-1 | - | turned 0.28 (0-2); exposed 5.17 (0-13) | reading (PL-M20) |
| T-M19-1 | lawful exits by December 2035, and the median year, by strategy | PL-M19 (sub-task 10; ADR PL-0018) | the five strategies plain and with the exit overlay, and `launderer-to-exit` (`plaza/balance/exit_reference.py`); seeds 1-40; 30 years; events on | - | `launderer-to-exit` 24 of 40 (2026); `cautious/exit` 28 (2027); `launderer/exit` 21 (2028); `aggressive/exit`, `warlord/exit` and `importer/exit` 0; the five plain strategies 0 by construction (report `PL-M19-readings.md`) | reading (PL-M20) |
| T-M19-2 | failed reviews, by the condition that broke | PL-M19 (sub-task 10) | as T-M19-1 | - | `launderer-to-exit` heat 9, clean years 3, hidden case 2, case 1; `cautious/exit` heat 7, clean years 5; `launderer/exit` heat 25, case 7, clean years 5, hidden case 1 | reading (PL-M20) |
| T-M19-3 | clean wealth retained at the end, median of the games that exit | PL-M19 (sub-task 10) | as T-M19-1 | - | `launderer-to-exit` $11.2M; `cautious/exit` $10.6M; `launderer/exit` $13.7M | reading (PL-M20) |
| T-M19-4 | the score, median by strategy | PL-M19 (sub-task 10) | as T-M19-1 | - | `launderer-to-exit` 474, `cautious/exit` 470, `launderer/exit` 488; plain: cautious 328, aggressive 342, launderer 402, warlord 363, importer 370 | reading (PL-M20) |
| T-M15-1 | sit-downs held, and how they end, by counterpart | PL-M15 (sub-task 10; ADR PL-0023) | the five strategies plain, eager (`/sitdowns`) and sparing (`/sparing`), and `importer` with a council by word or at sit-downs (`plaza/balance/sitdown_reference.py`); seeds 1-40; 30 years; events on | - | suppliers agree 97-100%, producers 97%, tolls 76-79%, council 98%; the eager overlay holds 159-413 a game, the sparing one 79-111 (report `PL-M15-readings.md`) | reading (PL-M20) |
| T-M15-2 | months at war a game, and the median truce agreed at a sit-down | PL-M15 (sub-task 10) | as T-M15-1 | - | plain 2.7-7.8, sparing 0.5-1.8, eager 0.8-3.1; median truce 12 months | reading (PL-M20) |
| T-M15-3 | supply cost a lot, import price a lot and rivals' toll, with and without sit-downs | PL-M15 (sub-task 10) | as T-M15-1 | - | `importer` $584, $488 and 10.8% plain; $557, $471 and 10.0% sparing; $394, $456 and 8.7% eager (shorter games) | reading (PL-M20) |
| T-M15-4 | December tribute and expansion motions passed, lobbying by word and at sit-downs | PL-M15 (sub-task 10) | as T-M15-1 | - | 64% (927 of 1,454) by word; 54% (786 of 1,450) at sit-downs | reading (PL-M20) |
| T-M15-5 | survival to December 2035, and the leader's mean heat | PL-M15 (sub-task 10) | as T-M15-1 | - | plain 16-38 of 40, heat 1-9; sparing 13-34, heat 7-15; eager 5-29, heat 12-54 | reading (PL-M20) |

## PL-M10's bands (Reece, 2026-12-12)

PL-M10 (brief `docs/tasks/PL-M10-v1-balance.md`, approved with every default) judges every row on seeds 1-40, with its band written as a share of 40 (PT CLAUDE.md §12 rule 1, by analogy); seeds 1-10 are shown beside for history. The runner (`plaza/balance/targets.py`) reads these bands:

| Id | Band from PL-M10 |
| --- | --- |
| T-M3c-1 to T-M3c-3 | as written (pooled named shipments a month, seeds 1-10, 20 years) |
| T-M3c-4 | retired (PL-M10 decision 8); T-M3c-2 stays the target |
| T-M5a-1 | 34 of 40 |
| T-M5a-2 | 36 of 40, every December to 2016 |
| T-M5b-1, T-M5b-2 | 24 of 40 |
| T-M5b-3 | 40 of 40 (cases opened in the first 10 years) |
| T-M7b-1, T-M7b-2 | 24 of 40 |
| T-M7c-1 | 38 of 40 (question 3: "each of seeds 1-10" widened by Reece's decision) |
| T-M7c-3 | 70% of the seeds that open fentanyl |
| T-M7d-1 | 34 of 40, as written |
| T-S18-1 | 32 of 40, to December 2016, neither convicted nor deposed |
| T-S18-2 | 32 of 40 paired seeds: more members and revenue to date than cautious at December 2008 |
| T-S18-3 | 34 of 40 |
| T-S18-4 and T-M10-1 to T-M10-10 | as their rows say |

Spec §18's rows and T-M10-1 to T-M10-8 are judged on the strategies with events on, and read with events off beside them (question 7).

## PL-M20's headline targets (Reece, 2026-12-27)

PL-M20 (brief `docs/tasks/PL-M20-v2-balance.md`) sets these for v2, over January 2006 to December 2035, seeds 1-40, thirty years, events on, with events off read beside them. **"Survives"** (Reece, 2026-12-27) is an active organisation in December 2035: at least one active member and revenue earned that year, successors included; the first leader still in office is printed beside it. The "Now" column was read before that measure was set, on the first leader. The runner reads them (`plaza/balance/v2.py`, `calibrate --years 30`); the brief calls them H-1 to H-8. The nightly plays the headline players with events on and guards the rows already inside their bands (`GUARDED_30`); the full set, with events off, runs on Sundays and at each phase's close. T-M20-8 is read by `make check-timing`. "Now" is `b6a1dc0`, played for the brief; "report" marks an earlier milestone's figure. Question numbers are the brief's.

| Id | Target | Proposed band | Now (events on) | Against the band |
| --- | --- | --- | --- | --- |
| T-M20-1 | A cautious strategy survives to 2035 | an active organisation in December 2035 on ≥ 28/40 | 34/40 (campaign running: 38) | inside |
| T-M20-2 | An aggressive strategy grows faster but falls clearly more often | (a) revenue to date above cautious's at December 2008, 2016 and 2035 on ≥ 32/40 paired seeds; (b) fallen (no active organisation) by 2035 on at least 12 more seeds than cautious; (c) and on at most 34/40, so a bold game can be won (question 3) | (a) 40, 38, 38; (b) 37 against 6, 31 more; (c) 37 | (a), (b) inside; **(c) out** |
| T-M20-3 | The launderer-to-exit strategy exits, but not always | exits on 10-25 of 40; at least 60% of failed reviews break on heat or scrutiny (question 7) | 24 of 40; heat 9, clean years 3, hidden case 2, known case 1: 80% | inside, one seed from the top |
| T-M20-4 | Each strategy with research beats itself without it | per strategy: median revenue less research spending above 1.00x its plain self, ahead on ≥ 24/40 paired seeds, and survival no more than 4 seeds lower | cautious 1.05x, 29 seeds; aggressive 1.26x, **23**; launderer 1.15x, 26; warlord 1.24x, **23**; importer 1.20x, 26. Survival +3, -1, -4, 0, -2 | three inside; **aggressive and warlord out by one seed** |
| T-M20-5 | Every corridor is within reach, and force works | (a) Andean, Pacific and Caribbean each entered, and US Midwest, US East and Europe each opened, by December 2035 on ≥ 24/40 by at least one reference player; (b) by force: a first plaza held abroad by December 2016 on ≥ 20/40, within 60 months (median) of the first attack toward it (question 4) | (a) Pacific 17, Andean 0, Caribbean 0, US Midwest 0, US East 0, Europe 37 (exporter); (b) region entered by 2016 on 16; months and holds not read yet | **out**, Europe apart |
| T-M20-6 | Sit-downs are worth their heat, and no counterpart nearly always agrees | (a) over the five strategies at one sit-down a quarter, organisations active in 2035 no more than 4 of 200 below plain play, and median revenue at least equal; (b) each counterpart agrees on 40-90% of sit-downs | (a) 103 of 200 against 124; revenue not read; (b) suppliers 97-100%, producers 97%, council 98%, tolls 76-79%, truces 82-88% (report) | **out**, tolls and truces apart |
| T-M20-7 | Delegation earns within its band | T-M17-1 (0.85x to 1.2x cautious's revenue, survival within 4) and T-M17-3 (one owner earns ≥ 10% less), both at December 2016 as Reece set them; December 2035 printed beside | 1.49x; 1% less | **out**, both |
| T-M20-8 | Year 30 stays fast | every month under 500 ms with every corridor, market and both agencies live, run alone, fastest of three | mean 285 ms, slowest month 369 ms (this container) | inside |

## Notes on the rows

- **PL-M3b** set no target (placeholders only). Its follow-up, "read production against headcount" (decision 18), is PL-M10's.
- **Frozen players.** Every earlier guard keeps the player it was calibrated on, frozen in `plaza/balance/frozen.py` (Reece, 2026-12-12: PL-M9c decisions 2 and 4). A unit test shows each plays the same game as its original in `tests/`, so these rows read exactly as on `main`. The same players rebuilt on the planner are readings only (T-M9c-2); on them T-M5a-1, T-M5b-1, T-M7c-1 and T-M7d-1 left their bands (brief, Decisions made 4).
- **T-M3c-1 to T-M3c-3.** Rebuilt on the planner, the logistics player hires only what it can pay, and with agency, rivals and events off its economy loses money on every seed: it never passes stage 1 in 20 years on seeds 1-10, so the guard could not be read. The frozen player reaches stage 3 by hiring while it owes pay (PL-M5b decision 17, PL-M7c decision 12), a known defect it keeps as an instrument. The readings with events on and with rivals on are PL-M10's inputs (PL-M8 decision 18, PL-M7a decision 18).
- **T-M5a-1 to T-M5a-3** were read over 30 years on seeds 1-3 at PL-M5a; the runner reads T-M5a-1 and T-M5a-2 over 10 years on seeds 1-40, where both miss on `main` as on this branch. T-M5a-3 is a figure worked from the decay curve (PL-M5a decision 7: a crewed small lab reaches high at about month 20; the start field stays low, about 16-20 at month 36), not a player's reading.
- **T-M5b-1 to T-M5b-3** were set with no events, rivals or conflict in the game; since PL-M8 every earlier target is measured with events off (Reece, 2026-12-09, PL-M8 question 7). The drift section reads them at each merge since PL-M5b.
- **T-M7b-2** is met as written at PL-M7b, but every war ended in its first or second month (PL-M7b decision 21): "a richer warlord script is for PL-M10". PL-M9c's `warlord` strategy is that script.
- **T-M7d-1** plays PL-M7c's import player twice a seed, every cut at none and at heavy.
- **T-M9c-1** is this milestone's solvency target, as Reece decided on 2026-12-12 (PL-M9c decision 3): a run of three insolvent months is classed by its cause (growth the planner granted in the three months before; a loss it could not see, such as a raid, a seizure or a war's taken plaza; otherwise a running loss).
- **Events on and off** give the same outcome for every player and strategy except PL-M3c's frozen player over 20 years: events left to the answers phase's default change no balance in 60 months (seeds 3; cautious, aggressive, frozen logistics). An input for PL-M10's event bands.
- **Spec §18** ("v1 targets to December 2016") is read at December 2015, 10 years (brief question 7), on the five strategies with every system on. "Most seeds" is PL-M5b's convention, at least 6 in 10 (24 of 40); "grows faster" is the aggressive strategy's median members and revenue in year 10 above the cautious strategy's; "captured or deposed more often" counts games.
- **T-M17-1 to T-M17-5** (PL-M17, brief `docs/tasks/PL-M17-delegation.md`, decisions 12-14) are read on the `delegator` player (`plaza/balance/delegation.py`): the cautious strategy to December 2007, then the four seats filled, every area automated and spread over 4 owners, and only proposals answered, approving one whose price is within half the dirty cash and which removes no seat holder or owner. Its owners are the members it has; `/weak` and `/strong` set the owners' true area scores to 8 and 15 by a balance-only tool, and `/one` gives every area to the second-in-command. T-M17-2's "worse" counts seizures or months with the organisation's heat raised or worse (median months raised: cautious 45, delegator 86.5 of 132). T-M17-5 compares the delegator with itself before and after, not with the cautious player, whose own rate falls by itself (3.45 to 1.41 a month).
- **T-M17-1 and T-M17-3 are known misses for PL-M20** (Reece, 2026-12-19). Delegating earns too much rather than too little (1.53x), and one owner loses only recruitment's month, because the five areas take 125 energy points and an owner has 100. Tuning `automation.*` alone did not bring either into its band (seeds 1-10 unless stated): `plan_step_pct` 10 gave 1.45x and 19% less; `owner_energy` 80 gave 1.48x and 7% less; `owner_energy` 60 gave 1.50x and 7% more (seeds 1-40). A production heat guardrail gave 1.24x but took T-M17-2 out of its band; it is a design question (PL-M17 follow-up 3).

- **T-M11-1 to T-M11-4** (PL-M11, brief `docs/tasks/PL-M11-research-tree.md`, decisions 13-19) read the `researcher` player (`plaza/balance/research.py`): the cautious strategy plus, from January 2007, one project per branch paid from spare cash, buying only nodes that reach sales and that a year's sales recoup. It buys the tier I nodes ($8,000 each) of the sales lines: a median $48,000 of research, six nodes. T-M11-1's revenue is sales to December 2016 less every research payment. T-M11-2 reads the agency's interdiction level, which is the same in every strategy's games by December 2018. T-M11-3 counts nodes a live rival knows (hidden in play; scored here). T-M11-4 is a timing guard beside T-G-1.

## Drift: PL-M5b's targets on `main`

PL-M5b's three targets on seeds 1-40, 10 years, events off where the commit has them, each read with the reference players of that commit (`tests/agency_reference.py`). PL-M7b's passive target (T-M7b-1) on the merges since it was set. Script and output: brief, Decisions made 6.

| Commit | Merge | Investigation by year 5 (T-M5b-1) | Site or leader by year 8 (T-M5b-2) | Cautious violations (T-M5b-3) | Passive loses a plaza by year 6 (T-M7b-1) |
| --- | --- | --- | --- | --- | --- |
| `f0dc64c` | PL-M5b | 10/10; 33/40 | 6/10; 19/40 | 0/40 | - |
| `c22e8cf` | after PL-M5b | 10/10; 33/40 | 6/10; 19/40 | 0/40 | - |
| `55dcc77` | after PL-M5b | 10/10; 33/40 | 6/10; 19/40 | 0/40 | - |
| `51d3e0a` | PL-M5c | 10/10; 33/40 | 6/10; 19/40 | 0/40 | - |
| `75e9fab` | PL-M7a (rivals) | 6/10; 23/40 | 6/10; 13/40 | 0/40 | - |
| `89b30f6` | PL-M7 (conflict) | 7/10; 22/40 | 4/10; 14/40 | 0/40 | 9/10; 37/40 |
| `cc47db1` | PL-M8 | 7/10; 22/40 | 4/10; 14/40 | 0/40 | 9/10; 37/40 |
| `44ff454` | PL-M8b | 7/10; 22/40 | 4/10; 14/40 | 0/40 | 9/10; 37/40 |
| `7dfedc2` | PL-M7c | 6/10; 21/40 | 4/10; 11/40 | 0/40 | 9/10; 34/40 |
| `090b2cd` | PL-M7d | 5/10; 19/40 | 4/10; 14/40 | 0/40 | 4/10; 12/40 |
| `dd9abc6` | PL-M9a (`main`) | 5/10; 19/40 | 4/10; 14/40 | 0/40 | 4/10; 12/40 |

- **PL-M7a's rivals** moved the investigation target first (10/10 to 6/10): rival cases share the agency's capacity (PL-M7 decision 9).
- **PL-M7 (conflict)** moved the site-or-leader target to 4/10, which PL-M7b decision 25 made a known miss.
- **PL-M7c** (7/10 to 6/10) and **PL-M7d** (6/10 to 5/10) took the investigation target below its band.
- **PL-M7d** took the passive target out of its band (9/10 to 4/10): after it, rivals' wars take no plaza from the passive player by year 6 on 6 of seeds 1-10. PL-M7d changed rivals' sales (cuts and reputation); this run does not isolate which rule moved it.
- The frozen players on this branch read each target exactly as `main` does (T-M5b-1 19/40, T-M5b-2 14/40, T-M7b-1 12/40).

## Moved at PL-M9b: sim-core v1.0.0 and exact draws

PL-M9b (brief `docs/tasks/PL-M9b-core-1-0.md`, sub-task 9) moved Plaza from sim-core v0.5.0 to v1.0.0 and turned on platform-exact draws (`RngFactory(..., exact=True)`, SC-0020). The calibration runner ran with `--jobs 4` on both sides, on the same machine:

- **before:** `main` at `a16f718`, v0.5.0, numpy's own generator;
- **after:** the PL-M9b branch at `1ba1f31`, v1.0.0, exact draws.

Each run covered seeds 1-40, 10 years, events off and on: 1030 games. Full output: `docs/reports/PL-M9b-calibration.md`.

**Nothing moved.** No target's reading or verdict changed, no strategy table changed, and none of the 1030 games' readings changed. Apart from the commit line and the timing line, the two `calibration.md` files are byte-identical, and so are the two `calibration.json` files. The "Now" column above therefore stands for v1.0.0 with exact draws, unchanged. The only cost is time: the run took 800 s before and 845 s after (+6%).

Why: exact draws differ from numpy's only where the platform's C library misrounds, at rare tail draws of a normal. On Linux no draw in these games reached one; the 12 games PL-M9b checked draw by draw made 298,598 normals, with 0 differences (brief, Decisions made 4).

| Id | Verdict before | Verdict after | Reading (before and after) | Before against after | Seeds moved |
| --- | --- | --- | --- | --- | --- |
| T-M3c-1 | met | met | 1.03 a month over 1364 months (events-on 1.03, rivals-on 0.54) | identical | none |
| T-M3c-2 | met | met | 3.19 a month over 831 months (events-on 3.17, rivals-on 2.01) | identical | none |
| T-M3c-3 | met | met | 0.00 named a month at stage 1 | identical | none |
| T-M3c-4 | not read | not read | replaced (Reece, 2026-12-05, PL-M3c decision 6): it falls for now | identical | none |
| T-M5a-1 | miss | miss | 2/10 (seeds 1-10); 11/40 (all) | identical | none |
| T-M5a-2 | miss | miss | 15/40 stay under 20 every December (peak 30) | identical | none |
| T-M5a-3 | not read | not read | a worked figure from the decay curve (PL-M5a decision 7), no player | identical | none |
| T-M5b-1 | miss | miss | 5/10 (seeds 1-10); 19/40 (all) | identical | none |
| T-M5b-2 | miss | miss | 4/10 (seeds 1-10); 14/40 (all) | identical | none |
| T-M5b-3 | met | met | 10/10 (seeds 1-10); 40/40 (all) | identical | none |
| T-M7b-1 | miss | miss | 4/10 (seeds 1-10); 12/40 (all) | identical | none |
| T-M7b-2 | met | met | 9/10 (seeds 1-10); 34/40 (all); war months median 2, longest 10 | identical | none |
| T-M7b-3 | not read | not read | a nightly guard (tests/integration/test_campaign_nightly.py); seed 6 xfail | identical | none |
| T-M7c-1 | met | met | 10/10 (seeds 1-10); 36/40 (all) | identical | none |
| T-M7c-2 | not read | not read | replaced by T-M7c-3 (Reece, 2026-12-09, PL-M7c decision 10) | identical | none |
| T-M7c-3 | met | met | seeds 1-10: rises on 8 of 10 scored (2 misses); all: 27 of 37 | identical | none |
| T-M7d-1 | met | met | 35/40 | identical | none |
| T-M7d-2 | not read | not read | replaced by T-M7d-1's total (Reece, 2026-12-10, PL-M7d decision 13) | identical | none |
| T-M8-1 | met | met | 0 breaches over 360 games | identical | none |
| T-M8-2 | reading | reading | idle 5.5/yr, 4 critical; agency_aggressive 8.9/yr, 22 critical; warlord_7b 9.0/yr, 22 c... | identical | none |
| T-M9c-1 | met | met | cautious: running loss [4, 21, 22, 23, 28, 29, 35]; aggressive: growth [23, 29], runnin... | identical | none |
| T-M9c-2 | reading | reading | logistics: growth [9, 29, 34], running loss [8, 9, 17, 19, 21, 22, 23, 26, 29, 34, 35],... | identical | none |
| T-S18-1 | met | met | 39/40 survive to December 2015 | identical | none |
| T-S18-2 | met | met | median members 45 against 21; median revenue $311,545 against $34,308; captured or depo... | identical | none |
| T-S18-3 | miss | miss | aggressive raised by December 2008 on 11/40 | identical | none |
| T-G-1 | not read | not read | a timing guard: year 30 mean 129 ms, max 172 ms before; 131 ms, 170 ms after (`make check-timing`) | identical verdict | none |

## Moved at PL-M17: delegation, with automation off

PL-M17 (brief `docs/tasks/PL-M17-delegation.md`, sub-task 13) adds the `delegates` phase, the `automation` sub-state and five reading fields, with nothing automated by any earlier player. The calibration runner ran with `--jobs 4`, seeds 1-40, events off and on:

- **before:** `main` after PL-M13 (the PL-M13 branch's nightly artifact at `6bd6c11`, whose later commits on `main` change no simulation: a docstring, the brief and e2e waits); 1150 games;
- **after:** the PL-M17 branch at `7730849` (`main` `323df40` merged), locally; 1310 games, the same 1150 and the four `delegator` runs.

**Nothing moved.** Apart from the commit and timing lines, `calibration.md` gains the five T-M17 rows and is otherwise byte-identical. In `calibration.json` every target's entry, every strategy table and all 1150 earlier games' readings are identical; the games carry five new fields (`proposals`, `shown_events`, `inbox_lines`, `own_actions`, `raised_months`), which no earlier row reads. No error was reported. The branch's nightly calibration job (guarded) wrote the same `calibration.md`, in 1647 s for 1310 games (27.6 minutes with setup, inside the job's 45). The "Now" column above stands. The four new runs add 160 games at about 3 s each (5.5 s for the others), about 10% of the job's time.

| Id | Verdict before | Verdict after | Reading (before and after) | Before against after | Seeds moved |
| --- | --- | --- | --- | --- | --- |
| T-M3c-1 | met | met | 1.28 a month over 1329 months (events-on 1.18, rivals-on 0.68) | identical | none |
| T-M3c-2 | met | met | 3.96 a month over 868 months (events-on 3.90, rivals-on 2.33) | identical | none |
| T-M3c-3 | met | met | 0.00 named a month at stage 1 | identical | none |
| T-M3c-4 | not read | not read | retired (Reece, 2026-12-13, PL-M10 decision 8): a means, not an end; the reference play... | identical | none |
| T-M5a-1 | met | met | 36/40 (band 34/40); seeds 1-10 10/10 | identical | none |
| T-M5a-2 | met | met | 38/40 (band 36/40); seeds 1-10 9/10 | identical | none |
| T-M5a-3 | not read | not read | a worked figure from the decay curve (PL-M5a decision 7), no player | identical | none |
| T-M5b-1 | met | met | 40/40 (band 24/40); seeds 1-10 10/10 | identical | none |
| T-M5b-2 | met | met | 24/40 (band 24/40); seeds 1-10 6/10 | identical | none |
| T-M5b-3 | met | met | 40/40 (band 40/40); seeds 1-10 10/10 | identical | none |
| T-M7b-1 | met | met | 24/40 (band 24/40); seeds 1-10 8/10 | identical | none |
| T-M7b-2 | met | met | 29/40 (band 24/40); seeds 1-10 7/10; war months median 3, longest 35 | identical | none |
| T-M7b-3 | not read | not read | a nightly guard (tests/integration/test_campaign_nightly.py) | identical | none |
| T-M7c-1 | met | met | 40/40 (band 38/40); seeds 1-10 10/10 | identical | none |
| T-M7c-2 | not read | not read | replaced by T-M7c-3 (Reece, 2026-12-09, PL-M7c decision 10) | identical | none |
| T-M7c-3 | miss | miss | rises on 26 of 40 scored (band 70%) | identical | none |
| T-M7d-1 | met | met | 39/40 | identical | none |
| T-M7d-2 | not read | not read | replaced by T-M7d-1's total (Reece, 2026-12-10, PL-M7d decision 13) | identical | none |
| T-M8-1 | met | met | 0 breaches over 360 games | identical | none |
| T-M8-2 | reading | reading | idle 5.5/yr, 12 critical; agency_aggressive 9.4/yr, 81 critical; warlord_7b 9.5/yr, 62 ... | identical | none |
| T-M9c-1 | met | met | cautious: running loss [7, 11, 22, 23, 26, 32, 35], shock [7, 23, 32]; aggressive: runn... | identical | none |
| T-M9c-2 | reading | reading | logistics: growth [8, 34, 35], running loss [1, 9, 21, 22, 23, 25, 26, 28, 32, 34, 35],... | identical | none |
| T-S18-1 | met | met | 38/40 (band 32/40); seeds 1-10 9/10; cautious 38/40 | identical | none |
| T-S18-2 | met | met | 35/40 paired seeds (band 32/40); events off 35/40 | identical | none |
| T-S18-3 | met | met | 40/40 (band 34/40); seeds 1-10 10/10; aggressive 40/40 | identical | none |
| T-S18-4 | met | met | aggressive 13/40 against cautious 2/40 (band 12-28, at least 8 more); events off 13 aga... | identical | none |
| T-M10-1 | met | met | 40/40 paired seeds (band 28/40) | identical | none |
| T-M10-2 | met | met | 37/40 (band 36/40); seeds 1-10 9/10 | identical | none |
| T-M10-3 | met | met | 35/40 (band 24/40); seeds 1-10 8/10 | identical | none |
| T-M10-4 | met | met | cautious 40/40; aggressive 37/40 (losing: fentanyl 1, methamphetamine 2); launderer 40/... | identical | none |
| T-M10-5 | met | met | 24/40 (band 24/40); seeds 1-10 7/10 | identical | none |
| T-M10-6 | met | met | 40/40 (band 36/40); seeds 1-10 10/10 | identical | none |
| T-M10-7 | met | met | cautious 37/40 in 4-9 (mean 7.7); launderer 39/40 in 4-9 (mean 7.6); aggressive 38/40 i... | identical | none |
| T-M10-8 | met | met | cautious 40/40 (most 3); aggressive 40/40 (most 4); launderer 40/40 (most 4); warlord 4... | identical | none |
| T-M10-9 | met | met | heat 17,489,048 against product level 1,636,509 (10.69x; band 2x); T-M5b-1 making only ... | identical | none |
| T-M10-10 | met | met | 40/40 (band 40/40); least margin $3,224 | identical | none |
| T-G-1 | not read | not read | a timing guard (make check-timing, nightly-timing) | identical | none |
| T-M13-1 | not read | not read | not in this run (uv run python -m plaza.balance.calibrate --years 30) | identical | none |
| T-M13-2 | not read | not read | not in this run (uv run python -m plaza.balance.calibrate --years 30) | identical | none |
| T-M13-3 | not read | not read | not in this run (uv run python -m plaza.balance.calibrate --years 30) | identical | none |
| T-M13-4 | not read | not read | not in this run (uv run python -m plaza.balance.calibrate --years 30) | identical | none |
| T-M13-5 | not read | not read | not in this run (uv run python -m plaza.balance.calibrate --years 30) | identical | none |

## Moved at PL-M10c: v1 rule fixes

PL-M10c (brief `docs/tasks/PL-M10c-v1-rule-fixes.md`; ADR PL-0020) read every row on `main` (`323df40`, `docs/reports/PL-M10c-baseline.md`), after each of its five fixes and on its merge candidate (`15446c8`, `docs/reports/PL-M10c-calibration.md`, which lists each fix's moves), seeds 1-40, events off and on. Rows whose reading moved show the candidate's reading in the "Now" column, marked (PL-M10c).

- **Out of band:** T-M3c-1 (1.28 to 0.29) and T-M3c-2 (3.96 to 2.42), both from fix 2a, gating dirty costs on cash. They are known misses owned by PL-M20 (Reece, 2026-12-19), bounded at 0.29 and 2.41 in `targets.py`; the nightly named-shipment test is a non-strict xfail.
- **Within noise:** T-M9c-1, one seed over (3 seeds for aggressive and warlord; band at most 2), bounded at 3; PL-M20's.
- **Moved inside their bands:** T-M5a-1, T-M5b-2, T-M7c-1, T-M7d-1, T-S18-2, T-M10-4, T-M10-7, T-M10-8 and T-M10-9; T-M7c-3 from a miss within noise to met. The readings T-M8-2 and T-M9c-2 moved a little.
- **PL-M17's rows after the merge:** T-M17-1 1.49x (1.53x), T-M17-2 27% and 31 of 40 (29% and 28), T-M17-3 1% (3%); statuses unchanged.
- **30 years (T-M13, readings):** survival at 2025 / 2035 cautious 34/34 (35/35), aggressive 8/3 (7/2), launderer 28/27 (unchanged), warlord 9/3 (10/2), importer 9/3 (10/3); the calendar unchanged (9.5 entries, 7-12); events a year within 0.5 of PL-M13's.

## Moved at PL-M16: influence, with no reach bought

PL-M16 (brief `docs/tasks/PL-M16-influence.md`, sub-task 10) adds the `influence` sub-state and two phases. No earlier player buys reach. The calibration runner ran with `--jobs 4`, seeds 1-40, events off and on, `--guard`:

- **before:** `main` at `b501301` (its nightly artifact, run 50616065405); 1310 games in 1816 s;
- **after:** the PL-M16 branch at `47f1dc6` (the branch's nightly, dispatched; run 50696610179); 1310 games in 1780 s; the guard passed.

**Nothing moved.** Apart from the commit and timing lines, `calibration.md` is byte-identical. In `calibration.json` every target's entry, every strategy table and every game's readings are identical. Every verdict is as before: 29 met, T-M9c-1 met within noise, T-M3c-1 and T-M3c-2 known misses, T-M17-1 and T-M17-3 misses owned by PL-M20, two readings, and eleven rows not read by this run. This matches the equivalence guard (`tests/unit/test_no_reach.py`), which proves the month identical to `main` without reach. The T-M16 rows, added later on the branch, read "not read" in this runner (`targets.py`'s `INFLUENCE_TARGETS`); their own runner is `plaza.balance.influence_reference`.

## Moved at PL-M18: the leader's life

Seeds 1-40, events off and on, read locally on the branch (`python -m plaza.balance.calibrate --guard`, exit 0) against `main` b501301's nightly calibration (run 50616065405). The leader's life now acts in every game.

- **Every v1 verdict is unchanged**, and every reading is identical to `main`'s but two: T-M7b-2's longest war is 29 months (35), its 29/40 and verdict unchanged; and T-M8-2's warlord_7b answers 54 critical events (55), a reading. The band-edge rows hold their readings exactly (T-M7b-1 24/40, T-M10-5 24/40, T-M7c-1 38/40, T-M5b-2 26/40, T-M7d-1 35/40, T-M10-2 37/40, T-M5a-1 35/40).
- **PL-M17's rows:** unchanged (T-M17-1 1.49x and T-M17-3 1% stay known misses for PL-M20; T-M17-2, -4 and -5 met).
- **After merging PL-M16** (`2cebfaf`): the calibration again exits 0 with every v1 verdict as on `main`, and T-M18-2 and T-M18-3 read as below; PL-M16's readings (`python -m plaza.balance.influence_reference --seeds 1-40 --years 10`, T-M16-1 to T-M16-4) are identical on `main` `5f74f30` and on the branch.
- **PL-M18's rows:** T-M18-2 met; T-M18-3 a miss carried to PL-M20 (brief decision 14); T-M18-5 a reading; T-M18-4 and T-M18-6 from the dynasty runs (an heir succeeded in 5 of 40; seeds 1-10 each reach December 2065 or end by a recorded game over).

## Moved at PL-M11: the research tree, with the player's research untaken

PL-M11 (brief `docs/tasks/PL-M11-research-tree.md`, sub-task 10; ADR PL-0014) adds the `research` phase and sub-state. Rivals research from 2006 (question 3); the player researches only in the `researcher` run. The calibration runner ran seeds 1-40, events off and on, `--jobs 2` and `--jobs 3`:

- **before:** `main` `b501301`, locally; 1310 games.
- **after:** the PL-M11 branch at `89bb6af` (`rival_cash_months` 12), locally; 1350 games, the same 1310 and the `researcher/events-on` run.
- **after the merge of PL-M16** (`main` `5f74f30`): the merged branch, locally, `--jobs 4`; 1350 games in 1485 s. Every game's readings, the strategy tables and the errors are identical to `89bb6af`'s; the target table differs only by T-M11-3 being one 30-year row and PL-M16's T-M16 rows, not read by this runner.
- **after the merge of PL-M18** (`main` `285cc45`): `main` and the merged branch side by side, locally, `--jobs 2` each; 1430 and 1470 games. No error and no verdict changed. The readings that move are the rows in the table below, each by the same amount as against `b501301`, and T-M18-5, whose steady owners' figure is T-M17-1's ($1,350,109 to $1,349,864; 0.72x either way). T-M18-2 and T-M18-3 read identically.

At `rival_cash_months` 6 (`c2c32a9`) two rows left their bands: T-M10-4 (warlord 35/40, importer 36/40) and T-M7c-3 (25 of 38). At 12 every verdict is as on `main` (brief, Decisions made 15). No error was reported. Every row not listed below reads identically:

| Id | Verdict before and after | Reading before | Reading after |
| --- | --- | --- | --- |
| T-M3c-2 | known miss (PL-M20) | rivals-on 2.35 a month | rivals-on 2.33 a month (the all-runs and events-on figures unchanged at 2.42 and 2.40) |
| T-M8-2 | reading | agency_aggressive 9.5/yr, 86 critical; aggressive 10.7/yr, 71; warlord 10.7/yr, 69 | agency_aggressive 9.4/yr, 84 critical; aggressive 10.7/yr, 72; warlord 10.7/yr, 68 (others unchanged) |
| T-M9c-1 | met within noise (PL-M20) | aggressive shock seeds include 19; warlord's include 19 | seed 19 is no longer a shock for either (one seed fewer each) |
| T-M9c-2 | reading | warlord_7b shock [7, 8, 11] | warlord_7b shock [7, 8] |
| T-M10-9 | met | heat 16,631,159 against product level 1,544,791 (10.77x) | heat 16,628,733 against 1,544,791 (10.76x) |
| T-S18-4 | met | aggressive 13/40 against cautious 2/40 | aggressive 14/40 against cautious 2/40 (band 12-28, at least 8 more) |
| T-M17-1 | miss (known, PL-M20) | $1,350,109 against $904,619 (1.49x) | $1,349,864 against $904,619 (1.49x) |
| T-M17-2 | met | score-15 $2,067,008 (27% below); 31/40 | score-15 $2,066,336 (27% below); 31/40 |
| T-M17-3 | miss (known, PL-M20) | one owner 1% less than $1,350,109 | one owner 1% less than $1,349,864 |

- **30 years (T-M13, readings; `--years 30` on the branch, against PL-M10c's figures above):** survival at 2025 / 2035 cautious 34/33 (34/34), aggressive 7/3 (8/3), launderer 28/27 (unchanged), warlord 9/2 (9/3), importer 9/3 (unchanged); the calendar unchanged (9.5 entries, 7-12); events a year cautious 6.4, launderer 6.2, aggressive 9.4, warlord 9.3, importer 10.0, within 0.5 of PL-M13's.
- **Rivals research little in these years.** With twelve months of costs required, 64 of 955 live rivals know a node at December 2016, and 38 of 600 at December 2035 (T-M11-3). That is the price of holding the v1 rows; PL-M20 may let rivals research more once their v2 economies grow (Follow-ups).

## Moved at PL-M12: precursor eras and substitution

PL-M12 (brief `docs/tasks/PL-M12-precursor-eras.md`, sub-task 6; ADR PL-0022). Controls act from January 2017, so nothing read to December 2016 can move: the v1 window passes without being re-recorded.

**11 years** (`make calibrate` with `--guard`, seeds 1-40, 1,470 games in 2,099 s on 4 jobs; exit 0): every row keeps its verdict: 31 met, T-M9c-1 met within noise, T-M3c-1 and T-M3c-2 known misses, T-M17-1, T-M17-3 and T-M18-3 recorded misses owned by PL-M20, three readings. The 20-year rows are the only ones that could move: T-M3c-1 is unchanged at 0.29 (bound 0.29), T-M3c-3 at 0.00, and T-M3c-2 reads 2.44 a month (2.42; events-on 2.43, was 2.40; rivals-on 2.35; bound 2.41).

**30 years** (`--years 30`, seeds 1-40, 240 games on 3 jobs, no error; report `docs/reports/PL-M12-readings.md`), against PL-M11's figures above:

- **T-M13-2**, survival at 2025 / 2035: cautious 34/34 (34/33), aggressive 9/3 (7/3), launderer 28/28 (28/27), warlord 10/3 (9/2), importer 11/5 (9/3).
- **T-M13-3**, fentanyl over heroin, 2017-2025 / 2026-2035: aggressive 1.0/1.0, warlord 0.9/1.1, importer 1.4/1.1 (PL-M13: 1.2/1.0, 1.2/1.1, 1.4/1.5).
- **T-M13-4** and **T-M13-5:** budget lavish throughout; pressure high at 2025 and moderate at 2035 for the aggressive, warlord and importer strategies; events a year cautious 6.3, launderer 6.3, aggressive 9.2, warlord 9.2, importer 9.8.
- **T-M11-2** met (38/38). **T-M11-3** at 2035: mean 2.2 nodes a live rival, 278 of 605 knowing one (0.1; 38 of 600), with rivals now starting substitutions in any month; 2016 unchanged.

For PL-M20:

- **The squeeze reaches the player mostly as cost.** After the October 2017 listing a lab's precursor costs 50% more, but on the same draws its scarcest input falls only from 73.5% to 70.4%: `scheduling_weight_bp` is 3,000, a short order still brings a part, and other inputs are often scarcer. A rival's output falls by the whole 10%.
- **Being first does not help a player who then loses the lab.** In 22 of the 56 races the substituter won it sold nothing in the year after.
- **The third methamphetamine era is briefly worse than the P2P era**, from November 2020 until its successor opens in November 2022 (deliveries -10% against -5%, input cost +34% against +14%). A rival works in its newest family, so one that got through early and has no later family is worse off for up to two years. "The least squeezed family" is the alternative.

## Not moved at PL-M14a: corridors, with none entered

PL-M14a (brief `docs/tasks/PL-M14-corridors-and-markets.md`; ADR PL-0015) adds three regions that no scripted player enters or trades in. The calibration runner ran seeds 1-40 with `--guard` on the branch at `d6e52c2` (1470 games, exit 0, no error). Every verdict is as after PL-M11's merge, every reading listed there reads the same, and the band-edge rows hold (T-M7b-1 24/40, T-M10-5 24/40, T-M7c-1 38/40, T-M5b-2 26/40, T-M7d-1 35/40, T-M10-2 37/40, T-M5a-1 35/40). `tests/unit/test_no_reach.py` shows why: with no region entered, 360 months equal `main`'s.

## Not moved at PL-M19: the legitimacy exit, with no group founded

PL-M19 (brief `docs/tasks/PL-M19-legitimacy-exit.md`, sub-task 10) adds the `legitimacy` sub-state, and limits new purchases to one front of each type in a plaza. No reference player here founds a group. The calibration runner ran with `--jobs 4`, seeds 1-40, events off and on, `--guard`:

- **before:** `main` at `c3998ba` (locally; its nightly job was cancelled at the 45-minute limit); 1470 games in 4885 s, beside other work; exit 0;
- **after:** the PL-M19 branch at `65891d4` (the branch's nightly, dispatched; run 50971362993); 1470 games in 2282 s; exit 0.

**Nothing moved.** `calibration.md` and `calibration.json` differ only in the commit and timing lines: every target's entry, every strategy table and every game's readings are identical. This also confirms that the new limit on fronts refuses no purchase any of these players makes.

- **After merging PL-M12 and PL-M14a** (`main` `e5ab141`): neither moves an 11-year reading (see their sections above). On the merged branch the v1 window's Decembers to 2016 and the golden Decembers to 2035 differ from `main`'s only by the `legitimacy` digest and the total that includes it, and the no-reach record passes as recorded.
- **PL-M19's own readings** (T-M19-1 to T-M19-4) come from `plaza.balance.exit_readings`; see `docs/reports/PL-M19-readings.md`.

## Not moved at PL-M15: sit-downs, with nobody sitting down

PL-M15 (brief `docs/tasks/PL-M15-sit-downs.md`; ADR PL-0023) moves Plaza to sim-core v1.1.0, adds the `sitdowns` sub-state and lets a truce be proposed by word once a month in each war. No reference strategy sits down. The nightly calibration (five shards, seeds 1-40, events off and on, `--guard`) ran on both sides:

- **before:** `main` at `2e08744` (run 51895911919); 1,470 games; success;
- **after:** the PL-M15 branch at `a54f346`, with that `main` merged (dispatched; run 51897439522); 1,470 games; success.

**Nothing moved.** `calibration.md` and `calibration.json` differ only in the commit and timing lines. The no-reach record passes as recorded. PL-M15's own readings (T-M15-1 to T-M15-5) come from `plaza.balance.sitdown_readings`; see `docs/reports/PL-M15-readings.md`.

## Moved at PL-M14b: the price walk after 2025

PL-M14b (same brief; ADR PL-0015) adds three export markets, Europe's agency and, from January 2026, the price walk in every market. No scripted v1 player opens a market abroad, so only the walk can move an existing row, and only after December 2025.

**11 years** (`make calibrate` with `--guard`, seeds 1-40): every verdict and every reading is as after PL-M12's merge (1,470 games in 5,390 s on 2 jobs; exit 0, no error). Against PL-M14a's own run, taken before PL-M12 merged, only T-M3c-2 differs, by the 2.44 (2.42) that PL-M12 recorded above.

**30 years** (`--years 30`, seeds 1-40, 320 games, no error; report `docs/reports/PL-M14-readings.md`), against PL-M12's figures above:

- **T-M13-2**, survival at 2025 / 2035: cautious 34/34 (34/34), aggressive 9/3 (9/3), launderer 28/28 (28/28), warlord 10/3 (10/3), importer 11/7 (11/5). Every 2025 figure is the same, as it must be.
- **T-M13-3**, fentanyl over heroin, 2017-2025 / 2026-2035: aggressive 1.0/0.9 (1.0/1.0), warlord 0.9/1.0 (0.9/1.1), importer 1.4/1.1 (1.4/1.1).
- **T-M13-4** and **T-M13-5:** the budget and pressure bands as before; events a year cautious 6.4, launderer 6.2, aggressive 9.2, warlord 9.3, importer 9.8 (6.3, 6.3, 9.2, 9.2, 9.8).
- **T-M11-2** met (38/38). **T-M11-3** at 2035: mean 2.2 nodes, 289 of 620 live rivals knowing one (278 of 605).
- **T-M12-1:** pooled 1.21x (1.36x); the median of 29 seeds 1.11x, unchanged. T-M12-2 to T-M12-4 are in the report.

For PL-M20:

- **Force rarely opens a region, and never the Andean one.** The corridors player spends a sixth of its cash a month on its wars and still enters on 17 of 40 seeds.
- **Selling abroad is easy to start and no safer:** the exporter opens Europe on 37 of 40 seeds and survives to 2035 on 7, as the importer it is built on does.

# PL-M10 phase 1: the agency (sub-tasks 3-6)

The runner's full output with phase 1's keys: seeds 1-40, 11 years, events off and on, 1,150 games in 1,055 s on 4 jobs. It ran on `479f72d` with this phase's changes in the working tree, which is the tree committed with this report. Every phase-1 row is in its band.

## What changed

**The mechanism.** The organisation's heat used to be carried by its sites and routes. Its roll-up weighs the hottest and the mean, so it cannot see how many sites or routes there are, and a lone start field and start route read as hot as an aggressive organisation's average. Dirty cash hoarded above $250,000 made the rest of the difference, so the quiet player was raised more often than the loud one. Phase 1 moves the roll-up's weight onto the members, whose heat comes from what the organisation does to its plazas: a claim and a heavy tax now carry most of a crew's heat. In the December target table, a candidate's own heat and the organisation's heat outweigh the products it touches. The case odds lean less on heat, which now chooses the target, and more on the kind of target: a lab is raided more readily, and a person or the organisation is convicted less readily.

**Keys** (every one tuned at PL-M10; `plaza/data/balance.yaml`):

| Key | Before | After | Why |
| --- | --- | --- | --- |
| `heat.plaza.claim_bp` | 40 | 600 | a claim is the organisation's own noise |
| `heat.plaza.heavy_tax_bp` | 60 | 1,800 | squeezing a plaza is the loudest noise |
| `heat.organisation.people_bp` | 1,500 | 5,000 | the roll-up follows the members' noise |
| `heat.organisation.sites_bp` | 3,500 | 1,000 | a lone start field weighed as much as a lab |
| `heat.organisation.routes_bp` | 3,500 | 2,500 | the same, for the start route |
| `heat.organisation.leader_bp` | 1,500 | 1,500 | unchanged |
| `heat.organisation.cash_floor_cents` | 25,000,000 | 100,000,000 | a hoard alone does not raise a quiet organisation |
| `heat.organisation.cash_max_bp` | 1,000 | 500 | the same |
| `agency.targets.own_heat_bp` | 3,000 | 4,000 | own heat over product level (sub-task 3) |
| `agency.targets.org_heat_bp` | 1,500 | 2,800 | the organisation's noise lifts every row it owns |
| `agency.targets.priority_bp` | 1,500 | 500 | its whole range under one band of own heat (the data test) |
| `agency.targets.press_bp` | 1,000 | 500 | weights sum to 10,000 |
| `agency.targets.political_bp` | 500 | 300 | the same |
| `agency.targets.intel_bp` | 1,000 | 400 | the same |
| `agency.targets.size_bp` | 1,500 | 1,500 | unchanged |
| `agency.targets.size_ref_members` | 100 | 50 | size is felt at the sizes v1 reaches |
| `agency.targets.open_line_bp` | 3,000 | 2,500 | the case count the targets want |
| `agency.targets.warn_line_bp` | 2,000 | 1,700 | kept 800 under the open line |
| `agency.targets.cases_per_100_budget` | 3 | 6 | the same |
| `agency.cases.base_bp` (organisation, person, site) | 2,500, 3,000, 4,500 | 1,500, 1,500, 6,500 | a hot crew is arrested more often than its leader is captured; a lab is raided |
| `agency.cases.heat_weight_bp` | 4,000 | 2,500 | heat chooses the target, so it weighs less in the odds |
| `agency.outcomes.equipment_bp` | 7,000 | 8,500 | a raid closes the site more often |
| `agency.custody.leader_arrest_bp` | 3,000 | 2,000 | an action reaches the leader less often |

The brief's starting proposal (`own_heat_bp` 4,000, `priority_bp` 1,000) did not meet its own inequality: `priority_bp` × 10,000 must be under `own_heat_bp` × 2,000, so `priority_bp` must be under a fifth of `own_heat_bp`. `test_own_heat_outweighs_product_level` (`tests/unit/test_agency.py`) holds it.

## Phase 1's rows

| Row | Baseline | Phase 1 | Band |
| --- | --- | --- | --- |
| T-M5a-1 | 11/40 | 36/40 | 34/40 |
| T-M5a-2 | 15/40 | 40/40 | 36/40 |
| T-M5b-1 | 19/40 | 40/40 | 24/40 |
| T-M5b-2 | 14/40 | 29/40 | 24/40 |
| T-M5b-3 | 40/40 | 40/40 | 40/40 |
| T-S18-3 | 11/40 | 40/40 | 34/40 |
| T-S18-4 | aggressive 5, cautious 1 | aggressive 23, cautious 0 | 12-28, at least 8 more |
| T-M10-9 | 1.39x | 10.42x; methamphetamine only 40, cannabis only 40 | 2x; within 4 |

## Readings

- **Product mix (sub-task 3).** The frozen aggressive player making only methamphetamine (`MethOnly`: its greenhouse a second lab, the start field closed) and only cannabis (`CannabisOnly`: its lab a second field) both read T-M5b-1 40/40. Both are runs of the runner, read by T-M10-9.
- **Informants (sub-task 4; PL-M5a follow-up e).** The game keeps no record of an approach that does not turn the member, so the reading is a member turned informant by December 2016 (`first_informant`, a hidden fact read only to score). `aggressive` 39/40, events on and off alike (the first in years 1-7); `cautious` 25/40; the frozen aggressive player 40/40.
- **The nightly campaign (sub-task 5).** Every seed 1-40, played in memory as the nightly plays it (`tests.support.play`, no action, its background by seed), reaches December 2035; `main` ended seeds 6 and 36 in game over. Seed 6's xfail is removed from `tests/integration/test_campaign_nightly.py`, and the nightly is dispatched on the branch.

## Rows outside phase 1 that moved

| Row | Baseline | Phase 1 | Phase |
| --- | --- | --- | --- |
| T-M7b-1 | 12/40 | 14/40 | 3 |
| T-M7b-2 | 34/40 (met) | 26/40 (met) | 3 |
| T-M8-1 | 0 breaches | 3 breaches | 4 |
| T-M10-1 | 10/40 | 9/40 | 2 |
| T-M10-2 | 31/40 | 26/40 | 2 |
| T-M10-5 | 16/40 | 14/40 | 3 |
| T-S18-1 | 39/40 | 40/40 | met in both |

T-M8-1's three breaches are one game (`cautious` events on, seed 3, months 92-94): the leader's custody starts a `succession` storyline while two others run, and the custody story is one the director must show. It is phase 4's (the events caps). T-M10-2 (front cases at plausible laundering) is phase 2's, with the books keys. The other rows hold, or are their phase's to settle.

## The runner's output

commit 479f72d; seeds 1-40; 11 years (a run that names its own horizon or seeds says so)

## Targets

| Id | Target | Run | Reading | Verdict |
| --- | --- | --- | --- | --- |
| T-M3c-1 | named shipments a month at stage 2: 1 to 2 | m3c, m3c/events-on, m3c/rivals-on | 1.03 a month over 1364 months (events-on 1.03, rivals-on 0.62) | met |
| T-M3c-2 | named shipments a month at stage 3: 3 to 5 | m3c | 3.19 a month over 831 months (events-on 3.17, rivals-on 2.22) | met |
| T-M3c-3 | nothing named at stage 1 | m3c | 0.00 named a month at stage 1 | met |
| T-M3c-4 | the named threshold rises with stage (PL-M10 restores it; T-M3c-2 still met) |  | cargo - / $10,000 / $2,000 / $2,000; cash - / $20,000 / $5,000 / $5,000 | miss |
| T-M5a-1 | heat bites by year 3: the aggressive organisation raised by December 2008, 34 of 40 | agency_aggressive | 36/40 (band 34/40); seeds 1-10 10/10 | met |
| T-M5a-2 | the cautious player stays low every December to 2016, 36 of 40 | idle | 40/40 (band 36/40); seeds 1-10 10/10 | met |
| T-M5a-3 | a crewed small lab reaches high in about two years; the start field stays low to raised |  | a worked figure from the decay curve (PL-M5a decision 7), no player | not read |
| T-M5b-1 | aggressive: an investigation by December of year 5, 24 of 40 | agency_aggressive | 40/40 (band 24/40); seeds 1-10 10/10 | met |
| T-M5b-2 | aggressive: a site or a leader-level member lost by December of year 8, 24 of 40 | agency_aggressive | 29/40 (band 24/40); seeds 1-10 9/10 | met |
| T-M5b-3 | cautious: at most 2 cases a seed in 10 years, none past investigation, 40 of 40 | idle | 40/40 (band 40/40); seeds 1-10 10/10 | met |
| T-M7b-1 | passive: a plaza lost to a rival by December of year 6, 24 of 40 | passive | 14/40 (band 24/40); seeds 1-10 4/10 | miss |
| T-M7b-2 | warlord: its all-out war ended within 24 months by its own rule, 24 of 40 | warlord_7b | 26/40 (band 24/40); seeds 1-10 5/10; war months median 1, longest 7 | met |
| T-M7b-3 | the nightly campaign: seeds 1-10 reach December 2035 |  | a nightly guard (tests/integration/test_campaign_nightly.py) | not read |
| T-M7c-1 | cocaine the largest revenue line over 2006-2009, 38 of 40 | imports | 36/40 (band 38/40); seeds 1-10 10/10 | miss |
| T-M7c-2 | heroin's share of revenue lower in 2014-2016 than in 2010-2012, on each seed |  | replaced by T-M7c-3 (Reece, 2026-12-09, PL-M7c decision 10) | not read |
| T-M7c-3 | fentanyl over heroin higher in 2014-2016 than in 2013, on 70% of the seeds scored | imports | rises on 27 of 37 scored (band 70%) | met |
| T-M7d-1 | heavy cut above none in year 1 and below over years 4-10, on at least 34 of 40 | cut_none, cut_heavy | 35/40 | met |
| T-M7d-2 | heavy cut below none in every year 4-10 |  | replaced by T-M7d-1's total (Reece, 2026-12-10, PL-M7d decision 13) | not read |
| T-M8-1 | the director within its caps | idle/events-on, agency_aggressive/events-on, warlord_7b/events-on, passive/events-on, cautious/events-on, aggressive/events-on, launderer/events-on, warlord/events-on, importer/events-on | 3 breaches over 360 games | miss |
| T-M8-2 | events a year and criticals, by player | idle/events-on, agency_aggressive/events-on, warlord_7b/events-on, passive/events-on, cautious/events-on, aggressive/events-on, launderer/events-on, warlord/events-on, importer/events-on | idle 5.4/yr, 3 critical; agency_aggressive 9.7/yr, 42 critical; warlord_7b 9.6/yr, 41 critical; passive 5.9/yr, 24 critical; cautious 6.9/yr, 4 critical; aggressive 10.0/yr, 61 critical; launderer 7.1/yr, 3 critical; warlord 10.1/yr, 63 critical; importer 9.8/yr, 27 critical | reading |
| T-M9c-1 | solvency: at most 2 seeds a strategy whose insolvency follows the planner's own growth | cautious, cautious/events-on, aggressive, aggressive/events-on, launderer, launderer/events-on, warlord, warlord/events-on, importer, importer/events-on | cautious: running loss [21, 22, 23, 29, 35]; aggressive: growth [23, 29], running loss [8, 9, 17, 21, 22, 23, 26, 29, 32, 35], shock [2, 7, 25, 32]; launderer: running loss [21, 22, 28, 29, 35]; warlord: growth [23, 29], running loss [8, 9, 17, 21, 22, 23, 26, 29, 32, 35], shock [2, 4, 6, 7, 25, 32]; importer: running loss [8, 9, 17, 21, 22, 23, 26, 29, 35], shock [7, 39] | met |
| T-M9c-2 | the earlier players rebuilt on the planner: insolvency by cause | rebuilt/logistics, rebuilt/agency_aggressive, rebuilt/warlord_7b, rebuilt/imports | logistics: growth [9, 29], running loss [8, 9, 10, 17, 21, 22, 23, 25, 26, 29, 34, 35]; agency_aggressive: growth [9], running loss [8, 9, 17, 21, 22, 23, 25, 26, 29, 34, 35], shock [25]; warlord_7b: growth [9, 23, 32], running loss [8, 9, 17, 21, 22, 23, 25, 26, 28, 29, 35], shock [7]; imports: growth [23], running loss [8, 9, 17, 21, 22, 23, 26, 29, 35] | reading |
| T-S18-1 | a competent cautious strategy survives to December 2016 (neither convicted nor deposed), 32 of 40 | cautious/events-on, cautious | 40/40 (band 32/40); seeds 1-10 10/10; cautious 40/40 | met |
| T-S18-2 | an aggressive strategy grows faster: more members and revenue to date than cautious at December 2008, 32 of 40 paired seeds | aggressive/events-on, cautious/events-on | 16/40 paired seeds (band 32/40); events off 16/40 | miss |
| T-S18-3 | heat bites by the third year: the aggressive strategy raised by December 2008, 34 of 40 | aggressive/events-on, aggressive | 40/40 (band 34/40); seeds 1-10 10/10; aggressive 40/40 | met |
| T-S18-4 | an aggressive strategy is captured or deposed more often: 12-28 of 40 by December 2016, at least 8 more than cautious | aggressive/events-on, cautious/events-on | aggressive 23/40 against cautious 0/40 (band 12-28, at least 8 more); events off 23 against 0 | met |
| T-M10-1 | laundering pays: the launderer's clean wealth above cautious's at December 2016, 28 of 40 paired seeds | launderer/events-on, cautious/events-on | 9/40 paired seeds (band 28/40) | miss |
| T-M10-2 | laundering at plausible is safe: no front case reaches action by December 2016, 36 of 40 | launderer/events-on | 26/40 (band 36/40); seeds 1-10 5/10 | miss |
| T-M10-3 | laundering above it is not: at 150% of plausible, a front case or audit by December 2011, 24 of 40 | launderer_over/events-on | 35/40 (band 24/40); seeds 1-10 8/10 | met |
| T-M10-4 | no product line is a trap: every line a strategy sells has a positive margin a lot over 2006-2016, 36 of 40 for each strategy | cautious/events-on, aggressive/events-on, launderer/events-on, warlord/events-on, importer/events-on | cautious 40/40; aggressive 1/40 (losing: cannabis 11, fentanyl 13, methamphetamine 38); launderer 39/40 (losing: cannabis 1); warlord 1/40 (losing: cannabis 12, fentanyl 15, methamphetamine 38); importer 1/40 (losing: cannabis 11, fentanyl 12, methamphetamine 39) (band 36/40 each) | miss |
| T-M10-5 | a war lasts: the warlord strategy's first war runs at least 3 months, 24 of 40 | warlord/events-on | 14/40 (band 24/40); seeds 1-10 2/10 | miss |
| T-M10-6 | the council keeps a competent leader: cautious deposed by December 2016 on at most 4 of 40 | cautious/events-on | 40/40 (band 36/40); seeds 1-10 10/10 | met |
| T-M10-7 | events a year: 4-9 for cautious and launderer, 7-14 for aggressive, warlord and importer, 36 of 40 each | cautious/events-on, aggressive/events-on, launderer/events-on, warlord/events-on, importer/events-on | cautious 40/40 in 4-9 (mean 6.9); launderer 40/40 in 4-9 (mean 7.1); aggressive 39/40 in 7-14 (mean 10.0); warlord 39/40 in 7-14 (mean 10.1); importer 37/40 in 7-14 (mean 9.8) | met |
| T-M10-8 | critical events: at most 2 in a year and 5 in a game, 38 of 40 for each strategy | cautious/events-on, aggressive/events-on, launderer/events-on, warlord/events-on, importer/events-on | cautious 40/40 (most 2); aggressive 40/40 (most 4); launderer 40/40 (most 1); warlord 40/40 (most 4); importer 40/40 (most 3) (band 38/40 each) | met |
| T-M10-9 | the December choice weights own heat over product level: over rows at the open line, heat terms carry at least twice the product-level term's utility; making only methamphetamine or only cannabis moves T-M5b-1 by at most 4 seeds | agency_aggressive, idle, agency_aggressive/methamphetamine, agency_aggressive/cannabis | heat 19,844,740 against product level 1,904,341 (10.42x; band 2x); T-M5b-1 making only methamphetamine 40, only cannabis 40 (band: within 4) | met |
| T-G-1 | turn-time budgets: year-30 months under 500 ms, 360-month mean under 250 ms |  | a timing guard (make check-timing, nightly-timing) | not read |

## cautious

| Seed | Survived | Captured | Deposed | Insolvent months | Members | Revenue | Dirty | Clean | Heat by year | First case | Plazas | Named | Events/yr |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | yes | - | - | 0 | 24 | $37,800 | $120,024 | $589,502 | 6 7 8 8 9 9 10 10 9 8 7 | 7 | 1 | 0 | 0.0 |
| 2 | yes | - | - | 0 | 23 | $37,337 | $114,415 | $403,758 | 5 7 8 16 15 13 19 16 20 16 14 | 2 | 1 | 0 | 0.0 |
| 3 | yes | - | - | 0 | 21 | $35,233 | $1,470,000 | $961,705 | 6 8 10 10 14 16 16 30 27 16 17 | 4 | 1 | 0 | 0.0 |
| 4 | yes | - | - | 0 | 24 | $25,717 | $127,125 | $647,889 | 5 8 9 11 10 10 18 18 23 24 13 | 4 | 1 | 0 | 0.0 |
| 5 | yes | - | - | 0 | 24 | $25,630 | $354,959 | $705,591 | 5 7 10 12 14 22 19 19 15 15 22 | 4 | 1 | 1 | 0.0 |
| 6 | yes | - | - | 0 | 24 | $39,091 | $684,901 | $697,921 | 6 12 14 22 19 17 25 16 12 10 9 | 3 | 1 | 0 | 0.0 |
| 7 | yes | - | - | 0 | 22 | $21,834 | $121,195 | $599,859 | 5 6 8 9 10 9 9 13 13 13 21 | 5 | 1 | 0 | 0.0 |
| 8 | yes | - | - | 0 | 15 | $57,915 | $105,073 | $0 | 5 7 9 10 10 18 18 16 23 18 16 | 3 | 1 | 0 | 0.0 |
| 9 | yes | - | - | 0 | 16 | $47,944 | $52,664 | $0 | 4 7 9 10 11 20 18 15 14 12 11 | 3 | 1 | 1 | 0.0 |
| 10 | yes | - | - | 0 | 24 | $47,885 | $488,671 | $908,187 | 6 12 12 14 16 17 13 15 14 11 10 | 2 | 1 | 0 | 0.0 |
| 11 | yes | - | - | 0 | 24 | $33,439 | $115,000 | $735,112 | 6 9 8 9 11 10 10 13 14 18 18 | 6 | 1 | 1 | 0.0 |
| 12 | yes | - | - | 0 | 23 | $49,370 | $526,079 | $855,611 | 9 13 15 11 12 12 15 13 14 12 11 | 3 | 1 | 0 | 0.0 |
| 13 | yes | - | - | 0 | 21 | $11,104 | $1,530,179 | $864,619 | 5 7 9 10 9 12 16 15 16 26 23 | 4 | 1 | 0 | 0.0 |
| 14 | yes | - | - | 0 | 24 | $42,718 | $1,273,018 | $1,025,729 | 6 9 9 9 11 10 10 11 26 18 20 | 3 | 1 | 0 | 0.0 |
| 15 | yes | - | - | 0 | 24 | $51,178 | $1,332,666 | $947,972 | 6 8 12 18 18 18 17 19 20 14 17 | 2 | 1 | 0 | 0.0 |
| 16 | yes | - | - | 0 | 23 | $30,445 | $394,381 | $779,043 | 7 9 14 16 18 19 24 21 19 19 13 | 4 | 1 | 0 | 0.0 |
| 17 | yes | - | - | 0 | 17 | $46,322 | $52,264 | $0 | 5 8 9 10 10 10 10 10 11 11 19 | 3 | 1 | 0 | 0.0 |
| 18 | yes | - | - | 0 | 24 | $39,344 | $909,792 | $941,720 | 7 8 10 12 13 19 18 16 18 14 11 | 4 | 1 | 0 | 0.0 |
| 19 | yes | - | - | 0 | 23 | $40,955 | $129,458 | $704,356 | 5 9 9 9 8 8 8 8 9 9 8 | 5 | 1 | 0 | 0.0 |
| 20 | yes | - | - | 0 | 23 | $30,976 | $1,457,299 | $888,663 | 5 8 9 11 15 18 17 24 26 29 18 | 4 | 1 | 0 | 0.0 |
| 21 | yes | - | - | 93 | 2 | $5,183 | $-20,266 | $0 | 4 7 7 7 5 5 4 7 9 11 11 | - | 1 | 0 | 0.0 |
| 22 | yes | - | - | 84 | 2 | $11,156 | $-12,699 | $0 | 5 7 8 9 9 9 9 8 8 8 8 | - | 1 | 0 | 0.0 |
| 23 | yes | - | - | 13 | 6 | $31,114 | $87,334 | $0 | 5 8 10 11 12 11 11 10 9 9 9 | 3 | 1 | 0 | 0.0 |
| 24 | yes | - | - | 0 | 23 | $32,033 | $1,394,085 | $891,690 | 5 7 13 12 14 21 18 21 22 17 23 | 4 | 1 | 0 | 0.0 |
| 25 | yes | - | - | 0 | 23 | $25,608 | $79,997 | $421,330 | 6 8 8 9 9 9 17 16 22 21 16 | 5 | 1 | 0 | 0.0 |
| 26 | yes | - | - | 0 | 10 | $69,350 | $54,013 | $0 | 5 8 9 10 10 11 11 13 22 19 17 | 3 | 1 | 0 | 0.0 |
| 27 | yes | - | - | 0 | 16 | $40,624 | $193,979 | $779,035 | 6 10 11 10 20 18 25 27 19 18 20 | 4 | 1 | 0 | 0.0 |
| 28 | yes | - | - | 0 | 24 | $49,220 | $127,177 | $651,403 | 6 8 9 10 10 10 10 9 9 8 8 | 3 | 1 | 0 | 0.0 |
| 29 | yes | - | - | 20 | 8 | $42,064 | $35,991 | $0 | 5 8 9 9 10 10 10 18 21 17 15 | 7 | 1 | 0 | 0.0 |
| 30 | yes | - | - | 0 | 24 | $47,150 | $134,602 | $615,074 | 5 9 8 9 9 9 9 8 8 8 8 | 3 | 1 | 0 | 0.0 |
| 31 | yes | - | - | 0 | 23 | $66,239 | $135,762 | $598,536 | 6 8 9 10 11 11 18 19 19 18 19 | 4 | 1 | 1 | 0.0 |
| 32 | yes | - | - | 0 | 16 | $14,619 | $107,684 | $599,507 | 5 8 10 10 21 16 14 18 19 19 19 | 3 | 1 | 0 | 0.0 |
| 33 | yes | - | - | 0 | 14 | $13,662 | $1,371,857 | $720,563 | 6 8 14 15 19 19 21 27 20 23 22 | 3 | 1 | 0 | 0.0 |
| 34 | yes | - | - | 0 | 22 | $43,274 | $127,909 | $502,304 | 6 8 9 9 10 10 10 17 18 15 22 | 4 | 1 | 0 | 0.0 |
| 35 | yes | - | - | 80 | 2 | $21,377 | $-10,828 | $0 | 5 6 7 8 8 8 6 7 8 8 8 | - | 1 | 0 | 0.0 |
| 36 | yes | - | - | 0 | 21 | $42,432 | $342,504 | $850,219 | 6 9 11 14 15 14 16 19 18 19 16 | 3 | 1 | 0 | 0.0 |
| 37 | yes | - | - | 0 | 22 | $36,813 | $1,662,098 | $956,735 | 6 8 13 13 21 19 20 14 20 21 20 | 3 | 1 | 2 | 0.0 |
| 38 | yes | - | - | 0 | 24 | $51,232 | $132,810 | $657,662 | 5 11 13 10 10 9 10 10 12 12 14 | 5 | 1 | 0 | 0.0 |
| 39 | yes | - | - | 0 | 24 | $44,074 | $138,059 | $631,074 | 4 7 7 9 9 11 11 12 12 14 17 | 4 | 1 | 0 | 0.0 |
| 40 | yes | - | - | 0 | 18 | $6,370 | $1,659,292 | $1,038,158 | 5 8 10 8 11 12 15 17 25 24 25 | 3 | 1 | 0 | 0.0 |

## cautious/events-on

| Seed | Survived | Captured | Deposed | Insolvent months | Members | Revenue | Dirty | Clean | Heat by year | First case | Plazas | Named | Events/yr |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | yes | - | - | 0 | 24 | $37,800 | $120,024 | $589,502 | 6 7 8 8 9 9 10 10 9 8 7 | 7 | 1 | 0 | 6.3 |
| 2 | yes | - | - | 0 | 23 | $37,337 | $114,415 | $403,758 | 5 7 8 16 15 13 19 16 20 16 14 | 2 | 1 | 0 | 6.9 |
| 3 | yes | - | - | 0 | 21 | $35,233 | $1,470,000 | $961,705 | 6 8 10 10 14 16 16 30 27 16 17 | 4 | 1 | 0 | 7.5 |
| 4 | yes | - | - | 0 | 24 | $25,717 | $127,125 | $647,889 | 5 8 9 11 10 10 18 18 23 24 13 | 4 | 1 | 0 | 7.0 |
| 5 | yes | - | - | 0 | 24 | $25,630 | $354,959 | $705,591 | 5 7 10 12 14 22 19 19 15 15 22 | 4 | 1 | 1 | 7.2 |
| 6 | yes | - | - | 0 | 24 | $39,091 | $684,901 | $697,921 | 6 12 14 22 19 17 25 16 12 10 9 | 3 | 1 | 0 | 8.0 |
| 7 | yes | - | - | 0 | 22 | $21,834 | $121,195 | $599,859 | 5 6 8 9 10 9 9 13 13 13 21 | 5 | 1 | 0 | 6.6 |
| 8 | yes | - | - | 0 | 15 | $57,915 | $105,073 | $0 | 5 7 9 10 10 18 18 16 23 18 16 | 3 | 1 | 0 | 6.8 |
| 9 | yes | - | - | 0 | 16 | $47,944 | $52,664 | $0 | 4 7 9 10 11 20 18 15 14 12 11 | 3 | 1 | 1 | 5.6 |
| 10 | yes | - | - | 0 | 24 | $47,885 | $488,671 | $908,187 | 6 12 12 14 16 17 13 15 14 11 10 | 2 | 1 | 0 | 7.5 |
| 11 | yes | - | - | 0 | 24 | $33,439 | $115,000 | $735,112 | 6 9 8 9 11 10 10 13 14 18 18 | 6 | 1 | 1 | 7.0 |
| 12 | yes | - | - | 0 | 23 | $49,370 | $526,079 | $855,611 | 9 13 15 11 12 12 15 13 14 12 11 | 3 | 1 | 0 | 7.0 |
| 13 | yes | - | - | 0 | 21 | $11,104 | $1,530,179 | $864,619 | 5 7 9 10 9 12 16 15 16 26 23 | 4 | 1 | 0 | 7.9 |
| 14 | yes | - | - | 0 | 24 | $42,718 | $1,273,018 | $1,025,729 | 6 9 9 9 11 10 10 11 26 18 20 | 3 | 1 | 0 | 6.4 |
| 15 | yes | - | - | 0 | 24 | $51,178 | $1,332,666 | $947,972 | 6 8 12 18 18 18 17 19 20 14 17 | 2 | 1 | 0 | 7.2 |
| 16 | yes | - | - | 0 | 23 | $30,445 | $394,381 | $779,043 | 7 9 14 16 18 19 24 21 19 19 13 | 4 | 1 | 0 | 5.9 |
| 17 | yes | - | - | 0 | 17 | $46,322 | $52,264 | $0 | 5 8 9 10 10 10 10 10 11 11 19 | 3 | 1 | 0 | 7.0 |
| 18 | yes | - | - | 0 | 24 | $39,344 | $909,792 | $941,720 | 7 8 10 12 13 19 18 16 18 14 11 | 4 | 1 | 0 | 6.9 |
| 19 | yes | - | - | 0 | 23 | $40,955 | $129,458 | $704,356 | 5 9 9 9 8 8 8 8 9 9 8 | 5 | 1 | 0 | 7.7 |
| 20 | yes | - | - | 0 | 23 | $30,976 | $1,457,299 | $888,663 | 5 8 9 11 15 18 17 24 26 29 18 | 4 | 1 | 0 | 7.5 |
| 21 | yes | - | - | 93 | 2 | $5,183 | $-20,266 | $0 | 4 7 7 7 5 5 4 7 9 11 11 | - | 1 | 0 | 6.6 |
| 22 | yes | - | - | 84 | 2 | $11,156 | $-12,699 | $0 | 5 7 8 9 9 9 9 8 8 8 8 | - | 1 | 0 | 6.7 |
| 23 | yes | - | - | 13 | 6 | $31,114 | $87,334 | $0 | 5 8 10 11 12 11 11 10 9 9 9 | 3 | 1 | 0 | 5.8 |
| 24 | yes | - | - | 0 | 23 | $32,033 | $1,394,085 | $891,690 | 5 7 13 12 14 21 18 21 22 17 23 | 4 | 1 | 0 | 8.0 |
| 25 | yes | - | - | 0 | 23 | $25,608 | $79,997 | $421,330 | 6 8 8 9 9 9 17 16 22 21 16 | 5 | 1 | 0 | 7.5 |
| 26 | yes | - | - | 0 | 10 | $69,350 | $54,013 | $0 | 5 8 9 10 10 11 11 13 22 19 17 | 3 | 1 | 0 | 7.3 |
| 27 | yes | - | - | 0 | 16 | $40,624 | $193,979 | $779,035 | 6 10 11 10 20 18 25 27 19 18 20 | 4 | 1 | 0 | 6.6 |
| 28 | yes | - | - | 0 | 24 | $49,220 | $127,177 | $651,403 | 6 8 9 10 10 10 10 9 9 8 8 | 3 | 1 | 0 | 5.5 |
| 29 | yes | - | - | 20 | 8 | $42,064 | $35,991 | $0 | 5 8 9 9 10 10 10 18 21 17 15 | 7 | 1 | 0 | 6.7 |
| 30 | yes | - | - | 0 | 24 | $47,150 | $134,602 | $615,074 | 5 9 8 9 9 9 9 8 8 8 8 | 3 | 1 | 0 | 6.8 |
| 31 | yes | - | - | 0 | 23 | $66,239 | $135,762 | $598,536 | 6 8 9 10 11 11 18 19 19 18 19 | 4 | 1 | 1 | 6.1 |
| 32 | yes | - | - | 0 | 16 | $14,619 | $107,684 | $599,507 | 5 8 10 10 21 16 14 18 19 19 19 | 3 | 1 | 0 | 7.6 |
| 33 | yes | - | - | 0 | 14 | $13,662 | $1,371,857 | $720,563 | 6 8 14 15 19 19 21 27 20 23 22 | 3 | 1 | 0 | 6.6 |
| 34 | yes | - | - | 0 | 22 | $43,274 | $127,909 | $502,304 | 6 8 9 9 10 10 10 17 18 15 22 | 4 | 1 | 0 | 7.3 |
| 35 | yes | - | - | 80 | 2 | $21,377 | $-10,828 | $0 | 5 6 7 8 8 8 6 7 8 8 8 | - | 1 | 0 | 6.7 |
| 36 | yes | - | - | 0 | 21 | $42,432 | $342,504 | $850,219 | 6 9 11 14 15 14 16 19 18 19 16 | 3 | 1 | 0 | 7.5 |
| 37 | yes | - | - | 0 | 22 | $36,813 | $1,662,098 | $956,735 | 6 8 13 13 21 19 20 14 20 21 20 | 3 | 1 | 2 | 6.3 |
| 38 | yes | - | - | 0 | 24 | $51,232 | $132,810 | $657,662 | 5 11 13 10 10 9 10 10 12 12 14 | 5 | 1 | 0 | 6.7 |
| 39 | yes | - | - | 0 | 24 | $44,074 | $138,059 | $631,074 | 4 7 7 9 9 11 11 12 12 14 17 | 4 | 1 | 0 | 7.3 |
| 40 | yes | - | - | 0 | 18 | $6,370 | $1,659,292 | $1,038,158 | 5 8 10 8 11 12 15 17 25 24 25 | 3 | 1 | 0 | 7.8 |

## aggressive

| Seed | Survived | Captured | Deposed | Insolvent months | Members | Revenue | Dirty | Clean | Heat by year | First case | Plazas | Named | Events/yr |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | yes | - | - | 0 | 44 | $365,732 | $44,503 | $0 | 17 21 28 31 43 46 56 57 61 64 58 | 1 | 3 | 229 | 0.0 |
| 2 | no | 10 | - | 24 | 21 | $1,189,942 | $-199,071 | $0 | 13 20 24 38 49 56 65 64 52 41 35 | 2 | 3 | 131 | 0.0 |
| 3 | no | 9 | - | 0 | 35 | $445,982 | $1,971,397 | $0 | 13 19 28 49 56 63 64 61 38 | 2 | 3 | 239 | 0.0 |
| 4 | no | 7 | - | 2 | 30 | $1,435,181 | $-44,163 | $0 | 14 21 22 21 31 51 65 49 51 45 48 | 3 | 4 | 153 | 0.0 |
| 5 | no | 9 | - | 0 | 40 | $383,002 | $1,306,475 | $0 | 14 19 22 30 45 65 72 65 42 43 39 | 2 | 3 | 234 | 0.0 |
| 6 | yes | - | - | 0 | 47 | $396,432 | $873,437 | $0 | 15 23 32 53 48 53 56 40 30 30 28 | 2 | 3 | 206 | 0.0 |
| 7 | yes | - | - | 13 | 11 | $437,113 | $1,854 | $0 | 15 21 30 35 38 47 54 45 46 49 52 | 2 | 2 | 105 | 0.0 |
| 8 | no | 10 | - | 60 | 2 | $60,024 | $7,283 | $0 | 15 22 28 31 35 37 42 48 70 | 2 | 1 | 0 | 0.0 |
| 9 | no | 9 | - | 48 | 2 | $3,904 | $17,394 | $0 | 14 26 34 42 29 29 32 39 | 2 | 1 | 0 | 0.0 |
| 10 | yes | - | - | 0 | 48 | $343,173 | $1,213,883 | $0 | 13 18 31 45 54 57 30 35 39 39 33 | 2 | 3 | 191 | 0.0 |
| 11 | no | 9 | - | 0 | 27 | $384,847 | $342,923 | $0 | 16 27 31 33 43 49 58 56 52 37 | 2 | 3 | 176 | 0.0 |
| 12 | no | 10 | - | 0 | 47 | $349,540 | $632,166 | $0 | 13 19 29 34 40 52 63 68 46 47 41 | 2 | 3 | 195 | 0.0 |
| 13 | yes | - | - | 0 | 34 | $302,519 | $2,023,640 | $0 | 14 19 26 44 50 57 58 44 33 35 39 | 2 | 3 | 132 | 0.0 |
| 14 | no | 8 | - | 0 | 45 | $513,578 | $1,365,761 | $0 | 15 20 31 39 48 63 67 44 38 | 2 | 3 | 167 | 0.0 |
| 15 | yes | - | - | 0 | 44 | $2,395,712 | $550,114 | $0 | 13 16 36 49 63 51 41 35 36 38 38 | 1 | 3 | 242 | 0.0 |
| 16 | no | 10 | - | 0 | 40 | $365,231 | $2,535,645 | $0 | 12 16 23 44 60 66 77 80 60 40 42 | 2 | 4 | 207 | 0.0 |
| 17 | yes | - | - | 45 | 1 | $3,483 | $241,275 | $0 | 15 24 32 42 22 20 20 19 20 20 20 | 2 | 1 | 0 | 0.0 |
| 18 | no | 11 | - | 0 | 42 | $463,282 | $471,313 | $0 | 14 19 21 23 40 56 75 53 41 40 35 | 2 | 3 | 221 | 0.0 |
| 19 | yes | - | - | 0 | 35 | $162,946 | $293,986 | $0 | 15 22 22 23 21 23 38 61 73 59 61 | 2 | 3 | 105 | 0.0 |
| 20 | no | 8 | - | 0 | 38 | $310,663 | $1,491,891 | $0 | 13 21 24 26 37 46 56 66 69 | 2 | 3 | 140 | 0.0 |
| 21 | no | 10 | - | 110 | 1 | $2,126 | $-211,150 | $0 | 14 20 28 35 49 55 72 30 30 | 2 | 1 | 0 | 0.0 |
| 22 | no | 8 | - | 80 | 1 | $3,890 | $-238,514 | $0 | 16 26 32 46 48 21 19 | 2 | 1 | 0 | 0.0 |
| 23 | no | 9 | - | 39 | 2 | $14,520 | $66,224 | $0 | 16 19 22 31 40 56 68 70 | 2 | 2 | 0 | 0.0 |
| 24 | no | 9 | - | 0 | 45 | $201,002 | $2,531,597 | $0 | 12 18 20 33 56 65 70 45 43 41 | 2 | 3 | 182 | 0.0 |
| 25 | yes | - | - | 30 | 31 | $221,149 | $1,713 | $0 | 14 19 24 26 31 40 53 47 42 34 37 | 2 | 2 | 159 | 0.0 |
| 26 | no | 9 | - | 81 | 3 | $98,003 | $4,565 | $0 | 16 25 30 34 38 37 45 64 | 2 | 1 | 0 | 0.0 |
| 27 | yes | - | - | 0 | 28 | $286,571 | $552,120 | $0 | 16 21 25 34 45 48 60 58 64 55 55 | 2 | 4 | 158 | 0.0 |
| 28 | no | 8 | - | 0 | 43 | $209,677 | $80,933 | $0 | 11 18 27 30 41 47 52 53 47 35 34 | 2 | 2 | 156 | 0.0 |
| 29 | yes | - | - | 26 | 1 | $0 | $321,914 | $0 | 17 23 35 34 56 46 68 28 33 28 27 | 1 | 1 | 0 | 0.0 |
| 30 | yes | - | - | 0 | 41 | $259,977 | $191,137 | $0 | 15 22 26 31 47 54 63 38 39 31 33 | 2 | 2 | 169 | 0.0 |
| 31 | no | 9 | - | 0 | 30 | $610,939 | $9,360 | $0 | 14 23 25 29 40 56 63 65 60 46 44 | 2 | 4 | 192 | 0.0 |
| 32 | no | 8 | - | 6 | 20 | $1,445,356 | $73,511 | $0 | 14 19 35 42 55 63 40 35 34 35 35 | 2 | 3 | 190 | 0.0 |
| 33 | no | 8 | - | 0 | 31 | $228,254 | $2,260,368 | $0 | 13 20 25 33 49 60 63 65 43 | 2 | 3 | 156 | 0.0 |
| 34 | yes | - | - | 1 | 18 | $383,938 | $67,092 | $0 | 17 26 28 29 36 36 50 56 50 38 36 | 2 | 2 | 184 | 0.0 |
| 35 | no | 6 | - | 52 | 4 | $67,646 | $-150,556 | $0 | 16 26 31 42 54 | 2 | 1 | 0 | 0.0 |
| 36 | yes | - | - | 0 | 43 | $382,708 | $1,183,693 | $0 | 15 19 24 34 50 56 58 46 31 33 37 | 2 | 3 | 207 | 0.0 |
| 37 | yes | - | - | 0 | 49 | $137,109 | $1,786,641 | $0 | 14 19 26 40 50 59 61 55 58 41 44 | 2 | 3 | 140 | 0.0 |
| 38 | yes | - | - | 0 | 38 | $248,202 | $284,250 | $0 | 16 24 25 29 31 37 52 53 55 63 42 | 2 | 3 | 143 | 0.0 |
| 39 | yes | - | - | 0 | 51 | $252,295 | $119,548 | $0 | 15 19 22 26 34 47 54 65 63 50 45 | 2 | 3 | 129 | 0.0 |
| 40 | no | 8 | - | 0 | 39 | $162,812 | $1,445,573 | $0 | 14 20 23 36 50 62 60 52 43 43 42 | 2 | 3 | 178 | 0.0 |

## aggressive/events-on

| Seed | Survived | Captured | Deposed | Insolvent months | Members | Revenue | Dirty | Clean | Heat by year | First case | Plazas | Named | Events/yr |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | yes | - | - | 0 | 44 | $365,732 | $44,503 | $0 | 17 21 28 31 43 46 56 57 61 64 58 | 1 | 3 | 229 | 10.5 |
| 2 | no | 10 | - | 24 | 21 | $1,189,942 | $-199,071 | $0 | 13 20 24 38 49 56 65 64 52 41 35 | 2 | 3 | 131 | 9.9 |
| 3 | no | 9 | - | 0 | 35 | $445,982 | $1,971,397 | $0 | 13 19 28 49 56 63 64 61 38 | 2 | 3 | 239 | 10.2 |
| 4 | no | 7 | - | 2 | 30 | $1,435,181 | $-44,163 | $0 | 14 21 22 21 31 51 65 49 51 45 48 | 3 | 4 | 153 | 9.3 |
| 5 | no | 9 | - | 0 | 40 | $383,002 | $1,306,475 | $0 | 14 19 22 30 45 65 72 65 42 43 39 | 2 | 3 | 234 | 10.5 |
| 6 | yes | - | - | 0 | 47 | $396,432 | $873,437 | $0 | 15 23 32 53 48 53 56 40 30 30 28 | 2 | 3 | 206 | 11.1 |
| 7 | yes | - | - | 13 | 11 | $437,113 | $1,854 | $0 | 15 21 30 35 38 47 54 45 46 49 52 | 2 | 2 | 105 | 9.2 |
| 8 | no | 10 | - | 60 | 2 | $60,024 | $7,283 | $0 | 15 22 28 31 35 37 42 48 70 | 2 | 1 | 0 | 9.2 |
| 9 | no | 9 | - | 48 | 2 | $3,904 | $17,394 | $0 | 14 26 34 42 29 29 32 39 | 2 | 1 | 0 | 7.4 |
| 10 | yes | - | - | 0 | 48 | $343,173 | $1,213,883 | $0 | 13 18 31 45 54 57 30 35 39 39 33 | 2 | 3 | 191 | 10.6 |
| 11 | no | 9 | - | 0 | 27 | $384,847 | $342,923 | $0 | 16 27 31 33 43 49 58 56 52 37 | 2 | 3 | 176 | 10.5 |
| 12 | no | 10 | - | 0 | 47 | $349,540 | $632,166 | $0 | 13 19 29 34 40 52 63 68 46 47 41 | 2 | 3 | 195 | 9.9 |
| 13 | yes | - | - | 0 | 34 | $302,519 | $2,023,640 | $0 | 14 19 26 44 50 57 58 44 33 35 39 | 2 | 3 | 132 | 11.5 |
| 14 | no | 8 | - | 0 | 45 | $513,578 | $1,365,761 | $0 | 15 20 31 39 48 63 67 44 38 | 2 | 3 | 167 | 9.7 |
| 15 | yes | - | - | 0 | 44 | $2,395,712 | $550,114 | $0 | 13 16 36 49 63 51 41 35 36 38 38 | 1 | 3 | 242 | 11.3 |
| 16 | no | 10 | - | 0 | 40 | $365,231 | $2,535,644 | $0 | 12 16 23 44 60 66 77 80 60 40 42 | 2 | 4 | 207 | 9.4 |
| 17 | yes | - | - | 45 | 1 | $3,483 | $241,275 | $0 | 15 24 32 42 22 20 20 19 20 20 20 | 2 | 1 | 0 | 7.6 |
| 18 | no | 11 | - | 0 | 42 | $463,282 | $471,313 | $0 | 14 19 21 23 40 56 75 53 41 40 35 | 2 | 3 | 221 | 10.6 |
| 19 | yes | - | - | 0 | 35 | $162,946 | $293,986 | $0 | 15 22 22 23 21 23 38 61 73 59 61 | 2 | 3 | 105 | 10.7 |
| 20 | no | 8 | - | 0 | 38 | $310,663 | $1,491,891 | $0 | 13 21 24 26 37 46 56 66 69 | 2 | 3 | 140 | 10.7 |
| 21 | no | 10 | - | 110 | 1 | $2,126 | $-211,150 | $0 | 14 20 28 35 49 55 72 30 30 | 2 | 1 | 0 | 9.1 |
| 22 | no | 8 | - | 80 | 1 | $3,890 | $-238,514 | $0 | 16 26 32 46 48 21 19 | 2 | 1 | 0 | 9.7 |
| 23 | no | 9 | - | 39 | 2 | $14,520 | $66,224 | $0 | 16 19 22 31 40 56 68 70 | 2 | 2 | 0 | 8.3 |
| 24 | no | 9 | - | 0 | 44 | $201,002 | $2,537,723 | $0 | 12 18 20 33 56 65 70 45 42 41 | 2 | 3 | 182 | 11.2 |
| 25 | yes | - | - | 30 | 31 | $221,149 | $1,713 | $0 | 14 19 24 26 31 40 53 47 42 34 37 | 2 | 2 | 159 | 10.9 |
| 26 | no | 9 | - | 81 | 3 | $98,003 | $4,565 | $0 | 16 25 30 34 38 37 45 64 | 2 | 1 | 0 | 10.9 |
| 27 | yes | - | - | 0 | 28 | $286,571 | $552,120 | $0 | 16 21 25 34 45 48 60 58 64 55 55 | 2 | 4 | 158 | 10.2 |
| 28 | no | 8 | - | 0 | 43 | $209,677 | $80,933 | $0 | 11 18 27 30 41 47 52 53 47 35 34 | 2 | 2 | 156 | 9.8 |
| 29 | yes | - | - | 26 | 1 | $0 | $321,914 | $0 | 17 23 35 34 56 46 68 28 33 28 27 | 1 | 1 | 0 | 6.8 |
| 30 | yes | - | - | 0 | 41 | $259,977 | $191,137 | $0 | 15 22 26 31 47 54 63 38 39 31 33 | 2 | 2 | 169 | 10.8 |
| 31 | no | 9 | - | 0 | 30 | $610,939 | $9,360 | $0 | 14 23 25 29 40 56 63 65 60 46 44 | 2 | 4 | 192 | 10.8 |
| 32 | no | 8 | - | 6 | 20 | $1,445,356 | $73,511 | $0 | 14 19 35 42 55 63 40 35 34 35 35 | 2 | 3 | 190 | 11.0 |
| 33 | no | 8 | - | 0 | 31 | $228,254 | $2,260,368 | $0 | 13 20 25 33 49 60 63 65 43 | 2 | 3 | 156 | 9.7 |
| 34 | yes | - | - | 1 | 18 | $383,938 | $67,092 | $0 | 17 26 28 29 36 36 50 56 50 38 36 | 2 | 2 | 184 | 10.0 |
| 35 | no | 6 | - | 52 | 4 | $67,646 | $-150,556 | $0 | 16 26 31 42 54 | 2 | 1 | 0 | 10.1 |
| 36 | yes | - | - | 0 | 43 | $382,708 | $1,183,693 | $0 | 15 19 24 34 50 56 58 46 31 33 37 | 2 | 3 | 207 | 10.5 |
| 37 | yes | - | - | 0 | 49 | $137,109 | $1,786,641 | $0 | 14 19 26 40 50 59 61 55 58 41 44 | 2 | 3 | 140 | 10.0 |
| 38 | yes | - | - | 0 | 38 | $248,202 | $284,250 | $0 | 16 24 25 29 31 37 52 53 55 63 42 | 2 | 3 | 143 | 10.1 |
| 39 | yes | - | - | 0 | 51 | $252,295 | $119,548 | $0 | 15 19 22 26 34 47 54 65 63 50 45 | 2 | 3 | 129 | 11.7 |
| 40 | no | 8 | - | 0 | 39 | $162,812 | $1,445,573 | $0 | 14 20 23 36 50 62 60 52 43 43 42 | 2 | 3 | 178 | 10.5 |

## launderer

| Seed | Survived | Captured | Deposed | Insolvent months | Members | Revenue | Dirty | Clean | Heat by year | First case | Plazas | Named | Events/yr |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | yes | - | - | 0 | 24 | $23,637 | $108,222 | $58,630 | 5 8 9 10 10 12 16 23 18 22 19 | 6 | 1 | 0 | 0.0 |
| 2 | yes | - | - | 0 | 24 | $36,011 | $125,524 | $61,633 | 6 7 9 10 10 10 11 14 19 19 18 | 4 | 1 | 0 | 0.0 |
| 3 | yes | - | - | 0 | 22 | $13,860 | $235,729 | $70,443 | 6 8 11 13 19 19 23 21 18 19 28 | 4 | 1 | 0 | 0.0 |
| 4 | yes | - | - | 0 | 24 | $26,579 | $124,669 | $57,569 | 6 8 10 12 13 13 22 25 27 21 20 | 2 | 1 | 0 | 0.0 |
| 5 | yes | - | - | 0 | 24 | $41,886 | $195,290 | $60,277 | 5 8 12 13 14 22 23 19 23 20 21 | 3 | 1 | 1 | 0.0 |
| 6 | yes | - | - | 0 | 24 | $32,498 | $206,844 | $62,658 | 8 14 15 21 22 17 32 20 21 19 16 | 3 | 1 | 0 | 0.0 |
| 7 | yes | - | - | 0 | 15 | $1,670 | $127,657 | $65,937 | 5 7 9 11 12 12 16 26 26 25 28 | 5 | 1 | 0 | 0.0 |
| 8 | yes | - | - | 0 | 17 | $59,680 | $85,172 | $46,559 | 5 8 10 12 12 19 19 20 22 17 16 | 2 | 1 | 0 | 0.0 |
| 9 | yes | - | - | 0 | 15 | $25,192 | $45,726 | $361,279 | 5 8 10 13 15 16 16 15 15 21 18 | 3 | 1 | 0 | 0.0 |
| 10 | yes | - | - | 0 | 21 | $11,171 | $185,757 | $74,596 | 6 10 12 17 21 23 22 17 21 24 25 | 2 | 1 | 0 | 0.0 |
| 11 | yes | - | - | 0 | 24 | $35,541 | $133,478 | $63,038 | 7 10 10 11 13 13 14 18 19 19 19 | 4 | 1 | 1 | 0.0 |
| 12 | yes | - | - | 0 | 24 | $28,527 | $205,461 | $57,494 | 9 13 14 12 11 16 23 21 25 22 18 | 2 | 1 | 0 | 0.0 |
| 13 | yes | - | - | 0 | 24 | $40,855 | $255,807 | $61,254 | 6 9 12 15 20 23 24 16 17 21 22 | 3 | 1 | 0 | 0.0 |
| 14 | yes | - | - | 0 | 24 | $33,455 | $253,609 | $61,632 | 6 9 11 12 18 18 20 21 24 24 23 | 3 | 1 | 0 | 0.0 |
| 15 | no | 9 | - | 0 | 24 | $32,405 | $251,690 | $73,050 | 7 13 17 18 20 21 19 21 22 19 26 | 2 | 1 | 0 | 0.0 |
| 16 | yes | - | - | 0 | 23 | $8,044 | $209,352 | $58,526 | 7 10 14 17 20 20 22 22 22 19 30 | 4 | 1 | 0 | 0.0 |
| 17 | yes | - | - | 2 | 17 | $49,481 | $57,495 | $260,387 | 6 8 10 11 12 13 22 18 18 17 17 | 5 | 1 | 0 | 0.0 |
| 18 | yes | - | - | 0 | 24 | $41,787 | $205,649 | $62,792 | 7 9 11 14 18 18 23 24 18 17 16 | 3 | 1 | 0 | 0.0 |
| 19 | yes | - | - | 0 | 23 | $41,957 | $132,935 | $56,472 | 5 11 10 9 10 11 14 15 14 17 16 | 4 | 1 | 0 | 0.0 |
| 20 | yes | - | - | 0 | 19 | $10,589 | $233,040 | $74,833 | 5 8 9 13 17 18 18 22 29 26 25 | 4 | 1 | 0 | 0.0 |
| 21 | yes | - | - | 97 | 2 | $5,146 | $-27,444 | $153,341 | 5 7 7 7 5 5 4 7 9 11 11 | - | 1 | 0 | 0.0 |
| 22 | yes | - | - | 96 | 1 | $8,245 | $-20,394 | $153,274 | 5 8 9 11 12 11 7 7 8 8 7 | 4 | 1 | 0 | 0.0 |
| 23 | yes | - | - | 0 | 12 | $40,046 | $52,999 | $57,438 | 5 9 12 20 19 25 23 19 28 21 20 | 2 | 1 | 0 | 0.0 |
| 24 | yes | - | - | 0 | 23 | $39,799 | $272,950 | $60,345 | 6 11 12 12 17 25 21 19 22 21 19 | 2 | 1 | 0 | 0.0 |
| 25 | yes | - | - | 0 | 24 | $40,722 | $110,038 | $59,899 | 6 8 8 9 10 10 10 14 16 17 22 | 4 | 1 | 0 | 0.0 |
| 26 | yes | - | - | 0 | 14 | $34,682 | $70,423 | $200,967 | 5 9 10 12 14 15 16 17 27 22 18 | 4 | 1 | 0 | 0.0 |
| 27 | yes | - | - | 0 | 15 | $13,199 | $181,290 | $61,696 | 7 9 10 12 13 15 18 20 29 31 30 | 2 | 1 | 1 | 0.0 |
| 28 | yes | - | - | 25 | 13 | $47,366 | $13,089 | $60,652 | 6 9 10 12 13 13 23 21 26 21 19 | 2 | 1 | 0 | 0.0 |
| 29 | yes | - | - | 14 | 13 | $57,282 | $1,011 | $259,777 | 5 9 10 10 10 11 11 13 17 18 18 | 8 | 1 | 0 | 0.0 |
| 30 | yes | - | - | 0 | 24 | $43,367 | $124,976 | $64,647 | 8 11 9 10 10 10 10 11 12 16 18 | 3 | 1 | 0 | 0.0 |
| 31 | yes | - | - | 0 | 24 | $34,091 | $116,333 | $62,871 | 5 8 10 12 14 16 16 28 24 22 21 | 4 | 1 | 0 | 0.0 |
| 32 | yes | - | - | 0 | 21 | $16,934 | $111,841 | $56,213 | 5 9 11 12 13 13 24 20 24 21 29 | 3 | 1 | 0 | 0.0 |
| 33 | yes | - | - | 0 | 22 | $24,339 | $289,903 | $83,008 | 7 11 15 15 20 23 25 18 22 23 23 | 3 | 1 | 0 | 0.0 |
| 34 | yes | - | - | 0 | 24 | $19,849 | $99,487 | $55,556 | 6 8 10 11 12 13 15 18 19 28 21 | 2 | 1 | 0 | 0.0 |
| 35 | yes | - | - | 88 | 2 | $21,393 | $-19,950 | $152,930 | 5 7 8 9 9 9 8 7 8 8 9 | - | 1 | 0 | 0.0 |
| 36 | yes | - | - | 0 | 22 | $19,736 | $179,478 | $59,299 | 6 9 10 13 15 20 23 24 22 25 27 | 3 | 1 | 0 | 0.0 |
| 37 | yes | - | - | 0 | 21 | $21,800 | $210,213 | $64,915 | 8 12 16 19 19 24 20 21 30 24 29 | 3 | 1 | 2 | 0.0 |
| 38 | yes | - | - | 0 | 23 | $47,971 | $133,045 | $57,723 | 6 13 13 17 18 15 17 20 21 20 21 | 3 | 1 | 0 | 0.0 |
| 39 | yes | - | - | 0 | 24 | $38,399 | $132,790 | $58,884 | 5 7 8 10 11 21 18 18 20 22 19 | 4 | 1 | 0 | 0.0 |
| 40 | yes | - | - | 0 | 23 | $12,438 | $322,385 | $75,337 | 7 9 13 16 18 21 28 21 23 23 24 | 3 | 1 | 0 | 0.0 |

## launderer/events-on

| Seed | Survived | Captured | Deposed | Insolvent months | Members | Revenue | Dirty | Clean | Heat by year | First case | Plazas | Named | Events/yr |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | yes | - | - | 0 | 24 | $23,637 | $108,222 | $58,630 | 5 8 9 10 10 12 16 23 18 22 19 | 6 | 1 | 0 | 6.9 |
| 2 | yes | - | - | 0 | 24 | $36,011 | $125,524 | $61,633 | 6 7 9 10 10 10 11 14 19 19 18 | 4 | 1 | 0 | 7.5 |
| 3 | yes | - | - | 0 | 22 | $13,860 | $235,729 | $70,443 | 6 8 11 13 19 19 23 21 18 19 28 | 4 | 1 | 0 | 7.9 |
| 4 | yes | - | - | 0 | 24 | $26,579 | $124,669 | $57,569 | 6 8 10 12 13 13 22 25 27 21 20 | 2 | 1 | 0 | 7.3 |
| 5 | yes | - | - | 0 | 24 | $41,886 | $195,290 | $60,277 | 5 8 12 13 14 22 23 19 23 20 21 | 3 | 1 | 1 | 7.2 |
| 6 | yes | - | - | 0 | 24 | $32,498 | $206,844 | $62,658 | 8 14 15 21 22 17 32 20 21 19 16 | 3 | 1 | 0 | 7.9 |
| 7 | yes | - | - | 0 | 15 | $1,670 | $127,657 | $65,937 | 5 7 9 11 12 12 16 26 26 25 28 | 5 | 1 | 0 | 6.8 |
| 8 | yes | - | - | 0 | 17 | $59,680 | $85,172 | $46,559 | 5 8 10 12 12 19 19 20 22 17 16 | 2 | 1 | 0 | 7.2 |
| 9 | yes | - | - | 0 | 15 | $25,192 | $45,726 | $361,279 | 5 8 10 13 15 16 16 15 15 21 18 | 3 | 1 | 0 | 5.3 |
| 10 | yes | - | - | 0 | 21 | $11,171 | $185,757 | $74,596 | 6 10 12 17 21 23 22 17 21 24 25 | 2 | 1 | 0 | 7.5 |
| 11 | yes | - | - | 0 | 24 | $35,541 | $133,478 | $63,038 | 7 10 10 11 13 13 14 18 19 19 19 | 4 | 1 | 1 | 7.1 |
| 12 | yes | - | - | 0 | 24 | $28,527 | $205,461 | $57,494 | 9 13 14 12 11 16 23 21 25 22 18 | 2 | 1 | 0 | 7.2 |
| 13 | yes | - | - | 0 | 24 | $40,855 | $255,807 | $61,254 | 6 9 12 15 20 23 24 16 17 21 22 | 3 | 1 | 0 | 8.1 |
| 14 | yes | - | - | 0 | 24 | $33,455 | $253,609 | $61,632 | 6 9 11 12 18 18 20 21 24 24 23 | 3 | 1 | 0 | 7.2 |
| 15 | no | 9 | - | 0 | 24 | $32,405 | $251,690 | $73,050 | 7 13 17 18 20 21 19 21 22 19 26 | 2 | 1 | 0 | 7.1 |
| 16 | yes | - | - | 0 | 23 | $8,044 | $209,352 | $58,526 | 7 10 14 17 20 20 22 22 22 19 30 | 4 | 1 | 0 | 6.0 |
| 17 | yes | - | - | 2 | 17 | $49,481 | $57,495 | $260,387 | 6 8 10 11 12 13 22 18 18 17 17 | 5 | 1 | 0 | 7.9 |
| 18 | yes | - | - | 0 | 24 | $41,787 | $205,649 | $62,792 | 7 9 11 14 18 18 23 24 18 17 16 | 3 | 1 | 0 | 6.9 |
| 19 | yes | - | - | 0 | 23 | $41,957 | $132,935 | $56,472 | 5 11 10 9 10 11 14 15 14 17 16 | 4 | 1 | 0 | 7.5 |
| 20 | yes | - | - | 0 | 19 | $10,589 | $233,040 | $74,833 | 5 8 9 13 17 18 18 22 29 26 25 | 4 | 1 | 0 | 8.4 |
| 21 | yes | - | - | 97 | 2 | $5,146 | $-27,444 | $153,341 | 5 7 7 7 5 5 4 7 9 11 11 | - | 1 | 0 | 6.8 |
| 22 | yes | - | - | 96 | 1 | $8,245 | $-20,394 | $153,274 | 5 8 9 11 12 11 7 7 8 8 7 | 4 | 1 | 0 | 7.2 |
| 23 | yes | - | - | 0 | 12 | $40,046 | $52,999 | $57,438 | 5 9 12 20 19 25 23 19 28 21 20 | 2 | 1 | 0 | 7.0 |
| 24 | yes | - | - | 0 | 23 | $39,799 | $272,950 | $60,345 | 6 11 12 12 17 25 21 19 22 21 19 | 2 | 1 | 0 | 6.5 |
| 25 | yes | - | - | 0 | 24 | $40,722 | $110,038 | $59,899 | 6 8 8 9 10 10 10 14 16 17 22 | 4 | 1 | 0 | 7.5 |
| 26 | yes | - | - | 0 | 14 | $34,682 | $70,423 | $200,967 | 5 9 10 12 14 15 16 17 27 22 18 | 4 | 1 | 0 | 7.2 |
| 27 | yes | - | - | 0 | 15 | $13,199 | $181,290 | $61,696 | 7 9 10 12 13 15 18 20 29 31 30 | 2 | 1 | 1 | 6.7 |
| 28 | yes | - | - | 25 | 13 | $47,366 | $13,089 | $60,652 | 6 9 10 12 13 13 23 21 26 21 19 | 2 | 1 | 0 | 5.8 |
| 29 | yes | - | - | 14 | 13 | $57,282 | $1,011 | $259,777 | 5 9 10 10 10 11 11 13 17 18 18 | 8 | 1 | 0 | 6.7 |
| 30 | yes | - | - | 0 | 24 | $43,367 | $124,976 | $64,647 | 8 11 9 10 10 10 10 11 12 16 18 | 3 | 1 | 0 | 7.2 |
| 31 | yes | - | - | 0 | 24 | $34,091 | $116,333 | $62,871 | 5 8 10 12 14 16 16 28 24 22 21 | 4 | 1 | 0 | 6.1 |
| 32 | yes | - | - | 0 | 21 | $16,934 | $111,841 | $56,213 | 5 9 11 12 13 13 24 20 24 21 29 | 3 | 1 | 0 | 8.0 |
| 33 | yes | - | - | 0 | 22 | $24,339 | $289,903 | $83,008 | 7 11 15 15 20 23 25 18 22 23 23 | 3 | 1 | 0 | 6.0 |
| 34 | yes | - | - | 0 | 24 | $19,849 | $99,487 | $55,556 | 6 8 10 11 12 13 15 18 19 28 21 | 2 | 1 | 0 | 7.4 |
| 35 | yes | - | - | 88 | 2 | $21,393 | $-19,950 | $152,930 | 5 7 8 9 9 9 8 7 8 8 9 | - | 1 | 0 | 7.1 |
| 36 | yes | - | - | 0 | 22 | $19,736 | $179,478 | $59,299 | 6 9 10 13 15 20 23 24 22 25 27 | 3 | 1 | 0 | 7.4 |
| 37 | yes | - | - | 0 | 21 | $21,800 | $210,213 | $64,915 | 8 12 16 19 19 24 20 21 30 24 29 | 3 | 1 | 2 | 6.4 |
| 38 | yes | - | - | 0 | 23 | $47,971 | $133,045 | $57,723 | 6 13 13 17 18 15 17 20 21 20 21 | 3 | 1 | 0 | 7.2 |
| 39 | yes | - | - | 0 | 24 | $38,399 | $132,790 | $58,884 | 5 7 8 10 11 21 18 18 20 22 19 | 4 | 1 | 0 | 7.4 |
| 40 | yes | - | - | 0 | 23 | $12,438 | $322,385 | $75,337 | 7 9 13 16 18 21 28 21 23 23 24 | 3 | 1 | 0 | 7.5 |

## warlord

| Seed | Survived | Captured | Deposed | Insolvent months | Members | Revenue | Dirty | Clean | Heat by year | First case | Plazas | Named | Events/yr |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | yes | - | - | 0 | 44 | $365,732 | $44,503 | $0 | 17 21 28 31 43 46 56 57 61 64 58 | 1 | 3 | 229 | 0.0 |
| 2 | no | 10 | - | 24 | 21 | $1,189,942 | $-199,071 | $0 | 13 20 24 38 49 56 65 64 52 41 35 | 2 | 3 | 131 | 0.0 |
| 3 | no | 9 | - | 0 | 36 | $374,427 | $1,702,419 | $0 | 13 25 30 42 55 63 73 80 49 | 2 | 3 | 225 | 0.0 |
| 4 | no | 7 | - | 3 | 28 | $1,276,694 | $-38,896 | $0 | 14 21 22 21 31 51 65 49 51 45 47 | 3 | 4 | 152 | 0.0 |
| 5 | no | 9 | - | 0 | 39 | $412,579 | $1,284,118 | $0 | 14 19 22 30 45 66 74 54 48 43 40 | 2 | 3 | 230 | 0.0 |
| 6 | yes | - | - | 4 | 39 | $1,827,859 | $-64,915 | $0 | 15 23 32 53 49 53 57 49 28 36 38 | 2 | 3 | 212 | 0.0 |
| 7 | yes | - | - | 13 | 11 | $437,113 | $1,854 | $0 | 15 21 30 35 38 47 54 45 46 49 52 | 2 | 2 | 105 | 0.0 |
| 8 | no | 10 | - | 60 | 2 | $60,024 | $7,283 | $0 | 15 22 28 31 35 37 42 48 70 | 2 | 1 | 0 | 0.0 |
| 9 | no | 9 | - | 48 | 2 | $3,904 | $17,394 | $0 | 14 26 34 42 29 29 32 39 | 2 | 1 | 0 | 0.0 |
| 10 | no | 7 | - | 0 | 38 | $241,993 | $1,200,082 | $0 | 13 18 33 44 62 60 33 32 | 2 | 3 | 128 | 0.0 |
| 11 | no | 9 | - | 0 | 27 | $384,847 | $299,723 | $0 | 16 27 31 33 43 49 58 56 52 38 | 2 | 3 | 176 | 0.0 |
| 12 | no | 10 | - | 0 | 47 | $349,457 | $602,955 | $0 | 13 19 29 34 41 53 64 67 46 47 42 | 2 | 3 | 193 | 0.0 |
| 13 | no | 6 | - | 0 | 16 | $1,405,449 | $966,284 | $0 | 14 25 33 49 47 36 49 52 37 36 37 | 2 | 3 | 131 | 0.0 |
| 14 | no | 10 | - | 0 | 49 | $250,576 | $1,976,602 | $0 | 15 20 31 40 47 57 57 69 71 50 47 | 2 | 3 | 200 | 0.0 |
| 15 | yes | - | - | 0 | 42 | $312,040 | $1,359,946 | $0 | 13 16 38 48 63 54 43 38 38 44 42 | 1 | 3 | 232 | 0.0 |
| 16 | no | 9 | - | 0 | 42 | $496,248 | $2,778,446 | $0 | 12 16 23 45 61 63 77 65 70 65 | 2 | 4 | 189 | 0.0 |
| 17 | yes | - | - | 45 | 1 | $3,483 | $241,275 | $0 | 15 24 32 42 22 20 20 19 20 20 20 | 2 | 1 | 0 | 0.0 |
| 18 | yes | - | - | 0 | 48 | $302,229 | $1,441,579 | $0 | 14 19 21 25 42 52 59 45 55 48 42 | 2 | 3 | 221 | 0.0 |
| 19 | yes | - | - | 0 | 35 | $162,946 | $293,986 | $0 | 15 22 22 23 21 23 38 61 73 59 61 | 2 | 3 | 105 | 0.0 |
| 20 | no | 8 | - | 0 | 38 | $247,851 | $1,775,934 | $0 | 13 21 24 32 34 41 51 64 65 67 54 | 2 | 3 | 176 | 0.0 |
| 21 | no | 10 | - | 110 | 1 | $2,126 | $-211,150 | $0 | 14 20 28 35 49 55 72 30 30 | 2 | 1 | 0 | 0.0 |
| 22 | no | 8 | - | 80 | 1 | $3,890 | $-238,514 | $0 | 16 26 32 46 48 21 19 | 2 | 1 | 0 | 0.0 |
| 23 | no | 9 | - | 39 | 2 | $14,520 | $66,224 | $0 | 16 19 22 31 40 56 68 70 | 2 | 2 | 0 | 0.0 |
| 24 | yes | - | - | 0 | 54 | $45,249 | $1,572,407 | $0 | 12 18 39 38 44 47 53 48 46 45 39 | 2 | 3 | 181 | 0.0 |
| 25 | yes | - | - | 30 | 31 | $221,149 | $1,713 | $0 | 14 19 24 26 31 40 53 47 42 34 37 | 2 | 2 | 159 | 0.0 |
| 26 | no | 9 | - | 81 | 3 | $98,003 | $4,565 | $0 | 16 25 30 34 38 37 45 64 | 2 | 1 | 0 | 0.0 |
| 27 | yes | - | - | 0 | 29 | $315,887 | $523,272 | $0 | 16 21 25 34 45 48 60 58 64 57 56 | 2 | 4 | 154 | 0.0 |
| 28 | no | 8 | - | 0 | 43 | $209,677 | $80,933 | $0 | 11 18 27 30 41 47 52 53 47 35 34 | 2 | 2 | 156 | 0.0 |
| 29 | yes | - | - | 26 | 1 | $0 | $321,914 | $0 | 17 23 35 34 56 46 68 28 33 28 27 | 1 | 1 | 0 | 0.0 |
| 30 | yes | - | - | 0 | 41 | $259,977 | $191,137 | $0 | 15 22 26 31 47 54 63 38 39 31 33 | 2 | 2 | 169 | 0.0 |
| 31 | no | 9 | - | 0 | 30 | $610,939 | $9,360 | $0 | 14 23 25 29 40 56 63 65 60 46 44 | 2 | 4 | 192 | 0.0 |
| 32 | no | 8 | - | 6 | 20 | $1,445,356 | $73,511 | $0 | 14 19 35 42 55 63 40 35 34 35 35 | 2 | 3 | 190 | 0.0 |
| 33 | no | 10 | - | 0 | 31 | $1,197,782 | $1,435,774 | $0 | 13 20 25 40 54 47 53 65 45 39 43 | 2 | 3 | 174 | 0.0 |
| 34 | yes | - | - | 1 | 18 | $383,938 | $67,092 | $0 | 17 26 28 29 36 36 50 56 50 38 36 | 2 | 2 | 184 | 0.0 |
| 35 | no | 6 | - | 52 | 4 | $67,646 | $-150,556 | $0 | 16 26 31 42 54 | 2 | 1 | 0 | 0.0 |
| 36 | yes | - | - | 0 | 46 | $396,981 | $630,248 | $0 | 15 19 24 34 51 56 59 46 30 34 33 | 2 | 3 | 207 | 0.0 |
| 37 | no | 8 | - | 0 | 45 | $109,395 | $1,352,309 | $0 | 14 19 26 42 48 57 49 50 58 54 42 | 2 | 3 | 145 | 0.0 |
| 38 | yes | - | - | 0 | 38 | $247,820 | $313,169 | $0 | 16 24 25 29 31 37 53 54 56 64 43 | 2 | 3 | 142 | 0.0 |
| 39 | yes | - | - | 0 | 51 | $252,295 | $119,548 | $0 | 15 19 22 26 34 47 54 65 63 50 45 | 2 | 3 | 129 | 0.0 |
| 40 | no | 10 | - | 0 | 39 | $479,588 | $2,332,146 | $0 | 14 20 41 45 53 60 56 57 47 49 | 2 | 3 | 208 | 0.0 |

## warlord/events-on

| Seed | Survived | Captured | Deposed | Insolvent months | Members | Revenue | Dirty | Clean | Heat by year | First case | Plazas | Named | Events/yr |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | yes | - | - | 0 | 44 | $365,732 | $44,503 | $0 | 17 21 28 31 43 46 56 57 61 64 58 | 1 | 3 | 229 | 10.5 |
| 2 | no | 10 | - | 24 | 21 | $1,189,942 | $-199,071 | $0 | 13 20 24 38 49 56 65 64 52 41 35 | 2 | 3 | 131 | 9.9 |
| 3 | no | 9 | - | 0 | 36 | $374,427 | $1,702,419 | $0 | 13 25 30 42 55 63 73 80 49 | 2 | 3 | 225 | 11.0 |
| 4 | no | 7 | - | 3 | 28 | $1,276,694 | $-38,896 | $0 | 14 21 22 21 31 51 65 49 51 45 47 | 3 | 4 | 152 | 9.3 |
| 5 | no | 9 | - | 0 | 39 | $412,579 | $1,284,118 | $0 | 14 19 22 30 45 66 74 54 48 43 40 | 2 | 3 | 230 | 10.5 |
| 6 | yes | - | - | 4 | 39 | $1,827,859 | $-64,915 | $0 | 15 23 32 53 49 53 57 49 28 36 38 | 2 | 3 | 212 | 11.5 |
| 7 | yes | - | - | 13 | 11 | $437,113 | $1,854 | $0 | 15 21 30 35 38 47 54 45 46 49 52 | 2 | 2 | 105 | 9.2 |
| 8 | no | 10 | - | 60 | 2 | $60,024 | $7,283 | $0 | 15 22 28 31 35 37 42 48 70 | 2 | 1 | 0 | 9.2 |
| 9 | no | 9 | - | 48 | 2 | $3,904 | $17,394 | $0 | 14 26 34 42 29 29 32 39 | 2 | 1 | 0 | 7.4 |
| 10 | no | 7 | - | 0 | 38 | $241,993 | $1,200,082 | $0 | 13 18 33 44 62 60 33 32 | 2 | 3 | 128 | 10.5 |
| 11 | no | 9 | - | 0 | 27 | $384,847 | $299,723 | $0 | 16 27 31 33 43 49 58 56 52 38 | 2 | 3 | 176 | 10.5 |
| 12 | no | 10 | - | 0 | 47 | $349,457 | $602,955 | $0 | 13 19 29 34 41 53 64 67 46 47 42 | 2 | 3 | 193 | 9.9 |
| 13 | no | 6 | - | 0 | 16 | $1,405,449 | $966,284 | $0 | 14 25 33 49 47 36 49 52 37 36 37 | 2 | 3 | 131 | 10.9 |
| 14 | no | 10 | - | 0 | 49 | $250,576 | $1,976,602 | $0 | 15 20 31 40 47 57 57 69 71 50 47 | 2 | 3 | 200 | 9.9 |
| 15 | yes | - | - | 0 | 42 | $312,040 | $1,359,946 | $0 | 13 16 38 48 63 54 43 38 38 44 42 | 1 | 3 | 232 | 11.4 |
| 16 | no | 9 | - | 0 | 42 | $496,248 | $2,778,442 | $0 | 12 16 23 45 61 63 77 65 70 65 | 2 | 4 | 189 | 9.5 |
| 17 | yes | - | - | 45 | 1 | $3,483 | $241,275 | $0 | 15 24 32 42 22 20 20 19 20 20 20 | 2 | 1 | 0 | 7.6 |
| 18 | yes | - | - | 0 | 48 | $302,229 | $1,441,579 | $0 | 14 19 21 25 42 52 59 45 55 48 42 | 2 | 3 | 221 | 10.2 |
| 19 | yes | - | - | 0 | 35 | $162,946 | $293,986 | $0 | 15 22 22 23 21 23 38 61 73 59 61 | 2 | 3 | 105 | 10.7 |
| 20 | no | 8 | - | 0 | 38 | $247,851 | $1,775,934 | $0 | 13 21 24 32 34 41 51 64 65 67 54 | 2 | 3 | 176 | 11.4 |
| 21 | no | 10 | - | 110 | 1 | $2,126 | $-211,150 | $0 | 14 20 28 35 49 55 72 30 30 | 2 | 1 | 0 | 9.1 |
| 22 | no | 8 | - | 80 | 1 | $3,890 | $-238,514 | $0 | 16 26 32 46 48 21 19 | 2 | 1 | 0 | 9.7 |
| 23 | no | 9 | - | 39 | 2 | $14,520 | $66,224 | $0 | 16 19 22 31 40 56 68 70 | 2 | 2 | 0 | 8.3 |
| 24 | yes | - | - | 0 | 54 | $45,249 | $1,572,407 | $0 | 12 18 39 38 44 47 53 48 46 45 39 | 2 | 3 | 181 | 11.3 |
| 25 | yes | - | - | 30 | 31 | $221,149 | $1,713 | $0 | 14 19 24 26 31 40 53 47 42 34 37 | 2 | 2 | 159 | 10.9 |
| 26 | no | 9 | - | 81 | 3 | $98,003 | $4,565 | $0 | 16 25 30 34 38 37 45 64 | 2 | 1 | 0 | 10.9 |
| 27 | yes | - | - | 0 | 29 | $315,887 | $523,272 | $0 | 16 21 25 34 45 48 60 58 64 57 56 | 2 | 4 | 154 | 10.1 |
| 28 | no | 8 | - | 0 | 43 | $209,677 | $80,933 | $0 | 11 18 27 30 41 47 52 53 47 35 34 | 2 | 2 | 156 | 9.8 |
| 29 | yes | - | - | 26 | 1 | $0 | $321,914 | $0 | 17 23 35 34 56 46 68 28 33 28 27 | 1 | 1 | 0 | 6.8 |
| 30 | yes | - | - | 0 | 41 | $259,977 | $191,137 | $0 | 15 22 26 31 47 54 63 38 39 31 33 | 2 | 2 | 169 | 10.8 |
| 31 | no | 9 | - | 0 | 30 | $610,939 | $9,360 | $0 | 14 23 25 29 40 56 63 65 60 46 44 | 2 | 4 | 192 | 10.8 |
| 32 | no | 8 | - | 6 | 20 | $1,445,356 | $73,511 | $0 | 14 19 35 42 55 63 40 35 34 35 35 | 2 | 3 | 190 | 11.0 |
| 33 | no | 10 | - | 0 | 31 | $1,197,782 | $1,435,774 | $0 | 13 20 25 40 54 47 53 65 45 39 43 | 2 | 3 | 174 | 9.9 |
| 34 | yes | - | - | 1 | 18 | $383,938 | $67,092 | $0 | 17 26 28 29 36 36 50 56 50 38 36 | 2 | 2 | 184 | 10.0 |
| 35 | no | 6 | - | 52 | 4 | $67,646 | $-150,556 | $0 | 16 26 31 42 54 | 2 | 1 | 0 | 10.1 |
| 36 | yes | - | - | 0 | 46 | $396,981 | $630,248 | $0 | 15 19 24 34 51 56 59 46 30 34 33 | 2 | 3 | 207 | 10.4 |
| 37 | no | 8 | - | 0 | 45 | $109,395 | $1,352,309 | $0 | 14 19 26 42 48 57 49 50 58 54 42 | 2 | 3 | 145 | 10.4 |
| 38 | yes | - | - | 0 | 38 | $247,820 | $313,169 | $0 | 16 24 25 29 31 37 53 54 56 64 43 | 2 | 3 | 142 | 10.3 |
| 39 | yes | - | - | 0 | 51 | $252,295 | $119,548 | $0 | 15 19 22 26 34 47 54 65 63 50 45 | 2 | 3 | 129 | 11.7 |
| 40 | no | 10 | - | 0 | 39 | $479,588 | $2,332,146 | $0 | 14 20 41 45 53 60 56 57 47 49 | 2 | 3 | 208 | 10.5 |

## importer

| Seed | Survived | Captured | Deposed | Insolvent months | Members | Revenue | Dirty | Clean | Heat by year | First case | Plazas | Named | Events/yr |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | no | 10 | - | 0 | 26 | $1,849,018 | $280,677 | $0 | 5 8 17 27 33 37 40 43 47 36 36 | 2 | 3 | 448 | 0.0 |
| 2 | no | 10 | - | 0 | 43 | $1,052,191 | $283,343 | $0 | 5 15 24 33 36 37 31 34 33 30 36 | 2 | 3 | 310 | 0.0 |
| 3 | yes | - | - | 0 | 37 | $2,270,937 | $1,270,101 | $0 | 6 12 26 31 33 41 34 35 41 40 41 | 2 | 3 | 489 | 0.0 |
| 4 | no | 7 | - | 0 | 30 | $1,443,902 | $290,092 | $0 | 3 5 8 14 15 31 38 42 41 39 49 | 3 | 3 | 334 | 0.0 |
| 5 | no | 9 | - | 0 | 35 | $2,088,508 | $290,098 | $0 | 5 13 19 31 41 36 38 40 41 39 39 | 2 | 3 | 417 | 0.0 |
| 6 | yes | - | - | 0 | 40 | $2,195,614 | $165,985 | $0 | 6 18 32 41 44 34 35 36 38 38 40 | 2 | 3 | 424 | 0.0 |
| 7 | yes | - | - | 4 | 29 | $1,268,549 | $-181,961 | $0 | 4 12 15 21 31 38 39 40 33 36 38 | 3 | 2 | 312 | 0.0 |
| 8 | yes | - | - | 72 | 4 | $57,271 | $70,520 | $0 | 4 5 5 5 7 6 5 6 6 6 6 | - | 1 | 0 | 0.0 |
| 9 | yes | - | - | 56 | 3 | $14,093 | $101,858 | $0 | 4 4 4 5 5 5 5 5 5 5 5 | - | 1 | 0 | 0.0 |
| 10 | yes | - | - | 0 | 51 | $1,906,683 | $619,259 | $0 | 6 12 24 27 35 39 37 33 33 36 37 | 2 | 3 | 454 | 0.0 |
| 11 | yes | - | - | 0 | 37 | $2,050,581 | $261,684 | $0 | 5 9 12 22 26 37 34 35 38 37 37 | 3 | 3 | 440 | 0.0 |
| 12 | yes | - | - | 0 | 47 | $2,003,030 | $214,427 | $0 | 6 15 27 34 46 40 41 44 43 38 39 | 2 | 3 | 403 | 0.0 |
| 13 | yes | - | - | 0 | 48 | $2,123,023 | $960,096 | $0 | 6 12 21 29 33 32 40 39 36 39 40 | 2 | 3 | 359 | 0.0 |
| 14 | yes | - | - | 0 | 49 | $2,618,092 | $1,025,211 | $0 | 7 21 36 42 38 37 34 44 44 43 41 | 2 | 3 | 514 | 0.0 |
| 15 | yes | - | - | 0 | 42 | $2,720,781 | $1,907,523 | $0 | 7 19 27 29 29 35 33 43 41 42 44 | 2 | 3 | 505 | 0.0 |
| 16 | yes | - | - | 0 | 73 | $1,975,895 | $403,310 | $0 | 5 10 22 32 39 45 43 41 38 39 41 | 2 | 3 | 441 | 0.0 |
| 17 | yes | - | - | 31 | 2 | $13,752 | $35,950 | $0 | 3 6 6 6 5 5 5 6 7 8 10 | - | 1 | 0 | 0.0 |
| 18 | yes | - | - | 0 | 37 | $1,286,341 | $695,329 | $0 | 6 15 22 35 38 43 35 35 35 36 40 | 2 | 3 | 407 | 0.0 |
| 19 | no | 11 | - | 0 | 30 | $1,594,502 | $175,563 | $0 | 4 7 11 18 30 37 40 33 34 34 39 | 3 | 3 | 284 | 0.0 |
| 20 | yes | - | - | 0 | 47 | $1,188,486 | $1,037,634 | $0 | 6 14 24 29 35 29 42 40 42 40 40 | 2 | 3 | 455 | 0.0 |
| 21 | yes | - | - | 121 | 2 | $4,915 | $-328,639 | $0 | 3 4 5 5 5 5 4 7 9 11 12 | - | 1 | 0 | 0.0 |
| 22 | yes | - | - | 116 | 1 | $2,958 | $-463,814 | $0 | 3 5 5 5 5 5 5 7 8 7 7 | - | 1 | 0 | 0.0 |
| 23 | yes | - | - | 38 | 3 | $30,093 | $14,120 | $0 | 6 6 8 7 5 5 5 6 8 10 11 | - | 2 | 0 | 0.0 |
| 24 | no | 10 | - | 0 | 59 | $2,035,343 | $1,114,984 | $0 | 6 18 31 35 42 40 39 44 42 39 40 | 2 | 3 | 460 | 0.0 |
| 25 | no | 8 | - | 0 | 37 | $1,802,165 | $314,948 | $0 | 6 14 18 26 33 36 41 35 32 34 35 | 2 | 2 | 302 | 0.0 |
| 26 | yes | - | - | 106 | 4 | $198,239 | $-51,393 | $0 | 5 7 7 7 7 6 5 7 9 11 12 | - | 1 | 0 | 0.0 |
| 27 | yes | - | - | 1 | 35 | $538,600 | $144,091 | $0 | 5 8 15 27 34 36 45 43 50 43 44 | 3 | 4 | 379 | 0.0 |
| 28 | yes | - | - | 0 | 44 | $2,072,358 | $167,271 | $0 | 5 15 21 29 32 35 37 38 34 39 37 | 2 | 3 | 416 | 0.0 |
| 29 | yes | - | - | 5 | 1 | $6,633 | $210,972 | $0 | 6 7 9 8 6 5 5 7 10 11 10 | - | 1 | 0 | 0.0 |
| 30 | yes | - | - | 0 | 52 | $497,075 | $279,025 | $0 | 4 12 22 28 30 40 44 41 45 46 46 | 3 | 3 | 343 | 0.0 |
| 31 | yes | - | - | 0 | 42 | $533,492 | $359,316 | $0 | 5 13 25 33 40 38 43 46 38 39 39 | 3 | 5 | 444 | 0.0 |
| 32 | yes | - | - | 0 | 64 | $1,958,498 | $259,721 | $0 | 5 12 21 35 40 37 37 42 47 49 51 | 2 | 3 | 441 | 0.0 |
| 33 | yes | - | - | 0 | 35 | $2,289,143 | $1,066,051 | $0 | 6 11 19 30 36 42 47 48 42 41 40 | 2 | 3 | 394 | 0.0 |
| 34 | yes | - | - | 0 | 31 | $1,083,631 | $204,244 | $0 | 6 10 12 17 26 25 28 35 35 30 36 | 2 | 3 | 329 | 0.0 |
| 35 | yes | - | - | 115 | 2 | $71,835 | $-482,274 | $0 | 5 6 6 5 5 6 6 7 8 10 9 | - | 1 | 0 | 0.0 |
| 36 | yes | - | - | 0 | 37 | $2,165,829 | $268,763 | $0 | 5 11 14 24 28 35 37 35 37 39 38 | 2 | 3 | 473 | 0.0 |
| 37 | yes | - | - | 0 | 43 | $1,788,242 | $1,029,309 | $0 | 6 11 24 33 43 44 48 48 50 45 41 | 2 | 3 | 382 | 0.0 |
| 38 | yes | - | - | 0 | 41 | $491,639 | $541,462 | $0 | 6 8 17 28 28 33 37 46 47 38 35 | 2 | 4 | 309 | 0.0 |
| 39 | yes | - | - | 19 | 34 | $2,449,012 | $-291,644 | $0 | 5 8 16 27 32 34 43 44 36 38 38 | 3 | 3 | 353 | 0.0 |
| 40 | yes | - | - | 0 | 44 | $2,028,779 | $2,336,784 | $0 | 6 13 26 35 34 36 35 39 40 42 44 | 2 | 3 | 453 | 0.0 |

## importer/events-on

| Seed | Survived | Captured | Deposed | Insolvent months | Members | Revenue | Dirty | Clean | Heat by year | First case | Plazas | Named | Events/yr |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | no | 10 | - | 0 | 26 | $1,849,018 | $280,677 | $0 | 5 8 17 27 33 37 40 43 47 36 36 | 2 | 3 | 448 | 11.3 |
| 2 | no | 10 | - | 0 | 43 | $1,052,191 | $283,343 | $0 | 5 15 24 33 36 37 31 34 33 30 36 | 2 | 3 | 310 | 10.5 |
| 3 | yes | - | - | 0 | 37 | $2,270,937 | $1,270,101 | $0 | 6 12 26 31 33 41 34 35 41 40 41 | 2 | 3 | 489 | 10.1 |
| 4 | no | 7 | - | 0 | 30 | $1,443,902 | $290,092 | $0 | 3 5 8 14 15 31 38 42 41 39 49 | 3 | 3 | 334 | 10.0 |
| 5 | no | 9 | - | 0 | 35 | $2,088,508 | $290,098 | $0 | 5 13 19 31 41 36 38 40 41 39 39 | 2 | 3 | 417 | 11.1 |
| 6 | yes | - | - | 0 | 40 | $2,195,614 | $165,985 | $0 | 6 18 32 41 44 34 35 36 38 38 40 | 2 | 3 | 424 | 10.5 |
| 7 | yes | - | - | 4 | 29 | $1,268,549 | $-181,961 | $0 | 4 12 15 21 31 38 39 40 33 36 38 | 3 | 2 | 312 | 9.2 |
| 8 | yes | - | - | 72 | 4 | $57,271 | $70,520 | $0 | 4 5 5 5 7 6 5 6 6 6 6 | - | 1 | 0 | 8.4 |
| 9 | yes | - | - | 56 | 3 | $14,093 | $101,858 | $0 | 4 4 4 5 5 5 5 5 5 5 5 | - | 1 | 0 | 6.7 |
| 10 | yes | - | - | 0 | 51 | $1,906,683 | $619,252 | $0 | 6 12 24 27 35 39 37 33 33 36 37 | 2 | 3 | 454 | 10.9 |
| 11 | yes | - | - | 0 | 37 | $2,050,581 | $261,684 | $0 | 5 9 12 22 26 37 34 35 38 37 37 | 3 | 3 | 440 | 9.9 |
| 12 | yes | - | - | 0 | 47 | $2,003,030 | $214,427 | $0 | 6 15 27 34 46 40 41 44 43 38 39 | 2 | 3 | 403 | 10.5 |
| 13 | yes | - | - | 0 | 48 | $2,123,023 | $960,096 | $0 | 6 12 21 29 33 32 40 39 36 39 40 | 2 | 3 | 359 | 11.5 |
| 14 | yes | - | - | 0 | 49 | $2,618,092 | $1,025,211 | $0 | 7 21 36 42 38 37 34 44 44 43 41 | 2 | 3 | 514 | 10.5 |
| 15 | yes | - | - | 0 | 42 | $2,720,781 | $1,907,523 | $0 | 7 19 27 29 29 35 33 43 41 42 44 | 2 | 3 | 505 | 11.5 |
| 16 | yes | - | - | 0 | 73 | $1,975,895 | $403,310 | $0 | 5 10 22 32 39 45 43 41 38 39 41 | 2 | 3 | 441 | 9.8 |
| 17 | yes | - | - | 31 | 2 | $13,752 | $35,950 | $0 | 3 6 6 6 5 5 5 6 7 8 10 | - | 1 | 0 | 7.0 |
| 18 | yes | - | - | 0 | 37 | $1,286,341 | $695,329 | $0 | 6 15 22 35 38 43 35 35 35 36 40 | 2 | 3 | 407 | 10.1 |
| 19 | no | 11 | - | 0 | 30 | $1,594,502 | $175,563 | $0 | 4 7 11 18 30 37 40 33 34 34 39 | 3 | 3 | 284 | 10.4 |
| 20 | yes | - | - | 0 | 46 | $1,186,786 | $1,039,486 | $0 | 6 14 24 29 35 29 42 40 42 40 40 | 2 | 3 | 455 | 10.8 |
| 21 | yes | - | - | 121 | 2 | $4,915 | $-328,639 | $0 | 3 4 5 5 5 5 4 7 9 11 12 | - | 1 | 0 | 7.8 |
| 22 | yes | - | - | 116 | 1 | $2,955 | $-399,358 | $0 | 3 5 5 5 5 4 4 6 7 8 8 | - | 1 | 0 | 6.5 |
| 23 | yes | - | - | 38 | 3 | $30,093 | $14,120 | $0 | 6 6 8 7 5 5 5 6 8 10 11 | - | 2 | 0 | 7.7 |
| 24 | no | 10 | - | 0 | 59 | $2,035,343 | $1,114,984 | $0 | 6 18 31 35 42 40 39 44 42 39 40 | 2 | 3 | 460 | 11.5 |
| 25 | no | 8 | - | 0 | 37 | $765,817 | $757,486 | $0 | 6 14 18 26 33 36 41 48 | 2 | 2 | 192 | 10.3 |
| 26 | yes | - | - | 106 | 4 | $198,239 | $-51,393 | $0 | 5 7 7 7 7 6 5 7 9 11 12 | - | 1 | 0 | 8.7 |
| 27 | yes | - | - | 1 | 35 | $538,600 | $144,091 | $0 | 5 8 15 27 34 36 45 43 50 43 44 | 3 | 4 | 379 | 9.9 |
| 28 | yes | - | - | 0 | 44 | $2,072,358 | $167,271 | $0 | 5 15 21 29 32 35 37 38 34 39 37 | 2 | 3 | 416 | 9.7 |
| 29 | yes | - | - | 5 | 1 | $6,633 | $210,972 | $0 | 6 7 9 8 6 5 5 7 10 11 10 | - | 1 | 0 | 4.6 |
| 30 | yes | - | - | 0 | 52 | $497,075 | $279,025 | $0 | 4 12 22 28 30 40 44 41 45 46 46 | 3 | 3 | 343 | 11.0 |
| 31 | yes | - | - | 0 | 33 | $748,131 | $52,939 | $0 | 5 13 25 33 40 38 41 51 48 37 38 | 3 | 5 | 423 | 11.0 |
| 32 | yes | - | - | 0 | 64 | $1,958,498 | $259,721 | $0 | 5 12 21 35 40 37 37 42 47 49 51 | 2 | 3 | 441 | 10.7 |
| 33 | yes | - | - | 0 | 33 | $1,524,737 | $1,166,973 | $0 | 6 11 19 30 36 41 46 48 42 42 42 | 2 | 3 | 385 | 10.4 |
| 34 | yes | - | - | 0 | 31 | $1,083,631 | $204,244 | $0 | 6 10 12 17 26 25 28 35 35 30 36 | 2 | 3 | 329 | 9.6 |
| 35 | yes | - | - | 115 | 2 | $71,835 | $-482,274 | $0 | 5 6 6 5 5 6 6 7 8 10 9 | - | 1 | 0 | 8.5 |
| 36 | yes | - | - | 0 | 37 | $2,165,829 | $268,763 | $0 | 5 11 14 24 28 35 37 35 37 39 38 | 2 | 3 | 473 | 10.9 |
| 37 | yes | - | - | 0 | 43 | $1,788,242 | $1,029,309 | $0 | 6 11 24 33 43 44 48 48 50 45 41 | 2 | 3 | 382 | 10.5 |
| 38 | yes | - | - | 0 | 41 | $491,639 | $541,462 | $0 | 6 8 17 28 28 33 37 46 47 38 35 | 2 | 4 | 309 | 10.4 |
| 39 | yes | - | - | 19 | 34 | $2,449,012 | $-291,644 | $0 | 5 8 16 27 32 34 43 44 36 38 38 | 3 | 3 | 353 | 11.8 |
| 40 | yes | - | - | 0 | 44 | $2,028,779 | $2,336,784 | $0 | 6 13 26 35 34 36 35 39 40 42 44 | 2 | 3 | 453 | 10.8 |

timing: 1150 games in 1055 s on 4 jobs

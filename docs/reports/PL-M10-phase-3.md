# PL-M10 phase 3: the council, rivals and wars (close)

Phase 3's close (brief sub-tasks 9-10). The reading is the runner's (`uv run python -m plaza.balance.calibrate --seeds 1-40 --years 11 --jobs 4`, 1,150 games), every run and every row, on the keys committed with this report. Probes used the same runner's read functions on chosen runs.

## Why the rows missed

- **T-M10-5 (W-1): the warlord's war ended in its first month.** The agency stands a war down when a case on either side is at `stand_down_stage` or later, or when both sides are targeted while the war is all-out. The warlord fights all-out and is always targeted. Phase 1 set `size_ref_members` to 50, so every rival (45-150 members) read full size, 15 of the 25 points of the open line, and the agency targeted nearly every rival. The warlord's route and member cases also reached action within a month. The rival's targeting is hidden from the player, so a script cannot avoid it (TST rule 2 does not apply).
- **T-M7b-1: rivals seldom contested the passive player.** When a rival did open a war on the passive player, it took the plaza every time (15 wars, 15 plazas). Too few rivals could afford to contest (four months of costs in cash), and those that could preferred other rivals' plazas.
- **T-M5b-2 after the war keys.** With no war pull on the agency's table, the frozen aggressive player, now contested more often, drew fewer member cases: 26 fell to 23.

## Keys

| Key | Before | After | Why |
| --- | --- | --- | --- |
| `agency.targets.rival_size_ref_members` (new) | 50 (`size_ref_members`) | 200 | a rival's size term reads its pools at their own scale; the player's stays at 50 |
| `conflict.agency.stand_down_stage` | action | trial | the warlord's route and member cases reached action within a month of its war |
| `conflict.agency.war_utility_bp` | 250 | 0 | with phase 1's weights a war needs no extra pull to draw cases |
| `conflict.agency.all_out_utility_bp` | 750 | 0 | as above |
| `conflict.endurance.streak` | 2 | 3 | wars ended by exhaustion in their second month |
| `conflict.ai.contest_cash_months` | 4 | 2 | too few rivals could afford to contest |
| `rivals.yaml` `toward_player_bp`, each personality | 10,000 / 8,000 / 11,000 / 7,000 / 10,000 / 16,000 | x1.5: 15,000 / 12,000 / 16,500 / 10,500 / 15,000 / 24,000 | rivals preferred other rivals' plazas to the passive player's |
| `agency.cases.base_bp.person` | 1,500 (phase 1) | 2,200 | holds T-M5b-2 with the war keys |

**Probes (seeds 1-40; T-M7b-1 / T-M7b-2 / T-M10-5):**

| Probe | Reading |
| --- | --- |
| phase 2's keys | 15 / 24 / 8 |
| stand-down at indictment | 15 / 24 / 9 |
| stand-down at trial | - / 25 / 12 |
| war heat cut (all-out 300, open conflict 150) | 14 / 25 / 8 |
| rivals' heat decay 1,500 | 14 / 27 / 10 |
| `size_ref_members` 100 / 150 (both sides) | - / 27 / 15; - / 30 / 14 |
| rival size 200, trial, no all-out pull | 15 / 29 / 22 |
| the same, exhaustion streak 3 | 15 / 29 / 27 |
| and `toward_player_bp` x1.5 / x2 | 20 / 29 / 27; 20 / 29 / 27 |
| and contest from 2 months of cash | 25 / 30 / 23 |
| and contest from 3 months of cash | 22 / 29 / 25 |
| 2 months, no war pull (the keys above) | 24 / 30 / 24 |

For T-M5b-2: `cases_per_100_budget` 7 gave 25 but T-M10-5 22 and T-M10-2 35; `war_utility_bp` 250 gave 24 but T-M10-5 23 and T-M10-2 35; `base_bp.site` 7,500 left it at 23. `base_bp.person` 2,200 gave T-M5b-2 24, T-M10-5 24, T-M10-2 37, T-S18-4 13 against 2.

## Also in phase 3

- **The war report line** (brief sub-task 9's named fix) was made in phase 2: `rivals_ai.contest` keeps `open_war`'s `war_opened` item when a rival opens a war on the organisation.

## Readings asked for

**Holders' confidence (PL-M5c finding).** No reference strategy appoints a plaza holder, so in every strategy game the council is empty. The reading therefore uses PL-M5c's playtest rule (`tests.practice.appoint_holders`: a holder in every held plaza but home, from February 2012) on top of each strategy:

| Strategy | Rivals | Holders | Confidence at appointment (median) | After 12 months (median) | Under 30 after 12 months | Deposed by December 2016 |
| --- | --- | --- | --- | --- | --- | --- |
| cautious | on / off | 0 / 0 | - | - | - | 0 / 0 of 40 |
| aggressive | on | 180 | 56.1 | 36.4 | 10 of 120 | 19 of 40 |
| aggressive | off | 273 | 56.0 | 34.4 | 65 of 227 | 21 of 40 |

The cautious strategy holds only its home plaza, which takes no holder. A new holder's confidence still falls by about 20 points in a year with no action, more slowly than PL-M5c's "under 30 within a year".

**Council confidence with rivals on against off (PL-M7 decision 18)**, the aggressive strategy with holders from February 2012, median of the council's mean each December:

| Rivals | 2012 | 2013 | 2014 | 2015 | 2016 |
| --- | --- | --- | --- | --- | --- |
| on | 41.2 (35 games) | 35.3 (34) | 30.0 (29) | 39.0 (24) | 37.8 (22) |
| off | 42.5 (40) | 32.1 (40) | 33.4 (40) | 33.0 (40) | 31.2 (39) |

With rivals on, fewer games keep a council (plazas lost to rivals take their holders), and those that do hold slightly higher confidence.

## Reading

| Row | Band | Reading | Verdict |
| --- | --- | --- | --- |
| T-M3c-1 / T-M3c-2 / T-M3c-3 | 1-2 / 3-5 / 0 | 1.28 / 3.97 / 0.00 | met |
| T-M5a-1 / T-M5a-2 | 34 / 36 | 36 / 38 | met |
| T-M5b-1 / T-M5b-2 / T-M5b-3 | 24 / 24 / 40 | 40 / 24 / 40 | met |
| T-M7b-1 | 24/40 | 24/40 | met |
| T-M7b-2 | 24/40 | 29/40 (war months median 3) | met |
| T-M7c-1 | 38/40 | 40/40 | met |
| T-M7c-3 | 70% of scored | 26 of 40 | miss (2 seeds short; decision 12) |
| T-M7d-1 | 34/40 | 39/40 | met |
| T-M8-1 | 0 breaches | 29 over 360 games | miss (phase 4) |
| T-M9c-1 | at most 2 growth seeds | at most 1 | met |
| T-S18-1 / T-S18-2 / T-S18-3 | 32 / 32 / 34 | 38 / 35 / 40 | met |
| T-S18-4 | 12-28, 8 over cautious | 13 against 2 | met |
| T-M10-1 / T-M10-2 / T-M10-3 | 28 / 36 / 24 | 40 / 37 / 35 | met |
| T-M10-4 | 36 each | 37-40 | met |
| T-M10-5 | 24/40 | 24/40 | met |
| T-M10-6 | at most 4 deposed | 0 (no council; below) | met |
| T-M10-7 / T-M10-8 / T-M10-9 / T-M10-10 | as written | in band | met |

T-M8-1 rose from 4 breaches to 29: livelier rivals and wars start more storylines, and phase 4 owns the cap.

## For Reece

1. **T-M10-6 reads an empty council.** No reference strategy appoints a holder, and the cautious strategy holds no plaza that may take one, so "the council keeps a competent leader" is met without a council. *Default:* leave the strategies as they are and carry the row as met, with this note, to PL-M10b (playtest), which reads the council with holders. *Alternative:* the cautious and aggressive strategies appoint holders (a script change, TST rule 2), and T-M10-6 is re-read; with PL-M5c's rule the aggressive strategy is deposed on 19 of 40 seeds by 2016.

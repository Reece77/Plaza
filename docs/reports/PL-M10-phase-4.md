# PL-M10 phase 4: events (close)

Phase 4's close (brief sub-tasks 11-12). The reading is the runner's (`uv run python -m plaza.balance.calibrate --seeds 1-40 --years 11 --jobs 4`, 1,150 games in 1,096 s), every run and every row, on the rule and key committed with this report.

## Why T-M8-1 missed

At phase 3's close, T-M8-1 read 29 breach months over 360 games. Every breach was the same shape: an `investigation` and a `rival_rise` storyline were running when the leader was captured. The capture is a crisis, and sim-core's director starts a crisis's storyline (`succession`) without checking `events.max_storylines`. That cap applies only to storylines a drawn template starts. There were no slot breaches and no critical-gap breaches.

| Run | Seeds | Breach months | Storylines (month started) |
| --- | --- | --- | --- |
| agency_aggressive, warlord_7b | 12 | 3 each | investigation 39, rival_rise 30, succession 39 |
| agency_aggressive, warlord_7b | 37 | 4 each | investigation 49, rival_rise 42, succession 51 |
| aggressive, warlord | 35 | 7 each | investigation 79, rival_rise 78, succession 80 |
| launderer | 25 | 1 | investigation 65, rival_rise 67, succession 75 |

**Keys tried (seeds 1-40, every events-on run).**

| Setting | Breach months |
| --- | --- |
| phase 3's keys | 29 |
| `events.rival_peak_months` 12 → 8 (breaching seeds only) | 15 |
| `events.rival_peak_months` 12 → 6 | 10 (seed 35 only) |
| `events.trigger.rival_rise.strength` 0.3 → 0.15 | 29 |
| both | 10 |

On seed 35 the rival's rise, the investigation and the capture start in months 78, 79 and 80, so no key reaches 0.

## The rule (Reece's decision, 2026-12-13)

When a crisis's storyline leaves more than `events.max_storylines` running, the oldest running rival's rise ends that month as peaked. Its ending event (`rival_peaked`) is queued for next month as a standalone event (`plaza.sim.events_story.make_room`, called after the director). A rival's rise is the only storyline that can end without a change in the game's state. If none is running, nothing ends, and T-M8-1 would read the breach. `rival_peak_months` stays at 12. The ending's text no longer says "a year on", since the rule can end a rise earlier.

Tests:
- `test_a_crisis_past_the_cap_ends_the_oldest_rivals_rise` (unit);
- `tests/property/test_events.py`: whatever storylines run, `make_room` holds the cap unless nothing can end quietly; it ends only quiet storylines, oldest first, one queued ending each.

## The cash cap (PL-M8 follow-up)

The cash cap is a share of max(dirty cash, `cash_revenue_months` × the month's dirty income). The table gives the caps as a share of a month's revenue (minor / major / critical, median over seeds 1-40, phase 3's games):

| Strategy | Year 2, `cash_revenue_months` 3 | Year 6, 3 | Year 2, 12 | Year 6, 12 |
| --- | --- | --- | --- | --- |
| cautious | 10% / 29% / 78% | 19% / 56% / 150% | unchanged | unchanged |
| launderer | 9% / 28% / 74% | 20% / 60% / 159% | unchanged | unchanged |
| aggressive | 2% / 5% / 14% | 4% / 12% / 32% | 6% / 18% / 48% | 6% / 18% / 48% |
| warlord | 2% / 5% / 14% | 4% / 13% / 35% | 6% / 18% / 48% | 6% / 18% / 48% |
| importer | 2% / 7% / 20% | 7% / 22% / 58% | 6% / 18% / 48% | 7% / 22% / 58% |

For the cautious player, cash sets the base. For a growing organisation, income sets it, and its effects fell to a few percent of a month. `cash_revenue_months` 3 → 12 brings a growing organisation's major effect to about 18% of a month's revenue. The `caps.cash` shares are unchanged.

## Reading

| Row | Band | Reading | Verdict |
| --- | --- | --- | --- |
| T-M8-1 | 0 breaches | 0 over 360 games | met |
| T-M10-7 | 4-9 / 7-14, 36 of 40 each | cautious 37 (mean 7.7), launderer 39 (7.6), aggressive 38 (10.8), warlord 38 (10.8), importer 40 (10.5) | met |
| T-M10-8 | 38 of 40 each | 40 of 40 for each strategy; at most 4 critical in a game | met |
| T-M8-2 | reading | idle 5.5 a year, aggressive 10.8, launderer 7.6 | reading |
| T-M3c-1 / 2 / 3 | 1-2 / 3-5 / 0 | 1.28 / 3.97 / 0.00 | met |
| T-M5a-1 / T-M5a-2 | 34 / 36 | 36 / 38 | met |
| T-M5b-1 / 2 / 3 | 24 / 24 / 40 | 40 / 24 / 40 | met |
| T-M7b-1 / T-M7b-2 | 24 / 24 | 24 / 29 | met |
| T-M7c-1 | 38 | 40 | met |
| T-M7c-3 | 70% of scored | 26 of 40 | two seeds short: met within noise (decision 12) |
| T-M7d-1 | 34 | 39 | met |
| T-M9c-1 | at most 2 growth seeds | at most 1 | met |
| T-S18-1 / 2 / 3 | 32 / 32 / 34 | 38 / 35 / 40 | met |
| T-S18-4 | 12-28, at least 8 over cautious | 13 against 2 | met |
| T-M10-1 / 2 / 3 | 28 / 36 / 24 | 40 / 37 / 35 | met |
| T-M10-4 | 36 each | 37-40 | met |
| T-M10-5 | 24 | 24 | met |
| T-M10-6 | at most 4 deposed | none deposed (empty council; phase 3's note) | met |
| T-M10-9 / T-M10-10 | as written | 10.69x; 40 of 40, least margin $3,224 | met |

PL-M8b follow-up 3 (a war crisis up to 6 times in one aggressive game) is settled by T-M10-8 with the existing keys: no strategy's game has more than 4 critical events.

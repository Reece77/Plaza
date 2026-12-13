# PL-M10 phase 2: the economy (close)

Phase 2's close, after Reece's decisions of 2026-12-13 on the interim report (`PL-M10-phase-2-interim.md`, which keeps the causes, the strategy fixes and the probes tried and dropped). The reading is the runner's (`uv run python -m plaza.balance.calibrate --seeds 1-40 --years 11 --jobs 4`), every run and every row, on the keys and scripts committed with this report.

## Reece's decisions applied

| Decision | What changed |
| --- | --- |
| 8. T-M3c-4 retired | The runner records it as retired, with the reason. T-M3c-2 stays the target. Follow-up for PL-M10b: name each month's largest consignments by a count or percentile rule. |
| 9. T-M10-1's reading | `GameReading.clean` reads clean cash plus the leader's account, as its comment and the row say. |
| 10. Rivals' informing | Every source of the agency's intel stops at `agency.informants.intel_max_bp` (3,000). A new key, `agency.informants.intel_decay_bp`, takes a share of each target's intel each month, rounded up. `rivals.inform.intel_bp` is back at 1,500. |
| 11. T-M10-10 | A new row: on every seed 1-40 the starting position covers its first year's payroll from home-plaza tax and sales, with tolls received left out. A new key, `territory.start_tax_bp`, sets the start plaza's tax. |
| 12. T-M10-4, T-M10-2, T-M7c-3 | Carried to the close (below). |

## Keys

| Key | Before | After | Why |
| --- | --- | --- | --- |
| `rivals.inform.intel_bp` | 500 (interim) | 1,500 | the workaround reverted (decision 10) |
| `agency.informants.intel_decay_bp` | none (intel never fell) | 400 | 4% a month. At 500 T-S18-4 read 11 against 0, one short; at 300, 15 against 0, but T-M10-2 fell to 34; at 400, T-S18-4 14 against 0, T-M10-2 35, T-M5b-2 26 |
| `territory.start_tax_bp` | none (10,000 in effect) | 25,000 | before it, the starting position fell short on all 40 seeds, by up to $18,443 (seed 29); tolls received of $75,000-434,000 a year on 37 seeds hid it |

The interim report's other keys stand: the three process families' `cost_bp`, cannabis's `ref_price_cents` and `books.exposure_decay_bp`.

**T-M10-10's measure.** On the idle instrument (`FrozenIdle`, no action, events off), the first December's dirty-book lines: sales plus plaza tax, less supply, site running, logistics and plaza upkeep, less payroll. Tolls received are left out. `plaza.balance.targets.start_margin` reads it. Plaza 4's `trade_bp` was not used, because it also sets the plaza's garrison and rivals' valuation of it. The 2% toll rate is unchanged.

## Reading

| Row | Band | Reading | Verdict |
| --- | --- | --- | --- |
| T-M3c-1 / T-M3c-2 / T-M3c-3 | 1-2 / 3-5 / 0 a month | 1.28 / 3.97 / 0.00 | met |
| T-M3c-4 | - | retired (decision 8) | not read |
| T-M5a-1 / T-M5a-2 | 34 / 36 of 40 | 36 / 40 | met |
| T-M5b-1 / T-M5b-2 / T-M5b-3 | 24 / 24 / 40 | 40 / 26 / 40 | met |
| T-M7b-2 | 24/40 | 24/40 | met |
| T-M7c-1 | 38/40 | 40/40 | met |
| T-M7c-3 | 70% of scored | 25 of 40 | miss (3 seeds short) |
| T-M7d-1 | 34/40 | 39/40 | met |
| T-M9c-1 | at most 2 growth seeds a strategy | none | met |
| T-S18-1 | 32/40 | 40/40 | met |
| T-S18-2 | 32/40 paired | 36/40 (events off 36) | met |
| T-S18-3 | 34/40 | 40/40 | met |
| T-S18-4 | 12-28, at least 8 over cautious | 14 against 0 (events off 14 against 0) | met |
| T-M10-1 | 28/40 paired | 40/40 | met |
| T-M10-2 | 36/40 | 35/40 | miss (1 seed short) |
| T-M10-3 | 24/40 | 36/40 | met |
| T-M10-4 | 36/40 each | cautious 40, aggressive 36, launderer 40, warlord 36, importer 36 | met |
| T-M10-6 to T-M10-9 | as written | in band | met |
| T-M10-10 | 40/40 | 40/40, least margin $3,224 | met |
| T-M7b-1, T-M10-5 | phase 3 | 15/40, 8/40 | not yet tuned |
| T-M8-1 | phase 4 | 4 breaches over 360 games | not yet tuned |

## Carried to the close (decision 12)

T-M10-4 is met at this reading. T-M10-2 reads 35 of 40 against 36, within two seeds of its band. T-M7c-3 reads 25 of 40 scored against 70% (28), three seeds short. All three are judged again on the close's reading: within two seeds of the band is met within noise; otherwise the row is a known miss owned by PL-M10b.

## Also in phase 2

- **The war report line.** `rivals_ai.contest` keeps `open_war`'s `war_opened` item when a rival opens a war on the organisation, so the month's report says so (phase 3's named small fix, PL-M8b follow-up 1). A war between rivals stays World news only.
- **Running-loss seeds.** Running-loss failures fell to two to five seeds a strategy; seeds 21 and 22 remain under most strategies after their first year.

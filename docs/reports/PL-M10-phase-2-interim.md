# PL-M10 phase 2 (interim): the economy

An interim reading, not the phase's close. It records what phase 2 has changed so far, the reading those changes give, and three points that need Reece's decision before phase 2 can close. The reading is the probe runner's (seeds 1-40, 11 years; the m3c instrument 20 years), 1,150 games, on the keys and scripts committed with this report.

## Why the strategies were failing

- **Labs ran empty.** PL-M9c's strategies crewed each site with two couriers. A courier counts a quarter at a site, so a small lab (need 5) ran at 4-7% of capacity, and its fixed running cost made methamphetamine a loss on most seeds (T-M10-4: 9/40 for the aggressive strategy).
- **Sales stayed in the markets.** Sales are paid where the product sells (cash away, `D1050`) and come home only on cash runs. Once the labs were crewed, the aggressive strategy's sales rose about fourfold. With cash on one uncrewed route it left $1.8-2.6 million in the markets by year 4 and borrowed at home ($466,000 of interest over two years on seed 1).
- **The start economy lives on tolls received.** Each strategy starts in plaza 4. Rivals' flows through it pay the player $70,000-160,000 a year, more than its sales (about $100,000). Without tolls the start operation loses about $35,000 a year, mostly to logistics (about 63% of sales: tolls on the cargo and again on the cash run home). Seeds 21, 22 and 35 receive no tolls, and seeds 8, 9, 17, 23, 26 and 29 receive little. These are the running-loss seeds under every strategy.
- **Captures came from uncapped intel.** On organisation cases that took the leader into custody, the odds sat at the 9,500 cap. Intel carried them there: it reached 10,000 because an informing rival adds `rivals.inform.intel_bp` past `informants.intel_max_bp`, and intel never decays (below).

## Strategy fixes (TST rule 2; `plaza/balance/strategies.py`, `players.py`)

| Fix | Reason |
| --- | --- |
| Each site is crewed to its tier's need, and its crew works as producers. | A sensible player crews a lab to its need. |
| The oldest members directly under the leader, as many as the root site needs, stay there and work as producers. | The start field ran at about 13 of its 40 lots. |
| Cash runs on every open route. | PL-M7c's imports player already did this. |
| Spare members, couriers first, crew each open route to its method's need. | An uncrewed route carries half its capacity. |
| Plans are lowered while stock piles up (over a month of sales) or cash is stranded (cash away over two months of the routes' cash capacity). | A player makes no more than it can sell and bring home. |
| The aggressive strategy keeps three vouched searches open through different sponsors, makes at most four offers a month, and makes none while a lab is due and not yet open. | It recruits faster than the cautious one, in batches its sales can carry, and saves for the lab it plans, as PL-M7c's imports player holds. |
| The launderer buys a further front only while its dirty cash is more than its fronts launder in 12 months. | It buys laundering it can fill. |

## Keys

| Key | Before | After | Why |
| --- | --- | --- | --- |
| `process_families` `ephedrine_era.cost_bp` | 10,000 | 7,000 | a crewed lab clears its supply |
| `process_families` `p2p_era.cost_bp` | 8,000 | 5,600 | the same 30% cut |
| `process_families` `synthetic_opioid_era.cost_bp` | 10,000 | 8,000 | a fentanyl lab opened in 2013 clears its supply |
| `products` `cannabis.ref_price_cents` | 20,000 | 26,000 | the start field pays without tolls received |
| `books.exposure_decay_bp` | 300 | 1,000 | laundering at plausible against noisy revenue does not drift up |
| `rivals.inform.intel_bp` | 1,500 | 500 | with no decay, 15 points an inform carried organisation cases to the odds cap |

**Tried and dropped:**
- `logistics.cash_capacity_cents` doubled cleared the stranded cash. It also cooled route heat, which reads the share of capacity used, so T-M5a-1 on the frozen aggressive player fell from 36 to 27.
- `agency.custody.leader_arrest_bp` at 1,000 or 1,300 left T-S18-4 unchanged, because custody follows at indictment either way.
- `agency.cases.base_bp.organisation` at 1,000 gave T-S18-4 35 and took T-M5b-2 down to 24.
- `agency.cases.base_bp.front` at 1,500 or 800 gave T-M10-2 25 or 27.
- Hire caps: 2 gave T-S18-2 19, and 3 left five growth seeds.

## Reading

| Row | Band | Reading | Verdict |
| --- | --- | --- | --- |
| T-M3c-1 | 1-2 | 1.07 a month | met |
| T-M3c-2 | 3-5 | 3.73 a month | met |
| T-M3c-4 | each stage's threshold at or above the one before | not restored (below) | miss |
| T-M5a-1 / T-M5a-2 | 34 / 36 of 40 | 37 / 40 | met |
| T-M5b-1 / T-M5b-2 / T-M5b-3 | 24 / 24 / 40 | 40 / 27 / 40 | met |
| T-M7c-1 | 38/40 | 39/40 | met |
| T-M7c-3 | 70% of scored | 27 of 39 | miss by under one seed |
| T-M7d-1 | 34/40 | 39/40 | met |
| T-M9c-1 | at most 2 growth seeds a strategy | 1 (seed 23) | met |
| T-S18-1 | 32/40 | 39/40 | met |
| T-S18-2 | 32/40 paired | 33/40 (events off 33) | met |
| T-S18-3 | 34/40 | 40/40 | met |
| T-S18-4 | 12-28, at least 8 over cautious | 22 against 1 | met |
| T-M10-1 | 28/40 paired | 8/40 | miss (below) |
| T-M10-2 | 36/40 | 34/40 (36-38 in other runs) | miss |
| T-M10-3 | 24/40 | 36/40 | met |
| T-M10-4 | 36/40 each | cautious 40, aggressive 36, launderer 40, warlord 35, importer 34 | miss |
| T-M10-6 to T-M10-9 | as written | in band | met |
| T-M7b-1, T-M7b-2, T-M10-5, T-M8-1 | phases 3 and 4 | 15/40, 23/40, 11/40, 5 breaches | not yet tuned |

## For Reece

1. **T-M3c-4 cannot be restored with T-M3c-2 met.** Whenever stage 3's threshold is at or above stage 2's, stage 3 names far fewer than its band of 3-5 a month. On the frozen logistics player, stage 3's consignments are smaller than stage 2's (PL-M3b's scale). Both readings (seeds 1-40, 20 years, with this report's keys; stage 2 and stage 3 named a month):

   | Thresholds (cargo; cash), stages 2-4 | Stage 2 | Stage 3 |
   | --- | --- | --- |
   | current: $10,000 / $2,000 / $2,000; $20,000 / $5,000 / $5,000 | 1.07 | 3.73 |
   | $10,000 at each stage; $20,000 at each stage | 1.07 | 0.57 |
   | $5,000 at each stage; $10,000 at each stage | 1.56 | 0.93 |
   | $6,000 at each stage; $5,000 at each stage | 1.84 | 1.44 |

   The brief says to stop and report here. The thresholds are left as they were.
2. **T-M10-1's reading.** `GameReading.clean` is documented as "clean cash + leader" but reads clean cash only. The launderer pays its leader each December, so its reading drops at every year end. Making the reading match its documentation is a change to how the row is measured, so it is left for Reece.
3. **A defect in rivals' informing.** `rivals_ai._inform` adds `rivals.inform.intel_bp` up to 10,000, past `informants.intel_max_bp` ("a case's intel never passes 30 points of odds"), and intel on a target never decays. It is tuned around here (`intel_bp` 500). The rule fix is proposed for PL-M10c.
4. **The start economy.** The start operation pays only through tolls received from rivals' flows. With cannabis at $260 a lot the running-loss seeds fall from six to four for cautious. Seeds 21, 22 and 35, which receive no tolls, still lose under every strategy. Phase 2 does not change `logistics.toll_bp` (Reece's 2%).

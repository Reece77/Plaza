# PL-M20 baseline (sub-task 5)

The full reading the milestone is tuned from: commit `42c49a3`, nightly run 52409125660, seeds 1-40. The 30-year set is 2,480 games (every reference player, events on and off); the v1 set is 11 years. It follows sub-tasks 1 to 4: Reece's measure of survival, players who tend plaza holders and name successors, the two rule fixes for empty campaigns, and informants who name the organisation (`intel_bp` 20).

"Phase 0" is the figure in the brief's inventory, read on `b6a1dc0`, often on an older measure.

## The headline rows (events on; events off beside them)

| Row | Band | Now | Events off | Verdict |
| --- | --- | --- | --- | --- |
| T-M20-1 (H-1) | cautious active in December 2035 on ≥ 28 of 40 | **32**; first leader in office on 22 | 32; 22 | met |
| T-M20-2 (H-2) | (a) ahead on ≥ 32 at 2008, 2016, 2035; (b) ≥ 12 more fall than cautious; (c) ≤ 34 fall | (a) 40, 38, 38; (b) 24 against 8, **16 more**; (c) **24** | 40, 38, 38; 25 against 8 | met |
| T-M20-3 (H-3) | exits on 10-25; ≥ 60% of failed reviews on heat or scrutiny | **30** exits; 100% of 16 | 31; 100% | miss: exits too often |
| T-M20-4 (H-4) | research ahead on ≥ 24, above 1.00x, survival within 4 | cautious **22**, launderer **22**, aggressive 36, warlord 35, importer 35; every median above 1.00x, survival higher for all | 22, 22, 36, 37, 34 | miss by two seeds, twice |
| T-M20-5 (H-5) | each region and market on ≥ 24; a plaza abroad by force by 2016 on ≥ 20, within 60 months | Andean **0**, Pacific **18**, Caribbean **8**; US Midwest, US East, Europe 37 each; by force 4, 0, 0 | 0, 19, 12; 37 each | miss |
| T-M20-6 (H-6) | (a) ≤ 4 of 200 fewer active, revenue ≥ 1.00x; (b) each counterpart agrees on 40-90% | (a) 126 against 127, 1.31x; (b) council **98%**, producers **97%**, suppliers **100%**, tolls 76%, truces 81% | 125 against 122, 1.37x; the same within a point | (a) met, (b) miss |
| T-M20-7 (H-7) | 0.85-1.2x cautious's revenue by 2016, survival within 4, one owner ≥ 10% less | **1.52x**; 23 fewer active; one owner 8% **more** | 1.63x; 24 fewer; the same | miss |
| T-M20-8 (H-8) | every year-30 month under 500 ms | slowest month 263 ms with every region live (this container, alone) | - | met |

### Survival (T-M13-2), an active organisation

| Strategy | December 2025 | December 2035 | First leader in office, 2025 / 2035 | Deposed |
| --- | --- | --- | --- | --- |
| cautious | 36 | 32 | 31 / 22 | 0 |
| launderer | 31 | 31 | 26 / 24 | 0 |
| importer | 33 | 30 | 5 / 4 | 0 |
| warlord | 24 | 18 | 2 / 1 | 0 |
| aggressive | 23 | 16 | 2 / 1 | 0 |

Naming a successor after every succession did this. The same set without it (`cff4474`) read cautious 30, launderer 27, importer 6, warlord 1, aggressive 2. Every campaign that ends still ends with no successor.

Depositions now happen, though not among these five: the importer with a council that sits (3 of 40), the importer who lobbies by word (3) and the player who campaigns in the US regions (2).

## The inventory, row by row

| # | Row | Phase 0 | Now | Standing |
| --- | --- | --- | --- | --- |
| 1 | T-M13-2, survival | first leader only: 34, 28, 7, 3, 3 | the table above | H-1 and H-2 met |
| 2 | Campaigns running in 2035 with no active member | aggressive 11 of 16, warlord 13 of 21, importer 9 of 19 | 1 of 19, 0 of 20, 1 of 33 | settled by the scripts and two rule fixes |
| 3 | T-M13-1, generated calendar | 9.5 (7-12) | 9.5 (7-12), band 7-12 on every seed | met, no change |
| 4 | T-M13-4, shown budget | "lavish" for all | "lavish" for all: the budget runs from about 11,000 to 120,000, the top label starts at 13,000 | sub-task 7 |
| 5 | Agency responses 2017-2025 | first values | H-1 and H-2 are met without touching them | kept |
| 6 | Informants name the organisation | dropped | fixed (`intel_bp` 20) | done |
| 7 | Europe's agency | the FND's | reads the CNO | done |
| 8 | T-M16-1, reach's cost | 17.9%; 35 active against 39 | 19.0%; 38 against 39 | miss on cost |
| 9 | T-M16-2, seized share | lower on 21 | 16.0% against 17.0%, lower on 28 | on its band |
| 10 | T-M16-3, convictions | lower on 21 | 4.65 against 6.30, lower on 25 | in band |
| 11 | T-M16-4, exposures | 5.17 a game | 5.78 | miss (band 1-4) |
| 12 | `influence.*` | first values | - | sub-task 7 |
| 13 | T-M3c-1 | 0.29 a month | 0.29 | known miss (band 1-2) |
| 14 | T-M3c-2 | 2.44 | 2.44 | known miss (band 3-5) |
| 15 | T-M9c-1, solvency | 3 seeds | 4 (aggressive, warlord) | known miss, bounded at 4 |
| - | T-M10-4, no line a trap | 36 | cautious 40, launderer 40, aggressive 37, warlord 35, importer 35 | known miss, bounded at 35 |
| 16 | T-M13-3, revenue by product | cannabis only for cautious and launderer; fentanyl over heroin 0.9-1.4 | the same; fentanyl over heroin 1.6-1.8 | sub-task 10 |
| 17 | Cautious's median year | $26,280 in 2025, $16,962 in 2035 | $18,808 and $18,964, no longer falling | sub-task 10 |
| 18 | Methamphetamine and cocaine ceilings | half the rise | unchanged | with row 16 |
| 19 | T-M14-2, Europe's share | 39% | 30% (band 20-50%); $113,109 left there | in band |
| 20 | T-M14-3, price walk | 82-117% | 82-117% | retired |
| 21 | Lawful fronts | not a row | not read | sub-task 10 |
| 22 | T-M11-3, rivals who know a node | 47% at 2035 | 45% (309 of 690; band 25-60%) | in band |
| 23 | T-M14-1, new regions | Pacific 17, Andean 0 | 18 and 0 | sub-task 12 |
| 24 | Players for the Caribbean and the US | none | Caribbean 8, US Midwest and East 37 | players added; sub-task 12 |
| 25 | T-M17-1, delegation | 1.49x | 1.52x at 2016 | miss (sub-task 15) |
| 26 | T-M17-3, one owner | 1% less | 8% more | miss (sub-task 15) |
| 27 | T-M18-3, stress | 2 and 0 of 40 | 2 and 0 | miss (sub-task 16) |
| 28 | T-M18-4, heirs | 5 of 40 | not played again | read in PL-M20b |
| 29 | T-M18-5, the cautious owner | 0.72x; 82 raised months against 86 | 0.73x; 85 against 86 | sub-task 15 |
| 31 | Research over 30 years | - | H-4 above | sub-task 19 |
| 32 | T-M11-2, concealment decays | 38 of 38 | 39 of 39 | met |
| 33 | T-M12-1, substitution pays | 1.11x median | 1.26x (band ≥ 1.05x) | in band |
| 34 | T-M12-2, first through gains | 95% of rivals' races | 96% (928 of 965; band ≥ 80%) | in band |
| 38, 42 | T-M15-1 and -5, sit-downs | report | H-6 above | (a) in band; agreement in sub-task 21 |
| 41 | T-M15-4, lobbying | 54% against 64% | not played again | read in PL-M20b |
| 44 | T-M19-1 and -2, exits | 24, 28, 21 | launderer-to-exit 30, cautious/exit 22, launderer/exit 18 | sub-task 22 |
| 46 | T-M19-4, score | wealth at its cap | not played again | read in PL-M20b |
| 47 | T-M13-5, events, 2017-2035 | 6.4, 6.2, 9.2, 9.3, 9.8 a year | cautious 7.1, launderer 6.8, aggressive 11.2, warlord 11.2, importer 10.4 | the means are in band; seeds judged in sub-task 24 |
| 48 | T-G-1, turn time | one month at 570 ms | campaign mean 178 ms, 95th percentile 370 ms, one month at 520 ms (nightly, each month timed once) | sub-task 26 (fastest of three) |

Rows 30, 35 to 37, 39, 40, 43 and 45 are retired, settled or carried by another row, as the inventory says.

## The v1 window

Every v1-window row keeps the verdict it had at `cff4474`: 30 met and four known misses (T-M3c-1, T-M3c-2, T-M9c-1, T-M10-4). The three misses are PL-M20's own rows T-M17-1, T-M17-3 and T-M18-3. The successor fix moves two readings by one game each and no verdict. On their band's edge: T-M7b-1 (24, band 24) and T-M7c-1 (38, band 38).

## The run's failures

The nightly failed on the no-reach record only, on all 14 of its long games (warlord 1 to 3, aggressive 1 to 3, launderer 1 to 3, importer 1 to 3, cautious 2 and 3). With the rule fixes undone, eight match the record exactly; the other six match too once the successor script is also undone. So nothing unexplained has moved. The record is redone when PL-M20a closes.

# PL-M20 phase 1: the spine and the agency (sub-task 8)

Closed on the full reading of `6cb05ae` (nightly run 52433458042; seeds 1-40; 11 and 30 years; events on and off), beside `docs/reports/PL-M20-baseline.md` (`42c49a3`). The influence rows come from their own runner (`python -m plaza.balance.influence_reference --seeds 1-40 --years 10`).

## The rows

| # | Row | Band | Reading | Verdict |
| --- | --- | --- | --- | --- |
| 1 | T-M20-1 (H-1), cautious active in December 2035 | ≥ 28 of 40 | 32 | met |
| 1 | T-M20-2 (H-2), aggressive ahead, and falls more often | ahead ≥ 32; ≥ 12 more fall; ≤ 34 fall | 40, 38 and 38; 24 against 8 | met |
| 2 | Empty campaigns in December 2035 | none set | 2 of 138 running | settled |
| 3 | T-M13-1, generated entries a game | 7-12 on every seed | 9.5 (7-12) | met |
| 4 | T-M13-4, the shown budget | none set | "growing" for all at 2025; at 2035 "growing" for cautious and launderer, "lavish" for the bold three | the label now moves |
| 5 | Agency responses 2017-2025 | through rows 1 | not needed | values kept |
| 6, 7 | Informants name the organisation; Europe's agency | - | sub-tasks 3 and 4 | done |
| 8 | T-M16-1, reach's cost, and campaigns active | 5-12%; at most 2 of 40 below | 11.0%; 38 against 39 | met |
| 9 | T-M16-2, seized share lower with reach | ≥ 28 of 40 | 29 | met |
| 10 | T-M16-3, convictions lower with reach | ≥ 24 of 40 | 25 | met |
| 11 | T-M16-4, lines exposed a game | 1-4 | 3.05 | met |
| 12 | `influence.*` | through rows 8-11 | nine values changed, the rest kept | done |

On fresh seeds 41-80 the influence rows read 11.5%, 38 against 39, 30, 28 and 3.88: in band.

T-M16-1's cost half is mostly the reference player's own budget (8% of last month's costs), not the game's price: decision 27 in the brief says why.

## What moved

Nothing else. Apart from T-M13-1's verdict and T-M13-4's labels, every row of both sets reads exactly as in the baseline, as it should: no player in them buys reach. Of the v1 rows 30 are met and four are known misses (T-M3c-1, T-M3c-2, T-M9c-1, T-M10-4), all four for phase 2.

`check` fails on the four snapshot tests the brief lists (decision 21) and the nightly on its 14 long no-reach games (decision 25). They are recorded once, when PL-M20a closes.

# PL-M13: 30-year readings for PL-M20

Brief `docs/tasks/PL-M13-history-to-2035.md`, sub-task 9; ADR PL-0019. These are **readings**: PL-M13 sets no band and tunes nothing for them. PL-M20 sets their bands and tunes against them (`docs/balance-targets.md`, rows T-M13-1 to T-M13-5, status "reading (PL-M20)").

- **Run:** `make calibrate-30` (`uv run python -m plaza.balance.calibrate --years 30`). It plays the five strategies (cautious, aggressive, launderer, warlord, importer) to December 2035, everything on (agency, rivals, conflict, events), seeds 1-40: 200 games.
- **Commit:** 0db3eac; 200 games in 1,159 s on 3 jobs; no game raised; no book out of balance.
- **What is read:**
  - The generated calendar is the seed's, recomputed from the save's seed: it does not depend on the player.
  - The agency's bands are the ones the Agency screen shows.
  - Survival counts a game that reached that December with the leader neither convicted nor deposed.
  - Shares and rates count only the years a game played.

## T-M13-1: the generated calendar, 2026-2035

Entries a game, over seeds 1-40. The end of a surge is not counted.

| Kind | Mean | Range |
| --- | --- | --- |
| enforcement surge | 1.7 | 1-2 |
| precursor control | 1.9 | 0-4 |
| legalisation debate, failed | 1.7 | 0-3 |
| legalisation debate, passed | 1.1 | 0-3 |
| network takedown | 1.1 | 0-2 |
| analytics era | 1.0 | 0-1 |
| asset-tracing era | 1.0 | 0-1 |
| **all** | **9.5** | **7-12** |

## T-M13-2: survival, neither convicted nor deposed

| Strategy | December 2016 (cross-check) | December 2025 | December 2035 |
| --- | --- | --- | --- |
| cautious | 38/40 | 35/40 | 35/40 |
| launderer | 38/40 | 28/40 | 27/40 |
| importer | 36/40 | 10/40 | 3/40 |
| warlord | 25/40 | 10/40 | 2/40 |
| aggressive | 27/40 | 7/40 | 2/40 |

The 2016 column matches the 11-year calibration:
- cautious's 38/40 is T-S18-1;
- aggressive's 13 losses are T-S18-4.

Every loss here is a conviction with no successor. No strategy was deposed.

## T-M13-3: revenue share by product

Summed over each strategy's games.

| Strategy | 2017-2025 | Fentanyl/heroin | 2026-2035 | Fentanyl/heroin |
| --- | --- | --- | --- | --- |
| cautious | cannabis 100% | - | cannabis 100% | - |
| launderer | cannabis 100% | - | cannabis 100% | - |
| aggressive | fentanyl 53%, heroin 42%, methamphetamine 2%, cannabis 1% | 1.2 | fentanyl 50%, heroin 49% | 1.0 |
| warlord | fentanyl 52%, heroin 42%, methamphetamine 3%, cannabis 1% | 1.2 | fentanyl 51%, heroin 48% | 1.1 |
| importer | fentanyl 36%, cocaine 36%, heroin 27% | 1.4 | cocaine 41%, fentanyl 35%, heroin 23% | 1.5 |

## T-M13-4: the agency's bands (median over the games still running)

| Strategy | December 2025: budget | Pressure | Games | December 2035: budget | Pressure | Games |
| --- | --- | --- | --- | --- | --- | --- |
| cautious | lavish | moderate | 38 | lavish | low | 38 |
| launderer | lavish | moderate | 35 | lavish | low | 32 |
| aggressive | lavish | high | 24 | lavish | moderate | 15 |
| warlord | lavish | high | 26 | lavish | moderate | 16 |
| importer | lavish | high | 32 | lavish | moderate | 22 |

The "games" columns count the games that reached that December, including games whose leader was later lost.

## T-M13-5: events a year, 2017-2035

| Strategy | Events a year | Criticals a year |
| --- | --- | --- |
| cautious | 6.3 | 0.02 |
| launderer | 6.2 | 0.04 |
| aggressive | 9.9 | 0.19 |
| warlord | 9.6 | 0.16 |
| importer | 10.0 | 0.20 |

## For PL-M20

These are observations, not decisions.

1. **The long game ends the bold.**
   - Aggressive, warlord and importer lose their leader by 2035 on 37-38 of 40 seeds.
   - Cautious and launderer mostly survive.
   - Spec §18 sets targets only to 2016. Whether year 30 should be reachable by a bold strategy is PL-M20's question.
2. **The budget band saturates, as it already did in v1.**
   - Every strategy's budget is "lavish" in every December read, from 2010 on. In the 30-year games' December 2010 and December 2016 every game still running reads "lavish".
   - The band shows no movement over the campaign. The 2025 emergency (+1,000 bp) and the generated surges (+1,000 bp) cannot show either.
   - PL-M20 may re-cut `BUDGET_BANDS` for 30 years.
3. **The displacement is in demand, not in the strategies' revenue.**
   - Fentanyl's index rises to 2,269 while heroin's falls to 45 (`markets.yaml`).
   - Yet the opioid strategies' fentanyl over heroin stays near 1.0-1.5, because they keep the product mix they chose.
   - A strategy that follows demand is PL-M20's (or a later strategy's).
4. **Cannabis after the debates.**
   - Cautious and launderer sell only cannabis.
   - A passing debate lowers cannabis demand by 10% a year for three years.
   - Cautious's median yearly revenue falls from $26,280 (2025) to $16,962 (2035).
5. **Criticals are rare after 2016**, at 0.02-0.20 a game-year, against v1's band of at most 2 in a year.

## Calibration output

The runner's own tables, as `make calibrate-30` writes them, are in the CI artifact or `calibration-30/calibration.md` (git-ignored). The figures above are taken from that run.

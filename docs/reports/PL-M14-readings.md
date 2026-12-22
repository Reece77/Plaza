# PL-M14: 30-year readings for PL-M20

Brief `docs/tasks/PL-M14-corridors-and-markets.md`, sub-tasks 22-23; ADR PL-0015. Readings only: no band is set here.

- **Run:** `make calibrate-30`: the five strategies, the `substituter`, `corridors` and `exporter`, everything on, seeds 1-40, 320 games in 4,247 s on 2 jobs; no game raised; no book out of balance.
- **Code:** PL-M14b merged onto PL-M12 and PL-M14a, before PL-M19, whose own calibration moved no reading while no group is founded. Later commits on the branch change the map's display, tests and docs, not results.

## T-M14-1

corridors: the seeds on which the corridors player enters a new region, and the Andean one (a reading).

- a first region by December 2016 16/40, by December 2035 17/40; the Andean region by December 2035 0/40; survive to December 2035 8/40

## T-M14-2

markets: Europe's share of the exporter's sales, and the cash left there (a reading).

- Europe opened by December 2016 37/40; its share of sales median 39% (0%-86%); cash left in Europe at the end median $166,905; survive to December 2035 7/40

## T-M14-3

the price walk: each market's price at December 2035 against the price without it (a reading).

- market 1 median 100% (82-117%); market 2 median 99% (87-113%); market 3 median 100% (85-113%); market 4 median 100% (87-116%)

## T-M13-1

the generated calendar: entries by kind a game, 2026-2035 (mean, range).

- a game, 2026-2035, mean (range) over 40 seeds: analytics_era 1.0 (0-1); asset_tracing_era 1.0 (0-1); enforcement_surge 1.7 (1-2); legalisation_debate (failed) 1.7 (0-3); legalisation_debate (passed) 1.1 (0-3); network_takedown 1.1 (0-2); precursor_control 1.9 (0-4); all 9.5 (7-12)

## T-M13-2

each strategy's survival, neither convicted nor deposed, at December 2025 and December 2035.

- cautious 34/40 at 2025, 34/40 at 2035; aggressive 9/40 at 2025, 3/40 at 2035; launderer 28/40 at 2025, 28/40 at 2035; warlord 10/40 at 2025, 3/40 at 2035; importer 11/40 at 2025, 7/40 at 2035

## T-M13-3

revenue share by product in 2017-2025 and 2026-2035, and fentanyl over heroin.

- cautious: 2017-2025 cannabis 100%; fentanyl/heroin -; 2026-2035 cannabis 100%; fentanyl/heroin -
- aggressive: 2017-2025 heroin 48%, fentanyl 48%, cannabis 2%, methamphetamine 1%; fentanyl/heroin 1.0; 2026-2035 heroin 51%, fentanyl 48%, cannabis 0%; fentanyl/heroin 0.9
- launderer: 2017-2025 cannabis 100%; fentanyl/heroin -; 2026-2035 cannabis 100%; fentanyl/heroin -
- warlord: 2017-2025 heroin 50%, fentanyl 45%, cannabis 2%, methamphetamine 1%; fentanyl/heroin 0.9; 2026-2035 fentanyl 50%, heroin 49%, cannabis 0%; fentanyl/heroin 1.0
- importer: 2017-2025 fentanyl 37%, cocaine 34%, heroin 27%, cannabis 0%, methamphetamine 0%; fentanyl/heroin 1.4; 2026-2035 cocaine 42%, fentanyl 29%, heroin 27%, cannabis 0%; fentanyl/heroin 1.1

## T-M13-4

the agency's budget and pressure bands at December 2025 and December 2035 (median).

- cautious: 2025 budget lavish, pressure moderate (38 games); 2035 budget lavish, pressure low (38 games)
- aggressive: 2025 budget lavish, pressure high (27 games); 2035 budget lavish, pressure moderate (16 games)
- launderer: 2025 budget lavish, pressure moderate (34 games); 2035 budget lavish, pressure low (30 games)
- warlord: 2025 budget lavish, pressure high (28 games); 2035 budget lavish, pressure moderate (21 games)
- importer: 2025 budget lavish, pressure high (31 games); 2035 budget lavish, pressure moderate (19 games)

## T-M13-5

events a year and criticals, 2017-2035, by strategy.

- cautious 6.4/yr, 0.02 critical/yr; aggressive 9.2/yr, 0.14 critical/yr; launderer 6.2/yr, 0.04 critical/yr; warlord 9.3/yr, 0.13 critical/yr; importer 9.8/yr, 0.19 critical/yr

## T-M11-2

concealment decays: Concealment I has lost at least half its effect by December 2020 (the agency's interdiction two levels above its rating) on at least 30 of 40 seeds.

- interdiction at level 4 or more by December 2020 on 38/38 seeds (band 30/40); median level 4

## T-M11-3

rivals research: nodes per live rival at December 2016 and December 2035 (a reading).

- nodes per rival at December 2016: median 0, mean 0.1; 64 of 955 live rivals know a node; at December 2035: median 0, mean 2.2; 289 of 620 live rivals know a node

## T-M12-1

the substituter's synthetic revenue against the aggressive strategy's, from 2017 over the years both still play.

- pooled 1.21x ($134,367,250 against $111,382,190) over 431 game-years from 2017; median of 29 seeds 1.10699x

## T-M12-2

the first through's share of its product's lots sold, the 12 months before and after.

- a rival first: 25.9% before, 30.5% after (medians of 963 races; rose in 911); the substituter first: 1.1% before, 11.6% after (medians of 56 races; rose in 22)

## T-M12-3

rivals through each substitution before it opens to all, and the leader's margin.

- fentanyl_era_2: through early in 166/191 games, rivals through 2, margin 3 months; fentanyl_era_3: through early in 131/177 games, rivals through 1, margin 5 months; fentanyl_era_4: through early in 76/166 games, rivals through 1, margin 1 months; fentanyl_era_5: through early in 55/93 games, rivals through 1, margin 4 months; fentanyl_era_6: through early in 20/44 games, rivals through 1, margin 1 months; fentanyl_era_7: through early in 8/8 games, rivals through 1, margin 3 months; meth_era_3: through early in 181/183 games, rivals through 2, margin 2 months; meth_era_4: through early in 171/181 games, rivals through 2, margin 2 months; meth_era_5: through early in 119/166 games, rivals through 2, margin 2 months; meth_era_6: through early in 60/107 games, rivals through 2, margin 1 months; meth_era_7: through early in 9/12 games, rivals through 2, margin 1 months

## T-M12-4

lots made by a family that does not substitute, the 12 months before and after each dated control.

- 2017-10 synthetic_opioid_era: 1990 to 2153 lots, 74% to 75% of those set out to make (8 games); 2023-11 synthetic_opioid_era: 256 to 161 lots, 58% to 64% of those set out to make (1 games); 2024-05 synthetic_opioid_era: 1396 to 1424 lots, 67% to 63% of those set out to make (5 games); 2025-11 synthetic_opioid_era: 650 to 502 lots, 57% to 51% of those set out to make (3 games)

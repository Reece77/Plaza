# Changelog

Golden snapshots and the state cache are regenerated only with a line here saying why.

v2 work was listed under [Unreleased] until 2.0.0 (PL-M20); v3 work is listed there from now on. 2.0.x releases carry v2 fixes only.

## [2.0.0] — Plaza v2 (2026-12-30)

Plaza v2.0.0 on sim-core v1.1.0: the full campaign, January 2006 to December 2035. It holds everything merged since v1.0.0 as v2 work (PL-M11 to PL-M19c) and PL-M20, its balance: seeds 1-40, thirty years, events on and off, every reference strategy (brief `docs/tasks/PL-M20-v2-balance.md`; reports `docs/reports/PL-M20-phase-1.md` to `-phase-6.md` and `PL-M20-calibration.md`).

### PL-M20b, v2 balance: people, v2's systems, events and the release (in progress)

The same brief, sub-tasks 15 to 30.

- **Delegated organisations keep going.** Owners now hire for the leader's own crew (a bug stopped every hiring plan while it worked a site), propose a new site for a crew that lost its own, and crew idle sites.
- **One owner for everything costs something:** past two areas, an owner runs every one of them less well.
- **Site upgrades are proposed only if you turn them on** in the production area's settings. T-M17-1 and T-M17-3 are met, both misses since PL-M17.
- **A hot organisation wears its leader down.** From high heat up, the organisation's heat adds to the leader's monthly stress, and the Leader screen says so. T-M18-3 is met.
- **Phase 4 is closed:** `docs/reports/PL-M20-phase-4.md`. The people rows are met; which count T-M18-4 is judged on is with Reece.
- **Research pays a careful player.** Consistency I and II raise the quality ceiling 10% and 20% (5% and 10%), and Throughput I and II route capacity 20% and 40% (10% and 20%). T-M11-1 and T-M20-4 are met.
- **Sit-downs are no longer a formality.** Suppliers, producers and council members agree about three times in four, not nearly always; a council member's support is worth more when it is won.
- **The lawful exit asks for seven clean years, not five,** and the score counts clean wealth at half the rate, so a good exit no longer sits at the cap.
- **Phases 5 and 6 are closed:** `docs/reports/PL-M20-phase-5.md` and `-6.md`. Every row with a band is met over thirty years, with events on and off (`docs/reports/PL-M20-calibration.md`), and the nightly guards them all.
- **The no-reach record is regenerated once, at PL-M20b's close:** the organisation's heat now strains its leader, which changes the bold strategies' games. Golden files, the state cache and the v1 window are identical.

### PL-M20a, v2 balance: the spine, the economy and conflict (tag `pl-m20a-done`)

Brief `docs/tasks/PL-M20-v2-balance.md` (approved by Reece, 2026-12-27, with all twelve defaults).

- **The headline targets are rows** T-M20-1 to T-M20-8 (`plaza/balance/v2.py`), read by `calibrate --years 30`: `--scope headline` each night with events on, `--scope full` (events off too) on Sundays and at each phase's close, in twelve shards with a 30-year guard. `docs/ci.md`.
- **New reference players** (`plaza/balance/v2_players.py`): research on each of the five strategies, a sit-down player that asks for the highest step first, a campaign by Veracruz and Colón to Cartagena, and an exporter to the US Midwest and US East. The delegators, the exit player and the sit-down players now run in the same job list.
- **"Survives" is an active organisation in December 2035** (Reece), successors included, with the first leader in office and depositions reported beside it.
- **The reference players name a successor again after every succession**, so a second conviction no longer ends a campaign that has people to lead it.
- **The reference players appoint plaza holders** where a plaza loses control for want of one, and answer a holder's falling confidence with a lower tribute rule, a word before the vote and, last, by taking the plaza back.
- **The five strategies recover from their losses from January 2017**: they hire first while small, open sites where they hold ground, and name each new crew apart. Before 2017 they play exactly as before, so no v1 row moves.
- **Influence and informants in Europe read Europe's agency** (its informant programmes, pressure, political cycle and shocks), not the FND. A game that never opens Europe is unchanged.
- **Wars move control faster** (`conflict.k_bp` 600 → 1000), and the agency stands a war down for a case against people, not a route or a site, and for all-out war only when both sides fight one. The campaign players spend on wars as the War screen's figures suggest.
- **Phase 3 closed** (`docs/reports/PL-M20-phase-3.md`): every corridor and market is within some player's reach, and a plaza abroad can be taken by force within about four years.
- **Golden files, the state cache, the v1 window and the no-reach record are regenerated once, at PL-M20a's close**, because its three phases change results: the agency and informants, named shipments, cannabis from 2017, fentanyl's market and costs, and wars.
- **A successor who leads never deserts.** Only the founder was barred, so a campaign could go on for years with no leader.
- **Informants' intel on the organisation counts.** It was dropped every month. `agency.informants.intel_bp` goes from 300 to 20 with it, on every target an informant can name.
- **Reach is cheaper, does more and is exposed less often** (`influence.*`): about a third of its price, stronger customs and courts relief, and at most 3% a month to be exposed (15% before). T-M16-1 to T-M16-4 have bands, judged by their runner.
- **The agency's budget label moves over a campaign.** It read "lavish" for every player from 2008; it now runs from "lean" to "lavish". Display only.
- **Baseline reading:** `docs/reports/PL-M20-baseline.md`. H-1 and H-2 are met.
- **Phase 2 is closed:** `docs/reports/PL-M20-phase-2.md`. Its rows are met or settled; T-M11-1 (1.03x, band 1.05x) passes to the research sub-task.
- **Phase 1 is closed:** `docs/reports/PL-M20-phase-1.md`. Every row is met or settled.
- **Shipments are named from $5,000 of cargo at stage 2 and $7,000 from stage 3** ($10,000 and $2,000 before), and cash runs from $10,000 and $14,000. T-M3c-1 is met, read on a solvent player, and T-M10-4 is back in its band.
- **The bold reference players hire from their third month**, once the books show a full month's costs. T-M9c-1 is met.
- **Cannabis no longer loses money from 2017:** its price falls by at most 30% as the market fills, not 60% (`later_saturation` in `markets.yaml`). 2006-2016 are unchanged.
- **Fentanyl's market starts smaller and its supply costs less** (250 lots, 300 before; 6000 bp, 8000 before), so its rise over heroin shows and the line still pays.
- **The practice-save tool waits for a running backup** before it removes a seed that missed its position (Windows refused).
- **A defaulted loan gains no more interest.** It stays owed; before, it grew for ever and took the shown monthly costs into the billions.

### PL-M15, sit-downs

Brief `docs/tasks/PL-M15-sit-downs.md` (approved by Reece with all six defaults); ADR PL-0023. Plaza moves from sim-core v1.0.0 to **v1.1.0** for `simcore.talks` (SC-0023).

- **Sit-downs** (`plaza/sim/sitdowns/`): the leader bargains with one counterpart at a time over a few rounds, with a hidden zone, patience and receptiveness: a truce with a rival at war (6 to 24 months), a supplier's or producer's price (3-12% or 4-16% off for a year), a rival's toll on our cargo (15-60% off for a year), or a council member's support on an open motion. A round is up to two moves and an ask; an agreed step stands until the leader closes; if the counterpart leaves the table, it is lost.
- **Costs:** energy, heat on the leader (PL-M5a's `heat.leader.sitdown_bp`), a wait of 6 months before the same counterpart sits down again (12 if it left), and 5 points of a rival's regard if it left. In custody, the council only.
- **Changed:** a truce may be proposed by word **once a month in each war**; each proposal takes a new draw, so asking until a rival agreed always worked. Proposing by word and the flat lobbying sit-down keep their results and are labelled "send word".
- **What the player sees:** the Sit-downs screen, reached also from War, Council, Supply chain and Shipments; agreed terms in Explain (a site's inputs, a route's tolls, an import's landed cost, a motion); a report of each sit-down in History (text kind `sitdown_report`, the templates by default); `plaza inspect`. No chance, zone or patience is served.
- **Schema v26** (`0026_sitdowns`): `sitdowns`, one record. **Stream** `sitdown` 61. **API:** `GET /sitdowns`; `open_sitdown`, `sitdown_round` and `close_sitdown` on `POST /actions`.
- **sim-core v1.1.0** moved no recorded result: the golden snapshots, state cache, v1 window and no-reach record passed unchanged on the new pin alone.
- **Golden snapshots**, **the state cache** and **the v1 window** are then re-recorded once: every state gains the `sitdowns` sub-state. Only its digest and the whole-state digest differ, on every recorded month. The no-reach record is not re-recorded.
- **Practice save** `pt-sitdown` (seed 3, December 2008). `docs/playtest.md` lists sixteen positions.
- **Readings** T-M15-1 to T-M15-5 for PL-M20 (`plaza/balance/sitdown_readings.py`): `docs/reports/PL-M15-readings.md`.

### PL-M19c, CI capacity and v2 fixes

Brief `docs/tasks/PL-M19c-ci-and-fixes.md` (approved by Reece with both defaults). No game rule, balance key or stream changes; golden snapshots, the state cache, the v1 window and the no-reach record are byte-identical.

- **The nightly calibration runs in five shards** (`calibrate --shard K/N`, `--merge DIR`; `plaza/balance/shards.py`), merged into one table on the run's summary page and one guard. It had been cancelled at its 45-minute limit. The merge refuses a partial or mixed set.
- **`check` runs in parallel jobs:** three test shards split by measured time, the turn-time budgets alone, and lint, types, API sync and the frontend. The required check is a summary job of the same name. `docs/ci.md`.
- **A refused action keeps the save's kept state** (`plaza/db/saves.py`), so the next move in a long game no longer waits for a full read. Any other error still drops it.
- **The People list shows active members only.** A deserter in their last month was listed, though no action could name them; Recruitment's sponsor list loses them too. The engine's headcount still includes them.
- **Each API operation is registered once** however many apps a process makes (`org_routes`); the generated client is unchanged. The Help drawer's title is one heading.

### PL-M14b, markets, Europe's agency and the price walk

Brief `docs/tasks/PL-M14-corridors-and-markets.md`; ADR PL-0015, points 8-12. Built on PL-M14a.

- **Three more markets** (`plaza/data/export_markets.yaml`): US Midwest, US East and Europe, each with its own demand, prices, quality preference, stock, sales caps, reputation, harm and cash away; three market regions with 12 plazas, seven joins, routes 12-20 and import lanes 107-108 (`corridors.yaml`). A market opens with the first route into it, or the first claim or attack in its region.
- **Cash home from each market:** a cash run brings back only its own market's cash. A route home from an export market carries `abroad.cash_capacity_bp` (10x) of v1's capacity.
- **The Continental Narcotics Office** (`agencies_abroad.yaml`): a fictional European agency with its own budget, capabilities and priorities, which starts when Europe opens and opens cases on European targets only.
- **The price walk** (`abroad.price_walk`; PL-M13's follow-up 1): from January 2026 every market's prices drift month by month, on stream row 35. Before 2026 nothing is drawn.
- **What the player sees:** a market selector on Markets, an agency selector on Agency, cash by market on Shipments, the walk's line in the price's Explain; `market` on the sales-cap action; the CNO in `plaza inspect`.
- **Schema v25** (`0025_abroad`): `abroad`, one record.
- **Balance players** `corridors` and `exporter` (`plaza/balance/world_players.py`), played by `make calibrate-30` only, and readings T-M14-1 to T-M14-3 for PL-M20.
- **Practice save** `pt-europe` (seed 1, December 2007). `docs/playtest.md` lists fifteen positions.
- **Golden snapshots**, **the state cache** and **the v1 window** are re-recorded once: every state gains the `abroad` sub-state, the `corridors` sub-state holds three more unentered regions, and prices walk from January 2026. In every December to 2025 each other sub-state's digest, the ledger balances and the KPIs are as PL-M14a recorded them, on all three golden seeds and in every December of the window; from December 2026 supply, books and what follows from money move with the price walk alone. The no-reach record is not re-recorded: with the walk switched off, 360 months equal `main`'s.
- **Re-recorded again after merging PL-M19** (`main` `8a88633`): the same three records, with the same differences from `main`'s: `abroad`, `corridors` and the whole-state digests, and other sub-states only from December 2026 on.
- **Fixed on the way:** war, council and cargo lines named a plaza outside v1's map by its number or as "a plaza"; they now give its name. The world view cut a region's name at the map's edge, and a market plaza abroad was badged "US Southwest market"; the map now serves `zone_name`, each plaza's own market.
- **`e2e/m2.spec.ts` plays a fixed seed.** It started a random game each run, and on 2 of 150 seeds (the same two on `main`) its delegate opens no search in the first month, which its last line needs.
- **Timing** (`make check-timing` alone): year 30 with every region, four markets and the CNO live reads mean 314 ms, max 388 ms (56 plazas, 18 rivals; the load plays seed 1, as seed 7's ends on turn 351); the other year-30 loads read means of 179-200 ms and at most 260 ms.
- **Calibration** (seeds 1-40): 11 years, `--guard` exit 0, every reading as after PL-M12; 30 years, 320 games, readings in `docs/reports/PL-M14-readings.md`.

### PL-M19, the legitimacy exit

Brief `docs/tasks/PL-M19-legitimacy-exit.md` (approved by Reece with all ten defaults); ADR PL-0018. Built on sim-core v1.0.0, in Plaza's own `plaza/sim/legitimacy/` package.

- **The lawful group:** the leader founds it and moves fronts in. A business in it launders nothing, whoever owns the area, keeps a clean record in months, and expands in five levels from clean cash, each earning less than the last. An audit finding, a freeze, a known case or a trace sets its record back to 0.
- **The exit:** $3,000,000 of seasoned businesses, 60 clean months behind it, heat in the low band and no known open case on the leader. The player declares it and spends 12 months under review. A condition that breaks, a change of leader, or a case that comes to light at the end fails it and bars another for 24 months. Success ends the campaign with the new status `lawful_exit`.
- **Scrutiny and tracing** rise as the exit nears: more audits of the group, by nearness and era; and a monthly asset trace that takes a quarter of one business, on the new stream row 60 `asset_trace`. The chance is hidden; the screen shows a band and its terms.
- **The score,** in seven parts, on every end screen (the exit, a completed campaign, the downfall). The simulation never reads it.
- **One front of each type in a plaza** for new purchases (question 3, a v1 rule). Existing saves keep what they have. Two tests that bought two of a type now buy different types.
- **Schema v24** (`0024_legitimacy`, on PL-M14a's `0023_corridors`): `legitimacy`, one record. `court_record.kind` gains `business`.
- **Screens:** Legitimacy (conditions with progress, Explain, businesses, bands, past attempts) and the exit's result. An achievement, help entries, three glossary terms and Chronicle lines. The API: `/legitimacy`, `/legitimacy/explain/{subject}`, `/exit`, `/score`.
- **Golden snapshots** (`tests/golden/snapshots/seed_1-3.json`), **the state cache** (`tests/fixtures/state_cache.json`) and **the v1 window** (`tests/fixtures/v1_window.json`) are re-recorded once, because every record gains the `legitimacy` sub-state, which keeps each December's clean-book totals. Compared field by field with `main` `c3998ba`, the only differences in the goldens (90 records) and the v1 window (33 Decembers) are the `legitimacy` digest and the total that includes it. The no-reach record (`tests/fixtures/no_reach.json`), which hashes each earlier sub-state, the balances and the log lines, passes **unchanged**. They are re-recorded again after merging PL-M12 and PL-M14a: against `main` `e5ab141` the same two fields are the only differences in the goldens and the v1 window, and `tests/fixtures/no_reach.json` is `main`'s unchanged.
- **Balance:** `plaza/balance/exit_reference.py` (the exit overlay and `launderer-to-exit`), `exit_readings.py` and readings T-M19-1 to T-M19-4 for PL-M20 (`docs/balance-targets.md`).
- **Calibration** (seeds 1-40, `--guard` exit 0; 1470 games): identical to `main` `c3998ba` in every verdict and every game (`docs/balance-targets.md`, "Not moved at PL-M19").
- **A shorter `check`:** the parallel test runs use pytest-xdist's `--dist worksteal`, so idle workers take waiting tests from a busy one. `main`'s `check` had been cancelled at its 30-minute limit on this milestone's merge. The suite went from 36.5 to 21.3 minutes in a cloud session on 4 cores (1426 tests, all passing); no test and no limit changed.
- **Practice saves** `exit-ready` (seed 8) and `exit-fails` (seed 18), both February 2019. `docs/playtest.md` lists fourteen positions.

### PL-M14a, corridors and the world map

Brief `docs/tasks/PL-M14-corridors-and-markets.md` (approved by Reece with all eight defaults and the split); ADR PL-0015. Built on sim-core v1.0.0. PL-M14b (markets, the European agency and the price walk) follows.

- **Four regions** (`plaza/data/corridors.yaml`, `corridors.*` in `balance.yaml`): v1's northern corridor, Andean production, the Pacific and the Caribbean; 20 new plazas, six joins, two overland routes (10, 11) and three import lanes (104-106).
- **Flows until entered:** an unentered region is one monthly record (traffic, holders' shares, toll, presence) with a fixed number of draws on stream row 47 `corridor`. Routes and lanes may cross it, paying its toll. The player's first claim or attack there enters it, for good: its holders become organisations with plazas.
- **Andean producers hold territory:** once the region is entered, a producer's offers follow the cultivation districts it holds, and one at war with the player offers nothing.
- **War and alliances across regions:** a side fighting outside its home region counts its members at a projection factor, and rivals may offer the player an alliance each January after an entry (`answer_alliance`).
- **What the player sees:** the Territory screen's region selector and world view (unentered figures as estimates: ten-point ranges and words); `GET /api/saves/{slug}/world`; region lines in `plaza inspect`.
- **Schema v23** (`0023_corridors`): `corridors`, one record.
- **Golden snapshots** (`tests/golden/snapshots/seed_1-3.json`), **the state cache** (`tests/fixtures/state_cache.json`) and **the v1 window** (`tests/fixtures/v1_window.json`) are re-recorded once, because every state gains the `corridors` sub-state. In every December of the golden snapshots and the window, each other sub-state's digest, the ledger balances and the KPIs are as before, and the rolling hash of every month's snapshot, entries and log is the same. The no-reach record passes as recorded: with no region entered, 360 months equal `main`'s.
- **Re-recorded again after merging PL-M12** (`main` `1cf823a`): the golden snapshots and the state cache. Against `main`'s, only the `corridors` sub-state and the whole-state digests that cover it differ, in every December to 2035 on seeds 1-3. PL-M12's no-reach record passes as recorded.
- **Timing** (`make check-timing` alone): the new `test_year_30_turns_stay_under_500_ms_with_every_corridor_live` reads mean 197 ms, max 255 ms on seed 7 with 44 plazas and 13 organisations live; the existing year-30 loads read means of 150-195 ms and at most 291 ms.
- **Faster timing tests:** the five year-30 tests replayed the same campaign from January 2006 each. `tests/load.py` now keeps its position every 240 months and plays on from there (the same states, entries and log), so they replay 564 months instead of 1740. One push run of `check` had passed its 30-minute limit on a slow runner.
- **Calibration** (seeds 1-40, `--guard` exit 0; 1470 games): every v1 verdict and reading is as recorded after PL-M11's merge (`docs/balance-targets.md`, "Not moved at PL-M14a").
- **Practice save** `pt-coast` (seed 28, December 2008): Mazatlán held, next to Manzanillo and the unentered Pacific corridor. `docs/playtest.md` lists twelve positions with it.

### PL-M12, precursor eras and substitution

Brief `docs/tasks/PL-M12-precursor-eras.md` (approved by Reece with all seven defaults); ADR PL-0022. Built on sim-core v1.0.0, in Plaza's own `plaza/sim/precursors/` package.

- **Scheduling timelines** (`plaza/data/precursor_eras.yaml`): each dated control names the precursors it reaches and a step (shown, listing, tightening); from 2026 PL-M13's generated precursor controls land six months after their entry on the newest group in trade. From 2017 a listing adds 50% to the base cost, 30 points of scheduling risk and 1 tracking, and half the node's suppliers stop; a tightening adds 20%, 15 points, 0 and a quarter (caps 3x, 90%, 5; `eras.*` in `balance.yaml`). A node always keeps one supplier, and a site whose supplier stops moves to the next.
- **Substitution families:** six dated and six generated, as founding nodes of PL-M11's tree ($60,000 over 8 months), researchable from the control's announcement and open to everyone 24 months after it lands.
- **The race:** each month a rival that makes the product, has no project and holds the whole cost starts the newest substitution with a 20% chance (new stream row 45 `precursor`). The first through makes 20% more in that family for up to 24 months. World news names it.
- **What the player sees:** on the Supply chain screen, each precursor's era, controls and values against base, and the **Substitution race** panel, both with Explain; `GET /supply-chain` gains `era` and `race`, and `GET /supply-chain/{node}/explain` is new; `plaza inspect` prints both. A precursor is named only once a public list names it, and a family appears only once its control is announced (ADR PL-0008).
- **No schema change.** `eras.enabled: false` reproduces PL-M11's state cache on seeds 1-3 at December 2015, 2025 and 2035.
- **Golden snapshots** (`tests/golden/snapshots/seed_1-3.json`), **the state cache** (`tests/fixtures/state_cache.json`) and **the no-reach record** (`tests/fixtures/no_reach.json`) are re-recorded once: from January 2017 controls change costs, deliveries and suppliers, and rivals research substitutions. No row to December 2016 moved in any of them, and **the v1 window** (`tests/fixtures/v1_window.json`) passes without being re-recorded.
- **Balance:** a `substituter` player (`plaza/balance/substitution.py`) and readings T-M12-1 to T-M12-4 for PL-M20 (`docs/balance-targets.md`, "Moved at PL-M12").
- **Practice save** `pt-substitution` (seed 3, June 2017). `docs/playtest.md` lists twelve positions with it.
- **Timing:** a fifth year-30 test, with 7 families prompted, the player through all of them and rivals racing: mean 146 ms, max 193 ms, run alone. The four existing year-30 budgets hold too (max 226 ms).

### PL-M11, the research tree

Brief `docs/tasks/PL-M11-research-tree.md` (approved by Reece with every default); ADR PL-0014. Built on sim-core v1.0.0, in Plaza's own `plaza/sim/research/` package.

- **The tree** (`plaza/data/research.yaml`): six branches (production; logistics; concealment and counter-surveillance; finance; security and influence; organisation), 44 research nodes and 10 founding nodes (v1's four equipment tiers and six process families, known on their v1 dates; only the P2P era can be researched early). Each research node has a cost in dirty cash and months, prerequisites, and modifiers on keys the engine already reads; names and summaries state effects only (ADR PL-0008). `research.*` in `balance.yaml`.
- **Projects:** one per branch at a time; monthly instalments to `D5980_research`, gated on dirty cash (an unpaid month is a PL-0020 record and makes no progress); stopping keeps progress; a researcher (any active member but the leader, left out of crew weight) shortens the months by skill and work style; a node is known from the month after it completes.
- **Concealment decays:** each concealment node is rated against an agency capability level and loses a quarter of its effect for each level the agency stands above it.
- **Rivals research** from 2006, on stream row 43 `rival_research`, through four rival keys (capacity, costs, heat, attrition), when their cash covers twelve months of their costs. Their research is hidden; the Rival screen shows a band per branch (none, some, much), and World news reports a rival's tier III node.
- **The `research` phase** (progress slot, after imports) and the actions `start_research`, `stop_research` and `assign_researcher`.
- **Schema v22** (`0022_research`, on PL-M18's `0021_leader_life`, itself on PL-M16's `0020_influence`): `research`, one record.
- **What the player sees:** the **Research screen** (six branch columns; known, available, running and locked nodes; a running project's researcher, progress in tenths and months left as a range; each node's Explain with its decay line and the caps). "Research" lines in the Explain breakdowns of shipments (capacity, cost, seizure odds), supply (output, quality ceiling), Books (front fees, loan rate) and the case odds. The API (`/research`, `/research/{node}/explain`) and the CLI (`plaza research`, `plaza research start`, `plaza research stop`).
- **Equivalence evidence (sub-task 4):** with rivals' research off and nothing researched, seeds 1-3, the five strategies and 120 months against `main` `b501301` give identical digests for every sub-state but `research`, identical ledger balances, turn logs and actions (15 runs, 0 differences), and the v1 window's sub-states (33 Decembers) are identical.
- **Golden snapshots** (`tests/golden/snapshots/seed_1-3.json`), **the state cache** (`tests/fixtures/state_cache.json`) and **the v1 window** (`tests/fixtures/v1_window.json`) are re-recorded once, at `main` `b501301`, because rivals now research from 2006 (question 3) and every record gains the `research` sub-state. In the v1 window, seeds 1 and 2 move only by the `research` digest and the totals in each December; on seed 3 a rival's research also moves `agency` and `rivals` from December 2010, and in December 2016 `books`, `conflict`, `events`, `logistics`, `market_quality` and `supply` as well. With rivals' research off, nothing but `research` moves (above).
- **Re-recorded again after merging PL-M16** (`main` `5f74f30`), for the same reason: the golden snapshots, the state cache and the v1 window, and PL-M16's no-reach record (`tests/fixtures/no_reach.json`, `--update-no-reach`). That record held the game as on `main` before PL-M16; on seeds 1 and 2 every game is unchanged, and on seed 3 the empty game and the five strategies move from rivals' research. With rivals' research off (`rival_cash_months` set beyond any rival's cash), all six seed-3 games equal the old record at every row and end in the same month, so the move is PL-M11's rival research alone. One seed-3 game ends later (warlord, 290 months against 233). The v1 window after the merge equals PL-M11's before it in every December, apart from the new `influence` digest.
- **Re-recorded a third time after merging PL-M18** (`main` `285cc45`), for the same reason: the golden snapshots, the state cache, the v1 window and the no-reach record. With rivals' research off, all eighteen games of the no-reach record (the empty game and the five strategies, seeds 1-3) equal `main`'s at every row and end in the same month.
- **Calibration after merging PL-M18:** `main` `285cc45` against the merged branch, seeds 1-40: no verdict changed; the moved readings are those listed in "Moved at PL-M11", and T-M18-5's steady-owner figure with T-M17-1's.
- **Balance:** a `researcher` player (`plaza/balance/research.py`) and targets T-M11-1 to T-M11-4; `rival_cash_months` 12 (6 proposed) holds every v1 target over seeds 1-40 (`docs/balance-targets.md`, "Moved at PL-M11").
- **Practice save** `pt-research` (seed 1, August 2009): stage 2, two projects running, no war. `docs/playtest.md` lists ten positions (PL-M18 added `pt-family`).
- **Timing:** `test_year_30_turns_stay_under_500_ms_with_research` beside the existing year-30 budgets: mean 103 ms, max 134 ms on seed 7 with six projects and rivals researching as their cash allows. After merging PL-M16, two runs alone: mean 110 ms, max 168 ms, and mean 103 ms, max 143 ms.

### PL-M18, the leader's life and succession

Brief `docs/tasks/PL-M18-leader-life.md` (approved by Reece with all twelve defaults); ADR PL-0021, with PL-0017's temper amendment. Built on sim-core v1.0.0's strain, burnout, governance and calendar in Plaza's own `plaza/sim/leader/` and `plaza/sim/family/` packages; streams 50 `leader_life` and 51 `family`.

- **The leader's life:** four public persona traits (Feared, Respected, Reckless, Discreet) built by choices, with a lean at New game and effects at 60; stress as the leader's sim-core strain plus the leader's sources, with burnout and its answers (rest, hand to owners, push on); 60 energy points a month for personal attention; lifestyle and protection paid from the leader's account in the clean book; death of age from 70, and at very high personal heat in a war only after a shown warning (go to ground). `leader.yaml`, `balance.yaml` `leader`.
- **The family:** none, a partner, or a partner and children at New game (none by default). Relationships and pressure points reported only as outcomes; children are engine records until they come of age at 21 and appear only as adult heirs. Adult heirs can be brought in and stand in the council's succession at holder rank; the estate passes to an heir successor. `family.yaml`, `balance.yaml` `family`. Content rules: new guard rule `family-harm` and validator rule `draft-family-harm` (for Reece's review).
- **Dynasty mode:** at December 2035 (or earlier, or at New game) the player continues to December 2065 or ends the campaign; `world_cycles.yaml` generates to 2065, every year to 2035 drawn as before.
- **The owner's temper** (PL-M17): each delegated owner is steady or cautious; a cautious owner holds production back while the organisation's heat is raised or worse.
- **Screens:** Leader, Family, the succession panel on the Council screen, the Automation screen's Temper column, New game's lean and family pickers. **CLI:** `leader`, `family`, `dynasty`, `end-campaign`.
- **Schema v21** (`0021_leader_life`, on PL-M16's `0020_influence`): tables `leader` and `family`; the `automation` record gains `tempers`.
- **Golden snapshots** (`tests/golden/snapshots/seed_1-3.json`), **the state cache** (`tests/fixtures/state_cache.json`) and **the v1 window** (`tests/fixtures/v1_window.json`) are re-recorded once, after the balance check, because the leader's life now acts in every game from January 2006: the new `leader` and `family` sub-states every month; the leader's strain (the leader's stress sources), the seated holders' confidence, control and the leader's own heat (persona effects at 60); the clean ledger (lifestyle and protection); and the save info. With the leader's life switched off the branch matches `main` exactly (the brief's decision 13). No balance key of another system changed. Recorded again after merging PL-M16 (on its `influence` sub-state); with the leader's life off, the merged branch still matches `main` `5f74f30` exactly. PL-M16's **no-reach fixture** (`tests/fixtures/no_reach.json`, every game of `test_no_reach.py`, fast and nightly) is re-recorded for the same reason, as its docstring provides: no reach is still bought, and the rows move only because the leader's life acts.
- **Practice save** `pt-family` (seed 15, July 2010): the first adult heir just come of age. **Nightly:** `tests/integration/test_dynasty_nightly.py`, seeds 1-10 to December 2065.
- **Calibration** (seeds 1-40, `--guard` exit 0; `docs/balance-targets.md` "Moved at PL-M18"): every v1 verdict unchanged, and every reading identical to `main`'s but T-M7b-2's longest war (29 months, was 35) and T-M8-2's warlord critical events (54, was 55). T-M18-2 met; **T-M18-3 a miss carried to PL-M20** (aggressive leaders burn out in office on 2/40 against a band of 16; brief decision 14, for Reece's ruling); T-M18-5 a reading. No balance key changed after tuning was tried.

### PL-M16, influence and corruption

Brief `docs/tasks/PL-M16-influence.md` (approved by Reece with all twelve defaults, 2026-12-20); ADR PL-0016. Lane B, beside PL-M11.

- **Reach:** an abstract level 0-5 the organisation buys monthly in each plaza where it is present, for four institution types (police, customs, courts, local politics; `plaza/data/influence.yaml`), costed from dirty cash to `D5300_protection` and gated on cash after plaza spending (unpaid kind `influence`); every number in `balance.yaml`'s new `influence` section.
- **What it lowers, only through `INFLUENCE_EFFECTS`** (`reach_change`, `odds_relief`): discovery of hidden cases, a raid's equipment chance and arrests, case odds by stage (politics early, courts late, courts halved in the extradition eras), seizure odds on routes and import lanes, and the `corruption` heat relief PL-M5a kept at zero.
- **Resets:** the agency's cycle turnover (politics, courts) and enforcement shocks of 1,500 bp or more, dated or generated (police, customs).
- **Informant risk and exposure** on the new stream row 44 `influence` (43 is PL-M11's): a line can turn (hidden) and feed the agency intel; a flipped member who can name its plaza, or the turned line itself, can expose it; an exposed line is lost for 12 months, and the agency gains pressure, press and intel.
- **Phases:** `decisions.influence` (after `harm_levels`) and `world.influence_costs` (after `territory`).
- **Schema v20** (`0020_influence`): the `influence` table, one row.
- **Golden snapshots** (`tests/golden/snapshots/seed_1-3.json`), **the state cache** (`tests/fixtures/state_cache.json`) and **the v1 window** (`tests/fixtures/v1_window.json`) are re-recorded once, for the new `influence` sub-state alone. It is empty when no reach is bought, so each record gains its constant digest and the total digest moves; every other line is unchanged (in the golden files and the v1 window every removed line is a total digest). Evidence (brief sub-task 2): the empty game and the five strategies, seeds 1-3, up to 360 months (5,142 months), on the branch with every integration edit and on `main` (`b501301`). Every other sub-state's digest, the ledger balances and every month's log lines are identical. The check is kept as `tests/unit/test_no_reach.py` against `tests/fixtures/no_reach.json` (re-record with `--update-no-reach`, with a line here).
- **Tests:** `test_state.py` lists the new sub-state, `test_turn_order.py` the two phases, and `test_streams.py` row 44.
- **Persistence, API and CLI:** the save round trip keeps every line, turned flag included; `GET /api/saves/{slug}/influence`, `GET .../influence/explain/{plaza_id}/{institution}` and the `set_reach` action (domain error `influence_rule`); the case Explain gains a reach term by band, and the route Explain a customs factor; `plaza inspect` lists reach.
- **The Influence screen** (after Investigations in the navigation): lines by plaza and institution with level, target, months to target, cost, exposure and informant-risk bands and cooldown; a target set through a confirm; Explain on each line. Vitest, and `e2e/m16.spec.ts` on the new `reach` fixture save (`tests/e2e_fixture.py`).
- **Readings for PL-M20:** T-M16-1 to T-M16-4 from the influence reference player (`plaza/balance/influence_reference.py`; report `docs/reports/PL-M16-readings.md`). They are "not read" in the calibration runner, which reads every v1 row as on `main`.
- **Timing:** a third year-30 test, with reach on every qualifying line (mean 136 ms, max 174 ms).

### PL-M17, delegation everywhere

Brief `docs/tasks/PL-M17-delegation.md`; ADR PL-0017. Built on sim-core v1.0.0's area machinery (`run_areas`), in Plaza's own `plaza/sim/automation/` package.

- **Areas and owners:** production, logistics, laundering, security and recruitment (`plaza/data/automation.yaml`), each run by a seat holder, the second-in-command or an area lead, never the leader; `automation.*` and `holiday.*` in `balance.yaml`.
- **The `delegates` phase** (decisions slot, after `world_and_policy_shocks`, before `answers`): each owned area's month on stream `automation` (row 42), moves under the owner's limit, one-offs and moves at or above the limit as proposals, routine events answered.
- **Schema v18** (`0018_automation`): `automation`, `holiday`, `holiday_summary`, and `turn_log.in_digest`.
- **Golden snapshots** (`tests/golden/snapshots/seed_1-3.json`) and **the state cache** (`tests/fixtures/state_cache.json`) are re-recorded once, for the new `automation` sub-state alone. It is empty when nothing is automated, so each record gains its constant digest and the total digest moves; every other sub-state's digest is unchanged. Evidence (brief sub-task 3): seeds 1-3, the cautious and aggressive strategies, 120 months with nothing automated, on the branch and on `main` (`3b58fe9`). All 24 other sub-states' digests, the ledger balances, the turn log and the actions are identical.
- **Re-recorded again after merging PL-M13** (`main` `323df40`), for the same reason alone: the golden snapshots, the state cache and PL-M13's **v1 window** (`tests/fixtures/v1_window.json`). Every removed line is a total digest and every added line is an `automation` digest or a total; in the v1 window all 693 recorded sub-state digests (seeds 1-3, Decembers 2006-2016) are identical, and only `automation` is new.
- **Tests:** `test_state.py` lists the new sub-state, `test_turn_order.py` the new phase, and `test_streams.py` the new row 42.
- **What the player sees:**
  - the **monthly digest** (text kind `monthly_digest`, with an offline template), one card at the top of the Inbox in any month an area is automated; it never blocks Continue;
  - **Holiday** (the button beside Continue, or the h key): Continue until a date or the first of nine interruptions, then "While you were away"; refused while a critical event waits;
  - the **Automation screen**: each area's owner, limit, guardrails, KPIs against last month, the owner's record by year, "Can't automate yet" with its fix, "Automate everything", and the proposals waiting with Approve and Decline; "Run by X · Take back" on the Sites, Supply chain, Shipments, Books, Organisation and Recruitment screens;
  - the API (`/automation`, `/digest`, `/holiday`) and the CLI (`plaza automation`, `plaza automate`, `plaza holiday`).
- **Balance:** a `delegator` player (`plaza/balance/delegation.py`) and four calibration runs (`delegator`, `/weak`, `/strong`, `/one`) read targets T-M17-1 to T-M17-5; T-M17-1 and T-M17-3 are known misses owned by the next balance milestone (brief, Decisions made). With automation off, every v1 target's reading and verdict is unchanged (`docs/balance-targets.md`, "Moved at PL-M17").
- **Practice save** `pt-auto` (seed 1, August 2007): stage 2, every seat filled, nothing automated. `docs/playtest.md` lists eight positions.
- **Timing:** `test_year_30_turns_stay_under_500_ms_with_everything_automated` beside the existing year-30 budget.

### PL-M13, history to 2025, then seeded to 2035 (2026-12-19)

Brief `docs/tasks/PL-M13-history-to-2035.md` (approved by Reece with every default); ADR PL-0019.

- **Dated history 2017-2025** (`policy_shocks.yaml`): 50 entries from dossier v2 sections 1 and 5, each tagged and verified (45 `confirmed` by re-opening the source this session, 5 `dossier_checked` with the reason). A `designation` era from January 2025 keeps the extradition era's rules.
- **Demand to 2025** (`markets.yaml`): fentanyl capped at 2,269 from 2022, heroin falling, imported cannabis on the CBP seizure ratio; 2026-2035 hold 2025's values.
- **The agency** answers 16 of the new entries (`agencies.yaml`).
- **Generated years 2026-2035** (`world_cycles.yaml`, `plaza/sim/world.py`): six cycle kinds drawn on stream row 36 `policy`, four uniforms a kind a year; each generated entry is badged Generated, and a notice opens January 2026.
- **The v1 window does not move:** `tests/unit/test_v1_window.py` pins December digests 2006-2016 on seeds 1-3 at `main` 3b58fe9.
- **Golden snapshots** (`tests/golden/snapshots/seed_1-3.json`) and **the state cache** (`tests/fixtures/state_cache.json`) are re-recorded because the world after 2016 changes: the dated history, demand to 2025 and the generated years move every December from 2017 (state cache turns 239 and 359; turns 0-119 are unchanged).
- **30-year readings for PL-M20** (`make calibrate-30`; T-M13-1 to T-M13-5; report `docs/reports/PL-M13-readings.md`).

## [1.0.1] — PL-M10c, v1 rule fixes (2026-12-20)

Plaza v1.0.1 on sim-core v1.0.0: the rule follow-ups PL-M10 handed on, each with a test (brief `docs/tasks/PL-M10c-v1-rule-fixes.md`, approved by Reece with every default; ADR PL-0020; reports `docs/reports/PL-M10c-baseline.md` and `PL-M10c-calibration.md`). No existing key changed and no stream row was added. The v1.0.1 tag's commit also contains PL-M13 and PL-M17, which are v2 work and are listed under [Unreleased].

- **Fix 1, the claim waits for the war** (ADR PL-0020 section 1): a unit sent to a plaza a rival claims opens the war and lays no claim; the claim starts when the war leaves the plaza free, or the unit is withdrawn (`claim_blocked`). `test_a_campaign_keeps_the_rivals_invariants` gains `@example`s for seed 126 and seeds 2 and 3 (both failed on v1.0.0).
- **Fix 2a, other dirty costs gated on cash** (section 2): site running and supply, cargo haul and tolls, plaza upkeep and patronage are paid only while dirty cash covers them; what goes unpaid is not owed and does not happen (`Books.unpaid`, table `unpaid_cost`, report line `costs_unpaid`, Explain notes). The solvency reading counts a gated cost unpaid as "cash below zero"'s successor (brief question 3).
- **Fix 2b, pay owed settled on departure** (section 3): a leaver's owed pay is paid whole if dirty cash covers it, otherwise written off to the new account `D4900_pay_written_off`; nobody who has left is owed.
- **Fix 3, inventory valued** (section 4): each product's mean cost a lot (`stock.cost_cents`); `D1100_product_inventory` holds every lot owned at that cost each month against the new equity account `D3200_inventory_reserve` (phase `report.inventory`); product losses name their value at cost; the Books screen's inventory line opens Explain by product.
- **Fix 4, custody and personal work** (section 5): in custody the leader's crew, presence and leadership weights count at custody's share, in both eras, with "the leader in custody" in Explain. Expulsion as a council loss was already met by PL-M5c; its test passes.
- **Fix 5, colleague relationships** (section 6): sim-core's colleague pairs (each member and their unit leader, each seated holder and the leader), `events.colleagues` in `balance.yaml`, the `colleagues` effect, two minor member events (a clash, a bond), the council's relationship term read from the holder-leader label, and the Person screen's Relationships card.
- **Schema v19** (`0019_rule_fixes`, on PL-M17's `0018_automation`): `unpaid_cost`, `colleague_pair`, `stock.cost_cents`, `plaza_holder.relationship_label`.
- **Golden snapshots** (`tests/golden/snapshots/seed_1-3.json`), **the state cache** (`tests/fixtures/state_cache.json`) and **the v1 window** (`tests/fixtures/v1_window.json`) are re-recorded once, after the last fix and after merging PL-M17, because the fixes change what happens in the 2006-2016 window. Per fix:
  - fix 1: on seeds where a crew is sent to a plaza a rival claims, the territory sub-state (no player claim until the war ends) and the rivals' war records;
  - fix 2a: every sub-state a short month touches (supply's stock and quality draws for lots no longer made, logistics' cargo, territory's control and loyalty), the books (`unpaid`) and the ledger, in every month dirty cash runs short;
  - fix 2b: the books' owed rows and the ledger (`D4900_pay_written_off`) in months a member owed pay leaves;
  - fix 3: the supply, logistics and imports stock (`cost_cents`) and the ledger (`D1100`/`D3200`) every month; no cost or cash balance;
  - fix 4: with the leader in custody, crew, presence and morale terms;
  - fix 5: the events sub-state's colleague pairs and the council's holder labels every month with events on; events-off games keep no pairs.
- **Practice saves:** not re-pinned (the branch's nightly `test_practice_saves.py` passed). The e2e game-over fixture (seed 9) now ends in August 2014 rather than October 2013; `e2e/m9d.spec.ts` reads the new date.
- **Calibration** (seeds 1-40, events off and on; `docs/reports/PL-M10c-calibration.md`): every row met or within noise except T-M3c-1 and T-M3c-2, which fix 2a moves below their bands (the frozen logistics player hires without a budget, and its supply and haulage had run on dirty cash below zero). Reece's decision (2026-12-19): known misses owned by PL-M20, bounded at PL-M10c's reading in `targets.py`, and the nightly `test_named_shipments_by_stage` a non-strict expected failure. T-M9c-1 reads one seed over its band, within noise, bounded at that reading.

## [1.0.0] — PL-M10, v1 balance (2026-12-13)

Plaza v1.0.0: the game calibrated on sim-core v1.0.0 with exact draws, against seeds 1-40, events off and on, every reference strategy (brief `docs/tasks/PL-M10-v1-balance.md`; reports `docs/reports/PL-M10-phase-1.md` to `-phase-4.md` and `PL-M10-calibration.md`). Every row of `docs/balance-targets.md` is met, met within noise or retired, with its reason.

- **Keys tuned** (each comment in `balance.yaml` and the data files gives its value before PL-M10):
  - **The agency:** the target table's weights (own heat 4,000, organisation heat 2,800, press 500, priority 500, political 300, intel 400), `size_ref_members` 50, the new `rival_size_ref_members` 200, `open_line_bp` 2,500, `warn_line_bp` 1,700, `cases_per_100_budget` 6, case base odds (organisation 1,500, person 2,200, site 6,500), `heat_weight_bp` 2,500, `equipment_bp` 8,500, `leader_arrest_bp` 2,000, and the new `informants.intel_decay_bp` 400.
  - **Heat:** the roll-up (`people_bp` 5,000, `sites_bp` 1,000, `routes_bp` 2,500), `claim_bp` 600, `heavy_tax_bp` 1,800, `cash_floor_cents` $1,000,000, `cash_max_bp` 500.
  - **The economy:** three process eras' `cost_bp` (7,000, 5,600, 8,000), cannabis `ref_price_cents` 26,000, `books.exposure_decay_bp` 1,000, the new `territory.start_tax_bp` 25,000.
  - **Rivals and wars:** `rivals.inform.intel_bp` 1,500 (capped), every personality's `toward_player_bp` x1.5, `conflict.endurance.streak` 3, `conflict.agency.stand_down_stage` trial, `war_utility_bp` and `all_out_utility_bp` 0, `conflict.ai.contest_cash_months` 2.
  - **Events:** `cash_revenue_months` 12.
- **Rules (Reece's decisions):**
  - every source of the agency's intel stops at `intel_max_bp`, informing rivals included, and intel decays each month;
  - the start plaza pays `start_tax_bp` of its tax base;
  - a rival's war on the organisation reaches the month's report (brief sub-task 9);
  - a crisis storyline past `events.max_storylines` ends the oldest running rival's rise (`events_story.make_room`);
  - `GameReading.clean` reads clean cash plus the leader's account, as documented;
  - T-M3c-4 is retired.
- **Strategies** (TST rule 2, phase 2): sites crewed to their tier, cash run on every route, plans lowered while stock piles up.
- **Golden snapshots** (`tests/golden/snapshots/seed_1-3.json`) and **the state cache** (`tests/fixtures/state_cache.json`) are re-recorded once, because every key and rule above changes the games they pin.
- **Tests and fixtures:**
  - `test_the_agency_reads_wars` reads the war terms with nonzero keys, since the shipped values are 0;
  - `test_the_2010_start_is_built_as_a_job` answers a crisis waiting at the handover before it plays on;
  - the downfall fixture (`tests/presentation_fixture.py`) is re-pinned from seed 3 to seed 9 (it ends in October 2013, no successor), because seed 3 no longer ends within 240 months; `e2e/m9d.spec.ts` reads the new date;
  - `test_logistics` reads cannabis's price from data;
  - the timing test plays seed 9, which plays all 360 months under the load (seed 2, phase 2's choice, ends on turn 107 after phase 3).
- **Practice saves re-pinned** (`backend/tests/practice.py`, `docs/playtest.md`'s rule):
  - `pt-heat` (2, 4, 21, 23), was (10, 8, 2, 5). Heat bites harder, so most seeds' aggressive organisation is past raised in 2011; of seeds 1-36, 2, 4, 21, 23, 25 and 34 reach the position.
  - `pt-captured` (1, 7, 8, 10), was (4, 3, 5, 1). Of seeds 1-12, 1, 7, 8, 10, 11 and 12 reach it.
  - The other five reach their positions on their pins.
- **The nightly `calibration` job** runs the runner with `--guard`: it fails when a row met at this merge misses (`targets.GUARDED`).
- **Release:** `backend/pyproject.toml` and `frontend/package.json` are 1.0.0. `tag-milestone.yml` also reads a `Release-Tag: vX.Y.Z` trailer, checks it against both versions, and tags.

## Research dossier v2 amended (2026-12-13)

- **Design pack:** `docs/research/dossier-v2.md` copied again from its Claude doc after Reece's browser research filled four gaps of section 8: CBP nationwide seizures FY2021–FY2025 by drug and component (4.1), NSDUH past-year use 2016–2024 with SAMHSA's comparability break (1.5), the DEA's 2019, 2024 and 2025 assessments (1.3, 1.4; the 2025 heroin quotation is corrected to the assessment's own words) and the EUDA's own 2021–2024 cocaine seizures and use estimates (2.2). These figures are tagged "browser": the sites refused this session, which checked them by arithmetic and against the dossier's other sources. `test_design_pack.py` and `docs/README.md` carry the new sha256. No code or game change.

## Research dossier v2 (2026-12-13)

- **Design pack:** `docs/research/dossier-v2.md` (2016–2025: US and European markets, coca and opium, corridors, the policy timeline 2017–2025, laundering eras as categories), accepted by Reece on 2026-12-13 and copied from its Claude doc "Plaza Research Dossier v2 (2016–2025)". It joins the pack beside dossier v1: `test_design_pack.py` and `docs/README.md` carry its sha256, and `test_content_rules.py` lints it with the rest of the pack. Reece's decisions: the encrypted-platform and operation names stay in the dossier, with generic labels in game data; the death-rate rows of sections 1.6 and 7 are ceilings, tuned at PL-M20; the gaps in section 8 stay open. No code or game change.

## PL-M9d (presentation)

- **Presentation, with no game change** (brief `docs/tasks/PL-M9d-presentation.md`). Built on sim-core v0.5.0, then merged with PL-M9b and green on v1.0.0 with exact draws: the game-over fixture (seed 3) still ends in August 2017, and the start readings stand (PL-M9b moved none of its 1,030 calibration games). Nothing under `backend/plaza/sim/`, `events/`, `llm/`, `loader.py` or the existing data files changed. The new code is the `backend/plaza/presentation/` package, read-only views over what a save already stores.
  - **Chronicle:** a tab on History, and History's default. It shows turning points from logged lines: stages reached, storyline endings, the agency's December choices, wars and alliances, council votes, captures and successions. It filters by year, by kind and by turning points only. A start's months before the handover are marked "before you took charge". Lines of one kind in one month form one entry.
  - **"What brought us down":** a page after game over, linked from the game-over banner. It shows the end, the chain of the last three years, the peaks, the members lost by cause, and the whole game's curves.
  - **Statistics:** a new screen with Organisation, Money, Revenue (by product), Heat (the heat and press bands), Rivals (plazas held and shown strength ranges) and Comparison (each December, on shown values only). Each chart has a table view, and a range selector shows all months or the last 10, 3 or 1 years.
  - **Onboarding and help:**
    - A skippable guided first year from New game: twelve steps, checked from shown values or marked done.
    - A glossary of 78 terms.
    - A help entry for every route, opened by the `?` key or the Help button.
  - **Achievements and scenario starts:**
    - 26 achievements, stored per profile in `<save dir>/profiles/<profile>.json` and never in a save. They are earned once, from play after the handover, in saves started from New game.
    - Two scenario starts, "A network, January 2010" (stage 2) and "An organisation, January 2013" (stage 3). Each is built through the real save path by a builder with copied reference moves, as a job with progress (`POST /api/saves/start`, `GET /api/jobs/{id}`, CLI `new-game --start`).
  - **Persistence:** schema v17 (`0017_presentation`, after `0016_market_quality`) adds two tables. `rival_shown` holds what the Rivals screen showed each month and is written in the turn's transaction, outside `CoreState`. `save_start` records a save's start and seeds.
  - **API:** chronicle, downfall, statistics, profile, achievements, glossary, help, guide, starts and jobs routes. The advance and answer responses gain `achievements_earned`. `GET /state` gains `ended_date_label`, so a game-over save's header shows the month it ended and "Game over" (since PL-M0 it showed December 2035 and "Campaign complete").
  - **Front end:** `recharts` is added (Reece, question 7), with the dataviz reference palette validated against the dark surface. New e2e spec `m9d.spec.ts`. `m7a.spec.ts` gains one line, because History now opens on the Chronicle.
  - **Content guard:** `tools/content_rules/lint.py` now reads string literals and JSX text in `frontend/src`, as well as comments. It found nothing in the existing front end, and no term was added.
  - **Tests:** `tests/presentation_fixture.py` builds a game-over save (seed 3, ending August 2017) for the downfall e2e. PL-M3a.1's `tests/reference.py` writes `rival_shown` in its reference turn, and its `dump` leaves out `save_start`'s random token (brief, decision 16).
- **Golden snapshots and the state cache unchanged**, and not re-recorded: no game rule, balance key, data value or random draw changed.
## PL-M9b (sim-core v1.0.0 and exact draws)

- **sim-core v0.5.0 → v1.0.0** (SC-0020, SC-0021, SC-0022; tag commit `895cf68`). Nothing in Plaza needed to change: with the default generator, all tests passed and the golden snapshots and the state cache did not move. The UI shell at v1.0.0 is byte-identical to v0.5.0's; `tools/check_ui.py` now names the new tag. None of 1.0's optional changes are adopted yet (`with_source`, `require_param`, `check`, a frozen `RivalHolding`): they are follow-ups.
- **Exact draws:** `plaza.sim.streams.rng_factory` builds `RngFactory(seed, TABLE, exact=True)`, so every `normal` draw goes through sim-core's `ExactGenerator` and never through the platform's C maths library. The derivation and stream ids are unchanged. Tests: every stream is an `ExactGenerator`; the same seed gives the same draws twice.
- **The draw guard:** `tests/unit/test_draw_guard.py` runs `simcore_testing.draw_guard.check_draws` over the whole `plaza` package, with nothing allowed. It flags nothing on Plaza, which calls only `normal`, `random` and `integers` and builds generators only through the factory. A seeded break shows the guard catches a bad call.
- **Golden snapshots (seeds 1-3) and the state cache re-recorded once with v1.0.0 and exact draws as the reason: no file changed.** Each recorder ran once on the exact factory and wrote byte-identical files.
  - Why nothing moved: in the 12 games of `tools/platform_digests.py` (seeds 1-3, 360 empty months, plus 120 months of the aggressive, warlord and imports players), 298,598 normal draws were made. Every exact draw equals numpy's own on the same words: exact draws differ from glibc's only at rare tail draws where its `log1p` is misrounded, and none of these games reached one.
  - The difference exact draws make is on other platforms. Windows' C library rounds differently, and the new determinism jobs check it.
- **Practice saves:** all seven reach their positions on their first pinned seeds with exact draws (`pt-start` 1, `pt-growth` 1, `pt-heat` 10, `pt-council` 21, `pt-captured` 4, `pt-war` 1, `pt-import` 1). None is re-pinned. The e2e fixtures' seeds (1, and 10 for the war) are unchanged.
- **CI `determinism`** gains three jobs:
  - `golden (windows-latest)`: the golden seeds and the state cache, twice, on Windows against the files recorded on Linux;
  - `digests (ubuntu-latest | windows-latest)`: `tools/platform_digests.py run` writes every month's state, books and sub-state digests for the 12 games;
  - `compare`: fails at the first month that differs, naming the game, the turn and the sub-states.

  The tool has unit tests and a `--quick` run in `check`.
- **Turn time** (`make check-timing`, year 30 of the load): before, mean 129 ms and max 172 ms; after, mean 131 ms and max 170 ms. The limit is 500 ms.
- **Calibration:** PL-M9c's runner was run on `main` (v0.5.0) and on this branch (v1.0.0 with exact draws), over seeds 1-40, 10 years, events off and on. **0 of 1,030 games moved**, so no target's reading or verdict changed; the run took 800 s before and 845 s after. The branch's output is `docs/reports/PL-M9b-calibration.md`, and `docs/balance-targets.md` gains the section "Moved at PL-M9b".

## PL-M9c (balance groundwork for PL-M10)

- **Budget planner and reference players** (`backend/plaza/balance/`): one planner (pay, then bills and debts, then reserves, then growth; shedding war spending, plaza spending, laundering and offers in that order) shared by the five strategies PL-M10 calibrates against: cautious, aggressive, launderer, warlord and importer. The earlier players are rebuilt on it as readings (T-M9c-2).
- **Frozen instruments** (Reece, 2026-12-12): every earlier guard and the practice saves keep the player they were calibrated on, frozen in `plaza/balance/frozen.py`; a unit test plays each beside its original in `tests/`. Every guard reads as on `main`; no practice save or pinned seed moved.
- **`docs/balance-targets.md`**: every target from PL-M3b to PL-M8b with its owner, 40-seed reading and status, spec §18's targets, the solvency target, and the drift of PL-M5b's and PL-M7b's targets on `main` since they merged. Full readings in `docs/reports/PL-M9c-calibration.md`.
- **`make calibrate`** (`python -m plaza.balance.calibrate`): every target and strategy over seeds 1-40, 10 years, events off and on, in parallel, identical for any `--jobs`; writes `calibration/calibration.md` and `.json`. New nightly job `calibration`.
- No game rule, balance key or data value changed. Golden snapshots and the state cache unchanged (nothing under `backend/plaza/` outside `balance/` changed).

## PL-M9a (playtest tools)

- **Windows:** `tools/practice_save.py --all` builds every practice save and stops at the first failure; `make practice-saves` calls it instead of a POSIX shell loop, which Windows' make ran through cmd.exe ("s was unexpected at this time"). A unit test holds every Makefile recipe to syntax cmd.exe runs. `.gitattributes` (ported from TST) keeps text files LF on Windows checkouts, which `check-ui`'s hashes need, and `.cmd` files CRLF. New CI job `windows` (`windows-latest`, sh.exe off the PATH so make uses cmd.exe, proven by a probe recipe and the old loop failing): `make practice-saves`, `check-ui`, `check-lint`, the launcher's and practice tool's unit tests, and `tools/launcher.py --smoke` (new: a real launch without a browser that checks the Main menu and every practice save, then stops).
- **Two practice saves:** `pt-war` (seed 1: an open war over a contested plaza in February 2010 at open conflict, a truce sit-down available) and `pt-import` (seed 1: October 2007, a cocaine lot in transit to Nogales crossing, a second producer's offer open), through the real save path. `docs/playtest.md` documents them and corrects the other scenarios' seeds and months.
- No balance change; the five existing scenarios still reach their positions on their pinned seeds (no re-pin). Golden snapshots and the state cache unchanged (nothing under `backend/plaza/` changed).

## PL-M7d (cut and quality)

- **Cut levels, brand reputation and the market harm index** on sim-core v0.5.0, unchanged:
  - **Data:** the `market_quality` balance section (four cut levels, reputation, harm, rivals' levels by personality) and `opioid: true` on fentanyl and heroin. Every value is a balance-tuned fiction tagged A; the brief's Decisions made lists the values changed after the readings.
  - **State and phases:** the `market_quality` sub-state; the cut and reputation enter PL-M3b's sale; `costs.market_quality` (reputation drift and the harm index, after markets and sales) and `decisions.harm_levels` (December: harm's part of the agency's level for each opioid, after answers). Harm adds press and site heat through PL-M5a's `harm` source. No new stream.
  - **Persistence, API and front end:** schema v16 (`0016_market_quality`, after `0015_imports`); the `set_cut` action; `GET .../market-quality` and the reputation and harm Explains; the Markets screen's cut control, reputation and harm bands; CLI `inspect` prints both bands; new e2e spec `m7d.spec.ts`.
  - **Reece's decisions (2026-12-10):** a rival's cut sets only the quality it sells at, never its lots; the calibration compares heavy's and none's totals over years 4-10; reputation's spans may go to ±95% (now ±60%).
  - Practice save `pt-heat` is re-pinned to seed 10, and the director-caps test's warlord to seed 10 (seed 1's campaign ends in 2011 with the cut on).
  - **Content guard:** three rules appended to `terms.yaml` (`cutting-agent`, `cut-with`, `purity-figure`), category words only, for Reece's review.
- **Golden snapshots (seeds 1-3) and the state cache re-recorded** because cuts, reputation and harm now run every month. The equivalence check passed first: with `market_quality.enabled: false`, seeds 1-3 at months 0, 11, 59 and 119 give the same sub-states (all but `market_quality`) and balances as `main` at `cc47db1` (240 digests, no difference), and again after merging PL-M7c and PL-M8b part A, against `main` at `7dfedc2` (252 digests with `imports`, no difference). Re-recorded after that second check, and again after Reece's 2026-12-10 decisions (rivals' cuts add no lots; reputation's drift 3%, spans ±60%), which change results only with the cut enabled.
## PL-M7c (heroin and cocaine)

- **Heroin and cocaine (brief `docs/tasks/PL-M7c-heroin-and-cocaine.md`)** on sim-core v0.5.0, unchanged:
  - **Data:** heroin and cocaine in `products.yaml` and `markets.yaml` (RAND's series, heroin's eroded by fentanyl's rising share from 2013); the `opium_poppy` plant input and the `sierra_opium_era` family; inbound lanes in `routes.yaml`; the `imports` balance section; agency priorities as independent levels (Reece, decision 3); rivals' product mixes; the 2010 heroin shock in `policy_shocks.yaml`.
  - **Heroin** is made at small and industrial labs in held producing-region plazas, with PL-M3b's machinery unchanged in kind.
  - **Cocaine imports:**
    - The `Imports` sub-state and a `progress.imports` phase, run after conflict and before production.
    - Three generated producers on stream row 41 `producer`, with hidden reliability and price factor.
    - Monthly offers and `buy_import` on an inbound lane to a port or crossing, with the toll paid to the plaza's holder.
    - Arrived lots are paid a month later, each bill whole or not at all, oldest first. Lateness raises the producer's price, and three late months stop its offers.
    - Lots delivered to a crossing wait there as import stock for the next route.
  - **Persistence and API:** schema v15 (`0015_imports`, after `0014_events`); `GET /imports`, landed-cost Explain, `buy_import`; `/supply-chain` marks cocaine imported.
  - **Front end:** the import node and producers panel on Supply chain, import stock on Sites, imports on Shipments; e2e `m7c.spec.ts`.
  - **Calibration:** `tests/imports_reference.py`. Cocaine is the largest line over 2006–2009 on seeds 1-10, 10/10. Fentanyl's revenue over heroin's rises from 2013 to 2014–2016 on 8 of the 9 seeds 1-10 that open fentanyl. Reece replaced the original heroin-share target (Decisions made 9 and 10).
- **Golden snapshots (seeds 1-3) and the state cache re-recorded.** The new `imports` sub-state joins the state. From month 0, rivals trade cocaine and heroin, and the agency carries five independent priority levels. Every game changes.
  - **Check before re-recording.** Seeds 1-3 were played for 120 months with no player, on the branch and on `main`, comparing every month's sub-state digests: first at 89b30f6, then again at cc47db1 (PL-M8) and at 44ff454 (PL-M8b part A) after each was merged in, before each re-recording on the merged tree.
    - With rivals and the agency enabled, `agency`, `rivals` and `supply` differ from month 0, and the rest follow from them.
    - With rivals and the agency disabled on both sides, only `supply` differs (the new products' markets and suppliers). Every other sub-state is identical in all 120 months, PL-M8's `events` and `event_notes` included.
- **Design pack:** the roadmap (PL-M7c's row, decision 3's amendment, milestone statuses) and spec section 6.1 copied again from their Claude docs. The spec copy also gains section 5.1's PL-M1a note, which the earlier copy lacked. The dossier gains section 6 from the brief's Appendix A. `test_design_pack.py` and `docs/README.md` carry the new sha256s.
- **Earlier milestones' tests:**
  - `test_books`' missed-pay test runs without rivals, whose tolls now cover a month's pay.
  - The supply and API tests cover five products.
  - `test_turn_order` lists `progress.imports`; `m3b.spec.ts` counts five market rows.
  - Practice saves try new seeds first: `pt-heat` (8, 10, 2, 5; after merging PL-M8b) and `pt-council` (21, 22, 2, 9). Seed 2, the PL-M7b pin, no longer reaches the council scene.

## PL-M8b part A (war and alliance events)

- **War and alliance events** on PL-M8's director, caps and validator, on sim-core v0.5.0, unchanged:
  - **Data:** a sixth category, `conflict` (`plaza/data/events/conflict.yaml`): `war_on_held_plaza` (critical, the fourth crisis), `war_opened`, `war_plaza_won`, `war_plaza_lost`, `truce_offered`, `war_exhaustion`, `alliance_formed` and `alliance_betrayed`. Every first choice is the cautious one. There are seven new `events.trigger` rows and `events.texts.war_loss_bands`, all placeholders tagged A.
  - **Triggers:** read from PL-M7b's report lines and the conflict sub-state, for the organisation's own wars only. A rival's war is read from the state, because its December council opens it without a report line.
  - **Effects:** `accept_truce`, `decline_truce`, `escalate_war` and `calm_war`, valueless and template-only, each one of PL-M7b's own actions on the event's war.
  - **Storyline and texts:** the `rival_rise` storyline's war ending (`rival_war`). Field reports carry each war's fronts and the organisation's losses as a band.
  - **Front end:** answering an event refreshes the war screens.
- **Golden snapshots (seeds 1-2) and the state cache re-recorded** because war events now fire. The equivalence check passed first: with `events.enabled: false`, seeds 1-3 at months 0, 11, 59 and 119 give the same sub-states and balances as `main` at `cc47db1`.
- **`pt-heat` re-pinned from seed 5 to seed 2.** Seed 2 reaches the position with war events; seed 5 no longer does. The CLI's 360-turn test passes `--auto-events`, since a run now meets a critical war event.

## PL-M8 (events and the LLM)

- **Events, storylines, texts and the validator** on sim-core v0.5.0, unchanged:
  - **Data:** the `events` balance section, `plaza/data/events/` (five categories, every template's first choice the cautious one), `storylines.yaml`, `texts.yaml`, the accounts `D5970_event_costs` and `D4300_event_income`. Every value is a placeholder tagged A; `template_cooldown_turns` 12 to 4 after the readings.
  - **State and phases:** the `events` and `event_notes` sub-states; `decisions.answers` (open events resolve to their first choice) and the `report.events` director on core row 6 `events`. A critical event (capture, crew split, removal vote) blocks Continue.
  - **Storylines:** investigation, informant suspicion, succession and a rival's rise, each ending in an offline template the engine chooses from state.
  - **LLM:** the event service writes words after the turn commits, with the template adapter by default; the validator (PL-0008) and the red-team fixtures; prompts carry shown values only; the budget meter records every call.
  - **Persistence, API and front end:** schema v14 (`0014_events`, after `0013_conflict`); the Inbox, answer, texts, storylines and events-history endpoints; Continue answers 409 while a critical event waits; CLI `inbox`, `answer` and `advance --auto-events`; the Inbox screen, the critical banner, History's Events and Reports tabs, the Overview's inbox card; the navigation scrolls; new e2e spec `m8.spec.ts`.
- **Golden snapshots (seeds 1-3) and the state cache re-recorded** because events now run every month. The equivalence check passed first: with `events.enabled: false`, seeds 1-3 at months 0, 11, 59 and 119 give the same sub-states (all but `events` and `event_notes`) and balances as `main` at `89b30f6`.

## PL-M7b (conflict)

- **Wars, truces and alliances (sub-tasks 15-25)** on sim-core v0.5.0, unchanged:
  - **Data:** the `conflict` balance section and the `D5960_conflict` account. Every value is a placeholder tagged A. The brief's Decisions made lists the ones changed after the readings: `conflict.ai.contest_need` 0.6 to 1.0, and `conflict.agency` 500/1,500 to 250/750.
  - **State and phase:**
    - The `conflict` sub-state holds wars, alliances, betrayals, truces and offers.
    - A `progress.conflict` phase runs after rivals. Each war's month draws on PL-0009's `war` stream (30), keyed by war, so one war's draws never move another's.
    - Strength comes from revealed midpoints, with the intelligence multiplier. The shift goes through a new `war_shift` effect, and plazas change hands at control 0.
    - Costs post to `D5960_conflict`. Losses go through `member_loss` and PL-M1b's `lose_member`. Heat, press and local loyalty follow intensity.
    - Wars end by truce, exhaustion, collapse, the agency's pressure, or every plaza decided.
    - Alliances carry betrayal. Breaking one is a council motion, `break_alliance`.
  - **Rivals and the agency:**
    - Rivals contest and ally in December, through their councils.
    - A rival's war heat rolls up as the player's organisation heat does.
    - The agency's target table has a `war` term.
  - **Views, persistence and API:**
    - Schema v13 (`0013_conflict`).
    - The wars, war, Explain (strength, shift) and alliances endpoints.
    - Six actions: intensity, spending, truce, answer, propose and break alliance.
    - The map's `can_attack`.
  - **Front end:**
    - The war page, the Wars table and card, and Explain drawers.
    - Wars and alliances on the Territory map, where "Open a war" sends a unit.
    - Alliances on Rivals; propose an alliance on a rival's page.
    - New e2e spec `m7b.spec.ts`.
  - **Calibration:** `tests/rivals_reference.py` reads the passive and warlord reference players. Passive: 9/10 lose a plaza by year 6. Warlord: 10/10 end the all-out war by their own rule.
  - **The 1.0 report:** `docs/reports/PL-M7-core-interfaces.md`.
- **Golden snapshots (seeds 1-3) and the state cache re-recorded.** The new sub-state joins the state, and wars, losses, costs and the agency's war term change every game.
  - **Check before re-recording.** Seeds 1-3 were played for 360 months through the save with `conflict.enabled: false`. Every month's entries and log matched PL-M7a's recording, and so did every December's balances, KPIs and sub-state digests except `agency`. With the stored target rows' new zero `war` term removed, the `agency` digest matched too.
- **Earlier milestones' tests:**
  - The save's cash identity subtracts war costs.
  - PL-M4's 360-month books play runs on conflict-disabled data: its fronts stand in a home plaza that a war may now take.
  - Practice save `pt-council` is re-pinned to seed 2.

## PL-M7a (rival organisations)

- **Rival organisations (sub-tasks 1-14)** on sim-core v0.5.0, unchanged:
  - **Data:** `rivals.yaml` and the `rivals` balance section. Every value is a placeholder tagged A; the brief's Decisions made lists the ones changed after the readings.
  - **State and phase:** the `rivals` sub-state. Five rivals are generated at New game, with names, a leader and council, pools, products, sites, routes, both books and plazas. The rivals phase runs each month on PL-0009's reserved stream `rival_org` (29), and the holdings run through `run_areas` on the same stream. Generation uses `org_gen` (34) and poaching `poach` (19). No stream is added. December brings the utility AI, World news and History.
  - **Rivals and the player:**
    - Rivals' supply shares market demand with the player's.
    - Tolls are paid both ways.
    - Rivals poach the player's members (stream `poach`).
    - Rivals inform on organisations whose heat is in band 2 or above.
    - PL-M6's splinters become rivals.
    - The agency targets rivals too (case kind `rival`). Those cases share its capacity and are World news only.
  - **Views, persistence and API:**
    - Schema v12 (`0012_rivals`).
    - The Rivals, rival, World news and History endpoints.
    - The map's holder and claimant, and rivals' share on Markets.
    - `plaza inspect` prints the rivals.
  - **Front end:** the Rivals, rival page, World news and History screens. Rivals appear on the Territory map and in the command palette. New e2e spec `m7a.spec.ts`.
- **Golden snapshots (seeds 1-3) and the state cache re-recorded.** The new sub-state joins the state, and rivals act in every game: they share markets, hold plazas, pay tolls and draw the agency's attention.
  - **Check before re-recording.** Seeds 1-3 were played for 120 months on `main` (`51d3e0a`) and on this branch with `rivals.enabled: false`. Every sub-state, the ledger balances and the log had identical digests on all three seeds.
- **Fix before merge: a rival council's motion counter.** `council_agrees` returns the state with `next_motion_id` advanced. Before this, it was advanced on a copy and dropped, so the stored counter never moved. Draws did not collide: the ballot noise is keyed by turn and figure as well. The golden snapshots and the state cache were re-recorded again for it, in the same milestone. Results with rivals off are unchanged.
- **Earlier milestones' tests (integration):**
  - The sub-state, bridge and map-key lists are extended.
  - Payroll and stake readings count the player only.
  - The save's cash identity adds tolls received.
  - The council's forced-plaza helper clears rival holdings.
  - The agency reference skips rivals' cases.
  - PL-M5b's API action test picks the first suspect still active, not one serving notice.
  - PL-M3a's e2e map test counts rival-held plazas among the 23 not held by the player.
  - The recruitment property test accepts `campaign_complete` at 360 turns.
  - PL-M3c's named-shipment calibration is measured with rivals disabled as well as the agency (Reece's decision; brief decision 18). Its readings are `main`'s exactly.
- **Turn-time load player** (`tests/load.py`, PL-M3a.1) claims only plazas no rival holds or claims, as its docstring says (unaligned). Its January claim on a rival's plaza was refused, and the refusal dropped the save's kept state. The next turn then paid a cold read: 1.54 s, against the 500 ms gate. After the fix, `make check-timing` reads year 30 at 114-133 ms a month with five rivals.

## PL-M5c (playtest readiness)

- **Part 1, the council fixes** (PL-M5b follow-ups a and c) on sim-core v0.5.0, unchanged:
  - **The player's person.** `structure.player_person` (the chart's root, the successor after a capture) replaces `LEADER_ID` in every council module, the council view, holder standing, votes, deposition and splits, and in the recruitment pitch's fallback (Reece's question 2). After a capture, then a deposition, the successor now plays on as the home plaza's holder; on `main` the captured founder's id was seated instead.
  - **The person convicted.** `leader_lost` takes the person actually convicted. The player convicted while a deposed holder ends the game as `player_captured`; the council's leader stays (Reece's question 1). The Council screen and the log say so.
  - **Expulsion is a loss.** `council.LOSS_REASONS` gains `expelled`, so an expelled member counts in the holder's plaza that month and in the 12-month losses term.
  - **Tests:** five unit tests and a source guard (`test_council.py`), and a property test (after any capture, nothing on the council names the captured person; it finds `main`'s defect at `[capture, depose]`).
  - **Recruitment's property test** stops when the game ends, as PL-M5b's member-bounds test does, and then checks that the end was a capture with no successor. On `main` it raised `GameOverError` on random examples (seeds 242 and 854 reproduce it there).
- **Golden snapshots (seeds 1-3) and the state cache unchanged**, not re-recorded: no golden or cached game reaches a capture or an expulsion.
- **Part 2, practice saves.** `tools/practice_save.py <scenario> <name>` (and `make practice-saves`) plays a reference player through the real save path to one of five positions, `pt-start`, `pt-growth`, `pt-heat`, `pt-council` and `pt-captured`, and leaves an ordinary save; `docs/playtest.md` describes them with the launcher steps. The players are in `backend/tests/practice.py`. `pt-heat` stops at exactly one member who has truly turned (Reece, 2026-12-06), read from the hidden state and never printed.
- **Fix: shipment results kept sorted by id** (PL-M3c's logistics; PL-M5a's `named_this_month` now reads every result of the month). A consignment that leaves and lands within a month was appended after older ones, so the kept state's digest differed from the save read back (found by `pt-heat` under the cache check). No result changes. Golden snapshots and the state cache unchanged, not re-recorded.

## PL-M5b (the agency and cases)

- **The agency and cases (sub-tasks 1-14)** on sim-core v0.5.0, unchanged:
  - **Data:** the `agency` balance section, every value a placeholder tagged A. The brief's decision 1 lists the placeholders changed after the readings. The dirty account `D5470_legal_costs`. `heat.feeds.informant_line_bp` moves from 6,000 to 2,000 (question 9).
  - **State and phase:** the `agency` and `enforcement` sub-states. The agency phase runs dated shocks and pressure, and in December the budget, research and the target table (row 25 `agency`). Cases run through five stages on `simcore.cases` (row 26 `case`). Their outcomes go through five new effect types (`raid_site`, `arrest`, `interdict_route`, `seize_assets`, `custody`). Seizure odds by route replace PL-M3c's flat rates. Informants (row 27 `informant`) feed cases and suspicion readings. The player's responses and the three suspect actions are immediate. A leader in custody counts at reduced influence and is succeeded on conviction. Heat feeds strain and morale.
  - **Views, persistence and API:** bands and ranges only, with intel never shown. Schema v11 (`0011_agency`). The Agency, cases and Explain endpoints, suspicion on Person, and case counts on the Overview. `plaza inspect` prints the agency.
  - **Front end:** the Investigations and Agency screens, Person's suspicion range and actions, the Overview's Cases card, and e2e `m5b.spec.ts`.
- **Golden snapshots (seeds 1-3) and the state cache re-recorded.** The two new sub-states join the state, and the agency acts in every game: it opens cases, sets seizure odds, recruits informants and feeds people.
  - **Check before re-recording.** Seeds 1-3 were played for 120 months on `main` (`0466e9c`) and on this branch, with `agency.enabled: false` and the informant line back at 6,000. Every sub-state of `main` and the ledger balances had identical digests on all three seeds.
- **Earlier milestones' tests:**
  - PL-M3c's two flow tests read the route's seized rate.
  - The state registry list gains `agency` and `enforcement`.
  - The member-bounds property test and PL-M3c's logistics reference stop when a game ends, its leader captured with no successor (brief decisions 14-16).
  - PL-M3c's named-shipment calibration and its e2e fixture run with the agency disabled (Reece's decision; brief decisions 17-18). The calibration's readings are `main`'s exactly.
- **Fix after merge (`m6.spec.ts`, a turn refused as busy).** `main`'s first `e2e` failed: Continue got `409 save_busy`. The save layer's cache warm (`_keep_open`) read the whole save while holding the write lock, after a checkpoint had changed the file's stamp. It now reads without the lock and keeps the result only if the stamp is unchanged. `m6.spec.ts` and `m5a.spec.ts` wait on the turn's own response and require it to succeed (brief decision 19). No game change.
- **Fix after merge (`m6.spec.ts`, a lieutenant who deserts).** On about 4 random seeds in 100, on `main` as here, the spec's cell leader deserts before the claim is held. The spec now creates its game with seed 1 through the API (brief decision 20). No game change.

## PL-M5a (heat)

- **Heat (sub-tasks 1-13)** on sim-core v0.5.0, unchanged:
  - **Data:** the `heat` balance section, every value a placeholder tagged A. The brief's decision 7 lists five placeholders changed after the readings: site volume, the roll-up weights and the two feeds.
  - **State, effects and phase:** the `heat` sub-state holds a record for each member, site and open route, plus the press, each split by source. Plaza's first effect types are `add_heat`, `plaza_control` and `plaza_loyalty`, applied through one `EffectRegistry`. The heat phase decays each record, then adds site, route, crew, plaza, spending and attention sources and the press. It draws nothing, and row 24 `heat` stays reserved. Named seizures cost control and loyalty along their path. The feeds:
    - the council's heat term, by the organisation's band;
    - control pressure, by the plaza's band;
    - informant drift above the line, hidden.

    The `HeatRelief` hook and `HeatKpis` are added.
  - **Views, persistence and API:** Explain shows bands, trends and shares in 5% steps only, with no exact value. Schema v10 (`0010_heat`) adds `heat_meta`, `heat_record`, `heat_part` and `front.dirty_paid_cents`, and is written through the row sync. The Heat API serves the Overview's, map's and Person's bands. `plaza inspect` prints bands.
  - **Front end:** the Heat screen, the Overview card, the map's heat view and panels, Person's band, and e2e `m5a.spec.ts`.
  - `docs/reports/PL-M5a-effects.md`: notes on `Effect` for sim-core's 1.0 freeze.
- **Golden snapshots (seeds 1-3) and the state cache re-recorded.** The heat sub-state joins the state, `HeatKpis` enters every snapshot, and heat now feeds council confidence, control pressure and informant risk, so later months move.
  - **Check before re-recording.** Seeds 1-3 were played for 120 months on `main` (`d11fd8f`) and on this branch. Every feed was set to zero and every seizure effect turned off. Every other sub-state (books without the new `dirty_paid_cents`, cell levels, council, leadership, logistics, members, org, organisation, recruitment, save, supply, territory) and the ledger balances had identical digests on all three seeds.
  - **Why nothing else moves.** Heat draws on no stream, and it acts only through its feeds and seizure effects.
- **Fix after merge (`m5a.spec.ts`).** `main`'s first `e2e` failed. The spec expected the start site's trend to read rising after one month, but the game's seed is random. In the pure sim the start site's first month stays under the steady line on 38 of 200 seeds, and the route's on 17. The spec now expects rising or steady after one month, and rising after three months, where the route's year trend rises on all 200 seeds. No game change.

## PL-M6 (the council)

- **The council (sub-tasks 1-13)** on sim-core v0.5.0, unchanged:
  - **Data:** the `council` balance section (every value a placeholder tagged A), and the dirty accounts `D5450_holders_share`, `D5460_council_payments` and `D1400_holder_purse`.
  - **State, actions and phase:** the `council` sub-state; plaza holders appointed and removed by the player; at most nine seats by trailing earnings; tribute kept inside the dirty book; monthly confidence by PT-0007's rule, with heat as a zero hook for PL-M5. The November agenda and December's weighted vote, with predicted ranges, proposals and lobbying, use row 32 `council_vote`, keyed (motion, member). Deposition ends in survival, deposition (the player plays on as holder of the home plaza) or a split held as an unaligned splinter (the `council` alias of row 17). `leader_lost` is a succession hook with no caller. The control penalty applies beyond two plazas run directly.
  - **Views, persistence and API:** the council KPIs; Explain for confidence, tribute and each motion; schema v9 (`0009_council`, on PL-M3c's `0008_logistics`, bringing older saves forward without a draw); the Council API.
  - **Front end:** the Council screen, the Overview card, the Territory panel's holder controls, the Person line, and e2e `m6.spec.ts`.
- **Golden snapshots (seeds 1-3) and the state cache re-recorded.** The council sub-state joins the state and its seven KPIs enter every snapshot; the golden games appoint no holder, so the council phase posts nothing.
  - **Check before re-recording.** Seeds 1-3 were played for 120 months on `main` (`ee72451`) and on this branch. Every other sub-state (books, cell levels, leadership, members, org, organisation, recruitment, save, supply, territory), every non-zero ledger balance and every log line outside the council's were identical. Re-recorded again after merging PL-M3c (`main` at `7d31673`): over the golden seeds 1-3 to month 360, every sub-state but the new `council` (logistics included), every balance and every earlier KPI match `main`'s snapshots exactly; the council's seven KPIs are the only additions. The state cache's 18 digests change for the same reason.
  - **Why nothing else moves.** The phase draws only on its own streams, and only when a vote or a split is due, which needs a holder.
- Negative zero: a confidence term of -0.0 equals 0.0, but its encoding differs from the 0.0 a save reads back, so the kept state's digest differed from the save's. Every stored council term is normalised (`unsigned_zero`); `test_no_stored_term_is_a_negative_zero` keeps it so.
## PL-M3c (logistics)

- Logistics on sim-core v0.5.0 (taken with PL-M4's merge; no core change of its own):
  - **Data:** the route catalogue (nine routes along plaza edges in `routes.yaml`; no maritime or semi-submersible route in v1; air direct), the `logistics` balance section, and the account `D1050_cash_away`. PL-M3b's `supply.transit_cents_per_lot` is removed.
  - **State, actions and phases:** the `logistics` sub-state (open routes, consignments in transit, named results, market stock, the month's totals); the route actions (open, close, crew, load, cash); the logistics phase. Cargo leaves the home stock along each open route, paying haul and tolls. Flow loses a flat share, with no draw. A named shipment draws its outcome when it leaves (stream row 22 `shipment`) and resolves when due. Cash away from home comes back as its own shipment. Sales now sell only the stock that has reached a market, into `D1050_cash_away`.
  - **Views and persistence:** `LogisticsKpis` and `CashAwayKpi`; Explain on a route's cost, transit time, stored risk and capacity; schema v8 (`0008_logistics`, after PL-M4's `0007_books`; an older save opens the start route in its first month, with no draw), written through the row sync.
  - **API and front end:** the routes, route Explain and Shipments endpoints; routes on the map; the Shipments screen; routes drawn on the Territory map with a route panel; a Logistics card on the Overview; e2e `m3c.spec.ts`, with a fixture save built by `tests/e2e_fixture.py`.
- **Golden snapshots (seeds 1-3) and the state cache re-recorded.** Three things change every month: the logistics sub-state joins the state, haul, tolls, cash runs and losses enter the dirty book, and sales wait for lots to reach the market.
  - **Check before re-recording.** Seeds 1-3 were played for 120 months on `main` and on this branch, both with no player and with PL-M3a.1's load player.
    - Before PL-M4 (`main` at `2c0932f`): the members, recruitment, org, leadership, cell-level, territory and save sub-states were identical. Within `supply`, sites, suppliers, home stock and sell caps were identical. Only the market months moved: sales come a month later, net of the flat loss.
    - Re-recorded again after merging PL-M4 (`main` at `ee72451`), with the toll at 2% (Reece, 2026-12-05). With no player, every sub-state but `books` and `supply` is identical, and no pay is owed in 360 months. The `books` difference is dirty cash and what it launders. The load player falls behind on pay from month 24-26 (on `main`, from month 35-37), so its members diverge from then.
  - **Why other streams are unaffected.** Flow draws nothing. Named shipments draw only on row 22, keyed by shipment id.
- Named-shipment thresholds are calibrated by `tests/logistics_reference.py` and guarded nightly (`tests/integration/test_logistics_nightly.py`). `tests/load.py`'s player takes an optional headcount target, with an unchanged default.

## PL-M4 (two books)

- **Sub-task 1: sim-core v0.4.1 to v0.5.0** (`fb98e32`; the UI shell is unchanged between the tags). Desertion is written by the core (`HiringText.resign_reason="deserted"`; Plaza's rename step is gone); the sponsor check moved into `PlazaRecruiting.check_search` (`SearchRequest.actor_id`; PL-M1b's dispatcher check is gone); `starting_pay` makes no energy record at `energy_per_month` 0 (Plaza's strip is gone); no `WorkedHoursRule` (Plaza's hours are already area hours). Never-hired recruits retire `hiring.retire_after_months` (12, placeholder) months after leaving the pool (`retire_unhired`).
- **Golden snapshots (seeds 1-3) and the state cache unchanged, not re-recorded.** The golden and state-cache runs open no recruitment search, so no recruit exists to retire, and the other three moves change no result: both pass byte for byte on v0.5.0 with retirement on (and with it off). A re-record would have rewritten identical files. Retirement is covered by `test_never_hired_recruits_retire_after_the_balance_months`.
- **Two books (sub-tasks 2-16).** Fronts as clean-book businesses (five types in `front_types.yaml`, all fictions tagged A), one laundering bridge per type (`launder.<type>`, replacing PL-M0's unused `launder`), exposure and audits, theft of dirty cash above a floor (row 39 `theft`), generated financiers and loans (row 40 `financier`, turn -1), missed pay owed with a morale nudge, the leader's account in the clean book, the seizure hook (no caller until PL-M5), migration `0007_books` (schema v7), the Books API and screen with Explain on every number, the Overview's Books card and the Territory panel's fronts. Five accounts appended to `accounts.yaml`; `balance.yaml`'s `laundering` placeholder replaced by `books`.
- **Golden snapshots (seeds 1-3) and the state cache re-recorded.** The books sub-state joins the state (four financiers generated at New game), and the snapshot KPIs gain the books provider's. Before re-recording, seeds 1-3 were played 120 months on this branch and on sub-task 1's commit (`22f37ed`): every other sub-state and every ledger balance is identical, with theft off and with it on (no theft falls in those months). Over the golden runs, theft first takes dirty cash above the floor in month 131 (seed 1, $15,493.15), 203 (seed 2, $40,878.14) and 299 (seed 3, $20,435.93), as designed; nothing else moves.

## PL-M3a.1 (turn time)

- Turns and actions run from the save as this process last committed it (`plaza.db.live`: kept per save path and checked against the file's stamp; read once at `open_save`), and write only the current-state rows that changed (`plaza.db.rows`). The full rewrite is kept as the reference (`state_io.write_turn_full`, `write_people`). On PL-M3a decision 18's load (seed 1, 360 months, fsync on), the mean turn fell from 1,821 ms to 79 ms, and year 30's from 3,420 ms to 100 ms. No schema change, no sim-core change.
- **Golden snapshots (seeds 1-3) and the state cache unchanged, not re-recorded.** The golden seeds play through the new path, with `PLAZA_STATE_CACHE_CHECK=1` comparing the kept state with a cold read of the save every month. New equivalence tests compare every table with the full rewrite, month by month (`tests/integration/test_live_saves.py`). The raise-mid-turn and killed-process tests are unchanged.
- `make check-timing` (in `make check`, run alone): year 30 of decision 18's load, every month under 500 ms. `make nightly-timing` (in `make nightly`): the 360-month reading, mean under 250 ms.
- `tag-milestone` accepts a milestone id with digits after its letter (`pl-m3a1-done`), which it had refused after PR #9.

## PL-M3b (products and supply)

- Products and supply on sim-core v0.4.1 (no core change):
  - **Data:** the requires-graph (`precursors.yaml`, `reagent_categories.yaml`, `process_families.yaml`, `equipment_tiers.yaml`), product and market terms, the `supply` balance section, and the accounts `D5800_site_running` and `D5850_site_writeoffs`.
  - **State, actions and phases:** the `supply` sub-state (sites, generated suppliers with a hidden reliability, stock, market months, sell caps); the site actions; the production phase (stream rows 21 `production` and 31 `supplier`); the markets and sales phase (row 20 `market`) posting to the dirty book.
  - **Views and persistence:** `ProductionKpis`; Explain for output, quality and margin; site exposure (ADR PL-0013); schema v6 (`0006_supply`, bringing older saves forward without a draw) with a mapper that writes only changed rows.
  - **API and front end:** the supply chain, sites and markets API; the Supply chain, Sites and Markets screens; the map's site list and a Production card on the Overview; e2e `m3b.spec.ts`.
- **Golden snapshots (seeds 1-3) and the state cache re-recorded.** The supply sub-state joins the state, the start site's supply, running costs, sales and transit enter the dirty book each month, and the production KPIs enter every snapshot.
  - **Check before re-recording.** Seeds 1-3 were played for 120 months on `main` and on this branch with the start site removed. Every member, the org, leadership, cell levels, recruitment and territory sub-states, and every ledger balance, were identical; only the new production KPIs differed.
  - **Why other streams are unaffected.** Suppliers are drawn at turn -1, and production and demand on their own rows, so no earlier stream moves.
- `release_plaza` now refuses a plaza with a site (Reece's decision 10). PL-M3a's release test closes the start site first.

## PL-M3a (territory)

- Sub-task 1: sim-core pinned from v0.4.0 to v0.4.1 (`c974fdd`). 0.4.1 changes only sim-core's CI (SC-0018's downstream gate); its `ui/` and MANIFEST.json are byte-identical to v0.4.0's, so `frontend/src/core/` is not re-copied and `tools/check_ui.py` keeps the same manifest sha256 under the new tag. No result moves: golden snapshots and the state cache pass unchanged, not re-recorded.
- Territory (sub-tasks 2-12): the 24 plazas as live state (`plaza.sim.territory`, `territory_state`, `territory_actions`, `territory_views`): holder, control and local loyalty (0-100), tax level, contested status; claims on unaligned plazas next to a held one (Reece's amendment); the `territory` phase after `people` (stream row 23 `plaza`); plaza tax, upkeep and patronage in the dirty book (new accounts `D5600_plaza_upkeep`, `D5700_patronage`); the plazas as the people areas (familiarity); plaza exposure on the Organisation screen; Explain for control and yield; schema v5 (`0005_territory`, bringing older saves forward without a draw); the live map API, `GET /api/saves/{slug}/plazas/{id}/explain/{control|yield}`, the territory actions, `plaza inspect`'s plazas; the live Territory map and an Overview card; e2e `m3a.spec.ts`.
- **Golden snapshots (seeds 1-3) and the state cache re-recorded** because the territory sub-state joins the state, plaza tax enters the dirty book each month, and members now carry familiarity with the 24 plazas (drawn from sim-core's jumped sub-stream, so no earlier draw moves). Checked before re-recording, against `main` (`cb635b0`) over all 360 months of seeds 1-3 with members' hours held outside any area: every member's skills, personality, hidden traits, potential, strain, rank and role, every non-familiarity reveal record, every employment, the org, leadership, recruitment and cell-level digests, every ledger line other than the three territory accounts, and the payroll, members and coordination KPIs are identical. With hours in plazas (the shipped code), morale's hours term reads the hours worked instead of none (brief, Decisions made 3), so the recruitment digest moves from turn 0 and seed 2 keeps one more member from turn 65.
- Design pack: Reece's amendments of 2026-12-01 copied from the Claude docs, at Reece's instruction: ADR PL-0002 section 5 (the territory phase), PL-0003 section 6 (plaza upkeep and patronage), PL-0009 row 33's key, and spec sections 4.1 (the territory phase) and 9 (the amendment note). Only those passages changed; `test_design_pack.py` and `docs/README.md` carry the new sha256s. The ADR document's proposed PL-0012 is still not copied.

## PL-M2 (cells and structure)

- Sub-task 1: sim-core v0.4.0 taken from PL-M1b's upgrade commit (`66bcddb`, cherry-picked unchanged; the brief's sub-task 1 allows it), so the two lanes share one upgrade.
- The organisation's structure on `simcore.org` (sub-tasks 2-8): `org.yaml` (crews, cells, regions; compartment levels), `seats.yaml` (second-in-command, head of security, chief accountant, head of logistics), balance sections `org`, `compartments`, `seats` and `authority`; stream row 38 `seat_act`; the `org`, `leadership` and `cell_levels` sub-states; the structure's and seats' actions; span of control and manager quality (M_growth into the people phase); exposure and coordination (ADR PL-0013); seat holders acting under authority; the `coordination_bp` KPI.
- Delegated recruitment (sub-task 9): `open_plan` and `close_plan`; a crew or cell leader, or the second-in-command, works a plan each month through PL-M1b's recruitment (sim-core's `work_plans` over Plaza's `Delegation`), and hires join the plan's unit.
- Integration with PL-M1b (merged first): the structure's actions go through PL-M1b's dispatcher, action log and `POST /api/saves/{slug}/actions`; reorganisation nudges are added to PL-M1b's morale after each month (Reece's decision 6).
- Schema v4 (`0004_structure`): the structure and seats. The Organisation and seats API, the Organisation screen with the cell diagram and plans, Coordination on the Overview, and `plaza inspect`'s units and seats.
- **Golden snapshots (seeds 1-3) and the state cache re-recorded** because the structure joins the state and each member's supervisor now sets their growth multiplier (TST 13.5): the new `org`, `leadership` and `cell_levels` sub-states and the `coordination_bp` KPI enter every month, and the `members` digest moves with M_growth (the crew reports to the leader from turn 0). Checked before re-recording, against `main`'s recordings after PL-M1b: every December's balances and the dirty cash, clean cash, members and payroll KPIs are identical on all three seeds; only the `members`, `org`, `leadership` and `cell_levels` digests moved.

## PL-M1b (recruitment, pay and morale)

- Sub-task 1: sim-core upgraded from v0.3.0 to v0.4.0 (`94cb93d`, docs/adoption.md "0.4: Plaza"). The cash KPIs are a `LedgerKpiProvider` reading the closing balances (replacing PL-M0 decision 4's provider built inside the snapshot phase). The chart gives every book a prefix (`C` clean, `D` dirty) with `default_book="clean"`, so the chart itself refuses an account no prefix claims (replacing PL-M0 decision 5's guard); `check_declared` keeps only the accounts.yaml declaration check. `frontend/src/core/` re-copied from `ui/` at the tag (`toSaveSlug(name)`; `NewGameScreen.tsx` calls it unchanged) and `tools/check_ui.py` pins the new manifest. No result moves: golden snapshots and the state cache are unchanged, not re-recorded.
- Recruitment, pay and morale (sub-tasks 2-16) on `simcore.hiring`: regional pools with a sponsor who vouches, offers, monthly pay in dirty cash by role, rank and region (one dirty-book entry per region), morale with fairness and leadership terms, desertion (core row 11 as `desertion`), informant-risk drift when underpaid, promotion and role changes, the arrest and conflict hooks, the player's immediate actions with an action log, schema v3, the Recruitment API and screen, and a `payroll_cents` KPI.
- **Golden snapshots (seeds 1-3) and the state cache re-recorded** because payroll now spends dirty cash every month, the crew deserts over the years, and the new `recruitment` sub-state and `payroll_cents` KPI enter every month's snapshot and digest. Checked before re-recording: the `organisation` and `save` digests are unchanged; and at turns 12, 60 and 360 of seeds 1-3, every member still active has the same skills, personality, hidden traits other than informant risk, strain, rank and reveal ranges as on `main` (`06a8f65`), except three reveal records at turn 360, which narrow more slowly because the organisation's best judge of talent (the reveal's scout) had deserted.

## PL-M1a (members)

- Sub-task 1: sim-core upgraded from v0.1.0 to v0.3.0 (`520374d`, docs/adoption.md "0.2: Plaza" and "0.3: Plaza and Tech Startup Tycoon"). `frontend/src/core/` re-copied from `ui/` at the tag (ranges are `{lo, hi}`; no Plaza file used `attr.ts` or `byStrength`), and `tools/check_ui.py` pins the new manifest. No result moves: golden snapshots and the state cache are unchanged, not re-recorded.
- Members (sub-tasks 2-9): people data, stream row 37 `strain`, the leader and an eight-member starting crew on `simcore.people`, the monthly people phase (growth with learning, strain, the reveal), public member views, schema v2, the People and Person API and screens, and a `members` KPI.
- Design pack: Reece's amendments of 2026-11-30 copied from the Claude docs, at Reece's instruction: spec section 5.1 (stamina under Operations, judgement of talent under Leadership) and ADR PL-0009 (row 37 `strain`). Only those passages changed; `test_design_pack.py` and `docs/README.md` carry the new sha256s. The ADR doc's proposed PL-0012 (not accepted) is not copied.
- **Golden snapshots (seeds 1-3) and the state cache re-recorded** because people now exist: the new `members` sub-state and the `members` KPI enter every month's snapshot and state digest. Checked before re-recording: every month's balances, both cash KPIs and the `organisation` and `save` sub-state digests are identical to the PL-M0 recordings.

## PL-M0b (seed data and the territory map)

- The v1 world as validated data: `plazas.yaml` (24 plazas, 28 edges), `products.yaml`, `markets.yaml` (demand indexes 2006-2016), `routes.yaml`, `agencies.yaml` (one fictional agency) and `policy_shocks.yaml` (18 dated entries, each checked against its source), every value tagged S, D or A.
- `GET /api/saves/{slug}/map` and a read-only, keyboard-navigable Territory map screen.
- No simulation change: golden snapshots and the state cache unchanged.

## PL-M0 follow-up (2026-11-28)

- Content rules: the `lab-quantity` rule is removed at Reece's review of `terms.yaml`. Quantities are game numbers (balance-tuned fictions); the milestone reviewer still checks data files for real figures. The news-level fixture now carries quantities to keep them passing.

## PL-M0 (foundation)

- New repository on sim-core v0.1.0: the design pack copied into `docs/`, the content-rules guard, Plaza's stream table (20-36), the January 2006 calendar, the dirty and clean books with the laundering bridge, the twelve-phase turn, persistence (schema v1), the API and CLI, the LLM seam, the front-end shell and the launcher.
- Golden snapshots for seeds 1-3 (360 empty turns) and the state cache recorded for the first time.

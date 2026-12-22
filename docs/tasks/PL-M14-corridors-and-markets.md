# PL-M14: corridors and markets (brief)

Dec 22, 2026 · drafted by the PL-M14 session from Reece's instructions; **approved by Reece on 2026-12-22: the split and all eight defaults accepted**

**Goal:** the map grows from v1's 24 plazas to four corridors joined at ports and crossings (northern, Andean, Pacific, Caribbean), and from one market to four (US Southwest, US Midwest, US East, Europe). Each corridor has plazas, holders, agency presence and rivals. Cocaine's off-map producers become Andean organisations with territory. A corridor runs as a flow until the player holds a plaza there. Wars and alliances cross corridors. The Territory screen gains a corridor selector and a world view. Prices walk after 2025. **With no new corridor entered, v1 plays exactly as on `main` to December 2025.**

**ADRs:** PL-0015 (recorded in sub-task 1 from the v2 pack's text), PL-0004 (territory), PL-0008 (content rules, in full), PL-0002 (phase order), PL-0003 (two books), PL-0006 (the agency), PL-0009 (stream table), PL-0010 (conflict), PL-0019 (history); inherited SC-0002, SC-0008, SC-0011, SC-0020. **Design:** v2 pack §§2-4 and §6 questions 2-4 and 8 (the old PL-M15's remainder folds in here). **Research:** `docs/research/dossier-v2.md` §§1-4. **Core:** sim-core **v1.0.0**, unchanged. **Depends on:** PL-M11 and PL-M13, both merged. **Beside it:** PL-M12 and PL-M19.

## Proposed split

The work is 24 sub-tasks, past the limit of about 15, so it is proposed as two briefs' worth in this one file, built and merged in order:

| Part | Holds | Sub-tasks | Merge trailer |
| --- | --- | --- | --- |
| **PL-M14a, corridors and map** | the corridor model and flows; the Andean, Pacific and Caribbean corridors; producers with territory; new rivals; cross-corridor wars and alliances; the Territory screen | 1-13 | `Milestone-Tag: pl-m14a-done` |
| **PL-M14b, markets and Europe** | US Midwest, US East and Europe; stock, caps and cash by market; the European agency; the price walk; harm by market | 14-24 | `Milestone-Tag: pl-m14-done` |

After PL-M14a the game is complete but the Southwest is still the only market, so the Caribbean's one outlet is overland from the Gulf coast into the northern corridor.

## What the code does today, and what must change

Read at `main` `c3998ba`. These are the places where adding plazas or markets would move v1 or give a wrong answer.

| Today | Risk | Answer |
| --- | --- | --- |
| `rivals_gen._generate_one` picks homes from every Mexican plaza far enough from the start, and draws one uniform per catalogue route | new Mexican ports change v1's rivals and their routes | generation for rivals 0-4 reads the northern corridor's plazas and routes 1-9 only |
| `rivals_ai.expand_target` and `contest_target` read map adjacency | v1's rivals walk into the new corridors | they read the **live map**: the northern corridor plus entered corridors |
| `assign_unit` needs a held plaza next to the claim | none: this is how a corridor is entered | unchanged; joins count as neighbours for the player |
| `PeopleTables.area_keys` is every plaza, one familiarity per member | 32 more values per member to generate, save and hash | new plazas are left out until their corridor is entered |
| `sales_month` loops over markets, but `sell_cap` is by product for the whole organisation, `first_market` is the only one rivals sell in, and `D1050_cash_away` does not say where cash is | several markets would share one cap and one cash balance, and have no rival supply | caps, rival offers and cash away by market (PL-M14b) |
| `agency_def` returns `agencies[0]`; `AgencyState` holds one agency | no second agency is possible | a new sub-state for the European agency; `AgencyState` is untouched |
| the three zones drive recruitment, units, fronts and product sites | a new producing region would allow heroin sites in the Andes | product sites stay in the northern corridor (question 4) |
| rivals ally only while at war, only with rivals, and never approach the player | the old PL-M15's "rival alliances' politics" is unbuilt | sub-task 9 |

The engine and API read `data.plazas.plazas` in 48 places. Most look up one plaza by id and are safe. Sub-task 2 classes each one.

## The model

### 1. Corridors

- `corridors.yaml` declares seven regions: four of kind `corridor` and three of kind `market` (Midwest, East, Europe). The Southwest stays inside the northern corridor, as in v1. Every plaza has one `corridor`; v1's 24 are `northern`.
- An edge between two corridors is a **join**, either `sea` (port to port) or `land`. Edges inside a corridor are as in v1.
- New plazas are appended from id 25. Real geography at region, port and crossing level only:

| Corridor | Plazas (proposed; 32 new, 56 in all) | Joins to |
| --- | --- | --- |
| Andean (8), PL-M14a | Cauca and Nariño, Catatumbo, Buenaventura (port), Cartagena (port), Upper Huallaga, Apurímac-Ene valleys, Callao (port), Chapare | Pacific by sea; Caribbean by sea |
| Pacific (6), PL-M14a | Guayaquil (port), Puntarenas (port), Puerto Quetzal (port), Tecún Umán crossing, Lázaro Cárdenas (port), Manzanillo (port) | northern: Manzanillo to Mazatlán by sea; Europe by sea |
| Caribbean (6), PL-M14a | Colón (port), Puerto Cortés (port), Kingston (port), Santo Domingo (port), San Juan (port), Veracruz (port) | northern: Veracruz to Durango by land; US East and Europe by sea |
| US Midwest (3), PL-M14b | Kansas City, Chicago, Detroit | northern: Kansas City to Albuquerque by land; US East by land |
| US East (4), PL-M14b | Miami (port), Atlanta, Baltimore (port), New York (port) | Caribbean by sea; Midwest by land |
| Europe (5), PL-M14b | Algeciras (port), Antwerp (port), Rotterdam (port), Madrid, the Ruhr | Caribbean and Pacific by sea |

### 2. Three states: unentered, trading, entered

| State | When | What runs |
| --- | --- | --- |
| **Unentered** | the start | One flow record: each holder's share, a traffic index and toll and seizure levels. One small, fixed number of draws a month. No plaza, rival or member is simulated. |
| **Trading** | the player opens a route through it or ending in it | The flow, plus tolls paid to its holders and its agency's seizure odds on the player's shipments. As in v1, a market can be sold into without holding a plaza there. |
| **Entered** | the player's first claim there becomes a hold | Every plaza and rival runs as in v1. The step is one-way: losing the last plaza does not turn the corridor back into a flow. |

On entry the flow record becomes holdings deterministically: control and loyalty come from the shares, and no history is invented. The import lanes v1 already has (101-103) never count as trading, so buying cocaine as in v1 leaves v1 unchanged.

### 3. The Andean counterparties

- The three generated producers keep their ids, names, hidden values, memory and draws on row 41. Each gains Andean plazas in its own country and a holder's identity on the map.
- Until the Andean corridor is entered, territory changes nothing in an offer. After entry, a producer's lots scale with the cultivation districts it still holds. Relations with it move price and refusal through the existing memory.
- Attacking a producer ends its offers to the player. A producer with no plaza left is gone, and its supply passes to the others. The dossier's cultivation series (§3.1) moves supply by country after entry only.

### 4. Rivals, wars and alliances

- Ten new rivals: Andean 1, Pacific 2, Caribbean 2, Midwest 1, East 2, Europe 2. They are generated from `org_gen` keys from 2000, clear of 0-4 and of splinters at 1000+. They live in the new sub-state while their corridor is a flow, and join `Rivals` on entry.
- A war is fought plaza by plaza with v1's formula. New term: a side fighting outside the corridor of its home plaza has its committed strength multiplied by a **projection** factor, better across a join where it holds the port. Explain shows it.
- Rivals ally across corridors, and a rival may now offer the player an alliance (accept, refuse or let it lapse). An ally's plazas charge the player a reduced toll. These start only once a new corridor is entered.

### 5. Markets (PL-M14b)

- Four markets, each with its own demand series, prices, quality preference, saturation, rival supply, sell caps, brand reputation and harm index. The Southwest keeps every v1 value.
- US Midwest and East use the national indexes already in `markets.yaml` (the dossier has no regional split). Their shares of national demand are worked from census population shares, opened and cited in sub-task 15.
- Europe sells cannabis, cocaine and heroin. Its indexes come from the EU retail estimates for 2013, 2017 and 2021 (dossier §2.1), interpolated and tagged D. **2006-2012 has no source and is tagged A.** Years after 2021 are held or stepped, tagged A.
- Cash earned in a market stays there until a route from that market brings it home.

### 6. The European agency (PL-M14b)

- One fictional body, proposed as the **Continental Narcotics Office (CNO)**, with v1's four capabilities, priorities, budget and shock responses (the European entries PL-M13 already dated).
- It starts when the player first trades into or enters Europe. It pursues only European routes, sites, fronts and members posted there. Cases against the organisation and the leader stay with the FND.
- A case's agency is worked out from its target's place, so no field is added to v1's cases. Its December draws use row 25 with its own `agency_id`, as PL-0009 already allows.
- Everywhere else, the FND's **presence** is a level by corridor that scales seizure odds, moved by the dossier's yearly seizure series where one exists (§4.2) and tagged A elsewhere.

### 7. The price walk after 2025 (PL-M13's follow-up 1; PL-M14b)

- From January 2026, each market and product has a price factor that starts at 1. Each month it takes one draw on row 35 `price`, key `(market, product)`, pulls back toward 1, and is held between 0.7 and 1.3 (all [A]).
- It multiplies the reference price for the player and rivals alike, and Explain names it. Nothing is drawn before 2026. Producers' wholesale prices do not follow it.
- It applies to the Southwest too, so **every game changes from January 2026**, entered or not. PL-M13's 30-year rows are readings without bands, and are read again.

### 8. State, streams and saves

- New state goes in **new sub-states** (corridors, market extras, the European agency, prices). No field is added to an existing sub-state. That is what lets the equivalence test compare every v1 sub-state byte for byte.
- One new stream row, `corridor`, id **47**, key `(corridor_id,)`, for the flow's month. Rows 45 and 46 are left to PL-M12 and PL-M19. Every other draw uses an existing row and its existing key shape.
- One Alembic migration per part (next free is `0023`; whichever lane merges second renumbers its unmerged one). Saves from before PL-M14 gain unentered corridors at their next month.

## Out of scope

- Player-run cocaine production or cultivation, and any detail of it.
- Precursor eras and suppliers' scheduling (PL-M12); the legitimacy exit (PL-M19).
- Agencies beyond the FND and one for Europe; markets in Africa, Asia or Oceania; exchange rates (all money stays in one currency).
- Rivals buying influence reach (PL-M16 left it to "PL-M14 or later"), corridors as an automation area (PL-M17), and the rivals' violence series after 2010 (PL-M13's follow-up 2): follow-ups.
- Retuning any v1 key.

## Content rules (PL-0008)

Places are named at region, port and crossing level. Routes are v1's method categories with abstract stats. No concealment, vessel, container or port procedure is described. Holders, producers, rivals and both agencies are generated or fictional, and the names guard covers them. Real governments appear only in dated policy entries. New terms are listed for Reece's review at each merge, and no rule is weakened or marked as allowed.

## Sub-tasks (commit after each)

### PL-M14a: corridors and map

1. **ADR and timing spike.** Record `PL-0015-corridors.md` with its README row. On a throwaway branch of the load, time year 30 with 56 plazas and 18 organisations live. If it nears 500 ms, stop and report before building.
2. **The live map.** `corridor` on plazas, joins on edges, `corridors.yaml`, validators, and one function giving the live plazas. Class every read of the plaza list; filter rival generation, AI, area rules and familiarity. No new plaza yet: every digest equals `main`.
3. **The corridor sub-state**, its save tables, migration and data dictionary.
4. **The data:** 20 plazas, their edges and joins, holders, presence and routes, each tagged.
5. **The flow month** on row 47, with its fixed draw count.
6. **Trading:** routes through flow corridors, using v1's maritime and semi-submersible methods; tolls and seizure odds.
7. **Entry:** the first hold turns a flow into plazas and rivals; familiarity, recruitment and front eligibility follow.
8. **Rivals** of the three corridors, and the Andean counterparties with territory.
9. **Wars and alliances across corridors:** projection, offers to the player, allied tolls.
10. **Presence and heat** by corridor for the FND.
11. **API and the Territory screen:** a corridor selector; a world view with one node per corridor (state, your share, top holder, traffic, wars) and the joins between them; keyboard use as on v1's map; flow figures marked as estimates.
12. **CLI, practice save, events and news wording** for new places.
13. **Verify and merge PL-M14a** (below).

### PL-M14b: markets and Europe

14. **Markets in the engine:** stock, caps, rival supply and cash away by market, with the Southwest unchanged.
15. **The data:** 12 plazas, routes, three markets, and demand series with sources.
16. **Selling in several markets:** saturation, preference, reputation and harm by market.
17. **Cash home** from each market.
18. **Rivals** of the three market regions.
19. **The European agency:** state, month, December table, cases and seizures.
20. **The price walk.**
21. **Markets, Agency, Shipments and Supply screens:** a market selector, two agencies, the walk in Explain.
22. **Balance players:** a `corridors` strategy that enters the Pacific and Andean corridors, and an `exporter` that sells into Europe. New rows only, in `docs/balance-targets.md`.
23. **Calibration:** 11 and 30 years, before and after.
24. **Verify and merge PL-M14b.**

## Running beside PL-M12 and PL-M19

- Neither lane has pushed a branch as of this draft. This one stays out of precursors, suppliers, process families and `supplier` draws (PL-M12), and out of fronts, lawful businesses, scoring and endings (PL-M19).
- Shared files (`streams.py`, `state.py`, `turn.py`, `balance.yaml`, `CHANGELOG.md`, the data dictionary, the task list) take appended lines only.
- The likeliest conflict is `supply.py`: PL-M12 owns its production half, and PL-M14b changes only `sales_month` and `price_terms`.
- `main` is merged in by merge commit before each part's pull request, and the readings are taken again after it.

## Acceptance criteria

**Both parts**
- [x] **Unentered means unchanged.** With no new corridor entered or traded in, every v1 sub-state, ledger balance and log line equals `main`'s: 360 months for the empty game (seeds 1-3) and `cautious` (seed 1), and the five strategies on seeds 1-3 nightly. PL-M14b runs this with the price walk switched off, and to December 2025 with it on.
- [x] `v1_window.json`'s sub-state digests do not move. Its whole-state digest moves only because sub-states were added, and is re-recorded once per part with that reason.
- [x] Every v1 target in `docs/balance-targets.md` keeps its verdict on seeds 1-40.
- [x] **Year 30 is under 500 ms every month with every corridor entered**, run alone on a load that plays all 360 months. The existing timing tests still pass.
- [x] No hidden value (a producer's reliability and base price, a flow's true shares, either agency's budget and odds) reaches the API or a prompt.
- [x] `make check` and `make e2e` pass; CI's `check`, `e2e` and `determinism` are green; the content-rules guard passes unweakened.

**PL-M14a**
- [x] A test enters each of the three corridors by claim and by war, and reloads the save on both sides of the entry.
- [x] An unentered corridor draws the same number of values every month, whatever happens elsewhere.
- [x] Producers' offers are identical to `main` until the Andean corridor is entered, and fall when a producer loses territory.
- [x] A war between organisations of two corridors opens, shifts control and ends; an alliance offer to the player can be accepted, refused and left to lapse.
- [x] The corridor selector and world view work by keyboard and are covered by an e2e test.

**PL-M14a's reading of the "both parts" criteria** (before PL-M14b):
- Unentered means unchanged: `tests/unit/test_no_reach.py`, the record taken on `main` untouched; the empty game on seeds 1-3, `cautious` on seed 1, and the five strategies on seeds 1-3 nightly, all 360 months.
- `v1_window.json`: only the new sub-state and the whole-state digests moved.
- v1 targets: every verdict and reading unchanged on seeds 1-40 (`docs/balance-targets.md`, "Not moved at PL-M14a").
- Year 30 with every corridor entered: mean 197 ms, max 255 ms, run alone.
- Hidden values: `tests/integration/test_api_corridors.py`.

**PL-M14b**
- [x] One organisation sells in all four markets in one month, with separate stock, caps, prices and cash, and the books balance (a Hypothesis property).
- [x] The European agency never opens a case outside Europe, and draws nothing until it starts.
- [x] The price walk draws nothing before January 2026, stays in its bounds and repeats by seed.

**PL-M14b's reading of the criteria**
- Unentered means unchanged: `tests/unit/test_no_reach.py` with the walk off for 360 months, and to December 2025 with it on (`test_the_price_walk_changes_nothing_before_2026`); the five strategies on seeds 1-3 with the nightly marker.
- `v1_window.json`: only `abroad` (new), `corridors` (three more unentered regions) and the whole-state digests moved.
- v1 targets: every verdict and reading unchanged on seeds 1-40 (`docs/balance-targets.md`, "Moved at PL-M14b"; the 30-year report is `docs/reports/PL-M14-readings.md`).
- Year 30 with every region, all four markets and the CNO live: 56 plazas and 18 rivals, mean 314 ms, max 388 ms, run alone. This load now plays seed 1 (decision 21).
- Hidden values: `tests/integration/test_api_abroad.py` and `test_api_corridors.py`.
- Four markets in one month, the CNO's reach and the walk's bounds: `tests/unit/test_abroad.py`.

## Manual check (Reece)

- **After PL-M14a:** from the practice save, take Manzanillo from Mazatlán, watch the Pacific corridor turn from an estimate into plazas, then return to the world view.
- **After PL-M14b:** open a route to Antwerp, sell cocaine there, bring the cash home, and read the CNO beside the FND on the Agency screen.

## Questions for Reece (each with a proposed default)

1. **The split.** *Default:* two parts in the order above, tagged `pl-m14a-done` and then `pl-m14-done`. *Alternative:* one merge at the end, with a much larger review.
2. **Entry is one-way.** *Default:* a corridor stays live after the player's last plaza there is lost, so its rivals and wars carry on. *Alternative:* it returns to a flow after a year without a plaza, which is cheaper to run but discards its rivals' state.
3. **Selling without holding.** *Default:* the player may trade through or into a corridor before holding a plaza there, paying tolls, as v1 allows in the Southwest. *Alternative:* a market opens only once a plaza is held in it, which makes Europe a late goal.
4. **What an Andean plaza gives the player.** *Default:* its tax yield, toll-free passage and leverage over the producers; cocaine is still bought, never made. *Alternative:* a captured cultivation district also gives the player a monthly share of cocaine lots at the producer's cost. This rewards conquest more, and needs its own balance work.
5. **US Midwest and East.** *Default:* two markets, as PL-0015 lists them. *Alternative:* one combined market, which saves one region and about three plazas.
6. **The price walk's reach.** *Default:* every market, the Southwest included, from January 2026, so 30-year readings move in every game. *Alternative:* only the new markets, which keeps every existing reading and leaves the Southwest's price flat.
7. **The European agency's name.** *Default:* Continental Narcotics Office (CNO), checked against real bodies before it is pinned. *Alternative:* a name from Reece.
8. **Balance targets.** *Default:* the two new players give readings only, and PL-M20 sets their bands. *Alternative:* set one band now, for example that `exporter` survives to December 2016 on at least 20 of 40 seeds.

## Notes for the session

- Every number marked proposed or [A] is a balance-tuned fiction.
- Targets are judged on seeds 1-40 under Partner Track's rules (its CLAUDE.md §12, by analogy). A real regression on a v1 target stops the work and comes to Reece.
- The plaza list, joins and rival counts may change slightly in sub-tasks 4 and 15 if a validator or the timing spike requires it. Each change is recorded below.

## Decisions made

1. **Approval (Reece, 2026-12-22).** The brief is approved with every default of questions 1-8, the split into PL-M14a and PL-M14b included.
2. **Timing spike (sub-task 1).** On a throwaway worktree, the timing load (seed 7) was switched in December 2033 (turn 330) to a map of 56 plazas with 18 rivals holding 33 plazas, and 2035 was played through the save. Fastest of 3 a month: mean 161 ms, max 214 ms with members' familiarity kept at 24 plazas; mean 174 ms, max 246 ms at all 56 (other tests were running beside this one, so it is an upper reading). `main` reads mean 138 ms, max 248 ms. The 500 ms gate leaves room, so the build went ahead. Eight whole campaigns on the larger map (seeds 1-8) all ended before 2035, which is why the load switches late.
3. **A region is entered at the player's first claim or attack there**, not when the claim becomes a hold (the brief's section 2, table). A claim is worked for months against the region's plazas and rivals, and an attack is a war with a rival, so both need the region live from the start. Entry is still one-way.

4. **Joins by land.** Two of the six joins run by land: Manzanillo-Mazatlán and Veracruz-Durango. A crew claims only next to a plaza the organisation holds, so with sea joins alone the player could never reach the Pacific or the Caribbean from v1's map. The four others are the maritime and air lanes.
5. **Routes.** The new routes 10 (Pacific coast road) and 11 (Gulf to Juárez) are overland. Maritime and semi-submersible categories serve the import lanes 104-106, as in v1.
6. **Traffic income.** Rival organisations outside the northern corridor earn a monthly income from their region's traffic, since they sell nothing in v1's market. The player earns none from holding a plaza there: tax, toll-free passage and leverage only (question 4's default).
7. **Product sites stay in the northern corridor.** A plaza elsewhere takes no site, so cocaine is always bought, never made.
8. **Presence.** Agency presence in the maritime regions moves by half of the yearly change in Coast Guard removals (dossier section 4.2); the Andean cultivation index follows section 3.1.
9. **Allied tolls** are cut only in a region that has been entered. A flow's holders are estimates, with no organisation to ally with.
10. **Producers choose their ground first at entry**, so a regional holder's draw can never leave a producer without its cultivation districts.
11. **Alliance offers to the player** come each January, from any active rival on good terms, once a region has been entered, on row 47 (key 0). None is drawn before an entry, so v1's draws do not move.
12. **Unentered regions in the world view** show ten-point ranges for shares and words for traffic and presence. The true figures are served nowhere.


**PL-M14b**

13. **When a market opens.** With the player's first open route into it, or the first claim or attack in its region; never by itself, and for good. Until then it has no supply, sale or draw.
14. **The background seller.** The part of an export market's demand no organisation in the game serves is met by a seller with id 0: no name, no reputation, never shown. The player and entered rivals take share from it.
15. **Whose case it is.** The CNO's targets are plazas, sites and rivals in Europe, and routes that end there. Organisation-level cases, every other target and the generated world entries stay the FND's; the CNO answers only its own three dated European shocks. The informant and influence rules keep reading the FND's capability levels, and harm moves the FND's priorities only. The CNO draws on the FND's stream rows with key 2, so the FND's draws do not move.
16. **Cash routes from abroad carry ten times v1's** (`abroad.cash_capacity_bp` 100,000). At v1's capacity a cash run brings home at most $15,000 a month at full crew, and the exporter's sales in Europe piled up there ($2.5 to $5.5 million on seeds 1-3 by December 2016); at ten times, $0.07 to $1.6 million on seeds 1-4. v1's own routes are untouched.
17. **The price walk's shape.** Each month a factor moves by at most 2.5 points either way, closes 3% of its gap to 1, and stays in 70%-130% (`abroad.price_walk`).
18. **No Supply screen change** (sub-task 21): that screen shows supplies, not markets, so it has nothing a market selector could choose.
19. **The balance players** (sub-task 22). `corridors` is the importer with one crew sent plaza by plaza toward Manzanillo, Guayaquil and Callao. Without war spending, no version of it (importer, warlord, growth or cautious base; crews of 6 to 40; agency on or off) entered a region in more than 1 of 8 games by December 2016; with a sixth of its cash a month spent on its wars it enters the Pacific in 3 of 8. `exporter` is the importer landing its cocaine at Santo Domingo and shipping it to Algeciras. Both are played by `make calibrate-30` only.
20. **Names of far places.** War, council and cargo lines looked a plaza up in v1's map alone, so a place beyond it read as a number or "a plaza". They now read the whole map.
21. **The corridors timing load plays seed 1.** With all six other regions, the markets and the CNO live from January 2026, seed 7's load ends on turn 351, before year 30 is over. Of seeds 1-20, 1, 5, 9, 12 and 19 play all 360 months; the lowest is used, as PL-M13 chose seed 7.

## Follow-ups

1. **The nightly calibration job runs out of time.** Its limit is 45 minutes; `main`'s scheduled run of 2026-12-21 was cancelled at it, as was this branch's. It needs shards or a faster runner (a CI task, not this milestone's).
2. **`check` is near its 30-minute limit** on a slow runner (one push run passed it). Sharing the timing tests' campaign helped; a split job, as Tech Startup Tycoon has, would settle it.
3. **For PL-M20:** entering a region by force is slow for a scripted player (decision 19). If T-M14-1 stays low, the levers are the war rules' (`conflict`), not this milestone's keys.

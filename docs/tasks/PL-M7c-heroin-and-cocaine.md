# PL-M7c: Heroin and cocaine (brief)

Dec 9, 2026 · drafted by the PL-M7c session from Reece's instructions of 2026-12-09; **approved by Reece on 2026-12-09: all fourteen defaults accepted, with clarifications to questions 1 and 10 (below)**

**Goal:** v1 carries five products (roadmap decision 3 and spec §6.1, both amended 2026-12-08). **Heroin** is produced in the v1 map: the producing region's second plant-based line. Its sites stand in held producing-region plazas, it requires a plant input grown in the producing region and two reagent categories, and it has one process family as a named era. Its demand follows the dossier and erodes from 2013 as fentanyl displaces it. **Cocaine** is v1's first **imported** product. Generated producers off the map offer wholesale lots each month, with a price, a lot size, a quality tier and a hidden reliability. The player buys a lot for delivery to a port or crossing plaza that it holds or pays a toll through. The delivery is a consignment on PL-M3c's shipment machinery, with the same outcomes and PL-M5b's seizure odds. On arrival the player owes the price, and a producer remembers late payment (TST's contracts pattern). From there cocaine is moved and sold like any product. Its demand follows the dossier: the largest US market in 2006, falling to 2013. The agency gives both products a priority with dated shifts, and rivals trade both, each rival's mix set by data. Supply chain, Markets and Sites show both products, and the Supply chain screen carries the import purchase with Explain on landed cost.

**ADRs:** PL-0008 (content rules, in full), PL-0003 (imports, payables and losses in the dirty book), PL-0002 §2-3 (consignments resolve across months; named or flow), PL-0004 §2 (holding a plaza waives its toll), PL-0006 (priorities and dated shocks), PL-0009 (rows 20 `market`, 21 `production`, 22 `shipment`, 31 `supplier`; one new row, question 6), PL-0013 (exposure for a new site); `sim-core` SC-0002, SC-0003, SC-0004, SC-0008, SC-0011 · **Spec:** §6.1 (as amended 2026-12-08), §6.2, §7.1-7.4 (suppliers with contracts and memory; imports are traceable), §8.1-8.3, §10.1, §13.2, §17 · **Roadmap:** PL-M7c, lane B, added 2026-12-08 ("heroin as a produced product in the v1 map; cocaine as the first imported product, bought wholesale from off-map producers; dossier, demand, supply links, agency priorities"; depends on PL-M3c and PL-M5b; beside PL-M7b) · **Research:** dossier §1 (RAND gives both series), new §6 (this milestone) · **Earlier briefs:** PL-M3b (products, the supply graph, sites, suppliers), PL-M3c (shipments, stock by place, tolls), PL-M5b (agency priorities and responses, seizure odds), PL-M7a (in `PL-M7-rivals-and-conflict.md`: rivals' capacity by product, shared markets) · **Core:** `sim-core` v0.5.0, unchanged · **Depends on:** PL-M3c, PL-M5b, PL-M7a (all merged) · **Lane:** B, beside PL-M7b (conflict) and PL-M8 (events)

## Out of scope

Wars, contests and anything in PL-M7b's conflict code; events, templates, storylines and the LLM (PL-M8): every log line here is an inbox line as PL-M3b's are. A producing region for cocaine, more ports, Andean or Central American corridors and more consumer markets (PL-M14). Sit-downs and negotiated contract terms with producers (spec §11.4): terms are data. Producers' betrayal or retaliation for non-payment beyond price and refusal (a later milestone with PL-M8's events). Precursor control shocks for heroin and substitution races (PL-M12). Research that changes either product (PL-M11). Market tiers by product name ("brown", "white") beyond PL-M3b's four quality tiers (a follow-up). Brand reputation (PL-M3b follow-up). Prices after 2016 (indexes hold their 2016 value until PL-M13, PL-M3b question 5). Delegated buying (PL-M17). No stubs for any of these.

## Content rules for this milestone (PL-0008)

Every new data line, comment, prompt, test name, screen string and dossier line is under the guard (`tools/content_rules/`), run on each new file and string as it is written. Where a line trips it, the line is reworded; no allow marker and no change to `terms.yaml` is made. In addition:

- Both products appear by real name and, at most, market tier. Nothing anywhere says how either is made, refined, cut, packed or concealed.
- Heroin's supply is linked by "requires" only: one **plant input** node named as the UN Single Convention on Narcotic Drugs (1961) names the controlled plant, sourced from the producing region, and the **reagent categories** `bulk_solvents` and `controlled_reagents` (PL-M3b's generic categories). No reagent is named, no node is linked to another, and the player's own sites form no chain (no site's output is another site's input).
- Heroin's process family is a named era with modifiers, as PL-M3b's are: no step, condition, equipment or quantity.
- Cocaine has **no** supply graph on the map: its node is "Imported: off-map producers" with a source region (real geography only). The crop, its processing and any intermediate are not named.
- Producers are generated and fictional (PL-0008 §3; the real-organisation rule of PL-M7a applies to their names). An import lane is a method category from `routes.yaml` and a delivery plaza; how a lot travels or crosses is never described.
- Every price, lot size, capacity, rate and term is a balance-tuned fiction in abstract lots and cents, tagged A. A lot is a game unit, not a weight.
- The dossier uses public macro sources only (market-size estimates, death-rate series, cultivation estimates as published totals, policy timelines), every fact tagged S, D or A.
- The milestone's data review (PL-0008 §6) is Reece's manual check below.

## Sub-tasks (commit after each)

1. **Dossier, section 6** (question 1, as Reece clarified it). The new section is written as **Appendix A** of this brief, each fact tagged and sourced; Reece reviews it and adds it to the dossier's Claude doc, and it is copied into `docs/research/dossier-v1.md` at merge. Planned contents (the appendix records what was verified):
   - **Market size (S, already §1):** RAND's cocaine series (58 → 24, 2006–2016) and heroin series (31 → 43), with RAND's note that heroin estimates could not separate fentanyl.
   - **Supply geography (S, news level):** coca cultivation concentrated in Colombia, Peru and Bolivia (UNODC World Drug Report); most US-bound cocaine transits Mexico and Central America (US State Department INCSR); Colombian cultivation and US cocaine availability falling from about 2007 to 2013 and rising after 2014 (UNODC Colombia survey, DEA National Drug Threat Assessment); Mexico the leading source of US heroin in the 2010s, with US government estimates of Mexican opium poppy cultivation rising from 2013 to 2016 (DEA NDTA, ONDCP).
   - **The heroin-to-fentanyl shift (S and D):** CDC death rates involving heroin, 2010–2016, beside the synthetic-opioid series already in §2 (Data Brief 294); fentanyl displacing heroin in US markets from 2014 (DEA NDTA).
   - **Game indexes (D):** cocaine's index from RAND (100, 83, 67, 60, 53, 50, 47, 41, 41, 41, 41). Heroin's from RAND to 2013, then times (1 − erosion), where erosion is the rise in synthetic opioids' share of heroin-plus-synthetic deaths over its 2013 level (about 0, 8%, 16% and 29% for 2013–2016, so the index runs 129, 125, 111, 99 instead of 129, 135, 132, 139).
   - **Agency anchors (D/A):** a new dated shock, US deaths involving heroin rising each year from 2010 (CDC, S), and the priority shifts of sub-task 7.
2. **Product and market data.** Validated at load, cross-checked by `check_consistency`, linted, every value line tagged (the existing tag guard covers these files).
   - `products.yaml` appends **heroin** (id 4; kind `plant_based`; unlock 2006-01; margin high; bulk 1; heat 4; requires `bulk_solvents`, `controlled_reagents`; reference price $3,000 a lot; US Southwest quality preference 6,000; `site_kinds: [small_lab, industrial_lab]`; `zones: [producing_region]`) and **cocaine** (id 5; kind `plant_based`; `supply: imported`; unlock 2006-01; margin high; bulk 1; heat 3; requires nothing; reference price $2,500 a lot; quality preference 7,000). Existing products gain `supply: produced` by default (question 2). All numbers A.
   - `markets.yaml` appends both demand series with `spend_bn` (S), national index (D) and game index (D), `base_lots` (cocaine 2,700, heroin 1,200 a month at index 100: A, chosen so a month's demand by value stands near RAND's 2006 proportions against cannabis and methamphetamine) and `saturation_bp` (6,000 each, A).
   - `precursors.yaml` appends one node, `opium_poppy` ("Opium poppy"), `kind: plant_input`, `control_list: "UN Single Convention on Narcotic Drugs, 1961"` (S), `source_region: Sierra Madre Occidental` (A), cost, scheduling risk, tracking, no substitutes (question 3). Existing nodes gain `kind: precursor` by default.
   - `process_families.yaml` appends **Sierra opium era** (heroin; from 2006-01; accepts `opium_poppy`; cost 1.0; quality ceiling 8,000; heat 4; one news-level line).
   - `balance.yaml` (appended `imports` section): producer generation (count 3, price factor, lot size and reliability ranges), offers (lots per offer, quality range, months an offer stands), lanes (sub-task 4), payment terms (due months, late price step, refusal line, memory decay), rivals' import price, the reference player's terms. All A.
3. **Heroin as a produced product.** PL-M3b's machinery, unchanged in kind: `open_site` accepts heroin only in a held plaza of the producing region and only at the product's `site_kinds` (question 4); suppliers for `opium_poppy` are generated on row 31 at turn -1 (PL-M3b decision 1), with new supplier ids appended after the existing ones so no earlier supplier's draws move; saves from before this milestone gain them in their first month (`ensure_suppliers`). Production, quality, sales, Explain, heat by product profile, site exposure (PL-0013) and the agency's site candidates take heroin with no new rule.
4. **Producers and offers** (cocaine's new supply kind; questions 5-7).
   - A `producers` list on the `supply` sub-state: id, generated name (fictional parts in `names.yaml`, appended), source region (geography), lane keys, a hidden `reliability` (`hidden_field()`, SC-0008), a hidden base price factor, and **memory**: lots bought, lots delivered, months paid on time, months late, cents owed now, and the turn it last refused. Generated at turn -1 on the new `producer` row, key `(producer_id,)`. Saves from before this milestone gain them in their first month.
   - **Lanes** (data in `routes.yaml`, appended `import_lanes:`): each lane is a method category from the existing seven and a set of allowed delivery plazas. Proposed: *Pacific, maritime*, to Mazatlán (the map's only port); *Pacific, semi-submersible*, to Mazatlán; *overland from the south, cross-border trucking*, to the four crossings (Nogales, Agua Prieta, San Luis Río Colorado, Ciudad Juárez). A lane's ratings come from its method (capacity, transit months, stored risk), as a route's do. This gives the two maritime methods their first use.
   - **Offers:** each month, each producer draws one offer on its row whether or not the player buys (so draws never depend on play): lot size, price factor, quality, and whether it offers at all (it does not while its refusal holds). Offers stand for the month.
5. **Buying and delivery.**
   - Action `buy_import(producer_id, lane_key, plaza_id)`: refused if the producer has no offer this month or refuses the player, if the lane does not serve the plaza, if the plaza is not a port or crossing, or if an import from that producer is already in transit. No cash is taken at purchase.
   - The purchase creates a **consignment** of kind `import` on PL-M3c's machinery: id from `next_shipment_id`, the lane in place of a route, departure this month, due after the lane's transit months, named or flow by the stage's cargo threshold, the outcome drawn on row 22 at departure for a named one (same draw count and order), and PL-M5b's seizure rate from the lane's stored risk, the delivery plaza's heat band, interdiction and cocaine's priority. Flow loses that rate deterministically, as now.
   - **Toll:** a delivery plaza the player holds (uncontested) charges nothing; an unaligned one charges `toll_bp` of the lot's value at departure; a rival-held one charges its personality's toll, paid to that rival through PL-M7a's toll entries (question 8).
   - **Arrival:** the lots that arrive join an **import stock at the delivery plaza** (question 9). The price of the arrived lots is owed (debit `D5100_supply` with dimension `kind: import`, credit `D2000_owed_to_suppliers`, the chart's existing liability). Lots lost on the way are the producer's, paid for by no one (question 7).
   - **Settlement**, each month in the supply phase: each producer's amount owed past its due month is paid in full from `D1000_cash` if the dirty cash at home covers it, and otherwise not at all, counted as a late month in its memory. Late months raise the producer's next price factors by `late_price_bp` each (decaying), and at `refuse_late_months` it stops offering to the player until paid.
   - **Onward:** a route whose path passes a plaza holding import stock loads from that stock first, with haul, tolls and stored risk counted only from that plaza on (an integration edit in PL-M3c's departures). Cocaine then reaches the market stock and sells like any product.
6. **Streams.** One new row, `producer`, key `(producer_id,)`, appended to `OWN_ROWS` and ADR PL-0009's table at the next free id from 41 (question 6). A seeded test holds every existing sub-state identical at turn 0 and every supplier's and market's draws unchanged when producers exist.
7. **Agency priorities** (question 10; an edit in PL-M5b's `agencies.yaml`). Start shares: cannabis 3,000, methamphetamine 2,500, cocaine 3,000, heroin 1,500, fentanyl 0 (A, from RAND's 2006 proportions weighted toward the corridor's own lines). Dated shifts by response: the new heroin shock (2010): 1,000 from cocaine to heroin; the synthetics era (2013): fentanyl 2,500, taken 1,000 from cannabis, 1,000 from cocaine and 500 from methamphetamine (replacing the single cannabis shift); the 2014 and 2016 cannabis votes unchanged (500 each to methamphetamine). By 2016: cannabis 1,000, methamphetamine 3,000, cocaine 1,000, heroin 2,500, fentanyl 2,500. The shock is appended to `policy_shocks.yaml` with its verification record.
8. **Rivals trade both** (question 11; edits in PL-M7a's `rivals.yaml` and generation).
   - `rivals.yaml` appends a `mixes` list: each generated rival slot (by size and ordinal, no draw) takes a named mix of products with a capacity per product. Proposed: the large rival *importer* (all five, cocaine largest); medium 1 *highland* (cannabis, heroin); medium 2 *synthetic* (methamphetamine, fentanyl from 2013, cocaine); small 1 cannabis and heroin; small 2 cannabis and methamphetamine. Splinters keep PL-M7a's rule (the smallest size's capacity, scaled).
   - A rival's cocaine capacity is bought, not made: it pays `imports.rival_price_bp` of the reference price a lot from its dirty cash, with no producer record and no lane (lower fidelity, as everything else a rival does).
   - Rivals' combined sales start near 40% of each new product's demand (PL-M7a question 7).
9. **Explain.** **Landed cost** of an offer, per lot and in total, from displayed values only: the producer's price (offer and late-payment step, never the hidden base or reliability), the toll at the chosen plaza and who takes it, the expected loss on the lane as a range (PL-M5b's band width), and indicative onward haul to market on the cheapest open route from that plaza. Margin, output and quality Explains take heroin unchanged; margin for cocaine reads its landed cost in place of supply and running cost.
10. **Persistence.** Alembic migration (next free number at merge; PL-M7b also plans one): producers with memory (reliability and base factor never served), the month's offers, import stock by plaza, and the new consignment kind and lane. Every table through the row sync, rows only when changed, with the round-trip test and the zero-writes test. `docs/data-dictionary.md` updated.
11. **API and CLI.** `GET /api/saves/{slug}/supply-chain` gains heroin's nodes and the import node with producers (record, this month's offer); `GET .../imports/offers`, `GET .../imports/offers/{producer_id}/explain/landed-cost?lane=&plaza=`; `buy_import` through `POST /actions`; `/markets` and `/sites` cover both products (Sites lists heroin sites, and cocaine's import stock by plaza with deliveries in transit); `/agency` shows five priorities; `/shipments` shows imports. `plaza inspect` prints producers, imports in transit and import stock. OpenAPI and the client regenerated.
12. **Front end** (spec §17), dark shell, TanStack tables, keyboard reachable. **Supply chain**: heroin's column with its plant input and family; cocaine's import node; selecting it opens the producers panel (record, offer, lane and plaza choice, Explain on landed cost, Buy behind a confirm). **Markets**: both products with demand, price, share and sparkline. **Sites**: heroin sites; a cocaine section with import stock by plaza and deliveries in transit. Playwright `m7c.spec.ts` (fixed seed): open a heroin lab in a held producing-region plaza, buy a cocaine lot to a crossing, open Explain on landed cost, continue to arrival, see cocaine on Markets.
13. **Calibration** (question 12). A reference player `tests/imports_reference.py` on PL-M3c's logistics reference: it buys the best cocaine offer each month to the cheapest delivery plaza it can pay for, runs a heroin small lab in a held producing-region plaza from 2007, and opens a fentanyl site in 2013. On seeds 1-10, readings in Decisions made:
    - **Cocaine** is the reference player's largest revenue line over 2006–2009, on each seed.
    - ~~**Heroin's share** of the reference player's revenue is lower in 2014–2016 than in 2010–2012, on each seed.~~ Replaced by Reece (2026-12-09, Decisions made 10): on seeds where fentanyl opens, the ratio of fentanyl to heroin revenue is higher over 2014–2016 than in 2013.
    The tuning keys are this milestone's own (`imports`, the new products' prices and `base_lots`, the producers' ranges). Earlier milestones' guards are read under CLAUDE.md §11 (PT §12 by analogy) and recorded.
14. **Guards and snapshots.** Unit tests per data file and each action's refusals (state digest unchanged); delivery, payment, lateness, refusal, memory; import stock and onward loading; toll to a holder; the agency's shares summing to 10,000 every month; rival mixes. Content: the guard on every new file; tests that cocaine has no requires-edge and no family, that no node names another, that the plant input is linked only by a family's `accepts`. Seeded tests: producers' and offers' draws do not depend on play; existing draws unchanged at turn 0. Hypothesis: entries balance; lots conserved with imports (bought = arrived + lost + in transit); payables never negative; shares sum to 10,000; attributes 1-20. Hidden values: the full API dump covers the new endpoints and carries no producer reliability or base factor. **Timing:** `make check-timing` alone, year 30 mean under 500 ms, recorded. **Golden and state cache** re-recorded once, with the CHANGELOG line, after checking on seeds 1-3 over 120 months that sub-states other than supply, logistics, agency and rivals are identical to `main` with no player.
15. **Design pack** (at merge). Copy the amended roadmap and spec §6.1 (and the dossier, question 1) from their Claude docs into `docs/`, update `test_design_pack.py`'s hashes and `docs/README.md`'s table, with a CHANGELOG line.

## Running beside PL-M7b and PL-M8

I touch no conflict code (`war`, contests, intensity, `conflict` phase, PL-M7b's tables) and no event code (templates, director, LLM). In shared files (`balance.yaml`, `streams.py`, `accounts.yaml` if needed, phase and router registration, `KIND_ORDER`-style lists, the front end's navigation, `data-dictionary.md`, `CHANGELOG.md`) I append lines only. My edits to merged lanes' files are integration edits listed in the sub-tasks: PL-M3b's `open_site` rule and supplier generation, PL-M3c's departures, PL-M5b's `agencies.yaml` responses, PL-M7a's `rivals.yaml` and generation. When either lane merges, I bring `main` in (question 13), renumber my migration and stream row if they collide, and re-run golden and state-cache checks; I re-record a second time only if the merge alone moves results, with the reason in `CHANGELOG.md`.

## Acceptance criteria

- [x] Dossier section 6 records both products' market size, news-level supply geography and the heroin-to-fentanyl shift, every fact tagged S, D or A, S facts verified (review; tag guard).
- [x] Heroin loads with margin, bulk, heat, quality tiers, demand eroding from 2013, a plant input and two reagent categories by "requires", and a named family; heroin sites open only in held producing-region plazas (tests).
- [x] Cocaine loads as an imported product with no supply graph on the map; producers offer lots each month with price, lot size and quality, reliability hidden (tests, API dump).
- [x] The player buys a lot to a port or crossing; it travels as a consignment with PL-M3c's outcomes and PL-M5b's seizure odds; a non-held delivery plaza takes its toll; arrived lots are owed and paid when cash allows, and late payment raises price and then brings refusal (tests, properties).
- [x] Imported lots move on from their delivery plaza and sell like any product; lots and cash are conserved and every entry balances (tests, properties, the 360-month cash identity).
- [x] The agency's priorities cover five products, sum to 10,000 every month and shift on the dated shocks (tests). *Superseded by Reece's decision 3: independent levels of 0-10,000, each changed by its dated shocks; tested as such.*
- [x] Rivals trade both products with mixes from data; rivals' share of each new market starts near 40% (tests, readings: decision 13).
- [x] Supply chain, Markets and Sites show both products; the import purchase works by keyboard with Explain on landed cost summing to the values shown (Vitest, Playwright).
- [x] Calibration on seeds 1-10: cocaine the largest revenue line 2006–2009; on seeds where fentanyl opens, fentanyl's revenue over heroin's higher in 2014–2016 than in 2013 (replacing heroin's falling share, Decisions made 10; readings recorded).
- [x] The content guard passes on every new file and string with no new allow marker and no change to `terms.yaml`.
- [x] `make check-timing` alone: year 30 under 500 ms; `make check`, `make e2e` and CI's `check`, `e2e` and `determinism` green; golden and state cache re-recorded once with a CHANGELOG line. (Year 30: mean 157 ms, max 264 ms. The re-recording was repeated once after merging PL-M8, on the merged tree, with the same check; CHANGELOG.)
- [x] Design-pack copies updated with hashes and a CHANGELOG line; merged through a pull request with `Milestone-Tag: pl-m7c-done`.

## Manual check (Reece)

Start a game. On Supply chain, read heroin's column (plant input, two reagent categories, the Sierra opium era) and cocaine's import node; open the producers panel and read an offer's landed cost to Mazatlán and to Nogales. Buy a lot to an unaligned crossing and see the toll; continue until it arrives (or is reported seized) and see the amount owed, then paid. Let cash run short and see a producer mark the player late, raise its price, then refuse. Claim a sierra plaza, open a heroin small lab there, crew it and pick a supplier. On Markets read both new products and rivals' share; on the Agency page read five priorities and, in 2010 and 2013, the shifts. Read dossier §6, the appended lines of `products.yaml`, `markets.yaml`, `precursors.yaml`, `process_families.yaml`, `routes.yaml`, `rivals.yaml`, `agencies.yaml`, `policy_shocks.yaml` and the `imports` section as the data review (PL-0008 §6). Close and reopen the save.

## Questions for Reece (each with a proposed default)

1. **The dossier is a design-pack file** (`test_design_pack.py` fails if the copy changes; CLAUDE.md §5 says never edit it here). *Default:* I add section 6 to the Claude doc "Plaza Research Dossier v1" as new content, you read it there, and I copy it into `docs/research/dossier-v1.md` at merge with the roadmap and spec. *Alternative:* a separate `docs/research/dossier-v1-addendum.md` outside the pack.
2. **Product kinds.** *Default:* both are `plant_based` (spec amendment: heroin is "the producing region's plant-based line"); a new field `supply: produced | imported` marks cocaine; `products.yaml` may set `site_kinds` and `zones` to override the kind's site rule, so a field never makes heroin. *Alternative:* a new kind `plant_derived` for heroin.
3. **Heroin's plant input.** *Default:* one node, "Opium poppy", kind `plant_input`, citing the 1961 Single Convention, bought from generated producing-region suppliers like any node. No reagent named; `bulk_solvents` and `controlled_reagents` as categories. *Alternative:* the player grows the input at a field site; I advise against it, since one site's output feeding another is the "sequence" PL-0008 §2 rules out.
4. **Where heroin is made.** *Default:* small and industrial labs, in held plazas of the producing region only; no change to the Producer background. *Alternative:* the sierra plazas only.
5. **Producers.** *Default:* three generated producers, source regions Colombia, Peru and Bolivia (geography only), each with a hidden reliability (7,000-9,800 bp) and price factor (8,500-12,500); one offer a month each, 20-80 lots at quality 4,000-8,000 (A). *Alternative:* a single anonymous wholesale market with a price index.
6. **Stream.** *Default:* a new row `producer` at the next free id from 41 (PL-M7b or PL-M8 may take 41 first; whoever merges second renumbers before merging). *Alternative:* reuse row 31 with producer ids in a range of their own.
7. **Terms.** *Default:* the player pays for arrived lots only, one month after arrival, from dirty cash at home, all or nothing; a late month adds 500 bp to the producer's next prices (decaying 10% a month) and three late months stop its offers until the debt is paid. Seized or stolen lots on the inbound lane are the producer's loss. *Alternative:* pay at purchase and carry the inbound losses.
8. **Delivery plaza.** *Default:* a port (Mazatlán, maritime and semi-submersible lanes) or a crossing (overland lane); held: no toll; unaligned: `toll_bp`; rival-held: that rival's toll, paid to it. A contested plaza tolls as unaligned. *Alternative:* held plazas only.
9. **Where imported lots wait.** *Default:* stock at the delivery plaza, loaded by any open route passing it, with haul, tolls and risk only from there on, so a crossing delivery is short to market and a port delivery long. *Alternative (simpler, no edit to PL-M3c's departures):* arrived lots join PL-M3c's organisation-wide home stock, and the delivery plaza sets only toll, risk and transit time.
10. **Agency priorities.** This retunes PL-M5b's existing start shares and the 2013 response, which moves PL-M5b's targets and seizure odds for cannabis and methamphetamine. *Default:* the shares and shifts of sub-task 7, with PL-M5b's guards re-read and recorded. *Alternative:* keep the old three products' relative shares and scale them into the 6,000 left after cocaine 2,500 and heroin 1,500.
11. **Rivals' mixes.** *Default:* named mixes assigned by slot, no draw, as sub-task 8. *Alternative:* a mix drawn on `org_gen`, appended after the existing draws.
12. **Calibration measure.** *Default:* on each of seeds 1-10 (CLAUDE.md §11's seed rules apply to a miss): cocaine's revenue summed over 2006–2009 exceeds every other product's; heroin's share of revenue over 2014–2016 is below its share over 2010–2012, for a reference player who opens fentanyl in 2013. *Alternative:* means over the ten seeds.
13. **Bringing `main` in.** Your instruction says rebase onto whichever lane merges first. This branch will be pushed, and CLAUDE.md and the session rules forbid force-pushing, which a rebase of a pushed branch needs. *Default:* merge `main` into the branch by a merge commit, as PL-M3c did. *Alternative:* keep the branch unpushed until the first lane merges, then rebase once and push (CI would not run on it until then).
14. **sim-core.** *Default:* stay on v0.5.0; nothing here needs a core change.

## Reece's decisions (2026-12-09)

All fourteen defaults accepted, with two clarifications:

- **Question 1.** The Claude doc is not edited by this session. The new dossier section is Appendix A of this brief; Reece reviews it and adds it to the dossier Claude doc. At merge it is copied into `docs/research/dossier-v1.md` with the roadmap and spec amendments, `test_design_pack.py`'s hashes updated, with a CHANGELOG line.
- **Question 10.** The retune is accepted with a guard: after it, PL-M5b's calibration targets are re-run with events off on seeds 1-10. If any falls below its threshold (the aggressive site-or-leader target stood at exactly 6 of 10), the session stops and reports to Reece; it does not retune PL-M5b's own keys.
- Questions 9 (stock at the delivery plaza) and 13 (`main` merged in by a merge commit; never force-push) accepted as proposed. Merge with `Milestone-Tag: pl-m7c-done`.

## Notes for the session

- `simcore` is used as released. TST's `contracts/` is read for its shape only (memory of counterparties); nothing is copied.
- No new dependency. The supply graph stays hand-drawn SVG.
- Placeholder numbers are recorded with their values in Decisions made; tuning beyond this milestone's targets is PL-M10's.

## Decisions made

1. **PL-M5b guard after the retune (2026-12-09): stopped and reported to Reece.** PL-M5b's calibration targets were run with events off, seeds 1-10, 10 years (`tests/agency_reference.py`):

   | Run | Aggressive investigation by year 5 (needs 6) | Aggressive site or leader by year 8 (needs 6) | Cautious violations |
   |---|---|---|---|
   | `main` | 6/10 (1, 2, 6, 7, 8, 10) | 6/10 (1, 4, 6, 7, 8, 10) | 0 |
   | branch, all data changes | 2/10 (1, 7) | 3/10 (1, 6, 8) | 0 |
   | A: branch with the old agency priorities | 6/10 (1, 2, 6, 7, 8, 10) | 5/10 (1, 6, 7, 8, 10) | 0 |
   | B: branch with the new priorities, no rival mixes | 2/10 (6, 7) | 4/10 (1, 5, 6, 8) | 0 |

   The priority retune (cannabis 5500 to 3000, methamphetamine 4500 to 2500) causes most of the drop. With the old priorities, the other changes (rival mixes and the extra rival draws) still cost seed 4 on the site-or-leader target. Work paused pending Reece's decision.

2. **Reece's guard decision (2026-12-09).** Read seeds 1-40 on `main` and the branch. If the branch is behind, scale the old shares into 6,000 (cannabis 3,300, methamphetamine 2,700) and give the remaining 4,000 to cocaine and heroin. Accept if each aggressive target on the branch is within 10 percentage points of `main` over seeds 1-40, with no cautious violations; otherwise stop. Tuning PL-M5b's own keys stays ruled out. `main` here is 89b30f6 (PL-M7b merged), and the branch has `main` merged in (df91de1).

   | Run, seeds 1-40, events off, 10 years | Investigation by year 5 | Site or leader by year 8 | Cautious violations |
   |---|---|---|---|
   | `main` | 22/40 (55%) | 14/40 (35%) | 0 |
   | branch, brief's shares (3000/2500/3000/1500) | 10/40 (25%) | 5/40 (12.5%) | 0 |
   | branch, scaled shares (3300/2700/2600/1400) | 9/40 (22.5%) | 5/40 (12.5%) | 0 |
   | probe: 80% (4400/3600/1300/700) | 17/40 (42.5%) | 7/40 (17.5%) | 0 |
   | probe: 90% (5000/4000/600/400) | 19/40 (47.5%) | 7/40 (17.5%) | 0 |
   | probe: old shares (5500/4500/0/0, old shifts) | 21/40 (52.5%) | 11/40 (27.5%) | 0 |

   (Shares are cannabis/methamphetamine/cocaine/heroin.) The scaled shares fail the rule on both targets: 32.5 and 22.5 points behind. Cocaine and heroin take 2,600 and 1,400 in RAND's 2006 proportions (58 : 31). The cause is how priority enters PL-M5b's engine. It counts in absolute terms in two places: in target utility it is weighted 1,500 against a fixed opening line of 3,000, and in seizure odds the factor is 5,000 plus the share. Any share moved off cannabis and methamphetamine therefore weakens enforcement on the aggressive player, who runs only those lines. With the old shares, the rest of the branch (rival mixes, extra draws, heroin and cocaine) stays within the rule (2.5 and 7.5 points). **Stopped and reported to Reece.** The branch carries the scaled shares as instructed.

3. **Reece's decision (2026-12-09): priorities become independent levels.** Each product has a level of 0-10,000 bp; levels are not shares of a whole. The sum-to-10,000 validation is dropped, and "share" becomes "level" in data, views, the API (`level`, 0-100 in 5-point steps), the Agency screen and docs. PL-M5b's formula and keys are unchanged: a level adds to target score and seizure odds exactly as a share did. A dated response changes individual levels (`levels: [{product, by_bp}]`, clamped to 0-10,000); nothing is reallocated.
   - Start levels: cannabis 5,500 and methamphetamine 4,500 (PL-M5b's values, A); cocaine 5,000 (D: the largest market in 2006, dossier 6.1, and a long-standing enforcement focus, A); heroin 2,500 (D: cocaine's level × 31/58 from RAND's 2006 spend, rounded down to 500); fentanyl 0, as PL-M5b (it unlocks in 2013-01, the month the synthetics era raises it, so a zero level is never exploitable).
   - Dated changes: the 2010 heroin shock adds 1,000 to heroin. The 2013 synthetics era adds 2,500 to fentanyl, takes 2,500 from cannabis (PL-M5b's shift, so the cannabis player is treated as on `main`) and takes 500 from cocaine. The 2014 and 2016 cannabis votes take 500 from cannabis and add 500 to methamphetamine (PL-M5b's effect on both).
   - **Guard, seeds 1-40, events off, 10 years:** `main` (89b30f6) investigation 22/40 (55%), site or leader 14/40 (35%); branch investigation 21/40 (52.5%), site or leader 11/40 (27.5%); cautious violations 0 on both. The branch is 2.5 and 7.5 points behind, within the 10-point rule. **Known miss, owned by PL-M10:** the 7.5-point gap on the site-or-leader target, with both 40-seed tables above.
   - The cocaine reference player's seizure rate, set against the methamphetamine player's, is recorded under calibration (sub-task 13).

4. **Finding for PL-M10: the agency's capacity is shared among more candidates.** Rivals that trade cocaine and heroin now score on those products' levels, and active rivals compete with the player for the same yearly case capacity.

5. **Finding for PL-M10: `main` has drifted.** Before any PL-M7c change, `main`'s aggressive investigation target reads 6/10 on seeds 1-10 (at 75e9fab, PL-M7a merged), against 10/10 at PL-M5b's merge. Over seeds 1-40 at 89b30f6 it reads 22/40, and the site-or-leader target 14/40. On seeds 1-10 the site-or-leader target reads 6/10 at 75e9fab and 4/10 at 89b30f6, after PL-M7b.

6. **Engineering decisions (imports).**
   - Producers, offers, imports in transit, money owed and import stock live in their own sub-state, `Imports` (`plaza/sim/imports_state.py`), persisted in migration 0015 (renumbered after PL-M8's `0014_events` merged first, question 6's rule); the import phase runs in the progress slot after conflict and before production, so producers' bills are settled before production buys its inputs (in the operations slot, production spent the month's cash first and every bill went late), and departures and arrivals happen before routes load and markets sell.
   - Lane ids start at 101, so no lane id can equal a route id; lanes are listed in `routes.yaml` under `import_lanes`. A consignment's id comes from PL-M3c's shipment counter.
   - An inbound lane's seizure odds read the organisation's heat (`seizure_rates(..., heat_bp=...)`) and are never interdicted: the agency's interdiction targets the player's own routes.
   - The toll on an import is posted in the import phase of the month it departs, to the plaza's holder (a rival is credited as on routes).
   - Lots delivered to a producing-region plaza (Mazatlán) join PL-M3c's home stock; lots delivered to a crossing wait there as import stock (question 9) and are loaded first by any open route passing the plaza, with haul, tolls and risk only from that plaza on (`route_terms(..., start=)`).
   - Rivals' cocaine costs them `flows.cost_bp` of the market price, like their other products; they do not buy from the player's producers.
   - `GET /imports` serves the producers panel (record, offer, lanes, money owed, import stock and transit) and `/supply-chain` marks cocaine `supply: imported`, rather than embedding producers in the supply chain; the brief's `GET .../imports/offers` is folded into `GET .../imports`, which also feeds the Sites screen's import stock and the Shipments screen's imports (in transit and resolved), so `/sites` and `/shipments` are unchanged.
   - Row 41 `producer` is recorded here and in `tests/unit/test_streams.py`; ADR PL-0009's table is a design-pack file and is listed as a follow-up for Reece.
   - Settlement (question 7, "all or nothing") is read per bill: each producer's due bills are paid oldest first, each whole or not at all, and any due bill left unpaid makes the month late. Read per producer, one large bill the cash could not cover held back every smaller one, and three late months refused the producer for good on most seeds.
   - The calibration reference (`tests/imports_reference.py`) runs with the agency and conflict disabled, as PL-M3c's and PL-M7a's references run with the agency disabled: the targets are about revenue by product, and raids or a war taking the home plaza would measure those systems instead.
7. **Imports keys tuned for the calibration (rule 1, keys owned by this milestone).** `imports.offers.lots` [20, 80] → [10, 40] (an offer the reference can pay for in its first years); `imports.price_ref_bp` 3,600 → 2,000 (a lot at $2,500 costs $500; at 3,600 cocaine's margin after toll and haul did not beat methamphetamine's). `imports.payment.due_months` stays at 1 as approved (a trial at 2 made no difference once cash came home).
8. **Reference behaviours (rule 2: what a sensible player would do, added to the reference script, not the game).** PL-M3c's reference runs cash on only some routes and hires toward its headcount whatever its cash. On it, the import reference:
   - turns cash runs on for every open route, so sales proceeds away from home come back to pay producers;
   - holds hiring while members' pay is owed, a producer's bill is overdue, or a lab that is due is not yet open;
   - keeps a due lab's setup cost back from its import buying, and retries each lab every month from its date until it opens;
   - buys only what it can pay the toll on with the money owed to producers covered.

9. **Calibration readings (2026-12-09), agency and conflict disabled, rivals on, 11 years.**
   - **Cocaine the largest line over 2006–2009:** seeds 1-10 10/10; seeds 1-40 35/40. Misses 17, 21, 22, 35 (the player's dirty cash is below -$89,000 by month 6, its cocaine producers refuse it in month 3, and it sells no cocaine after 2006) and 31 (a tie).
   - **Heroin's share lower in 2014–2016 than 2010–2012 (the original target, replaced in decision 10):** seeds 1-10 7/10 (misses 6: 19.7% to 19.7%; 7: 40.8% to 53.8%; 8: 9.0% to 10.3%); seeds 11-40 22/30; 1-40 29/40.
   - Why it misses: heroin's index is sourced and barely falls (2014–16 mean 112 against 115 for 2010–12), and the player's heroin is limited by its one small lab, not by demand, so the share falls only when fentanyl and the other lines grow. Seed 7 never opens fentanyl: its pay owed is over $180,000 from 2012 (PL-M3c's reference on `main`, seed 7, owes $1.25m of pay at month 96), so it never holds the lab's $25,000 setup. On seed 38 the heroin lab gets a quarter of its supplies and sells nothing.
   - **Seizures (Reece's question):** cocaine lots lost on the inbound lanes, against methamphetamine lots lost on named routes, seeds 1-40: cocaine 9,463 of 108,149 (8.7%); methamphetamine 3,560 of 36,265 (9.8%). Seeds 1-10: 8.7% against 9.8%. The agency is disabled in this reference, so these are the lanes' and routes' base odds with heat.

10. **Reece's decision (2026-12-09): the heroin target is replaced.** The original target (heroin's share of revenue lower in 2014–2016 than in 2010–2012; readings in decision 9: 7/10 on seeds 1-10, 29/40 on seeds 1-40) was mis-specified: RAND's sourced series has heroin spending still rising to 2016, so a falling heroin share contradicts the dossier, and the curve is not steepened past it. Heroin's displacement by fentanyl is post-2016 and belongs to v2's era data. The new target: on seeds where fentanyl opens, the ratio of fentanyl to heroin revenue is higher over 2014–2016 than in 2013 (`tests/imports_reference.py` prints it per seed). A seed whose heroin sells nothing in 2013 has no ratio to beat and is scored a miss.
    - Seeds 1-10: fentanyl opens on 9; the ratio rises on 8 of 9 (miss: seed 4, no heroin sold from 2013). Seed 7 never opens fentanyl and is not scored. Within Reece's limit (more than three misses would have been a known miss owned by PL-M10), so no known-miss row is recorded.
    - Seeds 11-40: fentanyl opens on 26; the ratio rises on 17 (misses 11, 12, 15, 16, 17, 20, 28, 36 and 38). Seeds 1-40: 25 of 35.

11. **PL-M5b's targets after the phase move and per-bill settlement (Reece's check, 2026-12-09).** Events off, seeds 1-40, 10 years (`tests/agency_reference.py`, which does not use the import reference): investigation by year 5 21/40 (52.5%) on the branch against 22/40 (55%) on `main` (89b30f6), 2.5 points; site or leader by year 8 11/40 (27.5%) against 14/40 (35%), 7.5 points; no cautious violations. Within the 10-point rule, and the same reading as decision 3's: the reference changes and the phase move do not reach PL-M5b's players, who buy no imports.
12. **Findings for PL-M10.**
    - **Seizure rates with the agency on** (the import reference on conflict-disabled data, agency enabled, seeds 1-40): cocaine lots lost on the inbound lanes 6,434 of 97,612 (6.6%); methamphetamine lots lost on named routes 2,966 of 24,132 (12.3%). Seeds 1-10: 7.1% against 11.3%. With the agency off (decision 9) they read 8.7% against 9.8%. The agency's interdiction targets the player's own routes and never the inbound lanes (decision 6), so it raises methamphetamine's losses and leaves cocaine's to the lanes' odds; cocaine's rate is lower with it on because cocaine buying falls. Seven games end before 2016 with the agency on (seeds 3, 4, 15, 24, 27, 29 and 40, the leader captured).
    - **The inherited insolvent reference player.** PL-M3c's reference (`tests/logistics_reference.py`) hires toward its headcount whatever its cash. On seeds 7, 17, 21, 22 and 35 the import reference built on it is insolvent: pay owed passes $180,000 by 2012 on seed 7, and dirty cash is below -$89,000 by month 6 on seed 21, whose producers refuse it from month 3. On `main`, PL-M3c's reference itself owes $348,000 (seed 6), $1.25m (seed 7) and $1.19m (seed 8) of pay at month 96. PL-M10's strategy scripts should replace it rather than build on it.

13. **Rivals' share of the new markets.** With no player, rivals' lots sold over the US Southwest's demand through 2006, seeds 1-10: heroin 38-42% (mean 40%), cocaine 40-41% (mean 40%), methamphetamine for comparison 39-41% (mean 40%).

## Appendix A: dossier section 6, heroin and cocaine (2006–2016)

For Reece's review and the dossier's Claude doc (question 1). Public macro sources only (PL-0008 §5). Every fact is tagged **S** (sourced), **D** (derived from sourced figures) or **A** (assumed, to verify or tune). No individual is named and nothing operational is recorded. "Checked" says how each S fact was confirmed on 2026-12-09.

### 6.1 US market size (S; already in section 1)

RAND's retail spending series, billions of 2018 dollars: cocaine 58, 48, 39, 35, 31, 29, 27, 24, 24, 24, 24 and heroin 31, 29, 31, 36, 35, 35, 37, 40, 42, 41, 43 for 2006–2016 (S, RAND 2019). RAND could not fully separate fentanyl's effect on the heroin estimates (S, RAND 2019). In 2006 cocaine was the largest of the four markets (S).

### 6.2 Supply geography, news level (S unless tagged)

| Fact | Tag | Source | Checked |
| --- | --- | --- | --- |
| Coca cultivation is concentrated in the Andean region: Colombia, Peru and Bolivia. | S | UNODC World Drug Report; UNODC data portal | the portal's cultivation page names the three countries |
| Global coca cultivation fell to around 2013; the 2014 area was the second smallest since the 1980s, after a 10% rise from 2013. | S (2014 statement); A (2013 as the low) | UNODC World Drug Report 2016, as reported | press summary of the report; 2013 as the low is inferred |
| Colombia's coca area rose 44% from 48,000 ha (2013) to 69,000 ha (2014), and to 96,000 ha in 2015. | S | UNODC Colombia Coca Survey 2014 and 2015 | UNODC press releases |
| About 86% of US-bound cocaine passed through the Mexico and Central America corridor in the first half of 2013, about 90% in the first half of 2015; the ONDCP put it at 91% (2008) and 93% (2009). | S | US State Department INCSR 2014 and 2016, as reported; ONDCP, Cocaine Smuggling in 2009 | press summaries; the ONDCP figures by search excerpt |
| Mexico was the origin of 93% (by weight) of heroin samples the DEA classified in 2015, and 86% in 2016. | S | DEA Heroin Signature Program reports, 2015 and 2017 | search excerpts of the reports; the PDFs were not read (A until they are) |
| US government estimates of opium poppy cultivation in Mexico: 11,000 ha (2013), 17,000 (2014), 28,000 (2015), 32,000 (2016). A UNODC and Mexican government survey, on another method and season, gives about 25,200 ha for 2015–2016. | S | ONDCP releases on Mexican poppy cultivation; UNODC press release (2018) | release table, by search excerpt |

### 6.3 The heroin-to-fentanyl shift (S, D)

Age-adjusted US death rates per 100,000 (S, CDC NCHS Data Brief 294, data table for figure 4; checked in the table itself):

| Year | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Involving heroin | 1.0 | 1.4 | 1.9 | 2.7 | 3.4 | 4.1 | 4.9 |
| Synthetic opioids other than methadone | 1.0 | 0.8 | 0.8 | 1.0 | 1.8 | 3.1 | 6.2 |

Synthetic opioids' share of the two together (D): 27% (2013), 35% (2014), 43% (2015), 56% (2016). Its rise over the 2013 level, the game's **erosion** of heroin demand (D): 0, 8%, 16% and 29%. That synthetic opioids displaced heroin in US markets from 2014 is A: the death series shows the rise, not the displacement.

### 6.4 Game indexes (D unless tagged)

| Year | 2006 | 2007 | 2008 | 2009 | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Cocaine (RAND, 2006 = 100) | 100 | 83 | 67 | 60 | 53 | 50 | 47 | 41 | 41 | 41 | 41 |
| Heroin, national (RAND) | 100 | 94 | 100 | 116 | 113 | 113 | 119 | 129 | 135 | 132 | 139 |
| Heroin, game (national × (1 − erosion)) | 100 | 94 | 100 | 116 | 113 | 113 | 119 | 129 | 125 | 111 | 99 |

Cocaine's game index follows RAND, not the post-2014 cultivation rise, since RAND's spending stays flat to 2016 (A). Both indexes hold their 2016 value until PL-M13.

### 6.5 Agency anchors (S, D, A)

- A new dated shock: US deaths involving heroin rise each year from 2010 (1.0 to 4.9 per 100,000 by 2016) (S, CDC Data Brief 294). Game effect: the agency's priority shifts toward heroin from 2010 (A).
- The synthetics era of 2013 (already in section 3) takes priority from cannabis, cocaine and methamphetamine, not cannabis alone (A).

### Sources

- RAND, What America's Users Spend on Illegal Drugs, 2006–2016 (2019): https://www.issup.net/files/2019-08/What%20America%27s%20Users%20Spend%20on%20Illegal%20Drugs%2C%202006%E2%80%932016.pdf
- CDC NCHS Data Brief 294 and its data table: https://www.cdc.gov/nchs/products/databriefs/db294.htm, https://www.cdc.gov/nchs/data/databriefs/db294_table.pdf
- UNODC data portal, cultivation: https://data.unodc.org/wdr2026?page=0
- UNODC, Colombia Coca Survey 2014: https://www.unodc.org/unodc/en/frontpage/2015/July/colombia-survey-2014_-unodc-study-shows-significant-increase-in-coca-leaf-production-in-high-density-areas.html
- UNODC, Colombia survey 2015: https://unodc.org/colombia/en/press/2016/Julio/informe-cultivos-de-ilicitos.html
- World Drug Report 2016, as reported: https://weforum.org/stories/2016/07/these-maps-show-how-illegal-drugs-flow-around-the-globe
- INCSR figures, as reported: https://insightcrime.org/news-analysis/central-america-still-dominant-cocaine-route-us-state-department-report
- ONDCP, Cocaine Smuggling in 2009: https://www.ojp.gov/pdffiles1/ondcp/Cocaine_Smuggling_in_2009.pdf
- DEA, The 2015 Heroin Signature Report: https://www.dea.gov/sites/default/files/2018-07/DEA-DCW-DIR-032-17%20The%202015%20Heroin%20Signature%20Report.pdf
- DEA, 2017 Heroin Signature Program: https://dea.gov/documents/2020/2020-08/2020-08-11/2017-heroin-signature-program-publication
- ONDCP, Mexican poppy cultivation estimates: https://trumpwhitehouse.archives.gov/briefings-statements/new-annual-data-released-white-house-office-national-drug-control-policy-shows-poppy-cultivation-potential-heroin-production-remain-record-high-levels-mexico
- UNODC, Mexico's second opium poppy survey (2018): https://www.unodc.org/unodc/en/press/releases/2018/November/mexico-and-unodc-present-second-opium-poppy-cultivation-survey.html

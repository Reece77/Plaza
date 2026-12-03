# PL-M3b: Products and supply (brief)

Dec 3, 2026 · drafted by the PL-M3b session from Reece's instructions of 2026-12-03; **approved by Reece as drafted (2026-12-03): all eleven defaults accepted**

**Goal:** the organisation makes and sells something. The three products of PL-M0b's `products.yaml` gain margin, bulk and a heat profile, and the US Southwest market of `markets.yaml` buys them at a market price that falls as the player supplies more of it and rises with quality. Production runs at **sites** in held plazas: each site has a kind, an equipment tier that sets its capacity, quality ceiling, footprint and detectability, a process family and a crew. Each month a site buys supply from generated suppliers, produces lots at a quality, and the lots are sold into the market, the proceeds posted to the dirty book. The supply graph is data linked by "requires", never "how": products require precursors (named only as in public control lists) and reagent categories; process families are named research-era nodes. Three screens (Supply chain, Sites, Markets) show it, with Explain on output, quality and margin.

**ADRs:** PL-0003 (sales, supply, site costs in the dirty book), PL-0005 (heat values stored for it, not read), PL-0008 (content rules, in full), PL-0009 (rows 20 `market`, 21 `production`, 31 `supplier`; row 35 `price` stays unused, question 5), PL-0004 (sites sit in held plazas); `sim-core` SC-0002, SC-0003, SC-0004, SC-0006, SC-0008, SC-0011 · **Spec:** §3 (stage 1: one site, flows to one market), §4.2 (set production levels and buy supply), §6.1-6.3, §7.1-7.4, §10.1 (sales and supply in the dirty book), §10.3 (revenue by product and market, margin), §17 (Supply chain, Sites, Markets; Explain) · **Reuse map:** §1.4 (`products/` PATTERN: demand by market and price score; `research/` PATTERN: named modifiers and eras; `facilities/`, `refining/` PATTERN: sites with capacity, footprint and outages; `equipment/` PATTERN: tiers and traceable imports), §1.3 (`commodities/` PATTERN: price indexes by market; `contracts/` CHANGED: supplier agreements and memory), §3 (new seed files `precursors.yaml`, `reagent_categories.yaml`, `equipment_tiers.yaml`), §7 (the supply graph) · **Roadmap:** PL-M3b, lane B ("three products with demand by market; precursors as supply nodes; reagent categories; equipment tiers; sites, capacity and quality tier"; depends on PL-M3a's site model) · **Research:** dossier §1, §2, §4 (demand), §3 (the 2005-2009 precursor controls, as dates only) · **Core:** `sim-core` v0.4.1, unchanged · **Depends on:** PL-M3a (merged) · **Lane:** B, beside PL-M3a.1 (turn time)

## Out of scope

Shipments, routes, transit time and seizure risk (PL-M3c): until then sold lots reach the market in the month they are made or held, at a flat placeholder transit cost per lot. Heat and its effects (PL-M5): products' heat profiles, families' heat, sites' footprint and detectability and precursors' tracking level are stored and shown as ratings; nothing reads them. Raids and site outages (PL-M5). Laundering and the clean book (PL-M4). Rival supply in the market and rivals' sites (PL-M7): until then the rest of the market is an unmodelled remainder. Research and substitution races (PL-M11, PL-M12): a process family is available from its era's month with no research; precursor controls are not read from `policy_shocks.yaml` (PL-M12). Supplier betrayal (row 31's other use; PL-M5), supplier contracts with terms and sit-downs (a later milestone). Brand reputation by market (spec §6.3; question 9). Delegated production (PL-M17). Product inventory valued in the books, and its seizure (PL-M4, PL-M5). Members' plaza, recruitment and people persistence (PL-M3a.1's lane). No stubs for any of these.

## Content rules for this milestone (PL-0008)

Every new data file, comment, prompt, test name and screen string is under the guard (`tools/content_rules/`). In addition, for this milestone's data:

- A precursor is named only as a public control list names it (the UN 1988 Convention's Table I, the US DEA's List I or its schedules), with the list cited in its row. No precursor is linked to another: there is no "made from", no sequence and no conversion anywhere.
- Reagents are generic categories only (bulk solvents, industrial acids and bases, controlled reagents, cultivation inputs). They attach to the **product**, not to a process family, so no family carries a list of inputs.
- A process family is a named era with modifiers (accepted precursors, cost multiplier, quality ceiling, heat). It describes no step, condition, equipment or quantity.
- Equipment tiers are names and abstract ratings; no real equipment is named.
- Every number (capacities, supply per lot, prices, demand in lots) is a balance-tuned fiction in abstract **lots**, tagged A. A lot is a game unit, not a weight.
- The milestone's data review (PL-0008 §6) is Reece's manual check below.

## Sub-tasks (commit after each)

1. **Supply data.** Validated at load (sim-core `DataRegistry`), cross-checked by `check_consistency`, linted by the guard, every value line tagged S, D or A (PL-M0b's tag guard extended to the new files).
   - `products.yaml` gains, per product: `margin_band` (display only), `bulk` (1-5, scales the placeholder transit cost), `heat` (1-5, stored for PL-M5), `requires` (reagent category keys), `ref_price_cents` (a lot's reference price at the market, at the standard tier), `quality_preference_bp` by market (how much quality moves the price there).
   - `markets.yaml` gains, per product, `base_lots` (a month's demand at index 100) and `saturation_bp` (how far the price falls when the player supplies the whole of demand).
   - New `precursors.yaml`: each precursor node with key, name as listed, `control_list` (the list and year that names it), `source_region` (geography only), `cost_cents` per lot, `scheduling_risk_bp`, `tracking` (1-5, stored for PL-M5), `substitutes` (other precursor keys that may stand in), and `available_from`.
   - New `reagent_categories.yaml`: the four generic categories with `cost_cents` per lot and `tracking`.
   - New `process_families.yaml`: each family with product, era name, `available_from`, `accepts` (precursor keys; empty for cannabis), `cost_bp` (multiplier on supply cost), `quality_ceiling_bp`, `heat` (1-5, stored) and a one-line news-level description.
   - New `equipment_tiers.yaml`: `makeshift`, `small_lab`, `industrial`, `pharmaceutical_grade`, each with `capacity_lots`, `quality_ceiling_bp`, `footprint` (1-5), `detectability` (1-5), `crew_needed` (weighted members for full output), `setup_cents`, `running_cents`.
   - `balance.yaml` gains a `supply` section: site kinds (`field`, `small_lab`, `industrial_lab`) with the product kinds and tiers each allows; `role_weight` for production (question 2); quality terms; the four quality tiers' thresholds and price factors; supplier generation counts and ranges; `transit_cents_per_lot` by bulk (the PL-M3c placeholder); the starting site (question 3).
   - `accounts.yaml` gains `D5800_site_running` and `D5850_site_writeoffs` (question 4). Sales post to `D4000_sales`, supply to `D5100_supply`, transit to `D5200_logistics`, setup to `D1200_sites`.
   - The proposed graph (question 1), all A except the control-list citations:

     | Product | Requires (reagent categories) | Process families (era, from) | Accepted precursors |
     | --- | --- | --- | --- |
     | Cannabis | cultivation inputs | Field cultivation (2006); Greenhouse cultivation (2006) | none |
     | Methamphetamine | bulk solvents; industrial acids and bases; controlled reagents | Ephedrine era (2006); P2P era (2009, after the 2007-2008 Mexican controls, dossier §3) | ephedrine, pseudoephedrine; phenyl-2-propanone (P2P) |
     | Fentanyl | bulk solvents; controlled reagents | Synthetic-opioid era (2013) | NPP; 4-ANPP |

2. **The supply sub-state.** Register a `supply` sub-state: sites, suppliers, each product's inventory (lots and mean quality), each market-product's last month (demand, price, lots sold) and the player's sell caps. Records sorted by id.
   - A **site**: id, plaza, kind, tier, product, family, crew unit (or the root, question 3), its supplier per required input, its planned share of capacity (0-100%), opened turn, book value, and last month's figures for display and Explain (supply wanted and delivered, output, quality, noise).
   - A **supplier**: id, a generated name (fictional, from a new name list), the node it supplies (a precursor or a reagent category), source region, price factor, a hidden `reliability` (`hidden_field()`, SC-0008) and its **memory**: months ordered, lots ordered, lots delivered. The player sees the record, never the reliability.
   - Suppliers are generated at new game (question 7), on row 31 `supplier`, key `(supplier_id,)`, at turn 0: no existing draw moves (TST ADR-0013's append rule; a seeded test holds members, org and territory identical to `main` at turn 0).
3. **Sites and the player's actions** (spec §4.2), through the action dispatcher and `POST /actions`, each refused with a domain error and no change when a rule is broken:
   - `open_site(plaza_id, kind, tier, product, family)`: in a held plaza (not a claim); the kind allows the product and the tier; the product and family are available this month; costs the tier's `setup_cents` (debit `D1200_sites`, credit `D1000_cash`), refused without the cash.
   - `upgrade_site(site_id, tier)`: one tier up within the kind; pays the difference in setup.
   - `close_site(site_id)`: writes its book value off (`D5850_site_writeoffs`); clears its crew.
   - `assign_site_crew(site_id, unit_id | None)`: a crew or cell works the site; a unit works at most one site, and assigning it moves its plaza assignment to the site's plaza (PL-M3a's `assign_unit`), so the same members count for presence there. Reassigning the unit to another plaza clears its site.
   - `set_site_plan(site_id, share_pct, family?, suppliers?)`: the share of capacity to run, the family (among those the product has available) and a supplier per required input.
   - `set_sell_cap(product, lots | None)`: hold lots back instead of selling them all (question 6).
   - `release_plaza` (PL-M3a) is refused while the plaza has a site (question 10).
4. **The production phase** (PL-0002 slot `operations`, `production`). For each site in id order:
   - **Crew factor** = `min(1, W / crew_needed)`, W the production role weights of the active members working the site (the unit's members and those of its sub-units with no assignment of their own; PL-M3a's rule). Weighting is by role, not skill (question 2).
   - **Wanted** = capacity × planned share × crew factor, in whole lots.
   - **Supply.** For each required input (the family's precursor when it accepts any, then each reagent category of the product) the site orders `wanted × supply_per_lot_bp` from its supplier. The supplier delivers the order with probability `reliability × (1 − scheduling_risk × scheduling_weight)` and otherwise a drawn share of it, on row 31, key `(supplier_id,)`, in site order. Delivered lots are paid on delivery at the node's cost × the supplier's price factor × the family's `cost_bp` (debit `D5100_supply`, credit `D1000_cash`). The supplier's memory is updated.
   - **Output** = `min(wanted, what every input's delivery supports)` × (1 + noise), clamped to 0..capacity, whole lots; row 21 `production`, key `(site_id,)`: output noise, then quality noise.
   - **Quality** (0-10,000) = `min(tier ceiling, family ceiling) × (quality_base_bp + quality_crew_bp × crew factor) / 10,000` + noise, clamped to 0..ceiling; its **tier** (1-4: low, standard, high, premium) from `supply.quality_tiers`.
   - **Running cost**: `running_cents` (debit `D5800_site_running`, credit `D1000_cash`), whether or not it produced.
   - Output joins the product's inventory; inventory quality is the lot-weighted mean.
   - A site whose plaza is no longer held (it cannot be released with a site; this is a guard) produces nothing.
5. **The markets and sales phase** (slot `costs`, `markets_and_sales`; PL-M3a posts plaza tax in its own phase, so this slot is free).
   - **Demand** for each unlocked product = `base_lots × index / 100 × (1 + noise)`, the index from `markets.yaml` for the year (held at its last year after 2016, question 5); row 20 `market`, key `(market_id, product_id)`, drawn every month from the product's unlock whether or not the player sells, so the draws never depend on play.
   - **Sold** = `min(inventory, demand, sell cap)`.
   - **Price** per lot = `ref_price × tier price factor ^ quality preference × (1 − saturation × sold / demand)`, in whole cents (integer arithmetic, as PL-M3a decision 6).
   - **Entries**: debit `D1000_cash`, credit `D4000_sales`, with market and product as dimensions; the placeholder transit `sold × transit_cents_per_lot[bulk]` (debit `D5200_logistics`, credit `D1000_cash`). Unsold lots stay in inventory; nothing spoils.
   - Inbox: a log item when a product first sells, when a supplier fails to deliver in full, and when a site's crew falls below half its need.
6. **Plaza's providers for the core's interfaces.** `ProductionKpis`, a `KpiProvider`: `output_lots`, `lots_sold`, `sales_cents`, `supply_cents`, `sites` on the snapshot. Site output as a `WorkSource` if it fits unchanged; either way, an addendum to `docs/reports/PL-M3a-core-interfaces.md` says whether it did.
7. **Explain** (spec §17). Pure functions from the same numbers the phases use, from displayed values only, so no hidden value is revealed:
   - **Output**: capacity, planned share, crew (W of `crew_needed`), each input's ordered and delivered lots, the month's noise as "local conditions".
   - **Quality**: tier ceiling, family ceiling, the crew term, noise, and the tier it maps to.
   - **Margin** per product for the month: price per lot (reference, quality factor, saturation), less supply, running cost and transit per lot sold.
8. **Persistence.** Alembic schema v6 (`0006_supply`): sites, suppliers (with the hidden reliability, never served), supplier memory, inventory, market months and sell caps, with mappers both ways and the round-trip test. **Rows are written only when they change** (Reece): the mapper compares each record with the last one written and writes inserts, updates and deletes by key, so a quiet month writes only the sites and market months that moved. Update `docs/data-dictionary.md`. If PL-M3a.1 merges first with its own migration, `0006_supply` is renumbered onto it before this branch merges.
9. **API and CLI.**
   - `GET /api/saves/{slug}/supply-chain`: products, families, precursors, reagent categories and their "requires" edges, with each node's suppliers and their records.
   - `GET /api/saves/{slug}/sites` and `/sites/{id}`; `GET /api/saves/{slug}/markets`: per product demand, index, price, lots sold, share, quality preference and the last 12 months from snapshots.
   - `GET /api/saves/{slug}/sites/{id}/explain/{output|quality}`, `GET /api/saves/{slug}/markets/{market}/products/{product}/explain/margin`.
   - The new actions through `POST /api/saves/{slug}/actions`.
   - `plaza inspect` prints sites with output and quality, and sales by product. Regenerate OpenAPI and the client.
10. **Front end** (spec §17), dark shell, TanStack tables, keyboard reachable:
    - **Supply chain**: the requires-graph as hand-drawn SVG in columns (products, families, precursors and reagent categories), "requires" and "accepts" edges only; selecting a node shows its ratings and suppliers with their delivery records.
    - **Sites**: table (plaza, kind, tier, product, family, crew, output, quality tier) and a panel with Explain for output and quality and the actions (open, upgrade, close, crew, plan, suppliers).
    - **Markets**: per product demand, price, lots sold, share and quality preference, Explain on margin, a 12-month sparkline, and the sell cap.
    - The Territory map's plaza panel lists the plaza's sites. Overview gains a Production card (output, sales, margin). Playwright smoke test `m3b.spec.ts`: open a site, crew it, continue, see a sale, open each Explain.
11. **Guards and snapshots.**
    - Unit tests: data loading, consistency and tag checks per file; each action's rules and refusals; crew factor; supply orders, delivery and memory; output and quality within their ceilings; demand, price and saturation; the entries; KPIs; Explain sums to the values shown.
    - Content: the guard passes on every new file; a test holds that no precursor names another and that families carry no reagent list.
    - Seeded tests: same seed and actions, same output, quality, deliveries and sales; one site's draws do not change when another opens; demand draws do not depend on play; supplier generation moves no earlier draw.
    - Hypothesis properties: every supply entry balances in the dirty book; inventory never negative; output never above capacity; quality never above its ceilings; sold never above inventory or demand; suppliers' memory adds up; attributes stay 1-20.
    - Hidden values: the full API dump test covers the new endpoints; no response or Explain carries a supplier's reliability.
    - Turn time: 360 months with sites, suppliers and sales running, measured beside PL-M3a's figures and recorded in Decisions made; the supply mapper's writes per quiet month counted.
    - Golden seeds 1-3 and the state cache re-recorded once, because the supply sub-state joins the state and sales, supply and site costs enter the dirty book. Before re-recording: on all three seeds, with no site open, every member's attributes, the org, recruitment and territory sub-states and payroll are identical to `main`. The reason goes in `CHANGELOG.md`.

## Acceptance criteria

- [x] The three products carry margin, bulk, heat and demand by market; fentanyl cannot be produced or sold before January 2013 (tests). *Met: `test_supply_data.py`; `test_open_site_refusals_change_nothing` (fentanyl refused in 2006, allowed in 2014); `test_sales_sell_stock_up_to_demand_and_the_cap` (no fentanyl market month in 2006).*
- [x] The supply graph loads as data linked by "requires": precursors named as in public control lists with their list cited, reagents as generic categories on the product, process families as eras; the content-rules guard passes on every new file, comment and prompt (tests). *Met: `test_supply_data.py` (citations, no precursor names another, families carry no reagent list, tags on the four new files, 18 invalid-data cases); `test_content_rules.py` passes with no change to `terms.yaml`.*
- [x] The player can open, upgrade, crew, plan and close a site in a held plaza; every refused action changes nothing (tests). *Met: the action tests in `tests/unit/test_supply.py` compare the state digest before and after each refusal; `tests/property/test_supply.py` does the same for random action sequences; `test_api_supply.py` through `POST /actions`.*
- [x] Each month a site buys supply from generated suppliers (row 31) and produces lots at a quality (row 21), bounded by its tier's capacity and the lower of its tier's and family's ceilings (seeded tests and properties). *Met: `test_production_posts_supply_and_running_cost_and_fills_stock`, `test_supplier_records_and_short_deliveries`, `test_production_and_sales_are_seeded`, `test_one_sites_draws_do_not_change_when_another_opens`; property `test_supply_invariants`.*
- [x] Lots sell into the market at a price that falls with the player's share and rises with quality; sales, supply, running costs and transit post balanced entries to the dirty book, and the KPIs match them (tests). *Met: `test_demand_price_and_saturation`, `test_sales_sell_stock_up_to_demand_and_the_cap`, `test_the_kpis`; property `test_price_falls_as_the_share_rises`; the 360-month cash identity in `tests/integration/test_saves.py` now includes sales, supply, running costs and transit.*
- [x] Demand follows `markets.yaml`'s indexes with noise on row 20 that does not depend on play (seeded test). *Met: `test_demand_draws_do_not_depend_on_play` (a sell cap of 0 and an idle site leave every month's demand draw unchanged).*
- [x] Supplier reliability is a hidden value: never served, never in Explain (full API dump test). *Met: `test_no_supplier_reliability_in_any_response` (OpenAPI, supply chain, sites, markets, both site Explains, organisation, state); `SupplierView` is declared with `@view(source=Supplier)`; e2e checks the page text.*
- [x] Supply chain, Sites and Markets screens work by keyboard, with Explain on output, quality and margin summing to the values shown (Vitest, Playwright). *Met: `supplyGraph.test.ts` (layout and arrow keys); `e2e/m3b.spec.ts`; the sums are checked in `test_explain_matches_the_month` and `test_api_supply.py`.*
- [x] The supply mapper writes only changed rows; turn time over 360 months is measured and recorded. *Met: `tests/integration/test_supply_saves.py` (writing an unchanged state writes 0 rows; a month back writes exactly the rows that moved); decision 16.*
- [ ] `make check`, `make e2e` and CI's `check`, `e2e` and `determinism` green; golden snapshots and the state cache re-recorded once with a CHANGELOG line. *Local `make check` and `make e2e` pass; re-recorded once (CHANGELOG); CI pending.*
- [ ] Merged through a pull request with `Milestone-Tag: pl-m3b-done`.

## Manual check (Reece)

Start a game: the home plaza has a makeshift cannabis field worked by the breakaway crew. Open the Supply chain screen and read the graph; select a precursor and see its control list, ratings and suppliers. Continue: the field produces lots and they sell in the US Southwest; open Explain on output, quality and margin. Claim and hold a second plaza, open a small methamphetamine lab there, make a crew of producers and assign it, pick the ephedrine-era family and a supplier, and continue: watch deliveries in the supplier's record and the lab's quality tier. Set a sell cap and see inventory build. In 2009 switch the lab to the P2P era. Read the six new and changed data files and their tags as the milestone's data review (PL-0008 §6). Close and reopen the save.

## Questions for Reece (each with a proposed default)

1. **Names in the graph.** *Default:* precursors as named in public control lists: ephedrine, pseudoephedrine and phenyl-2-propanone (P2P) (UN Table I; DEA List I and Schedule II), NPP and 4-ANPP (DEA List I and Schedule II; UN Table I from 2017), with no link between any two. Methamphetamine's families are named for the precursor era they accept ("Ephedrine era", "P2P era"), as news coverage names them; fentanyl has one v1 family ("Synthetic-opioid era"); cannabis has two cultivation families. *Alternative:* fictional family names ("First-generation process", "Second-generation process") with the same accepted precursors.
2. **Crew counts by role, not skill** (PL-M3a's decision 3, carried over). A site's crew factor weights members by role (`role_weight`: producer 1.0, cell leader 0.5, others 0.25; placeholders), so Explain is exact without revealing a hidden skill. Production skill enters with research (PL-M11) or balance (PL-M10). *Default:* yes. *Alternative:* true production skill drives the crew factor and quality, and Explain shows the crew term as a range.
3. **The starting site.** *Default:* a new game opens one makeshift cannabis field in the home plaza, worked by the **root** (the members with no unit, who already work the home plaza under PL-M3a); only a home-plaza site may take the root as its crew. The Producer background starts it at the `small_lab` tier, its "better first site" (spec §2.1). *Alternative:* no starting site; the player opens the first one.
4. **Site money.** *Default:* setup is capitalised in `D1200_sites` with no depreciation in this milestone; running costs post to a new `D5800_site_running`, and closing writes the book value off to a new `D5850_site_writeoffs`. Product inventory is held in lots only; `D1100_product_inventory` stays unused until seizures and valuation need it (PL-M4, PL-M5). *Alternative:* expense setup at once to `D5800`.
5. **Prices and years after 2016.** The dossier has no price series (its §5 gap). *Default:* one flat reference price per product (A), with the demand index setting volume only; after 2016 each index holds its 2016 value until PL-M13 extends the history, and row 35 `price` is not drawn in this milestone. *Alternative:* a seeded price walk on row 35 from 2017.
6. **Selling.** *Default:* every lot in inventory sells each month up to demand, unless the player sets a sell cap per product; rivals' supply is not modelled until PL-M7, so the player's share is of the whole demand.
7. **Suppliers.** *Default:* generated at new game, two or three per precursor and two per reagent category (placeholders), each available from its node's month; reliability is hidden and the player learns it from the delivery record (months ordered, lots ordered and delivered). Payment on delivery; no contracts, credit or betrayal yet.
8. **Quality tiers.** *Default:* four tiers named low, standard, high and premium, at thresholds 2,500, 5,000 and 7,500, with price factors 0.7, 1.0, 1.3 and 1.6 at full preference (placeholders); the market's quality preference by product scales the factor.
9. **Brand reputation** (spec §6.3). The roadmap row does not list it. *Default:* out of scope, recorded as a follow-up. *Alternative:* a simple per-market reputation that drifts toward recent quality and adds to price.
10. **Releasing a plaza with a site.** *Default:* refused while the plaza has a site; the player closes the site first. *Alternative:* releasing closes its sites and writes them off.
11. **sim-core.** *Default:* stay on v0.4.1; nothing in this milestone needs a core change. Any defect found goes to you.

## Notes for the session

- `simcore` is used as released: the ledger, `RngFactory`, `hidden_field()`, `KpiProvider`, `WorkSource`, the phase registry. Plaza's rules are Plaza's code; sim-core is never edited.
- TST's `products/`, `commodities/`, `facilities/`, `equipment/` and `contracts/` are read for their shape only (reuse map §1.4: PATTERN); nothing is copied.
- PL-M3a's `assign_unit` and `release_plaza` gain the site rules (sub-task 3); that is an integration edit in a merged lane's files. Members' persistence, `write_members` and recruitment persistence are PL-M3a.1's and are not touched.
- No new dependency. The supply graph stays hand-drawn SVG.
- Placeholder numbers are recorded with their values in Decisions made; tuning is PL-M10's.

## Reece's decisions (2026-12-03)

All eleven defaults accepted as written ("Accept all").

## Decisions made

Placeholder numbers are recorded here with their values; tuning is PL-M10's.

1. **Supplier generation at turn -1, not turn 0.** The brief said "at turn 0". Row 31 `supplier` has one call site (`_supplier_draws`, the stream rule), and the month's delivery draws use `(turn, "supplier", supplier_id)` from turn 0. Generating at turn 0 would therefore reuse the turn-0 delivery stream. Generation draws at turn -1 (the month before the breakaway): key 0 sets each node's supplier count, then each supplier's own key draws its price, reliability and name. No other stream is touched.
2. **Supply orders scale the tier's `supply_count`.** The brief wrote `wanted × supply_per_lot_bp`. An order of so many units per lot made would be an input-to-output figure, which proposed ADR PL-0012 would rule out. Each tier instead carries a `supply_count` (makeshift 40, small_lab 120, industrial 400, pharmaceutical_grade 600 units a month at full capacity), and a site orders `ceil(supply_count × wanted / capacity)` units of each input. Every input is ordered in the same amount. Output is limited by the scarcest input's delivered share.
3. **The price's quality factor is linear in the preference.** `factor = 1 + (tier factor − 1) × preference`, in basis points, instead of `tier factor ^ preference`. This keeps the arithmetic in integers (as PL-M3a decision 6) and keeps Explain exact. At preference 0 the factor is 1, and at full preference it is the tier's factor, as before.
4. **Coordination enters output** (ADR PL-0013). Wanted output is `capacity × plan × crew × coordination`, with coordination as the `coordination_bp` KPI shows it (whole percent). Explain shows it as its own line.
5. **The root works one site**, as a unit does. Assigning the root to a site frees the one it worked. Only a site in the home plaza may take the root. A region (a zone unit) crews no site. Assigning a unit to a site moves its plaza assignment there (PL-M3a's `assign_unit`), and `tidy_sites` clears a crew whose unit was dissolved or assigned elsewhere, after every org or territory action and before each month.
6. **Who works a site.** The first unit up a member's chain that has a plaza assignment decides. If that unit crews a site, the member works it. If no unit in the chain is assigned, the member works the root's site. This is PL-M3a's rule for plazas, carried over.
7. **Site exposure** (ADR PL-0013, the member part unchanged). This is the share of the organisation's sites a member can name: the site they work, and the sites worked by the members they can name; the leader names all. It is shown per member on the Organisation API (`site_exposure_bp`), next to plaza exposure.
8. **Every supplier draws every month**, whether or not it is ordered from: a uniform against its full-delivery chance, then the share delivered otherwise (2,000-8,000 bp). Markets draw demand every month from a product's unlock. So no draw depends on play (tests: one site's draws, demand).
9. **Delivery chance** = `reliability × (1 − scheduling_risk × scheduling_weight)`, with `scheduling_weight_bp` 3,000. Reliability is drawn 6,000-9,800 bp, the price factor 8,500-12,500 bp, 2-3 suppliers per precursor and 2 per reagent category. Names are combined from two fictional lists (`supply.suppliers.name_first`, `name_second`); a repeated name takes a number.
10. **Default suppliers.** A new site, or a site whose family changes, takes the lowest-id trading supplier for each input. A save brought forward from v5 has no suppliers until its first month generates them (`ensure_suppliers`), and then fills its sites' inputs the same way.
11. **Crew, quality and noise (placeholders).**
    - Crew role weights: producer 1.0, cell leader 0.5, everyone else 0.25.
    - Crew needed for full output: makeshift 3, small_lab 5, industrial 10, pharmaceutical_grade 12.
    - Quality reach: 6,000 with no crew, plus up to 4,000 for a full crew, times the lower ceiling.
    - Monthly noise standard deviations: output 800 bp, quality 300 bp, demand 500 bp.
12. **Equipment tiers (placeholders):**

    | Tier | Capacity (lots) | Quality ceiling | Footprint | Detectability | Setup | Running a month |
    | --- | --- | --- | --- | --- | --- | --- |
    | makeshift | 40 | 4,500 | 1 | 2 | $5,000 | $600 |
    | small_lab | 120 | 6,500 | 2 | 3 | $25,000 | $2,000 |
    | industrial | 400 | 8,000 | 4 | 4 | $120,000 | $7,000 |
    | pharmaceutical_grade | 600 | 10,000 | 3 | 3 | $400,000 | $15,000 |

    The family ceilings are field 6,000, greenhouse 8,500, ephedrine era 9,000, P2P era 7,500 and synthetic-opioid era 9,000. Family cost factors: greenhouse 1.4, P2P era 0.8, the others 1.0.
13. **Prices and demand (placeholders).**
    - Reference price a lot: cannabis $200, methamphetamine $1,200, fentanyl $4,000.
    - Demand at index 100: 20,000, 3,000 and 300 lots a month.
    - Saturation: 6,000, 6,000 and 7,000 bp.
    - Quality preference in the US Southwest: 6,000, 8,000 and 4,000 bp.
    - Transit a lot by bulk 1-5: $5, $10, $15, $25 and $40.
    - Indexes after 2016 hold their 2016 value (question 5).
14. **Money.** The start site is free: its book value is 0, so closing it writes nothing off. Upgrading adds the tier difference to the book value. A refused action posts nothing. Inbox lines: `site_opened`, `site_upgraded`, `site_closed`, `supplier_short` (each order not delivered in full), `site_undermanned` (only when the crew factor first falls below half) and `first_sale` (once per product).
15. **Interfaces.** `ProductionKpis` fits `KpiProvider` unchanged. Site output is not a `WorkSource`: it makes lots, not money, buys inputs first and changes stock. The production and markets phases post their own entries, as payroll does. See the addendum in `docs/reports/PL-M3a-core-interfaces.md`. No sim-core change is needed.
16. **Turn time.** Seed 1 was played for 360 months through the save, one transaction a turn, with the default SQLite settings and no recruitment. The start field ran throughout; a small methamphetamine lab, crewed by a unit of the two producers, opened in month 13; a second (uncrewed) field opened in month 25. Only `run_turn` was timed.

    | Year | Mean turn |
    | --- | --- |
    | 1 | 70 ms |
    | 5 | 96 ms |
    | 10 | 102 ms |
    | 20 | 89 ms |
    | 30 | 81 ms |

    Over the run: mean 81 ms, p95 133 ms, max 207 ms, total 29 s. Supply's own share is small:
    - the pure production and sales phases take 0.5 ms a call on average (1.5 ms at most);
    - `write_supply` takes 3.6 ms a month on average (9 ms at most);
    - it writes a mean of 12.2 rows a month (median 13, at most 24) of the 31 it holds: the three market months, the sites that worked, the stock, and the suppliers ordered from or reset.

    PL-M3a's 4 s turns at year 30 came from member persistence with 60 members and 543 people on record. That is PL-M3a.1's, and this milestone does not touch it.
17. **Golden and state cache.** Re-recorded once. Before re-recording, seeds 1-3 were played for 120 months on `main` (`d579dbf`) and on this branch with the start site removed. Every sub-state other than supply, and every ledger balance, was identical; only the new production KPIs differed.
18. **Follow-ups.**
    - Brand reputation (question 9).
    - Apply ADR PL-0012 if Reece accepts it (decision 2 already avoids an input-to-output figure).
    - Value inventory in `D1100_product_inventory` when seizures arrive (PL-M5).
    - A per-site record of each input's ordered and delivered units. Explain shows the supplier's month across all its sites.
    - Members drift out of the organisation without recruitment, so in the timing run the start field made 2 lots a month by year 30. Balance (PL-M10) should read production against headcount.
    - Renumber `0006_supply` if PL-M3a.1 merges first with its own migration.

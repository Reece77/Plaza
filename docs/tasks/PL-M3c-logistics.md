# PL-M3c: Logistics (brief)

Dec 4, 2026 · drafted by the PL-M3c session from Reece's instructions of 2026-12-04; **approved by Reece as drafted (2026-12-04): all ten defaults accepted**

**Goal:** product has to travel. Lots made in the producing region no longer reach the US Southwest by themselves. The player opens **routes**: named paths along the plaza edges of `plazas.yaml`, each using one method category from PL-M0b's `routes.yaml`. A route has an abstract capacity, cost, transit time, heat and seizure risk. Routine volume moves as monthly **flow**. A consignment worth more than a threshold that rises with the organisation's stage becomes a **named shipment**: a fixture with a route, a crew, a cargo, a departure month and an outcome (arrived, delayed, partly seized, seized, stolen), reported like a result. PL-M3b's flat transit cost gives way to real route costs. A route through an unaligned plaza pays a toll there, and plazas the player holds make the route cheaper and lower its risk. Sales in the market are paid in cash that is away from home, and that cash travels back as its own shipments, with their own risk. The Shipments screen lists fixtures and results. The Territory map draws routes, with Explain on cost, transit time and risk.

**ADRs:** PL-0002 §2 (shipments in transit resolve across months) and §3 (named versus flow), PL-0004 §2 (holding lowers cost and risk; another organisation's plaza costs a toll), PL-0008 (content rules, in full), PL-0009 (row 22 `shipment`, key `(shipment_id,)`; no new row), PL-0011 (about 4 named shipments a month at stage 3), PL-0003 (logistics and losses in the dirty book; cash away from home, question 6), PL-0005 (route heat and risk stored for it, not read), PL-0013 §4 (coordination multiplies logistics output); `sim-core` SC-0002, SC-0003, SC-0004, SC-0008, SC-0011 · **Spec:** §2.1 (Smuggler: lower transit risk), §3 (stage 2 unlocks named shipments), §4.2 (plan named shipments and pick routes), §8.1-8.4, §10.1 (logistics, losses), §10.3 (seizure losses), §17 (Shipments, Territory map; Explain) · **Reuse map:** §7 (logistics is new; TST `supply_chain/` lanes are PATTERN only) · **Roadmap:** PL-M3c, lane C ("route categories on the corridor, capacity, transit time, seizure risk; shipments as the season's fixtures"; depends on PL-M3b) · **Core:** `sim-core` v0.4.1, unchanged (PL-M4 moves to v0.5.0; see "Running beside PL-M4") · **Depends on:** PL-M3b and PL-M3a.1 (both merged) · **Lane:** C, beside PL-M4 (lane A)

## Out of scope

Heat and anything that reads it (PL-M5): a route's heat rating and its computed seizure risk are stored, shown and explained, but no draw reads them. Until PL-M5, every shipment is seized at one flat placeholder rate (question 4). Raids, investigations and the agency's attention to routes (PL-M5). Transit partners, deals and sit-downs (spec §8.3, §11.4): a toll is the only cost of an unaligned plaza, and the Smuggler's "route partner" waits for them. Rival-held plazas, conflict risk on a route, and theft attributed to anyone (PL-M7): "stolen" is a drawn outcome with no culprit. Fronts, laundering, the clean book, valuing inventory and asset seizure (PL-M4): product in transit is counted in lots only, as PL-M3b's stock is. Research on logistics or concealment (PL-M11). Delegated logistics (PL-M17). Other corridors, ports and maritime routes (PL-M14). No stubs for any of these.

## Content rules for this milestone (PL-0008)

Every new data line, comment, prompt, test name and screen string is under the guard (`tools/content_rules/`). In addition:

- A method is a **category** with five abstract ratings (`routes.yaml` as PL-M0b wrote it). Nothing anywhere says how a method works, how a crossing is made, or how cargo or cash is hidden or carried. A route's description is its geography and its method's name, nothing more.
- Route names are geography plus method category ("Highway 15 to Nogales, trucking"). No crossing is described below the level of a named crossing city (PL-0004 §5).
- Outcomes are reported as results ("partly seized: 35% of the cargo lost"). There is no scene, no method of detection, and no named official or agency unit. The agency is PL-M5's.
- Every capacity, cost, time, toll, rate and threshold is a balance-tuned fiction in lots and cents, tagged A. A lot is a game unit, not a weight.
- The milestone's data review (PL-0008 §6) is Reece's manual check below.

## Sub-tasks (commit after each)

1. **Route data.** Validated at load (sim-core `DataRegistry`), cross-checked by `check_consistency`, linted by the guard, and every value line tagged S, D or A (PL-M0b's tag guard covers the file already).
   - `routes.yaml` keeps its seven methods unchanged and gains a `routes:` catalogue (question 1). Each route has an id, a key, a name, a method, `path` (plaza keys from a producing-region plaza to a market plaza of `markets.yaml`, each step an edge of `plazas.yaml`) and `cash` (whether the route carries cash home, allowed only when the method carries cash). An `air` route lists only its two end plazas and is marked `direct: true` (question 2). The proposed catalogue, all A:

     | Id | Route | Method | Path | Cash home |
     | --- | --- | --- | --- | --- |
     | 1 | Highway 15 to Nogales | cross-border trucking | Culiacán, Hwy 15 (Sinaloa), Los Mochis, Hwy 15 (Sonora), Ciudad Obregón, Hermosillo, Nogales, I-19, Tucson | yes |
     | 2 | Nogales tunnel | tunnel | as route 1 | no |
     | 3 | Sonora to Yuma | cross-border trucking | as route 1 to Hermosillo, then San Luis Río Colorado, Yuma | yes |
     | 4 | Agua Prieta to El Paso | cross-border trucking | as route 1 to Hermosillo, then Agua Prieta, I-10, El Paso | yes |
     | 5 | Sierra to Juárez | cross-border trucking | Sierra Madre (Sinaloa), Sierra Madre (Chihuahua), Chihuahua, Ciudad Juárez, El Paso | yes |
     | 6 | Juárez tunnel | tunnel | as route 5 | no |
     | 7 | Parcels to Phoenix | mail and parcel | as route 1, then Phoenix (East Valley) | no |
     | 8 | Air to Phoenix | air | Culiacán, Phoenix (West Valley) (direct) | no |
     | 9 | Cash run, Tucson to Culiacán | cash smuggling | route 1 reversed | cash only |

     Maritime and semi-submersible keep their data rows but have no v1 route: the v1 map has no port pair (question 2).
   - `balance.yaml` gains a `logistics` section, all placeholders (A) until PL-M10:
     - each rating, mapped to a number: `capacity_lots` (a month's lots at full crew, rating 1-5), `cash_capacity_cents` (cash a month, rating 1-5), `cost_cents_per_lot_hop` (cost rating 1-5), `transit_months` (transit-time rating 1-5, from 0 to 2), and `risk_bp` (seizure-risk rating 1-5, stored only);
     - `bulk_bp` by product bulk 1-5 (scales a lot's cost; replaces PL-M3b's `transit_cents_per_lot`, which is removed);
     - path terms: `risk_per_hop_bp`, `long_route_hops` with `long_route_extra_months`, `toll_bp` (of the cargo's value, per unaligned plaza passed), `held_cost_bp` and `held_risk_bp` (the cut per held plaza on the path), and `cash_cost_bp` (a cash run's cost, as a share of the cash moved);
     - crew: `role_weight` (courier 1.0, cell leader 0.5, others 0.25), `crew_needed` by method, `uncrewed_bp` (the capacity share a route keeps with no crew) (question 3);
     - outcomes: `seizure_bp` (flat, question 4), `partial_bp` with `partial_share_bp` (a range), `stolen_bp`, `delayed_bp`, with crew terms that lower theft and delay;
     - naming: `stage_members` (20, 60, 200: spec §3) and `named_threshold_cents` by stage, separately for cargo and cash (none at stage 1; question 5);
     - the start: `start_route` (1), and the Smuggler's `smuggler_risk_bp` and `smuggler_cost_bp` (question 7).
   - `accounts.yaml` gains `D1050_cash_away` ("Dirty cash away from home", asset, dirty book; question 6). Route costs and tolls post to `D5200_logistics` (dimension `kind`: `haul`, `toll`, `cash_run`). Seized and stolen cash posts to `D5500_losses`. Nothing else in the chart changes.
2. **The logistics sub-state.** Register a `logistics` sub-state, with records sorted by id:
   - **open routes**: catalogue route id, crew unit (or none), a load per product (lots a month, or "all it can carry"), whether it carries cash home, the turn it opened, and last month's figures for display and Explain (capacity, lots moved by product, cash moved, cost, tolls, transit months and stored risk);
   - **consignments in transit**: id (SC-0002 ids), route, kind (`cargo` or `cash`), product, lots and their mean quality, or cents for cash, departure turn, due turn, whether it is named, the crew at departure (unit, weighted crew, crew factor), and for a named one its drawn outcome and share, held until it is due;
   - **results**: every named shipment once resolved, with its outcome, the lots or cents lost, and the month (the season's fixture list; kept whole);
   - **stock by place**: PL-M3b's product stock becomes the **home stock** in the producing region. A new **market stock** holds lots that have arrived, by product, with lot-weighted quality (question 8).
   - A new game opens the start route uncrewed, carrying cash, with "all it can carry" for every product (question 7). Saves from before this milestone gain it in their first month, as `ensure_suppliers` did. Turn 0 draws nothing new.
3. **The player's actions** (spec §4.2), through the action dispatcher and `POST /actions`. Each is refused with a domain error and no change when a rule is broken:
   - `open_route(route_id)` and `close_route(route_id)`. Closing is refused while a consignment on the route is in transit. A route may open whatever the holders on its path; tolls are its price (question 9);
   - `assign_route_crew(route_id, unit_id | None)`: a crew or cell works the route. A unit crews at most one route, and a unit crewing a site cannot crew a route, nor the reverse (question 3). Its plaza assignment is unchanged. Dissolving a unit clears its route, as `tidy_sites` does for sites;
   - `set_route_load(route_id, product, lots | "all")` and `set_route_cash(route_id, on | off)`, the latter only on a route whose method carries cash.
4. **The logistics phase** (PL-0002's `logistics` phase, already registered as a no-op after `production`).
   - **Route terms** each month, from data and this month's map, in route id order. Hops are the plazas on the path after its head; a direct route has 1.
     - **Capacity** = `capacity_lots[rating]` × crew term × coordination (PL-0013), in whole lots. The crew term is `uncrewed_bp + (10,000 − uncrewed_bp) × min(1, W / crew_needed)`, where W is the role weights of the active members working the route (PL-M3b's rule for who works a unit's job).
     - **Haul cost per lot** = Σ over hops of `cost_cents_per_lot_hop[rating]` × `bulk_bp`, less `held_cost_bp` on each hop into a held, uncontested plaza.
     - **Toll** = `toll_bp` of the cargo's value for each unaligned plaza on the path, the head included. A claim or a contested held plaza pays no toll and gets no cut (question 9). Value is lots × the product's reference price.
     - **Transit months** = `transit_months[rating]`, plus `long_route_extra_months` when hops exceed `long_route_hops`.
     - **Stored risk** = `risk_bp[rating]` + `risk_per_hop_bp` × hops, less `held_risk_bp` for each held, uncontested plaza (and the Smuggler's cut on the start route), clamped to 0-10,000. It is stored for PL-M5 and read by nothing.
   - **Arrivals first.** Each consignment due this month resolves. Cargo joins the market stock, and cash posts debit `D1000_cash`, credit `D1050_cash_away`, less what its outcome lost. A delayed named shipment's due turn moves one month and it resolves then. Each named result goes to the results list and the inbox.
   - **Cargo departures.** For each open route in id order, then each product in id order: lots = min(the load, home stock, the route's capacity left). One consignment per route, product and month. The haul cost and tolls are paid at departure (debit `D5200_logistics`, credit `D1000_cash`). As with payroll and site running costs today, a phase never checks cash, so dirty cash at home may go negative. Only player actions are refused for want of cash.
   - **Named or flow** (question 5). A consignment is **named** when its value is at least the stage's `named_threshold_cents`. The organisation's stage comes from its active members against `stage_members`; at stage 1 nothing is named.
     - A **flow** consignment loses `seizure_bp` of its lots (whole lots, rounded down, no draw) and arrives after the route's transit months. Lots arriving in the departure month (transit 0) reach this month's market.
     - A **named** consignment draws its outcome at departure, on row 22 `shipment`, key `(shipment_id,)`. It always draws the same number of values (the outcome uniform, then the share uniform), so a draw never depends on the result. The outcome comes from cumulative bands: seized (`seizure_bp`), partly seized (`partial_bp`, losing a drawn share), stolen (`stolen_bp`, lowered by the crew term), delayed (`delayed_bp`, lowered by the crew term), and otherwise arrived. It is reported at its due month, like a fixture.
   - **Cash home.** For each open route carrying cash, in id order: cents = min(`D1050_cash_away`'s balance not yet in transit, `cash_capacity_cents[rating]` × crew term). The cash run's cost is `cash_cost_bp` of the cents plus tolls on the cents (debit `D5200_logistics`, credit `D1000_cash`). Above the stage's cash threshold the run is a named cash shipment with the same outcome draw. Otherwise it is flow, losing `seizure_bp` of its cents. Lost cash posts debit `D5500_losses`, credit `D1050_cash_away`.
   - **Sales change** (PL-M3b's `sales_month`, an integration edit in a merged lane's file). Sales sell from the **market stock**, not home stock. Proceeds post debit `D1050_cash_away`, credit `D4000_sales`. PL-M3b's flat transit entry is removed. Demand draws are unchanged (they never depended on play).
   - **Inbox:** a log item for each named result; a route that ran out of capacity with stock waiting; the first cash home; and a crew falling below half its need.
5. **Plaza's providers for the core's interfaces.** `LogisticsKpis`, a `KpiProvider`, puts these on the snapshot: `lots_shipped`, `lots_lost`, `named_shipments`, `cash_home_cents`, `cash_lost_cents`, `cash_away_cents` and `logistics_cents`. Route flow is not a `WorkSource`: it moves stock and cash between places and makes no money. An addendum to `docs/reports/PL-M3a-core-interfaces.md` says so.
6. **Explain** (spec §17). These are pure functions from the numbers the phase uses and displayed values only:
   - **Cost**: the haul per hop with each held plaza's cut, the bulk factor, each toll and the plaza that charged it, and the cash run's cost;
   - **Transit time**: the method's months and the long-route term;
   - **Risk**: the method's base, the hops term, each held plaza's cut and the Smuggler's, the stored total, and the line "not yet read: seizures use the flat rate of X% until PL-M5" with that rate;
   - **Capacity**: the method's lots, the crew (W of `crew_needed`), coordination.
7. **Persistence.** Alembic schema v7 (`0007_logistics`) holds open routes and their loads, consignments in transit, results, market stock and the last month's route figures. Mappers go both ways, with the round-trip test. Every new table is written through PL-M3a.1's **row sync** (`plaza/db/rows.py`): rows are written only when they change. A test checks that writing an unchanged state writes 0 rows and that a month writes only the rows that moved. Update `docs/data-dictionary.md`. If PL-M4 merges first with its own `0007`, this one is renumbered onto it.
8. **API and CLI.**
   - `GET /api/saves/{slug}/routes`: the catalogue, with each route's path, method ratings, whether it is open, its crew, its loads and its month's terms. `GET /api/saves/{slug}/routes/{id}/explain/{cost|transit|risk|capacity}`.
   - `GET /api/saves/{slug}/shipments`: consignments in transit (fixtures, with expected arrival) and named results, filterable by route, kind and outcome, plus the month's flow by route.
   - `GET /api/saves/{slug}/map` gains routes as plaza-key paths.
   - The new actions go through `POST /api/saves/{slug}/actions`.
   - `plaza inspect` prints open routes, cargo in transit, cash away and the month's named results.
   - Regenerate OpenAPI and the client.
9. **Front end** (spec §17): dark shell, TanStack tables, keyboard reachable.
   - **Shipments**: fixtures (in transit, due month, route, cargo, crew, named or flow) and results (outcome, lost), a monthly flow table by route, and cash away against cash in transit.
   - **Territory map**: open routes drawn along their edges, marked by method, with the route's tolled and held plazas marked and an inactive catalogue route shown faint. A route panel shows the terms, Explain on cost, transit time, risk and capacity, and the actions (open, close, crew, loads, cash).
   - Overview gains a Logistics card (lots shipped, named results this month, cash away).
   - Playwright smoke test `m3c.spec.ts`: open a route, crew it, set a load, continue, see a flow arrival and a sale, open each Explain, and see a named result on Shipments. The last uses a fixture save at stage 2.
10. **Calibration of the named threshold** (PL-0011). A reference script runs at stage 3 (60+ members, recruitment from PL-M3a.1's load player, three sites, four open routes, one of them carrying cash). Over seeds 1-10 it averages **3 to 5 named shipments a month**, cargo and cash together, in its stage-3 months. `named_threshold_cents` is tuned to land there. Stage 2's threshold is set so that a stage-2 reference averages 1 to 2. The readings go in Decisions made.
11. **Guards and snapshots.**
    - Unit tests cover data loading and consistency (every path follows edges, starts in the producing region and ends at a market plaza; `cash` only on cash methods; direct only for air); each action's rules and refusals; the route terms (capacity, haul, tolls, held cuts, transit, stored risk); stage; named versus flow; arrivals, delay, losses; cash home; the entries; the KPIs; and that each Explain sums to the value shown.
    - Content: the guard passes on every new file and string. A test holds that a route row carries only its name, method, path and flags, with no free-text field.
    - Seeded tests: the same seed and actions give the same outcomes. One shipment's draws do not change when another route opens. Flow draws nothing. The outcome draw count is fixed.
    - Hypothesis properties: every logistics entry balances in the dirty book; home stock, market stock and lots in transit are never negative; lots are conserved (made = home + in transit + market + sold + lost); cash is conserved (sales = away + in transit + home-bound arrived + lost); a route never carries more than its capacity; stored risk stays in 0-10,000; attributes stay 1-20.
    - Hidden values: the full API dump test covers the new endpoints. No new hidden value is added. A supplier's reliability stays unserved.
    - Turn time: 360 months with sites, routes and named shipments running, measured as PL-M3b decision 16 did. The logistics mapper's writes per quiet month are counted.
    - Golden seeds 1-3 and the state cache are re-recorded once, because sales now go through routes and cash comes home. Before re-recording, on all three seeds over 120 months against `main`: members, org, recruitment and territory sub-states, production (output, quality, deliveries) and payroll are identical. Only sales timing, logistics costs and cash location differ. The reason goes in `CHANGELOG.md`.

## Running beside PL-M4

PL-M4 (lane A) owns the books, fronts and laundering, and moves to sim-core v0.5.0. This milestone adds one dirty-book asset account (question 6) and nothing else in the chart, and touches no front, laundering or clean-book code. When PL-M4 merges, I bring `main` into this branch **by a merge commit, not a rebase**: the branch is pushed, and CLAUDE.md forbids force-pushing. I renumber the migration if needed and run the golden and state-cache checks. If the merge alone moves no result beyond what PL-M4 itself re-recorded, nothing is re-recorded a second time. If results move, I re-record once more, with the reason in `CHANGELOG.md`.

## Acceptance criteria

- [ ] The route catalogue loads from `routes.yaml`; each route follows plaza edges from the producing region to a market plaza, using one method category with abstract ratings; the guard passes (tests).
- [ ] The player can open, close, crew, load and set cash on a route; every refused action changes nothing (tests, state digest).
- [ ] A route's capacity, haul cost, tolls, transit months and stored risk follow the map: an unaligned plaza on the path adds a toll, and a held plaza lowers cost and stored risk (tests).
- [ ] Routine volume moves as flow at the flat loss with no draw; consignments above the stage's threshold are named, draw their outcome on row 22, and resolve as arrived, delayed, partly seized, seized or stolen at their due month (seeded tests).
- [ ] PL-M3b's flat transit cost is gone; sales sell only lots that have arrived; their proceeds are cash away from home that returns on cash runs with their own outcomes; every entry balances and lots and cash are conserved (tests, properties, the 360-month cash identity).
- [ ] At stage 3 the reference averages 3 to 5 named shipments a month over seeds 1-10 (calibration run, recorded).
- [ ] Shipments screen and the routes on the Territory map work by keyboard, with Explain on cost, transit time, risk and capacity summing to the values shown (Vitest, Playwright).
- [ ] New tables are written through the row sync, rows only when changed (test); turn time over 360 months measured and recorded.
- [ ] `make check`, `make e2e` and CI's `check`, `e2e` and `determinism` green; golden snapshots and the state cache re-recorded once with a CHANGELOG line (and again only if PL-M4's merge moves results).
- [ ] Merged through a pull request with `Milestone-Tag: pl-m3c-done`.

## Manual check (Reece)

Start a game as a Smuggler. On the Territory map, the start route runs from Culiacán to Tucson by trucking. Its tolled plazas are marked, and Explain on risk shows the Smuggler's cut and the flat rate that applies until PL-M5. Continue: lots leave the home stock, arrive a month later and sell, and cash comes home a month after that. Claim Culiacán and see the route's cost and stored risk fall. Make a crew of couriers and assign it to the route, and see its capacity rise. Grow past 20 members and open the Juárez route. When a consignment crosses the threshold, it appears on Shipments as a fixture, and its result is reported at its due month. Read `routes.yaml`'s catalogue and the `logistics` section of `balance.yaml` as the milestone's data review (PL-0008 §6). Close and reopen the save.

## Questions for Reece (each with a proposed default)

1. **Routes as a catalogue.** *Default:* `routes.yaml` gains the nine routes above as data. The player opens and closes them, so every route is reviewed as data and drawn on known edges. *Alternative:* the player builds a route by choosing a method, an origin and a market plaza, and the engine takes the shortest legal path along edges. This needs per-edge method rules, which the map does not have.
2. **Methods in v1.** *Default:* maritime and semi-submersible have no v1 route (the map has no port pair; they arrive with PL-M14's corridors). Air is a **direct** route: only its two end plazas count for tolls, holdings and hops. Each route uses one method throughout, and its ratings stand for the whole route. *Alternative:* split routes into legs with a method each.
3. **Crews.** *Default:* a route runs without a crew at `uncrewed_bp` (placeholder 5,000) of its capacity. A crew raises capacity to full and lowers theft and delay. Members are weighted by role (courier 1.0, cell leader 0.5, others 0.25), not skill, as in PL-M3b's question 2. A unit crews one site or one route, not both. Its plaza assignment is unchanged, so it still counts for presence where it works. *Alternative:* a route needs a crew to run at all.
4. **Seizure before PL-M5.** *Default:* every named shipment, cargo or cash, is seized at one flat `seizure_bp` (placeholder 500, 5%). Flow loses the same share deterministically. Each route's computed risk is stored, shown and explained, and nothing reads it until PL-M5. Partial seizure (placeholder 600, losing 20-60%), theft (300) and delay (800) are flat too, with theft and delay lowered by the crew term. *Alternative:* draw seizure from each route's stored risk at a damped scale now.
5. **What is named.** *Default:* one consignment per route, product and month. It is named when its value at the reference price reaches the stage's threshold. Cash runs use their own threshold. Stage comes from active members (20, 60 and 200, spec §3). At stage 1 nothing is named (spec §3: named shipments unlock at stage 2). PL-0011's "about 4 a month at stage 3" counts cargo and cash together, calibrated by sub-task 10. *Alternative:* the player plans named shipments one by one, and flow is everything else.
6. **Cash away from home.** *Default:* one new dirty-book asset account, `D1050_cash_away`. Sales credit income against it, and cash runs move it to `D1000_cash`. Payroll, supply and upkeep still pay from `D1000_cash`, so cash stuck in the market is a real constraint. This is the only change to the chart, and it touches no front or clean-book account (PL-M4's). *Alternative:* keep one cash account with a `place` dimension. This needs no chart change but makes "cash at home" a dimension sum.
7. **The start.** *Default:* a new game opens route 1 (Highway 15 to Nogales, trucking, carrying cash), uncrewed, at "all it can carry". The Smuggler's "lower transit risk" (spec §2.1) is a cut to the start route's stored risk and its cost. The "route partner" waits for transit partners (§8.3). *Alternative:* no start route. The player opens the first one, and sells nothing until then.
8. **Where stock is.** *Default:* stock has two places. **Home** is every site's output, organisation-wide, as PL-M3b keeps it. **Market** holds what has arrived. Hauling from a site to the route's head is not modelled. *Alternative:* stock per site, with a route drawing only from sites in plazas on its path.
9. **Tolls and holdings.** *Default:* each unaligned plaza on the path, the head included, charges `toll_bp` (placeholder 300, 3%) of the cargo's value, or of the cash. Each held, uncontested plaza cuts the hop's cost by `held_cost_bp` (3,000) and the stored risk by `held_risk_bp` (150). A claim or a contested held plaza does neither. A route may open with no plaza held. *Alternative:* a route may open only when its head plaza is held.
10. **sim-core.** *Default:* stay on v0.4.1. Nothing here needs a core change. When PL-M4 lands v0.5.0, it arrives through the merge from `main` (see "Running beside PL-M4"). Any defect goes to you.

## Reece's decisions (2026-12-04)

All ten defaults accepted as written ("Accept").

## Notes for the session

- `simcore` is used as released: the ledger, `RngFactory`, the phase registry and `KpiProvider`. sim-core is never edited.
- PL-M3b's `sales_month`, stock and `tidy_sites`, and PL-M2's `dissolve_unit`, gain this milestone's rules. These are integration edits in merged lanes' files (TST rule 8 by analogy). Members' persistence and the row sync are used, not changed.
- Nothing in PL-M4's lane is touched: no front, laundering, clean-book or core-upgrade code.
- No new dependency. Routes are drawn in the existing hand-drawn SVG map.
- Placeholder numbers are recorded with their values in Decisions made; tuning is PL-M10's.

## Decisions made

1. **The phase's order: departures, then arrivals.** The brief listed arrivals first. Departures come first so that a route with zero transit months (air, the short sierra route) delivers to the market in the month it leaves, and that market sells it the same month. A consignment that left earlier and is due this month resolves in the same pass, in shipment id order. Nothing draws in arrivals.
2. **Shipment ids.** Flow and named consignments share one counter (`next_shipment_id`, the key of row 22). A flow consignment that arrives in the month it leaves is never stored and takes no id. The Shipments screen's numbers therefore have gaps, which are the flow consignments between fixtures.
3. **Tolls at both ends.** As the brief says ("the head included"), every unaligned plaza on the path tolls, the market plaza too. A direct air route tolls at its two ends only.
4. **`route_full` on the first full month.** The inbox item fires when a route runs full with stock left at home and was not full the month before, including its first month.
5. **`market_month.transit_cents`** stays as a column, written as 0 (no schema change to PL-M3b's table). The Overview's margin subtracts the month's logistics costs instead.
6. **Calibration of the named threshold (sub-task 10).** The reference player is `tests/logistics_reference.py`: PL-M3a.1's load player recruiting to 90 (so it passes 60), for 240 months on seeds 1-10. It runs three sites in the home plaza: the start field worked by the root, plus a greenhouse and a small lab with crews of two. Its four routes are the start route carrying cash, plus Sonora to Yuma, Sierra to Juárez and Air to Phoenix. It spreads its cargo (each truck route takes at most 10 lots of a product a month, and air takes the rest).
   - Under the rules for one's own targets, I fixed the reference script, not the game. With the root crewing all three sites, only one worked (the root crews one site). With no spreading, the start route carried the whole month's output, so at most two or three consignments existed a month.
   - Readings (named a month, cargo and cash together, months in that stage over seeds 1-10):

     | Thresholds by stage 2 / 3 (cargo; cash) | Stage 2 | Stage 3 |
     | --- | --- | --- |
     | Placeholder: $20,000 / $50,000; $20,000 / $50,000 | 1.92 (no spreading) | 0.52 (no spreading) |
     | $20,000 / $20,000; $20,000 / $20,000 | 0.54 | 0.83 |
     | $10,000 / $5,000; $20,000 / $10,000 | 1.47 | 1.24 |
     | **$10,000 / $2,000; $20,000 / $5,000** (set) | **1.47** (1,220 months) | **3.76** (977 months) |
     | anything named | — | 4.94 |

   - Stage 3's threshold is therefore *lower* than stage 2's. Late-game production is small (about 20-30 lots a month per product, PL-M3b's scale), so about four named a month at stage 3 means naming most consignments. The brief's goal says the threshold "rises with the organisation's stage", which these values contradict. Reece accepted these values on 2026-12-05: the threshold falls from stage 2 to stage 3 for now, and PL-M10 restores a rising threshold once production grows. Stage 4 is not reached by any reference and repeats stage 3's values until PL-M10.
   - A nightly guard (`tests/integration/test_logistics_nightly.py`) holds stage 2 in 1-2 and stage 3 in 3-5.
   - After merging PL-M4 (missed pay and desertion) with the toll at 2%, the same thresholds read 1.04 at stage 2 (1,364 months) and 3.29 at stage 3 (831 months), both in band.
7. **The e2e fixture** (`tests/e2e_fixture.py`) plays the load player on seed 1 until the first named result and writes the save through the reference writer. With the calibrated thresholds, that result comes just after stage 3 begins, not at stage 2.
8. **Check against `main` before re-recording** (CHANGELOG): seeds 1-3, 120 months, both with no player and with the load player. Every sub-state but `supply` was identical, and within `supply` only the market months moved.
9. **Economics, and the toll lowered to 2% (Reece, 2026-12-05).** After merging PL-M4, dirty cash gates payroll. At the brief's 3% toll, a hands-off game first owed pay in month 52, 50 and 45 (seeds 1-3), and members deserted. Reece chose 2% from these readings (360 months, no player):

    | Toll a plaza | Pay first owed | Dirty cash at December 2035 |
    | --- | --- | --- |
    | 3% | months 52, 50, 45 | $4,875; $24,957; $13,520 |
    | **2%** (set) | never | $264,126; $284,471; $90,275 |
    | 1% | never | $511,774; $474,961; $291,214 |
    | 0% | never | $653,990; $609,093; $492,152 |

   The readings below were taken at 3%, before the merge.
   - On the start route the placeholder terms cost about 27% of cargo value in tolls (18% at 2%) (nine unaligned plazas at 3%). Cash runs pay the same tolls plus 2%, as the brief specifies. Haul is about 6% of a cannabis lot's value, and flow loses 5% of cargo and 5% of cash.
   - Over 360 months with no player, dirty cash at December 2035 is −$3,032, −$16,690 and −$110,665 on seeds 1-3, with $4,707, $2,139 and $5,666 still away from home. On `main` it was $850,037, $944,315 and $524,243.
   - Sierra to Juárez, from the home plaza, is cheaper and faster than the start route. Holding plazas on a path is the intended lever.
10. **Row sync and turn time.**
    - On the load player at month 100, logistics writes 6 rows a month: the meta row, one route and four consignments, against about 3,550 rows in all.
    - `make check-timing`: year 30 mean 88 ms, max 92 ms (limit 500). `make nightly-timing`: 360 months, mean 84 ms, p95 170 ms, max 253 ms (PL-M3a.1: 79 ms mean).
11. **`tests/load.py`** gains an optional headcount `target` (default unchanged, so PL-M3a.1's readings and fixtures do not move).

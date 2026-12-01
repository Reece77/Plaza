# PL-M0b: Seed data and the territory map (brief)

Dec 1, 2026 · written by the PL-M0b session from Reece's instructions of 2026-12-01

**Goal:** the v1 world as validated data, ahead of the systems that will use it: the 24-plaza map, the consumer market's demand indexes for 2006–2016, the three products, the route method categories, the fictional agency and the dated policy timeline, each value traceable to the v1 dossier and tagged S, D or A. A read-only territory map screen draws the map, so PL-M3a starts with data and a map component in hand.

**ADRs:** PL-0004 (territory: the map as data, sections 1, 2, 4, 5), PL-0006 (sections 1 and 6: one fictional agency), PL-0008 (content rules), PL-0011 (24 plazas, one agency); TST ADR-0008 (data validated at load) · **Spec:** §6.1, §6.2, §8.1, §9.1, §13.2, §15.2, §17 (Territory map) · **Research:** `docs/research/dossier-v1.md` sections 1–5 · **Core:** `sim-core` v0.1.0, unchanged · **Depends on:** PL-M0 (merged) · **Lane:** C (data and screens; PL-M1a may run beside it in lane A)

## Reece's instructions (2026-12-01)

- Seed data under the content-rules guard (ADR PL-0008), from the v1 dossier, each value tagged S, D or A in a comment:
  - `plazas.yaml`: the 24-plaza v1 map (producing region, northern border crossings, US Southwest market) with each plaza's kind and the edges between plazas;
  - `markets.yaml`: demand indexes 2006–2016, including the imported-cannabis decline after the 2012, 2014 and 2016 legalisation waves;
  - `products.yaml`: cannabis, methamphetamine, and fentanyl unlocking in 2013;
  - `routes.yaml`: route method categories with abstract stats;
  - `agencies.yaml`: one fictional agency;
  - `policy_shocks.yaml`: the dossier's dated 2005–2016 timeline, each entry verified against its source.
- Loaders and schema tests only; no simulation systems.
- A territory map screen spike: plazas and edges drawn from `plazas.yaml`, read-only, keyboard navigable, in the dark shell. No control or contest logic.
- Read-only: TST, Partner Track and sim-core. Report sim-core issues rather than working around them.
- Another Plaza session (PL-M1a, members) may run at the same time: stay out of people code.
- Merge with `Milestone-Tag: pl-m0b-done`.

## Out of scope

Control, holders, tax yield, local loyalty and contests (PL-M3a); prices, margins, bulk, heat values, precursors, sites and quality (PL-M3b); routes as built objects, capacity in units, shipments (PL-M3c); the agency's behaviour, budget mechanics, cases and informants (PL-M5); any phase that reads the policy timeline (PL-M10's history, PL-M12, PL-M13). No people, roles, skills or recruitment data (PL-M1a's lane). No schema change to the save, so no migration.

## Sub-tasks (commit after each)

1. **Schemas and loader.** Pydantic models for the six files in a new module `plaza/sim/world_data.py`, registered as six more sections of sim-core's `DataRegistry` beside PL-M0's three, with typed access on `GameData`. Cross-file checks (a market's plazas exist and are in its zone, every demand series names a product, every shock names a declared source). A tag guard: every value line of the six files carries an `[S]`, `[D]` or `[A]` tag in its comment.
2. **`plazas.yaml`.** 24 plazas in three zones (producing region, transit corridor with the northern border crossings, US Southwest market), each with an int id, a key, a name, its state and country, a kind from PL-0004 (district, crossing, port, corridor segment) and a drawing position at city level; undirected edges by key. Checks: unique ids and keys, edges between known plazas, no loops or duplicates, the map is connected, and every crossing joins a Mexican and a US plaza.
3. **`products.yaml` and `markets.yaml`.** The three products with kind and unlock month; the US Southwest market with its share of national demand and a yearly demand index per product, 2006–2016, beside the RAND national spending it is derived from.
4. **`routes.yaml` and `agencies.yaml`.** The seven method categories of spec §8.1 with ratings 1–5 for capacity, cost, transit time, heat and seizure risk and what each carries; one fictional US federal agency with its jurisdiction, research branch names (PL-0006 §1) and starting priorities.
5. **`policy_shocks.yaml`.** Every dated entry of dossier §3, with its month, precision, a news-level title, the dossier's game effect as text, its source and a verification note. Each date was checked against its source in this session; where the source does not carry it, the entry says so and its tag drops to A.
6. **API.** `GET /api/saves/{slug}/map`: zones, plazas and edges from `plazas.yaml` (static now; PL-M3a adds holders and control to the same response). OpenAPI and the generated client.
7. **The territory map screen.** `Territory map` in the in-game navigation: an SVG of plazas (shaped by kind, coloured by zone) and edges, with a table of plazas beside it. One tab stop; the arrow keys move to the nearest plaza in that direction, Home and End to the first and last, and the selected plaza's details (kind, zone, state, neighbours) show in a panel. Vitest for the keyboard navigation; the Playwright smoke test opens the map and walks it by keyboard.
8. **Docs.** This brief's Decisions made, `docs/tasks/README.md`, `CHANGELOG.md`.

## Acceptance criteria

- [ ] The six files load through the `DataRegistry` at start-up; each invalid-data case fails at load (test per file).
- [ ] The map has 24 plazas in the three zones, is connected, and every crossing joins Mexico and the US (test).
- [ ] Demand indexes cover 2006–2016 for cannabis and methamphetamine and 2013–2016 for fentanyl; imported cannabis follows the national index to 2013 and falls after the legalisation waves (test); fentanyl unlocks in 2013 (test).
- [ ] Every value line in the six files carries an S, D or A tag (test); every policy shock carries its source and verification note (test).
- [ ] The content-rules guard passes on the new data, code and this brief.
- [ ] The territory map screen draws every plaza and edge, is reachable from the navigation, and can be walked by keyboard alone (Vitest and Playwright).
- [ ] Golden snapshots and the state cache unchanged (no simulation change).
- [ ] `make check` and `make e2e` pass; CI's `check`, `e2e` and `determinism` green; merged with `Milestone-Tag: pl-m0b-done`.

## Manual check (Reece)

Open a save, press the Territory map entry (or its number key), walk the map with the arrow keys and read each plaza's panel. Read the six data files and their tags as the milestone's data review (PL-0008 §6).

## Decisions made

To be filled in as the session works.

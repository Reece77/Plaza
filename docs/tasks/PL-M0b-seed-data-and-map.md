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

1. **Commits.** Sub-tasks 1 to 5 share one commit: the schemas, the six files and their tests were written and checked together. Sub-tasks 6 and 7 have a commit each.
2. **Where the schemas live.** `plaza/sim/world_data.py`, not `data_models.py`, so a parallel PL-M1a touches as little of the same file as possible: `data_models.py` gains one line in `SECTIONS` and six `GameData` properties. Cross-file checks (`check_world`) run in the loader after the `DataRegistry` has validated each section, and fail as `InvalidDataError`.
3. **Tags.** Each value line carries `[S]`, `[D]` or `[A]` in its comment; a line holding several kinds of value names each (`[S] spend, [D] indexes`). Ids, keys, names, titles, roles, sources, URLs, verification fields and references to another entry are labels and carry none. `tests/unit/test_world_data.py` fails on an untagged value line, and its own fixture shows the check bites.
4. **The map.** The dossier has no map section, so the choice of plazas, their kinds, the edges and the positions are design, tagged A; the places are public geography at the level of states, cities, highways and crossings (PL-0004 section 5). Eight plazas a zone: the producing region is the Sierra Madre Occidental and the Sinaloa coast (Culiacán, Mazatlán as the port, Los Mochis, Durango, the Sierra Madre in Sinaloa, Durango and Chihuahua, and Highway 15 in northern Sinaloa); the transit corridor is Sonora and Chihuahua with four crossings (Nogales, Agua Prieta, San Luis Río Colorado, Ciudad Juárez); the market is Tucson, Phoenix's East and West Valley, Yuma, El Paso, Albuquerque and the Interstate 19 and 10 segments. A crossing is one plaza in the transit corridor, counted Mexican, joined to one Mexican and one US plaza (a validation rule). 28 undirected edges follow the main highways. Positions are latitude and longitude to 0.1 degree, for drawing only. Plaza ids are 1 to 24 in zone order.
5. **The market.** One market, `us_southwest`, at 1,750 bp of national demand (dossier 5: 15-20%, A). Each demand point keeps RAND's national spending (S) beside the index derived from it (D), and a test recomputes every national index from the spending.
6. **Imported cannabis (A, proposed default; Reece to confirm).** It follows the national index to 2013. Each legalisation wave then adds its own 12.5% a year decline (the midpoint of dossier 4's 10-15%), compounding, from the year it bites: the 2012 votes from 2014 (Colorado's first retail sales, January 2014), the 2014 votes from 2015, the 2016 votes from 2017 (after v1's span, so held as data only). The index runs 129 (2013), 113, 87, 66 (2016) against a national 159, 150, 153. From 2009 to 2016 that is a fall of 43%, short of the Texas Tribune's "more than half" for Border Patrol seizures (FY2009 to August of FY2016); one 12.5% rate from 2014 alone would give 24%. Tuning to the seizure target belongs to the balance milestone (PL-M10).
7. **Fentanyl.** Unlocks January 2013, as Reece instructed and as the dossier anchors it. The spec's section 6.1 says "the late 2010s"; the spec is a copied design-pack file and stays unchanged, so the conflict is reported to Reece for the Claude doc. Its index is 2013 = 100, derived from the CDC rates (1.0, 1.8, 3.1, 6.2 per 100,000): 100, 180, 310, 620 (D), and a test ties the index to the rates stored on the shock.
8. **Products** carry kind, unlock month and the spec's role text only; margin, bulk, heat and precursors are PL-M3b's.
9. **Routes.** The seven categories of spec 8.1 with ratings from 1 to 5 for capacity, cost, transit time (5 is slowest), heat and seizure risk, and what each carries (product, cash or both). All A: no real figure stands behind any rating.
10. **The agency.** The Federal Narcotics Directorate (FND), a name chosen to match no real US agency; `fictional: true` is required by the schema. Budget index 100 in 2006 and priorities of 5,500 bp cannabis, 4,500 bp methamphetamine and none on fentanyl, all A for PL-M5 to tune. Research branches are PL-0006 section 1's four names.
11. **The policy timeline.** 18 entries from dossier 3's 15 rows: Mérida is split into its announcement and its signing, and the 2014 retail sales into Colorado and Washington. Year-only entries are dated to January (A); FY2009 is dated October 2008. Yearly series ride on their entry as integers (deaths a year; synthetic-opioid deaths per million). Every entry was checked against its source on 2026-12-01 and records the result:

   | Entry | Result | Finding |
   | --- | --- | --- |
   | Mexican precursor import limits, 2005 | not in source | The timeline starts in 2006; general 2005 restrictions are not tied to Mexico. Date A. |
   | Combat Methamphetamine Epidemic Act | confirmed | Signed 9 March 2006; last provisions 30 September 2006. |
   | Military operation, December 2006 | confirmed | 11 December 2006. |
   | Extraditions from January 2007 | partly | One extradition on 20 January 2007; "large-scale" is not in the source (A). |
   | Deaths 2007-2010 | confirmed | All four figures; the Mérida article gives lower ones for 2007-2008. |
   | Methamphetamine dip 2007-2008 | not in source | The NDIC page refused the request (HTTP 401). A. |
   | Mérida announced | confirmed | 22 October 2007; US$1.6bn for three years. |
   | Mexican precursor ban, 2007 | partly | The dossier's import ban for 2008 and use ban by 2009 are not in its source; the pseudoephedrine article dates a ban on use and trade to 23 November 2007. A. |
   | Mérida signed | confirmed | 30 June 2008. |
   | Border Patrol seizures FY2009-FY2016 | confirmed | More than half, to August of FY2016; no yearly figures. |
   | Methamphetamine rebound 2009 | not in source | NDIC page unavailable (401). A. |
   | Fragmentation and 2011 peak | partly | April 2011 was the deadliest month to then; no fragmentation or yearly peak stated. A. |
   | Colorado and Washington votes | confirmed | 6 November 2012 (Amendment 64 article). |
   | Synthetic opioid deaths | confirmed | 1.0, 1.8, 3.1, 6.2 per 100,000; 63,632 deaths in 2016. |
   | Colorado retail sales | confirmed | 1 January 2014 (the dossier had this A). |
   | Washington retail sales | partly | Licences issued for July 2014; no first day of sales. A. |
   | Oregon, Alaska, District of Columbia votes | confirmed | November 2014. |
   | California, Nevada, Massachusetts, Maine votes | confirmed | The November 2016 general election. |

   A test holds that a confirmed entry's date is tagged S and a not-in-source entry's A. Four sources are added to the dossier's list (Mérida Initiative, pseudoephedrine, Amendment 64, Initiative 502), marked "added in PL-M0b". The dossier itself is a copied design-pack file and stays unchanged; the corrections are reported to Reece for its Claude doc.
12. **The map endpoint** is `GET /api/saves/{slug}/map`, per save although its data is static, so PL-M3a can add holders and public values without a new route. It serves each plaza's neighbours, so the front end derives nothing from the edges.
13. **The screen.** The SVG is one tab stop with `role="listbox"`, `aria-activedescendant` and an option per plaza. An arrow moves to the nearest plaza within 60 degrees of its direction, sideways distance counting double; every plaza is reachable from every other by arrows on the v1 map (checked once with the real positions). Labels take the side, right or left, that clips and overlaps least, chosen greedily by id. Enter and Space keep their global meaning (Continue); the map uses neither. Two crossing names are shortened to fit the map ("Agua Prieta crossing", "Ciudad Juárez crossing"); the panel shows both states.
14. **No save change.** No migration; golden snapshots and the state cache are unchanged.

**Reported to Reece.** No sim-core issue was found; v0.1.0's `DataRegistry` took six more sections unchanged. Dossier corrections for its Claude doc: the 2007 precursor ban (decision 11), the four unverified entries and the NDIC source's 401, Colorado's retail date now sourced, and the spec's "late 2010s" for fentanyl against the dossier's 2013 (decision 7). One proposed default to confirm: the imported-cannabis rule (decision 6).

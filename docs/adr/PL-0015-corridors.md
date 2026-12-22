## PL-0015: Corridors

- Status: **Accepted** (Reece, 2026-12-22, PL-M14 brief, all eight defaults). Proposed in the "Plaza v2 Design Pack v0.1" (Claude doc, section 3), whose text the first paragraph keeps unchanged. Not part of the v1 pack.
- Builds on: PL-0002 (phase order), PL-0004 (territory), PL-0006 (the fictional agency), PL-0008 (content rules), PL-0009 (the stream table, append-only), PL-0010 (conflict), PL-0019 (history); sim-core SC-0002, SC-0003, SC-0008, SC-0020

**The pack's decision (verbatim).** The map becomes a set of corridors joined at ports and crossings: v1's northern corridor, an Andean producing region, a Pacific maritime corridor and a Caribbean corridor, plus consumer markets in the US (Southwest, Midwest, East) and Europe. Each corridor has its own plazas, holders, agency presence and rivals. Imported products (PL-M7c) gain real sources: an Andean producer becomes a counterparty with territory. Far corridors run at flow fidelity until the player is present.

**How PL-M14 carries it out.**

1. **Regions and joins.** `corridors.yaml` declares the regions: four corridors, and (PL-M14b) three market regions. Every plaza belongs to one. An edge between two regions is a join, by sea (port to port) or by land. The Southwest stays inside the northern corridor. v1's plaza ids 1-24, edges and routes 1-9 never change; new ones are appended.
2. **Three states.** A region is *unentered* (one flow record), *trading* (the player has a route open through or into it: tolls and seizure odds on the player's shipments, still a flow) or *entered* (every plaza and rival runs as in v1). It is entered when the player's first claim or attack is made there (both need the region's plazas and rivals live), and stays entered. The northern corridor is always entered. v1's import lanes never make a region trading.
3. **The live map** is the plazas of the entered regions. Rivals' choices, area rules and members' familiarity read it. The player's claims, and the paths of the player's routes and lanes, read the whole map, because a claim across a join is how a region is entered.
4. **New state in new sub-states.** No existing sub-state gains a field, so a game that enters no region keeps every v1 sub-state byte for byte.
5. **Randomness.** Row **47 `corridor`**, key `(corridor_id,)`: an unentered region's month, with a fixed number of draws. Regional rivals are generated on row 34 `org_gen` with keys from 2000, clear of 0-4 and of the splinters' 1000+. Row 47 is appended here because PL-0009 is a hashed pack file; 45 and 46 are left to PL-M12 and PL-M19.
6. **Producers** keep their v1 records and draws, and gain plazas in their own countries. Territory touches their offers only once the Andean corridor is entered. The player never makes the imported product.
7. **War across regions** uses PL-0010's formula, with a projection factor on a side fighting outside its home region.
8. **Markets** (PL-M14b) have their own demand, prices, stock, caps, reputation, harm and cash away. One fictional European agency pursues European targets only.

**Consequences.** A far region costs almost nothing until the player goes there, and v1's balance holds until then. Entering a region is a one-way step that raises turn time, so the timing gate is read with every region entered. Flow figures are estimates and are shown as such.

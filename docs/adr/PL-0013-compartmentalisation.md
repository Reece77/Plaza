## PL-0013: Compartmentalisation against coordination

- Status: **Accepted** (Reece, 2026-12-01, PL-M2 brief question 2). Numbered 0013 because the design pack's proposed PL-0012 (product quantities) awaits Reece's review.
- Builds on: sim-core SC-0017 (`simcore.org`); reuse map §1.2 (`org/` row: "compartmentalisation against coordination is new"); spec §3, §11.2, §13.4

**Decision.**

1. **Levels.** Every cell has a compartment level: `open`, `standard` (a new cell's default) or `tight`. Crews, regions and the root have none: their members form the organisation's **open core**.
2. **Exposure** is whom a member can name, derived from the structure and never stored:
   - the leader knows everyone;
   - an open-core member knows the open core and every unit's leader;
   - a cell member (directly, or through a crew inside the cell) knows the cell, the chain of leaders above it and the leader, plus, by the cell's level: `open`, every member of the cells beside it (the same parent); `standard`, those cells' leaders; `tight`, nothing more.
   A member's exposure is the share of the other active members they can name, in basis points; a cell's is its most exposed member's. Tightening a cell never raises any member's exposure and changes no one outside the cell. PL-M5's informant reads exposure to bound what a flipped member gives the agency; PL-M3a to PL-M3c append the sites, routes and plazas a cell works to it without changing the member part.
3. **Coordination** is the price. A member's overhead, in basis points of their month, is the sum of: their cell level's overhead (`compartments.<level>.overhead_bp`, times `1 - seats.effects.security_overhead x e` of the head of security); `org.layer_overhead_bp` per layer of command between them and the leader (a unit's own leader is one layer less); and `org.overspan_overhead_bp` per report their supervisor carries above the span limit. It is capped at `org.max_overhead_bp`. The leader's is 0.
4. **Effects.** Overhead hours are added to a member's month (strain) and taken from its substantive hours (learning). The organisation's **coordination factor** (the mean of `1 - overhead` over the members besides the leader, a KPI, `coordination_bp`) is what production and logistics multiply onto output from PL-M3b and PL-M3c.
5. **Nothing draws.** Exposure and coordination are deterministic functions of the state; their numbers are placeholders in `balance.yaml`, tuned in PL-M10.

**Consequences.** Secrecy has a visible cost on the Organisation screen: a tight cell is safer from an informant and slower to work with. The head of security's seat is the lever that makes discipline cheaper.

## PL-0019: History to 2035

- Status: **Accepted** (Reece, 2026-12-19, PL-M13 brief, all defaults). Proposed in the "Plaza v2 Design Pack v0.1" (Claude doc, section 3), whose text the first paragraph keeps unchanged. Not part of the v1 pack; the pack's PL-0014 to PL-0018 are recorded by the milestones that build them.
- Builds on: PL-0002 (phase 1, world and policy shocks), PL-0006 (the fictional agency), PL-0008 (content rules), PL-0009 (row 36 `policy`), PL-0011 ("seeded shocks only after 2025"); dossier v2 sections 1, 5 and 7

**The pack's decision (verbatim).** Dated entries through 2025 at news level, each verified in the dossier; 2026–2035 generated from seeded cycles (enforcement surges, precursor controls, legalisation debates, technology eras) with probabilities in data. No forecast of real policy is presented as fact.

**How PL-M13 carries it out.**

1. **Dated history, 2006-2025.** `policy_shocks.yaml` holds every dated entry at news level, each value tagged S, D or A, each entry with its dossier section and a `verification` block (its source re-opened, or the dossier's own check where the source refuses). Organisations appear as counts; encrypted platforms and operations by generic labels; no person is named.
2. **Demand to 2025.** `markets.yaml`'s series run to 2025 by the dossier's stated rules; from 2026 each holds its 2025 index, moved only by generated legalisation steps.
3. **Generated years, 2026-2035.** `world_cycles.yaml` gives each cycle kind its yearly chance, cooldown, variants and effects. The calendar is a pure function of the save's seed and the data: for each year, in order, one stream `policy` (row 36) keyed `(year,)` at that January, a fixed four uniforms per kind in data order whatever the outcomes. Nothing about it is stored; it is recomputed where needed.
4. **No forecast as fact.** A generated entry names no real person, government office, statute, party or organisation: enforcement is the game's fictional agency, lawmakers and voters are generic, places are regions. Every generated entry is marked Generated wherever it is shown, and January 2026's report states that the world's events from 2026 are generated for the game and are not predictions. A unit test lints every variant against a list of real names.
5. **Effects use existing levers only:** the agency's budget, pressure, research points, per-product levels and era, and the cannabis demand step. Precursor supply effects are PL-M12's, attached to the same entry ids.

**Consequences.** The world after 2016 is history until 2025 and fiction after it, and the player can always tell which. Seeded years differ between seeds but replay exactly for one seed. The v1 window (2006-2016) does not move (`tests/unit/test_v1_window.py`).

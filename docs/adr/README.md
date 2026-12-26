# Architecture Decision Records

Each ADR records one decision agents must not re-decide. To change one, write a new ADR that supersedes it; never edit an accepted ADR's decision.

The PL ADRs are the design pack's "Plaza ADRs PL-0001 to PL-0008 v0.1" document (Claude doc, linked from `docs/README.md`), split one section per file as its status line says, each section's text unchanged. The pack's preamble and its closing "Ideas to expand" are kept verbatim below; joined in the order of the table (preamble, PL-0001 to PL-0008, PL-0011, PL-0009, PL-0010, ideas) the files reproduce the exported document byte for byte (sha256 `9529bdcc2f4c8b27e7e5837a482d14abb8f676fe05528eaa68455aba69535c69`, 16,896 bytes, exported 2026-11-27).

| ADR | Subject | Status |
| --- | --- | --- |
| [PL-0001](PL-0001-code-sharing.md) | Code sharing: depend on `sim-core` by tag (v0.1.0 for PL-M0) | Accepted, amended 2026-11-27 |
| [PL-0002](PL-0002-time-model.md) | January 2006 start, monthly turns, the December cycle, phase order | Accepted, amended 2026-12-01 (territory phase) |
| [PL-0003](PL-0003-two-book-ledger.md) | The two-book ledger: dirty and clean, laundering the only crossing | Accepted, amended 2026-12-01 (plaza upkeep and patronage) |
| [PL-0004](PL-0004-territory.md) | Territory: plazas on a map | Accepted |
| [PL-0005](PL-0005-heat.md) | Heat at four levels, slow decay | Accepted |
| [PL-0006](PL-0006-law-enforcement-adversary.md) | Law enforcement as an adversary | Accepted |
| [PL-0007](PL-0007-council-and-succession.md) | The council and succession | Accepted |
| [PL-0008](PL-0008-content-rules.md) | Content rules, enforced by a guard test | Accepted |
| [PL-0011](PL-0011-setting-decisions.md) | Setting decisions (questions 1-20) | Accepted |
| [PL-0009](PL-0009-rng-streams.md) | Plaza's stream table, 20-36 | Accepted |
| [PL-0010](PL-0010-conflict-resolution.md) | Conflict resolved abstractly, month by month | Accepted |
| [PL-0013](PL-0013-compartmentalisation.md) | Compartmentalisation against coordination (PL-M2; not part of the pack) | Accepted 2026-12-01 |
| [PL-0014](PL-0014-research.md) | Research as named modifiers: six branches, founding nodes for families and tiers, projects paid monthly, concealment decay, rivals' research (PL-M11; from the v2 pack, not a hashed file); stream `rival_research` 43 | Accepted 2026-12-20 |
| [PL-0015](PL-0015-corridors.md) | Corridors: regions joined at ports and crossings, flows until entered, producers with territory, markets by region (PL-M14; from the v2 pack, not part of the v1 pack); streams `corridor` 47 and `price` 35 | Accepted 2026-12-22 |
| [PL-0016](PL-0016-influence.md) | Influence and corruption: reach per plaza and institution, bought monthly; relief through `EffectType`; resets; informant risk and exposure; stream `influence` 44 (PL-M16; from the v2 pack, not part of the v1 pack) | Accepted 2026-12-20 |
| [PL-0017](PL-0017-delegation.md) | Delegation on sim-core v1.0.0's area machinery: five areas, owners, limits, proposals, the digest, Holiday (PL-M17; the v2 pack's proposal, not a hashed file); stream `automation` 42 | Accepted 2026-12-19 |
| [PL-0018](PL-0018-legitimacy-exit.md) | The legitimacy exit: the lawful group, four conditions, a review that can fail, scrutiny and asset tracing by nearness, the score; stream `asset_trace` 60 (PL-M19; from the v2 pack, not part of the v1 pack) | Accepted 2026-12-22 |
| [PL-0019](PL-0019-history-to-2035.md) | History to 2035: dated to 2025, generated after (PL-M13; from the v2 pack, not part of the v1 pack) | Accepted 2026-12-19 |
| [PL-0020](PL-0020-v1-rule-fixes.md) | v1 rule fixes: claims wait for wars, costs gated on cash, owed pay on departure, inventory valued, custody's personal work, colleague relationships (PL-M10c; not part of the pack) | Accepted 2026-12-19 |
| [PL-0021](PL-0021-leader-life-and-succession.md) | The leader's life: persona, stress, energy, clean wealth; the family as pressure points shown only as outcomes; adult heirs in the council's succession; death; dynasty mode to 2065; the owner's temper (PL-M18; not part of the pack); streams `leader_life` 50, `family` 51 | Accepted 2026-12-20 |
| [PL-0022](PL-0022-precursor-eras.md) | Precursor eras: dated and generated controls raise a precursor's cost, risk and tracking and suppliers leave; substitution families as founding nodes; the race and the first-through lead (PL-M12; not part of the pack); stream `precursor` 45 | Accepted 2026-12-22 |
| [PL-0023](PL-0023-sit-downs.md) | Sit-downs: the leader bargains with a rival, supplier, producer or council member over a few rounds of sim-core's conversations; a hidden zone, patience, four steps a term, costs and waits; stream `sitdown` 61 (PL-M15; not part of the pack) | Accepted 2026-12-26 |

## Inherited

sim-core's ADRs SC-0001 to SC-0011 and the TST and PT ADRs they inherit (listed in sim-core's `docs/adr/README.md` at tag `v0.1.0`) apply to Plaza as written. On technical matters they and Plaza's ADRs override the spec.

## The pack's preamble (verbatim)

# Plaza ADRs PL-0001 to PL-0008 v0.1

Nov 26, 2026 · @Reece DeHaan

**Status: all eight ACCEPTED by Reece (2026-11-26).** Second deliverable of PL-D0; each section becomes one file in `docs/adr/`. Format follows Partner Track's ADRs. "TST" is Tech Startup Tycoon; "PT" is Partner Track.

## The pack's closing section (verbatim)

## Ideas to expand

- PL-0009 RNG streams: reserve Plaza's id range now, before any code, as PT-0012 did.
- PL-0010 conflict resolution: the formula for wars and alliances deserves its own ADR before PL-M7.
- A threat-model note for PL-0008: list the ways an LLM draft could drift and the validator test for each.

# Plaza v2 Design Pack v0.1

Dec 12, 2026 · @Reece DeHaan

**Status: ACCEPTED by Reece (2026-12-20, PL-M11’s instructions); all eight questions at their defaults.** v2 design pack, written while v1 closes (Reece, 2026-12-12: keep building without waiting on the playtest). Destined for `docs/` beside the v1 pack. Every section is bound by ADR PL-0008's content rules.

## 1. Purpose and sequencing

**v2 goal: depth to 2035.** v1 is one corridor, 2006–2016, five products, and the full loop of people, territory, supply, books, heat, the agency, the council, rivals, wars and events. v2 runs the campaign to December 2035 and gives it the depth the concept promised: a research tree and precursor eras, several corridors and markets, corruption and influence, delegation everywhere, the leader's life and family, and the legitimacy exit.

**What v1 already built that the old roadmap put in v2:** wars and alliances (PL-M7b) and splinter groups (PL-M6 and PL-M7a). The old PL-M15 is therefore dropped, and its remaining parts (rival alliances' politics, wars across corridors) fold into PL-M14.

**Sequencing without the playtest.** v1 closes by data, not by waiting:

1. **PL-M9c** balance groundwork (running) and **PL-M9d** presentation (chronicle, statistics, onboarding, achievements).
2. **PL-M9b** moves Plaza to sim-core **1.0.0** with exact draws on, so balance is tuned on final draws.
3. **PL-M10** v1 balance from the 40-seed calibration runner and `docs/balance-targets.md`. Playtest verdicts, whenever they arrive, feed a short **PL-M10b** feel pass; they no longer gate v1.
4. **v1.0 release**, then v2 code starts. v2's design and dossier work (this pack) runs now, in parallel.

## 2. v2 roadmap

Same process as v1: one brief per milestone shown to Reece before code, up to three lanes, `Milestone-Tag:` trailers, golden and state caches re-recorded only with a CHANGELOG line, the year-30 timing gate, and content-rules review of every data file. All milestones target sim-core 1.x.

| Milestone | Lane | What | Depends on |
| --- | --- | --- | --- |
| **PL-M11, research tree** | A | six branches (production, logistics, concealment and counter-surveillance, finance, security and influence, organisation) as named modifiers with costs and research time; process families and equipment tiers become research nodes | v1.0 |
| **PL-M12, precursor eras and substitution** | B | dated control shocks on named precursors, substitution races between process families, suppliers' scheduling risk moving with eras | PL-M11 |
| **PL-M13, history to 2025, then seeded to 2035 (done, pl-m13-done)** | C | the dossier's dated policy and enforcement eras 2017–2025 pinned; 2026–2035 generated as seeded cycles of enforcement, substitution, legalisation debates and technology; fentanyl's displacement of heroin | v1.0 |
| **PL-M14, corridors and markets** | A | an Andean producing region (cocaine's own source, replacing the off-map producers), Pacific and Caribbean routes, consumer markets beyond the US Southwest (US Midwest and East, Europe through ports); wars and alliances across corridors | PL-M11, PL-M13 |
| **PL-M16, influence and corruption** | B | protection and corruption reach as abstract levels by plaza and institution, with cost, informant risk and exposure; political cycles; never a named real official | PL-M13 |
| **PL-M17, delegation everywhere (done, pl-m17-done)** | C | sim-core's automation: areas (production, logistics, laundering, security, recruitment), owners, money limits, one-offs as proposals, the monthly digest, Holiday | v1.0 |
| **PL-M18, the leader's life and succession** | C | sim-core's founder and family: persona, stress, family as pressure points (outcomes only), heirs and succession by council, dynasty after 2035 | PL-M17 |
| **PL-M19, the legitimacy exit** | B | clean-book businesses grown into a lawful group; scrutiny and asset-tracing risk; the exit scored as a win | PL-M16, PL-M18 |
| **PL-M20, v2 balance** | A | seeds 1–40, 30-year targets, all strategies, turn time, nightly | all of v2 |

**Critical path:** PL-M11 → PL-M14 → PL-M20. **Parallel from day one:** PL-M13 and PL-M17. The old PL-M15 (wars) is done in v1.

## 3. New ADRs (proposed)

Numbered from PL-0014 (PL-0012 was never used in the repository; PL-0013 is compartmentalisation).

**PL-0014: Research as named modifiers.** A node has a branch, a name, a cost in dirty cash and months, prerequisites, and modifiers on existing keys (`Yield III: +12% output`, `Concealment II: −10% route seizure odds`). Process families and equipment tiers become nodes. Concealment nodes decay as the agency's capability rises, so research is a race, not a ladder. Nodes describe effects, never methods (PL-0008).

**PL-0015: Corridors.** The map becomes a set of corridors joined at ports and crossings: v1's northern corridor, an Andean producing region, a Pacific maritime corridor and a Caribbean corridor, plus consumer markets in the US (Southwest, Midwest, East) and Europe. Each corridor has its own plazas, holders, agency presence and rivals. Imported products (PL-M7c) gain real sources: an Andean producer becomes a counterparty with territory. Far corridors run at flow fidelity until the player is present.

**PL-0016: Influence and corruption.** Influence is an abstract **reach** per plaza and per institution type (local police, customs, courts, politics), bought monthly, with a cost, an exposure value and an informant risk. Reach lowers specific odds (raid warnings, case stages, seizure odds) through EffectType. Political cycles reset part of it. No real person, office-holder or named institution of a real government is ever an actor (PL-0008).

**PL-0017: Delegation on sim-core automation.** Plaza builds delegation on sim-core v1.0.0’s area machinery (run\_areas, seats and authority, delegates and the hiring hook) in its own plaza/sim/automation/ package; no sim-core release has lifted automation, founder or family (PL-M17’s finding). A later lift, with PT and Plaza as its two callers, is adopted by its own milestone. Areas, owners, money limits and one-offs follow TST's §40 model; the digest is monthly. Hidden values never drive what a delegate shows.

**PL-0018: The legitimacy exit.** A win condition, not an ending screen: clean wealth above a threshold, held in lawful businesses that have run clean for a set number of years, with organisation heat in the low band and no open case on the leader. Scrutiny of fronts and asset tracing rise as the exit nears. The exit can fail.

**PL-0019: History to 2035.** Dated entries through 2025 at news level, each verified in the dossier; 2026–2035 generated from seeded cycles (enforcement surges, precursor controls, legalisation debates, technology eras) with probabilities in data. No forecast of real policy is presented as fact.

## 4. Spec additions by system

**Research (§15).** The Research screen shows the six branches as a tree with costs, months and prerequisites; one project per branch at a time; a researcher member's skill shortens time. The agency's own research (PL-M5b's capability levels) gains depth to match, so concealment decays.

**Precursor eras (§7).** Each named precursor carries a scheduling timeline. When a control lands, its cost and tracking rise and suppliers drop it; process families that accept substitutes become the race. Rivals research too, so the first organisation through a substitution wins share.

**Corridors and markets (§8–9).** The Territory screen gains a corridor selector and a world view. Far corridors run as flows until the player holds a plaza there. Each market has its own demand series, price, quality preference and agency presence. A cross-corridor war is fought plaza by plaza as in v1.

**Influence (§13.5).** An Influence screen: reach bands by plaza and institution type, monthly cost, and what each lowers, with Explain. Bought reach raises exposure, and a flipped member can expose it.

**Delegation (§11.3).** The Automation screen, the monthly digest and Holiday, as in TST. A weak delegate shows.

**The leader (§2).** Persona, stress, energy, family and heirs. Family appears only as relationships and outcomes in reports, never as targets of depicted harm (PL-0008). Succession by council, with heirs as candidates; dynasty mode after 2035.

**The legitimacy exit (§3).** A Legitimacy screen: lawful businesses, years clean, scrutiny band, asset-tracing risk, and the exit conditions with progress. Score adds clean wealth retained and years since the last case.

**Scope by release.** v3 keeps the world beyond these corridors, more agencies, scenarios and a shared-world link with TST and Partner Track.

## 5. Research dossier v2 plan

Public macro sources only, each fact tagged S, D or A, verified before it is pinned. Drafted by a research session, reviewed by Reece, filed as `docs/research/dossier-v2.md`.

| Section | Content | Likely sources |
| --- | --- | --- |
| Markets 2016–2025 | US spending by product after RAND's 2016 series; fentanyl's displacement of heroin; methamphetamine's rise | RAND, CDC NCHS overdose data, NSDUH |
| Europe | market sizes and trends for cocaine, cannabis, heroin and synthetics | EUDA (formerly EMCDDA) European Drug Reports |
| Producing regions | coca cultivation and production trends by country; opium trends | UNODC World Drug Reports and coca surveys |
| Corridors | seizure trends by region and route category (maritime, land, air) at news level | UNODC, CBP and EU summary statistics |
| Policy timeline 2017–2025 | precursor scheduling (including China's 2019 class-wide fentanyl scheduling), sanctions designations of organisations, encrypted-phone takedowns, extradition waves, legalisation by US state and country | official announcements and reputable news, named by date |
| Laundering eras | trade-based and digital channels as categories only; regulatory milestones | FATF reports at summary level |

The content rules hold throughout: no method detail, no real criminals or officials by name, and real governments only as sources of dated policy.

## 6. Questions for Reece (proposed default first)

1. **v1 without the playtest.** PL-M10 balances from data; playtest verdicts feed a later PL-M10b feel pass and do not gate the v1.0 release. *Default: yes.*
2. **Corridors in v2.** Four: v1's northern corridor, Andean production, Pacific maritime, Caribbean; markets US Southwest, US Midwest and East, and Europe. *Default: yes.*
3. **Europe as a market.** Reached by maritime routes through ports, with its own agency (fictional) and demand. *Default: yes.*
4. **Far corridors' fidelity.** Flows until the player holds a plaza there, to keep turn time under the gate. *Default: yes.*
5. **Legitimacy exit.** A win that can fail, with scrutiny rising as it nears; the campaign may continue after it as a lawful group in v3. *Default: yes.*
6. **Family.** Relationships, pressure and outcomes in reports only; no family member is ever shown harmed. Children appear only as heirs who are adults when they act. *Default: yes.*
7. **Start order.** PL-M13 (history) and PL-M17 (delegation) start the day v1.0 is tagged, with PL-M11 (research); the dossier session runs now. *Default: yes.*
8. **Old PL-M15.** Dropped (wars and splinters shipped in v1); its remainder folds into PL-M14. *Default: yes.*

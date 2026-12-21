## PL-0016: Influence and corruption

- Status: **Accepted** (Reece, 2026-12-20, PL-M16 brief, all twelve defaults). Proposed in the "Plaza v2 Design Pack v0.1" (Claude doc, section 3), whose text the first paragraph keeps unchanged. Not part of the v1 pack.
- Builds on: PL-0003 (the dirty book; `D5300_protection`), PL-0005 §2 (heat is lowered by corruption reach), PL-0006 (the fictional agency; informants), PL-0008 (content rules), PL-0009 (the stream table, append-only), PL-0013 (exposure), PL-0019 (dated and generated shocks), PL-0020 §2 (dirty costs gated on cash); sim-core SC-0006 (`EffectType`), SC-0008 (hidden values)

**The pack's decision (verbatim).** Influence is an abstract **reach** per plaza and per institution type (local police, customs, courts, politics), bought monthly, with a cost, an exposure value and an informant risk. Reach lowers specific odds (raid warnings, case stages, seizure odds) through EffectType. Political cycles reset part of it. No real person, office-holder or named institution of a real government is ever an actor (PL-0008).

**How PL-M16 carries it out.**

1. **Lines.** A line is one (plaza, institution) pair:
   - `police`, `courts` and `politics` (labelled "local politics") exist in every plaza; `customs` only in ports and crossings (`influence.yaml`).
   - A line keeps points 0-10,000. Its level is `points // points_per_level`, 0-5.
   - The player sets a target level where the organisation holds or claims the plaza, runs an open route through it, or brings imports to it.
   - A paid line builds toward its target. An unpaid line, a line above its target, or a line whose plaza no longer qualifies decays.
   - The monthly cost is `target level × the institution's cost × plaza trade / 10,000`, in dirty cash, posted to `D5300_protection` and gated on cash after plaza upkeep and patronage (PL-0020 §2).
2. **Relief through `EffectType`.** Each month the `influence` phase turns each line's level into `odds_relief` effects. The registry `INFLUENCE_EFFECTS` clamps each one to its key's cap and applies it into the month's relief table. Every change to a line's points is a `reach_change` effect, clamped to 0-10,000. The odds functions read the relief table only:
   - police: discovery of hidden cases venued in the plaza; a raid's equipment seizure and its crew arrests; heat relief through the `corruption` `HeatRelief` provider;
   - customs: the seizure factor of routes through the plaza and of import lanes arriving there;
   - courts: a case's odds at indictment and trial, halved in the extradition and designation eras;
   - politics: a case's odds at surveillance and investigation.

   A case's venue is its target's plaza (for a route, the plaza on its path with the most reach of that institution; for the organisation and the leader, the leader's plaza). Rival cases have none. At level 0 every relief is nothing, so a game without reach is the game without PL-M16.
3. **Resets.** In the January a new agency political cycle begins, politics and courts lines lose their data's share of points. In a month with an enforcement shock (an entry, dated or generated, that the agency answers with pressure at or above the data's line), police and customs lines lose theirs.
4. **Informant risk and exposure** (stream **44 `influence`**, key `(plaza_id, institution_index)`). Each month every line with points, or that has turned, draws two uniforms in a fixed order, `turn` then `expose`, lines in (plaza id, institution) order. A line with no points that has not turned draws nothing.
   - A line **turns** with a chance by institution and level, times the agency's informant-programmes level and the difficulty's approach multiplier. Turned is a hidden fact. A turned line keeps its relief and feeds the agency intel on the organisation and on targets venued in its plaza.
   - A line is **exposed** with a chance of its exposure value (by institution and level) times its namers: the flipped members who can name its plaza (PL-0013), plus one if the line has turned. With no namer it is never exposed.
   - An exposed line is lost (points and target to 0, a cooldown before it can be bought again). The agency's pressure, press attention and the agency's intel on the organisation rise. A turned line is revealed only then.
   - Row 44 is appended to Plaza's table here, because PL-0009 is a hashed pack file. PL-M11 holds 43; PL-M18 holds 50-52.
5. **No actor.** Reach is the organisation's quantity in a plaza. Institution types are abstract categories tied to no country, government, body, office or rank. No text says an institution or official acted, and no official is generated. A unit test lints every label, template and screen string against real agencies, offices, parties, statutes and rank words.

**Consequences.** Influence is a monthly bill that makes specific odds better and makes the organisation more fragile to informants. A player who buys reach while an informant sits in the plaza risks losing it and drawing the agency's attention. Reach decays on its own when unpaid and is cut back by political turnover and enforcement shocks, so it must be kept up rather than bought once.

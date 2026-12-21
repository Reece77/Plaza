# PL-M16: influence and corruption (brief)

Dec 20, 2026 · drafted by the PL-M16 session from Reece's instructions of 2026-12-20; **approved by Reece on 2026-12-20: all twelve defaults accepted**

**Goal:** the organisation can buy **reach**, an abstract level from 0 to 5, in each plaza where it is present and for each of four institution types: **local police**, **customs**, **courts** and **local politics**. Reach is bought monthly from dirty cash. Every line of reach has a cost, an **exposure** value and an **informant risk**. Reach lowers three kinds of odds, and only through `EffectType`:

- police reach brings **raid warnings**: hidden cases are discovered sooner, and a raid seizes less;
- courts and politics reach slow a case's **stage advance**;
- customs reach lowers **seizure odds** at ports and crossings.

Police reach also gives the heat relief that ADR PL-0005 §2 promises and PL-M5a's `HeatRelief` hook has kept at zero. The **political cycles reset part of it**: the agency's four-year cycle and PL-M13's enforcement shocks. A **flipped member can expose it**, and so can a line of reach that has itself turned. An exposed line is lost, and the agency gains. The **Influence** screen shows reach by plaza and institution, with its cost, exposure, informant risk and what it lowers, and Explain on every number. Nobody is an actor here: no real person, office-holder or named institution of a real government, and no generated official either (PL-0008 §3). With no reach bought, the game is identical to `main`, so every v1 target holds. ADR PL-0016 is recorded. The milestone merges as `pl-m16-done`.

**ADRs:** PL-0016 (influence and corruption; recorded here from the v2 pack), PL-0008 (content rules, in full), PL-0005 §2 (heat is lowered by corruption reach), PL-0006 (the fictional agency; informants), PL-0013 (exposure: what a flipped member can name), PL-0003 (the dirty book; `D5300_protection` was kept for this at PL-M3a, question 6), PL-0009 (streams; one row appended, see question 9), PL-0019 (history to 2035: PL-M13's shocks), PL-0020 §2 (dirty costs gated on cash); inherited: SC-0002, SC-0006 (`EffectType`, `EffectRegistry`), SC-0008 (hidden values and views), SC-0011, SC-0022 (the 1.x promise), TST ADR-0005, ADR-0013 (one stream per call site). **Spec:** §13.5 (corruption and influence), §13.1-13.4, §17 (Explain on every number). **Design pack:** "Plaza v2 Design Pack v0.1" §2 (PL-M16's row: lane B, depends on PL-M13), §3 (PL-0016), §4 ("Influence (§13.5)"). **Briefs read:** PL-M5b (the agency, cases, informants, seizure odds, `EffectType` outcomes), PL-M13 (history and seeded cycles to 2035). **Core:** sim-core **v1.0.0** with `exact=True`, as pinned. No core change and no upgrade. **Depends on:** PL-M13 (`pl-m13-done`), merged; `main` at `b501301` (PL-M10c, Plaza v1.0.1). **Lane:** B, beside PL-M11 (research tree, lane A).

## Preconditions (state on 2026-12-20)

| Needed | State |
| --- | --- |
| PL-M13 merged | `pl-m13-done`; `main` at `b501301` also carries PL-M17 and PL-M10c |
| An account for reach | `D5300_protection` ("Protection", dirty book) is in `accounts.yaml`, kept by PL-M3a question 6 "for corruption and influence (PL-M16)". Nothing posts to it yet. |
| The heat relief hook | `plaza.sim.heat.HeatRelief`, with a `corruption` provider (`NoRelief`) that returns 0 (PL-M5a question 13). The source `corruption` is already in `RELIEF_SOURCES` and in the Heat screen's labels. |
| Odds that reach lowers | discovery and stage odds in `plaza.sim.cases` (`odds_terms`, `process_case`); the raid in `cases._raid`; route and import-lane seizure in `plaza.sim.seizure_odds` (`SeizureFactors`) |
| What a flipped member can name | `plaza.sim.informants.nameable` (PL-0013 exposure: persons, sites, routes and fronts in the plazas they can name) |
| Political cycles | the agency's abstract four-year cycle (`agencies.yaml` `cycle`, anchor 2005); PL-M13's dated shocks to 2025 and generated surges from 2026 (`world.py`, `world_cycles.yaml`) |
| Stream rows | 20-42 in use (42 `automation`, PL-M17); 43 is the next free row |
| Migrations | `0019_rule_fixes` is the head |

## Rules this milestone works under

- **No reach, no change.** With no reach bought, every phase, draw, ledger entry and log line is identical to `main`. Every new term is zero, and every new factor is exactly 1, when reach is 0. A line at 0 points that has not turned draws nothing. Sub-task 2 makes this a test, not a promise: seeds 1-3, 360 months, on the five strategies. Every sub-state digest except the new `influence` sub-state, and the ledger balances, must equal `main`'s. The golden snapshots, the state cache and the v1 window are then re-recorded once, for the empty sub-state alone, as PL-M17 did. The reason goes in `CHANGELOG.md`.
- **v1 targets hold.** Every row of `docs/balance-targets.md` is re-read on seeds 1-40 with `make calibrate --guard` and compared with `main`. No band changes, and no way of measuring changes. The scripted players buy no reach.
- **Data, not code.** Institutions, costs, build and decay rates, reliefs, caps, resets, exposure and informant risk all live in data, each with a unit, an intent and the tag A. The new data file is `influence.yaml`, and `balance.yaml` gains an `influence` section, appended.
- **Lane B beside PL-M11.**
  - **PL-M16 owns:** `plaza/sim/influence*.py`, `plaza/data/influence.yaml`, the `influence` balance section, the `influence` phase, `plaza/api/influence_routes.py`, the Influence screen, its migration, its stream row and ADR PL-0016.
  - **Stays out of PL-M11's work:** research code, research data, and the "security and influence" branch's nodes. If a research node is later meant to change reach, that is an integration step for whichever milestone merges second, or a follow-up. It is never an edit to research code from here.
  - **Shared files take appended lines only:** `turn.py` (one extra phase), `streams.py` (one row), `balance.yaml`, the action dispatcher, the API router list, the navigation, `CHANGELOG.md`, `docs/tasks/README.md`, `docs/data-dictionary.md` and `docs/balance-targets.md`.
  - **Integration edits in merged files are minimal and recorded in Decisions made:** one reach term in `cases.odds_terms`, the discovery chance and the raid in `cases.py`, one factor in `seizure_odds.SeizureFactors`, the `corruption` relief provider in `heat.py`, and the reach term in the case and route Explains. No existing key is retuned (PT CLAUDE.md §12 rule 6, by analogy).
  - **PL-M11 will probably touch the same spots:** `seizure_odds.py` and `heat.py`'s relief tuple, for concealment. Each of my edits stays on its own lines so that a merge keeps both sides.
  - `main` is merged into the branch by merge commit whenever it moves. If PL-M11 merges first and takes migration `0020` or stream row 43, PL-M16 takes the next number and records it. This is the same rule PL-M10c followed for `0019`.
- **Content rules (PL-0008) bind every new line.** See the next section.

## Content rules for this milestone (PL-0008, in addition to the guard)

- **No actor but the organisation and the fictional agency.**
  - Reach is the **organisation's** quantity in a plaza ("police reach 2 in Nogales crossing"). It is never a body or a person ("the Nogales police").
  - No text says that an institution, official, officer, judge, politician or office acted, took, warned, ruled or was paid. No official is generated, named or counted. There is no "contact", "asset" or "friend" with a name or a rank.
  - The four institution types are abstract game categories. They are tied to no country, government, agency, force, court, office or rank.
  - Log lines and screens give levels, costs and outcomes only: "Customs reach in Ciudad Juárez crossing was exposed and lost". Never "a customs officer was arrested".
- **No method.** Reach is a level bought with money. Nothing says how reach is gained, how payments are made or carried, who receives them, or how anything is hidden. No word in data, text, comments, prompts or tests describes a technique. "Bought monthly" is the only verb.
- **No evasion advice.** A raid warning is a number: more discovery, and less seized in a raid. Explain says "police reach in this plaza: discovery +6 points", never what a warned crew does. The same holds for customs: "seizure odds ×0.84", never how.
- **Real places stay geography.** Plaza names are PL-M0b's, as now. A sub-task 1 lint checks every institution label, template and screen string against PL-M13's `REAL_NAMES` list (real agencies, offices, parties, statutes) plus rank and office words (sheriff, mayor, governor, judge, prosecutor, commander, chief, minister, senator, deputy, customs officer). The list is for Reece's review.
- **No new LLM text.** Reach outcomes are template report lines. No event, storyline or prompt is added, and no prompt receives reach (question 11).
- Every number is tagged A. The data review is Reece's manual check below.

## Out of scope

- Research that changes reach, its cost or its decay: PL-M11's branch, or a later integration.
- An `influence` delegation area (PL-M17's areas can take one later; question 10).
- Events, storylines or LLM text about reach (question 11).
- New political-cycle machinery: PL-M13's brief left "political cycles beyond the agency's existing four-year cycle" to PL-M16, but your instruction names PL-M13's cycles as the reset, so no new cycle is built (question 4).
- Rivals buying reach, and reach in rivals' plazas (PL-M14 or later).
- Reach over the agency itself: it is never bought, never lowered and never named as reachable.
- A member's skill or the Fixer role changing reach (question 12).
- Influence on the council, on plaza control or loyalty, or on wars.
- The legitimacy exit's scrutiny (PL-M19).
- Tuning: every number is a placeholder for PL-M20.

No stubs for any of these.

## The model

### 1. Lines of reach (`influence.yaml`; `Influence` sub-state)

A **line** is one (plaza, institution) pair:

- **Institutions:**
  - `police` and `courts` exist in every plaza;
  - `politics` exists in every plaza, labelled "local politics";
  - `customs` exists only in plazas of kind `port` or `crossing`: Mazatlán and the four crossings.
  - Each institution's data gives its label, base cost, reliefs, exposure and informant risk.
- **Where reach may be bought:** any plaza the organisation holds or claims, or that lies on the path of one of its open routes, or that is the arrival plaza of an import lane it uses. A line whose plaza stops qualifying is no longer paid, and it decays.
- **Points and levels:**
  - Each line keeps `points` in 0-10,000. Its **level** is `points // 2,000`, so 0-5, shown with a label: none, slight, some, firm, strong, deep.
  - The player sets a **target level**, 0-5.
  - While the line is paid and below its target's points, it builds `build_bp` (500) a month, so level 1 takes 4 months and level 5 takes 20.
  - Above its target, or unpaid, it decays `decay_bp` (1,000) a month.
- **Cost:**
  - Each month the line costs `target level × institution base × plaza trade_bp / 10,000`, in dirty cash, posted to `D5300_protection`.
  - Bases (A): police $3,000, customs $6,000, courts $8,000, politics $8,000 a level a month.
  - At Ciudad Juárez crossing (trade 25,000), level-3 customs costs $45,000 a month.
  - The cost is gated on dirty cash under ADR PL-0020 §2's rule, after the plaza upkeep and patronage gate. An unpaid line is recorded on `Books.unpaid` with kind `influence`, builds nothing and decays.
- **Cooldown:** after a line is exposed (section 4), it cannot be bought again for `cooldown_months` (12).

### 2. What reach lowers (through `EffectType`)

Each month the influence phase turns every line's **level** into **relief effects**, one per odds key the institution lowers. A new registry, `INFLUENCE_EFFECTS`, validates each one and clamps it to that key's cap. The registry then applies it into `Influence.relief`, the month's relief table. The odds functions read only that table, so every reduction passes through one checked door, the way heat changes do (PL-M5a). A second type, `reach_change`, carries every change to a line's points (build, decay, reset, loss) and is clamped to 0-10,000. It refuses an institution the plaza does not have. Neither type moves money: the cost is posted by the phase.

| Institution | Odds key | Relief a level (A) | Cap (A) | Where it applies |
| --- | --- | --- | --- | --- |
| police | `case_discovery` | +300 bp discovery a month | +1,500 | hidden cases whose **venue** is the plaza |
| police | `raid_equipment` | −800 bp of a raid's equipment-seizure chance | −4,000 | raids on sites in the plaza (a site case, or an organisation case's raid) |
| police | `raid_arrests` | one fewer crew arrest from level 3 | −1 | the same raids |
| police | `heat_relief` | 40 bp a month on each site and member record in the plaza | 200 | the `corruption` `HeatRelief` provider |
| customs | `seizure` | −800 bp of the seizure factor (×0.92 a level) | −4,000 (×0.60) | named shipments and flow on routes whose path includes the plaza; import lanes arriving there |
| courts | `case_late` | −300 bp of a case's true odds at indictment and trial | −1,500 | cases whose venue is the plaza; half in the extradition and designation eras (question 6) |
| politics | `case_early` | −300 bp of a case's true odds at surveillance and investigation | −1,500 | cases whose venue is the plaza |

- **A case's venue** is the plaza of its target:
  - a site: its plaza;
  - a front: its plaza;
  - a member: the plaza they work in, or else the leader's plaza;
  - a route: the plaza on its path with the most reach of the institution in question;
  - the organisation, and a case on the leader: the leader's plaza.

  Rival cases have no venue and take no relief.
- **The case odds** gain one term, `reach`, which is subtracted and sits beside `counter` in `OddsTerms`. The odds are still clamped to `min_odds_bp`-`max_odds_bp`. The shown range moves with the truth, as it does now.
- **The seizure rate** gains one factor, `reach`, in `SeizureFactors`, at `BP` with no customs reach. The product of factors is unchanged in arithmetic when it is `BP`. The cap stays.
- **No draw is added or moved in any existing stream.** Discovery, progress and the raid's equipment draw keep their uniforms. Only the lines they are compared against move.
- **Explain:**
  - the case Explain gains "reach" by band;
  - the route risk Explain gains its customs factor;
  - the Influence screen's Explain lists every relief in points, because relief comes from levels the player chose and reveals nothing hidden.

### 3. Political cycles reset part of it (question 4)

- **The agency's political cycle turns over**, in the January of cycle year 0 (2009, 2013, … 2033):
  - politics lines lose `reset.cycle.politics_bp` (5,000) of their points;
  - courts lines lose `reset.cycle.courts_bp` (2,500).
- **An enforcement shock** is any entry in the month, dated or generated, that the agency answers with `pressure_bp ≥ reset.shock_pressure_line_bp` (1,500). It covers:
  - the December 2006 escalation;
  - the January 2025 border-emergency order;
  - each generated enforcement surge from 2026.

  On such a shock, every police and customs line loses `reset.shock.police_bp` and `reset.shock.customs_bp` (5,000 each).
- Each reset is a `reach_change` effect with one report line: "The new political cycle cost the organisation part of its reach: politics in 3 plazas, courts in 2."
- Resets apply before the month's build. A line never goes below 0. No new draw is added: the generated calendar is recomputed from row 36, as PL-M13's agency does, and only in months when some line has points.

### 4. Informant risk and exposure (stream row 43 `influence`, key `(plaza_id, institution_index)`)

Each month, each line with points above 0, or that has turned, draws **two uniforms** in a fixed order: `turn`, then `expose`. Lines are visited in (plaza id, institution order). Nothing else draws, and a line with no reach draws nothing.

- **Informant risk** (the line turns):
  - The chance is `turn_bp[institution] × level × the agency's informant-programmes level / turn_divisor`, times the difficulty's approach multiplier, capped at `turn_max_bp`.
  - A: police 20, customs 20, courts 10, politics 10; divisor 4; cap 300 bp. Police reach 3 against programmes level 2 turns at 30 bp a month, about 3.5% a year.
  - A turned line is a hidden fact (`hidden_field()`): never served, never in a prompt.
  - It keeps giving its relief, so the player sees no change. It also feeds the agency: each month it adds `turned_intel_bp` (300) of intel on the organisation and on every target venued in its plaza that has an open case or is in the year's target table, under the informants' cap (`intel_max_bp`) and decay.
  - The Influence screen shows each line's informant risk as a **band**, computed from its level, institution and the agency's shown programmes level. These are all visible inputs, so the band is not a hidden value.
- **Exposure** (the line is exposed):
  - A line's **exposure value** is `level × exposure_bp[institution]` (A: police 1,000, customs 800, courts 600, politics 1,200). It is shown as a band. Bought reach raises it.
  - The month's chance is `exposure value × namers × expose_scale_bp / 10,000`, capped at `expose_max_bp` (1,500).
  - **namers** is the number of flipped members (active, not cut out) who can name the plaza under PL-0013's exposure, using the same plaza rule as `informants.nameable`. It is one more if the line itself has turned. With no flipped member and no turned line, a line is never exposed.
  - The chance is never shown. It reads hidden facts.
- **When a line is exposed**, it is lost:
  - its points and target fall to 0, and the cooldown starts;
  - the agency's pressure rises by `exposed.pressure_bp` (1,000);
  - press attention rises by `exposed.press_bp` (1,000) under a new press source, `influence`;
  - the agency gains `exposed.intel_bp` (1,000) of intel on the organisation, capped;
  - one report line names the plaza, the institution and the loss. If the line had turned, a second line says so: "It had been feeding the agency." That reveal is the only way a turned line ever becomes known.
  - A flipped member who caused the exposure is not revealed by it. Members are revealed by PL-M5b's rules only.
- Stream 43 is **new in use** and is appended to `OWN_ROWS`. It is recorded in ADR PL-0016, not in PL-0009, which is a hashed pack file. This is how PL-M7c recorded 41 and PL-M17 recorded 42.

### 5. The month (an extra phase, `influence`)

`influence` is registered in the `decisions` slot after `harm_levels`, so it runs before the agency (cases, discovery) and before logistics (seizure). In order:

1. resets for this month (section 3);
2. lines that no longer qualify are unpaid;
3. costs are posted, gated on cash;
4. build and decay;
5. the turn and expose draws (section 4);
6. intel from turned lines;
7. the month's relief effects (section 2).

With no line holding points, the phase returns its input unchanged, which is the "no reach, no change" rule. The heat phase's `corruption` provider reads `heat_relief` from the relief table.

### 6. The Influence screen

- **A table of plazas** where reach may be bought. For each institution it shows: the level and its label, the target, the months to the target, the monthly cost, the exposure band, the informant-risk band and the cooldown.
- **Totals:** monthly cost, last month's unpaid amount, and reach lost to exposure this year.
- **Setting a target** goes through a confirm dialog: `set_reach(plaza_id, institution, level)` through `POST /actions`. It is refused, with a domain error and no change, when:
  - the plaza does not qualify;
  - the plaza has no such institution;
  - the level is outside 0-5;
  - the line is cooling down.
- **Explain on each line:** the cost's terms; the build or decay; the next cycle reset; each relief in points with where it applies; the exposure band's terms; the informant-risk band's terms. Never a chance that reads a hidden fact.
- Dark shell, a TanStack table, keyboard reachable, money through `formatMoney()`, no game logic in the front end. The navigation entry is appended after Investigations.

## Sub-tasks (commit after each)

1. **ADR, data and guards.**
   - Record `docs/adr/PL-0016-influence.md` from the pack's paragraph (kept unchanged as its first paragraph, as PL-0019 was), with this brief's decisions and the stream row. Add a README row marked "from the v2 pack, not part of the v1 pack". `test_design_pack.py` must pass unchanged.
   - Write `influence.yaml` (institutions) and the `balance.yaml` `influence` section, with Pydantic schemas and `check_consistency`: customs only at ports and crossings; caps at or above one level's relief.
   - Add the institution and office lint test.
   - Add the content-rules guard over the new files.
   - Add this brief's row to `docs/tasks/README.md`.
2. **The equivalence guard first.** Add the `Influence` sub-state, empty, and the phase as a no-op. Then:
   - run the "no reach, no change" check against `main` on seeds 1-3 over 360 months: every other sub-state digest and the ledger balances identical;
   - re-record the golden snapshots, the state cache and the v1 window once, for the empty sub-state alone, with the CHANGELOG reason;
   - keep the check as a test that buys no reach and compares sub-digests with the recorded fixtures.
3. **Lines, cost and build.** Write `plaza/sim/influence.py`: where reach may be bought, `set_reach` and its refusals, the cost gated on cash to `D5300_protection` (unpaid kind `influence`), build and decay, cooldown, and the `reach_change` effect type.
   - Unit tests for each rule.
   - A Hypothesis property: points stay in 0-10,000 and levels in 0-5, and every entry balances.
4. **Relief through `EffectType`.** Add `INFLUENCE_EFFECTS` with `reach_change` and `odds_relief`, and the month's relief table. Then make the integration edits:
   - the `reach` term in `cases.odds_terms`;
   - discovery in `process_case`;
   - the raid's equipment chance and arrests in `cases._raid` and the organisation case's raid;
   - the `reach` factor in `seizure_odds`, covering import lanes through their arrival plaza;
   - the `corruption` relief provider.

   Tests:
   - each key at levels 0-5, clamping and refusal;
   - the venue rule for each case kind;
   - the extradition halving;
   - a property: every relief within its cap; case odds still within 500-9,500; the seizure total still within its cap; relief at level 0 equal to none.
5. **Resets.** The cycle turnover and the enforcement-shock rule over dated and generated entries. Tests: 2009's January on politics and courts; the 2006 escalation and a generated surge on police and customs; no reset when no line holds points.
6. **Informant risk and exposure.** Row 43's single call site, the two fixed draws, the turned line's intel, namers from flipped members, the loss and its effects, and the reveal line. Tests:
   - seeded: same seed and actions give the same turns and exposures; draw counts are fixed whatever the outcomes; a line with no points draws nothing; the influence draws are independent of the informant draws (buying reach moves no member's row 27 draws);
   - no exposure without a namer;
   - a turned line's intel stays under the cap;
   - the call-site test gains row 43.
7. **Persistence.** Alembic `0020_influence` on `0019_rule_fixes` (renumbered if PL-M11 merges first): lines (plaza, institution, points, target, cooldown, turned as hidden, built and lost turns), the month's relief rows, and the year's lost-line count. Written through the row sync with the round-trip test. Update `docs/data-dictionary.md`.
8. **API and CLI.**
   - Add `GET /api/saves/{slug}/influence` and `GET .../influence/explain/{plaza_id}/{institution}`, plus the `set_reach` action.
   - The case and route-risk Explains gain their reach lines.
   - `plaza inspect` prints the lines.
   - The full hidden-value API dump covers the new endpoints: no response, Explain, KPI or log line carries `turned`, an exposure chance, a turn chance or intel.
   - Regenerate the OpenAPI document and the client.
9. **Front end.** The Influence screen and its navigation entry. Vitest, plus Playwright `m16.spec.ts` on a fixed seed with a fixture save holding reach. The spec:
   - opens Influence;
   - reads a line;
   - sets a target through the confirm;
   - opens Explain;
   - checks that the case Explain shows a reach band;
   - checks that no exact hidden number or the word "turned" is on the page before a reveal.
10. **Readings and the v1 guard.**
    - `make calibrate --guard` on seeds 1-40. Every row reads as on `main`, with a before/after table in Decisions made.
    - The nightly T-M7b-3, the campaign to December 2035, holds.
    - An **influence reference player**: the aggressive strategy plus police, customs and courts reach at level 3 wherever it holds a plaza or crosses. It is run on seeds 1-40 for 10 years, beside the same strategy without reach. New rows in `docs/balance-targets.md` with status "reading (PL-M20)":
      - **T-M16-1:** reach's cost as a share of dirty spending;
      - **T-M16-2:** named shipments seized a month, with and without reach;
      - **T-M16-3:** cases reaching action, and convictions, per game, with and without reach;
      - **T-M16-4:** lines turned and lines exposed per game.
    - Readings go to `docs/reports/PL-M16-readings.md`. If a run exceeds an hour locally, it is dispatched as a workflow on the branch.
11. **Timing and close.**
    - `make check-timing` alone: year 30 under 500 ms.
    - A year-30 reading with reach bought on every qualifying line, recorded as PL-M17 recorded "every area automated".
    - `make check`, `make e2e`, and CI's `check`, `e2e` and `determinism` green.
    - CHANGELOG, Decisions made and follow-ups.
    - Merge `main` by merge commit if it has moved.
    - Pull request merged with a merge commit ending `Milestone-Tag: pl-m16-done`; confirm the tag.

## Acceptance criteria

1. ADR PL-0016 is in `docs/adr/` and its README. `test_design_pack.py` passes unchanged.
2. `influence.yaml` and the `influence` balance section load and are cross-checked. The content-rules guard and the office lint pass on every new file, template and screen string, and the lint list is given for Reece's review (tests).
3. **No reach, no change:** with no reach bought, every sub-state other than `influence`, and the ledger balances, are identical to `main` on seeds 1-3 for 360 months (a test). The golden snapshots, the state cache and the v1 window are re-recorded once, for the empty sub-state, with a CHANGELOG line.
4. Reach is bought monthly per plaza and institution, from dirty cash to `D5300_protection`, gated on cash. It builds and decays, and is refused by rule (tests, properties).
5. Reach lowers discovery, raid seizure and arrests, case odds by stage, and seizure odds, only through `INFLUENCE_EFFECTS`. Relief is clamped to its caps, and odds stay within their existing bounds (tests, properties).
6. The agency's cycle turnover and enforcement shocks, dated and generated, reset their shares of reach (tests).
7. Lines turn by informant risk, with the turned state hidden. A flipped member, or a turned line, can expose a line. Exposure costs the line, raises pressure, press and intel, and reveals a turned line. Draws come only from row 43, with fixed counts (seeded tests).
8. The Influence screen works by keyboard. Explain is on every number, and no hidden value is served (Vitest, Playwright, API dump).
9. Every row of `docs/balance-targets.md` reads as on `main` (seeds 1-40, before/after table). T-M16-1 to T-M16-4 are recorded as readings for PL-M20.
10. `make check-timing` alone: every year-30 month under 500 ms.
11. `make check` and `make e2e` pass. CI's `check`, `e2e` and `determinism` are green. The merge carries `Milestone-Tag: pl-m16-done`.

## Manual check (Reece)

Start a game, claim a plaza and open a route to Nogales crossing, then open Influence:

1. The plaza and the crossing are listed. Customs appears only at the crossing.
2. Set police 2 in the held plaza and customs 2 at the crossing. Continue: the levels build, the Books show Protection, and Explain gives each relief in points.
3. Open the route risk Explain: it shows the customs factor.
4. Let a case open on a site in the held plaza. Its Explain shows reach by band.
5. Continue to January 2009: the cycle turnover takes part of the politics and courts reach.
6. Read `influence.yaml` and the `influence` section of `balance.yaml` as the milestone's data review (PL-0008 §6). Confirm that no string names a body, office, rank or person.
7. Close and reopen the save.

## Questions for Reece (each with a proposed default)

1. **Institutions in real places.** Reach is per plaza and per type, as the pack's PL-0016 says. A type in a real city could be read as that city's real body. *Default:* every type is an abstract category tied to no country or body. Reach is always the organisation's quantity in a plaza, and nothing says any institution or official acted. Reach may be bought on both sides of the border, in any qualifying plaza. *Alternative:* only Mexican-side plazas, or only plazas the organisation holds.
2. **Levels and cost.** *Default:*
   - points 0-10,000, level = points // 2,000, building 500 a month and decaying 1,000;
   - cost = target level × base × trade, with bases police $3,000, customs $6,000, courts $8,000, politics $8,000;
   - gated on cash after plaza spending.

   *Alternative:* a single cost per level with no plaza trade term, or levels bought outright with no build time.
3. **What each institution lowers** (section 2's table). *Default:* as the table, including police's heat relief, because ADR PL-0005 §2 names corruption reach as a heat reducer and PL-M5a left the hook for it. *Alternative:* no heat relief (the provider stays at 0), leaving only the three odds you named.
4. **What resets reach.** Your instruction says "PL-M13's political cycles". PL-M13's brief left "political cycles beyond the agency's four-year cycle" to PL-M16. *Default:* no new cycle machinery. Two triggers:
   - the agency's existing four-year cycle (carried to 2035) takes 50% of politics and 25% of courts at each turnover;
   - PL-M13's enforcement shocks (agency pressure ≥ 1,500 bp, dated or generated) take 50% of police and customs.

   *Alternative:* only PL-M13's generated surges from 2026, so nothing resets in 2006-2025.
5. **Informant risk and exposure.** *Default:*
   - a line can turn (hidden, still giving relief, feeding the agency intel);
   - a line can be exposed only by a flipped member who can name its plaza, or by itself if turned;
   - exposure loses the line, starts a 12-month cooldown, and adds pressure, press and intel;
   - a turned line is revealed only when it is exposed.

   *Alternative:* no turning, so informant risk is only the chance that a flipped member exposes the line.
6. **Courts in the extradition era.** *Default:* courts relief is halved in the extradition and designation eras, read through `EXTRADITION_ERAS` (A). *Alternative:* no era term.
7. **No reach, no change.** *Default:* identical sub-states and ledger to `main` with no reach bought, proven on seeds 1-3 × 360 months, then one re-record for the empty sub-state. Every v1 row re-read on seeds 1-40. *Alternative:* re-read the targets only, with no digest equivalence.
8. **Readings, not targets.** *Default:* T-M16-1 to T-M16-4 are readings for PL-M20 from an influence reference player. Only a unit-level direction test asserts that reach lowers the odds it names. *Alternative:* a band now, for example "reach cuts the reference player's seizures by 10-30%".
9. **Stream.** *Default:* a new row 43 `influence`, key `(plaza_id, institution_index)`, two uniforms a line a month, recorded in PL-0016 (renumbered to 44 if PL-M11 takes 43 first). *Alternative:* draw on row 27 `informant` after its existing uniforms. I advise against this: it would make PL-M5b's generator serve two systems.
10. **Delegation.** *Default:* no `influence` area in PL-M16. Reach is the player's decision, and an area is a follow-up for PL-M17's machinery. *Alternative:* add an area whose owner holds targets within a money limit.
11. **Events and LLM.** *Default:* none. Exposure and resets are template report lines, and no prompt receives reach. *Alternative:* one critical event when a line is exposed, with a template and the validator's rules.
12. **Members.** *Default:* no member, skill or role changes reach in PL-M16, the Fixer included. *Alternative:* the best fixer's true negotiation shortens build time, shown as a band.

## Notes for the session

- sim-core is used as released: `Effect`, `EffectType`, `EffectRegistry`, `clamp_param`, `hidden_field()`, `@view`, the phase registry, `RngFactory`. A defect goes to Reece.
- The equivalence guard (sub-task 2) comes before any rule, so every later commit is checked against it.
- Relief arithmetic must be exact at level 0: `x × BP // BP` for the seizure factor, `+ 0` for odds and discovery, and an unchanged arrest count.
- PL-M11 is running beside this. Fetch `main` before each sub-task's commit and merge it by merge commit when it moves. Never edit research files.

## Reece's decisions (2026-12-20)

All twelve defaults accepted as written ("Yes").

## Decisions made

1. **Stream row 44, not 43** (question 9). PL-M11's brief (branch `claude/vigilant-bell-r6picb`) claims row 43 `rival_research`, and PL-M18's claims 50-52. PL-M16 takes **44 `influence`**, key `(plaza_id, institution_index)`, now, so no lane renumbers a row after the fact. It is recorded in ADR PL-0016.
2. **Two phases, so spending order holds.** The brief puts reach's cost after the plaza upkeep and patronage gate, which runs in the territory phase (the `world` slot). The relief must be in force before the agency (the `actors` slot). So the month is split:
   - `influence` (`decisions` slot, after `harm_levels`) applies the resets, draws turn and expose, adds the turned lines' intel, and sets the month's relief from the levels held at the start of the month;
   - `influence_costs` (`world` slot, after `territory`) pays each line, gated on what cash is left after plaza spending, and then builds or decays it.

   What is paid this month therefore takes effect from next month.

3. **No reach, no change: the evidence** (sub-task 2). The empty game and the five strategies, seeds 1-3, up to 360 months (5,142 months in all), were played on `main` (`b501301`) and on the branch twice: once with the empty sub-state and no-op phases, once with every rule and integration edit of sub-tasks 3-6. Each month's sub-digests (all but `influence`), ledger balances and log lines are identical in both runs. The check is kept as `tests/unit/test_no_reach.py` against `tests/fixtures/no_reach.json` (each game's row hashed at each year's end): the empty game on seeds 1-3 and the cautious strategy on seed 1 in the default suite, the other 14 games nightly. The golden snapshots, the state cache and the v1 window were re-recorded once; every removed line is a total digest, and every added line is a total or an `influence` digest.
4. **Sub-tasks 2-6 are one commit.** The equivalence run took long enough that the rules were written while it ran. The second run, on the finished rules, is the one that counts.
5. **Persistence is one JSON row** (sub-task 7 listed tables). The sub-state is written as one canonical record, as PL-M17's `automation` is: `lines` (with `turned`), `relief` and `exposures`. The year's lost-line count is derived from `exposures`. The round-trip test is sub-task 7's.
6. **Payment is all or nothing for building.** A line builds only when its whole cost is paid. A part-paid line counts as unpaid: what was paid is spent, the rest goes on `Books.unpaid`, and the line decays toward 0. A line whose plaza no longer qualifies costs nothing and decays.
7. **A turned line that lapses** to 0 points with target 0 is dropped without a reveal. Only exposure reveals a turn.
8. **Exposure counts this month's turn.** The expose draw's namers include the line itself when it turned this month. Lines draw in (plaza id, institution data order). The key is `(plaza_id, institution_index)`, so the order changes no value.
9. **A shock resets only in its own month.** A dated shock resets reach when its month is this month, and a generated entry likewise. A scenario starting after a shock's date gets no reset from it.
10. **Raid relief.** Equipment relief applies to a site case's raid and to the organisation case's raid on its hottest site, both read at the site's plaza, on the same uniform. Arrest relief spares crew arrests in a site raid. The organisation case's member arrests are not a raid on a plaza and are unchanged.
11. **Customs on a route** reads the most customs relief on the path. An import lane reads only its arrival plaza, through `seizure_rates`' new `plaza_ids` argument.
12. **Turned intel** goes to the organisation (target id 1, as the cases read it) and to each wanted target venued in the line's plaza. A route counts when its path crosses the plaza.
13. **The heat provider memoises** each member's plaza against the structure and territory sub-states it was read from. The heat phase asks once per record and changes neither, so the answer is the same and the phase stays proportional.
14. **The influence reference player is narrowed** (sub-task 10; a player, not the game). The brief's player bought police, customs and courts at level 3 wherever it held or crossed. On seed 1 it held some 37 lines from its first year, paid none in full, built nothing and went under by year 7. A sensible player buys what it can keep. `ReachAggressive` therefore:
    - buys police and courts only where it holds, and customs at the ports and crossings where it may buy;
    - buys a line only while its dirty cash covers 12 months of its whole reach bill, the new line included;
    - drops its dearest line after any month with reach unpaid.

    With it, 35 of 40 games are active at December 2015, against the plain strategy's 39. The readings are in `docs/reports/PL-M16-readings.md`. T-M16-1 to T-M16-4 are "not read" rows in `targets.py`, pointing to the runner, so the calibration test's documented-ids check holds.
15. **The v1 rows read as on `main`** (sub-task 10; acceptance 9). `make calibrate --guard`, seeds 1-40, 11 years, events off and on, 1310 games each side: `main` `b501301` (nightly run 50616065405) against the branch `47f1dc6` (nightly run 50696610179, dispatched on the branch; the guard passed). Every target's entry, every strategy table and every game's readings in `calibration.json` are identical. `calibration.md` differs only in its commit and timing lines.

    | Rows | Verdict before | Verdict after | Readings |
    | --- | --- | --- | --- |
    | T-M3c-3, T-M5a-1, T-M5a-2, T-M5b-1 to T-M5b-3, T-M7b-1, T-M7b-2, T-M7c-1, T-M7c-3, T-M7d-1, T-M8-1, T-M10-1 to T-M10-10, T-S18-1 to T-S18-4, T-M17-2, T-M17-4, T-M17-5 | met | met | identical |
    | T-M9c-1 | met within noise (PL-M20) | the same | identical |
    | T-M3c-1, T-M3c-2 | known miss (PL-M20) | the same | identical |
    | T-M17-1, T-M17-3 | miss (PL-M20, decision 14 of PL-M17) | the same | identical |
    | T-M8-2, T-M9c-2 | reading | reading | identical |
    | T-G-1, T-M3c-4, T-M5a-3, T-M7b-3, T-M7c-2, T-M7d-2, T-M13-1 to T-M13-5 | not read | not read | not in this runner |

    The nightly on the branch (run 50696610179) passed. The campaign to December 2035 holds (T-M7b-3), with the same single non-strict xfail as `main`, PL-M10c's named-shipment test. The 360-month turn-time reading is mean 155 ms, p95 353 ms and max 426 ms, against `main`'s 147, 186 and 358 ms (run 50616065405). Both are inside the nightly's budgets (mean under 250 ms, year 30 under 500 ms). With no reach bought the influence phases take their fast path, so the gap is the shared runner's noise; the local year-30 reading run alone is in the readings report.
16. **Lines set at their targets' points, in two fixtures only.** The e2e fixture `reach` and the third year-30 timing test write each line at its target's points before the first month they play. The e2e save needs a case Explain with a reach band within the case's stage, and the timing load cannot pay for 34 lines at level 5. This is a test setup, not a rule: the game still builds 500 points a month. The timing test reports 34 lines with points at the start and 0 at the end, as they decay unpaid.
17. **Navigation:** Influence is inserted after Investigations, as the brief says. Investigations is the 13th entry, so no number hotkey moves; the navigation order test is updated.
18. **Explain labels:** "Reach held, of a full line" and "Reach a level, of a full line" are shown as percentages, as every bp value on the screen is.

## Follow-ups

1. **The informant's organisation id (pre-existing, PL-M5b).** An informant's `nameable` targets carry `("organisation", 0)`, while cases and the agency's targets use `PLAYER_ORG_ID` = 1. PL-M16's turned intel follows the cases (decision 12). Whether informant intel on the organisation ever reaches its case is worth a check by PL-M5b's owner (PL-M20). It is not changed here.
2. **An `influence` delegation area** (question 10): an owner who holds targets within a money limit, on PL-M17's machinery.
3. **Research integration with PL-M11:** if a node of the "security and influence" branch is meant to change reach (cost, build, exposure), that is an integration step for whichever milestone merges second.
4. **Reach's return for PL-M20** (T-M16-1 to T-M16-4): for the reference player, reach costs 18% of dirty spending, barely moves the seized share (16.9% to 16.5%) and loses four more games. Its levers are `influence.cost_cents`, `influence.relief`, `influence.exposure.scale_bp` and `influence.cooldown_months`.
5. **An exposure event** (question 11): one critical event, with a template and the validator's rules, if the report line proves too quiet in play.

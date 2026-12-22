# PL-M12: precursor eras and substitution (brief)

Dec 22, 2026 · drafted by the PL-M12 session from Reece's instructions of 2026-12-22; **approved by Reece on 2026-12-22: all seven defaults accepted**

**Goal:** controls on precursors land on dates and change the supply chain. Each named precursor carries a scheduling timeline: the dossier's entries to 2025, then PL-M13's seeded precursor controls. When a control lands, that precursor's cost, scheduling risk and tracking rise and some of its suppliers drop it. A process family whose precursors are squeezed is replaced by the next one, and research (PL-M11's tree) opens the next one early. Rivals research too. The first organisation through a substitution holds a lead in that product for two years. The Supply chain screen shows each precursor's era and the race, with Explain. **Every record up to December 2016 stays byte-identical, so the v1 targets hold in the v1 window by construction.** 30-year readings are recorded for PL-M20. Year-30 turns stay under 500 ms.

**ADRs:** PL-0022 (new, precursor eras; sub-task 1), PL-0008 (content rules, in full), PL-0014 (research; "PL-M12's substitution families join the production branch as further family nodes"), PL-0019 (history; "Precursor supply effects are PL-M12's, attached to the same entry ids"), PL-0009 (stream table; row 45, recorded in PL-0022), PL-0005 (heat reads tracking), PL-0020 (costs gated on cash); SC-0002, SC-0008, SC-0011. **Design:** v2 pack §§2-4 ("Precursor eras (§7)"); spec §§7.1-7.2. **Research:** dossier v2 §5.1, §7, §8; dossier v1 §3. **Core:** sim-core v1.0.0, unchanged. **Depends on:** PL-M11 and PL-M13, merged; `main` at `c3998ba`. **Lane:** beside PL-M14 and PL-M19.

## What the code and a measurement say

| Found | Consequence |
| --- | --- |
| A precursor's cost, risk and tracking are constants in `precursors.yaml`, read in four places (`supply.node_cost_cents`, `supply.scheduling_risk_bp`, `heat._tracking`, the views) | they become one function of node and month; before 2017 it returns the constants |
| PL-M11 already has the right node: a `founding` family with an `early` project (the P2P era) opens to everyone on a date, and earlier to whoever researched it | each substitution family is such a node; no new kind of research |
| The generated calendar already draws a product for each precursor control and stores nothing | its entries gain supply effects; no draw of row 36 moves |
| **Demand is not scarce.** In December 2018 the market wants about 3,000 lots of fentanyl and 4,900 of methamphetamine; a large rival's full capacity is 60 and 500 | being first cannot win share through rationed demand. It must act on what each organisation can supply (question 3) |
| **About half the rivals have cash.** Aggressive strategy, seeds 1-8: 22 of 40 live rivals hold dirty cash above zero in December 2018, 8 of 20 in December 2025 (cautious: 21 and 13 of 35). All of them make methamphetamine and three in five make fentanyl | PL-M11's gate of 12 months' costs would leave almost no race; substitution needs its own gate (question 4) |

## Out of scope

- Corridors, producing regions, imported products and new markets (PL-M14); lawful businesses and the exit (PL-M19). No file of theirs is touched.
- Cannabis, heroin and cocaine. Opium poppy shows its 1961 listing and never changes.
- Retuning any v1 key, PL-M13's cycle chances, or the agency's answers to controls (PL-M13's).
- New events, LLM text, supplier betrayal, and automation choosing a family. PL-M17's production owner already replaces a supplier that stops trading.

## Content rules for this milestone (PL-0008)

1. **A precursor is named only once a public control list names it.** Before its listing decision it appears as "Unlisted fentanyl precursor" or "Unlisted methamphetamine precursor", with a number. The name appears in the month of the decision, with the list cited.
2. **No real chemical is named beyond the dossier's §5.1.** Substitutes for the generated years, and any the dossier does not name, stay generic for good ("Precursors listed in 2028, generated").
3. **The only link is "requires"** (a family's `accepts`). No new precursor lists another as a substitute. Families follow the order of listing dates and no other order, and the data says so.
4. **Families are named by order** ("Second precursor era"). A summary says "Opens this process family for its product" and nothing about how.
5. The MDMA precursors of the 2019 listing are left out: the game has no such product. All numbers are fictions, tagged A; dates carry the dossier's tags.
6. A new test holds rules 1-3 over the data and over the API at a date before and after each listing. New names are listed for Reece's review.

## The model

### 1. The timeline (`plaza/data/precursor_eras.yaml`, new)

A **control** names a `policy_shocks.yaml` entry by id, the nodes it reaches, and a step size. It is announced in the entry's month and **lands** in its `in_force_ym` (else the same month). Steps add up and are capped.

| Step | Cost (of base) | Scheduling risk | Tracking | Each supplier's chance to drop it |
| --- | --- | --- | --- | --- |
| Listing | +50% | +3,000 bp | +1 | 50% |
| Tightening | +20% | +1,500 bp | 0 | 25% |
| Caps | 3x base | 9,000 bp | 5 | the last trading supplier never drops |

| Lands | Entry | Listing (named by the entry) | Tightening (dossier's game reading, A) |
| --- | --- | --- | --- |
| before 2017 | the 2005-2008 Mexican and US controls; the lists cited in `precursors.yaml` | shown on ephedrine, pseudoephedrine, P2P, NPP and 4-ANPP; **no step**: v1's constants already hold them (question 1) | |
| Oct 2017 | UN listing | NPP, 4-ANPP | |
| Nov 2019 (A) | UN listing | APAA | P2P |
| Nov 2020 | UN listing | MAPA | |
| Nov 2022 | UN listing | norfentanyl, 4-AP, 1-boc-4-AP | |
| May 2023 | Mexico's precursor law | | every synthetic precursor |
| Nov 2023 | US-China cooperation | | those sourced in East Asia |
| May 2024 | China's licence catalogue | | those sourced in East Asia |
| Dec 2024 (A) | UN listing of 18, one whole family | 4-piperidone, 1-boc-4-piperidone; the generic methamphetamine group | |
| Jul 2025 | China's domestic listing | | 4-piperidone, 1-boc-4-piperidone |
| Nov 2025 | China's export licences | | those sourced in East Asia |
| Jun 2026 (A) | Mexico's health-law reform, six months after approval | | every synthetic precursor |
| 2026 on | each generated precursor control, 6 months after its entry | the newest group in trade for the product it drew | |

The class-wide controls of 2018, 2019 and 2025 cover finished substances, not precursors, so they stay news.

### 2. The families

Each is a `founding` node with an `early` project. Research may start when the control that prompts it is **announced**. The family opens to everyone 24 months after that control **lands**, so a player who never researches is squeezed for a time, never shut out.

| Product | Family | Accepts | Research from | Opens to all |
| --- | --- | --- | --- | --- |
| Fentanyl | Synthetic-opioid era (v1) | NPP, 4-ANPP | - | Jan 2013 |
| | Second precursor era | the three listed in 2022 | Mar 2017 | Oct 2019 |
| | Third precursor era | the two listed in 2024 | Mar 2022 | Nov 2024 |
| | Fourth precursor era | generic group | Mar 2024 | Dec 2026 |
| Methamphetamine | Ephedrine era, P2P era (v1) | as v1 | - | as v1 |
| | Third precursor era | APAA, MAPA | Mar 2019 | Nov 2021 |
| | Fourth precursor era | generic group | Mar 2020 | Nov 2022 |
| | Fifth precursor era | generic group | Mar 2024 | Dec 2026 |
| Both | three further generic families each | generic groups | when a generated control on the product is announced | 24 months after it lands |

Research costs $60,000 over 8 months, one project in the production branch as now. A new family starts at the price and quality of the one it replaces (A). If a dynasty game uses up the ladder, later controls add steps up to the caps.

### 3. Suppliers

- A node's suppliers join the game when its family can first be researched. They are drawn as New game draws them, listed after every existing supplier, so no earlier id or draw moves.
- When a control lands, each of the node's suppliers draws once on **stream row 45 `precursor`**, key `(0, supplier_id)`. One that drops it stops trading, with a report line. A site that used it moves to the lowest-id trading supplier its family accepts, and the report says so.
- Dropping sets the supplier's existing `available_turn` out of reach. **No schema change is needed.**

### 4. Rivals and the lead

- A rival works in the newest family open to it. Its output and supply cost in that product carry the family's squeeze, from the same function as the player's.
- From the announcement, a rival that makes the product, has no project running and can pay the whole cost from cash starts the substitution with a monthly chance (20%, row 45, key `(1, rival_id)`). It pays and progresses by PL-M11's rules. Its December choice on row 43 leaves these nodes out.
- **The lead:** the first live organisation to complete a family makes 20% more of that product for 24 months while working in it, or until the family opens to all if sooner. Others are still squeezed, so its share of lots sold rises. This is computed from the completion turns PL-M11 already stores.

### 5. What the player sees

- **Supply chain:** a precursor's panel gains its era (Unlisted, Listed, Tightened), its timeline (date, entry, tag or Generated badge, effect), and cost, risk and tracking now against base. A **Substitution race** panel lists each synthetic product's families with your state (open, researching, can start, not yet), the date each opens to all, and who was first. A link opens the node on Research.
- **Explain** on cost, risk, tracking and the lead: the base, each control's step, the cap.
- **Hidden (SC-0008):** a rival's project and progress never reach the API. Only the first through is named, as World news (question 5).
- API: fields on `GET /supply-chain` and `GET .../supply-chain/{node}/explain`. CLI: `plaza inspect` prints eras.

## Sub-tasks (commit after each)

1. **ADR and data.** PL-0022; `precursor_eras.yaml`; the new nodes, families and research nodes; `eras.*` in `balance.yaml`; row 45; the content test.
2. **The pure functions** (`plaza/sim/precursors/`): timeline, terms by month, families' dates, the lead. Hypothesis: terms never fall, stay within caps, and equal the constants before 2017.
3. **The engine reads them:** cost, risk, tracking, suppliers joining and dropping, the site's fallback.
4. **Research and rivals:** family dates, the monthly start, squeeze, lead. Seeded tests for row 45.
5. **API, CLI, screen**, `e2e/m12.spec.ts`, and a practice save `pt-substitution` (mid-2017, the first race open).
6. **Balance:** a `substituter` player (the aggressive strategy, plus each substitution from spare cash, switching when it opens); the readings below; v1 rows re-read on seeds 1-40.
7. **Timing and close.** A year-30 test with every era live; golden and state-cache turns after 2016 re-recorded once with the reason; CHANGELOG under [Unreleased]; merge.

## Working beside PL-M14 and PL-M19

- Claimed here: **stream row 45, ADR PL-0022, no schema version**. The other lanes should take rows from 46.
- Shared files (`turn.py`, `streams.py`, `balance.yaml`, `CHANGELOG.md`, `docs/balance-targets.md`, `docs/tasks/README.md`) take appended lines only. `main` is merged in by merge commit, and records are re-recorded after the last such merge.
- `markets.yaml`, `routes.yaml`, `plazas.yaml`, `imports*`, `books*` and `fronts*` are not edited.

## Acceptance criteria

- [x] Every named precursor shows its timeline to 2025 from the dossier's entries, then generated controls marked Generated.
- [x] A control raises cost, risk and tracking and makes suppliers drop the node (unit, property and seeded tests); a node always keeps one supplier.
- [x] Each substitution opens early by research and to all on its date; rivals race on row 45; the first through holds the lead (tests for the player first and a rival first).
- [x] The Supply chain screen shows eras and the race with Explain; no rival's progress reaches the API.
- [x] The content test and guard pass; no precursor is named before its listing.
- [x] **`test_v1_window.py` passes without being re-recorded**, and golden records to December 2016 are unchanged. Every v1 row of `balance-targets.md` keeps its verdict. T-M3c-1 to T-M3c-3 read 20 years: if one leaves its band, I stop and report.
- [x] Readings T-M12-1 to T-M12-4 recorded, and T-M13-2 to T-M13-5 and T-M11-2 and T-M11-3 re-read.
- [x] Year 30 under 500 ms (`make check-timing` alone); seeds 1-10 still reach December 2035 (T-M7b-3).
- [ ] `make check`, `make e2e` and CI's `check`, `e2e` and `determinism` green; merged with `Milestone-Tag: pl-m12-done`.

**Readings for PL-M20** (seeds 1-40, 30 years, no bands): **T-M12-1** the substituter's synthetic revenue against the aggressive strategy's, over months both still play; **T-M12-2** the first-through's share of lots sold, the 12 months before and after; **T-M12-3** rivals through each substitution and the leader's margin in months; **T-M12-4** lots made by a family that does not substitute, before and after each control.

## Questions for Reece (each with a proposed default)

1. **Controls before 2017.** *Default:* shown on the timeline with no new effect, since v1's numbers were tuned with them in. The v1 window then stays byte-identical. *Alternative:* apply the 2007-2008 controls to ephedrine. That is truer to the period, but it moves v1 targets.
2. **Unlisted precursors.** *Default:* generic until listed, and generic for good after 2025. *Alternative:* show the dossier's names from the start; the game would then name chemicals as substitutes years before any list did.
3. **How the first through gains share.** *Default:* 20% more output for up to 24 months, while others are squeezed. *Alternative:* no bonus, only others' squeeze. That is simpler, but the gain disappears once two organisations are through.
4. **Rivals' cash gate.** *Default:* a substitution needs only its own cost in cash, so about half the rivals can race in 2018. PL-M11's 12-month gate stays for every other node. *Alternative:* keep 12 months, which leaves almost no race.
5. **Who was first.** *Default:* World news names the rival, as it does for a tier III advance. *Alternative:* "another organisation", unnamed.
6. **Opening to all.** *Default:* 24 months after the control lands. *Alternative:* never; an organisation that skips the research keeps the squeezed family for good.
7. **A site whose supplier drops out.** *Default:* it moves to the next trading supplier and reports it. *Alternative:* it stops until the player chooses, which is v1's rule for an empty slot.

## Decisions made

Reece approved this brief with every default (2026-12-22). Engineering decisions the brief and the ADRs did not settle:

1. **A broad control reaches only what a list has already reached.** Entries on "every synthetic precursor" or "sourced in East Asia" tighten the precursors listed by the month they land. An unlisted one is untouched: a control cannot tighten what no list names. This narrows the tables above.
2. **Neutral data keys and names.** Node keys reach the API, so they are `fentanyl_2a`, not a name. New families are "Fentanyl: second precursor era", and all share one era text and one summary.
3. **The future is not shown.** A family, its precursors, its research node and its dates appear nowhere (screen, API, CLI, errors) until its prompting control is announced. The API gives one answer for an unannounced node and for one that does not exist.
4. **One drop draw a month.** A supplier whose node gets two controls in one month draws once, at the higher chance. When every supplier of a node would leave, the lowest id stays.
5. **If the first through collapses**, the next to have completed holds first place, inside its own window.
6. **A rival's squeeze** is that of the least squeezed precursor its family accepts, and a rival starts the newest-prompted family it may, as section 4 says ("the newest family open to it").
7. **Mexico's reform** has no in-force month in `policy_shocks.yaml`, so June 2026 is given in `precursor_eras.yaml` (`lands`, tagged A).
8. **T-M12-4 reads all five strategies**, not the aggressive one alone: none researches a substitution, and the aggressive strategy has usually lost its fentanyl lab by 2017.

9. **Readings** are in `docs/reports/PL-M12-readings.md` and `docs/balance-targets.md`, "Moved at PL-M12". No key was tuned after the brief.
10. **The era timing test** races every rival at certainty from January 2026, not 2017: from 2017, seed 7's load ends in 2032, before year 30 (PL-M11's timing test lifts its gate from 2026 for the same reason).
11. **The `nightly` calibration job** passes its 45-minute limit on this branch (run 50970317029) and on `main` (`c3998ba`, run 50808626379), so its guarded run was made locally. The nightly test job passed on the branch.
12. **The timing tests share one 29-year save.** `check` on #41 ran past its 30-minute limit on a slow runner (run 50984755374; the push run of the same commit passed in 24 minutes), and this milestone's timing test had added two minutes. The plain, automated and reach tests had each played the same 29 years; the save is now played once and each test times its own copy. Loads, months and the budget are unchanged, and so is the job's limit.

## Follow-ups

- The `nightly` calibration job no longer fits its 45 minutes, so the guard has not completed on GitHub since PL-M11 merged. It needs splitting across runners. `check` is also near its 30 minutes on a slow runner: running the timing tests as their own job would give room for PL-M14 and PL-M19.

For PL-M20, each with its evidence in `docs/balance-targets.md`:

- A control reaches the player mostly as cost, hardly as lost deliveries; a rival loses the whole share.
- A rival in the third methamphetamine era is worse off than in the P2P era from late 2020 to late 2022. Consider "the least squeezed family open to it" in place of "the newest".
- The first-through lead is worth little to a player whose lab is lost within the year.

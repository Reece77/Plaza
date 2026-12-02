# PL-M3a: Territory (brief)

Dec 2, 2026 · drafted by the PL-M3a session from Reece's instructions of 2026-12-02; **approved by Reece with one amendment (2026-12-02)**: claims, question 1

**Goal:** the map comes alive. The 24 plazas and 28 edges of PL-M0b's `plazas.yaml` become live state: each plaza has a holder, a control value (0-100), a tax yield, a local loyalty (0-100) and a contested status. Every month a held plaza's control drifts toward a target set by the members assigned to it (through PL-M2's crews and cells), the organisation's spending there, its local loyalty and the pressure on it. Below a threshold the plaza is contested; until PL-M7's conflict rules a contest only holds. Each held plaza pays its tax yield into the dirty book. Local loyalty follows patronage spending and restraint. Members build familiarity in the plazas they work. The Territory map shows holder, control and contested status, lets the player assign a crew or cell to a plaza, and explains each plaza's control and yield.

**ADRs:** PL-0004 (territory), PL-0003 (plaza tax and spending in the dirty book), PL-0009 (row 23 `plaza`), PL-0010 (what PL-M7 will resolve; nothing of it is built), PL-0011 (24 plazas), PL-0013 (exposure, plazas appended); `sim-core` SC-0002, SC-0004, SC-0006 (interfaces), SC-0008, SC-0011 · **Spec:** §3 (stages), §4.2 (assign members to cells and plazas), §9.1-9.4, §10.1 (plaza tax), §17 (Territory map; Explain) · **Reuse map:** §7 ("Territory: plazas with control, tax yield, local loyalty, contested status; nearest analogue: none; `geo/` gives the regions underneath"), §8 item 5 (interfaces tested against Plaza's territory provider before they freeze), "Ideas to expand" (the map component) · **Roadmap:** PL-M3a, lane A ("the corridor's plaza map: control, tax yield, local loyalty, contested status"; depends on PL-M1b and PL-M2) · **Core:** `sim-core` v0.4.1 (`c974fdd`; no library change from v0.4.0, question 7) · **Depends on:** PL-M1b and PL-M2 (both merged) · **Lane:** A

## Out of scope

Rivals as holders, rival pressure, turf contests and their resolution (PL-M7; every plaza not the player's is held by **unaligned** until then). Heat, and the heat that holding or contesting a plaza adds (PL-M5). Sites, capacity and production in a plaza (PL-M3b). Routes, tolls and the lower cost and risk of routes through held plazas (PL-M3c; PL-0004 decision 2). Informants and the press fed by low loyalty (PL-M5, PL-M8): loyalty is exposed for them to read, nothing reads it yet. Loyalty lost to violence outcomes and seizures (PL-M5, PL-M7): no caller exists, so no effect type is added for it. Plaza holders on the council and tribute (PL-M6). Recruitment limited to held plazas (PL-M1b decision 2's option). An automated plaza area run by a lieutenant (sim-core `AreaRule`; PL-M17's delegation). Wars and intensity (PL-0010; PL-M7). No stubs for any of these.

## Sub-tasks (commit after each)

1. **sim-core v0.4.0 to v0.4.1** (question 7; *done*). Pin `v0.4.1` and lock it. 0.4.1 changes only sim-core's CI (SC-0018), so the UI manifest is unchanged, golden snapshots and the state cache pass unchanged and are not re-recorded, and the CHANGELOG line says so.
2. **Territory data.** All values placeholders (A) until PL-M10; validated at load, cross-checked by `check_consistency`, linted by the content-rules guard, every value line tagged.
   - `plazas.yaml`: each plaza gains `trade_bp`, its local trade against its kind's norm (a sierra district below 10,000, a large city or busy crossing above).
   - `balance.yaml` gains a `territory` section:
     - by kind (`district`, `crossing`, `port`, `corridor`): `tax_cents` (a month's yield at full control and the standard tax level, before `trade_bp`), `garrison` (weighted members for full presence) and `pressure_bp` (the standing pressure of a plaza of that kind);
     - the start: `start_plaza`, `start_control_bp`, `start_loyalty_bp`; a claim: `claim_control_bp` (placeholder 1,500) and `claim_loyalty_bp`;
     - control: `base_bp`, `presence_max_bp`, `spend_max_bp`, `spend_half_bp` (spending, in basis points of the plaza's tax base, that gives half of `spend_max_bp`), `loyalty_span_bp`, `drift_bp` (share of the gap closed each month), `noise_sd_bp`, `contest_below_bp`, `contest_clear_bp`;
     - loyalty: `base_bp`, `patronage_max_bp`, `patronage_half_bp`, `drift_bp`, `noise_sd_bp`;
     - `role_weight` by role (enforcer and lookout above couriers and producers; question 3);
     - `tax_levels`: `light`, `standard`, `heavy`, each with a yield factor and a loyalty term (question 4);
     - `contested_yield_bp`: the share of yield a contested plaza still pays.
   - `accounts.yaml` gains two dirty-book costs, `D5600_plaza_upkeep` and `D5700_patronage` (question 6).
   - `familiarity` gains the home and other familiarity spans the levels need now that areas exist.
3. **The territory sub-state.** Register a `territory` sub-state: one record per plaza, sorted by id: `holder` (an organisation id; `0` is unaligned), `control_bp` and `loyalty_bp` (0-10,000, shown as whole numbers 0-100), `contested`, `tax_level`, `upkeep_cents` and `patronage_cents` (the player's monthly spending there); the unit assignments (unit id to plaza id); and the home plaza.
   - A new game holds `territory.start_plaza` (question 2) at the start control and loyalty; the other 23 plazas are unaligned. Unaligned plazas carry no control, loyalty or yield: they are shown as unaligned.
   - Turn 0 draws nothing new.
4. **Plazas as familiarity areas** (PL-M1a decision 2).
   - `area_keys` become the plaza keys in id order. `familiarity_main_draws` stays 0, so every area draws from sim-core's jumped sub-stream and no earlier draw moves (TST ADR-0013's append rule). A seeded test holds that, on the same seed, every member's skills, personality, potential, strain and reveals are identical to `main`.
   - The starting crew's home area is the start plaza. A recruit's home area is the organisation's lowest-id held plaza in the search's region, else that region's lowest-id plaza (no draw).
   - A member's hours fall in their plaza (sub-task 5's rule), so familiarity grows where they work and decays elsewhere (sim-core `grow_familiarity`). Familiarity is shown as revealed ranges on the Person screen; nothing else reads it in this milestone.
   - Saves made before this milestone gain the areas at the minimum familiarity, with the home area at its span's midpoint (the migration; no draw).
5. **Assignment and the player's actions** (spec §4.2), through PL-M1b's action dispatcher, action log and `POST /actions`, each refused with a domain error and no change when a rule is broken:
   - `assign_unit(unit_id, plaza_id | None)`: a crew or cell works a held plaza. A unit under a region may only work plazas in that region's zone. A region cannot be assigned (it covers its zone).
   - **Claims** (Reece's amendment to question 1): `assign_unit` to an unaligned plaza adjacent (by an edge) to a held plaza starts a claim. The plaza is contested from the claim, at `claim_control_bp` and `claim_loyalty_bp`, and becomes held only when its control drifts to `contest_clear_bp` or above. Withdrawing the last unit from a claim (reassigning it, or dissolving it) lapses the claim back to unaligned. Spending can be set on a claim; its tax level cannot until it is held.
   - `release_plaza(plaza_id)`: a held plaza other than the home plaza, or a claim, returns to unaligned and its assignments are cleared.
   - `set_plaza_spending(plaza_id, upkeep_cents, patronage_cents)` and `set_tax_level(plaza_id, level)`, within bounds from `territory`.
   - `set_home_plaza(plaza_id)`: any held plaza.
   - **Who works a plaza:** an active member works the plaza of their unit, else of its nearest assigned ancestor unit, else the home plaza (question 8). Dissolving a unit clears its assignment (PL-M2's dissolve, extended).
6. **The territory phase** (question 5). A new phase `territory`, registered after `people` (in the `world` slot), so this month's hires, desertions and moves count. First, a claim with no unit working it lapses to unaligned. Then for each held or claimed plaza, in id order:
   - **Control target** `T = clamp(base + presence + spending + loyalty − pressure, 0, 10,000)`:
     - presence = `presence_max_bp × min(1, W / garrison)`, W the sum of the role weights of active members working the plaza;
     - spending = `spend_max_bp × s / (s + spend_half_bp × tax base / 10,000)`, s the month's upkeep;
     - loyalty = `loyalty_span_bp × (loyalty − 5,000) / 5,000`;
     - pressure = the kind's `pressure_bp` (PL-M5's heat and PL-M7's rivals add their terms later).
   - **Drift:** control moves by `drift_bp` of the gap to T, plus normal noise of `noise_sd_bp`, clamped 0-10,000.
   - **Loyalty target** `= clamp(base + patronage + the tax level's term, 0, 10,000)`, patronage as spending above with `patronage_*`; loyalty drifts the same way with its own `drift_bp` and noise.
   - **Draws:** one generator per plaza from row 23 `plaza`, key `(plaza_id,)`: control noise, then loyalty noise. Only held and claimed plazas draw; the key keeps each plaza's draws independent of the others.
   - **Contested:** a held plaza becomes contested when its control falls below `contest_below_bp`, and clears at `contest_clear_bp` or above (a band, so it does not flicker). A contest only holds: a held plaza keeps its holder, even at control 0, and nothing resolves it before PL-M7.
   - **Claims:** a claim is contested from its first month. When its control reaches `contest_clear_bp` it becomes held and uncontested. A claim pays no tax and costs its upkeep and patronage.
   - **Tax yield** (held plazas only) = tax base (kind's `tax_cents` × `trade_bp`) × the tax level's factor × control share, × `contested_yield_bp` when contested, in whole cents. One balanced dirty-book entry per plaza with the plaza as a dimension: debit `D1000_cash`, credit `D4100_plaza_tax`. Upkeep and patronage post as two more entries (debit `D5600_plaza_upkeep` or `D5700_patronage`, credit `D1000_cash`).
   - **Inbox:** a log item when a plaza becomes contested or clears, when a claim starts, is won (becomes held) or lapses, and when a plaza is released.
7. **Plaza's real providers for the core's interfaces** (sim-core 0.x interfaces; PL-M3a is the gate before they freeze at 1.0). Replace the assumptions of `plaza_like`'s territory fixture with Plaza's own code, without editing sim-core:
   - `PlazaTaxes`, a `WorkSource`: one `WorkItem` per held plaza with its month's yield; the territory phase posts what `gather_work` returns.
   - `TerritoryKpis`, a `KpiProvider`: `plazas_held`, `plazas_contested`, `mean_control_pct` (whole percent) and `plaza_tax_cents`, on the snapshot.
   - Plazas as `simcore.people` areas (sub-task 4).
   - `AreaRule` (`plaza_like`'s `Collection`) is not used: a plaza run by an owner at a drawn quality is PL-M17's delegation. `EffectType` is not used until a caller exists (PL-M5, PL-M7).
   - The **interface report**, `docs/reports/PL-M3a-core-interfaces.md` (for sim-core's 1.0 freeze): for each interface, whether Plaza's real provider fits it unchanged, and anything that would have to change before 1.0.
8. **Exposure gains plazas** (PL-M2 question 2, accepted). Each member can also name the held plazas their unit and the units they can already name work. Shown beside member exposure on the Organisation screen as plaza exposure; the member part is unchanged (a test holds PL-M2's exposure figures identical).
9. **Explain** (spec §17). Pure functions build each held or claimed plaza's control breakdown (target terms, the gap, the drift, the month's noise as one "local events" line) and a held plaza's yield breakdown (tax base, level, control share, contested factor), from the same numbers the phase uses. For a claim, Explain adds the months-to-held estimate as a range (Reece's amendment): the months the drift takes to reach `contest_clear_bp` at the current target, with the noise at ±1 sd a month giving the range's ends, or "not at this target" when the target is below the threshold. Every term is built from displayed values only (question 3), so Explain never reveals a hidden value.
10. **Persistence.** Alembic schema v5 (`0005_territory`): plaza state, unit assignments, the home plaza, and familiarity rows for the plaza areas, with mappers both ways and the round-trip test; the migration fills saves made before it (sub-tasks 3 and 4). Update `docs/data-dictionary.md`.
11. **API and CLI.**
    - `GET /api/saves/{slug}/map` gains, for each plaza, holder (`player` or `unaligned`), whether it is a claim, control, loyalty, contested, tax level, this month's yield, spending and assigned units; and the home plaza.
    - `GET /api/saves/{slug}/plazas/{id}/explain/{control|yield}`.
    - The new actions through `POST /api/saves/{slug}/actions`.
    - `plaza inspect` prints plazas held with control, loyalty, yield and contested. Regenerate OpenAPI and the client.
12. **Front end: the Territory map goes live** (spec §17).
    - The map colours each plaza by holder (yours or unaligned), draws control as a ring and marks a contested plaza; keyboard navigation from PL-M0b is kept.
    - The plaza table gains holder, control, loyalty, yield, contested and units (TanStack).
    - The plaza panel shows holder or claim, control and its target, loyalty, yield, the units and members working it, with Explain for control and yield (and a claim's months-to-held range); and the actions: assign a crew or cell (to a held plaza, or to an adjacent unaligned plaza to start a claim), release, spending, tax level, set as home.
    - Overview gains a Territory card (plazas held, contested, plaza tax). Playwright smoke test `m3a.spec.ts`: assign a crew, claim a plaza, continue, open Explain.
13. **Guards and snapshots.**
    - Unit tests: data loading and consistency, each action's rules and refusals, who works a plaza, the control and loyalty targets, drift, the contested band, yield, the entries, the KPIs, the Explain breakdowns summing to the values shown.
    - Seeded tests: same seed and same actions, same control and loyalty; a plaza's draws do not change when another plaza is claimed; the familiarity append moves no earlier draw.
    - Hypothesis properties: control and loyalty stay within 0-10,000; every territory entry balances in the dirty book; a held plaza is never lost; a claim with no unit never survives the month; a claim never pays tax; every plaza has exactly one holder and a released plaza has no assignments; attributes and familiarity stay 1-20.
    - Hidden values: the full API dump test covers the new endpoints; Explain carries no hidden field.
    - **Turn time** (Reece): 360 months with recruitment and territory running, measured and recorded in Decisions made.
    - Golden seeds 1-3 and the state cache are re-recorded once, because the territory sub-state joins the state, plaza tax enters the dirty book and familiarity is tracked. Before re-recording: on all three seeds every member's attributes, the org and recruitment sub-states and the payroll are identical to `main`, and the only new ledger lines are plaza tax, upkeep and patronage. The reason goes in `CHANGELOG.md`.

## Acceptance criteria

- [x] Sub-task 1: Plaza runs on sim-core v0.4.1; nothing moved. *Met: `make check` green with golden snapshots and the state cache unchanged, not re-recorded.*
- [ ] A new game holds the start plaza; the other 23 are unaligned; the map shows holder, control and contested status.
- [ ] The player can assign a crew or cell to a held plaza, start a claim on an adjacent unaligned plaza by assigning one there, release a plaza, and set its spending and tax level; every refused action changes nothing.
- [ ] A claim is contested from the start at the claim control, pays no tax, costs its upkeep, becomes held when control passes the threshold, and lapses to unaligned when no unit works it; Explain shows its months-to-held range.
- [ ] Control drifts monthly toward a target from members assigned, spending, local loyalty and pressure, drawing on `plaza` (seeded test); below the threshold the plaza is contested and keeps its holder.
- [ ] Each held plaza's tax yield posts to the dirty book in a balanced entry, and the `plaza_tax_cents` KPI matches it (test).
- [ ] Local loyalty rises with patronage and a lighter tax level, and falls with a heavier one (unit tests).
- [ ] Members' familiarity grows in the plaza they work; no earlier draw moved (seeded test against `main`).
- [ ] Explain for control and yield sums to the values shown and reveals no hidden value.
- [ ] The interface report is written as `docs/reports/PL-M3a-core-interfaces.md`.
- [ ] Turn time over 360 months with recruitment and territory is measured and recorded.
- [ ] At the merge, the amended design-pack sections (PL-0002, PL-0003 §6, PL-0009 row 33, spec §4.1 and §9) are copied from the Claude docs, `test_design_pack.py`'s hashes updated, with a CHANGELOG line.
- [ ] `make check`, `make e2e` and CI's `check`, `e2e` and `determinism` green; golden snapshots and the state cache re-recorded once with a CHANGELOG line.
- [ ] Merged through a pull request with `Milestone-Tag: pl-m3a-done`.

## Manual check (Reece)

Start a game and open the Territory map: the start plaza is yours, the rest unaligned. Make a crew of three and assign it to a neighbouring plaza: a claim starts, contested at low control. Continue month by month: its control climbs toward its target while the home plaza, with fewer members, slips, and Explain gives the months-to-held range. When control passes the threshold the plaza is yours and starts paying tax. Open Explain on each. Set the new plaza's tax to heavy and watch its loyalty fall and its yield rise; add patronage and see loyalty recover. Strip a plaza of members until it turns contested, and see it stay yours. Open a member who works there: their familiarity with that plaza has risen. Close and reopen the save.

## Reece's decisions (2026-12-02)

Defaults 2-8 accepted as written. Question 1 amended: assigning a crew or cell to an unaligned plaza adjacent to one you hold starts a claim; the plaza is contested from the claim at low starting control (`claim_control_bp`, placeholder 1,500) and becomes held only when control drifts past the contested threshold; while contested it pays no tax and costs upkeep; a held plaza cannot be lost before PL-M7; a claim abandoned (crew withdrawn) lapses to unaligned; Explain shows the claim's months-to-held estimate as a range. Reece amended ADR PL-0002 (the territory phase), PL-0003 §6 (the two costs), PL-0009 row 33's key (from PL-M1b) and spec §4.1 and §9 in the Claude docs (2026-12-01); they are copied into `docs/` at this milestone's merge. Also: measure turn time over 360 months with recruitment and territory, record it here, and write the interface report as `docs/reports/PL-M3a-core-interfaces.md`.

## Questions for Reece (as asked; answered above)

1. **Taking plazas before PL-M7.** With every other plaza unaligned and contests unresolved until PL-M7, the player could otherwise never hold more than the start plaza for this milestone's life.
   - *Default:* an unaligned plaza adjacent to a held one may be **claimed** by assigning a crew or cell to it. It starts at `claim_control_bp` (placeholder 35) and drifts from there. A held plaza is never lost before PL-M7: below the threshold it is contested and keeps its holder, even at control 0, and yields only its contested share. PL-M7 makes unaligned plazas resist and lets contests change hands.
   - *Alternative:* no claims before PL-M7; the player holds only the start plaza.
2. **The start plaza.** *Default:* Sierra Madre (Sinaloa), plaza 4, a low-trade district in the producing region next to Culiacán, the Durango and Chihuahua sierra; so growth means claiming richer plazas. *Alternatives:* Culiacán (1) or Los Mochis (3).
3. **Presence counts members by role, not skill.** Control's presence term weights each member working the plaza by role (`role_weight`: enforcer and lieutenant 1.0, lookout and cell leader 0.75, others 0.5; placeholders). True skills stay out, so Explain is exact without revealing hidden values. Security skill and morale enter with PL-0010's strength in PL-M7. *Default:* yes.
4. **Restraint is the tax level.** Each held plaza has a tax level: `light` (60% of the standard tax, loyalty target +10), `standard` (100%, 0), `heavy` (140% of it, −15). Restraint is choosing a lighter level. *Default:* yes, placeholders as given.
5. **Where territory runs in the turn.** PL-0002's draft order has no territory phase. *Default:* a new `territory` phase after `people` and before `council`, so the month's hires, desertions and moves count, and the December council (PL-M6) reads this month's holdings. The turn-order test gains it.
6. **Accounts for plaza spending.** *Default:* two new dirty-book costs, `D5600_plaza_upkeep` and `D5700_patronage`, leaving `D5300_protection` for corruption and influence (PL-M16). *Alternative:* post both to `D5300_protection`.
7. **sim-core v0.4.1.** *Default:* pin v0.4.1 as sub-task 1 (no library change; sim-core's downstream gate already runs Plaza at it). *Alternative:* stay on v0.4.0.
8. **Members not assigned to a plaza.** *Default:* they work the home plaza, so the breakaway crew at the root holds the start plaza from turn 0, and assigning a crew elsewhere draws members away from home.

## Notes for the session

- sim-core is used as released: `simcore.interfaces` (`WorkSource`, `gather_work`, `KpiProvider`), `simcore.people` areas and growth, the ledger. Plaza's rules are Plaza's code. sim-core files are never edited; a defect goes to Reece.
- `plaza_like.py` (sim-core `tests/consumers/`) is read for its interface use only; its domain code (control in bp, the fixed collection gain, the contest that flips a plaza at 0) is not copied, and its contest flip is PL-M7's, not this milestone's.
- PL-M1b's and PL-M2's systems are used through their APIs: the action dispatcher, the org view (`build_org_view`) to find each member's unit, and the people phase's work month for hours by area. Extending `dissolve_unit` to clear an assignment and passing hours by area into `work_month` are integration edits in merged lanes' files (CLAUDE.md §11, TST rule 8 by analogy).
- No new dependency. The map stays hand-drawn SVG.
- Placeholder numbers are recorded with their values in Decisions made; tuning is PL-M10's.

## Decisions made

1. **Upgrade (sub-task 1).** sim-core `v0.4.1` (`c974fdd`), locked in `backend/uv.lock`. `git diff v0.4.0 v0.4.1 -- ui/` is empty, so the UI shell is not re-copied; `tools/check_ui.py` names the new tag with the same manifest sha256. `make check` passed with golden snapshots and the state cache unchanged.

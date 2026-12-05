# PL-M5a: Heat (brief)

Dec 5, 2026 · drafted by the PL-M5a session from Reece's instructions of 2026-12-05; **approved by Reece on 2026-12-05: all fifteen defaults accepted, with two clarifications (Reece's decisions below)**

**Goal:** every growth lever gets a visible cost. Heat (0-100) is held at four levels: each **person**, each **site** and each open **route** carry a stored value, and the **organisation's** heat is a weighted roll-up of those and of a few organisation-wide terms, computed each month and never stored as a value of its own. Each month heat decays slowly, `H <- H - d x H`, with `d` lower at high heat, so a hot organisation stays hot; then the month's sources add to it. The sources are the values earlier milestones stored for this one: products' heat and volume, sites' footprint and detectability, route risk and named-shipment outcomes (seizures add heat), fronts' exposure, mixed-cash front purchases, dirty cash held, held plazas, heavy tax levels, low local loyalty, conspicuous spending and the leader's personal attention, plus a simple **press attention** index (spec §14). Heat feeds what already exists: council confidence's heat term (PL-M6), plaza control pressure (PL-M3a) and members' hidden informant-risk drift (PL-M1b). Outcomes on heat, control and loyalty go through sim-core's `EffectType` and `EffectRegistry`, Plaza's first use. The player sees heat as **bands**, never exact values; Explain lists each source's share. The **Heat** screen shows the organisation, then each person, site and route; heat also appears on the Overview, the Territory map and the Person screen.

**ADRs:** PL-0005 (in full: four levels, the roll-up, sources, slow decay, bands with Explain, exact values hidden), PL-0006 (what PL-M5b's agency will read: heat, size, press attention; nothing of it is built), PL-0008 (content rules, in full), PL-0007 §1 (organisation heat in confidence), PL-0004 §3 (pressure on control), PL-0003 §3 and §5 (a front above plausible capacity and dirty cash held carry heat), PL-0009 (row 24 `heat` reserved, question 11), PL-0013 (exposure is not heat; it bounds what an informant gives, PL-M5b); `sim-core` SC-0002, SC-0003, SC-0004, SC-0006 (interfaces: `EffectType`, `EffectRegistry`), SC-0008 (hidden values and views), SC-0011, SC-0019 (the 1.0 freeze waits for a third `EffectType` consumer at PL-M7) · **Spec:** §2.1 (Enforcer: "more heat"), §2.2 (personal attention exposes the leader to personal heat), §2.3 (conspicuous spending raises personal heat), §5.4 (overpaying raises conspicuous spending), §6.1 (products' heat profile), §7.3 (bigger sites mean more heat), §7.4 (imports are traceable), §9.3 (seizures lower loyalty; low loyalty feeds the press), §10.2 (a front above plausible capacity raises its heat), §13.1, §14 (press attention raises organisation heat), §17 (Heat screen; Explain on every number) · **Reuse map:** `advisor/` (Explain breakdowns for heat), `press/` (press attention feeds organisation heat), `interfaces.py` (Plaza adds heat providers) · **Roadmap:** PL-M5, lane A, split by Reece into PL-M5a (heat) and PL-M5b (the agency, investigations, raids, arrests, informants, asset seizure) · **Research:** none: every number is a balance-tuned fiction (A) · **Core:** `sim-core` v0.5.0 (`fb98e32`), unchanged · **Depends on:** PL-M3c, PL-M4 and PL-M6 (all merged) · **Lane:** A

## Values earlier milestones stored for PL-M5

Every value a merged brief or file marks "stored for PL-M5", "heat scales it from PL-M5" or "a hook PL-M5 fills", and what this milestone does with it.

| Value | Where it is stored | Milestone | In PL-M5a |
| --- | --- | --- | --- |
| Product `heat` (1-5) | `products.yaml` | PL-M3b | site heat: volume term |
| Process family `heat` (1-5) | `process_families.yaml` | PL-M3b | site heat: volume term |
| Equipment tier `footprint`, `detectability` (1-5) | `equipment_tiers.yaml` | PL-M3b | site heat: standing and volume terms |
| Precursor and reagent `tracking` (1-5) | `precursors.yaml`, `reagent_categories.yaml` | PL-M3b | site heat: supply term (question 9) |
| Equipment purchases (a site's setup and upgrades, `D1200_sites`) | `supply` sub-state, ledger | PL-M3b | not a source: recorded as a purchase, not as an import with a route (Reece's decision 2) |
| Site output and capacity, last month | `supply` sub-state | PL-M3b | site heat: volume term |
| Route method `heat` (1-5) | `routes.yaml` | PL-M0b, PL-M3c | route heat: standing and volume terms |
| Route stored risk (`last_risk_bp`, 0-10,000) | `logistics` sub-state | PL-M3c | route heat: volume term; still not read by any seizure draw (question 10) |
| Named-shipment results; flow lots and cash lost | `logistics` sub-state | PL-M3c | route heat and its crew's heat; seizures through `EffectType` |
| Front `exposure_bp` (0-10,000) | `books` sub-state | PL-M4 | organisation term: fronts |
| Dirty cash bridged to buy a front (follow-up 15e) | `buy_front`'s bridge entry | PL-M4 | the leader's heat (question 6) |
| Dirty cash held (`D1000_cash`) | ledger | PL-M4 | organisation term: cash |
| The leader's account (`C1300_leader_account`) | ledger | PL-M4 | the leader's heat: conspicuous spending |
| Pay above the market rate (a lead policy) | `recruitment` sub-state | PL-M1b ("overpaying raises nothing else until heat exists") | the member's heat: conspicuous spending |
| Lobbying sit-downs ("personal heat is PL-M5's to add") | `council` sub-state | PL-M6 | the leader's heat: personal attention |
| Held, claimed and contested plazas; tax level; local loyalty | `territory` sub-state | PL-M3a | heat of the members working the plaza (question 4) |
| Members' and plazas' exposure (what a member can name) | derived, `structure.py` | PL-M2, PL-M3a (ADR PL-0013) | unchanged, not heat: kept for PL-M5b's informants (Reece's decision 1) |
| `pressure` in the control target | `territory.py` | PL-M3a ("PL-M5's heat ... add their terms later") | plus a heat term by the plaza's band |
| `CouncilHeat` hook (`t_heat`, 0) | `council.py` | PL-M6 | reads the organisation's band |
| Informant risk (hidden trait) | `Person.hidden` | PL-M1a, PL-M1b ("PL-M5's agency reads it") | drifts up under high personal heat; the agency's reading is PL-M5b's |
| The Enforcer's lean ("more heat") | `scenarios.yaml` | PL-M0b | the leader's heat gains more (question 7) |
| Strain factor (1.0), morale factor (1.0) | `members.py`, `recruitment.py` | PL-M1a, PL-M1b | unchanged (question 12) |
| Head of security's "suspicions about members" | `seats.yaml` | PL-M2 | PL-M5b (informants) |
| `lose_member(..., "arrested")`, `leader_lost(..., "capture")`, `seize(...)`, audits opening no case | hooks with no caller | PL-M1b, PL-M6, PL-M4 | PL-M5b |
| Product inventory valued in `D1100_product_inventory` | follow-up | PL-M3b | PL-M5b, with product seizure |
| Agency budget index and priorities | `agencies.yaml` | PL-M0b | PL-M5b |
| Stream rows 25 `agency`, 26 `case`, 27 `informant` | `streams.py` | PL-0009 | PL-M5b |

## Out of scope

The agency, its budget, priorities, research and political cycle; investigations, cases and their stages; raids, arrests, indictments, trials and pleas; informant recruitment, flipping, suspicion ranges and the head of security's suspicions; asset seizure and its cause; capture of the leader; valuing product inventory (all PL-M5b, which reads this milestone's values). Seizure odds on routes: named shipments keep PL-M3c's flat rates (question 10). Concealment research (PL-M11) and corruption reach (PL-M16): each is a registered hook that lowers nothing yet (question 13); quiet months lower heat by decay alone. Rivals' heat, rivals targeting by heat and violence outcomes from conflict (PL-M7). Heat events, field reports and press stories as text (PL-M8). Dated enforcement eras moving heat (PL-M13). Leader death at very high personal heat (PL-0011 question 9; PL-M18). No stubs for any of these.

## Content rules for this milestone (PL-0008)

Every new data file, comment, prompt, test name and screen string is under the guard. In addition:

- **Heat is a number and a band.** A source is named by what the organisation did ("output at the site", "a seizure on the route", "spending by the leader"), never by how anything was noticed, watched or traced. No method of detection, surveillance or investigation is named anywhere.
- **Seizures, audits and press attention** are outcomes in a log line ("press attention rose after a seizure"), never a scene.
- **Press attention** is an index. No real outlet, journalist or official is named; no story is written in this milestone.
- Every number is tagged A. The milestone's data review is Reece's manual check below.

## Sub-tasks (commit after each)

1. **Heat data.** `balance.yaml` gains a `heat` section, every value a placeholder until PL-M10 (A), validated at load and cross-checked by `check_consistency`:
   - scale and bands: values in basis points 0-10,000 (shown 0-100 as bands only); `bands` (question 1);
   - decay: `decay_max_bp` at 0 and `decay_min_bp` at 10,000, linear between;
   - site terms: `site_standing_bp` per footprint point, `site_volume_bp` (at full capacity, product heat 3, family heat 3, detectability 3), `site_supply_bp` per tracking point at full delivery;
   - route terms: `route_standing_bp` per method heat point, `route_volume_bp` (at full capacity and method heat 3), `risk_weight` (how much the stored risk adds), `seized_bp`, `partial_bp` (times the share lost), `delayed_bp`, `flow_loss_bp` per 1% of the month's lots or cash lost;
   - crew shares: `crew_share_bp`, the share of a site's or route's month that its crew carries as personal heat, split by role weight (PL-M3b's and PL-M3c's `role_weight`);
   - plaza terms on the members working a plaza (question 4): `held_bp` by kind, `claim_bp`, `contested_bp`, `heavy_tax_bp`, `low_loyalty_line_bp` with `low_loyalty_bp` per point below, `holder_extra_bp`;
   - conspicuous spending (question 5): `pay_lead_bp` per 10 points of pay above the market rate; `leader_spend_free_cents` a month and `leader_spend_bp` per $10,000 above it; `mixed_purchase_bp` per $10,000 of dirty cash bridged to buy a front;
   - personal attention: `sitdown_bp` per lobbying sit-down; the Enforcer's `enforcer_gain_bp` (question 7);
   - organisation roll-up (question 3): `weights` for leader, people, sites and routes, `top_people`, and the organisation terms `front_max_bp`, `cash_floor_cents`, `cash_bp_per_100k`, `cash_max_bp`, `press_max_bp`;
   - press (question 8): `press_decay_bp`, `press_seized_bp` per $10,000 of value lost in a named seizure, `press_audit_bp`, `press_contested_bp`, `press_split_bp`;
   - feeds (question 2): `council_points` by band, `pressure_bp` by band, `informant_line_bp` and `informant_drift`;
   - effects: `max_effect_bp` (the largest single heat change one effect may make), `seizure_control_bp` and `seizure_loyalty_bp` (question 6).
2. **The heat sub-state.** Register a `heat` sub-state, records sorted by key:
   - one **heat record** per person on the books, per site and per open route: level, id, and the value split by source (question 2), each part in basis points, their sum the value; marked `hidden_field()` (SC-0008), so only views reach the API;
   - the **press** index (0-10,000, hidden the same way) split by source;
   - last month's figures for display and Explain: each record's band, its band a year ago and the month's change by source (for the trend and the shares);
   - the leader's account balance at the last heat phase (for the month's spending) and the month's sit-downs counted.
   - A person who leaves the organisation, a closed site and a closed route lose their record at the next heat phase. A new game starts every record at 0, the Enforcer's leader included (question 7). Saves from before this milestone gain empty records in their first month. Turn 0 draws nothing new.
3. **Effect types** (`plaza.sim.effects`; sim-core's `Effect`, `EffectType`, `EffectRegistry`, `clamp_param`):
   - `add_heat`: target the record's id, params `level` (`person`, `site`, `route`), `source` (a key of the source list) and `points_bp`, clamped to `±max_effect_bp`; applying it adds to that source's part and clamps the record to 0-10,000 (scaling the parts in proportion when it clamps). An unknown level, source or record is an `InvalidEffectError`.
   - `plaza_control` and `plaza_loyalty`: target a held or claimed plaza, param `delta_bp`, clamped to `±seizure_control_bp` and `±seizure_loyalty_bp`; applying it moves the plaza's value and clamps it to 0-10,000. A plaza not held or claimed is refused.
   - One registry (`HEAT_EFFECTS`) holds the three. Every change to heat in this milestone, the month's sources included, is an `add_heat` effect through it; decay is the rule, not an effect.
4. **The heat phase** (PL-0002's `heat` phase, slot `people`, already registered as a no-op after `laundering`). It reads this month's production, logistics, sales and books, and last month's territory and council (territory runs later in the turn). No draw (question 11). In order:
   - **decay** each record: `d = decay_max - (decay_max - decay_min) x H / 10,000`; every source part falls by the same share, so the shares are unchanged by decay;
   - **site sources**, each site in id order: standing (`footprint x site_standing_bp`), volume (`site_volume_bp x output / capacity x product heat / 3 x family heat / 3 x detectability / 3`), supply (`site_supply_bp x` the mean tracking of its inputs `x` the share delivered);
   - **route sources**, each open route in id order: standing (`method heat x route_standing_bp`), volume (`route_volume_bp x lots moved / capacity x method heat / 3 x (1 + risk_weight x stored risk / 10,000)`), flow losses (`flow_loss_bp` per 1% lost), and each named result resolved this month (seized, partly seized by its share, delayed; stolen adds nothing);
   - **crews**: each site's and route's month, times `crew_share_bp`, split among the active members who work it by role weight (the leader's root crew included);
   - **plazas**, each held or claimed plaza in id order, on every active member working it: `held_bp[kind]` (or `claim_bp`), `contested_bp` when contested, `heavy_tax_bp` at the heavy level, and `low_loyalty_bp` per point of loyalty below the line; the plaza's holder carries `holder_extra_bp` more;
   - **conspicuous spending**: each member paid above their market rate; the leader's account's rise this month above the free line; dirty cash bridged this month to buy a front, on the leader;
   - **personal attention**: the month's lobbying sit-downs, on the leader;
   - **press** decays, then rises from this month's named seizures (by value lost), front audits, plazas newly contested and crew splits;
   - the **organisation roll-up** (computed, not stored; question 3) and the month's log lines: a level whose band rises or falls, and the organisation's band when it changes.
   Each source becomes one `add_heat` effect (level, id, source, points), applied in this order through `HEAT_EFFECTS`.
5. **Seizures as effects** (question 6). In the heat phase, each named shipment resolved this month as seized or partly seized also lowers control and local loyalty in every held plaza on its route's path by `seizure_control_bp` and `seizure_loyalty_bp` (times the share lost), as `plaza_control` and `plaza_loyalty` effects. Logged as an outcome ("a seizure on the Nogales route cost control in Hermosillo").
6. **Heat feeds what exists** (question 2):
   - **Council confidence** (PL-M6): `CouncilHeat` returns `council_points[band]` of the organisation's band; Explain's existing "Organisation heat" line shows the points and names the band.
   - **Plaza control pressure** (PL-M3a): the control target's pressure gains `pressure_bp[band]` of the plaza's band. A plaza's heat is derived, not stored: the hottest site in it, the mean of the members working it and the hottest open route through it, weighted (question 4). Control Explain gains a "Heat (band)" line.
   - **Informant risk** (PL-M1b, hidden): in the people phase, after PL-M1b's pay drift, a member whose heat is above `informant_line_bp` gains `informant_drift x (H - line) / 10,000` informant risk, clamped to 1-20. No draw; it never falls; nothing shows it.
7. **Hooks for later milestones.** `HeatRelief` (concealment research, PL-M11; corruption reach, PL-M16): a registered protocol giving each record's monthly relief in points, applied as negative `add_heat` effects with their own source key; both providers return 0 in this milestone (question 13).
8. **Plaza's providers.** `HeatKpis`, a `KpiProvider`: `org_heat_band`, `press_band`, `hot_people`, `hot_sites`, `hot_routes` (counts at `high` or above). Bands only: the snapshot is a served value. The exact organisation value is kept for PL-M5b inside the engine (`organisation_heat(state, data, balances)`, a pure function).
9. **Explain and views** (spec §17; question 2). Pure functions, from the same numbers the phase uses; views declared with `@view` over the heat records:
   - each **record**: its band, the trend (rising, steady, falling over the month and over the year), and each source's share of the present value in 5% steps, largest first, with sources under 5% as "other";
   - the **organisation**: its band, each roll-up term's share in 5% steps (leader, people, sites, routes, fronts, cash, press), and the hottest person, site and route by band;
   - a **plaza's** band, with the share of its sites, people and routes;
   - the **press** index: band and shares.
   No view, Explain, log line or KPI carries an exact heat value.
10. **The 1.0 note.** `docs/reports/PL-M5a-effects.md`, for sim-core's 1.0 freeze: how Plaza's three effect types used `Effect`, `EffectType`, `EffectRegistry` and `clamp_param`; whether each fitted unchanged; and anything to settle before 1.0 (for example: no label or source field on `Effect`, so Explain keeps its own record; `params` are flat scalars; `apply` returns state only, so an effect cannot post an entry or a log line). PL-M7's conflict outcomes are the third consumer SC-0019 waits for.
11. **Persistence.** Alembic `0010_heat` on `0009_council`: heat parts (level, id, source, bp), press parts, last month's figures, the leader-account mark. Written through PL-M3a.1's row sync, rows only when they change, with the round-trip test. Update `docs/data-dictionary.md`.
12. **API and CLI.**
    - `GET /api/saves/{slug}/heat`: the organisation's band, trend and terms' shares; press; tables of people, sites and routes with band and trend; each plaza's band.
    - `GET .../heat/explain/organisation`, `.../heat/explain/{person|site|route}/{id}`, `.../heat/explain/plaza/{id}`, `.../heat/explain/press`.
    - `StateOut` gains the organisation's band and press band for the Overview; `MapPlazaOut` and the route payload gain a band; the Person endpoint gains the member's band and trend.
    - `plaza inspect` prints bands by level. Regenerate OpenAPI and the client.
13. **Front end** (spec §17), dark shell, TanStack tables, keyboard reachable:
    - **Heat** (appended to the navigation after Council): the organisation's band and trend with Explain; press; then three tables, people, sites and routes, each sortable by band with Explain on every row.
    - The Overview gains a Heat card (organisation band, trend, press band). The Territory map's plaza panel and route panel show the band with Explain, and the map gains a heat view that shades plazas by band. Person shows the member's band, trend and Explain.
    - Playwright `m5a.spec.ts`: open Heat, read the organisation's band, open Explain on the organisation and on a site; continue several months and see a band or trend move; see heat on the Overview, the map and a Person; confirm no exact heat number is on the page.
14. **Guards and snapshots.**
    - Unit tests: data and consistency; decay at both ends and its shares; each source's formula; crew and plaza splits; the roll-up; press; each effect type's validation, clamping and refusal; seizure effects on control and loyalty; the three feeds (council term by band, pressure by band, informant drift); records removed with their subject; KPIs; Explain shares sum to 100% (before rounding) and carry no value.
    - Seeded tests: same seed and actions, same heat; the heat phase draws nothing (no stream touched); one site opening does not change a route's heat.
    - Hypothesis properties (360 months, random actions): every record and press in 0-10,000 and equal to the sum of its parts; organisation heat in 0-10,000; a quiet record only falls; decay's share never above `decay_max_bp`; plaza control and loyalty stay in 0-10,000; informant risk stays 1-20 and never falls.
    - Hidden values: the full API dump covers the new endpoints, and no response, Explain, KPI or log line carries an exact heat value (the dump test checks each record's and the organisation's true value in basis points and in points against every number served).
    - Content: the guard passes on every new file and string.
    - Turn time: `make check-timing` (year 30 under 500 ms) passes alone; the 360-month reading recorded beside PL-M6's.
    - The 30-year heat reading (Reece's decision 3): organisation heat by year, seeds 1-3, for a cautious and an aggressive reference strategy, recorded in Decisions made.
    - Golden seeds 1-3 and the state cache re-recorded once, because the heat sub-state joins the state and heat feeds confidence, control and informant risk. Before re-recording: on seeds 1-3 for 120 months with every feed set to zero and no seizure effect, every other sub-state and every ledger balance is identical to `main`'s. The reason goes in `CHANGELOG.md`.

## Acceptance criteria

- [ ] The heat balance section loads as data; the content-rules guard passes on every new file, comment, prompt and screen string (tests).
- [ ] Each person, site and open route carries heat 0-100 that decays monthly by `H <- H - d x H` with `d` lower at high heat; the organisation's heat is a weighted roll-up, never stored (tests, properties).
- [ ] Each source listed above adds heat from the value its milestone stored; a quiet record only falls (tests).
- [ ] Named seizures add route and crew heat and cost control and loyalty in held plazas on the path, through `EffectType` and `EffectRegistry`; an out-of-bounds effect is clamped and an invalid one refused (tests).
- [ ] Council confidence's heat term, plaza control pressure and members' hidden informant-risk drift read heat; Explain on confidence and control still sums to the value shown (tests).
- [ ] Heat is shown only as bands; Explain lists each source's share; no response, Explain, KPI or log line carries an exact heat value (full API dump test).
- [ ] The Heat screen (organisation, then people, sites and routes) and heat on the Overview, Territory map and Person work by keyboard (Vitest, Playwright).
- [ ] `docs/reports/PL-M5a-effects.md` is written.
- [ ] `make check-timing` passes alone: every year-30 month under 500 ms.
- [ ] `make check`, `make e2e` and CI's `check`, `e2e` and `determinism` green; golden snapshots and the state cache re-recorded with a CHANGELOG line.
- [ ] Merged through a pull request with `Milestone-Tag: pl-m5a-done`.

## Manual check (Reece)

Start a game and open Heat: the organisation is low, the start field and the start route carry a little. Continue a year: site and route heat rise with output and flow; open Explain on each and read the shares. Open a small methamphetamine lab and watch its band climb faster than the field's. Set a plaza's tax to heavy and watch the heat of the members working it rise. Launder above plausible and see the fronts' share appear in the organisation's Explain. Pay the leader a large sum and see the leader's heat rise. When a named shipment is seized, see the route's heat jump, the press rise and control and loyalty fall in held plazas on the path. Let the organisation run hot and see the council's heat line and the control Explain's heat line move. Then go quiet (close the lab, lower the loads) and watch heat fall slowly. Read the `heat` section of `balance.yaml` as the milestone's data review (PL-0008 §6). Close and reopen the save.

## Reece's decisions (2026-12-05)

All fifteen defaults accepted, with two clarifications:

1. **Question 4 (plaza sources and "plaza exposure").** The heat source is as the default reads it: holding, claiming and contesting a plaza, a heavy tax level and low local loyalty, falling on the members working the plaza. ADR PL-0013's exposure is **not** an alternative reading: it stays the measure of what a member could reveal, for PL-M5b's informants. PL-M5b inherits both: heat (this milestone) and exposure (PL-0013, unchanged).
2. **Question 9 (tracking).** Precursor and reagent tracking is a site-heat source. Spec §7.4 also says equipment imports are traceable and raise route heat: if PL-M3b records equipment purchases, they become a route-heat source; if not, a follow-up. *Finding:* PL-M3b records a site's setup and upgrades as a purchase (`D1200_sites`, the site's book value), not as an import: an equipment tier carries no source region, supplier or route, so no purchase can be tied to a route. It is skipped and listed as a follow-up.
3. **A 30-year reading.** Decisions made records organisation heat by year over 30 years on seeds 1-3 for a cautious and an aggressive strategy, to check that heat bites by the third year (spec §18).

## Questions for Reece (as asked; answered above)

1. **Scale and bands.** *Default:* values held in basis points 0-10,000 (PL-M3a's control scale), shown only as five bands: **low** (0-19), **raised** (20-39), **high** (40-59), **severe** (60-79), **extreme** (80-100), with a trend (rising, steady, falling). *Alternative:* three bands (cool, warm, hot).
2. **Explain without exact values, and feeds that keep Explain exact.** PL-0005 hides exact values, yet Explain must list contributions, and the council's and control's Explain must sum to the values shown. *Default:* (a) each record keeps its value split by source, every part decaying at the record's rate, so Explain shows each source's share of the present heat in 5% steps, never points; (b) the council term and the control pressure read the **band** (a fixed number of points per band), so their Explain stays exact and reveals only the band; (c) informant drift, which nothing shows, reads the exact value. *Alternative:* exact values everywhere (heat stops being hidden), or Explain as a ranked list with no shares.
3. **The organisation roll-up.** *Default:* organisation heat = `0.25 x` the leader's heat + `0.25 x` the mean of the `top_people` (5) hottest other members + `0.25 x` the mean of the hottest site and the site mean + `0.25 x` the same for routes, plus three organisation terms: fronts (`front_max_bp` 1,500 x the fronts' exposure weighted by what each laundered), dirty cash (`cash_bp_per_100k` 100 above a `cash_floor_cents` of $250,000, at most `cash_max_bp` 1,000) and press (`press_max_bp` 1,500 x press / 10,000); clamped to 0-10,000. Computed each month from the stored records, PL-M4's exposure, the ledger and press; never stored. *Alternative:* the plain maximum of the four levels, plus the terms.
4. **Where plaza sources land, and "plaza exposure".** Plazas are not a heat level. *Default:* "plaza exposure" is holding a plaza (`held_bp` by kind: district 20, corridor 20, port 40, crossing 60 a month), a claim (40) and a contested plaza (60); these, a heavy tax level (60) and low loyalty (4 per point below 40) fall on the active members working the plaza, split by role weight, with its holder carrying `holder_extra_bp` (30) more. A plaza's displayed heat is derived: `0.4 x` its hottest site `+ 0.3 x` the mean of its members `+ 0.3 x` the hottest open route through it. *Alternative:* plaza exposure means PL-0013's plaza exposure (how many plazas a member can name), read by PL-M5b's informants rather than as heat.
5. **Conspicuous spending.** *Default:* three sources. A member paid above their market rate gains `pay_lead_bp` (10) per 10 points above it (spec §5.4). The leader gains `leader_spend_bp` (40) per $10,000 by which the leader's account rose this month above `leader_spend_free_cents` ($5,000). Dirty cash bridged to buy a front (PL-M4 follow-up 15e) adds `mixed_purchase_bp` (60) per $10,000 to the leader. *Alternative:* the leader's account only.
6. **Effects this milestone.** *Default:* three types, `add_heat`, `plaza_control`, `plaza_loyalty`, with two callers: the heat phase (every source as `add_heat`) and named seizures (route heat, and control `-200` and loyalty `-300` bp times the share lost in each held plaza on the path, spec §9.3). Front audits raise press only. *Alternative:* `add_heat` only, leaving control and loyalty effects to PL-M7's conflict outcomes.
7. **The leader and the Enforcer.** *Default:* the leader's personal heat comes from the root crew's work (the leader works the home plaza), personal attention (`sitdown_bp` 150 per lobbying sit-down), conspicuous spending and mixed-cash purchases. The Enforcer's "more heat" (spec §2.1) is a gain: every addition to the Enforcer's own heat is `enforcer_gain_bp` 12,500 (x1.25). Every record starts at 0. *Alternative:* the Enforcer starts the leader at 15 and gains normally.
8. **Press attention.** *Default:* a stored index (0-100, shown as a band), decaying `press_decay_bp` (1,000) a month, raised by named seizures (`press_seized_bp` 100 per $10,000 lost), front audits (300), plazas newly contested (150) and crew splits (300); it feeds the organisation roll-up (question 3) and is kept for PL-M5b's political pressure. *Alternative:* press derived each month from the year's seizures with no store.
9. **Supply tracking.** PL-M3b stored precursors' and reagent categories' `tracking`; Reece's list does not name it. *Default:* include it as the site's supply term (`site_supply_bp` 10 per tracking point at full delivery), spec §7.4. *Alternative:* leave tracking for PL-M5b (interdiction) or PL-M12.
10. **Seizure odds.** PL-M3c's flat rates (5% seized, 6% partly seized) still decide named shipments; its Explain line says "until PL-M5". *Default:* unchanged in PL-M5a; the line reads "until PL-M5b", which makes seizure odds the agency's (interdiction from route risk, heat and the agency's priorities). *Alternative:* PL-M5a draws seizure from the stored risk scaled by route heat.
11. **Streams.** *Default:* heat draws nothing: every term is deterministic, so Explain is exact and no seed moves for it; row 24 `heat` stays reserved (PL-M5b or PL-M8 may use it for heat events). *Alternative:* a monthly noise term per record on row 24, key `(level, id)`, shown in Explain as "local conditions".
12. **Strain and morale factors.** PL-M1a and PL-M1b left a strain factor and a morale factor at 1.0 "until heat scales it". Your list of feeds names three others. *Default:* both stay 1.0 in this milestone; wiring them is a follow-up for PL-M5b (arrests and pressure) or PL-M10. *Alternative:* a member's band scales strain (+10% per band above raised) and morale (-2 points per band above raised) now.
13. **Concealment and corruption.** *Default:* one registered `HeatRelief` hook with two providers (concealment, corruption) returning 0, applied as negative `add_heat` effects so PL-M11 and PL-M16 plug in without touching the phase. *Alternative:* no hook until those milestones.
14. **Decay and feeds' placeholders.** *Default (A, recorded in Decisions made):* decay 8% a month at heat 0 falling to 2% at 100 (a raised record halves in about 9 months, an extreme one in about 30); council term 0, 0, -3, -6, -10 points by band (low to extreme); pressure +0, +0, +300, +600, +1,000 bp by plaza band; informant line 6,000 with drift 0.2 a month at heat 100; `crew_share_bp` 3,000; `max_effect_bp` 2,500.
15. **Source placeholders.** *Default (A):* site standing 30 per footprint point; site volume 400 at full capacity and threes; route standing 20 per method heat point; route volume 300 at full capacity and heat 3, `risk_weight` 1.0; named seizure 1,500, partly seized 1,500 x share, delayed 100; flow losses 20 per 1% lost. Calibrated so a crewed small lab at full output reaches **high** within about two years and the start field with the start route stays **low** to **raised** (checked on seeds 1-3 and recorded; tuning stays PL-M10's).

## Notes for the session

- sim-core is used as released: `Effect`, `EffectType`, `EffectRegistry`, `clamp_param`, `hidden_field()`, `@view`, `KpiProvider`, the phase registry. A defect goes to Reece.
- PL-M3a's control target, PL-M1b's informant drift, PL-M6's `CouncilHeat` and PL-M3c's seizure Explain line gain this milestone's terms: integration edits in merged lanes' files (CLAUDE.md §11, TST rule 8 by analogy). Their own keys are not retuned; the heat terms' numbers live in the `heat` section.
- PL-M5b owns the agency, cases, informants and asset seizure. This milestone builds nothing of them and leaves rows 25-27 unused. Shared files (`turn.py`, `streams.py`, `balance.yaml`, the action dispatcher, the API router list, the navigation) take appended lines only.
- Placeholder numbers are recorded with their values in Decisions made; tuning is PL-M10's.

## Decisions made

1. **Reece's clarifications.** Plaza sources are as decision 1 reads them: holding, claiming and contesting a plaza, a heavy tax level and low local loyalty, falling on the members working the plaza, split by role weight, with the holder carrying `holder_extra_bp` more. PL-0013's exposure is untouched. Equipment imports are not recorded by PL-M3b, so they are not a route source (follow-up a).
2. **Informant drift's scale.** Sub-task 6 writes `informant_drift x (H - line) / 10,000`; question 14 and the `balance.yaml` comment say `informant_drift` is the drift "at heat 100". The two disagree, since the sub-task's formula gives 0.08 at heat 100. The engine follows question 14: `informant_drift x (H - line) / (10,000 - line)`, which is 0.2 a month at heat 100 and 0 at the line.
3. **The organisation figure is stored for its trend.** Question 3 says the roll-up is computed and never stored. The engine still computes it each month from the records, PL-M4's exposure, the ledger and the press, but it also keeps this month's, last month's and the year's mean figures (`org_bp`, `org_prev_bp`, `org_mean_bp`, hidden). Without them the organisation's trend could not be shown and the council's term could not be read without the ledger. Views read only the band and the trend.
4. **The fronts term** weights each front's exposure by what it laundered last month. When no front laundered, it falls back to the plain mean of the fronts' exposure, so an idle front still carries heat.
5. **Flow losses** read the share of lots lost on cargo routes and the share of cash lost on cash routes. A route carrying both takes the larger of the two, as route volume does.
6. **Strain and morale** stay at 1.0 (question 12's default); wiring them is follow-up c.
7. **Placeholders changed after readings (A; tuning remains PL-M10's).** Each value below is a placeholder Reece accepted (questions 3, 14 and 15). They were changed only to meet this milestone's own checks, under TST's decision rule 1 by analogy.

    | Key | Brief's default | Merged | Why |
    | --- | --- | --- | --- |
    | `heat.site.volume_bp` | 400 | 260 | Worked out from the decay curve, a crewed small lab at full output (methamphetamine, ephedrine era: standing 60 plus volume a month) reached high at month 13 at 400, too fast for question 15's "about two years". At 260 it reaches high at month 23 on standing and volume alone, and at about month 20 with its supply term. The start field stays low (about 16-20 at month 36 on seeds 1-3). |
    | `heat.organisation.leader_bp` / `people_bp` | 2,500 / 2,500 | 1,500 / 1,500 | People's heat is only a share of sites' and routes' heat (`crew_share_bp` 30%, split among the crew), so in the readings no member passed 5 points in the first eight years. At 25% each, half the roll-up's weight carried almost nothing (decision 8). |
    | `heat.organisation.sites_bp` / `routes_bp` | 2,500 / 2,500 | 3,500 / 3,500 | Takes the weight moved from people. |
    | `heat.feeds.council_points` | 0, 0, -3, -6, -10 | 0, -2, -4, -7, -10 | Heat bites from raised (decision 8). |
    | `heat.feeds.pressure_bp` | 0, 0, 300, 600, 1,000 | 0, 200, 400, 700, 1,000 | The same. |

8. **The 30-year reading (Reece's decision 3; spec §18: heat bites by the third year).** The pure sim was played for 360 months on seeds 1-3. Each cell is December's organisation heat / hottest plaza / hottest member, in points 0-100 (bands: low under 20, raised 20-39, high 40-59). *Cautious*: no action, so the start field and the start route only. *Aggressive*: PL-M3c's logistics reference player (`tests/logistics_reference.py`: recruits to 90, crews claiming plazas, a greenhouse and a small lab, four routes), setting heavy tax in every held plaza each January.

    Before the change (the brief's weights and feeds), years 1-8:

    | Strategy, seed | Y1 | Y2 | Y3 | Y4 | Y5 | Y6 | Y7 | Y8 |
    | --- | --- | --- | --- | --- | --- | --- | --- | --- |
    | cautious 1 | 06/03/00 | 08/04/00 | 10/05/01 | 10/05/01 | 10/05/01 | 11/05/01 | 11/05/01 | 12/06/01 |
    | cautious 2 | 06/03/00 | 09/05/01 | 11/05/01 | 12/06/01 | 13/06/01 | 12/06/01 | 12/06/01 | 12/06/01 |
    | cautious 3 | 05/03/00 | 08/04/00 | 09/04/01 | 10/05/01 | 11/05/01 | 10/05/01 | 10/05/01 | 09/04/01 |
    | aggressive 1 | 08/07/02 | 14/15/02 | 19/25/03 | 19/25/04 | 18/24/04 | 21/30/04 | 21/30/04 | 18/26/05 |
    | aggressive 2 | 07/05/01 | 10/11/02 | 20/27/03 | 21/30/03 | 22/31/03 | 21/31/04 | 21/31/04 | 21/31/04 |
    | aggressive 3 | 08/07/02 | 11/13/02 | 15/18/03 | 17/21/03 | 19/25/04 | 23/31/04 | 22/30/05 | 19/27/05 |

    Over 30 years the aggressive organisation peaked at raised (21-25) and fell back to low after year 10. Because the feeds began at high, it never bit: no council term, and no pressure while the hottest plaza stayed raised. The reading missed.

    After the change, organisation heat by year over 30 years (points; the band follows from the cuts above):

    | Strategy, seed | Y1-Y5 | Y6-Y10 | Y11-Y15 | Y16-Y20 | Y21-Y25 | Y26-Y30 |
    | --- | --- | --- | --- | --- | --- | --- |
    | cautious 1 | 9 12 13 14 14 | 15 16 17 16 14 | 13 12 12 12 12 | 11 11 12 12 12 | 12 10 8 8 7 | 7 7 7 7 8 |
    | cautious 2 | 9 13 15 17 18 | 16 17 17 17 18 | 18 17 16 15 15 | 12 13 12 11 11 | 11 11 11 8 7 | 6 6 6 6 6 |
    | cautious 3 | 8 12 13 14 16 | 14 14 13 13 12 | 10 9 7 7 6 | 6 6 6 6 6 | 6 7 6 7 6 | 6 6 6 6 7 |
    | aggressive 1 | 12 18 **26 25 24** | **28 28 25 20** 16 | 13 11 17 **21 22** | **21 22** 18 18 18 | 19 16 18 15 16 | 17 15 17 18 **23** |
    | aggressive 2 | 9 14 **27 29 30** | **28 29 28 28 28** | **29 29 31 32 32** | **32 31 32 30 33** | **31 30 31 27 27** | **23 23 20** 19 19 |
    | aggressive 3 | 11 15 **20 23 26** | **31 29 26 21** 17 | 13 11 10 10 9 | 9 10 10 11 11 | 10 11 11 11 15 | 13 12 15 16 16 |

    Cautious play stays low for all 30 years (at most 18), so its council term and pressure stay 0. Aggressive play reaches raised by December of year 3 on every seed (26, 27, 20) and stays raised for years 3-8. The council's heat term (-2) and plaza pressure (+200 bp on raised plazas; the hottest plaza is 25-31 in years 3-8) both act from year 3. Heat bites by the third year. In the aggressive run the hottest member reaches 20-30 points after year 10, still under the informant line (60), so informant drift never acts in either strategy (follow-up e). The aggressive organisation cools after year 8 on seeds 1 and 3 as its crews lose plazas. Every number is a placeholder (A).
9. **Equivalence with `main`.** Seeds 1-3 were played for 120 months on `main` (`d11fd8f`) and on this branch, with every feed set to zero (`council_points` and `pressure_bp` all 0, `informant_drift` 0) and no seizure effect (`seizure_control_bp` and `seizure_loyalty_bp` 0). Every other sub-state (Books without `dirty_paid_cents`, CellLevels, Council, LeadershipState, Logistics, Members, OrgState, Organisation, Recruitment, SaveInfo, Supply, Territory) and the ledger balances had identical digests on all three seeds. Heat changes the game only through its feeds and seizure effects. Golden seeds 1-3 and the state cache were then re-recorded once (`CHANGELOG.md`).
10. **Turn time.** Both measured on the same machine. `make check-timing`, run alone (PL-M3a.1's load, year 30, fastest of three a month): this branch had a mean of 106 ms and a highest month of 117 ms; `main` (`d11fd8f`) had 101 ms and 115 ms. Every month is under the 500 ms gate. The 360-month campaign through the save (`make nightly-timing`, seed 1, no player, beside PL-M6's decision 10):

    | Year | Mean turn (`main`) | Mean turn (PL-M5a, two runs) |
    | --- | --- | --- |
    | 5 | 59 ms | 76 / 65 ms |
    | 10 | 92 ms | 100 / 107 ms |
    | 20 | 94 ms | 107 / 99 ms |
    | 30 | 109 ms | 143 / 159 ms |

    Over the run, this branch's mean was 101 ms against 91 ms on `main`; p95 184-205 ms against 152 ms; the highest month 283-344 ms against 305 ms. Both runs are under the nightly's 250 ms mean. The heat phase adds about 10 ms a month on average, mostly the roll-up and the row sync of the heat parts. This machine runs slower than PL-M6's did (its `main` mean was 29 ms), so only same-run comparisons count.
11. **e2e flakiness (inherited).** `make e2e` was run three times on this branch. The first failed `m3c` ("Mar 2006" expected, "Feb 2006" shown after its second Continue). The second failed `m6` (a `not.toHaveText` wait). The third passed 12 of 12. Every failure was a 5-second wait after a Continue while four workers ran. Each spec passes alone: `m3c` passed three times out of three. `main` (`d11fd8f`) on the same machine failed `m3c` the same way in one of three runs. So the failure is inherited and not this milestone's. It is recorded for the next e2e fix (follow-up g), together with PL-M6's decision 12.

    The pull request's first CI `e2e` run failed `m6` in a different way: the agenda never opened, and the loop ran out at Sep 2007. `m6` starts its game on a random seed (`secrets.randbelow`). I played its steps in the pure sim on seeds 1-100: crew of five, the Durango claim, the cell leader promoted and appointed once the plaza was held. Six seeds never open the agenda. In four (22, 42, 45, 71) the promoted member has left before the plaza is held. In two (23, 59) the appointed holder leaves the organisation in the following months, so the council has no seat in November. All six behave the same with heat's feeds set to zero, and with the feeds at zero the game matches `main` (decision 9). Seed 23 also traces identically on `main` (`d11fd8f`): holder dropped at turn 7. The failure is inherited, at roughly 6% of games, not caused by heat. The job was re-run once; the fix is follow-up g (`m6` on a fixed seed, or appointing whichever lieutenant is still active).
12. **Follow-ups.**
    - (a) Equipment imports as a route-heat source, once PL-M3b's equipment tiers gain a source region or supplier (Reece's decision 2).
    - (b) PL-M5b: seizure odds from route risk, heat and the agency's priorities (the Explain line reads "until PL-M5b"); the agency reads `organisation_heat`, press and size.
    - (c) PL-M5b or PL-M10: a member's band scaling strain and morale (question 12).
    - (d) sim-core 1.0: the points in `docs/reports/PL-M5a-effects.md` (a source field on `Effect`, a param-kind helper, whether `apply` may return entries and log items, a sign that a clamp happened).
    - (e) PL-M10: personal heat stays under 30 points for 30 years even for the aggressive reference player, so the informant line (60) is never reached. Tune `crew_share_bp`, the plaza terms or the line together with PL-M5b's informants.
    - (f) PL-M10: tune every placeholder in decision 7 against the balance targets on seeds 1-40.
    - (g) e2e: `m3c` and `m6` should wait on the turn's own result (the date and the refetch) with a timeout that allows four parallel workers, not on the default 5 seconds after Continue (decision 11).

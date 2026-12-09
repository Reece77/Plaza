# PL-M7: Rival organisations and conflict (brief)

Dec 5, 2026 · drafted by the PL-M7 session from Reece's instructions of 2026-12-05; **approved by Reece on 2026-12-08: all nineteen defaults accepted**

**Goal:** the player is no longer alone on the corridor. Five **rival organisations** are generated at New game, each with a named leader and council, members, products, sites, routes, territory and both books, and run every month at lower fidelity than the player: pools and flows, not named records. Some of the 23 unaligned plazas start in their hands. A **utility AI** with personalities decides each December whether a rival expands, contests a plaza, allies, makes a truce, poaches the player's members, informs on another organisation, goes quiet or launders; the decisions appear in **World news** and **History**. Rivals' supply shares the market with the player's, and their routes pay tolls to whoever holds the plazas they cross. **Conflict** follows ADR PL-0010: a **war** between two organisations over contested plazas, fought at an intensity each side chooses (pressure, open conflict, all-out), resolved monthly from strength, intelligence and money, with losses, heat and press for both sides, until a truce, exhaustion, a collapse or the agency's pressure ends it. A held plaza can now be lost. Alliances carry a memory of betrayal, and breaking one is a council matter. PL-M6's splinters become rival organisations, and the agency targets rivals too. The **Rivals** screen, war reports in the inbox and wars on the Territory map make it legible, with Explain on strength and on the monthly shift.

**ADRs:** PL-0010 (in full: wars, intensity, strength, intelligence, money, the monthly shift on stream `war`, losses and heat, the four ends, alliances and betrayal, outcomes only), PL-0004 §2-3 (tolls, conflict risk on routes, contests that resolve), PL-0005 §2 and §4 (violence outcomes and press raise heat; heat drives rivals' targeting), PL-0006 §2 (the agency's December targets), PL-0007 §3-4 (wars, truces and splits before the council), PL-0008 (content rules, in full), PL-0009 (rows 29 `rival_org`, 30 `war`, 34 `org_gen`; core row 19 `poach`), PL-0011 (question 2: five rivals plus splinters; question 6: difficulty sets rival aggression); `sim-core` SC-0002, SC-0004, SC-0006 (`EffectType`, `EffectRegistry`, `AreaRule`, `run_areas`), SC-0007 (governing bodies), SC-0008 (hidden values), SC-0011, SC-0019 (the 1.0 freeze waits for this milestone) · **Spec:** §3 (stage 3: rival wars; stage 4: alliances), §5.5 (defection to a rival with contacts), §5.6 (rivals work the same pools), §6.2 (rivals' supply competes), §8.3 (passing through another organisation's plaza), §9.4 (contests resolve by the conflict rules), §11.1 (splits into rival crews), §12.1-12.3, §14 (press), §17 (Rivals, World news, History; Explain on every number), §18 (the warlord strategy) · **Reuse map:** §1.3 `rivals/` (PT, CHANGED: utility AI, personalities, poaching and history port; boutique spin-offs become splinter groups), `world/` (TST, PATTERN: world news and organisation pages), `mergers/` (PATTERN, v2: alliances), `press/` · **Roadmap:** PL-M7, lane B ("generated organisations, utility AI, poaching, turf contests, abstract conflict resolution in reports"; depends on PL-M3a and PL-M5) · **Research:** the 2007-2010 violence series of `policy_shocks.yaml` (already verified, PL-M0b) as an aggression term; every number is A · **Core:** `sim-core` v0.5.0 (`fb98e32`), unchanged · **Depends on:** PL-M3a, PL-M3b, PL-M3c, PL-M5a, PL-M5b, PL-M6 (all merged); PL-M5c's council fix if it lands first (see Notes) · **Lane:** B

## Hooks earlier milestones left for PL-M7

| Hook | Where | Milestone | In PL-M7 |
| --- | --- | --- | --- |
| Stream rows 29 `rival_org` `(*rival_key,)`, 30 `war` `(war_id,)`, 34 `org_gen` `(org_index,)`; core row 19 `poach` `(person_id,)` | `streams.py`, PL-0009 | PL-M0 | drawn for the first time (questions 2, 9, 13) |
| The `rivals` phase, slot `progress`, a no-op | `turn.py` | PL-M0 | the rivals' month (sub-task 4) |
| `UNALIGNED = 0`, "every plaza not the player's is unaligned until PL-M7" | `territory_state.py`, `territory.py` | PL-M3a | rival holders (sub-task 3) |
| "A contest only holds: a held plaza keeps its holder, even at control 0"; tests `test_territory.py:260` and property `test_territory.py:96` ("never lost before PL-M7") | `territory.py`, tests | PL-M3a | a war can take a plaza; the two invariants become "lost only through a war's shift or a release" (sub-task 18) |
| Control target's pressure: "PL-M7's rivals add their terms later" | `territory.py` | PL-M3a | adjacent rivals' pressure (sub-task 3) |
| Presence by role weight; "security skill enters with conflict strength (PL-M7)" | spec §9.3 (amended), PL-M3a question 3 | PL-M3a | strength (sub-task 17) |
| "PL-M7 makes unaligned plazas resist and lets contests change hands" | PL-M3a question 1 | PL-M3a | rival pressure on claims; two claimants contest (sub-tasks 3, 16) |
| "Rivals' supply is not modelled until PL-M7, so the player's share is of the whole demand" | PL-M3b question 6, `supply.py` | PL-M3b | shared demand and saturation (sub-task 6) |
| Tolls only for unaligned plazas; "rival-held plazas, conflict risk on a route, and theft attributed to anyone (PL-M7)" | PL-M3c out of scope, `logistics.py` | PL-M3c | rival tolls, tolls received, war risk on routes (sub-tasks 7, 19) |
| `lose_member(..., "conflict")`, no caller | `recruitment.py` | PL-M1b | war losses (sub-task 19) |
| `market_pull` 1.0, `lateral_market_pull`: "rivals bid for members from PL-M7"; "rivals and the agency working the same pools"; "defection to a rival with contacts" | `recruitment.py`, `balance.yaml`, PL-M1b | PL-M1a, PL-M1b | rivals' recruiting and poaching (sub-task 8) |
| Hidden trait `poachability` | `Person.hidden` | PL-M1a | a poaching approach's answer (sub-task 8) |
| "Rivals stealing, poaching fronts, or financiers' enforcement as conflict (PL-M7)" | PL-M4 out of scope | PL-M4 | not built (out of scope, follow-up) |
| `plaza_control`, `plaza_loyalty`, `add_heat`; "rivals' heat, rivals targeting by heat and violence outcomes from conflict (PL-M7)" | `effects.py`, PL-M5a | PL-M5a | conflict effects and a `conflict` heat and press source (sub-tasks 18-19) |
| The target table's candidate kinds, "rivals join there"; "rivals' aggression is PL-M7's" (difficulty) | `agency.py` `KIND_ORDER`, PL-M5b questions 4 and 12 | PL-M5b | rival candidates and cases; difficulty (sub-tasks 5, 11) |
| Splinters held as unaligned records; `assign_unit` refused "held by a splinter"; follow-up (b) "splinters become a rival organisation, and the map gains a `splinter` holder" | `council_state.py`, `council_actions.py` | PL-M6 | splinters become rivals (sub-task 10) |
| Motion kinds as a registered table ("wars and truces join later") | `council.py` | PL-M6 | `break_alliance` only (sub-task 21; question 16) |
| Council losses term counts members lost to conflict | `council.py` | PL-M6 | conflict losses and defections count (sub-tasks 8, 19) |
| Difficulty labels "calmer rivals" / "hungrier rivals" | `scenarios.yaml` | PL-M0 | aggression multipliers (question 6) |
| `mx_violence_2007_2010`: "a violence index for rival aggression and fragmentation" | `policy_shocks.yaml` | PL-M0b | an aggression term 2007-2010 (question 6) |
| `EffectType` third consumer; `AreaRule` untested by Plaza; notes for 1.0 | `docs/reports/PL-M3a-core-interfaces.md`, `PL-M5a-effects.md`, SC-0019 | PL-M3a, PL-M5a | the 1.0 report (sub-task 25) |
| Command palette and recents: "rivals join with their milestones" | `CommandPalette.tsx`, `recent.ts` | PL-M0 | rivals are searchable and recent (sub-task 13) |

## Out of scope

The player poaching a rival's members, and the player informing on a rival (spec §20's "informants in rivals"): follow-ups (questions 9 and 10). Rivals stealing cash, poaching fronts, and financiers' enforcement as conflict (PL-M4's list): follow-ups. Absorbing a rival, mergers and fronts as subsidiaries (`mergers/`, v2). War and truce motions at the December council, deeper alliance terms and splinters after a leader's fall (PL-M15): here the leader decides wars and truces, and only breaking an alliance goes to the council (question 16). Reputation as fear and respect by plaza (spec §14). Sit-down negotiation with a hidden zone (spec §11.4, TST `negotiation/`): a truce is offered and answered, with no rounds. Other corridors and their organisations (PL-M14). Leader death from conflict (PL-0011 question 9; PL-M18): no war outcome reaches the leader in person. War reports and world news as LLM text (PL-M8: every line here is a template). Balance beyond this brief's targets (PL-M10). No stubs for any of these.

## Content rules for this milestone (PL-0008)

Every new data file, comment, prompt, test name and screen string is under the guard. In addition:

- **Every organisation and person is generated.** Rival names come from fictional word lists in `rivals.yaml`; their leaders and lieutenants from `names.yaml`. No real organisation, alias or person appears. The guard gains a list of real organisations' names and their common short forms as out-of-bounds terms (new terms, listed for Reece's review at the merge).
- **Outcomes, never scenes.** A war is a record with an intensity, a strength band and a monthly result. Reports say what changed: "control in Culiacán moved toward the Valle network", "three members were lost", "Hermosillo changed hands", "heat rose for both sides". No act of violence is named or described, no weapon, no method, no casualty detail. Intensity names are the ADR's: pressure, open conflict, all-out.
- **Strength is a number and a band.** Its terms are members, skill, morale, spending, allies and intelligence; nothing says how strength is used.
- **Informing and poaching** are outcomes ("a rival informed on the organisation", "Ana Ruiz defected to the Valle network"), never how.
- Every number is tagged A. The milestone's data review is Reece's manual check below.

## Proposed split (question 1)

The work below is 25 sub-tasks, past the guide of about 15. **Proposed:** two milestones, each merged on its own with its own tag.

- **PL-M7a, rival organisations** (sub-tasks 1-14): the rivals, their month, their AI's non-war actions, markets, tolls, poaching, splinters, the agency's rival candidates, the Rivals, World news and History screens. Rivals expand into unaligned plazas but start no wars. Tag `pl-m7a-done`.
- **PL-M7b, conflict** (sub-tasks 15-25): wars, intensity, strength, the monthly shift, losses and heat, the four ends, alliances, agency pressure, war reports and the map, both calibration targets, the 1.0 report. Tag `pl-m7-done`, as your instructions name it.

Each runs on sim-core v0.5.0, passes the year-30 timing gate with five rivals and re-records golden snapshots and the state cache once.

## Sub-tasks (commit after each)

### PL-M7a: rival organisations

1. **Rival data.**
   - `rivals.yaml`: fictional name parts (two word lists and a form, so "the Valle network" or "Grupo Altamira"; no real name, checked by the guard); five **personalities** (question 6), each with action weights, a toll factor, an intensity preference and a truce threshold; three **size templates** (large, medium, small: plazas, members by role, sites by product, routes, starting dirty and clean cash; question 2).
   - `balance.yaml` gains a `rivals` section, every value a placeholder until PL-M10 (A), validated at load and cross-checked: generation, the monthly flows, the AI's needs, noise, second-action line and cooldowns, difficulty and era multipliers, poaching, informing, pools' growth and attrition, rival heat.
   - `accounts.yaml` gains, appended: dirty `D4200_tolls_received` (income; question 8). Rivals post to the existing chart under their own entity ids (question 4).
   - `tools/content_rules/terms.yaml` gains the real-organisation list.
2. **The rivals sub-state and generation** (question 2). Register a `rivals` sub-state, records sorted by id. Each **rival organisation**: id (from 100; the player is 1), `rival_key` (kind, ordinal) for its streams, name, kind (`generated` or `splinter`), personality, status (`active`, `collapsed`), founded turn; its **figures**: a named leader and two to four lieutenants (generated, not `Person` records: name, role, a revealed leadership band, hidden confidence), held as a sim-core `Body`; its **pools**: members by role with a mean security skill and morale (hidden, shown as bands); **sites** as capacity by product and an equipment tier; **routes**: catalogue route ids it runs; its **holdings** (sub-task 3); heat (hidden; one organisation figure, PL-M5a's decay); **relations** with every other organisation (−100 to 100, with betrayal memory, used from PL-M7b); intel on each other organisation (hidden); cooldowns and a yearly **history** record. New game generates five on `org_gen`, key `(org_index,)`, after every other New-game draw, so no earlier draw moves. Saves made before this milestone gain their rivals at their next month (the migration; the same keyed draws).
3. **Holders.** One function, `holder_of(state, plaza_id)`, answers player, rival id or unaligned. Rivals' holdings live in the rivals sub-state (control, loyalty, tax level), not in PL-M3a's `Territory`, whose records stay the player's.
   - A rival's holdings are run as **areas** through sim-core's `run_areas` with an `AreaRule`, `RivalHolding` (the lieutenant who holds it is the owner; their quality is the rival's strength there; `ctx.data` carries the balance): control and loyalty drift toward a target, noise on `rival_org`. This is Plaza's first `AreaRule` and goes in the 1.0 report.
   - **Pressure on the player's plazas:** a held or claimed plaza adjacent to a rival holding gains `rival_pressure_bp` by that rival's strength band, in its control target and its Explain ("Pressure from the Valle network (strong)"). Unaligned plazas resist claims this way when a rival is next door.
   - A rival may claim an adjacent unaligned plaza (its `expand` action) as the player does; a plaza claimed by two organisations is contested between them (a war from PL-M7b; in PL-M7a the later claim is refused or not chosen).
4. **The rivals phase** (PL-0002 slot `progress`). Each active rival, in id order, one generator from `rival_org` keyed `(*rival_key,)`, draws in a fixed order: output noise, holdings (through `run_areas`), the AI (December), poaching. Its month at lower fidelity:
   - output by product = site capacity × the members factor × a noise term, shipped on its routes (tolls paid to each holder on the path, sub-task 7) and sold (sub-task 6);
   - payroll from pools by role at the region's rate; plaza tax from its holdings; laundering up to its capacity (the clean book through a declared bridge, `launder.rival`);
   - pools grow and shrink by morale and cash (recruiting raises the player's `market_pull` in that region, sub-task 8); morale follows pay against cash and the year's losses;
   - heat rises with output, holdings and (from PL-M7b) war, and decays as PL-M5a's records do;
   - its council: each figure's confidence steps toward a target from earnings and losses (PT-0007's rule); a low council raises the chance of a split (a new splinter rival, sub-task 10) in December.
   Each rival's month posts one balanced summary entry per book under its entity id (sales, tax, tolls, supply, payroll, laundering). Turn time is the constraint: no per-member records, no per-lot records.
5. **The utility AI** (PT's `rivals/decisions.py` pattern, CHANGED; question 5). In December each rival scores its actions: `U(a) = need(a) × weight(personality, a) × difficulty × era + noise`, one normal per action in a fixed order, cooldowns respected; the best runs, and the second too above `second_action_min`. Actions that commit the organisation (expand, ally, truce, contest from PL-M7b) are put to the rival's own council with sim-core's `tally` and `ballot_noise` (row 32, motion ids in a range of their own, so the player's motions' draws do not move); a failed motion drops the action. PL-M7a's actions:
   - `expand`: claim the best adjacent unaligned plaza by trade and weakness of pressure;
   - `poach`: sub-task 8;
   - `inform`: on the hottest other organisation (the player or a rival): the agency's intel on that target rises (sub-task 11);
   - `go_quiet`: output and holdings' spending fall for a year; heat decays faster;
   - `launder`: raise its laundering share for a year;
   - (`contest`, `ally`, `truce` join in PL-M7b).
   Each decision is a `RivalMove` (actor, action, target, turn, template line) logged to **World news**; each December writes the rival's **History** row (plazas held, size band, products, wars, alliances). Needs read the state the player can also see (holdings, adjacency, bands) and the rival's own hidden values; never the player's hidden values.
6. **Markets** (PL-M3b, integration edit in `supply.py`; question 7). Each month, after production and logistics, demand for each product in the market is shared between the lots offered: the player's and each rival's, pro rata when the offers exceed demand. The price's saturation term reads the **total** sold against demand. The Markets screen and the price Explain gain "rivals' supply" as a share in 5% steps; each rival's lots stay hidden.
7. **Tolls both ways** (PL-M3c, integration edit in `logistics.py`; question 8). A player's route through a rival-held plaza pays `toll_bp × the rival's toll factor` to that rival (a dirty-book cost for the player, income for the rival); a rival's route through a plaza the player holds pays the player (`D4200_tolls_received`, with the route and plaza as dimensions). Unaligned plazas keep PL-M3c's toll. The route cost Explain names each tolling holder.
8. **Poaching and pools** (question 9).
   - A rival's `poach` action approaches up to `poach_per_year` of the player's members (scored on revealed bands and visible pay against the market rate: never on hidden values). Each approach is answered on core row 19 `poach`, key `(person_id,)`: accepted with a chance from morale, loyalty, pay below the rate, and the hidden `poachability`. An accepted approach ends the employment with `end_reason="defected"`; the member joins the rival's pools and raises the rival's intel on the player by `contacts_intel_bp × their exposure` (PL-0013). The inbox reports the outcome; PL-M6's losses term counts it in their holder's plaza.
   - Rivals recruiting in a region raise PL-M1b's `market_pull` there (`lateral_market_pull` scaled by their recruiting), so desertion and offers feel the competition.
9. **Inform, go quiet and launder**, as in sub-task 5, with their effects on the agency (sub-task 11), on rival heat and on the rival's books.
10. **Splinters become rivals** (PL-M6 follow-up b). A crew that splits away becomes a rival organisation of kind `splinter` (`org_gen`, key `(org_index,)` with the next ordinal): its leader is the challenger's name, its pools the members who left, its holding the plaza, its personality `aggrieved` (contest and poach weighted toward the player). Existing saves' splinter records become rivals in the migration. PL-M6's refusal "held by a splinter" becomes the rival-held rule (sub-task 16). A rival whose council falls low may split in December the same way (the violence era raises it; question 6).
11. **The agency targets rivals** (PL-M5b, integration edit in `agency.py`; question 11). `KIND_ORDER` gains `rival`, appended. Each active rival is a candidate: its heat, press from its wars, its size, product priority and political value, plus intel from informing. A case on a rival runs PL-M5b's stages at lower fidelity: its action arrests members from its pools, raids a site's capacity and seizes a share of its dirty cash; conviction seizes more. Cases on rivals are always visible as World news at action and later (no discovery for the player). A rival's `inform` adds `inform_intel_bp` to the agency's intel on its target.
12. **Persistence.** Alembic `0012_rivals` on `0011_agency`: rivals, figures, pools, sites, routes, holdings, relations, intel, cooldowns, moves, history, and the rival case fields. Rows through PL-M3a.1's row sync, with the round-trip test. Update `docs/data-dictionary.md`.
13. **API, CLI and screens** (spec §17), dark shell, TanStack tables, keyboard reachable:
    - `GET /api/saves/{slug}/rivals` (each rival: name, kind, personality, leader, size band, strength band as a range, plazas held, products, last moves); `GET .../rivals/{id}` (the organisation page: figures, territory, products, routes through the player's plazas, relations with the player, history by year); `GET .../news` (World news, filterable by organisation and kind); `GET .../history` (every organisation's yearly rows). `MapPlazaOut` gains the holder's name and kind; the Markets payload gains rivals' share.
    - **Rivals** (appended to the navigation), **World news**, **History**; the Territory map colours plazas by holder with a legend; the command palette and recents include rivals.
    - `plaza inspect` prints each rival's bands and holdings. Regenerate OpenAPI and the client.
    - Playwright `m7a.spec.ts` (fixed seed): open Rivals and an organisation page, see its plazas on the map, continue to January and read a December move in World news and a History row.
14. **Guards, readings and snapshots.**
    - Unit tests: data and consistency; generation (sizes, holdings never on or beside the start plaza, names from the lists); `holder_of`; `RivalHolding` through `run_areas`; the rivals' month and its entries; each action; shared demand and saturation; tolls both ways; poaching and defection; splinters as rivals; rival candidates and cases; Explain sums to the values shown.
    - Seeded tests: same seed and actions, same rivals; one rival's draws do not move when another is added or collapses (keyed); the player's draws are unchanged by rival motion ids.
    - Hypothesis properties (360 months, random actions): every plaza has exactly one holder; every rival entry balances within its book and only `launder.*` bridges cross; pools never negative; relations in −100..100; control and loyalty in 0-10,000.
    - Hidden values: the full API dump covers the new endpoints; no response carries a rival's true strength, cash, heat, intel, personality weights or a figure's confidence, nor a member's `poachability`.
    - Readings recorded in Decisions made (seeds 1-10, 10 years, the cautious and aggressive reference players): rivals' share of each product's market by year, plazas held by rivals and unaligned by year, members poached, splits, rival cases.
    - Earlier guards (question 17) and turn time (`make check-timing`, year 30 under 500 ms, five rivals plus any splinters).
    - Golden seeds 1-3 and the state cache re-recorded once, after the equivalence check: with `rivals.enabled: false`, seeds 1-3 for 120 months give the same sub-states and balances as `main`.

### PL-M7b: conflict

15. **Conflict data and the war sub-state.** `balance.yaml` gains a `conflict` section (A): intensity levels (`k`, cost per committed member, loss rate, heat, press), strength terms, intelligence multipliers, endurance and exhaustion lines, capture control, truce terms, alliance share and betrayal memory, agency stand-down lines, effect bounds. `accounts.yaml` gains dirty `D5960_conflict` (cost). A `conflict` sub-state: **wars** (id, attacker, defender, plazas, each side's intensity and committed spending, opened turn, months, each side's cumulative cost, losses and heat added, status and end reason), **alliances** (two organisations, committed share, since turn), **relations memory** (betrayals with their turn), and last month's figures for Explain.
16. **Starting a war** (question 14).
    - The player: `assign_unit` to a rival-held plaza adjacent to one the player holds opens a war (the player attacks, at pressure); a claim that meets a rival's claim on the same plaza opens one too. A war counts against the council's expansion mandate as a claim does (PL-M6's over-mandate shock).
    - A rival: the December `contest` action against an adjacent plaza (the player's or another rival's), chosen on the target's weakness, value and the relation; put to its council.
    - Each side then sets its intensity monthly: the player through `set_war_intensity(war_id, level)` and `set_war_spending(war_id, cents)`; a rival by rule (its personality's preference, raised when losing, lowered when cash runs short).
17. **Strength** (PL-0010 §2; question 12). Per side and contested plaza: `S = Σ members working it × role weight × security skill / 10 × morale factor + spending term + allies' committed share`, times the **intelligence multiplier** `1 + counter-intelligence (the head of security's score) + intel on the other side (defectors, informants inside)`. For the player, skill is each member's **revealed midpoint**, so Explain is exact without exposing a hidden value; a rival's strength is shown as a range whose width narrows with the player's intel on it. **Money** is endurance: each side's monthly cost (`cost per committed member × intensity` plus spending) is paid from dirty cash; months of cash at the current cost are shown.
18. **The monthly shift** (PL-0010 §3), in a new `conflict` phase after `rivals` (slot `progress`). Each active war, in id order, one generator from `war`, key `(war_id,)`; each contested plaza in id order: `Δ = k × intensity × (Sa − Sb) / (Sa + Sb) + noise`, applied to the holder's control through a new effect type `war_shift` (bounded by `max_shift_bp`). At control 0 the plaza **changes hands**: the attacker holds it at `capture_control_bp`, contested. Sites in a plaza the player loses close and are written off (PL-M6's split rule); a lost home plaza moves to the player's lowest-id held plaza, and a player with none is landless (no tax; any unaligned plaza may be claimed; not game over; question 14).
19. **Costs, losses, heat and press.** Each month at each intensity: the cost posts (`D5960_conflict`); members are lost on each side at `loss rate × intensity × the other side's share`, the player's through PL-M1b's `lose_member(..., "conflict")` (which members: keyed draws on the war's generator, among those working the contested plazas, never the leader), a rival's from its pools; heat rises for both sides (an `add_heat` source `conflict` on the player's members working the plazas and on the leader by intensity; the rival's figure); at all-out, press rises (a press source `conflict`) and local loyalty falls (`plaza_loyalty`). Every change goes through an `EffectRegistry` (`CONFLICT_EFFECTS`: PL-M5a's three types plus `war_shift` and `member_loss`); the cost and the losses' money stay outside `apply`, as PL-M5b decided.
20. **Ending a war** (PL-0010 §4; question 15).
    - **Truce at a sit-down:** `propose_truce(war_id)`; the rival answers by its utility (its losses, cash, the relation, its personality's threshold) with one draw on the war's generator; an accepted truce freezes holdings as they stand and sets a truce for `truce_months`. A rival may propose one; the player accepts or refuses with `answer_truce`.
    - **Exhaustion:** a side whose months of cash fall under `exhaust_months` or whose morale stays under `exhaust_morale` for two months stops fighting; the other keeps the plazas it holds.
    - **Collapse:** a rival with fewer than `collapse_members` members or no plaza and no cash collapses; its holdings turn unaligned, its routes close.
    - **Agency pressure:** when the agency has a case at action or later on either side, or its attention on both is at "targeted" while the war is all-out, both sides stand down.
21. **Alliances** (PL-0010 §5; question 16). `propose_alliance(rival_id)` and rivals' `ally` action; the other side answers by relation and shared enemies. An ally commits `ally_share_bp` of its strength in its partner's wars and refuses to fight it. Breaking an alliance sets a betrayal mark that lowers the betrayed side's relation and its willingness to ally for `betrayal_years`. **For the player, breaking one is a council matter:** `break_alliance(alliance_id)` puts a `break_alliance` motion (PL-M6's motion table, appended) to an immediate vote in the next council phase; it passes or the alliance stands. With no council, the leader decides.
22. **The agency and wars.** The target table reads wars: press and heat from conflict raise both sides' utility; the stand-down (sub-task 20) is logged as the agency's pressure.
23. **Explain and reports.** Pure functions from the phase's numbers: each side's **strength** (terms for the player's side, bands for a rival's, and the intelligence multiplier); the **monthly shift** (both strengths, intensity, `k`, the noise as "local events", the result); a war's costs and months of cash. A **war report** in the inbox each month per war: plazas that moved, changed hands or held, members lost on each side, heat and press added. Outcomes only.
24. **Persistence, API and screens.** Alembic `0013_conflict`, rows through the row sync, round-trip test, data dictionary. `GET .../wars`, `.../wars/{id}`, `.../wars/{id}/explain/{strength|shift}/{plaza_id}`, `.../alliances`; the actions through `POST /actions`. The Territory map draws wars (contested plazas, the two sides) and alliances; a war panel with intensity and spending controls, truce, Explain; the Rivals page gains wars and relations; the Overview gains a Wars card. Playwright `m7b.spec.ts` (fixed seed or fixture save): open a war, set intensity, open Explain on strength and shift, read a war report, propose a truce.
25. **Calibration, guards, snapshots and the 1.0 report.**
    - **Reference players** (`tests/rivals_reference.py`, run as a module, output to a file; question 18): *passive* and *warlord*, seeds 1-10, 10 years, reporting the first plaza lost and to whom, wars by intensity and end, months at war, money and heat spent, members lost.
    - **Targets** (decisions made, seeds 1-10): the passive player loses at least one plaza to a rival by December of year 6 on at least 6 of 10 seeds; the warlord player ends its all-out war within 24 months, by its own cost rule (cash or heat), on at least 6 of 10. Placeholders in this milestone's sections are tuned to meet them, with before and after values.
    - Unit, seeded and property tests for every rule above; Hypothesis: one holder per plaza, control in range, a plaza changes hands only through a war's shift or a release, every entry balances, war draws keyed by war (a second war does not move the first's draws), heat and press within range.
    - Hidden values: dump test on the new endpoints (no true strength of a rival, no intel, no rival cash).
    - Turn time, golden and state cache, as in sub-task 14.
    - **`docs/reports/PL-M7-core-interfaces.md`** for sim-core's 1.0 freeze: how `EffectType` (the third consumer: `war_shift`, `member_loss` and PL-M5a's types in a second registry), `AreaRule` (`RivalHolding`) and the governing body (rivals' councils beside the player's, a second id space of motions, `break_alliance`) held up; each fits unchanged or not; what should be settled before 1.0 (PL-M5a's six points re-read against conflict: a `source` on `Effect`, money outside `apply`, a sign that a clamp happened).

## Acceptance criteria

PL-M7a:
- [ ] Rival data, the `rivals` balance section and the new account load and are cross-checked; the content-rules guard passes and lists the new real-organisation terms (tests).
- [ ] New game generates five rivals of mixed size on `org_gen` with fictional names and generated leaders and councils, holding some of the 23 unaligned plazas; no earlier draw moves (seeded tests).
- [ ] Each rival runs monthly on `rival_org` at lower fidelity with balanced entries in both books under its own entity; its holdings run through `AreaRule` (tests, properties).
- [ ] In December the utility AI chooses by personality, need and noise; commitments pass its council's vote; decisions appear in World news and History (seeded tests, API).
- [ ] Rivals' supply shares demand and saturation; tolls flow both ways (tests).
- [ ] Rivals poach members on `poach`; defectors carry intel; rivals' recruiting raises the market pull (tests).
- [ ] Splinters, old and new, are rival organisations (tests, migration test).
- [ ] The agency scores rivals as candidates and runs cases on them (tests).
- [ ] Rivals, World news and History screens and the map's holders work by keyboard (Vitest, Playwright); no response carries a rival's hidden values (dump test).
- [ ] `make check-timing` passes alone with five rivals; `make check`, `make e2e` and CI green; golden snapshots and the state cache re-recorded with a CHANGELOG line; merged with `Milestone-Tag: pl-m7a-done`.

PL-M7b:
- [ ] Wars start from the player's claims on rival-held plazas and from rivals' contests; each side sets intensity monthly (tests).
- [ ] Strength, intelligence and money follow PL-0010; the monthly shift draws on `war` keyed by war; a plaza changes hands at control 0 (seeded tests, properties).
- [ ] Losses through `lose_member(..., "conflict")`, heat for both sides, press at all-out, all through `EffectRegistry`; money outside `apply` in balanced entries (tests).
- [ ] Wars end by truce, exhaustion, collapse or agency pressure; alliances commit strength and remember betrayal; breaking one goes to a council vote (tests).
- [ ] Explain on strength and the shift sums to the values shown and reveals no hidden value; war reports are outcomes only (tests, dump test, content guard).
- [ ] Wars and alliances on the Territory map, the war panel and Rivals' wars work by keyboard (Vitest, Playwright).
- [ ] Both calibration targets met on seeds 1-10 and recorded with every changed placeholder.
- [ ] `docs/reports/PL-M7-core-interfaces.md` is written.
- [ ] `make check-timing` passes alone; `make check`, `make e2e` and CI green; golden snapshots and the state cache re-recorded; merged with `Milestone-Tag: pl-m7-done`.

## Manual check (Reece)

Start a game and open Rivals: five organisations of different sizes, each with a leader, plazas on the map and products. Open one's page and its History. Continue to January and read World news: who expanded, who went quiet. On Markets, see rivals' share of demand; on a route that crosses a rival's plaza, see the toll it pays. Watch for a poaching approach in the inbox. (PL-M7b) Assign a crew to a rival-held plaza next to yours: a war opens at pressure. Open Explain on both sides' strength and on the month's shift; raise the intensity to all-out and see the cost, heat and press rise in the war report; propose a truce. Let a rival contest one of your plazas and leave it alone: it changes hands. Ally with a rival and try to break the alliance before the council. Let a war run hot until the agency's attention makes both sides stand down. Read `rivals.yaml` and the `rivals` and `conflict` sections of `balance.yaml` as the data review (PL-0008 §6). Close and reopen the save.

## Questions for Reece (each with a proposed default)

1. **Split.** *Default:* PL-M7a (rivals, sub-tasks 1-14, tag `pl-m7a-done`) then PL-M7b (conflict, sub-tasks 15-25, tag `pl-m7-done`), run in this session one after the other. *Alternative:* one milestone of 25 sub-tasks, tag `pl-m7-done`.
2. **Rivals at the start.** *Default:* one large rival (4 plazas, about 120 members, two products), two medium (2 plazas, about 45), two small (1 plaza, about 15): 11 of the 23 unaligned plazas held, 12 left unaligned. Home clusters are drawn on `org_gen` at least two edges from the start plaza, so its three neighbours stay unaligned. Each rival has a named leader and two to four named lieutenants (its council, as a sim-core `Body`); everyone else is a pool by role. *Alternative:* sizes drawn freely from a range.
3. **Names.** *Default:* two fictional word lists in `rivals.yaml` with forms ("the {place word} network", "Grupo {surname}"), and a guard list of real organisations' names in `terms.yaml`. *Alternative:* names hand-written in `rivals.yaml`, ten to choose from.
4. **Rivals' books.** *Default:* real ledger entries under each rival's entity id, one summary entry per book per month, a laundering bridge into its clean book; cash is read from the balances (endurance). *Alternative:* cash as a number on the rival record, no ledger.
5. **When rivals decide.** *Default:* strategic actions in December through the rival's council (your instruction); flows, poaching approaches, war intensity and truce answers by rule every month. *Alternative:* PT's monthly utility choice, one or two actions a month.
6. **Personalities, difficulty and era.** *Default:* five personalities: *expansionist* (expand, contest), *trader* (launder, ally), *hardline* (contest, poach, high intensity), *cautious* (go quiet, truce early), *opportunist* (poach, inform, contest the weak); splinters are *aggrieved* (contest and poach toward the player). Difficulty multiplies contest, poach and inform weights ×0.75 / ×1.0 / ×1.3 (lieutenant / boss / kingpin). The 2007-2010 violence series multiplies contest ×1.25 and December split chances ×1.5. *Alternative:* no era term.
7. **Markets.** *Default:* demand shared pro rata among lots offered; saturation reads total sales; rivals' starting capacity puts their combined sales near 40% of each product's demand (A). This lowers the player's prices; earlier guards are read under question 17. *Alternative:* rivals' supply lowers the price only (saturation), and the player still sells up to the whole demand.
8. **Tolls.** *Default:* a rival-held plaza charges PL-M3c's `toll_bp` (2%) × its personality's toll factor (1.0-1.5), doubled while at war with the payer; rivals pay the player's held plazas the same base. *Alternative:* the player's plazas charge no toll.
9. **Poaching.** *Default:* a `poach` action approaches up to 2 members a year, chosen by revealed bands and visible pay; acceptance `base × (1 + pay gap) × (1 − morale/100) × poachability/10`, capped at 40%; a defector raises the rival's intel on the player by 500 bp × exposure. The player cannot poach rivals' members in this milestone. *Alternative:* both ways, with rival members as candidates in Recruitment.
10. **Informing.** *Default:* rivals inform on the player or on each other (agency intel and pressure on the target); the player cannot inform yet. *Alternative:* the player may inform too, as a betrayal if allied.
11. **The agency and rivals.** *Default:* rivals join the target table as kind `rival`, with cases at lower fidelity (pools, capacity, cash); rival cases show as World news from action on. Stand-down: a case at action or later on either side, or attention "targeted" on both while all-out. *Alternative:* rivals are targets only, with no stand-down.
12. **Strength and hidden values.** *Default:* the player's side uses each member's revealed midpoint for security skill (Explain exact, no hidden value); a rival's side is computed from its true pools and shown as a band range narrowed by intel. *Alternative:* the engine uses true skills on both sides and Explain shows bands only.
13. **Intensity placeholders (A).** *Default:* `k` 600 bp a month; intensity factors pressure 1, open conflict 2, all-out 4; cost $2,000 / $5,000 / $12,000 per committed member a month; losses 0.5% / 1.5% / 4% of committed members a month times the other side's share; heat 100 / 300 / 800 bp a month on members working the plazas; press +300 a month at all-out only; noise sd 300 bp.
14. **Changing hands.** *Default:* at control 0 the attacker takes the plaza at control 2,000, contested; the player's sites there close and are written off; a lost home plaza moves to the lowest-id held plaza; a landless player may claim any unaligned plaza and is not out of the game. *Alternative:* sites keep running and pay the new holder a protection share.
15. **Ends.** *Default:* truce accepted by utility (losses, cash, relation, personality threshold) with one draw, frozen for 12 months; exhaustion under 2 months of cash or morale under 30 for two months; collapse under 5 members or with no plaza and no cash. *Alternative:* truces always accepted when proposed.
16. **Alliances and the council.** *Default:* allies commit 25% of strength; a betrayal lowers the relation by 50 and blocks alliances for 5 years; breaking an alliance is a `break_alliance` motion voted at the next council phase (that month, not December); declared wars and truces stay the leader's until PL-M15. *Alternative:* wars too go to an immediate council vote.
17. **Earlier guards.** Rivals change the player's economics (shared demand, tolls), so PL-M3c's named-shipment bands, PL-M5b's agency targets and PL-M5a's heat reading may move. *Default:* each is read with rivals on and with rivals off and both readings recorded; if one fails only with rivals on, I first tune my own keys (TST rule 2 by analogy), and stop and bring the table to you if that fails. Measuring a guard with rivals off is your decision, as with the agency. *Alternative:* measure every earlier guard with `rivals.enabled: false` from the start.
18. **Calibration players.** *Default:* *passive* claims every unaligned neighbour it can with crews in year 1, then takes no action (war intensity left at pressure, no truce); *warlord* is PL-M5b's aggressive player that opens an all-out war on the nearest rival-held plaza in January of year 2 and proposes a truce when its months of cash fall under 3 or organisation heat reaches severe. *Alternative:* the passive player is PL-M5b's cautious player (home plaza only), so the plaza lost would be the home.
19. **sim-core.** *Default:* stay on v0.5.0; nothing here needs a core change; any defect goes to you, and the 1.0 report lists what to settle.

## Notes for the session

- sim-core is used as released: `AreaRule`, `run_areas`, `Body`, `tally`, `ballot_noise`, `Effect`, `EffectType`, `EffectRegistry`, `clamp_param`, `hidden_field()`, `@view`, `simcore.cases`. A defect goes to Reece.
- **PL-M5c** may run at the same time. Its council fix is taken first: when it merges, `main` is merged into this branch before any council-touching sub-task (10, 16, 21), and PL-M6's follow-up (a) (`LEADER_ID` in council code) is not fixed here.
- Integration edits in merged lanes' files (CLAUDE.md §11, TST rule 8 by analogy): PL-M3a's control target and the "never lost" invariants, PL-M3b's sales, PL-M3c's tolls, PL-M1b's market pull and loss reasons (`defected`), PL-M5a's heat and press sources, PL-M5b's candidate kinds, PL-M6's splinters and motion table. Their own keys are not retuned beyond what this brief lists.
- Shared files (`turn.py`, `streams.py`, `accounts.yaml`, `balance.yaml`, the action dispatcher, the API router list, the navigation) take appended lines only.
- Placeholder numbers are recorded with their values in Decisions made; tuning beyond the calibration targets is PL-M10's.

## Decisions made

1. **Approval.** Reece accepted every default (questions 1-19) on 2026-12-08: PL-M7a then PL-M7b, run in this session in turn. PL-M5c merged first (`51d3e0a`, its council fix included), and `main` was merged into this branch before any code.
2. **No new stream for the holdings.** A separate `rival_area` stream was drafted and dropped before any commit; the holdings use the brief's `rival_org` (29). sim-core's call-site guard allows each literal stream name at only one call site, and `run_areas` draws `stream(turn, name, rule_index, entity_id)`. So the holdings' `run_areas` call keys `rival_org` by `(area_index, rival_id)`, and a rival's month keys it by `(kind, ordinal)`. Kinds are below 100, so the two keys meet only if an ordinal reaches 100. `org_gen` (34) goes through one helper: generated rivals use keys 0-4 and splinters use 1000 plus the ordinal. Poaching draws on `poach` (19).
3. **`AreaRule` subclasses are plain classes.** sim-core's protocol fails mypy against a frozen dataclass.
4. **Market pull is global.** A rival's pull on a market reads its holdings anywhere, as PL-M1b's player pull does. Rivals' lots sold count for the first market only, `rivals_sold`.
5. **Splinters convert at the next rivals phase.** A splinter that holds a plaza becomes a rival at the next rivals phase. Until then it is `SPLINTER_HOLDER` on the map.
6. **Shown strength is a range of plus or minus one band** around the true band, clamped to the scale. Leadership is shown in four words (uncertain, steady, able, formidable), cut at 8, 12 and 16. Relations are shown in five words, cut at -60, -20, 20 and 60.
7. **Rivals in the agency (sub-task 11).** A rival is a target of kind `rival`, with `base_bp` 3,000 (A). It shares the agency's case capacity with the player. Its cases use surveillance only and are never discovered by the player; their actions and outcomes are World news. A raid arrests members from the rival's largest pool and halves its largest product's capacity. A conviction or plea seizes the share of its cash set by PL-M5b's `conviction_*_bp` and `plea_bp`.
8. **Informing needs raised heat.** On first runs rivals informed on a passive player six times in seven years (seed 42, producer). Intel reached 9,000 and the game ended in 2013. `inform_target` now reads the target's heat band through `heat.bands`, as it does for the player, and needs band 2 or above (`rivals.inform.min_band: 2`, A). Ties go to the worse relation, then to a rival over the player, then to the lower id.
9. **Rivals' heat retuned (question 17's rule; my own keys).** At first values, rival cases took the agency's capacity, and PL-M5b's "aggressive loses a site or leader-level member by year 8" fell to 3/10 seeds with rivals on, against 6/10 off.

   | `rivals.heat` key | before | after |
   | --- | --- | --- |
   | `per_1000_lots_bp` | 40 | 10 |
   | `per_plaza_bp` | 30 | 10 |
   | `quiet_line_bp` | 5,000 | 1,200 |

   A sweep at 20/15 gave 5/10. The quiet line follows the lower heat. At 2,000 no rival went quiet in ten years, because heat peaked at 1,702. At 1,200, rivals went quiet 12 times in five 10-year passive games, against 26 at 1,000.

   PL-M5b reference, 10 years, seeds 1-10, after the change:

   | Target | Rivals off | Rivals on |
   | --- | --- | --- |
   | Aggressive investigation by year 5 (at least 6/10) | 10/10 | 7/10 |
   | Aggressive loses a site or leader-level member by year 8 (at least 6/10) | 6/10 | 6/10 |
   | Cautious: at most 2 cases | 0 cases | 0 cases |

   Over 10 years on seeds 1-5, a passive player saw 31 rival cases, 5 raids and 1 rival convicted.
10. **Earlier milestones' tests (integration, no weakening).**
   - Sub-state, bridge and map-key lists were extended.
   - Payroll and stake readings filter to the player.
   - The save's cash identity adds tolls received.
   - The council's forced-plaza helper clears rival holdings.
   - The agency reference skips rival cases, which are not the player's.
   - PL-M5c's recruitment property test assumed the game is `active` at 360 turns. It is now `campaign_complete`, a latent defect a campaign that survives to the end exposes.
11. **The turn-time load player** (rule 2: a script without a sensible player's behaviour) now skips plazas a rival holds or claims. Before the fix, its refused claim dropped the save's kept state, and year 30's first month read 1,544 ms. After it, `make check-timing` reads 114-133 ms a month (`main`: 83-106).
12. **The e2e map test (m3a)** checks the player holds 1, rivals hold at least 1, and unaligned plus rival-held is 23. The 23 unaligned it expected before is not an invariant once rivals start with plazas. **The agency API action test** picks the first suspect still active: rivals change the fixture game's course, and the first suspicion is now a member serving notice after deserting, whom the rules refuse to cut out.
13. **Plazas held at the start: 10, not 11.** Question 2's sizes (4, 2, 2, 1 and 1 plazas) make 10, not the 11 it states. The game follows the sizes: 10 of the 23 unaligned plazas start with rivals and 13 stay unaligned.
14. **Practice saves re-pinned** (rule 2: the scripts; `docs/playtest.md`'s own procedure). With rivals, and with the load player claiming only unaligned plazas, two positions moved.
   - `pt-council` reaches its position on seed 9 alone of seeds 1-12, so it is re-pinned to `(9, 1, 2, 3)`. On the other seeds the council's confidence levels off at 41-48, above the scenario's 30-40 band. Appointing holders from turn 58, 62 or 66 instead of 73 reached the band only on seed 4, so `COUNCIL_APPOINT_TURN` stays at 73.
   - `pt-captured` is re-pinned to `(4, 3, 5, 1)`, reached in January 2013. Seed 5 no longer reaches it by 2016.
   - `pt-heat` now stops in November 2011, not January 2011.
   - The playtest table is updated.

   Council confidence sitting higher with rivals on is recorded for PL-M10, the next balance milestone. PL-M6's council keys are not retuned here.
15. **A rival council's motion counter** was advanced on a copy of the state and dropped, found while adding the council-vote test. It is fixed (`council_agrees` returns the state), and the golden snapshots and the state cache were re-recorded. With rivals off nothing changes.
16. **PL-M5b's target-table test** asserted spare case capacity in its fixture game (`case_capacity >= 1`). After decision 15, the vote ids moved and that game took another course. Rival cases share the capacity (sub-task 11), and that position now has none spare. The test now checks what the assertion stood for: with no case open the budget carries at least one, and open cases, rivals' included, use it exactly.
17. **Informing needs severe heat (question 17's rule; my own key).** The nightly campaign test (seeds 1-10, passive player through the save) failed on this branch and passed on `main`. Seeds 1 and 6 (producer) ended in game over on turns 92 and 104. Four rivals informed on the player in December 2011, an organisation case followed, and the leader was convicted with no successor. Rivals off, both reach December 2035.

   | `rivals.inform` | game overs, seeds 1-10 | informs |
   | --- | --- | --- |
   | `min_band` 2, `intel_bp` 1,500 (before) | seeds 1, 6 | 9 |
   | `min_band` 2, `intel_bp` 750 | seed 6 | 8 |
   | `min_band` 2, `intel_bp` 500 | seed 6 | 12 |
   | `min_band` 2, `ai.inform_need` 0.1 or 0.25 | seeds 1, 6 | 9 |
   | **`min_band` 3 (after)**, `intel_bp` 1,500 | none | 0 |

   Informing now needs the target at severe heat (60 or more). PL-M5b's aggressive reference peaks near 35, so in the readings so far no rival informs at all. The action stays in the AI for organisations that run that hot. PL-M5b's reference with this change: investigation by year 5 on 6/10, a site or leader-level member lost by year 8 on 6/10, and no cases for the cautious player. Golden snapshots and the state cache are unchanged.
18. **PL-M3c's named-shipment calibration is measured with rivals disabled (Reece, 2026-12-08)**, as with the agency in PL-M5b. With rivals on it missed on this branch and passed on `main`:

   | Named shipments a month | Seeds | `main` | Branch, rivals on |
   | --- | --- | --- | --- |
   | Stage 2 (band 1-2) | 1-10 | 1.04 | 0.89 |
   | Stage 3 (band 3-5) | 1-10 | 3.29 | 3.06 |
   | Stage 2 (band 1-2) | 11-40 | 1.11 | 0.93 |
   | Stage 3 (band 3-5) | 11-40 | 3.20 | 2.95 |

   - Capping rivals' toll factors at 1.0, 1.1 or 1.2 left stage 2 at 0.89-0.90.
   - Removing rivals' tolls entirely gave 1.02.
   - Rivals off, the readings equal `main`'s exactly: 1.04 and 3.29.
   - Rivals' effect on named shipments is left to PL-M10.

### PL-M7b (sub-tasks 15-25)

19. **Rules the brief left open (engineering, recorded here).**
   - A war's intensity factor is the hotter side's.
   - A rival spends nothing above its intensity's cost.
   - The player has no intel on rivals yet, so the intelligence multiplier's intel term is 0 for the player's side, and a rival's strength is shown at full width.
   - A player attacker with no one left working the contested plazas ends the war as `withdrawn`.
   - A landless player keeps its home id. Its home moves to its lowest-id held plaza when it holds one again.
   - Rivals ally only with rivals. The player proposes alliances itself.
   - A rival's war heat goes directly onto its `heat_bp`, as PL-M7a's other rival heat does.
   - The player's losses are reported in the month's war report, one line a war. `member_loss` cannot return `lose_member`'s inbox line (see the 1.0 report, point 4).
   - Morale uses band midpoints. Counter-intelligence uses the head of security's shown score (revealed midpoints).
   - A rival's strength range is its band's members × `rival_share_bp` ÷ plazas held × `shown_member_strength` (0.6), ± `shown_width_bp`. It is built from shown values only, with no hidden midpoint.
   - Explain on the shift shows the expected shift and one line, "Local events and what the estimate leaves out". That line is the noise, plus the gap between the midpoint of the player's estimate of the rival's strength and its true strength, plus any clamp at `max_shift_bp`. So the lines sum to the applied shift without revealing the noise or the true strength.
   - A front's noise and a rival's control are `hidden_field`s.
   - The December `contest` and `ally` actions draw their noise only when conflict is enabled. With it off, a rival's December draws are PL-M7a's exactly.
   - The agency's `war` term is `war_utility_bp` at war, plus `all_out_utility_bp` while any of the organisation's wars is all-out, at weight `BP`.
   - An organisation defending against a war cannot attack the same enemy (`may_attack` returns "defending").
   - A claim on a plaza fought over in an active war does not complete until the war ends.
   - Breaking an alliance is a council motion (`break_alliance`), passed at `break_threshold_bp` 5,000. With fewer than the council's `min_members` seated, the leader breaks it at once.
   - `max_spending_cents` is $100,000 a month, the most the player may add to a war.
20. **Rivals' contest targets read strength and the player (my own code).** `contest_target` scored a plaza by its control, trade and the rival's relation only. So the passive player, whose crews of two hold their plazas at about 30-60 control, was rarely chosen over a rival's plaza. The score now adds the rival's share of the members who would fight there. For the player, that is the members working the plaza; for a rival, `rival_committed`. The score is multiplied by the personality's `toward_player_bp` when the holder is the player, as `rivals.yaml` already documented for contest.
21. **Calibration (my own keys).** Over seeds 1-10 and six years, wars took no plaza from the passive player on 7 seeds of 10 at the first values. `k_bp` made no difference: 600, 1,200 and 2,000 all gave the same losses. Rivals contested too rarely, because expand's need (1.0) beat contest's (0.6) in December.

   | `conflict.ai.contest_need` | Passive loses a plaza by year 6, seeds 1-10 |
   | --- | --- |
   | 0.6 (before) | 2/10 at the first run; 3/10 after decision 20 |
   | **1.0 (after)** | **7/10** |
   | 1.5 | 9/10 |

   1.0 is the smallest value tried that meets the target. Seeds 11-40 read 27/30 (8/10, 9/10 and 10/10), so it is not seed luck. `k_bp` stays at 600.

   Final readings (`tests/rivals_reference.py`, 10 years, seeds 1-10, after decisions 22 and 25):
   - **Passive:** 9/10 lose a plaza by December of year 6 (target at least 6). Seeds 11-40 read 28/30. The first losses come in years 3-6, all ended by `taken`, all at pressure or open conflict except seed 7's first war.
   - **Warlord:** 10/10 end the all-out war within 24 months by its own rule (target at least 6). Eight end by a truce it proposed and two by its own exhaustion, all in the first or second month. On every seed the rule fires in the first month: the aggressive player's dirty cash is under three months of all-out cost for a crew of six ($72,000 a month). The target is met as written, but it does not yet exercise a long war. A richer warlord script is for PL-M10.

22. **The player's losses are ordered by keyed draws.** The first build drew a permutation of 1,000,000 on the war's generator every war-month to order the player's losses, which made a turn at war about four times slower. Each member at risk now gets one draw keyed `(war_id, LOSS_KEY, person_id)` on the same `war` call site, made only when the player loses members. The war's month draws are unchanged in kind and order otherwise.
23. **The map offers war.** The Territory panel had no way to send a unit to a rival's plaza, because `can_claim` is for unaligned plazas only. The plaza view gains `can_attack`: the plaza is a rival's or claimed by one, next to a held plaza, conflict is enabled, and `may_attack` allows it. The panel then offers "Open a war".
24. **Earlier milestones' tests (no weakening).**
   - The save's cash identity subtracts war costs (`D5960_conflict`): a passive player defending a war pays its cost too.
   - PL-M4's 360-month books play (three fronts and a loan in the home plaza) runs on conflict-disabled data. It assumed the home plaza is never lost; with conflict on, seed 5 loses every plaza, and the fronts are written off by PL-M6's rule. That write-off is covered by PL-M6's tests and by the new conflict properties.
   - Practice save `pt-council` is re-pinned to `(2, 9, 1, 3)`. Seed 9 no longer reaches the position and seed 2 does.
25. **Earlier guards with conflict on and off (question 17's rule; my own code and keys).** PL-M5b's reference with conflict on (10 years, seeds 1-10) at first read 4/10 for "aggressive investigation by year 5" and 2/10 for "aggressive loses a site or leader-level member by year 8". With conflict off it reads 6/10 and 6/10, PL-M7a's readings. Seed 1 showed the cause: with conflict on the agency opened 3 rival cases by year 2 (0 off) and 14 by year 6, which took its case capacity, so the player's first case slipped from year 3 to year 6.
   - **A rival's war heat now rolls up as the player's does (code).** The intensity's member heat (`heat_bp`) was added in full to the rival's single organisation figure. It is now weighted as the player's organisation heat weights its members and its leader: `(heat_bp × people_bp + leader_heat_bp × leader_bp) / 10,000`. At pressure that is +19 a month, not +100.
   - **The agency's war term (my keys).** Readings of the PL-M5b aggressive player, 8 years; seeds 11-40 read in two halves:

   | Variant | Investigation by year 5, seeds 1-10 | Loss by year 8, seeds 1-10 | Investigation, seeds 11-40 | Loss, seeds 11-40 |
   | --- | --- | --- | --- | --- |
   | Conflict off (`main` + PL-M7a) | 6 | 6 | 17 | 7 |
   | On, war term 500/1,500, rival heat in full (before) | 4 | 2 | — | — |
   | On, roll-up, war term 500/1,500 | 7 | 3 | 16 | 6 |
   | **On, roll-up, war term 250/750 (after)** | **7** | **4** | **15** | **10** |
   | On, roll-up, war term 0/0 | 7 | 5 | 16 | 9 |
   | On, war term 500/1,500, `contest_need` 0.6 | 4 | 4 | — | — |

   - The final reference (`tests.agency_reference`, 10 years, seeds 1-10, conflict on): investigation by year 5 on 7/10, a site or leader-level member lost by year 8 on 4/10, and no cases for the cautious player.
   - "Loses a site or leader-level member by year 8" still misses on seeds 1-10 with conflict on (4/10, against 6/10 off). On seeds 11-40 the target misses on `main` too (7/30 with conflict off), and the branch is no worse there (10/30). **Reece, 2026-12-09: recorded as an inherited miss owned by PL-M10, the next balance milestone (PT CLAUDE.md §12 rule 3 by analogy), and merged.** Readings for both sides are in the table above: seeds 1-10, 6/10 off and 4/10 on; seeds 11-40, 7/30 off and 10/30 on.
26. **Turn time.** `make check-timing` alone: year 30 with five rivals reads 118-146 ms a month (mean 135 ms) against the 500 ms gate. Before decision 22 a turn with a war open was about four times slower.
27. **Golden snapshots and the state cache.** These were re-recorded once, after the equivalence check. With `conflict.enabled: false`, seeds 1-3 were played for 360 months through the save. Every month's entries and log matched PL-M7a's recording, and so did every December's balances, KPIs and sub-state digests except `agency`. Those target rows now carry a zero `war` term; with it removed, the `agency` digest matched too (checked at December 2007, seed 1).
28. **The nightly campaign's seed 6 is seed variance.** The nightly campaign test (seeds 1-10, a passive player through the save) failed on this branch on seed 6. It reached game over on turn 106: a route case and then an organisation case ran to conviction, and the leader had no successor. That player is never at war, and its heat and the agency's target utilities match conflict-off almost exactly. The cases' draws fall differently because rivals' cases and wars change the agency's month. Readings, 360 months, the nightly's backgrounds:

   | Game overs | Seeds 1-10 | Seeds 11-40 | Seeds 1-40 |
   | --- | --- | --- | --- |
   | Conflict off (`main` + PL-M7a) | none | seed 36 (turn 108) | 1 |
   | Conflict on (this branch) | seed 6 (turn 106) | none | 1 |

   On seeds 1-10 it misses on the branch and passes on `main`. On seeds 11-40 it passes on the branch and fails on `main`. Over 40 seeds it is equal. By PT CLAUDE.md §12 rule 2, by analogy and as Reece settled for decision 25, seed 6 is a non-strict xfail owned by PL-M10.

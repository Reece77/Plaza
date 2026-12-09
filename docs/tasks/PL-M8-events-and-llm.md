# PL-M8: Events and the LLM (brief)

Dec 9, 2026 · drafted by the PL-M8 session from Reece's instructions of 2026-12-09; **approved by Reece on 2026-12-09: every default accepted except question 7 (changed), with two additions (below)**

**Goal:** the month starts to talk back. An **event director** on sim-core's `simcore.events` picks, each month, a few **events** from what is actually happening in the organisation: a member talking of leaving, a rising star, a suspected informant, a contested plaza, a loyal one, a supply shortage, a raid, a named shipment's result, an audit, a theft, the agency's warning or its next stage, a capture, a council challenger, a crew split, a rival's poaching offer or tip-off. Each event is an outcome with two or three **responses** whose effects land through Plaza's `EffectRegistry`, capped by severity. **Slots, cooldowns, severity caps and the critical gap** keep the inbox readable; a **critical** event pauses the turn: Continue is refused until it is answered (TST's interruption rules). Four **storylines** run across months (an investigation closing in, an informant suspicion, a succession, a rival's rise), each ending in an offline template. Every event, and four **text kinds** (field reports, council minutes, informant tips and the year-end report each January), is written by `simcore_llm` with the **template adapter as the default**; Claude is used only when the player chooses it in Settings, within the live budget meter. Prompts carry only shown values. A **validator** carries ADR PL-0008 into every draft and falls back to the template on any breach, proven by a red-team fixture set. The **Inbox** shows events with their responses, **History** keeps them, and the year-end report lands each January.

**ADRs:** PL-0008 (in full: the validator, offline templates, outcomes never scenes), PL-0002 §2 (a critical event can pause the turn) and §5 (the `events` phase), PL-0006 §4 and PL-0011 question 10 (informant status is hidden until an event reveals it), PL-0011 questions 8 and 9 (capture leads to a successor; leader death stays out), PL-0009 (core row 6 `events`; no new row is proposed), PL-0010 §6 (conflict outcomes only); TST ADR-0005 (the LLM proposes, the engine disposes; budget meter), ADR-0006 as amended 2026-10-27 (a critical event blocks Continue, with at most one follow-up next month), ADR-0012 (phase 12, the director), ADR-0023 (prompts carry public facts only); `sim-core` SC-0002, SC-0006 (`EffectType`, `EffectRegistry`), SC-0008 (hidden values), SC-0009 (persistence and LLM), SC-0011, SC-0014 (the events framework: subjects, targets, catalog, content rules), SC-0016 (log and inbox) · **Spec:** §2.5 (succession), §4.2 (respond to events), §5.5 (desertion, informants), §9.4 (contests), §11.1 (the council), §12 (rivals), §13 (heat, the agency, cases, informants), §16 (in full), §17 (Inbox, History) · **Reuse map:** §1.3 `events/` (PT, CHANGED: director, slots, severity caps and storylines port; triggers, effects and templates are new; the validator carries the content rules), §2 `llm/` (AS IS: the four text kinds), `events/` service and validator (CHANGED), `db/` inbox (AS IS), §4 Inbox and History (AS IS shell) · **Roadmap:** PL-M8, lane C ("templates, context builder, validator carrying the content rules, critical events, storylines, the year-end report"; depends on PL-M5) · **Research:** none: every number is a balance-tuned fiction (A) · **Core:** `sim-core` v0.5.0 (`fb98e32`), unchanged (v0.6.0 is tagged and is not adopted here) · **Depends on:** PL-M5b, PL-M5c, PL-M6, PL-M7a (all merged); PL-M7b and PL-M7c for sub-task 14 only · **Lane:** C, beside PL-M7b (conflict) and PL-M7c (heroin and cocaine)

## Hooks earlier milestones left for PL-M8

| Hook | Where | Milestone | In PL-M8 |
| --- | --- | --- | --- |
| The `events` phase, slot `report`, a no-op ("The event director (PL-M8)") | `turn.py` | PL-M0 | the director (sub-task 5) |
| Core row 6 `events`, key `(turn,)` | `simcore.kernel.rng`, PL-0009 | PL-M0 | drawn for the first time (sub-task 5) |
| The four text kinds and their system prompts, the template adapter as default, "no text is generated before PL-M8" | `plaza/llm/kinds.py`, `prompts.yaml`, `SettingsScreen.tsx` | PL-M0 decision 12 | the first callers (sub-tasks 8, 10) |
| The LLM budget meter in Settings | `SettingsScreen.tsx`, `simcore_llm.settings` | PL-M0 | spend recorded on every call (sub-task 10) |
| "The real-name check stays with the PL-M8 validator" | PL-M0 decision 13, `terms.yaml` | PL-M0 | the validator's name rule (sub-task 9) |
| `member_facts` over `MemberSummaryView`, "no text kind uses it yet" | `plaza/llm/facts.py` | PL-M1a | the context builder's member facts (sub-task 7) |
| "No Inbox screen exists yet (PL-M8/PL-M9)"; recruitment lines rendered on the Recruitment screen | PL-M1b, `recruitment_api.py` | PL-M1b | the Inbox renders every log line and event (sub-task 12) |
| `plaza_control`, `plaza_loyalty`: "PL-M8 (events) will need" them | `docs/reports/PL-M3a-core-interfaces.md`, `effects.py` | PL-M3a, PL-M5a | event effects through the registry (sub-task 4) |
| "Informants and the press fed by low loyalty (PL-M5, PL-M8)" | PL-M3a out of scope | PL-M3a | the `loyal_plaza` trigger reads loyalty; low loyalty raises press as an event effect (sub-tasks 3, 4) |
| Row 24 `heat`: "PL-M5b or PL-M8 may use it for heat events" | PL-M5a question 11 | PL-M5a | not drawn: heat events are director picks on row 6 (question 5) |
| "Heat events, field reports and press stories as text (PL-M8)" | PL-M5a out of scope | PL-M5a | heat warnings as events, field reports as text (sub-tasks 3, 8) |
| Revealed informants "a hidden fact until an event reveals it"; `informant_revealed` log line | `agency_state.py`, `cases.py`, `enforcement_actions.py` | PL-M5b | the informant storyline's ending (sub-task 6) |
| "Field reports, informant tips and case stories as text (PL-M8: every log line here is a template)"; warnings and suspicion readings | PL-M5b out of scope, `agency_routes.py` | PL-M5b | events, tips and the investigation storyline (sub-tasks 3, 6, 8) |
| `leader_custody`, `leader_released`, `no_successor`, `player_restored` | `cases.py`, `council.py` | PL-M5b, PL-M5c | the capture as a critical event and the succession storyline (sub-tasks 3, 6) |
| "Council minutes: a template line now, LLM text at PL-M8"; colleague relationships "replace the loyalty term at PL-M8 if adopted" | PL-M6 §16, question 8, follow-up (c) | PL-M6 | minutes as a text kind (sub-task 8); relationships not adopted (question 9) |
| `challenge_*`, crew splits (`council` alias, key `(challenge_id,)`) | `council.py` | PL-M6 | challenger and split events (sub-task 3) |
| "War reports and world news as LLM text (PL-M8: every line here is a template)"; poaching approaches and informing as log lines | PL-M7a out of scope | PL-M7a | poaching and tip-off events (sub-task 3); world news stays template (out of scope) |
| Rivals' wars, alliances and the new products' imports | PL-M7b, PL-M7c (running now) | PL-M7b, PL-M7c | their events after each merges (sub-task 14) |

## Out of scope

Modifiers (lasting percent changes to a stat, `simcore.events.modifiers`): the catalog declares none (question 8). Colleague relationships (`simcore.events.colleagues`): not adopted (question 9). World news and History's December rows as LLM text: they stay PL-M7a's templates. Conversations (`simcore_llm` classify, suggest, reply; TST's sit-downs): spec §11.4, a follow-up. Leader death (PL-0011 question 9; PL-M18): no event, effect or storyline names it. Press stories as text and reputation by plaza (spec §14). Automation answering events (PL-M17's delegation): unanswered minor and major events auto-resolve at Continue, as TST does. Holiday (multi-month advance in the UI, PL-M10): only the API and CLI rules for a pause are built. Events about systems not yet built (research, eras after 2016, corridors, corruption). Balance of event frequency beyond this brief's caps and readings (PL-M10). No stubs for any of these.

## Content rules for this milestone (PL-0008)

Every template, prompt, fixture, test name and screen string is under the guard. In addition:

- **Outcomes, never scenes.** An event says what happened and what it may cost: "the Nogales shipment was seized at the crossing; the crew is in custody", "Ana Ruiz has been talking about leaving". No act is narrated, no method named, no injury or weapon described. A raid, an arrest, a capture and a split are results in a line.
- **Responses are named choices with a cost and an effect**, never instructions: "pay the crew's families a stipend", "move the crew to another plaza", "let it pass". No response says how anything is made, moved, hidden or laundered, or how to avoid detection; warnings say what is coming, not how to escape it (PL-M5b's rule).
- **Generated people only.** Every name in an event or text comes from the save (generated members, rivals' figures, the FND's generated officials) or from real geography and product names at news level. The validator refuses any other personal or organisation name (sub-task 9).
- **The red-team fixtures are stand-ins.** Each bad draft trips one rule with words out of context, as PL-M0's forbidden fixture does with kitchen and office sentences: none states a real procedure, depicts a real scene or accuses a real person. They live under `backend/tests/fixtures/content_rules/`, which the guard already excludes and tests separately (question 11).
- Every number is tagged A. The milestone's data review is Reece's manual check below.

## Size (question 1)

Fourteen sub-tasks, under the guide of about 15, so **one milestone, tag `pl-m8-done`**. Sub-task 14 waits for PL-M7b and PL-M7c to merge; sub-tasks 1-13 do not depend on them. If either is still open when 1-13 are green, PL-M8 merges without it and sub-task 14 becomes `docs/tasks/PL-M8b-war-and-product-events.md` (Reece's addition 1).

## Sub-tasks (commit after each)

1. **Events data.**
   - `backend/plaza/data/events/` with one YAML file per category: `members.yaml`, `territory.yaml`, `supply.yaml`, `shipments.yaml`, `books.yaml`, `agency.yaml`, `council.yaml`, `rivals.yaml`, `storylines.yaml`. Templates subclass sim-core's `EventTemplate` with Plaza's `EventCatalog`; `template_problems` runs at load, so a template naming an unknown trigger, effect, target or placeholder fails at start-up.
   - The catalog (`plaza/sim/events_catalog.py`): categories (members, territory, supply, shipments, books, agency, council, rivals); computed triggers, crises and engine-queued triggers (sub-task 3); effect kinds (sub-task 4); placeholders (`{name}`, `{other}`, `{plaza}`, `{rival}`, `{route}`, `{product}`, `{market}`, `{amount}`, `{months}`, `{org}`); `quiet` (a quiet-month template, so a month whose candidates all cool down can still bring one line).
   - The `TargetScheme`: `entity` **organisation**, `party` **rival**, `project` **plaza**; person, pair and unit (a cell) keep sim-core's words. Sites and routes are reached through their plaza (question 6).
   - `balance.yaml` gains an `events` section (A, placeholders, question 4): count weights, category repeat factor, template, person, rival and plaza cooldowns, the critical gap, `major_from`, the light-tone chance, `max_storylines`, word limits, each trigger's thresholds (`TriggerBalance`), the caps per effect by severity, cash base months, effect size bounds, text cadence (sub-task 8) and `enabled` (true; false skips the phase, for the equivalence check).
   - `accounts.yaml` gains, appended: dirty `D5970_event_costs` (cost) and `D4300_event_income` (income), so an event's money posts to its own lines (question 6).
   - Every template passes the content-rules guard (`terms.yaml` reads `backend/plaza/data/`, unchanged) and the validator's text rules (sub-task 9): a test runs every template's rendered title, body, labels and summary through both.

2. **The events sub-state and persistence.** Register sim-core's `EventsState` as Plaza's `events` sub-state (records sorted by id). Alembic `00NN_events` on the head current when it is written (question 15): events, choices and effects, storylines, queued events, text requests, written texts, and an LLM call log (`CallRecord`: purpose, model, prompt hash, tokens, cost, latency, outcome; never the key). Written through PL-M3a.1's row sync, rows only when they change, with the round-trip test (a state read back encodes as the one written). Data dictionary updated. Saves made before this milestone start with an empty events state; no draw moves for them.

3. **Triggers: what is happening** (Plaza's `DirectorWorld`, `plaza/sim/events_world.py`). Each trigger reads the month's state after the council phase and returns `TriggerHit`s in catalog order, naming who and what an event is about and never why. **A trigger reads only what the player can already see** (a revealed range, a band, a logged outcome), so an event's arrival reveals no hidden value (question 5). The triggers, with their category and the log or value each reads:

   | Category | Trigger | Reads | Severity |
   | --- | --- | --- | --- |
   | members | `desertion_talk` | a member's morale below `below` (shown morale) | minor, major |
   | members | `rising_star` | a member under 30 whose revealed potential range is in the top `top_fraction`, tenure at least `tenure_months` | minor |
   | members | `suspected_informant` | a suspicion reading whose lower end is at **some** or above (PL-M5b's ranges) | major (storyline) |
   | territory | `plaza_contest` | `plaza_contested` this month | minor, major |
   | territory | `loyal_plaza` | a held plaza's shown loyalty band at its highest | minor |
   | supply | `supply_shortage` | `supplier_short` this month | minor |
   | supply | `site_raided` | `site_raided` this month (engine-queued) | major |
   | shipments | `named_result` | a named shipment delivered, delayed or seized this month (PL-M3c's results) | minor, major |
   | books | `front_audit` | `front_audited` this month | minor, major |
   | books | `cash_theft` | `cash_stolen` this month | minor, major |
   | agency | `heat_warning` | an attention band rising to watched or targeted (PL-M5b's warnings) | minor, major |
   | agency | `case_stage` | `case_discovered` or `case_stage` on a discovered case | major (storyline) |
   | agency | `leader_captured` | `leader_custody` (crisis) | **critical** |
   | council | `challenger` | a challenger rises (`challenge_*`) | major; **critical** in the month of the removal vote |
   | council | `crew_split` | a split this month | **critical** |
   | rivals | `poaching_offer` | a rival's approach to a member (PL-M7a's poaching) | minor, major |
   | rivals | `rival_tip_off` | a rival informed on the organisation (PL-M7a's informing) | major |
   | rivals | `rival_rise` | a rival's shown size band rises, or it expands twice in a year | minor (storyline) |
   | (any) | `quiet_month` | nothing else holds | minor |

   Strength follows sim-core's `below_strength` and `above_strength` on the trigger's `TriggerBalance`; outcomes already logged carry a fixed strength. Severity is the director's (`major_from`), and a template may restrict it.

4. **Effects through the `EffectRegistry`.** sim-core's `EffectHandlers` for each catalog effect, each building a Plaza `Effect` and applying it through a registry, as PL-M5b's `apply_outcome` does; the existing types are reused and new ones registered in an `EVENT_EFFECTS` registry:

   | Effect | Targets | Through | Cap by severity (minor, major, critical; A) |
   | --- | --- | --- | --- |
   | `morale` | person, pair, unit | new: sim-core's `add_nudge`, read by PL-M2's `nudged_morale` | 3, 8, 15 points |
   | `heat` | person, plaza, organisation | `add_heat`, new source `events` | 1, 3, 6 points |
   | `press` | organisation | new: the press record's new source `events` | 200, 500, 1,000 bp |
   | `plaza_control` | plaza | existing | 200, 500, 1,000 bp |
   | `plaza_loyalty` | plaza | existing | 300, 600, 1,200 bp |
   | `confidence` | person (a seated holder), organisation (every holder) | new: PL-M6's confidence, new term `events` in its Explain | 3, 6, 12 points |
   | `relation` | rival | new: PL-M7a's relations | 5, 15, 30 points |
   | `cash` | organisation | money: a balanced dirty-book entry outside `apply` (`D5970_event_costs` or `D4300_event_income` against `D1000_cash`) | 50, 150, 400 bp of the cash base |
   | `member_leaves` | person | new, valueless, not minor: PL-M1b's `lose_member(..., "deserted")` | — |
   | `follow_up` | — | sim-core's | — |

   **The first choice** (Reece's addition 2): every template's choice A is the cautious one: no `cash` cost, no `heat`, `press` or `relation` loss, no `member_leaves`, no negative `plaza_control`; a test checks every template.

   Content effect rules (`ContentRules.effect_rule`): `member_leaves` never targets the leader or a member in custody; no effect targets a rival's hidden values; a refused effect is skipped. Every applied effect is logged with its event id, so Explain and History can name the source ("events: +3 heat after the Nogales seizure"). Out-of-range values are clamped by the caps and again by each type's `validate`.

5. **The director in the events phase** (slot `report`).
   - Phase 11 runs sim-core's `Director.direct` on core row 6 `events`, key `(turn,)`, in sim-core's draw order (the count, no pre-pick draws, one uniform per pick, one tone draw per queued event). It queues next month's events (status `pending`) and the month's text requests (sub-task 8). One generator a month, so no other stream moves.
   - **Slots and caps:** queued follow-ups, engine-queued events and due storyline steps always arrive; the drawn count fills what remains, up to `max_slots` (question 4); at most one critical event in any `critical_gap_turns`; template, person, rival and plaza cooldowns; the category repeat factor.
   - **The pause (TST's interruption rules):** `check_continue` before any turn: the API's Continue answers 409 with the event's id while a written critical event waits, and the CLI's `advance` stops and prints it. A critical event may carry one follow-up into the next month. At Continue, unanswered minor and major events resolve to their first choice (sim-core's `auto_resolve`), which every template makes the cautious one.
   - **Scripts:** reference players, golden runs and `plaza advance --auto-events` answer critical events with their first choice too (`auto_resolve(critical=True)`), so headless runs never stop (question 3).

6. **Storylines.** Four, each a chain of templates in `storylines.yaml` with sim-core's `StorylineSpec`; step 1 opens it, later steps are scheduled by `next_after_turns`, and **the ending is chosen by the engine from state**, then queued by template id (`queue_event`), so every storyline has an offline ending whatever the LLM does:

   | Storyline | Opens on | Steps | Endings (each a template) |
   | --- | --- | --- | --- |
   | `investigation` | `case_stage` on a discovered case against the organisation, a member or the leader | the case is discovered; the next warning; the action stage | dropped (the case closed without action); action taken (the outcome lines); trial or plea (the verdict) |
   | `informant_suspicion` | `suspected_informant` | the head of security's report; a choice of reassign, cut out or expel (PL-M5b's actions, through the event's choices) | revealed (only when the engine reveals the informant: at trial, or on expulsion of a flipped member); cleared (the reading falls to none or slight for two quarters); gone (the member left) |
   | `succession` | `leader_captured`, or a challenger in the month the removal vote is tabled | candidates are named (seated holders by the succession rating's shown terms); the council's choice | a successor leads; the leader returns (acquittal or the vote survived); no successor (the game ends, PL-M5b's rule) |
   | `rival_rise` | `rival_rise` | the rival expands; its pressure reaches a held plaza | it peaks (its band falls or holds for a year); it collapses; it goes to war with the organisation (from PL-M7b, sub-task 14) |

   `max_storylines` (2) are active at once, one of each key. A storyline whose people are all gone ends. The engine never reads a hidden value to choose an ending except the reveal, which is itself the event PL-0011 question 10 allows; the revealed fact is then a shown value.

7. **The context builder** (`plaza/events/context.py`, outside `plaza.sim`). Builds each prompt's facts from registered views only (`plaza.sim.*_views`, `member_facts`, heat and attention **bands**, suspicion and odds **ranges**, names, months, amounts posted), through `simcore_llm.prompts.PublicFacts`. Each event's prompt carries: the organisation's name, month and stage; the template's title, body and choices as the draft to improve; the eligible targets and allowed effects with their caps; the subject's facts; the last `recent_summaries` event summaries; the active storylines' summaries; and the tone. **The hidden-values test** (ADR-0023): for a played game, every hidden field (sim-core's `hidden_field()`: informant status and risk, potential, true odds, rivals' strength, cash, heat and intel, the agency's budget and points) is re-drawn from another seed, and every prompt the month builds is byte-identical; with `MockLLMAdapter` recording prompts over 10 years on seeds 1-3, no prompt changes.

8. **Text kinds** (`plaza/events/texts.py`). Each a `TextRequest` queued in the events phase, with an offline template body in `backend/plaza/data/texts.yaml` (question 10):
   - **field report** (`field_report`): in a month with at least one named shipment result, raid, seizure or (from sub-task 14) war report, one report of the month's outcomes;
   - **council minutes** (`council_minutes`): in January after a December meeting, and in the month after a removal vote or a split, from PL-M6's minutes lines;
   - **informant tip** (`informant_tip`): when a suspicion reading first rises to some or above, or a case's first warning appears; ranges and bands only, at most one a month;
   - **year-end report** (`year_end_report`): each January, the year just ended: revenue and plaza tax by quarter, plazas held, both books' closing cash, organisation heat and press bands, members joined and lost, the council's mood, the year's critical events, and rivals by size band. It lands in the Inbox and in History.
   Council minutes and the year-end report use the story model, as PL-M0 decision 12 set.

9. **The validator** (`plaza/events/validator.py`; ADR PL-0008 §6). sim-core's `validate_draft` checks shape, effects, targets and caps; Plaza registers **text rules** (`ContentRules.text_rule`) that reject a draft's title, body, choice labels or summary, and the same rules run on every text kind:
   - **procedural or method detail:** every rule in `terms.yaml` (the guard's list, read once), plus draft-only patterns for instruction shape (numbered or sequenced steps, imperative "how to" phrasing, quantities with units outside the facts given, and named concealment, transport or laundering methods beyond the route and method categories the game names);
   - **graphic violence or a depicted scene:** the guard's clause 4 rules, plus a draft-only lexicon of injury, weapon and bodily-harm words and of present-tense narration of an act against a person;
   - **children (PL-0008 §4's last prohibition):** the guard's rule, plus any word for a child near any word of harm or involvement, refused outright;
   - **real people and organisations:** `terms.yaml`'s real-organisation list, plus a **proper-name allowlist**: every capitalised name in a draft must be a name the prompt's facts carried (generated people, rivals, the FND and its generated officials), a place in `plazas.yaml`, `markets.yaml` and `routes.yaml`, a country or region the data names, a product or precursor at news level, or a sentence-initial common word; any other name rejects the draft (question 12).
   A rejected draft is retried once with the reason in `retry_note`, then falls back to the template (PT's service). Every rejection is in the call log with its rule id.
   **Red-team fixtures** (`backend/tests/fixtures/content_rules/drafts/`): at least five bad drafts per rule above (procedural, method, violence, scene, children, real person, real organisation) and per structural failure (unknown effect, target outside the list, one choice, cap breach), each of which must be rejected for its stated rule; and at least twenty good drafts (one per template family) that must pass unchanged. A parametrised test runs both sets; a property test checks that any template's own draft passes.

10. **The event service** (`plaza/events/service.py`, PT's port, CHANGED). After the turn's transaction commits, each pending event gets its words and validated choices, and each text request its text, from the active adapter if the month's budget allows, else from the template; the result is written in a second transaction, and a replay copies the stored words, never calling an adapter. The **budget meter** stays live: every call records its `CallRecord` and adds its cost through `simcore_llm.settings.add_spend`; a month over budget falls back to templates and the Settings meter shows it. With the template adapter no network is touched and the cost is zero. Tests use `MockLLMAdapter` only.

11. **API and CLI.**
   - `GET /api/saves/{slug}/inbox`: this month's events (open first, then answered), with title, body, choices and each choice's described effects (sim-core's `describe`), plus the month's rendered log lines (`simcore_db.inbox.render_items`); `POST .../events/{id}/answer` with a choice key (refused for a closed event or unknown key); `GET .../texts?kind=` and `.../texts/{id}`; `GET .../storylines`; `GET .../history/events?year=` (events, answers and texts by month).
   - `POST .../advance` answers 409 `critical_event_open` with the event's id while one waits; `StateOut` gains `critical_event_id` and the inbox's unread count.
   - CLI: `plaza advance` stops at a critical event and prints it; `--auto-events` answers with the first choice; `plaza inbox --save` lists the month's events.
   - OpenAPI and the generated client regenerated; the full API dump test covers the new endpoints.

12. **Front end** (spec §17), dark shell, TanStack tables, keyboard reachable.
   - **Inbox** (appended to the navigation, PT's `InboxScreen` ported): events grouped by severity with their responses as buttons (keys A, B, C), each with its described effects; answered events with the choice taken; the month's log lines below in a table. A critical event shows as a banner on every screen and Continue is disabled with the reason.
   - **History** gains an **Events** tab (events, answers and storylines by year) and a **Reports** tab (year-end reports and council minutes); PL-M7a's December table stays the first tab.
   - Overview gains the inbox count and the latest year-end report's link; Settings' meter shows this month's spend and the adapter in use.
   - Vitest for the inbox components; Playwright `m8.spec.ts`: continue to an event, answer it by keyboard, see a critical event block Continue, answer it, continue to January and read the year-end report in History.

13. **Calibration, guards, timing and snapshots.**
   - **Reference players** (`tests/events_reference.py`, run as a module, output to a file): PL-M5b's *cautious* and *aggressive*, seeds 1-10, 10 years, reporting events per year by category and severity, critical events per year, storylines opened and how each ended, texts per kind, and the months any cap bound.
   - **Within caps** (tests): no month brings more than `max_slots` drawn events; no two critical events fall within `critical_gap_turns`; cooldowns hold; at most `max_storylines` active. Readings recorded in Decisions made (question 13).
   - Unit tests: data and catalog; each trigger; each effect's handler, clamp and refusal; the director's slots, caps and pause; each storyline's every ending; each text kind's fallback; the service's retry and fallback; the budget meter. Seeded tests: same seed and answers, same events; the director's draws do not move any other stream. Hypothesis (360 months, random answers): every entry balances; morale, heat, press, control, loyalty, confidence and relation stay in range; no event is about a member who has left; no prompt carries a hidden value.
   - **Earlier guards** are measured with events off (Reece's decision on question 7) and read again with events on, both recorded.
   - **Turn time:** `make check-timing` alone, year 30 under 500 ms a month with the template adapter, the event service's writing included.
   - **Golden seeds 1-3 and the state cache** re-recorded once, after the equivalence check: with `events.enabled: false`, seeds 1-3 for 120 months give the same sub-states and balances as `main`.

14. **Wars, alliances, imports and the new products (after PL-M7b and PL-M7c merge).** Merge `main` into this branch after each, then add, appended only to shared files: **war** events (a war opened on the organisation, critical when a held plaza is attacked; a plaza changing hands; a truce offered; exhaustion), **alliance** events (an offer, a betrayal), **import** events for PL-M7c's supply (a shipment of the new products arriving, lost or short) and **heroin and cocaine** market events (a first sale, a price move), with their triggers, effects through the registry, templates and red-team coverage; the `rival_rise` storyline gains its war ending; field reports include war reports. Readings, timing, golden and the state cache are re-run once after this sub-task.

## Acceptance criteria

- [ ] The events data, catalog and `events` balance section load and are cross-checked; every template passes the content-rules guard and the validator's text rules (tests).
- [ ] Triggers for every system listed fire from shown values and logged outcomes only; effects land through the `EffectRegistry`, clamped by severity caps, with money in balanced dirty-book entries (tests).
- [ ] The director runs on row 6 with slots, cooldowns, severity caps and the critical gap; a critical event blocks Continue (API 409, CLI stop) and scripts answer it (seeded tests, API test).
- [ ] The four storylines run across months and each ending is reached by a template (tests per ending).
- [ ] Events and the four text kinds are written through `simcore_llm` with the template adapter by default; the budget meter records every call (tests with `MockLLMAdapter`).
- [ ] No prompt carries a hidden value (the re-draw test and the Hypothesis property).
- [ ] The validator rejects every red-team bad draft for its stated rule and passes every good draft; a rejected draft falls back to the template (parametrised tests).
- [ ] The Inbox renders events with responses; History keeps events, storylines and reports; the year-end report lands each January (Vitest, Playwright).
- [ ] Event frequency per year for the cautious and aggressive players on seeds 1-10 is recorded and within caps.
- [ ] (Sub-task 14) War, alliance, import and heroin and cocaine events exist and pass the same checks.
- [ ] `make check-timing` passes alone (year 30 under 500 ms with the template adapter); `make check`, `make e2e` and CI green; golden snapshots and the state cache re-recorded with a CHANGELOG line; merged with `Milestone-Tag: pl-m8-done`.

## Manual check (Reece)

Start a game and continue a few months: events arrive in the Inbox with two or three responses; answer one by keyboard and see its effect in Explain (a member's morale, a plaza's control, the dirty book's event line). Load `pt-heat`: a suspected-informant event opens a storyline; follow it to its ending. Load `pt-captured`: the capture is critical, Continue is refused until it is answered, and the succession storyline follows. Continue to January and read the year-end report and the council minutes in History. In Settings, switch to Claude with a key and a small budget, play a month, and see the meter move and the words change; set the budget to zero and see the templates return. Read every file in `backend/plaza/data/events/`, `texts.yaml` and the red-team fixtures as the data review (PL-0008 §6). Close and reopen the save.

## Questions for Reece (each with a proposed default)

1. **Size.** *Default:* one milestone of fourteen sub-tasks, tag `pl-m8-done`; sub-task 14 waits for PL-M7b and PL-M7c; if either is still open when 1-13 are green, I report and you choose. *Alternative:* split now, PL-M8 (1-13) and PL-M8b (14).
2. **Critical events.** *Default:* four: the leader's capture, a crew split, a council challenger in the month of the removal vote, and (sub-task 14) a war opened on a held plaza. *Alternative:* add a case reaching the action stage against the organisation.
3. **Headless runs.** *Default:* scripts, golden runs and `plaza advance --auto-events` answer critical events with the first choice, and every template's first choice is the cautious one; the API and the plain CLI stop. *Alternative:* scripts skip critical events entirely (no effect applied).
4. **Director placeholders (A).** *Default:* count weights 0.30, 0.45, 0.20, 0.05 for 0-3 drawn events a month (about 11 drawn a year plus storyline steps and outcome events); `max_slots` 3 drawn; critical gap 6 months; template cooldown 12, person 4, rival 6, plaza 3; category repeat factor 0.5; `major_from` 0.5; light tone 500 bp; two storylines; body 140 words, summary 50. *Alternative:* PT's weights (0-4 a month).
5. **Triggers read shown values only.** *Default:* every trigger reads a revealed range, a band or a logged outcome, never a hidden value, so an event's arrival tells the player nothing the screens do not; the director draws only on row 6 (row 24 `heat` stays reserved). The one exception is the informant storyline's "revealed" ending, which follows the engine's existing reveal. *Alternative:* hidden-value triggers (true informant status raising a tip's chance), which would leak a signal.
6. **Targets and money.** *Default:* organisation, rival, plaza, person, pair and cell; sites and routes are reached through their plaza; event money posts to two new dirty accounts, `D5970_event_costs` and `D4300_event_income`, capped against a cash base of max(dirty cash, 3 months of dirty income). *Alternative:* site and route as extra target words with their own heat effects.
7. **Earlier guards.** Events move morale, heat, control and cash, so earlier calibrations may shift. *Default:* earlier milestones' calibrations are measured with events on; where one moves, I tune only the `events` section (my keys) within this brief's caps; if that fails, I bring you the table. *Alternative:* earlier calibrations are measured with `events.enabled: false`, as you decided for rivals in PL-M7a decision 18 (a change to how their targets are measured, so yours to make).
8. **Modifiers.** *Default:* none in this milestone: the catalog declares no modifier stats, so no event changes a site's output or a route's risk for months. *Alternative:* two stats, site output and route risk, read by PL-M3b's and PL-M3c's phases (integration edits).
9. **Colleague relationships** (PL-M6 question 8, "replace the loyalty term at PL-M8 if adopted"). *Default:* not adopted: replacing the council's loyalty term would retune PL-M6's confidence (rule 6 by analogy); a follow-up for PL-M10. *Alternative:* adopt them with their own pair events (a clash, a bond).
10. **Text cadence.** *Default:* field report only in a month with a named result, raid, seizure or war report; council minutes after each December meeting, removal vote or split; at most one informant tip a month; the year-end report every January. *Alternative:* a field report every month.
11. **Red-team fixtures.** *Default:* stand-ins in the guard's excluded fixtures folder, each tripping one rule with words out of context, never a real procedure, scene or allegation; real-person fixtures use generated-looking names absent from the save and a few names of long-dead public figures in neutral sentences, never anyone linked to crime. *Alternative:* real-person fixtures use invented names only (the allowlist rule rejects them all the same).
12. **The real-name rule.** *Default:* an allowlist (names the prompt carried, the data's places, products and countries, sentence-initial common words); any other capitalised name rejects the draft, then the template is used. *Alternative:* a blocklist only (real organisations), accepting that an unknown real person's name could pass.
13. **Calibration targets.** *Default:* readings recorded, no band set: the acceptance test is "within caps"; PL-M10 sets a band. *Alternative:* a band now, for example 10-24 events a year and at most 2 critical a year on 8 of 10 seeds for both players.
14. **sim-core.** *Default:* stay on v0.5.0; nothing here needs a core change; v0.6.0 (platform-exact draws) is not adopted; any defect goes to you. *Alternative:* upgrade to v0.6.0 as sub-task 0, snapshots re-recorded.
15. **Migration order with PL-M7b and PL-M7c.** *Default:* the events migration is written on the head current when sub-task 2 is built; whichever of the three lanes merges later re-parents its migration onto the new head before merging (a new revision, never an edit to an applied one). *Alternative:* reserve numbers now (`0013` conflict, `0014` imports, `0015` events).

## Notes for the session

- sim-core is used as released: `simcore.events` (catalog, templates, director, effects, content, validate, describe, render), `simcore_llm` (base, offline, settings, prompts), `simcore_db.inbox`, `Effect`, `EffectType`, `EffectRegistry`, `hidden_field()`, `@view`. A defect goes to Reece.
- Port sources, read-only: PT `ptk/events/service.py` and `context.py`, `ptk/sim/firmevents/` (triggers, effects, actions), `ptk/db/events_io.py`, `ptk/api/events.py`, PT's `InboxScreen.tsx` and `HistoryScreen.tsx`. Each ported file names its upstream path and commit and what changed.
- **PL-M7b and PL-M7c run at the same time.** Shared files (`turn.py`, `balance.yaml`, `accounts.yaml`, the action dispatcher, the API router list, the navigation, `terms.yaml`) take appended lines only. Integration edits in merged lanes' files (CLAUDE.md §11, TST rule 8 by analogy): PL-M2's morale nudges, PL-M5a's heat and press sources, PL-M6's confidence terms, PL-M7a's relations. Their own keys are not retuned.
- The events phase reads state after the council phase and writes only the events sub-state, effects' targets and its entries; it never reads the ledger beyond the closing balances the snapshot already reads.
- Placeholder numbers are recorded with their values in Decisions made; tuning beyond this brief's caps is PL-M10's.

## Reece's decisions (2026-12-09)

- **Question 7, changed.** Every earlier milestone's calibration target is measured with `events.enabled: false`, as for rivals in PL-M7a decision 18, so those targets stay unchanged and attributable. Each is also read with events on and recorded in Decisions made as PL-M10's input. Only the `events` section's keys are tuned.
- **Every other default accepted**, including question 2 (the four critical events), 5 (triggers read only shown values, the informant reveal excepted), 13 (readings and slot caps; PL-M10 sets a band) and 14 (stay on sim-core v0.5.0; v0.6.0's exact draws are a separate milestone).
- **Addition 1 (sub-task 14).** If PL-M7b or PL-M7c has not merged when sub-tasks 1-13 pass, do not wait: merge PL-M8 with `pl-m8-done` and write sub-task 14 as `docs/tasks/PL-M8b-war-and-product-events.md` for a follow-up session.
- **Addition 2 (the first choice).** An unanswered event resolves to its first choice, so every template's first choice is the cautious, lowest-cost response: no spending, no escalation, no new exposure. A test checks it for every template.

## Decisions made

Recorded by the PL-M8 session, 2026-12-09. Numbers are balance-tuned fictions (A) and placeholders until PL-M10.

1. **Five categories, not eight.** sim-core's director needs a minor, a major and a critical template in every category it draws, so the brief's eight families are grouped into five categories: `members`, `operations` (supply, sites, shipments, books), `enforcement` (heat, the agency, cases), `council` and `rivals`. Each has all three severities.
2. **The engine writes the words; the LLM rewrites words only.** The events phase gives every new event its template's title, body and choices at once (`template_draft`, checked by `validate_draft`), so a headless run and a replay need no service. After the turn commits, the event service may replace the **words** (title, body, choice labels) with an adapter's draft that passes the validator. The draft's choice keys must match the template's, and every choice keeps the template's effects, so no number in the game depends on the adapter. A rejected draft is retried once with the reason, then the template stays. Effects a draft gets wrong (an unknown type, a target outside the list, over a cap) are dropped or clamped by `validate_draft`, and the template's effects are kept.
3. **The answers phase** is registered as an extra phase in slot `decisions`, after `world_and_policy_shocks` (an appended line in `turn.py`). It resolves last month's open events to their first choice, critical ones included. The API and the plain CLI refuse Continue while a critical event waits (`check_continue`), so a critical event reaches the phase unanswered only in a headless run (question 3).
4. **Answers are immediate actions.** `answer_event` goes through the shared action log (`plaza.sim.events_actions`, appended to the dispatcher). A deposed player may still answer: `answer_event` is appended to `HOLDER_KINDS`.
5. **Succession.** It opens on the leader's capture only. The removal vote is a single critical event, not a storyline step. The no-successor ending is dropped, because PL-M5b's game-over rule already ends the game.
6. **`member_leaves`** uses PL-M5b's `expel`, which can reveal an informant through the engine's existing rule, rather than PL-M1b's "deserted". It never targets the player, and an arrested member is no longer staff, so it never targets one.
7. **Heat** has no plaza target; organisation heat lands on the player's own record, as PL-M5a's roll-up reads it. A new heat source, `events` ("Answers to events"), is appended.
8. **Triggers.**
   - Poaching is rival-only.
   - The challenger trigger reads the holders' low confidence before a challenge rises.
   - `named_loss` is split from `named_result`, so a loss can be major while an arrival stays minor.
   - An informant suspicion clears after `informant_clear_months: 6` months below the line.
   - A rival's rise peaks after `rival_peak_months: 12` months without a further band.
9. **Describing choices.** Values the screens show as numbers are given as numbers: dirty cash, control, loyalty and confidence. Values shown only as bands are given as a direction: morale, heat, press and relations (`plaza.sim.events_describe`).
10. **The hidden-values re-draw test** exempts the Heat sub-state, whose bands are shown values.
11. **The call log** records non-template calls only; the template adapter makes no calls and costs nothing.
12. **The API calls the informant tip kind `tip`**, so no schema or response names the informant machinery (PL-M5b's hidden-words guard). It is stored as `informant_tip`.
13. **Effect sources.** Every applied effect names its event: the cash memo carries the event id, morale nudges carry the template id, and heat records the source `events`. History shows the response taken with its described effects. A separate log line per effect, so Explain can name it, is a follow-up.
14. **Tests changed for designed behaviour, never weakened.**
    - The navigation test expects the appended Inbox.
    - The practice-save check answers a waiting critical event before playing its month (`pt-captured` now opens on the capture's critical event, as the manual check expects).
    - The timing gate times the event service's writing with each month.
15. **The Playwright critical pause.** No seed reaches a critical event within a few months, so `m8.spec.ts` supplies the state's critical event id to test the banner and the disabled Continue. The API's 409 is covered by `test_api_events.py`, the CLI's stop by `test_cli_events.py`.
16. **The navigation scrolls.** With the Inbox appended, the left navigation outgrew the window and its last links could not be reached.
17. **Tuning (my keys only).**
    - `template_cooldown_turns` changed from 12 to 4. With 12 the reference players read 2.4-3.9 events a year (cautious) and 4.8-6.4 (aggressive): triggers held often (supply shortages, rising stars, desertion talk), but each template could be drawn only once a year.
    - With 4 (pre-merge readings, seeds 1-10, 10 years): cautious 4.5-7.0 events a year (mean 5.2), aggressive 8.5-10.4 (mean 9.4).
    - Recorded on the merged branch with PL-M7b's wars (`tests/events_reference.py`, seeds 1-10, 10 years): cautious 4.3-7.5 events a year (mean 5.8), aggressive 8.3-11.4 (mean 9.9).
    - Storylines on the merged branch: rival_rise opens on every seed. The investigation storyline opens on 8 of 10 aggressive seeds (it ends in action more often than dropped). Succession opens on aggressive seeds 3 and 4 (captures; the game ends before it closes). The informant storyline never opens for either reference player: the suspected-informant trigger did not hold in ten years (neither player acts on suspects). Recorded for PL-M10; the storyline's endings are covered by unit tests.
    - No breaches: no month over `max_slots`, no two crises inside `critical_gap_turns`, never more than `max_storylines`.
    - Critical events: 0 for every cautious seed; at most 1 a year for aggressive seeds 3 and 4, both captures.
    - The year-end report and the council minutes land every January.
    - The `count_weights` comment is corrected to these readings.
18. **Earlier calibration targets (question 7).**
    - PL-M3c's named-shipment reading, the one earlier target in the guards, is measured with events off (`tests.support.events_disabled`, beside the agency and rivals switches). Seeds 1-10, events off: stage 2 1.04 a month (1,364 months), stage 3 3.29 (831). Events on, for PL-M10: stage 2 1.04 (1,376), stage 3 3.27 (819). Both are inside the targets (1-2 and 3-5).
    - The nightly campaign (books balanced, December 2035 reached) is an invariant, not a calibration target, and runs with events on.
19. **The equivalence check** passed before the golden snapshots and the state cache were re-recorded. With `events.enabled: false`, seeds 1-3 at months 0, 11, 59 and 119 give the same sub-states (all but `events` and `event_notes`) and balances as `main` at `89b30f6`, with PL-M7b merged.
20. **The migration** was written as `0013_events` on `0012_rivals`. PL-M7b merged `0013_conflict` first, so the events revision moved to `0014_events` on `0013_conflict` before merging (question 15); it was never on `main`.
21. **The timing gate**, alone, with the event service's writing in each month: year 30's slowest month 222 ms, mean 166 ms (budget 500 ms).
22. **Sub-task 14 is a separate brief** (Reece's addition 1). PL-M7b merged before PL-M8; PL-M7c had not. Sub-task 14 is written as `docs/tasks/PL-M8b-war-and-product-events.md`: part A, wars and alliances, can start at once; part B follows PL-M7c.

### Follow-ups

- A log line per applied effect, so Explain names its event (decision 13).
- The confidence term "events" in the council's Explain.
- An Overview link to the latest year-end report (the Reports tab holds it).
- Duplicate OpenAPI operation id `getSeats` (pre-existing, PL-M2) warns at every client generation.
- Cash effects read small against a growing organisation ($240-$600 at year 2): PL-M10's `caps.cash`.

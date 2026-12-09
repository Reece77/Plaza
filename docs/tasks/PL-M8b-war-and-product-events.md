# PL-M8b: War and product events (brief)

Dec 9, 2026 · written by the PL-M8 session as PL-M8's sub-task 14, under Reece's addition 1 of 2026-12-09 ("if PL-M7b or PL-M7c has not merged when sub-tasks 1-13 pass, do not wait: merge PL-M8 with `pl-m8-done` and write sub-task 14 as this brief"). **Approved by Reece on 2026-12-09, with every default in "Questions for Reece".** PL-M7c had not merged at approval, so part A is built first and merges as `pl-m8b-done`; part B becomes `PL-M8c` if PL-M7c is still open then (question 1).

**Goal:** the events of PL-M8 reach the systems built beside it. **Wars and alliances** (PL-M7b, merged into `main` on 2026-12-09 before PL-M8) and **heroin and cocaine with their imports** (PL-M7c, not merged when PL-M8 merged) gain their own events, with triggers, effects through the `EffectRegistry`, templates, red-team coverage and readings, on the same director, slots, caps and validator as PL-M8. The `rival_rise` storyline gains its war ending; field reports include war reports.

**ADRs:** as PL-M8 (PL-0008 in full, PL-0002 §2 and §5, PL-0010 §6 conflict outcomes only); TST ADR-0005, ADR-0006, ADR-0023; sim-core SC-0006, SC-0008, SC-0014 · **Spec:** §12 (wars, alliances), §16, the product sections PL-M7c builds · **Core:** sim-core v0.5.0 unless Reece rules otherwise · **Depends on:** PL-M8 (merged), PL-M7b (merged); PL-M7c for part B only · **Lane:** whichever session Reece names; if PL-M7c has not merged when part A is done, part A may merge alone as `pl-m8b-done` and part B follows as its own brief (Reece to confirm, question 1).

## What PL-M8 left for this brief

| Hook | Where | In PL-M8b |
| --- | --- | --- |
| Five event categories (members, operations, enforcement, council, rivals); sim-core needs a minor, a major and a critical template in each category it draws | `plaza/data/events/*.yaml`, `events_catalog.CATEGORIES` | war events join `rivals`, or a new `conflict` category with all three severities (question 2) |
| The fourth critical event, "a war from PL-M7b" | `events_catalog.CRISES` (three), PL-M8 question 2 | `war_on_held_plaza` (a held plaza attacked), critical |
| `rival_rise` endings: peaked, collapsed; "goes to war (from PL-M7b)" | `events_story.py`, `storylines.yaml` | the war ending, queued by the engine when the rising rival opens a war on the organisation |
| Field reports: shipments, raids, seizures | `events_texts.py` | war reports (PL-M7b's `war_report` lines) |
| `PlazaWorld` reads this month's log items by template | `events_world.py` | triggers on PL-M7b's lines: `war_opened`, `war_plaza_taken`, `war_truce_offered`, `war_ended`, `alliance_formed`, `alliance_broken`, `betrayed` |
| The answers phase sits in slot `decisions` after `world_and_policy_shocks`; the `conflict` phase is in `progress` after `rivals` | `turn.py` | events read the month's conflict log; no new phase |

## Sub-tasks

**Part A: wars and alliances (PL-M7b; can start at once)**

1. **Triggers** in `PlazaWorld`, from shown values and logged outcomes only:
   - `war_opened`: a war opened on the organisation this month (critical when it attacks a held plaza; `war_on_held_plaza`);
   - `plaza_changed_hands`: a contested plaza was taken by either side (major);
   - `truce_offered`: a rival offered a truce (major; the response is the truce decision through PL-M7b's action, the cautious first choice accepting it);
   - `war_exhaustion`: the player's side in a war has run short of cash for months, or its losses passed a shown band (major);
   - `alliance_offer` and `alliance_betrayed`: an alliance formed or offered; an ally broke it (minor, major).
2. **Effects:** existing PL-M8 effects only (morale, heat, press, control, loyalty, confidence, relation, cash), and PL-M7b's actions where a choice is a war decision (intensity, truce). If a choice must set a war's intensity, add one effect type `war_intensity` (valueless, template-only) through the registry, never a new hidden value. Every first choice is the cautious one (Reece's addition 2: no spending, no escalation, no new exposure); the existing test covers the new templates.
3. **Templates** (`plaza/data/events/conflict.yaml` or appended to `rivals.yaml`): outcomes only, no scenes (PL-0008 §4); every template passes the content-rules guard and the validator's text rules. Red-team: five bad drafts per new family (a depicted fight, weapons, an injury, a real name, a method) and good drafts for each template.
4. **Storyline:** the `rival_rise` war ending; the investigation storyline is unchanged.
5. **Texts:** field reports gain the month's war reports (fronts, plazas changed, losses as bands).
6. **Readings:** PL-M8's `tests/events_reference.py` with an aggressive player who opens a war (PL-M7b's reference war player), seeds 1-10, 10 years; within caps; the critical gap holds with the fourth crisis. Re-run the timing gate, golden snapshots and state cache once, with a CHANGELOG line.

**Part B: imports and the new products (after PL-M7c merges)**

7. Merge `main`; **import** events for PL-M7c's supply (a shipment of the new products arriving, lost or short) and **heroin and cocaine market** events (a first sale, a price move), as part A: triggers on PL-M7c's log lines, existing effects, templates, red-team coverage, readings, and timing, golden and state cache re-run once.

## Acceptance criteria

- [ ] War and alliance events fire from shown values and logged outcomes only; a war on a held plaza is critical and blocks Continue (API 409, CLI stop); every first choice is cautious (tests).
- [ ] The `rival_rise` storyline reaches its war ending (test).
- [ ] Every new template passes the guard and the validator; the red-team set grows and still passes (tests).
- [ ] (Part B) Import and product events, as above.
- [ ] Readings recorded and within caps; `make check-timing` alone; `make check`, `make e2e` and CI green; golden and state cache re-recorded with a CHANGELOG line.

## Questions for Reece (defaults first)

1. **Split.** *Default:* part A merges as `pl-m8b-done` when ready; part B becomes `PL-M8c` if PL-M7c is still open then. *Alternative:* one merge after both.
2. **Category.** *Default:* a new `conflict` category with minor, major and critical templates (sim-core needs all three per category). *Alternative:* append to `rivals`.
3. **Truce by event.** *Default:* a truce offer arrives as an event whose choices call PL-M7b's truce action; the cautious first choice accepts. *Alternative:* the event only reports; the War screen decides.
4. **Readings.** *Default:* readings and caps only, as PL-M8 question 13; PL-M10 sets a band.

## Decisions made

Reece approved this brief on 2026-12-09 and accepted every default:

1. **Split:** part A merges alone as `pl-m8b-done`. If PL-M7c is still open then, part B becomes `PL-M8c`.
2. **Category:** a new `conflict` category with minor, major and critical templates.
3. **Truce:** a truce offer arrives as an event whose choices use PL-M7b's truce action. The cautious first choice accepts.
4. **Readings:** readings and caps only. PL-M10 sets the bands.

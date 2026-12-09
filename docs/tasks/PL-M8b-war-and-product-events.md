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

### Part A, as built (2026-12-09)

5. **Two triggers for a plaza changing hands.** The brief's `plaza_changed_hands` is split into `war_plaza_won` and `war_plaza_lost`, so each has words that fit. Both are major, read from the war's `taken` list against the month's start.
6. **Four war effects, not one.** A truce answer and a cautious first choice both need effects, so there are four: `accept_truce` and `decline_truce` (PL-M7b's `answer_truce`), `escalate_war` (`set_war_intensity` one step up) and `calm_war` (`set_war_intensity` to pressure, then `set_war_spending` to 0). All are valueless and template-only, and they add no hidden value. The first three are major and critical only. They act on the event's war (`area` `war:<id>`). Once the war has ended or the offer has lapsed, they change nothing. The cautious-first test counts `escalate_war` and `decline_truce` as escalation.
7. **Minor templates.** sim-core asks every drawn trigger for a minor template, so each conflict template lists `[minor, major]`. The fixed strengths (0.5-0.6) make them major; in a minor event sim-core drops the major-only effects.
8. **A rival's war is read from the state.** PL-M7b's rival AI opens its December war without a report line (`rivals_ai._contest` drops `open_war`'s item). The first readings therefore showed no crisis at all, although the passive player lost plazas on 9 of 10 seeds. The crisis, `war_opened` and the `rival_war` ending now read new wars and new plazas from the conflict sub-state against the month's start. That is a shown value: the war page lists every war. `rivals_ai` is unchanged; follow-up 1.
9. **Alliances.** `alliance_formed` fires in the month an alliance of the organisation's begins. Under PL-M7b only the player proposes one, so it follows the player's own action. `alliance_betrayed` fires on a `Betrayal` of the organisation. PL-M7b's rivals never break an alliance, so it cannot fire yet. Both are unit-tested on built states.
10. **A truce offer names the war, not the rival** (`{item}`: "the war with ..."). The rival cooldown therefore never hides an offer the player must answer. Its first choice accepts (question 3). An unanswered offer is accepted at the next Continue, as an unanswered event takes choice A.
11. **War reports.** A month at war queues a field report. Its offline template gains the line "Wars: {wars}.": for each war, the fronts that moved, held and changed hands, and the organisation's losses as none, light (under `war_loss_bands[0]`, 10%), heavy (under 25%) or severe.
12. **Readings** (question 4: readings and caps only; seeds 1-10, 10 years, `tests.events_reference`; nobody answers an event):

    | Player | Events a year | Mean | Critical (seeds with one) | Most criticals in a year | Breaches | Conflict events shown |
    | --- | --- | --- | --- | --- | --- | --- |
    | cautious | 4.5-7.7 | 5.9 | 8 (7) | 1 | 0 | war_on_held_plaza 8, war_plaza_lost 2, war_exhaustion 1 |
    | aggressive | 8.3-11.4 | 9.9 | 27 (10) | 1 | 0 | war_on_held_plaza 25, war_exhaustion 1 |
    | warlord | 8.8-11.3 | 10.1 | 27 (9) | 1 | 0 | war_on_held_plaza 25, war_exhaustion 8, war_plaza_lost 1 |
    | passive | 4.5-7.2 | 5.6 | 18 (9) | 1 | 0 | war_on_held_plaza 18, war_plaza_lost 9, war_exhaustion 1 |

    The critical gap held with the fourth crisis: no two crises within `critical_gap_turns`. The `rival_war` ending came twice (cautious seed 2, warlord seed 8). `war_opened` (a claim), `war_plaza_won`, `truce_offered`, `alliance_formed` and `alliance_betrayed` did not appear, because no reference player claims under fire, wins a plaza, is offered a truce or allies. Unit tests cover each. The caps test (`test_events_caps.py`) adds warlord seed 1 and passive seed 1.
13. **Earlier targets unchanged with events off.** Seeds 1-3 at months 0, 11, 59 and 119 give the same sub-states (204 digests, all but `events` and `event_notes`) and balances as `main` at `cc47db1`. Golden snapshots (seeds 1-2) and the state cache were re-recorded after that, with a CHANGELOG line.
14. **Practice saves and the CLI test.**
    - `pt-heat` reaches its position on seed 2 with war events, and on seed 5 (the PL-M8 pin) no longer does. It is re-pinned `(2, 5, 1, 6)`, as PL-M7b re-pinned `pt-council`.
    - The CLI's 360-turn test now meets a critical war event and stops, as PL-M8's `advance` does, so it passes `--auto-events`.
15. **Timing.** `make check-timing` alone: year 30 reads a mean of 150 ms a month, max 185 ms.
16. **An inherited property failure (rule 3).** `tests/property/test_rivals.py::test_a_campaign_keeps_the_rivals_invariants` failed in a local `make check`. Hypothesis drew seed 126, with the player sending crew 1 to plaza 1 in January 2008. Rival 100 already claimed plaza 1, so the player's claim met it, and PL-M7b opened a war with both claims standing (its question 14). PL-M7a's invariant says no two organisations claim the same plaza. The failing case was replayed with a standalone script:

    | Code | Events | Result |
    | --- | --- | --- |
    | this branch | on | fails, month 24 |
    | this branch | off | fails, month 24 |
    | `main` `cc47db1` | on | fails, month 24 |
    | `main` `cc47db1` | off | fails, month 24 |
    | `89b30f6` (PL-M7b's merge, before PL-M8) | (no events) | fails, month 24 |

    It came with PL-M7b, and PL-M8b changes nothing in it. Which side is right is a design question about PL-M7b's claim-against-claim war, so it is not fixed here and not marked; follow-up 4. The test runs three random examples a run, so CI meets this case only by chance; it passed on CI before.
17. **Part B.** PL-M7c had not merged when part A was done, so part B becomes `PL-M8c` (question 1).

### Follow-ups

1. **PL-M7b's rival AI drops its war's report line.** The month's report never says that a rival opened a war on the organisation (`rivals_ai._contest`); only the event and the war page do. A small fix for PL-M7b's owner or PL-M10.
2. **Alliance events cannot fire under PL-M7b's rules.** Rivals never offer an alliance to the player or break one. If a later milestone adds either, the triggers are ready.
4. **PL-M7a's invariant against PL-M7b's claim-against-claim war** (decision 16): either the invariant allows two claims on a plaza fought over, or the player's claim waits for the war. That is a decision for Reece, made in PL-M10 or a PL-M7b fix.
3. **The crisis is frequent for an aggressive player:** 25 over 10 seeds, up to 6 in one game. PL-M10 may want a cooldown per rival or a strength rule, read against these numbers.

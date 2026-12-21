# PL-M18: the leader's life and succession (brief)

Dec 20, 2026 · drafted by the PL-M18 session from Reece's instructions of 2026-12-20; **approved by Reece on 2026-12-20: all twelve defaults accepted**

**Goal:** the leader becomes a person with a life the player manages. They have a public **persona** that their choices build, **stress** and burnout, monthly **energy** for personal attention, and **personal clean wealth** they spend and pass on. Their **family** (a partner, and children who appear only once they are adults) exists as relationships and pressure points. Rivals and the agency press on it, and the effects show only as outcomes in reports. No family member is ever shown harmed. **Adult heirs** can join the organisation and become candidates when the council chooses a successor. The leader can now die, of age or at very high personal heat with warnings first, and the council's succession (PL-0007 §5, built at PL-M6) gets its second caller. After December 2035 the player may continue in **dynasty mode**. PL-M17's owners gain a **temper**: each delegated owner is **cautious** (holds output back while the organisation's heat is raised) or **steady**, as the player sets. **Every v1 target keeps its verdict.**

**ADRs:** PL-0021 (new, written in sub-task 1: the leader's life, family, heirs and dynasty), PL-0007 (in full: succession by council), PL-0008 (in full: content rules, especially §4 "no harm to children"), PL-0011 (v1 questions 7 ironman, 8 capture, 9 leader death), PL-0017 (delegation; the temper is added to it), PL-0003 (the leader's account in the clean book), PL-0005 (personal heat), PL-0009 (streams, append-only); inherited: TST ADR-0005 (the LLM proposes), ADR-0007 and SC-0008 (hidden values), ADR-0013 (one stream per call site), ADR-0024 (turns past the campaign), SC-0022 (the 1.x promise). **Model:** PT `ptk/sim/founder/` and `ptk/sim/family/` (PT-M17 brief and its Decisions made; PT `@0bf57f6`), the closest port because PT already runs them on sim-core's people; TST `docs/formulas.md` §32 (stress, persona), §45 (family, heirs, succession) and §52 (dynasty), and TST briefs M24, M26 and M36. **Design:** spec §2.2-§2.5; v2 design pack §2 (PL-M18 row), §4 ("The leader (§2)") and §6 question 6 ("Family"). **Core:** sim-core **v1.0.0**, as pinned; no upgrade (see question 1). **Depends on:** PL-M17 (`pl-m17-done`), merged; `main` at `b501301` (Plaza v1.0.1). **Lane:** C, beside PL-M11 (research tree) and PL-M16 (influence and corruption).

## Finding: sim-core v1.0.0 has no founder or family modules

This is the same finding PL-M17 made for automation (PL-0017 §1). The pack's PL-0017 says Plaza "adopts sim-core's automation, founder and family modules (lifted in 0.6)". No release holds them. SC-0019, SC-0020 and SC-0021 moved the lift from 0.5 to 0.6 to 0.7, and then to "the next minor release, with Plaza's PL-M17/M18 as its second caller" (SC-0021 decision 6). v1.0.0's CHANGELOG lists "the automation, founder and family lift" under *Not in this release*. v1.1.0 lifted conversations instead, and `main` (`e7bac39`) has no branch carrying the lift. PT's packages (`founder/` 2,533 lines, `family/` 1,531 lines) and TST's (`founder/` 3,514, `family/` 3,060, `dynasty/` 1,083) stay game-side and have diverged.

**What v1.0.0 does offer, and this brief uses:**

| sim-core v1.0.0 | What it gives PL-M18 | Plaza already uses it in |
| --- | --- | --- |
| `simcore.people`: `Person.strain`, `strain_delta`, burnout (`burnout_at`, `burnout_exit`, `burnout_capacity`), `birth_turn`, growth and reveal | the leader's **stress** is their sim-core strain, which already starts at `strain.founder_start` 20 and moves monthly; adult heirs grow and are revealed like any member | members (PL-M1a), the leader's work share (PL-M10c) |
| `simcore.governance`: `Body`, `succeed`, `remove_leader` | succession by council with heirs as candidates | `council.leader_lost` (PL-M6, PL-M5b) |
| `simcore.kernel.ledger` | the leader's personal flows as balanced clean-book entries | `pay_leader`, `pay_back` (PL-M4) |
| `simcore.kernel.calendar` (negative and late turns, TST ADR-0024) | turns past December 2035 | the calendar |
| `simcore_llm` and the inbox render | family and succession lines through PL-M8's text pipeline, with templates | events, digest |

**Not in sim-core:** persona, the leader's energy and life sources, family, heirs, the estate, mortality and dynasty. Question 1 asks where they live. This brief is written to the **default**: Plaza builds them in two self-contained packages, `plaza/sim/leader/` and `plaza/sim/family/`, on v1.0.0. Port headers name PT's and TST's files. The generic parts (persona traits, the bond rule, mortality, the estate's order of payment) are kept free of game nouns, so that a sim-core session can lift them later with PT and Plaza as two real callers.

## Out of scope

- Upbringing: education choices, children's milestones, mentoring minors (TST §45.3, PT's `school`/`law_school`). Children are not played until they are adults (question 6).
- Divorce settlements as a legal process, gifts, trusts and estate tax (TST §45.6, PT's `estate.py`). Plaza's leader holds criminal wealth: the estate is the leader's account passing on (sub-task 9), nothing more.
- A foundation, lobbying for influence, bar or political office, investing and a family office (TST §32.3, §32.5, M26; PT's `influence.py`, `foundation.py`). Influence is PL-M16's. Moving wealth into lawful businesses is PL-M19's (the legitimacy exit).
- A campaign score, Hall of Fame or legacy number: Plaza has none yet, and spec §3's score is not this milestone's. Dynasty mode records generations (sub-task 12) for a later score.
- Rivals' leaders ageing and dying, and rival dynasties (TST `dynasty/rivals.py`).
- An adviser seat for a former leader (TST M36, PT's `adviser.py`): Plaza's leader leaves by death, capture or deposition, and a deposed leader already plays on as a holder (PL-M6).
- Research, influence and corruption: PL-M11 and PL-M16, running now. This milestone does not edit their packages, data files or balance sections (see "Lanes").
- Any retuning of an existing v1 key. PL-M18 adds `leader.*`, `family.*`, `dynasty.*` and `automation.temper.*` keys and its own data files only (rule 6 by analogy).
- No stubs for any of these.

## Content rules for this milestone (PL-0008, in full; question 6's answer)

Every new data file, comment, prompt, template, test name and screen string is under the guard. In addition:

1. **Family members are generated**, never real, and never members of a real organisation or government (PL-0008 §3).
2. **No family member is ever shown harmed.** No event, outcome, log line, template, prompt or LLM draft reports any harm, threat or arrest that befalls a family member. **Pressure** on the family is reported only as its effect on the leader and the organisation: the leader's stress, the partner's relationship, money spent on protection, a seized share of the leader's account, a council member's confidence. Examples of permitted lines: "Rivals pressed the leader through their family: stress rose", "The agency traced accounts held in the family's name; part of the leader's account was seized".
3. **Children appear only as adult heirs.** A child under `family.adult_age` (default 21) is an engine record only (birth month, hidden potential). No view, API field, screen, event, inbox line, prompt or LLM draft names, counts or mentions them. A child first appears in the month they come of age, as an adult heir. Pressure never refers to children, at any age, before or after.
4. **The leader's death** is an outcome in one line ("The leader died."), never a scene, with a cause category (age, health, conflict) and no detail. A death at high personal heat is always signposted by warnings first (PL-0011 question 9).
5. **The guard gains rules** (`tools/content_rules/terms.yaml`, listed for Reece's review): family nouns (partner, wife, husband, son, daughter, child, children, family, heir) within a short span of harm, threat or abduction words; and any word for a minor in a template, prompt or data file under `plaza/data/family*` or `plaza/data/events/` (the content rule above). The LLM validator rejects any draft that mentions a family member with such a word.
6. Every number is a balance-tuned fiction (A). The milestone's data review is Reece's manual check.

## Lanes: PL-M11 and PL-M16 run at the same time

PL-M18 stays out of their code. It writes only:

- **its own new files:** `plaza/sim/leader/`, `plaza/sim/family/`, `plaza/sim/dynasty.py`, `plaza/data/leader.yaml`, `plaza/data/family.yaml`, their API routes, screens, tests and migration;
- **its own new sections** in `balance.yaml` (`leader`, `family`, `dynasty`) and `automation.temper`;
- **additive registrations** in shared files: a sub-state in `state.py`, phases in `turn.py`, stream rows in `streams.py`, accounts appended to `accounts.yaml`, event kinds in the events catalog, routers in `api/app.py`, routes in the front end, rules in `terms.yaml`, rows in `docs/data-dictionary.md`, `docs/adr/README.md`, `docs/tasks/README.md` and `CHANGELOG.md`;
- **narrow edits to merged systems** (PL-M6's `leader_lost`, PL-M5b's capture path, PL-M17's production rule, PL-M13's year range), each listed in its sub-task.

Whichever lane merges second renumbers its migration onto the first, re-records its own golden snapshots and state cache, and keeps both sides' CHANGELOG lines. **Stream ids** (question 9): PL-M18 takes **50-52** from a lane-C block 50-59, as PT's lanes did, so that the three lanes cannot collide on 43. A file conflict in PL-M11's or PL-M16's own code is a stop, not a fix.

## Sub-tasks (commit after each)

### Part 1: model and data

1. **ADR PL-0021 and the brief's decisions.**
   - Write `docs/adr/PL-0021-leader-life-and-succession.md`. It records the finding, question 1's answer, the persona, stress and energy, the leader's wealth, the family and its content rules, heirs, death, succession and dynasty. It is a new file outside the pack's hashed set, as PL-0017 is. Add a row to `docs/adr/README.md`.
   - Add the temper to PL-0017 as an amendment section (it is not a hashed file).
   - Streams 50 `leader_life`, 51 `family` and 52 `dynasty` are recorded in PL-0021 (PL-0009 is hashed, as PL-M17 decision 11 found), added to `OWN_ROWS`, and their call sites are added to `test_rng_call_sites.py` and `test_streams.py`.
2. **Data.**
   - `plaza/data/leader.yaml`: the four persona traits (question 3) with labels, sources (action or outcome kind, points, yearly cap) and effects (threshold, target key, size); lifestyle levels (question 4) with monthly cost, stress and personal-heat terms; protection levels with cost and effects.
   - `plaza/data/family.yaml`: the family settings for New game (none, partner, partner and children), relation kinds, life-event kinds and their template keys.
   - `balance.yaml` gains `leader` (energy per month, costs, stress sources and their caps, burnout effects, mortality from age, risk death and its warning), `family` (meeting and birth rates, `adult_age`, bond rule, separation, pressure terms, heir rules) and `dynasty` (end year, mortality multiplier). Each key has a comment giving its unit and intent.
   - `accounts.yaml` gains, appended, clean-book accounts: `C5600_leader_lifestyle` (cost), `C5610_family_protection` (cost), `C5620_separation` (cost) and `C3100_estate_out` (equity: the estate leaves the game, sub-task 9).
   - Pydantic validation through `DataRegistry` checks every source kind exists, effects name known keys, thresholds lie in 0-100, and rates are shares.
   - The content-rules guard runs over the new files. Any term it needs is listed for Reece.
3. **State, save and schema.**
   - A new sub-state `leader` (`plaza/sim/leader/state.py`): one `LeaderLife` per person the player has played (person id, traits, their recent causes, energy used, lifestyle, protection, burnout months, warning state, `since_turn`, `until_turn`, how the term ended).
   - A new sub-state `family` (`plaza/sim/family/state.py`): the setting, the head, the relationship (0-100), family time, low months, each member (person id, relation, member index, parent ids, joined the organisation turn, `came_of_age_turn`, left turn) and notes. Family members are sim-core `Person`s with no employment until an adult heir joins; minors carry no shown record.
   - A `generations` record (person id, from turn, to turn, how it ended: death, capture, deposition, campaign end) for dynasty mode.
   - The campaign length (`standard` or `dynasty`) in `SaveInfo`, derived for old saves as `standard`.
   - Alembic migration `0020_leader_life` (renumbered onto PL-M11's or PL-M16's migration if either merges first). `docs/data-dictionary.md` is updated.
   - **Equivalence check before any re-record** (PL-M7a's precedent), on seeds 1-3, 120 months, `main` against the branch, with every PL-M18 source switched off by a test-only switch: every month's sub-state digests (all but `leader` and `family`), the ledger balances and the log are identical. This proves the plumbing moves nothing; sub-task 14 then measures what the rules move.

### Part 2: the engine

4. **Persona** (TST §32.4, PT's `persona.py`; question 3).
   - Four public traits, 0-100, each starting at `start` 20 and drifting 2 a month back toward it. At New game the player picks a **lean**, one trait starting at 40.
   - Sources are the player's own choices and the organisation's outcomes (for example: cutting members' pay or expelling raises Feared; generous tribute or paying arrears raises Respected; lavish living, laundering above plausible or an all-out war raises Reckless; tight cells and a modest lifestyle raise Discreet). A source has a yearly cap.
   - Effects apply at 60 or above and act on existing terms through registered hooks, never by editing their formulas: council confidence a month, members' desertion, personal heat gain, rivals' choice of the organisation as a target.
   - A top trait shows in words once it leads the next by 5. Traits and their causes are public, with Explain.
   - **Tests:** drift, caps, thresholds; a persona at start changes nothing until a trait reaches 60.
5. **Stress and burnout** (spec §2.3; TST §32.1; question 2).
   - Stress is the leader's sim-core strain. PL-M18 adds the leader's own monthly sources on top of sim-core's step: energy used above `leader.comfort_share`; personal heat above raised, per band; an open case against the leader past investigation; an active war; weight-averaged council confidence below 30; each critical event answered. It also adds the reliefs: family time, lifestyle, and a quiet month.
   - Burnout keeps sim-core's thresholds (80 in, 40 out). While burnt out, the leader's energy budget falls by `leader.burnout_energy_bp`, and their work share is scaled in `custody.leader_share`'s pattern.
   - A burnout gives the player a choice event (TST M24 decision 5, in Plaza's terms): rest a month (energy 0 now), hand more to owners (a link to the Automation screen), or push on (stress +5, Reckless +4).
   - **Tests:** each source and relief; burnout entry and exit; the event's answers.
6. **Energy** (spec §2.2; question 2).
   - The leader has `leader.energy_per_month` (60), reset each month on Plaza's own record (not sim-core hiring's founder energy, so no hiring action is refused).
   - It is spent on personal attention: lobbying sit-downs (PL-M6), family time (0-20, default 10), bringing an heir into the organisation, and going to ground at a warning. A refused action names the energy it needs.
   - **Test:** no action any v1 balance player takes is refused for energy (a list of each player's action kinds, run over seeds 1-3).
7. **The leader's personal clean wealth** (PL-0003; spec §2.3).
   - The leader's account (`C1300_leader_account`) stays where PL-M4 put it. Pay in (`pay_leader`) and pay back (`pay_back`) are unchanged.
   - **Lifestyle** (modest, comfortable, lavish; default comfortable, question 4): a monthly cost from the account (debit `C5600_leader_lifestyle`). It relieves stress and moves Reckless or Discreet. Conspicuous wealth already raises personal heat through PL-M5a's account mark, unchanged.
   - **Protection** (none, some, full; default none): a monthly cost from the account (debit `C5610_family_protection`). It halves family pressure's effects (sub-task 8) and lowers the risk-death chance (sub-task 10).
   - A cost the account cannot meet steps the level down and logs it. The account never goes negative.
   - **Property test (Hypothesis):** every PL-M18 entry balances within the clean book, and none touches the dirty book.
8. **The family** (spec §2.4; question 6; PT's `family/`, cut to adults).
   - **Setup:** New game's family setting (none, the default; partner; partner and children, with 1-4 children aged 0 to (leader's age − 18)). The partner is a generated adult.
   - **Life:** with no partner, from age 24 to 45 and stress under 60, a partner arrives at `family.meet_rate` a year. Children arrive at `family.birth_rate` a year while the partner is under 45, at most 4, as engine records only.
   - **The bond:** relationship Δ = 2 × (family time − 8) / 8, clamped to ±2, −3 in a burnout month, and minus pressure. Below 15 for 6 months, the partner leaves: an outcome line, and `family.separation_share` of the leader's account goes to `C5620_separation`.
   - **Pressure points** (question 7):
     - **Rivals**, in a war against the organisation, press through the family each month with chance `family.rival_pressure_bp`. Effects: stress +, relationship −, and the plaza holders' confidence − if the leader is seen as exposed.
     - **The agency**, while a case against the leader is past investigation, traces family accounts: a share of the leader's account is seized (PL-M4's seizure hook, `plaza.sim.seizure`, posting to `C5500_losses` with a court record).
     - Protection halves both. Every pressure is reported as its effect only (content rule 2).
   - With the setting "none", the family phase reads nothing, draws nothing and writes nothing (test).
9. **Heirs and the estate** (TST §45.4-45.5, PT's `succession.py`, in Plaza's terms; question 8).
   - **Coming of age.** In the month a child reaches `family.adult_age`, they appear as an **adult heir**, with revealed ranges like any recruit and a hidden potential. A minor never appears (content rule 3).
   - **Joining.** The player may bring an adult heir into the organisation (`bring_in_heir`, `leader.energy.bring_in` energy). They join at the entry rank and grow, are paid and are revealed like any member. An heir who is not brought in within `family.own_way_months` goes their own way, which is an outcome line.
   - **Nepotism:** promoting an heir whose shown fit is below the median of those passed over costs plaza holders `family.nepotism_shock` confidence.
   - **Readiness** (shown as a band: not ready, developing, ready, strong) comes from the heir's shown leadership, rank, months in the organisation and the holders' confidence in the leader.
   - **The estate.** When the leader's term ends by death, the leader's account passes to the successor if the successor is their heir, and otherwise leaves the game (debit `C3100_estate_out`). On capture it stays the captured leader's, as now.
10. **Death** (PL-0011 question 9; TST §52 mortality; question 5).
    - **Of age:** each January from `leader.mortality_from_age` (70), the leader dies with the life-table chance × `leader.mortality_mult`, scaled by stress (0.85-1.25) and by family time (down to 0.9). Drawn on `leader_life`, key `(person_id, year)`.
    - **At very high personal heat:** while the leader's personal heat is in the top band **and** the organisation is in a war, a **warning** comes first: a critical event, "The leader is exposed", with answers to go to ground (energy, and the work share falls for 3 months), raise protection, or carry on. Only from the second consecutive warning month, and only if the player carried on, may the leader die, at `leader.risk_death_bp`, on `leader_life` key `(person_id, turn)`.
    - The chance and draw are hidden. The warning is shown.
    - `agency_views.DEATH_NOTE` ("Leader death: not in v1") is replaced by the shown warning state.
11. **Succession with heirs** (PL-0007 §5; PL-M6 sub-task 8).
    - `leader_lost(state, data, "death")` gets its caller (sub-task 10). Capture keeps PL-M5b's path.
    - **Candidates:** the seated holders, as now, **plus** every adult heir who is an active member at `council.holder_min_rank` or above.
    - **Rating:** PL-M6's `succession_rating` (shown leadership plus confidence × weight), plus, for an heir, `family.heir_bonus` × the late leader's standing ((weight-averaged confidence − 50) / 50, so a respected leader's heir is favoured and a despised one's is not).
    - The council chooses with sim-core's `succeed`, as now. The player plays the successor, as now.
    - If the successor is an heir, the family continues under them: they become the family's head, the partner relation is kept as "the late leader's partner", and the heir's persona starts at `start + 0.25 × (parent − start)` (TST §45.5). Otherwise the family stays with the late leader's record and leaves play (PT-M17 decision 9).
    - With no candidate: PL-M6's `no_successor` game over, unchanged.
    - **Tests:** every branch: heir chosen, holder chosen over a weak heir, heir below rank not eligible, no candidate.
12. **Dynasty mode after 2035** (TST §52; question 10).
    - At the end of December 2035 a standard save waits at **campaign end**. Every action is refused with a domain error until the player chooses **End** (status `campaign_complete`, as now) or **Continue as a dynasty**, which sets the length to `dynasty` and the last turn to December 2065 (720 turns). The player may also choose dynasty length at New game or at any time before the end.
    - Every rule past 2035 is gated on the year, not on the mode, so nothing before January 2036 can move (test).
    - PL-M13's seeded cycles and the price walk continue past 2035, on their own streams and keys (`policy` `(year,)`, `price` `(market, product)`), with no change to their keys or values. Ages, mortality and succession continue.
    - A `generations` line is written at each change of leader and at the end.
    - Holiday's interruption 1 (game over) also stops at campaign end.
13. **The owner's temper** (PL-M17 follow-up 3; question 11).
    - Each delegated **owner** has a temper, **steady** (the default) or **cautious**, set by the player on the Automation screen. It is stored per owner in the `automation` sub-state and applies to every area that owner holds.
    - **Cautious** changes only the production area's right course while the organisation's heat is at raised or worse (the shown band): each site's plan steps **down** one step and never up, the last import is not repeated, and no upgrade is proposed. The month's mistake is to hold every plan where it is.
    - **Steady** is PL-M17's rule, unchanged. With every owner steady, PL-M17's results are identical (test, and T-M17-1 to T-M17-5 read the same).
    - The temper reads only a shown value (the heat band), so PL-0017 §5 holds.
    - **Tests:** a cautious owner never steps a plan up at raised heat, over seeded trials; at low heat, cautious and steady make the same moves.

### Part 3: what the player sees

14. **API and CLI.**
    - `GET /api/saves/{slug}/leader`: name, age, stress with its causes and Explain, burnout state, energy used and left, the persona's four traits with causes and words, lifestyle, protection, the account balance and its month's flows, the warning state, generations.
    - `GET /api/saves/{slug}/family`: the setting, the partner and relationship with its trend and Explain, adult heirs with revealed ranges and readiness band, outcome lines. **Never** a minor, a potential, a hidden trait, a mortality chance or a draw.
    - Actions through `POST /actions`: `set_lifestyle`, `set_protection`, `set_family_time`, `bring_in_heir`, `continue_dynasty`, `end_campaign`, `set_owner_temper`.
    - CLI: `plaza leader --save S`, `plaza family --save S`; `plaza advance` stops at campaign end with the choice named.
    - The OpenAPI document and the client are regenerated (`pnpm gen:api`).
15. **Screens** (spec §17), dark shell, TanStack tables, keyboard reachable.
    - **Leader:** stress gauge with causes, energy, persona traits with causes, lifestyle and protection pickers, the account, warnings.
    - **Family:** the partner and relationship, family time, adult heirs (bring in, readiness band, fit), outcome lines.
    - **Council:** the succession panel lists the candidates the council would weigh now, heirs marked, with shown ratings.
    - **Automation:** a Temper column (steady or cautious) per owner.
    - **Campaign end:** End or Continue as a dynasty.
    - New Game: the persona lean and the family setting.
16. **Text.** New event kinds and inbox lines (persona words, burnout, warnings, life events, pressure outcomes, a coming of age, a succession, campaign end), each with an offline template, PL-M8's LLM path where the kind is a text kind, and the validator's new family rule. **Hidden-value test:** no potential, hidden trait, mortality or risk chance, pressure draw or minor's record appears in an API response, a view, a prompt or a template's facts.

### Part 4: balance, guards and merge

17. **v1 targets hold** (question 12).
    - PL-M10's calibration runner (`make calibrate`, seeds 1-40, events off and on) runs on `main` and on the branch, in separate worktrees or as nightly dispatches (TST rule 7).
    - Every v1 target **keeps its verdict**: a met target stays met, and a known miss is no worse than its bounded reading. `docs/balance-targets.md` gains "Moved at PL-M18", one row per target with before and after readings.
    - Readings may move: the leader's stress, persona and death now act in every game. A verdict that changes is a defect in PL-M18, fixed with PL-M18's own keys (rule 1 by analogy) and recorded with before and after values, or else a stop.
    - Golden snapshots and the state cache are re-recorded once, after the check, with the reason in the CHANGELOG.
18. **PL-M18's own targets** (question 12), read on seeds 1-40:
    - **T-M18-1, nothing breaks without a family:** with the setting "none" the family phase draws nothing (a test, not a reading).
    - **T-M18-2, family time matters:** with default family time the partner's relationship stays above 50 to December 2016 on at least 32 of 40; with family time 0 and a burnout the partner leaves on at least 24 of 40.
    - **T-M18-3, stress bites the reckless:** the aggressive strategy burns out at least once by December 2016 on at least 16 of 40; the cautious strategy on at most 8 of 40.
    - **T-M18-4, heirs succeed:** in 40 dynasty runs to 2065 with partner and children, an heir succeeds at least once (reading only; band for PL-M20).
    - **T-M18-5, the temper:** `delegator/cautious` against `delegator`: months with heat raised or worse and median revenue to date (readings only; PL-M17's T-M17-1 miss stays PL-M20's).
    - **T-M18-6, dynasty runs:** seeds 1-10 reach December 2065 in the nightly dynasty test (or end by a recorded game over).
    - New balance players: `cautious/family` (partner and children, default time, brings in the first adult heir) and `delegator/cautious`.
19. **Practice save, e2e and timing.**
    - Practice save `pt-family`: partner and children, played to the first heir's coming of age. Its seed is pinned by `docs/playtest.md`'s procedure.
    - Playwright tests: (a) New game with a lean and a family, then Leader and Family screens render; (b) set lifestyle and protection, Continue, and the account moves; (c) an heir comes of age and is brought in; (d) campaign end offers dynasty, and Continue works into 2036; (e) set an owner cautious on `pt-auto`.
    - `make check-timing` alone: year-30 months stay under **500 ms**, before and after recorded. A year-60 reading is printed for dynasty mode.
20. **Close and merge.**
    - CHANGELOG, data dictionary, `docs/tasks/README.md` row, and this brief's Decisions made.
    - `make check` and `make e2e` pass. CI's `check`, `e2e` and `determinism` are green on a branch up to date with `main`.
    - Merge with a merge commit ending `Milestone-Tag: pl-m18-done`, and confirm the tag.

## Acceptance criteria

- [ ] The leader has a persona with a lean, stress with causes, burnout with its choice event, energy, a lifestyle and protection paid from their account; each has tests.
- [ ] Every PL-M18 entry balances in the clean book and never touches the dirty book (Hypothesis property).
- [ ] The family exists as relationships and pressure points shown only as outcomes. No family member is ever shown harmed. Minors appear nowhere: content-rules guard rules, a validator rule, and a test over every new template and 60 seeded months of family lines.
- [ ] Adult heirs can join the organisation and are candidates in the council's succession; every succession branch is tested.
- [ ] The leader can die of age, or at very high personal heat only after a shown warning; death calls `leader_lost`. Hidden chances and draws never reach the API or a prompt (hidden-value test).
- [ ] At December 2035 the player can end or continue in dynasty mode to December 2065; nothing before 2036 depends on the mode (test).
- [ ] Each owner is cautious or steady; with every owner steady, PL-M17's results are identical; a cautious owner never raises a plan at raised heat.
- [ ] Every v1 target keeps its verdict on seeds 1-40 ("Moved at PL-M18"). T-M18-2 and T-M18-3 are met or carried with a recorded decision.
- [ ] Year-30 months stay under 500 ms.
- [ ] ADR PL-0021 is written; streams 50-52 are in `OWN_ROWS` and PL-0021. The content-rules guard passes, and new terms are listed for Reece.
- [ ] `make check`, `make e2e`, and CI `check`, `e2e` and `determinism` are green. Merged with `Milestone-Tag: pl-m18-done`.

## Manual check (Reece)

1. New game with the Fixer, a Discreet lean and a partner and children. Play five years: read the Leader screen's causes and the Family screen.
2. Set family time to 0 and lifestyle to lavish for a year; watch stress, the relationship and personal heat.
3. Load `pt-family`, bring in the heir, and read the council's succession panel.
4. Read every new template and data file for the content rules (rule 6).
5. On `pt-auto`, set the production owner cautious and take a Holiday through a raised-heat spell.

## Questions for Reece (each with a proposed default)

1. **sim-core v1.0.0 has no founder or family modules** (the finding). *Default:* build PL-M18 on v1.0.0 in `plaza/sim/leader/` and `plaza/sim/family/`, using sim-core's strain, burnout, governance and calendar; port headers name PT's and TST's files; PL-0021 records it; a sim-core lift with PT and Plaza as callers is a follow-up, as PL-0017 left automation. *Alternative:* pause until a sim-core session releases the lift as an additive 1.2.0, then move the pin as sub-task 0.
2. **Stress and energy.** *Default:* stress is the leader's sim-core strain plus Plaza's leader sources (sub-task 5); energy is Plaza's own record of 60 a month, spent only on personal attention (sit-downs, family time, an heir, going to ground), so no v1 player's action is refused. *Alternative:* TST's founder energy through sim-core hiring, which would charge recruitment actions and move v1 results.
3. **Persona.** *Default:* four public traits, **Feared**, **Respected**, **Reckless** and **Discreet** (TST's Ruthless, Beloved and Reckless, with Discreet in place of Visionary for an organisation that lives by staying unseen), built by choices and outcomes, with effects at 60; the player picks a lean (one trait at 40) at New game. *Alternative:* TST's four names, or no lean.
4. **Lifestyle and protection.** *Default:* three levels each, paid monthly from the leader's account; lifestyle defaults to comfortable and protection to none. *Alternative:* lifestyle only, with protection left to PL-M16's security reach.
5. **Leader death.** *Default:* in, as PL-0011 question 9 accepted: of age from 70 (TST's life table × 0.7), and at very high personal heat during a war only after a shown warning month the player ignored. *Alternative:* of age only, with risk death left to a later milestone.
6. **Family and children** (pack question 6, as Reece wrote it). *Default:* the family setting at New game is **none** by default (TST and PT precedent: no records, no draws); minors are engine records only and never appear anywhere; an heir appears at **21**; pressure is reported only as effects on the leader and the organisation, never on a named family member and never on a child. *Alternative:* a partner by default, or adulthood at 18.
7. **Pressure points.** *Default:* rivals press only during a war against the organisation (stress, relationship, holders' confidence); the agency traces family accounts only while a case against the leader is past investigation (a share of the leader's account seized); protection halves both. *Alternative:* rivals' pressure at any time, scaled by their aggression.
8. **Heirs in succession.** *Default:* an adult heir is a candidate once they are an active member at holder rank (lieutenant), with `heir_bonus` scaled by the late leader's standing; the council still chooses. The estate passes to an heir successor and otherwise leaves the game. *Alternative:* an heir of any rank may stand, or the leader names a designated heir whom the council confirms by vote.
9. **Stream ids with three lanes running.** *Default:* PL-M18 takes 50 `leader_life`, 51 `family` and 52 `dynasty` from a lane-C block 50-59, leaving 43-49 to the other lanes, so that no two lanes take 43. *Alternative:* the next free id at merge, renumbered by the second lane to merge.
10. **Dynasty mode.** *Default:* TST's model: a choice at December 2035 (or earlier, or at New game) to continue to December 2065; rules gated on year; PL-M13's seeded cycles and the price walk continue past 2035 on their existing streams; no score yet. *Alternative:* an open-ended continuation with no end date.
11. **The owner's temper.** *Default:* per owner, steady by default; cautious acts only on production's right course while the organisation's heat band is raised or worse (plans step down, imports not repeated, no upgrades). *Alternative:* cautious also lowers logistics' route-rating guardrail by one at raised heat.
12. **Targets.** *Default:* every v1 target keeps its verdict (readings may move, sub-task 17); bands for T-M18-2 and T-M18-3 as written; T-M18-4 to T-M18-6 printed for PL-M20. *Alternative:* require identical v1 readings, which would put the leader's life behind a switch that is off in every v1 player.

## Notes for the session

- Never write to sim-core, TST or PT. Their code is read in separate clones and ported with headers (CLAUDE.md §4).
- Stay out of PL-M11's and PL-M16's packages, data files and balance sections. A conflict there is a stop.
- Long runs (calibration, nightly, dynasty runs) are dispatched to the nightly workflow on the branch, with output written to files.
- Commit as `Claude <noreply@anthropic.com>` on `claude/tender-pasteur-bk2gfr`.

## Decisions made

Reece approved the brief on 2026-12-20 with all twelve defaults.

1. **No stream 52.** Dynasty mode draws nothing of its own: PL-M13's cycles and the price walk run on past 2035 on their existing streams, and mortality and risk draw on `leader_life` (50). PL-M18 uses streams 50 `leader_life` and 51 `family`; 52 stays free in lane C's block, recorded in PL-0021.
2. **Burnout and the warning are shown state, not director events.** The Leader screen shows a burnout (rest, hand to owners, push on) and a warning (go to ground) as alerts with their actions; the inbox carries one outcome line for each. Neither waits as a critical event, so Holiday and the v1 players are not stopped by them.
3. **Campaign length** lives in `Leader.length` and `last_turn` and in `SaveInfo.campaign_turns` (360, or 720 in dynasty mode); `plaza.sim.state.last_turn` reads the save info. The save info is now written after an immediate action too (`state_io.write_save_info`), so a dynasty chosen between months persists.
4. **Persona effects** act on three things only: the seated holders' confidence, control of held plazas and the leader's own heat (leader.yaml `effects`). Nothing else reads a trait.
5. **Owner tempers** are stored in the `automation` sub-state (`tempers`, steady not stored) added to the `automation` record by migration 0021 (renumbered onto PL-M16's 0020, which merged first); with every owner steady PL-M17's results are identical (the delegator's digests were compared).
6. **Seizure of the leader's account** is a new seizure kind, `leader_account`, used by the agency's family trace (a share of the account, clean book only).
7. **"Past investigation"** (the case stress source and the agency's trace) means a case against the leader at stage `action` or later, discovered by the player, and naming the leader (or the leader held).
8. **World cycles to 2065.** `world_cycles.yaml` `last_year` is 2065 (was 2035). Every year to 2035 draws as before (the generator's draws are per year and in year order); `tests/unit/test_world_cycles.py` compares its recorded calendar on entries to December 2035, and the balance readings count world events only to the campaign's last month.
9. **`LeaderLifeOut`.** The Leader screen's schema is `LeaderLifeOut`, as `LeaderOut` is already org_routes' leader summary.
10. **The succession panel** has its own endpoint, `GET /api/saves/{slug}/succession`: the council's candidates and their ratings (shown values: the succession rating plus any heir bonus), best first, under the Council screen's seats.
11. **A death's succession is not a capture.** In the balance readings a successor chosen or not found in the month the leader died does not count as a capture.
12. **Content rules:** a new guard rule `family-harm` (`tools/content_rules/terms.yaml`, clause 4) and a validator rule `draft-family-harm` (`plaza/events/draft_rules.yaml`), each with red-team fixture lines. **Both are new terms for Reece's review.** Two lines of this brief were reworded to pass the guard; no rule was weakened.
13. **The v1 window, golden snapshots and the state cache are re-recorded.** The leader's life acts in every game from January 2006 (stress, persona, mortality draws, the new `leader` and `family` sub-states), so the digests of PL-M13's v1 window move by design, as question 12's default accepted ("readings may move"). The equivalence check confirms that nothing else moved: with the leader's life switched off (`tests/support.leader_disabled`), `main` and this branch give identical JSON digests on aggressive and warlord (events on) and delegator, seeds 1-3, 120 months.
14. **T-M18-3 is carried as a miss, owned by PL-M20, and counts only a burnout begun in office.**
    - **The measure.** The first full calibration read aggressive 12/40, cautious 1/40. Tracing the seeds showed that most of those were successors: after a capture, the council's choice had been burnt out since earlier months as an ordinary member (seed 4: the leader captured in month 76, the successor burnt out since month 43). The Leader screen shows such a successor as burnt out, as it should, but the target asks whether the strategy burns its leader out. The reader (`readings._in_office`) now counts a burnout only if it began in the leader's own term. On that measure aggressive reads **2/40** (seeds 21 and 22) and cautious **0/40**; the cautious half is met.
    - **Tuning tried.** sim-core's strain recovers 8 points a month at comfort, and the brief's sources rarely hold for long in any v1 player: over seeds 1-40 the aggressive player has a case against the leader in a median 8 months of 132, a war in 3 on average, and personal heat raised or worse in a median 0. With case 10, war 6, critical event 8 and 4 points a heat band (from 6, 4, 5 and 3), a full calibration on seeds 1-40 gave identical readings everywhere, T-M18-3 included: a case month at 10 against a recovery of 8 adds 2 points a month, and seed 5's leader peaked at 38 in a ten-month case. Reaching 80 within a case of typical length (about eight months) would need a case worth about 18 points a month. The keys keep the brief's values.
    - **Why stop there.** Closing the gap needs a source the brief does not list (the organisation's heat on the leader's stress, or sustained energy use by the player), or a slower recovery in `balance.strain`, which is PL-M10c's key and is shared by every member. Both are design questions for Reece and PL-M20.
15. **The family player promotes its heirs.** `CautiousFamily` (and `DynastyFamily`) brings in each adult heir and promotes each heir in the organisation one rank each January until holder rank, where the council can choose them, as a player who wants a dynasty would. Without promotion no heir succeeded on seed 1.
16. **Turn time** (`make check-timing`, alone, this machine): year 30 on `main` b501301 mean 93 ms, max 134 ms; on the branch mean 93 ms, max 123 ms (with five areas automated 103/138 and 105/132). **Year 60**, a reading for dynasty mode (the timing load on seed 7 with the dynasty chosen at New game, played to December 2064 in the pure sim and then twelve months through the save, fastest of three): mean 91 ms, max 132 ms. The world calendar to 2065 adds no measurable cost.
17. **Dynasty readings (T-M18-4 and T-M18-6),** `DynastyFamily` seeds 1-40 to December 2065: 24 reach December 2065; 16 end by a recorded game over (13 with no successor, 11 of them after the leader had died, and 3 with the leader captured); an heir succeeds in 5 runs (seeds 3, 10, 18, 37 and 40), so T-M18-4 reads as met. The nightly test asserts T-M18-6 on seeds 1-10 (all ten pass: seven reach 2065; seeds 2, 7 and 8 end with no successor). That the leader's death ends over a quarter of the cautious dynasties for want of a successor is a reading for PL-M20.

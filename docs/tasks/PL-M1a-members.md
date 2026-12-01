# PL-M1a: Members (brief)

Dec 1, 2026 · drafted by the PL-M1a session; **approved by Reece with one change (2026-12-01)**

**Goal:** the organisation has people. A new game starts with the leader and a small crew, each a `simcore.people` person with Plaza's roles, ranks and attributes held as data. Attributes are 1-20 and are shown as ranges until revealed. Informant risk is a hidden true value that never leaves the engine. Members grow with learning and carry strain each month. The People and Person screens show what the organisation knows about its members.

**ADRs:** PL-0001 (decision 1: an upgrade is its own sub-task), PL-0009 (stream table), PL-0011 (questions 10 and 16); `sim-core` SC-0002, SC-0003, SC-0008, SC-0012 · **Spec:** §5.1, §5.2, §5.3, §5.5 (loyalty only), §2.1 (the leader's build) · **Reuse map:** §1.2 (`people/` row), §4 (People, Person) · **Core:** `sim-core` v0.3.0 (`520374d`) · **Depends on:** PL-M0 (merged) · **Lane:** A

## Out of scope

Recruitment, sponsors and regional pools, pay, morale, desertion, defection, flipping and members lost to arrest or conflict. These belong to PL-M1b, which waits for sim-core 0.4. Also out: loyalty drift (it is driven by pay, treatment and rival offers, so it arrives with PL-M1b), cells and crews (PL-M2), informant suspicion ranges and counter-intelligence (PL-M5, questions 10), council seats (PL-M6), the leader's persona and succession (PL-M18), tag reveals (sim-core cut them to 0.3 with hiring's phases) and any player action on a member. There are no stub modules for any of these.

## Sub-tasks (commit after each)

1. **Upgrade sim-core v0.1.0 to v0.3.0** (*done, `ae31b02`*). Pin `v0.3.0` and lock it. Re-copy `ui/` into `frontend/src/core/` (ranges become `{lo, hi}`; no Plaza file used `attr.ts` or `byStrength`). Pin the new manifest in `tools/check_ui.py`. Nothing moved: golden snapshots and the state cache are unchanged and were not re-recorded. The CHANGELOG line says so.
2. **People data.** Add `skills.yaml`, `personality.yaml` (personality, hidden traits, work styles), `interests.yaml`, `roles.yaml` (roles and ranks) and `names.yaml` under `backend/plaza/data/`. Add balance sections `people`, `growth`, `familiarity`, `reveal`, `strain` and `members` (the starting crew, the monthly work shares and the background leans), typed with `simcore.people.config`'s schemas. Plaza's Pydantic models satisfy sim-core's `RoleLike`, `LevelLike`, `PeopleSection`, `PeopleConfig` and `PeopleData` protocols. All of this is validated at load and linted by the content-rules guard.
   - **Skills** (spec §5.1). Operations: production, logistics, negotiation, finance, security, stamina. Discretion: discretion, counter-surveillance, composure. Leadership: leadership, management, judgement, charisma, judgement of talent (`judgment_of_talent`). Stamina and judgement of talent are added (Reece's decision 1).
   - **Personality:** TST's nine as is (ambition, loyalty, professionalism, temperament, adaptability, risk appetite, ego, integrity, sociability), plus greed from spec §5.1's Mental group.
   - **Hidden:** TST's four as is (consistency, burnout risk, big moments, poachability), plus **informant risk**, as reuse map §1.2 says ("beside poachability").
   - **Interests and work styles:** TST's as is (spec §5.1).
   - **Roles** (spec §5.2): lieutenant, cell leader, producer, courier, distributor, accountant, fixer, enforcer, lookout and recruiter, each with primary and secondary skills.
   - **Ranks** as sim-core levels: associate, member, cell leader, lieutenant and council. Ranks do not step up on their own (`next_level: null`): promotion is a decision for a later milestone.
   - A role may name a minimum rank (a lieutenant holds a plaza; a cell leader leads a cell).
3. **Streams.** Add row **37 `strain`** to `OWN_ROWS`, key `(person_id,)`, for a member's starting strain (question 3). The other draws use core rows at one call site each: `people_gen` (key `(0, n)` for the starting crew, search 0), `founder` (key `(0,)` for the leader), `reveal`, and `growth` inside sim-core. The call-site check covers the new site.
4. **Members sub-state and the start.** Register a `members` sub-state holding sim-core's `people`, `employments` and `reveals` tuples, sorted by id, with a protocol adapter so `people_month` runs on it.
   - On turn 0, `setup` generates the leader and the starting crew.
   - **The leader** (question 4) is drawn on `founder` with the role `leader`. The player's name is applied to the drawn person. The leader's age is the one chosen at New game, applied over the drawn age so no draw moves. The background lean then adds a data-set bonus to the background's skills (Smuggler: logistics; Producer: production; Enforcer: security; Accountant: finance; Fixer: negotiation and charisma), clamped. The organisation knows the leader exactly (`knows_exactly`; potential at `founder_pa_hw`).
   - **The crew** is a fixed list in `balance.yaml` (`members.start_crew`, 8 entries of role and rank, within spec §2.1's 6-10), so the crew's size costs no draw. Each member's reveal record starts at the initial half-widths.
5. **The people phase.** Give Plaza's `people` phase (PL-0002 §5) a body that calls sim-core's `people_month` on the members sub-state.
   - Each active member works a standard month: the rank's capacity times a role's work share (`members.work_share`). Of those hours, `members.substantive_share` is substantive, which drives the learning term (spec §5.3). The hours fall in the home area when areas exist (question 2).
   - Strain follows sim-core's model. The strain factor is 1.0 for now; heat scales it from PL-M5.
   - Reveal narrows by one `employed_month` a month, with the organisation's best judgement as scout.
   - Members are processed in id order.
6. **Hidden values (SC-0008).** Informant risk lives in `Person.hidden`, a sim-core hidden field, so it is drawn, kept and never shown. The same holds for potential ability, every other hidden trait, unrevealed tags and portability.
   - The API's member models are `@view(source=Person)` views built only from revealed ranges, the potential phrase, the strain band and revealed profile and tags.
   - A `PublicFacts` builder is the only person input a future prompt may take.
   - Guard tests: no view or response field is hidden, and a full API dump of a 24-turn game contains no hidden key and no hidden true value.
7. **Persistence.** Alembic schema v2 adds tables for people, their attribute values, employments and reveal records, with mappers both ways. A state read back encodes exactly as the one written (SC-0003's mapper contract). Update `docs/data-dictionary.md`.
8. **API and CLI.** `GET /api/saves/{slug}/people` (the roster) and `GET /api/saves/{slug}/people/{id}` (one member) return views only. New game gains the leader's age (28-45, default 35). `plaza inspect` prints headcount by role. A `members` KPI on the snapshot gives active headcount. Regenerate OpenAPI and the TypeScript client.
9. **Front end.** Two screens, plus the Overview headcount:
   - **People** is a TanStack table: name, role, rank, age, shown rating, loyalty and ambition as ranges, and a strain band. It sorts by strength through `byStrength`.
   - **Person** shows the attribute groups with `AttributeRange` (ranges `{lo, hi}`), the potential phrase, strain, interests and work style once revealed, revealed tags and the start month.
   - The nav, the command palette and a Playwright smoke test cover both screens.
10. **Guards and snapshots.**
    - Unit tests: data loading and the protocols, the leader's build and the background lean, the crew, the work month, the phase, the views, the mappers.
    - A seeded test: same seed, same crew.
    - Hypothesis properties: every attribute stays in 1-20 and strain in 0-100 across 360 turns, and reveal ranges always contain the true value.
    - Golden seeds 1-3 and the state cache are re-recorded once, because people now exist. The reason goes in `CHANGELOG.md`.

## Acceptance criteria

- [ ] Sub-task 1: Plaza runs on sim-core v0.3.0, the UI shell matches the v0.3.0 manifest, and nothing moved (*met: `make check` green with golden snapshots and the state cache unchanged*).
- [ ] A new game starts with the leader and 8 crew members, each with a role and rank from data. The same seed gives the same people in two processes (the determinism job).
- [ ] Every attribute is in 1-20 internally and shown as an integer range. The leader's attributes are exact. A crew member's ranges narrow month by month and always contain the true value (property test).
- [ ] Informant risk, potential, hidden traits and unrevealed tags never appear in any API response or prompt input. Guard tests cover the views and a full API dump.
- [ ] Members grow with the learning term and carry strain across 360 turns, staying within bounds (property test).
- [ ] The People and Person screens show the roster and one member, with the Playwright smoke test included.
- [ ] `make check`, `make e2e` and CI's `check`, `e2e` and `determinism` are green. Golden snapshots and the state cache are re-recorded with a CHANGELOG line.
- [ ] Merged through a pull request with `Milestone-Tag: pl-m1a-done`.

## Manual check (Reece)

Start a game with each background and open People. The leader's skills lean to the background, and the crew shows ranges. Press Continue for 12 months. A crew member's ranges have narrowed, and strain has moved. Close and reopen the save.

## Reece's decisions (2026-12-01)

1. **Attributes.** Stamina is an Operations skill. The spec's judgement stays a Leadership attribute (`judgement`). A separate Leadership attribute, "Judgement of talent" (`judgment_of_talent`), is added: the eye for recruits that sponsors and recruiters use in PL-M1b. Report to sim-core that the four attribute names `simcore.people` reads should come from data.
2. **Areas:** the default. If PL-M0b's `plazas.yaml` is on `main` when sub-task 2 starts, the areas are the plazas. Otherwise there are none, and PL-M3a appends them without moving any earlier draw.
3. **Strain stream:** row 37 `strain`, key `(person_id,)`. Reece amended PL-0009 and spec §5.1 in the Claude docs (2026-11-30). The amended sections are copied into `docs/` at this milestone's merge, and `test_design_pack.py`'s expected hashes are updated, with a CHANGELOG line.
4. **The leader is a full member:** accepted.
5. **No actions on members in PL-M1a:** accepted.
6. **Smaller points:** ten roles per spec §5.2 (the roadmap now says so). Nothing is shown for informant risk until PL-M5 (the reuse map now says so). The starting crew of eight lives in balance data.
7. **Before the pull request:** run `make e2e` and confirm CI is green. Merge with `Milestone-Tag: pl-m1a-done`.

## Questions for Reece (as asked; answered above)

1. **Kernel keys.** `simcore.people` reads four keys by name: skills `stamina` (strain comfort) and `judgment_of_talent` (scouting in the reveal), personality `professionalism` (growth), and hidden `burnout_risk` (strain). Spec §5.1 has neither stamina nor judging talent.
   - *Default:* add `stamina` as an Operations skill. Spec §5.1's Leadership "judgement" takes the key `judgment_of_talent`, labelled "Judgement", so there is no near-duplicate attribute. `professionalism` and `burnout_risk` arrive with TST's personality data as is.
   - I will also report to sim-core that these keys are hard-coded and should be data.
2. **Areas (familiarity).** sim-core's adoption note and `plaza_like` make territories (plazas) the people areas, but Plaza has no plazas until the map. PL-M0b (seed data and map) may merge first.
   - *Default:* if PL-M0b's plaza list is on `main` when sub-task 2 starts, the areas are its plazas, and the starting crew is at home in the starting plaza.
   - Otherwise M1a has no areas: familiarity is empty and makes no draws. PL-M3a then adds the areas through sim-core's jumped sub-stream, so no earlier draw moves.
3. **The starting-strain stream.** sim-core 0.2 asks each game for its own strain stream. PL-0009's table is a copied design-pack file that this session may not edit (`test_design_pack.py`).
   - *Default:* add row 37 `strain` to `OWN_ROWS` and record it here. You amend PL-0009 in the Claude doc, and the next copy of the pack picks it up.
4. **The leader as a person.** The leader is a person (founder stream, background lean, age chosen at New game) rather than only a name.
   - *Default:* yes, as sub-task 4 describes. Persona and succession stay in PL-M18.
5. **Player actions on members.** Roadmap PL-M1a lists none.
   - *Default:* the screens are read-only. Promotion and role changes arrive with pay in PL-M1b, where "promotion raises pay expectations" (spec §5.2) has a meaning.

## Notes for the session

- `simcore.people` is used as released. Plaza's rules are passed in: no tier, no portability (`portable=False`), no admissions, and Plaza's own strain stream. sim-core files are never edited. A defect goes to Reece.
- `hidden_field()` still breaks `mypy --strict` for a field with no default at v0.3.0 (checked: "Attributes without a default cannot follow attributes with one"). M1a needs no Plaza field of that kind, because informant risk is a hidden trait inside sim-core's `Person.hidden`. Any later Plaza hidden field takes a default, recorded where it is added.
- Data overlap with PL-M0b: if PL-M0b merges first with any of the people data files (names, regions), M1a takes PL-M0b's file and rebases onto it rather than shipping its own.
- Roadmap PL-M1a lists seven roles; spec §5.2 lists ten. The brief follows the spec, which this session was asked to use.
- Reuse map §4 lists an "informant-risk range" on the Person screen. Spec §5.1 and questions 10 put any range after counter-intelligence work (PL-M5), so M1a shows nothing for it.

## Decisions made

1. **Upstream commit.** sim-core `v0.3.0` (`520374d`), locked in `backend/uv.lock`. The v0.2 and v0.3 adoption steps for Plaza are applied as written. 0.3 changes nothing for a single-currency game.
2. **No result moved at the upgrade.** `make check` passed on v0.3.0 with golden snapshots and the state cache unchanged, so neither was re-recorded at sub-task 1.
3. **People data (sub-task 2).** `skills.yaml` (14 skills in three groups), `personality.yaml` (TST's nine traits plus greed; TST's four hidden traits plus `informant_risk`; TST's work styles), `interests.yaml` (TST's, unchanged), `names.yaml` (TST's `north_america` and `latin_america` pools, unchanged; members draw from `members.name_pool`, `latin_america`) and `roles.yaml` (ten roles and five ranks from spec §5.2, plus the leader's own role and rank, `leader_only`). The ported files name TST commit `14d9565`.
   - The ranks are sim-core levels of one kind, `member`, in `balance.yaml`'s `people.levels`, in `roles.yaml`'s rank order. None steps up on its own, and none has a home-familiarity range: there are no areas (decision 2, since `plazas.yaml` is not on `main`).
   - Every rank's age range starts at 18 or more (ADR PL-0008 section 4). A test checks it.
   - The generation, growth, familiarity, strain and reveal numbers are Partner Track's (`balance.yaml` at `3a12483`), as placeholders until PL-M10. The exceptions: initial strain is 5-25, and the capacity is 2,400 hours a year (the leader's 2,600).
   - Plaza has no behaviour tags at PL-M1a (`max_tags: 0`, no tags file): the tag reveals are sim-core's cut to 0.3. Tags are a follow-up.
   - `check_consistency` (run by the loader) checks across sections: role skills, work styles and interests; ranks against levels; the starting crew's roles and minimum ranks; the background bonuses against the backgrounds; the name pool; and the work-share roles. A test fails if any of the attribute names sim-core reads (`stamina`, `judgment_of_talent`, `professionalism`, `burnout_risk`) or `informant_risk` is missing.
   - Plaza's Pydantic models satisfy sim-core's `PeopleConfig`, `PeopleData` and `RoleLike` protocols, checked by mypy (`_protocols_hold`).

4. **Stream row 37 (sub-task 3).** `strain`, key `(person_id,)`, in `OWN_ROWS` and passed to sim-core's `initial_strain` as `STRAIN_STREAM`. The starting crew draws on `people_gen` with key `(0, n)` (search 0, the n-th slot of `members.start_crew`), and the leader on `founder` with key `(0,)`.
5. **The leader's build (sub-task 4).** `generate_person` draws the leader as role `leader` at rank `leader`. Then the player's name is split at the last space into first and last names. The chosen age replaces the drawn one while keeping the drawn birth month, so no draw moves (a test checks it). The background bonus (`members.background_bonus`) is added and clamped. Potential is raised to at least the new ability, so a bonus never leaves the leader above their potential. Strain starts at `strain.founder_start`. The organisation's reveal of the leader is exact (sim-core's `knows_exactly`: potential at `founder_pa_hw`, profile and tags known).
6. **The crew's knowledge (sub-task 4).** The crew start at sim-core's initial half-widths, with no knowledge action at the start. Their interests and work style are therefore "not yet known" until a profile action reveals them, which arrives with recruitment in PL-M1b.
7. **The work month (sub-task 5).** A member's hours are the month's capacity as sim-core reckons it (the rank's yearly hours over twelve, times 0.7 in burnout) times `members.work_share` by role: 0.8 by default, and 0.85 for couriers, enforcers and lookouts. `members.substantive_share` (0.6) of those hours is substantive, which gives learn(h) = 1.
   - The first draft used shares of 0.95-1.0 against the rank's full capacity. That left four to six of nine members burnt out for good within ten years on seeds 1-3: most members have stamina 1-8, so their comfort is below 1.0, and a burnt-out member kept working full hours.
   - The shares now sit below the comfort of stamina 1 (0.91), so routine work lets strain recover. Strain comes from pressure, which heat brings through the strain factor from PL-M5.
   - These are placeholder numbers, tuned in PL-M10.
8. **Views (sub-task 6).** `plaza/sim/member_views.py` declares `AttrRangeView`, `MemberSummaryView` and `MemberDetailView` with `@view(source=Person)`.
   - The detail's tag field is `revealed_tags`: sim-core's `view()` refused `tags` because it repeats a hidden field's name.
   - Rating is sim-core's `shown_rating` over the role's primary skills.
   - Prompt facts take a summary view only (`plaza/llm/facts.py`, `member_facts`). No text kind uses them yet.
9. **Persistence (sub-task 7).** Schema v2 (`0002_members`) adds five current-state tables: `person`, `person_attribute`, `employment`, `reveal_state` and `reveal_record`. Each turn rewrites them (a crew of tens). Attribute and reveal-record order is stored as `position`, because an attribute set's order is the order of draws. Floats are SQLite REALs and read back exactly (the mapper round-trip test).
10. **API (sub-task 8).** `GET /api/saves/{slug}/people` and `/people/{person_id}` return views only, and an unknown person gets HTTP 404 `person_not_found`.
    - `NewGameIn.leader_age` is optional. An age outside 28-45 gets HTTP 400 `invalid_leader_age`. `/api/meta` serves the bounds and the default, so the front end holds no game number.
    - `StateOut.members` and the snapshot's `members` KPI are the active headcount, the leader included.
    - The People screen shows the last month played once the campaign is complete.
11. **Front end (sub-task 9).** People is a `DataTable` (TanStack) of name, role, rank, age, rating, loyalty, ambition and strain, sortable by any column. Person shows the four attribute groups with `AttributeRange`, the potential phrase, rating, the three strongest skills (`byStrength`), strain and the profile. The Overview gains a Members card, and the nav, palette and hotkeys gain People. New game gains Leader age.
12. **Snapshots (sub-task 10).** The golden snapshots (seeds 1-3) and the state cache were re-recorded once. Before re-recording I checked that every month's balances, both cash KPIs and the `organisation` and `save` digests matched PL-M0's recordings: only the new `members` sub-state and KPI moved.
13. **Design pack.** Reece's 2026-11-30 amendments to spec §5.1 and PL-0009 were copied at this milestone, and only those passages changed (decision 3). The ADR document's proposed PL-0012 (product quantities, "for Reece's review") is not copied, because it has not been accepted.

14. **Rebased onto PL-M0b (merged 2026-12-01, during sub-task 10).**
    - Areas stay empty. `plazas.yaml` reached `main` after sub-task 2, so decision 2's "otherwise" holds. PL-M3a appends the plazas as areas without moving any earlier draw.
    - PL-M0b's world checks and this milestone's people checks both run at load.
    - People is appended to the navigation after the Territory map, so earlier screens keep their number keys (PL-M0b's e2e presses 2 for the map).
    - The API client was regenerated over both milestones' endpoints.
    - Golden snapshots and the state cache are unaffected: PL-M0b changed no simulation.

**Reported to Reece (sim-core, none blocking):** `simcore.people` reads four attribute names as literals: skills `stamina` (strain) and `judgment_of_talent` (the reveal's scout), personality `professionalism` (growth) and hidden `burnout_risk` (strain), as does the `grinder` tag (strain). They should come from the game's data (Reece's decision 1). Also, `hidden_field()` with no default still fails `mypy --strict` at v0.3.0 ("Attributes without a default cannot follow attributes with one").


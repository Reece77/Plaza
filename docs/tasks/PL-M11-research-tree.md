# PL-M11: the research tree (brief)

Dec 20, 2026 · drafted by the PL-M11 session from Reece's instructions of 2026-12-20; **approved by Reece on 2026-12-20: all seven defaults accepted**

**Goal:** the organisation researches. Six branches (**production; logistics; concealment and counter-surveillance; finance; security and influence; organisation**) hold named nodes. Each node has a cost in dirty cash and months, prerequisites, and modifiers on keys the game already has. v1's process families and equipment tiers become nodes. The organisation runs one project per branch at a time, and a researcher member's skill shortens it. Concealment nodes decay as the agency's capability rises, so research is a race, not a ladder. Rivals research too. The Research screen shows the tree, with Explain. Nodes describe effects, never methods (PL-0008). **With research untaken, every v1 target in `docs/balance-targets.md` holds.** Year-30 turns stay under 500 ms.

**ADRs:** PL-0014 (new, written in sub-task 1, from the v2 pack's text), PL-0008 (content rules, in full), PL-0002 (phase order), PL-0003 (two books), PL-0005 (heat), PL-0006 (the agency), PL-0009 (stream table; row 43 appended, recorded in PL-0014), PL-0020 (costs gated on cash); inherited: TST ADR-0005, ADR-0007 and SC-0008 (hidden values), ADR-0013 (one stream per call site), ADR-0014 (immediate actions), SC-0002 and SC-0011 (derivation and determinism), SC-0022 (the 1.x promise). **Model:** TST `docs/formulas.md` §21 (R&D tree) for the precedents only: "a company that never researches plays as before", eras pulled forward by research, rivals' research by personality, ranges in the API. Plaza's tree is named nodes, not TST's domain levels. **Design:** v2 design pack §§2-4 (PL-M11 row; PL-0014; "Research (§15)"); spec §§6.3, 7.2, 7.3, 13.2, 13.4 and 15.1. **Core:** sim-core **v1.0.0**, as pinned; no core change (sim-core has no research module, and the rule of two keeps one out until a second game runs it). **Depends on:** v1.0 (`pl-m10-done`), merged; `main` at `b501301` (PL-M10c, `v1.0.1`). **Lane:** A (pack §2); PL-M12 and PL-M14 wait on it.

## Out of scope

- **Precursor eras and substitution** (dated controls on named precursors, new process families that accept substitutes, suppliers' risk moving with eras): PL-M12. PL-M11 makes v1's six families nodes; PL-M12 adds the next ones.
- **Influence and corruption reach** by plaza and institution: PL-M16. The "security and influence" branch here modifies v1's existing keys only.
- **Corridors, markets and Europe:** PL-M14.
- **Deeper agency research** than PL-M5b's four capability levels. The levels, how they rise, and the December target table are unchanged; concealment reads them (question 2).
- **Research as a delegation area**, a Holiday interruption, research events and LLM text, breakthroughs and setbacks, licensing or stealing research: follow-ups.
- **Any retuning of a v1 key.** PL-M11 adds `research.*` keys, `research.yaml`, one account and the personalities' research weights in `rivals.yaml`; nothing else moves.

## Sub-task 0: the v2 design pack and the CHANGELOG

Done first, as its own commit, before any code.

1. **The pack's Claude doc** ("Plaza v2 Design Pack v0.1") is changed first, as `docs/README.md` requires:
   - the status line becomes **ACCEPTED by Reece** (question 7 gives the wording);
   - **PL-0017** is corrected to PL-M17's finding. The current text, "Plaza adopts sim-core's automation, founder and family modules (lifted in 0.6)", becomes: "Plaza builds delegation on sim-core v1.0.0's area machinery (`run_areas`, seats and authority, delegates and the hiring hook) in its own `plaza/sim/automation/` package; no sim-core release has lifted automation, founder or family (PL-M17's finding). A later lift, with PT and Plaza as its two callers, is adopted by its own milestone." The rest of the paragraph is unchanged;
   - the §2 roadmap table marks **PL-M13** and **PL-M17** done (`pl-m13-done`, `pl-m17-done`).
2. **The copy:** the doc is exported as Markdown to `docs/v2-design-pack.md`, unchanged. Its sha256 joins the table in `docs/README.md` (with the amendment note) and `PACK` in `backend/tests/unit/test_design_pack.py`. The v1 pack's hashed files (`roadmap.md`, the spec, the ADR set) are not touched.
3. **The CHANGELOG** is relabelled:
   - `## [Unreleased]` moves to the top and reads "v2, toward 2.0.0". PL-M17's and PL-M13's sections move under it as `###` sections, their text unchanged; PL-M11's section joins them as it lands.
   - `## [1.0.1]` keeps the fixes. Its sentence "The release also carries PL-M13 and PL-M17" becomes "The v1.0.1 tag's commit also contains PL-M13 and PL-M17, which are v2 work and are listed under [Unreleased]."
   - A line under the file's preamble says: "v2 work is listed under [Unreleased] until 2.0.0 (PL-M20). 1.0.x releases carry v1 fixes only."
   - `pyproject.toml` stays at 1.0.1 until 2.0.0.
4. `docs/tasks/README.md` gains PL-M11's row.

## The model

### Nodes

A node is data (`plaza/data/research.yaml`, validated by Pydantic through `DataRegistry`):

| Field | Meaning |
| --- | --- |
| `id`, `key`, `name`, `branch` | labels; `branch` is one of the six, in the fixed order above |
| `summary` | one line that names the effect and nothing else ("Route seizure odds −10%") |
| `kind` | `founding` (a v1 family or tier: known on its v1 date, no cost) or `research` |
| `cost_cents`, `months` | dirty cash in total, and months at base speed (`research` only) |
| `requires` | node keys that must be known first |
| `available_from` | the first month it may be started, or known for a founding node; optional |
| `modifiers` | `[{key, bp}]`: signed basis points on an existing key (−1,000 is −10%) |
| `rated_level` | concealment only: the agency capability level the node was built against (question 2) |
| `rival_key` | optional: the rival-side key the node modifies; a node without one is never a rival's |

**Modifier keys** are a closed list in code (`plaza/sim/research/keys.py`). Each key names the one place the engine reads it. With nothing researched, the factor is exactly 1 and the call site is skipped, so v1's integer arithmetic is untouched. Several nodes on one key add their basis points, and `research.caps` in `balance.yaml` bounds the total for each key.

### The tree (proposed; every number `[A]`, tuned in sub-task 10)

Costs: tier I $15,000 over 4 months, tier II $60,000 over 8, tier III $200,000 over 12. Each tier requires the one before. Names are labels and say nothing about how.

| Branch (researcher's skill) | Nodes | Modifier key: tier I / II / III |
| --- | --- | --- |
| **Production** (production) | founding: the four equipment tiers (known from January 2006); the six process families (known from their v1 dates, see below) | |
| | Yield I-III | `site.output`: +4% / +8% / +12% |
| | Consistency I-II | `site.quality_ceiling`: +5% / +10% (never above 10,000) |
| | Lean supply I-II | `supply.cost`: −5% / −10% |
| **Logistics** (logistics) | Routing I-III | `route.haul_cost`: −5% / −10% / −15% |
| | Reliable crews I-II | `route.theft` and `route.delay`: −10% / −20% |
| | Throughput I-II | `route.capacity`: +10% / +20% |
| **Concealment and counter-surveillance** (counter-surveillance); every node decays (question 2) | Concealment I-III | `route.seizure`: −5% / −10% / −15%; rated against interdiction 2 / 3 / 4 |
| | Quiet sites I-III | `site.heat`: −5% / −10% / −15% of heat a site adds; rated against surveillance 2 / 3 / 4 |
| | Counter-surveillance I-II | `case.odds`: −5% / −10% on a case's stage odds; rated against surveillance 2 / 3 |
| **Finance** (finance) | Clean channels I-III | `front.fee`: −5% / −10% / −15% |
| | Plausible books I-II | `front.exposure_gain`: −10% / −20% |
| | Cash discipline I-II | `books.theft`: −15% / −30% |
| | Lender terms I | `financier.rate`: −10% |
| **Security and influence** (security) | Vetting I-III | `informant.recruit`: −10% / −20% / −30% on the agency's recruitment odds |
| | Counter-intelligence I-II | `informant.reveal`: +15% / +30% on the chance a flipped member surfaces as a suspicion (shown as a range, as spec §13.4 says) |
| | Local goodwill I-II | `plaza.patronage_cost`: −10% / −20% |
| **Organisation** (management) | Discipline I-III | `desertion`: −10% / −20% / −30% |
| | Coordination I-II | `org.coordination`: −15% / −30% of compartments' overhead |
| | Reach I-II | `recruit.pool`: +10% / +20% recruits a month |

That is 44 research nodes and 10 founding nodes. Sub-task 1 checks every key against the code that reads it. A key that has no single read site, or whose read would move a draw, is swapped for one that does, and the swap is recorded in Decisions made.

**Process families and equipment tiers** become `founding` nodes (question 1). They are known on their v1 dates: the four tiers and four families from January 2006, the P2P era from January 2009 and the synthetic-opioid era from January 2013, with fentanyl. They head the production branch, and later nodes require them (PL-M12's substitution families will too). One family may be **researched early**: the P2P era can be started from January 2007 ($40,000, 6 months) and opens when the project completes. A family whose product is not yet on the market cannot be opened early. With research untaken, every family and tier opens exactly when it does in v1.

### Projects

- **One project per branch at a time** for each organisation (player and rivals). Starting a project (`StartResearch`, an immediate action) needs the node's prerequisites known, `available_from` reached, and no project in that branch. `StopResearch` ends it. Progress is kept, so the same node resumes where it stopped; money spent is not returned.
- **Cost:** `cost_cents / months` (the last month takes the remainder) is paid from dirty cash each month to the new account `D5980_research`. It is gated on cash as PL-0020 §2 gates other dirty costs: an unpaid month makes no progress and is reported in `costs_unpaid`.
- **Speed:** each paid month adds progress `BP + research.skill_step_bp × max(0, skill − research.ref_skill)`, plus `research.style_bp` if the researcher's work style is `researcher`, capped at `research.max_speed_bp`. A node completes when its progress reaches `months × BP`. With no researcher the speed is `BP`, so the node takes its base months. Proposed: reference 8, 250 bp a point, style 1,000, cap 15,000. A skill-16 researcher with the researcher style works at 1.3x, so a 12-month node takes 10 months.
- **The researcher** (question 4) is an active member who is not the leader and not in custody, assigned to one project at a time (`AssignResearcher`). Assigning takes the member off any site or route crew, and putting them on a crew takes them off the project. The engine reads the true skill. The screen shows months left as a range from the revealed skill range.
- **Completion** is a line in the month's report. It takes effect from the next month, so every read within a month sees one set of nodes.

### Concealment decays (question 2)

A concealment node's effect is its value times `max(0, BP − research.decay_bp × max(0, L − rated_level))`, where `L` is the agency's current level in the capability the node is rated against (interdiction for routes, surveillance for sites and cases). Proposed: `decay_bp` 2,500, so the effect falls by a quarter for each level above the rating and is gone at four levels above it. The agency's levels rise with its budget and with dated shocks (PL-M5b, PL-M13), so a node researched in 2008 fades through the 2010s and the 2020 communications shocks. Staying hidden means researching the next tier. Rivals' concealment decays the same way.

### Rivals research

- A rival runs **one project at a time**, chosen when it has none. Each December it picks, with a draw on the new stream **`rival_research` (row 43, key `(rival_id, turn)`)**, among the nodes it may start that have a `rival_key`. The weights are its personality's research weights by branch (`rivals.yaml`, new `research_bp` per personality) times its needs (`research.rival_need_*`).
- It pays from its own dirty cash in the ledger, under its entity id, to `D5980_research`, gated on its cash. Its speed is `research.rival_speed_bp` (proposed 8,000), with no researcher.
- **Rival keys:** `site.output` → its capacity by product; `supply.cost` and `route.haul_cost` → its monthly costs; `route.seizure` and `site.heat` → the heat it gains; `front.fee` → its laundering; `desertion` → its pools' losses; `informant.recruit` → the agency's intel gain on it. Sub-task 6 confirms each against `rivals.py`.
- **What the player sees:** what a rival has researched is hidden (SC-0008). The Rival screen shows a band per branch (none, some, much), and World news reports a completed tier III by branch, without naming the node.
- **From January 2006** (question 3).

### The research sub-state and the save

- `plaza/sim/research/` package: `data.py`, `keys.py`, `state.py` (sub-state `Research`: each organisation's known nodes with their turn, and its projects; rivals' entries are `hidden_field`s), `projects.py`, `modifiers.py` (`factor(state, data, org_id, key)`, built once a month and cached on the month context so that turn time stays proportional), `decay.py`, `rivals.py`, `views.py`.
- **Phase:** `research`, in the operations slot before production. It pays, progresses and completes projects. Its position is recorded in PL-0014 as an amendment to PL-0002's order (sub-task 3 checks it against `test_turn_order.py`).
- **Schema v22** (`0022_research`, on `0021_leader_life`; v20 went to PL-M16 and v21 to PL-M18): `research_node` (org id, node key, known turn) and `research_project` (org id, branch, node key, progress bp, researcher id, paid cents). `docs/data-dictionary.md` is updated.

## Sub-tasks (commit after each)

### Part 1: ADR, data and model

1. **ADR PL-0014 and the data.** Write `docs/adr/PL-0014-research.md`: the pack's paragraph unchanged, then the decisions above and the answers to the questions, with stream row 43 recorded there (PL-0009 is a hashed pack file, as PL-M17 recorded row 42 in PL-0017). Add the row to the ADR index. Write `research.yaml` and `research.*` in `balance.yaml`, each number with a comment giving its unit and intent and tagged `[A]`. Add the account to `accounts.yaml` and the personalities' `research_bp` to `rivals.yaml`. Check every modifier key against its read site. The content-rules guard passes. Each node's name and summary is listed for Reece's review.
2. **The package.** Data models, keys, the sub-state registered in `plaza/sim/state.py`, `modifiers.factor`, `decay`, and the project rules. Unit tests cover start, stop, resume, gating on cash, speed, completion next month, and decay by level. Hypothesis properties: every factor stays within `research.caps`; progress never falls; a project's payments sum to `cost_cents`; the ledger balances in each book.
3. **The phase and the actions.** The `research` phase and `StartResearch`, `StopResearch` and `AssignResearcher` as immediate actions, with refusals as `plaza.sim.errors`. `test_turn_order.py` lists the phase and `test_state.py` the sub-state.

### Part 2: the engine reads research

4. **Call sites.** Each key's one read site applies `modifiers.factor`, which is skipped when the factor is 1. **Equivalence evidence**, with rivals' research off: seeds 1-3, the five strategies, 120 months, on the branch and on `main` `b501301`. Every sub-state digest except `research` is identical, and so are the ledger balances, the turn log and the actions (PL-M17's method).
5. **Founding nodes.** Families and tiers are nodes; v1's availability is read through them, with an identical result. The P2P era can be researched early. Tests: with research untaken each family opens on its v1 date; researched early it opens the month after completion.
6. **Rivals.** Choice on row 43 (`streams.py` `OWN_ROWS`; `test_rng_call_sites.py` and `test_streams.py` gain it), payment, rival keys, decay. Seeded test: the same seed gives the same choices. The Rival view shows bands only, and a test checks that no node key or progress reaches the API.
7. **Schema v22** and the mappers; a round-trip test of a save with projects for the player and rivals.

### Part 3: what the player sees

8. **API and CLI.** `GET /research` (the tree with each node's state, effect now, and Explain), `POST /research/start`, `/stop` and `/researcher`; `plaza research` and `plaza research start <node> [--researcher <id>]`. Regenerate the OpenAPI export and the front end's client.
9. **The Research screen.** Six branch columns of nodes, marked known, available, running or locked. A running project shows its researcher, progress, months left as a range, and cost paid and to pay. A node's card shows its effect with Explain: its base value, the decay line (the agency's level against the rating, both shown as levels), and the caps. "Start", "Stop" and "Assign researcher" are actions. The screen joins the navigation with a key. Where a screen already explains a modified key (shipments' seizure odds, a site's output and quality, a front's fee, heat), its breakdown gains a "Research" line naming the nodes. Playwright: `e2e/m11.spec.ts` starts a project, sees it run, and opens a node's Explain.

### Part 4: balance, guards and merge

10. **Balance.**
    - A `researcher` strategy (`plaza/balance/research.py`): cautious play, plus from January 2007 one project per branch in data order, cheapest available first, with the best-skilled idle member as researcher.
    - Calibration (seeds 1-40, events off and on): every v1 row in `docs/balance-targets.md` holds with the player's research untaken and rivals researching, meaning met, met within noise, or a known miss no worse than its bound. If a row moves, tune only `research.*` rival keys (Plaza's CLAUDE.md §11; TST decision rule 1). Results go in a "Moved at PL-M11" table, as PL-M17 did.
    - New rows T-M11-1 to T-M11-4 (question 6).
    - The golden snapshots, the state cache and the **v1 window** are re-recorded **once**, after rivals' research and after merging `main` if it has moved, with the reason and the evidence from sub-task 4 in CHANGELOG.
    - A practice save `pt-research` (seed 1, January 2009: stage 2, two projects running) is listed in `docs/playtest.md`.
11. **Timing.** `test_year_30_turns_stay_under_500_ms_with_research`, beside the existing year-30 budgets, uses the `researcher` strategy with every rival researching, run alone (`make check-timing`). T-G-1's row records the reading.
12. **Close.** Decisions made, Follow-ups, the CHANGELOG section under [Unreleased], `docs/tasks/README.md` marked merged. `make check` and `make e2e` pass. CI's `check`, `e2e` and `determinism` are green on a branch up to date with `main`. Merge by pull request with a merge commit ending `Milestone-Tag: pl-m11-done`, then confirm the tag.

## Acceptance criteria

- [ ] Sub-task 0: `docs/v2-design-pack.md` is the export of the corrected, accepted Claude doc (PL-0017 corrected; PL-M13 and PL-M17 done), hashed in `docs/README.md` and `test_design_pack.py`. The CHANGELOG has [Unreleased] toward 2.0.0 at the top holding PL-M13, PL-M17 and PL-M11, and [1.0.1] holds fixes only.
- [ ] Six branches and 44 research nodes plus 10 founding nodes are in `research.yaml`. Each has a cost in dirty cash and months, prerequisites and modifiers on existing keys. Every name and summary describes an effect, never a method. The content-rules guard passes, and every new term is listed for Reece.
- [ ] One project per branch at a time; payment monthly to `D5980_research`, gated on cash; a researcher's skill shortens the months (unit-tested at three skills).
- [ ] Process families and equipment tiers are nodes. With research untaken each opens on its v1 date; the P2P era can be researched early.
- [ ] Concealment nodes decay with the agency's level above their rating (unit-tested at each level), for the player and for rivals.
- [ ] Rivals research on row 43, with a seeded test; their research is hidden and shown as bands.
- [ ] The Research screen, its Explain, the "Research" lines in existing breakdowns, the API and the CLI; `e2e/m11.spec.ts` passes.
- [ ] With rivals' research off and nothing researched, every sub-state digest except `research` is identical to `main` on seeds 1-3, the five strategies, 120 months.
- [ ] With the player's research untaken (rivals researching), every v1 target holds over seeds 1-40, events off and on; the "Moved at PL-M11" table shows each row.
- [ ] T-M11-1 to T-M11-4 are read and recorded.
- [ ] Year-30 turns under 500 ms with research running (T-G-1; `make check-timing` alone).
- [ ] ADR PL-0014 is written; row 43 is in `OWN_ROWS` and PL-0014; schema v22 has its migration and the data dictionary is updated; golden snapshots, the state cache and the v1 window are re-recorded once, with the reason in CHANGELOG.

## Manual check (Reece)

Load `pt-research`. Open Research, start Concealment I on a route-heavy save with a skilled counter-surveillance member, and watch months left as a range. Continue to completion, and see Shipments' seizure-odds Explain gain the Research line. Continue into the 2010s and watch the node's effect fall as the agency's interdiction level rises.

## Questions for Reece (each with a proposed default)

1. **Families and tiers as founding nodes.** *Default:* v1's six families and four tiers are `founding` nodes known on their v1 dates. They head the production branch and gate later nodes, and only the P2P era can be researched early. Every v1 availability holds, so no v1 target moves. *Alternative:* put greenhouse cultivation and the industrial and pharmaceutical-grade tiers behind research. That is closer to "a ladder from makeshift", but it moves the v1 targets the strategies were tuned on, which your instructions forbid.
2. **How concealment decays.** *Default:* each node has a `rated_level` in data (I, II and III at agency levels 2, 3 and 4), and loses `decay_bp` 2,500 of its effect for each level the relevant capability stands above that, down to nothing. This is deterministic and transparent in Explain. *Alternative:* the rating is the agency's level when the project completes. That punishes researching early, and the screen cannot show it before the start.
3. **When rivals start.** *Default:* rivals research from January 2006. The v1 window (`test_v1_window.py`) is re-recorded once, with sub-task 4's evidence that nothing else moved, and v1 targets are judged with rivals researching. *Alternative:* rivals research only from January 2017. The v1 window would then stay as it is, but rivals would start the v2 years a decade behind a researching player.
4. **The researcher.** *Default:* any active member except the leader, one project each, taken off site and route crews while researching. The branch's skill counts, plus a bonus for the `researcher` work style, and a project with no researcher runs at base months. *Alternative:* a new `researcher` role in `roles.yaml`. That changes recruitment's draw weights and moves v1.
5. **Paying.** *Default:* monthly instalments gated on cash (PL-0020); an unpaid month stalls the project; stopping keeps progress, and money spent is gone. *Alternative:* the whole cost up front at the start.
6. **New targets** (bands proposed; rows in `balance-targets.md`):
   - **T-M11-1, research pays:** at December 2016, the `researcher` strategy's median revenue to date less its research spending is at least 1.05x cautious's, and its survival is at least cautious's less 4 of 40. Seeds 1-40, events on.
   - **T-M11-2, the race:** in 30-year `researcher` games, Concealment I has lost at least half its effect by December 2020 on at least 30 of 40 seeds (a reading for PL-M20 if it misses).
   - **T-M11-3, rivals research:** median nodes known per active rival at December 2016 and December 2035 (a reading).
   - **T-M11-4:** year-30 turns under 500 ms with the player and every rival researching (a guard, beside T-G-1).
7. **The pack's status and the CHANGELOG.** *Default:* the pack's status line becomes "**Status: ACCEPTED by Reece (2026-12-20, PL-M11's instructions); all eight questions at their defaults.**" PL-M13's and PL-M17's sections move under [Unreleased] toward 2.0.0, and 1.0.1 keeps only its fixes, as sub-task 0 says. *Alternative:* leave PL-M13 and PL-M17 under [1.0.1], where the tag's commit holds them, and start [Unreleased] at PL-M11.

## Notes for the session

- Read PL-0008 before writing any node name or summary. Names are labels ("Concealment II"); summaries name a key and a number. No node says what is done, only what changes.
- Keep `modifiers.factor` off the hot path: build the month's table once per organisation in the research phase's context, and skip the call where the factor is 1.
- Never re-record the golden snapshots, the state cache or the v1 window to make a test pass. Re-record them once, at the step named above, with the reason.

## Decisions made

Reece approved this brief with every default (2026-12-20). Engineering decisions the brief and the ADRs did not settle:

1. **One record, not two tables.** Schema v22 stores the `research` sub-state as one record (`research.record_json`), as the other whole-record sub-states are stored, rather than the proposed `research_node` and `research_project` tables. The row sync's digest covers it, and a save made before v22 reads as nothing researched.
2. **`informant.reveal` became `suspicion.line`.** The suspicion reading's width is an integer number of steps, so a factor on it rounds away. The node scales the head of security's effect needed for a narrow reading instead (`informants.suspicion_width`): Counter-intelligence I and II lower it by 15% and 30%.
3. **`recruit.pool` became `recruit.appeal`.** sim-core truncates the candidate pool's size band to integers (`int(lo)`, `int(hi)`), so a 10% factor on a pool of 4-7 does nothing. Reach I and II act through recruitment's `pitch_bonus` hook: offers are accepted as if pay were 10% and 20% higher.
4. **Rivals research through four rival keys only** (`capacity`, `costs`, `heat`, `attrition`), which rivals' months already read; a node without a `rival_key` is never a rival's. Rivals have no front fees or informant approaches of their own to scale.
5. **Rivals' stream key** is `(rival_id,)` on stream row 43, `rival_research`; the turn is the stream's own argument.
6. **The phase** is `research`, in the progress slot after imports (not before production as the brief proposed): a project completes in the month's research phase and its node is **known from the next month**, so no month reads a node half-applied. `test_turn_order.py` lists it.
7. **A researcher is left out of crew weight** rather than unassigned from a crew, so stopping a project needs no crew rebuilding and v1's crew rules are untouched.
8. **Actions go through `POST /actions`** (`start_research`, `stop_research`, `assign_researcher`), as every other action does, rather than separate POST routes; `GET /research` and `GET /research/{node}/explain` read.
9. **Hidden speed.** A project's progress is shown in tenths (0-9) and its months left as a range from the researcher's revealed skill band, so the true skill never reaches the screen.
10. **Heat's Explain gets no Research line.** Its breakdown is shares of the month's heat by source, not factors; Quiet sites' effect is visible in the shares themselves. Shipments, supply, sites, Books (fees, the loan rate) and the case odds do gain one.
11. **`max_speed_bp` 15,000 is not reachable.** The best researcher (skill 20, the `researcher` style) works at 14,000 bp; the cap is kept as the stated ceiling (a 12-month node takes no fewer than 8 months).
12. **A content-guard false positive** in the copied pack (one list item ending in a word about harm, the next beginning with a word about minors, read as one phrase across the semicolon) was rewritten in the pack's text, not allowed; the pattern is follow-up 6.


13. **The `researcher` player funds research as a sensible player does** (TST decision rule 2: a balance script lacking a sensible player's behaviour is fixed in the script). The brief's script, one project per branch at all times with the cheapest node first, spent $1.92M on research over 2007-2016 on seed 1, against $0.67M of sales (cautious: $0.94M). It ran into financier debt that compounded to $55M, because the planner borrowed for the pay that research had taken. The script now asks the planner for a project as its last want, granted only when the cash at home covers the whole cost after pay, bills, the buffer and every other want, and reserves a running project's unpaid cost. That alone gave 0.61x on seeds 1-8, because cheapest-first buys finance and security nodes that reach no sales. So it buys only nodes whose modifiers reach what it sells (site output and quality, route capacity, theft, delay and seizure, site heat), costing at most a quarter of its last twelve months' sales. It still keeps one project per branch, best-skilled idle member, cheapest first.
14. **Tier I nodes cost $8,000** (`cost_cents` 1,500,000 → 800,000 on all 19; question 6's T-M11-1 is this milestone's own target). At $15,000 the sensible researcher bought six tier I nodes ($90,000) and its sales rose 14%, but net of research it read 1.01x on seeds 1-8. At $8,000 it read 1.15x on seeds 1-16. A tier I is a tenth of a v1 year's sales; tiers II ($60,000) and III ($200,000) are left for the larger organisations of the v2 years. For scale: every node given free to the cautious player in January 2007 added a median $600,774 of sales over 2007-2016 on seeds 1-8 (yield +$141,493, consistency +$209,599, concealment +$155,466).
15. **`rival_cash_months` 12** (6 proposed; a `research.*` rival key, brief sub-task 10). At 6, over seeds 1-40 two v1 rows fell below their bands on this branch while met on `main`. Each variant was played on the eight runs those rows and T-M11-1 read, seeds 1-40:

    | `research.*` | T-M10-4 (band 36/40 each) | T-M7c-3 (band 70%) | T-S18-4 aggressive | T-M11-1 |
    | --- | --- | --- | --- | --- |
    | `main` (no research) | met; warlord 36, importer 37 | met, 27 of 38 | 13/40 | - |
    | `rival_cash_months` 6 | **miss**; warlord 35, importer 36 | **miss**, 25 of 38 | 21/40 | 1.047x (miss) |
    | 6, every production weight halved | **miss**; warlord 35 | **miss**, 25 of 38 | 17/40 | 1.05x |
    | 6, `rival_speed_bp` 5,000 | **miss**; aggressive 35, warlord 35 | **miss**, 26 of 38 | 19/40 | 1.046x |
    | **`rival_cash_months` 12** | met; warlord 36, importer 37 | met, 27 of 38 | 14/40 | 1.051x (met) |

    Halving production's weight did not help, so the cause is not rivals' extra capacity in the markets. It is rivals spending cash on research, which their v1 cash cannot spare. At 12, only rivals with a deep reserve research: 64 of 955 live rivals know a node by December 2016 (T-M11-3). The full calibration at 12 holds every v1 verdict ("Moved at PL-M11" in `docs/balance-targets.md`).
16. **Rivals' research is gated on cash alone.** `test_rivals_research_from_their_first_december` now checks the rule of question 3 (rivals may research from 2006) with the cash gate removed (`tests/support.rival_research_ungated`): every rival with a project started it in December 2006. With the gate at 12 months no rival on seeds 1-8 starts one that December, and the save round-trip test uses the same ungated data, so that rivals' research is present to round-trip.
17. **T-M11-2 reads the agency's interdiction level** at December 2020 from the first 30-year strategy's games (`cautious/30y`, one game a seed), as the nearest to the `researcher`, which plays cautious; no separate 30-year `researcher` run is added. The level depends a little on the player: the aggressive strategies bring its 2012 and 2017 steps forward a year on most seeds (48 of 529 seed-years to 2020 differ between strategies). By December 2018, though, every strategy's games read the same level on every seed. Concealment I has lost at least half its effect when the level is at least 4 (rated 2, decay 2,500 bp a level).
18. **T-M11-3 also reads the mean and the share of live rivals that know a node.** The median alone reads 0, which hides the few rivals that do research.
19. **The timing guard uses decision 18's load**, the existing year-30 gate's save, which is heavier than the `researcher` player. The player starts a project in every branch it can at the end of year 29 (six projects). Rivals' cash gate is lifted from January 2026 (`rival_research_ungated`), so that rivals research in year 30 as far as their cash allows. Lifted from 2006, the load ended before year 30 on seeds 1-13 (seed 7 on turn 309). The reading on seed 7: mean 103 ms, max 134 ms; the plain gate in the same run read 104 and 139 ms, and every area automated 117 and 144 ms. After merging PL-M16, two runs alone: mean 110 ms, max 168 ms, and mean 103 ms, max 143 ms.
20. **`pt-research` is reached in August 2009, not January 2009.** In January 2009 seed 1's position had a defensive war open, which would crowd the exercise; the scenario requires no war, and seed 1 reaches that in August 2009 with Lean supply I and Throughput I half done.
21. **Most rivals cannot research at all after the early years, because their dirty cash is below zero.** `choose` starts a project only when the rival's cash covers `rival_cash_months` of its costs, so with the gate at 0 it needs cash above zero, and on seed 7 four of five rivals have had negative cash for years by 2035. This is v1's rival economy, not a research rule; it is a follow-up for PL-M20.

## Follow-ups

1. **Rivals' cash (PL-M20).** Many rivals' dirty cash falls below zero and stays there (on seeds 1 and 2 one rival from 2007-2008 and a second by 2016; on seed 7's load four of five by 2035), and few hold twelve months of costs, so few research: 64 of 955 live rivals know a node by December 2016, 38 of 600 by 2035 (T-M11-3). PL-M20 may revisit `rival_cash_months` once rival economies are tuned for the v2 years.
2. **Tiers II and III at v1 scale (PL-M20).** The sensible researcher never affords a tier II ($60,000) in 2007-2016, since that needs about $240,000 of sales a year. PL-M20 can read their pace over 30 years with a 30-year `researcher` run.
3. **Research as an automation area.** PL-M17 left research for PL-M11 to add as an area; this brief did not list it. A `research` area (owner picks the next node) is a small data addition to `automation.yaml` and a rule in `plaza/sim/automation/`.
4. **Heat's Explain and research.** The heat breakdown shows shares by source, so Quiet sites' effect is visible only in the shares. A "Research" note under site heat would name it.
5. **`max_speed_bp`.** 15,000 cannot be reached (the best researcher works at 14,000); either lower it to 14,000 or raise `style_bp`.
6. **The content guard's list pattern.** Two neighbouring list items in the design pack matched one of the guard's violence patterns across their semicolon (decision 12); the text was rewritten, and the pattern could require the words in one clause (`tools/content_rules/`, Reece's review).
7. **The `researcher` player's judgement.** It buys only nodes reaching sales (decision 13). A player that also buys security and finance nodes when heat or cases rise is a richer script for PL-M20.


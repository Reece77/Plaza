# PL-M10: v1 balance (brief)

Dec 12, 2026 · drafted by the PL-M10 session from Reece's instructions of 2026-12-12; **approved by Reece on 2026-12-12: all twelve defaults accepted**

**Goal:** Plaza's first balance pass. Every v1 system is tuned against one table of targets, read on seeds 1-40 with events off and on and with every reference strategy, on sim-core v1.0.0 with exact draws, by PL-M9c's calibration runner. The work runs in four phases, in a fixed order, and each phase closes with a full 40-seed reading before the next starts: **(1) the agency**: the December target choice weights a target's own heat over the level of the products it touches, so enforcement pressure tracks the organisation's noise rather than its product mix, and the agency targets that drifted since PL-M5b are restored; **(2) the economy**: five products, the cut, imports and laundering; **(3) the council, rivals and wars**; **(4) events' frequency band**. Spec §18's three targets get bands and are met: a competent cautious strategy survives most seeds to December 2016; an aggressive one grows faster but is captured or deposed more often; heat bites by year three. Every known miss is met, or re-owned with a reason. The milestone merges as `pl-m10-done` and is tagged Plaza **v1.0.0**.

**ADRs:** PL-0005 (heat), PL-0006 (the agency and its December target choice), PL-0007 (council), PL-0010 (conflict), PL-0003 (two books), PL-0008 (content rules, in full), PL-0009 (streams; no new row), PL-0011 (setting decisions); SC-0011 and SC-0022 (determinism is the contract); TST ADR-0002 · **Spec:** §18 (balance and tuning; v1 targets to December 2016), §13 (heat and the agency), §10 (fronts and laundering), §11.1 (council), §12 (rivals and conflict), §16 (events) · **Rules:** CLAUDE.md §11 (Partner Track's balance, seed and lane rules, its §12, apply by analogy from this milestone, Plaza's first with balance targets) · **Precedent:** TST's balance passes (`tst/balance/`, strategy scripts, known misses), PT-M18 (seeds 1-40, bands as shares of seeds) · **Core:** sim-core v1.0.0 with `RngFactory(..., exact=True)`, as PL-M9b pins it; no further core change · **Depends on:** PL-M9c (balance groundwork) and PL-M9b (sim-core 1.0.0 and exact draws), both merged · **Lane:** A (the spine; runs alone on balance keys)

## Preconditions (state on 2026-12-12)

| Needed | State |
| --- | --- |
| **PL-M9c merged:** the budget planner, the five strategies (cautious, aggressive, launderer, warlord, importer), the rebuilt instrument players, `make calibrate`, `docs/balance-targets.md` with stable target ids, the nightly `calibration` job | **Not merged.** Branch `claude/pl-m9c-balance-groundwork` at `ed06937` holds the planner and rebuilt players only (no `strategies.py`, `calibrate.py` or targets document). Its session reports its 40-seed calibration and the drift readings under way, then its merge. |
| **PL-M9b merged:** sim-core v0.5.0 → v1.0.0, `exact=True`, the draw guard, golden snapshots, state caches and practice seeds re-recorded once, every target in `docs/balance-targets.md` re-read on the new draws | **Not started.** Its session is drafting `docs/tasks/PL-M9b-core-1-0.md`. |
| `docs/balance-targets.md` | Does not exist on `main` (`dd9abc6`). |

So this brief names targets by PL-M9c's scheme (its sub-task 7: `T-M5b-1` and so on). Sub-task 1 confirms every id and reading against the merged document, and any row PL-M9c added joins this brief's table there. **No code until PL-M9b merges** (question 1). PL-M9d (presentation, lane C, on v0.5.0) runs alongside; PL-M10 touches no screen, API route or schema, so the two share only `CHANGELOG.md` and `docs/tasks/README.md`.

## Rules this milestone works under

- **Seeds and shares.** Every target and guard is judged on seeds 1-40, with its band written as a share of 40 (PT CLAUDE.md §12 rule 1, by analogy). A band written on seeds 1-10 converts at the same share (question 3). The seed-variance escape (rule 2) is retired here.
- **Ownership.** Every merged system's keys pass to the next balance milestone (PT §12 rule 6), which is this one. PL-M10 may change any value in `balance.yaml`, and any value tagged **A** in another data file (agency levels in `agencies.yaml`, rival sizes in `rivals.yaml`, event weights under `plaza/data/events/`). Values tagged **S** or **D** (dossier facts and what is derived from them) never change.
- **Strategies.** A strategy that lacks what a sensible player would do is fixed in its script in `plaza/balance/`, never in the game (TST decision rule 2), and recorded with its reason. The instrument players that measure earlier targets keep the moves PL-M9c gave them.
- **No rule changes,** except the two named in sub-tasks 3 (question 4's alternative only) and 9. No schema change, no migration, no new stream row, no new screen or API route.
- **Bands are Reece's.** This brief proposes a band for every target that lacks one. Once approved, none is widened or measured differently without Reece (PT §12 rule 5).
- **Every change recorded.** Each key changed is listed with its value before and after and the reading that moved it.
- **Playtest verdicts are not an input.** They come in PL-M10b.

## Out of scope

- The sim-core upgrade and exact draws (PL-M9b).
- Playtest verdicts and any tuning from them (PL-M10b).
- The roadmap's other PL-M10 items: news-level history 2006-2016, Holiday, History and onboarding (question 2).
- Rule follow-ups that earlier briefs handed to PL-M10 but which change a rule rather than a number (sub-task 11 lists each with a proposed owner).
- The load player (`tests/load.py`) and turn-time readings, which stay as they are so timings remain comparable.
- 30-year targets (PL-M20, v2 balance). The 360-month campaign stays a guard.

## The targets

Proposed bands are marked *(proposed)*. "Instrument" players are PL-M9c's rebuilt reference players; the five strategies are PL-M9c's, with a successor named once one is eligible. Unless a row says otherwise, games run 11 years to December 2016 (question 5) with the agency, rivals and conflict on. Each row is read with events off and on (question 7).

| Id | Target | Band | Measured | Phase | Status at start |
| --- | --- | --- | --- | --- | --- |
| **S-1** | Spec §18: a competent cautious strategy survives | leader neither convicted nor deposed by December 2016 on ≥ 32/40 *(proposed)* | `cautious` | all | new |
| **S-2** | Spec §18: an aggressive strategy grows faster | members and dirty-book revenue to date, both above `cautious`'s at December 2008, on ≥ 32/40 paired seeds *(proposed)* | `aggressive` against `cautious` | 2 | new |
| **S-3** | Spec §18: an aggressive strategy is captured or deposed more often | convicted or deposed by December 2016 on 12-28 of 40 seeds, and on at least 8 more seeds than `cautious` *(proposed)* | `aggressive`, `cautious` | 1, 3 | new |
| **S-4** | Spec §18: heat bites by year three | organisation heat raised or above by December 2008 on ≥ 34/40 *(proposed)*; this is T-M5a-1 on the strategy | `aggressive` | 1 | new |
| T-M5a-1 | PL-M5a: the aggressive organisation is raised by December of year 3 | ≥ 34/40 *(proposed; PL-M5a read 3/3)* | `agency_aggressive` | 1 | per PL-M9c |
| T-M5a-2 | PL-M5a: cautious play stays low | organisation heat low in every December to 2016 on ≥ 36/40 *(proposed)* | `idle` | 1 | per PL-M9c |
| T-M5b-1 | PL-M5b: aggressive draws an investigation in years 3-5 | ≥ 24/40 | `agency_aggressive`, 10 years | 1 | **drifted**: 10/10 at PL-M5b; 22/40 at `89b30f6` |
| T-M5b-2 | PL-M5b: aggressive loses a site or a leader-level member by year 8 | ≥ 24/40 | `agency_aggressive`, 10 years | 1 | **known miss, PL-M10** (PL-M7b decision 25, PL-M7c decision 3): 14/40 at `89b30f6`, 11/40 after PL-M7c |
| T-M5b-3 | PL-M5b: cautious draws at most 2 cases, none past investigation | 40/40 | `idle`, 10 years | 1 | met |
| T-M7b-3 | The nightly campaign reaches December 2035 | seeds 1-10, xfail on seed 6 removed | the nightly's passive game | 1 | **known miss, PL-M10** (PL-M7b decision 28) |
| T-M3c-1 | PL-M3c: named shipments a month | 1-2 at stage 2, 3-5 at stage 3 | `logistics`, 20 years, agency, rivals and events off | 2 | met on seeds 1-10 |
| T-M3c-2 | PL-M3c: the named threshold rises with stage | stage 3's threshold ≥ stage 2's, T-M3c-1 still met | data | 2 | **replaced for now** (Reece, 2026-12-05: PL-M10 restores it) |
| T-M7c-1 | PL-M7c: cocaine the largest line over 2006-2009 | ≥ 38/40 *(question 3)* | `imports`, agency and conflict off | 2 | 35/40 at PL-M7c, 36/40 at PL-M7d |
| T-M7c-2 | PL-M7c: fentanyl over heroin rises from 2013 to 2014-2016 | ≥ 70% of seeds that open fentanyl | `imports`, agency and conflict off | 2 | 25/35 at PL-M7c, 27 at PL-M7d |
| T-M7d-1 | PL-M7d: heavy cut above none in year 1, below over years 4-10 | ≥ 34/40 | `imports` twice per seed | 2 | 35/40 |
| **L-1** | Laundering pays | `launderer`'s clean wealth above `cautious`'s at December 2016 on ≥ 28/40 paired seeds *(proposed)* | `launderer`, `cautious` | 2 | new |
| **L-2** | Laundering at the plausible amount is safe | no front case reaches action by December 2016 on ≥ 36/40 *(proposed)* | `launderer` | 2 | new |
| **L-3** | Laundering above it is not | a front case or an audit by December 2011 on ≥ 24/40 *(proposed)* | `launderer` at 150% of plausible (a probe variant) | 2 | new |
| **P-1** | No product line is a trap | each line a strategy runs has a positive mean margin a lot over 2006-2016 on ≥ 36/40 *(proposed)* | every strategy | 2 | new |
| T-M7a-1 | PL-M7a: passive loses a plaza by year 6 | ≥ 24/40 | `passive` | 3 | met (9/10, 28/30) |
| T-M7b-1 | PL-M7b: the warlord ends its all-out war within 24 months by its own rule | ≥ 24/40 | `warlord` | 3 | met, but always in the first month |
| **W-1** | A war lasts | the warlord's first all-out war runs at least 3 months on ≥ 24/40 *(proposed)* | `warlord` | 3 | new (PL-M7b decision 21) |
| **C-1** | The council keeps a competent leader | `cautious` deposed by December 2016 on ≤ 4/40 *(proposed)* | `cautious` | 3 | new |
| **EV-1** | Events a year | a game's mean: 4-9 for `cautious` and `launderer`, 7-14 for `aggressive`, `warlord` and `importer`, on ≥ 36/40 each *(proposed)* | every strategy, events on | 4 | readings only (PL-M8, PL-M8b) |
| **EV-2** | Critical events | at most 2 in any year and at most 5 in a game, on ≥ 38/40 *(proposed)* | every strategy, events on | 4 | readings only; up to 6 in one aggressive game (PL-M8b follow-up 3) |
| **EV-3** | The director's caps | no breach on 40/40 | every strategy, events on | 4 | guard, met |
| — | Solvency (PL-M9c sub-task 5) | as PL-M9c set it | every planner-driven player | all | per PL-M9c |
| — | Timing | year 30 under 500 ms; 360-month mean under 250 ms | `make check-timing`, alone | end | met |

Each phase re-reads every row, not only its own. A later phase's change that moves an earlier phase's row back out of its band is fixed before that phase closes.

## Sub-tasks (commit after each)

### Start

1. **Start from `main` after PL-M9b** (question 1). Merge `main` into `claude/pl-m10-v1-balance-ut0hzo`, which holds only this brief. Confirm every target id and its "Now" reading against the merged `docs/balance-targets.md`; add this brief's new rows (S-, L-, P-, W-, C-, EV-) with their bands. Extend the runner in `plaza/balance/` with the readings they need (convictions and depositions by date, paired-seed comparisons, front cases and audits, margins a lot by line, first-war length, events and criticals a year), with `--years 11`, and with the `launderer_over` probe variant (L-3). Runner code only: no game change.
2. **Baseline.** One full reading on the merged `main`, seeds 1-40, events off and on, committed as `docs/reports/PL-M10-baseline.md`. It must reproduce PL-M9b's recorded reading, or the difference is explained before any tuning.

### Phase 1: the agency

3. **Own heat over product level** (question 4). In the December target table, a candidate's heat terms (`own_heat`, and `org_heat` for the organisation and rivals) are weighted so that the product-level term's whole range (`priority_bp` × 10,000) is worth less than one heat band (2,000 bp) of the candidate's own heat. Starting proposal: `own_heat_bp` 3,000 → 4,000, `org_heat_bp` 1,500 → 2,000, `priority_bp` 1,500 → 1,000; then `open_line_bp`, `warn_line_bp` and `cases_per_100_budget` retuned so the case count lands where the targets want it. A data unit test holds the inequality, so a later tuning cannot quietly break it.
   - **Reading that it worked:** over every December row of `agency_aggressive` and `idle` on seeds 1-40, the heat terms carry at least twice the priority term's share of utility above the open line; and the instrument `agency_aggressive` played once making only methamphetamine and once only cannabis gives T-M5b-1 within 4 seeds of each other.
   - This also addresses PL-M7c finding 4: rivals trading cocaine and heroin no longer take the year's case capacity on product level alone.
4. **Restore the drifted targets.** Tune the agency (`agency.*`) and heat (`heat.*`) keys until T-M5a-1, T-M5a-2, T-M5b-1, T-M5b-2, T-M5b-3 and S-4 are in their bands. Read the informant line (PL-M5a follow-up e): the share of `aggressive` games with a member approached by 2016, recorded.
5. **The nightly campaign.** Seeds 1-10 through the save to December 2035 with no game over, so seed 6's non-strict xfail is removed; seeds 11-40 read for information (`main`: 1 game over in 40), and a nightly run dispatched on the branch.
6. **Close phase 1:** full reading, committed as `docs/reports/PL-M10-phase-1.md`, with the keys table.

### Phase 2: the economy

7. **Five products, cut, imports, laundering.** Tune `supply`, `market_quality`, `imports`, `books` and `logistics` keys, and the products' A-tagged values, until T-M3c-1, T-M7c-1, T-M7c-2, T-M7d-1, L-1, L-2, L-3, P-1 and S-2 are in their bands.
   - **T-M3c-2:** stage 3's named threshold set at or above stage 2's, as the brief first wrote it. If T-M3c-1 cannot then hold at stage 3, stop and report with both readings: either the band or the threshold rule is Reece's decision.
   - **Readings recorded:** production against headcount (PL-M3b follow-up); named shipments with rivals and events on (PL-M7a decision 18, PL-M8 decision 18); seizure rates by lane and route with the agency on (PL-M7c decision 12); the `importer`'s share of lots in transit at a crossing (PL-M9a follow-up).
8. **Close phase 2:** full reading (`docs/reports/PL-M10-phase-2.md`); phase 1's rows still in band.

### Phase 3: the council, rivals and wars

9. **Tune** the `council`, `rivals` and `conflict` keys until T-M7a-1, T-M7b-1, W-1, C-1 and S-3 are in their bands. Read a new holder's confidence under `cautious` (PL-M5c finding: about 54 falling under 30 in a year with no action) and council confidence with rivals on against off (PL-M7 decision 18). One small fix, the second named exception: PL-M7b's rival AI writes its December war's report line (`rivals_ai._contest`; PL-M8b follow-up 1), so the month's report says a rival opened a war on the organisation.
10. **Close phase 3:** full reading (`docs/reports/PL-M10-phase-3.md`); phases 1 and 2 still in band.

### Phase 4: events

11. **Tune** the `events` keys (count weights, cooldowns, `critical_gap_turns`, and `caps.cash` so a cash effect is felt against a growing organisation, PL-M8 follow-up) until EV-1, EV-2 and EV-3 are in their bands. PL-M8b follow-up 3 (the war crisis up to 6 times in one aggressive game) is settled by EV-2 with existing keys; if it cannot be, a per-rival cooldown is a rule change, re-owned (sub-task 13).
12. **Close phase 4:** full reading (`docs/reports/PL-M10-phase-4.md`); every earlier row still in band.

### Close

13. **Known misses and handed-over follow-ups.** Every row in `docs/balance-targets.md` ends **met**, or **known miss** re-owned to a named milestone with its reason and both readings (question 12). Every follow-up earlier briefs handed to PL-M10 gets a disposition in Decisions made:

    | From | Follow-up | Proposed disposition |
    | --- | --- | --- |
    | PL-M5b (d), (e), (f), (g); PL-M5a (e), (f) | no-action producer captured; site-or-leader at threshold; insolvent reference; tune the agency's and heat's placeholders | phase 1 (rows T-M5b-*, T-M5a-*, nightly); the reference's insolvency is PL-M9c's |
    | PL-M7b decisions 21, 25, 28; PL-M7c decisions 3, 4, 5, 12 | richer warlord; site-or-leader miss; nightly seed 6; drift; shared case capacity; insolvent imports player | phases 1 and 3; PL-M9c's strategies |
    | PL-M3c (Reece, 2026-12-05) | the threshold rises with stage | phase 2, T-M3c-2 |
    | PL-M8 decision 13, follow-up `caps.cash`; PL-M8b readings and follow-up 3 | event bands; cash effects; crisis frequency | phase 4 |
    | PL-M8b follow-up 1 | rival war's report line | phase 3 (sub-task 9) |
    | PL-M5c findings; PL-M6 decision 13; PL-M7 decision 18 | holder confidence decay; council placeholders; confidence with rivals | phase 3 |
    | PL-M3b follow-up; PL-M7c decision 12; PL-M9a follow-up | production against headcount; seizure rates; imports at a crossing | phase 2 readings |
    | PL-M1a, PL-M1b, PL-M2, PL-M3a placeholders | people, pay, hiring, morale, desertion, compartments, territory | tuned only where a target needs it; otherwise unchanged, and their comments say "unchanged at PL-M10: no v1 target reads it" in place of "placeholder until PL-M10" |
    | PL-M8b follow-up 4 | PL-M7a's invariant against PL-M7b's claim-against-claim war (a failing property case, seed 126) | **Reece's decision** (question 8) |
    | PL-M4 follow-ups (a), (b); PL-M5b question 8, follow-ups (b), (c); PL-M8 question 9 | gating other dirty costs on cash; pay owed on departure; valuing inventory; custody and personal work; expulsion as a council loss; colleague relationships | rule changes: re-owned (question 8) |
    | PL-M7d follow-up | harm in more markets | PL-M14 (corridors and markets) |
    | PL-M3b decision 2 | crews counted by skill | PL-M11 (research) |
    | PL-M6 follow-up (d) | holders in the load | not balance: the load stays as it is (Out of scope) |

14. **Comments and data.** Every changed key's comment states its unit and intent and says "tuned at PL-M10"; `docs/data-dictionary.md` is unchanged (no schema change).
15. **Snapshots and saves.** Golden snapshots and the state cache are re-recorded once, at the end, with every key changed listed as the reason in `CHANGELOG.md`. Practice saves are re-pinned by `docs/playtest.md`'s procedure, each with a CHANGELOG line. `determinism` (Linux and Windows agree, PL-M9b's job) stays green.
16. **Turn time.** `make check-timing` alone; readings recorded.
17. **The final reading.** The runner's full output on the merge candidate is committed as `docs/reports/PL-M10-calibration.md`, and `docs/balance-targets.md`'s "Now" and "Status" columns are filled from it.
18. **Nightly** (question 10). The `calibration` job fails when a row that is **met** at merge misses; known misses stay readings.
19. **Plaza v1.0.0** (question 11).
    - `backend/pyproject.toml` (and `frontend/package.json`, if it carries a version) to 1.0.0.
    - A `## [1.0.0]` section in `CHANGELOG.md`.
    - `tag-milestone.yml` also reads a `Release-Tag: vX.Y.Z` trailer, checks it against the package version, and creates the annotated tag once `check` is green on `main`, as sim-core's `release` job does. Cloud sessions cannot push tags.
    - The merge commit carries both `Milestone-Tag: pl-m10-done` and `Release-Tag: v1.0.0`. Both tags are confirmed with `git ls-remote --tags origin`.
20. **Merge.** Decisions made filled, CHANGELOG entry, `docs/tasks/README.md` and the roadmap's status updated. Pull request, merge commit, and the trailers above.

## Acceptance criteria

- [ ] Built on `main` after PL-M9c and PL-M9b: sim-core v1.0.0 with `exact=True`; the baseline reading reproduces PL-M9b's.
- [ ] The December target choice weights own heat over product level: the data test holds, and the two readings in sub-task 3 are recorded.
- [ ] T-M5a-1, T-M5a-2, T-M5b-1, T-M5b-2 and T-M5b-3 are in their bands on seeds 1-40; seed 6's xfail is gone and the nightly campaign passes on a dispatched run.
- [ ] Spec §18's S-1 to S-4 are in their approved bands on seeds 1-40, events on, and read with events off.
- [ ] Every other row of the targets table is in its band, or is a known miss re-owned to a named milestone with its reason and both readings.
- [ ] Every follow-up handed to PL-M10 has a disposition (sub-task 13).
- [ ] Every key changed is listed with before, after and the reading that moved it; S and D data values unchanged (`git diff`).
- [ ] No schema, migration, stream, screen or API change; the only rule changes are those of sub-tasks 3 (if question 4's alternative is chosen) and 9.
- [ ] Golden snapshots, the state cache and practice saves re-recorded once with their CHANGELOG lines; `determinism` green on Linux and Windows.
- [ ] `make check-timing` alone: year 30 under 500 ms.
- [ ] `make check`, `make e2e` and CI's `check`, `e2e` and `determinism` green; the `calibration` job passes on a dispatched run.
- [ ] Merged by pull request with `Milestone-Tag: pl-m10-done`; tags `pl-m10-done` and `v1.0.0` on the remote.

## Manual check (Reece)

Read `docs/reports/PL-M10-calibration.md`: the targets table's verdicts, then the table per strategy. Start a game and play it cautiously for three years, then start another and grow fast: by 2008 the second should be watched by the agency and the first should not. `make practice-saves`: every save reaches its position.

## Questions for Reece (each with a proposed default)

1. **Sequencing.** PL-M9c and PL-M9b are not merged. *Default:* this brief is approved now, and coding starts once PL-M9b merges (it follows PL-M9c). The baseline is then on exact draws and needs no second reading. *Alternative:* start phase 1 on PL-M9c's merge, still on v0.5.0, and re-read everything after PL-M9b. That doubles every reading, and a key tuned on the old draws may move.
2. **The roadmap's other PL-M10 items** (news-level history 2006-2016, Holiday, History, onboarding). *Default:* not in this brief, which is balance only as instructed. They go to PL-M9d or a later milestone of your choosing, and v1.0.0 is tagged at `pl-m10-done` as instructed, without them. *Alternative:* hold the v1.0.0 tag until they land.
3. **Converting seeds 1-10 bands.** *Default:* the same share (6/10 becomes 24/40), except a band of "each of seeds 1-10" (T-M7c-1), which becomes ≥ 38/40. A single tie on 40 seeds would otherwise fail v1; this widens that band, so it is yours to accept. *Alternative:* 40/40.
4. **How own heat outweighs product level.** *Default:* keys only (sub-task 3): the heat weights rise, the priority weight falls, and a data test holds the inequality. A product's level still adds to every candidate that touches it, at most less than one heat band. *Alternative:* a rule change: the priority term becomes a multiplier on the candidate's own heat (`priority × own heat / 10,000`), so a cold target scores nothing for its products. This is closer to "pressure tracks noise", but it changes PL-0006's formula.
5. **Spec §18's bands and horizon.** *Default:* S-1 to S-4 as proposed in the table, read at December 2016 (11 years, as the spec says; about 10% more time than PL-M9c's 10-year default). "Survives" means the leader is neither convicted nor deposed; custody ending in acquittal counts as survival. *Alternative:* PL-M9c's convention: "most" is 24/40, read at December 2015.
6. **The new rows' bands** (L-1 to L-3, P-1, W-1, C-1, EV-1 to EV-3). *Default:* as proposed. *Alternative:* bands you set, or readings only for any row you would rather leave to PL-M10b.
7. **Events off and on.** *Default:* earlier milestones' targets are judged as written, with events off; their events-on readings are recorded, and any row that misses only with events on is listed. Spec §18's rows and the new rows are judged with events on, the game as played, and read with events off. *Alternative:* every row judged both ways.
8. **Rule follow-ups and the claim invariant.** *Default:* the rule changes in sub-task 13's table are re-owned to a new **PL-M10c, v1 rule fixes**, after PL-M10b. In PL-M8b follow-up 4, PL-M7a's invariant stands, and the player's claim waits for the war, fixed in PL-M10c. Until then the property case is recorded as an inherited failure. *Alternative:* re-own each to its v2 milestone, or allow two claims on a plaza fought over.
9. **Strategy fixes.** *Default:* where a strategy lacks what a sensible player would do (for example, `cautious` never lobbying a holder whose confidence is falling), the script gains the move, under TST rule 2, recorded with its reason. *Alternative:* strategies frozen as PL-M9c merged them; misses that follow are known misses.
10. **The nightly after PL-M10.** *Default:* the `calibration` job fails when a row met at merge misses, so v1's balance is guarded; known misses stay readings. *Alternative:* PL-M9c's rule: it fails only on an error.
11. **Tagging v1.0.0.** *Default:* a `Release-Tag: v1.0.0` trailer read by `tag-milestone.yml` (sub-task 19), with the package version at 1.0.0. *Alternative:* you create the tag by hand on the merge commit.
12. **Who owns a known miss after PL-M10.** *Default:* PL-M10b, the next balance milestone, unless the miss needs a v2 system (then that system's milestone, named). *Alternative:* PL-M20, v2 balance.

## Notes for the session

- One full reading is about 70 core-minutes (PL-M9c's estimate, to be measured), about 20 minutes on this container's four cores. Tuning probes run one player on seeds 1-40; full readings close each phase. Any local run over an hour is dispatched as the nightly workflow on the branch (TST rule 7 by analogy), and long runs write to files.
- The players act only on what the screens show; the runner reads hidden values only to score outcomes (convictions, flips), never to decide.
- The content rules bind every new file, comment and report.
- sim-core is used as released. A defect goes to Reece.

## Decisions made

1. **Approval (Reece, 2026-12-12).** The brief was approved as drafted, with all twelve defaults.
2. **Start (2026-12-13).** PL-M9c merged at `a16f718` and PL-M9b at `895b2df`; `main` was merged into this branch then (`617cbad`). Under exact draws, PL-M9b moved none of PL-M9c's 1,030 games, so PL-M9c's readings are this milestone's starting point.
3. **Ids (sub-task 1).** This brief's row names map onto `docs/balance-targets.md`'s ids, which the runner uses:

    | Brief | Id | Brief | Id |
    | --- | --- | --- | --- |
    | S-1 | T-S18-1 | T-M7a-1 (passive) | T-M7b-1 |
    | S-2 | T-S18-2 | T-M7b-1 (warlord) | T-M7b-2 |
    | S-3 | T-S18-4 (new) | T-M7b-3 (nightly) | T-M7b-3 |
    | S-4 | T-S18-3 | T-M7c-2 (fentanyl) | T-M7c-3 |
    | T-M3c-1 | T-M3c-1 (stage 2), T-M3c-2 (stage 3), T-M3c-3 (stage 1) | L-1, L-2, L-3 | T-M10-1, T-M10-2, T-M10-3 |
    | T-M3c-2 (threshold) | T-M3c-4 | P-1 | T-M10-4 |
    | EV-1, EV-2 | T-M10-7, T-M10-8 | W-1 | T-M10-5 |
    | EV-3 | T-M8-1 | C-1 | T-M10-6 |
    | Solvency | T-M9c-1 | Timing | T-G-1 |

    One row is added: **T-M10-9**, sub-task 3's first reading (heat terms carry at least twice the product-level term's utility over the rows at the open line), so the runner reads it every time. The ids must end in a number (`tests/integration/test_calibrate.py`).
4. **Rows PL-M9c added that this brief did not list.**
    - **T-M7b-1 drifted.** The passive player now loses a plaza by year 6 on 12/40 (37/40 at PL-M7b), since PL-M7d's merge. It is phase 3's, with band 24/40.
    - **T-M9c-1's running-loss seeds** are known misses owned by PL-M10 (PL-M9c decision 3). They are phase 2's, since planner players lose money in the start economy (PL-M9c decision 2).
    - **T-M9c-2** (rebuilt players' insolvency) stays a reading.
5. **What the runner reads (sub-task 1).**
    - **Horizon:** 11 years by default (`--years 11`, to December 2016). Rows with a horizon of their own keep it: `m3c` 20 years, and T-M5b-3 counts the cases of the first 10 years. Every other earlier row reads by year, so the longer run does not change it.
    - **Spec §18 and the new rows** are judged on the strategies with events on, with events off shown beside (question 7).
    - **"Convicted"** is the reading's `captured` (a successor chosen, or none). **"Deposed"** is the first month the player stands as a holder.
    - **Clean wealth** is the reading's clean cash plus the leader's pay.
    - **A line's margin a lot** is its revenue less site supply and running costs, haul and tolls, and, for an import, its toll and the producer's bill for the lots that arrived, over the lots sold.
    - **T-M10-3's probe** (`launderer_over`) is the launderer laundering 150% of plausible, events on. It is not a strategy.
6. **Phase 1: the agency (sub-tasks 3-6; `docs/reports/PL-M10-phase-1.md`).** Every phase-1 row is in band: T-M5a-1 36/40, T-M5a-2 40/40, T-M5b-1 40/40, T-M5b-2 29/40, T-M5b-3 40/40, T-S18-3 40/40, T-S18-4 23 against 0, T-M10-9 10.42x.
    - **Why the targets drifted.** The organisation's heat was carried by sites and routes, and the roll-up weighs their hottest and their mean, never their number. So the frozen idle player's lone start field and route read as hot as the aggressive player's average, and its hoarded dirty cash did the rest: the idle player was raised more often than the aggressive one. The frozen aggressive player's lab cannot run hot either, because the player moves its crew away (40%, then 20%, then none by month 36). Frozen players stay as they are (Reece's decision 4).
    - **What was tuned (keys only).** The roll-up's weight moves to the members (`people_bp` 1,500 → 5,000), whose heat now comes mostly from what the organisation does to its plazas: a claim (`claim_bp` 40 → 600) and a heavy tax (`heavy_tax_bp` 60 → 1,800). Contested plazas were left as they were: a rival contesting a lone leader's home is not the organisation's noise, and raising it heated idle players. The cash term falls (floor $250,000 → $1,000,000, cap 10 → 5 points). In the December table, own heat 3,000 → 4,000, organisation heat 1,500 → 2,800 and product level 1,500 → 500, with press, political and intel lowered so the weights still sum to 10,000; the open line 3,000 → 2,500 and capacity 3 → 6 cases per 100 budget points. The case odds lean less on heat (4,000 → 2,500) and more on kind (organisation 2,500 → 1,500, person 3,000 → 1,500, site 4,500 → 6,500), a raid closes a site 85% of the time (70%), and an action reaches the leader 20% of the time (30%). The report has the full table.
    - **The brief's starting weights broke its own inequality.** `priority_bp` must be under a fifth of `own_heat_bp`; 1,000 against 4,000 is not. `priority_bp` is 500, and `test_own_heat_outweighs_product_level` holds the rule.
    - **Product mix.** T-M10-9 also reads the frozen aggressive player making only methamphetamine (`MethOnly`) and only cannabis (`CannabisOnly`), runs of the runner: T-M5b-1 is 40/40 for both. Its row in `docs/balance-targets.md` says so.
    - **Informants (PL-M5a follow-up e).** An approach that does not turn the member leaves no record, so the reading is a member turned by December 2016: `aggressive` 39/40, `cautious` 25/40, the frozen aggressive player 40/40.
    - **The nightly campaign.** Seeds 1-40 played in memory as the nightly plays them all reach December 2035 (`main`: seeds 6 and 36 ended in game over). Seed 6's xfail is removed; the nightly is dispatched on the branch.
    - **Moved outside phase 1.** T-M8-1 reads 3 breaches: one `cautious` game whose leader's custody starts a `succession` storyline while two others run, for 3 months. It is phase 4's (the events caps). T-M7b-2 fell from 34/40 to 26/40, still met; T-M10-2 from 31/40 to 26/40 (phase 2); T-M10-5 from 16/40 to 14/40 (phase 3).
    - **A test's seed.** `tests/unit/test_events_caps.py` reads the director's caps over ten years of PL-M5b's aggressive reference player. On seed 1 that game now ends in 2013 (the leader captured with no successor), so the case reads seed 3, which plays the ten years, as PL-M7d did for the warlord's case (TST rule 5: fix the fixture). Over seeds 1-8 no game breaks a cap. The golden snapshots and the state cache move with these keys; they are re-recorded once, at the end (sub-task 15), so `check` on the pushed branch fails on them until then.
7. **Phase 2 so far: the economy (sub-tasks 7-8; interim, `docs/reports/PL-M10-phase-2-interim.md`).** Not closed: three points wait on Reece (below).
    - **Strategy fixes (TST rule 2).** Each site is crewed to its tier's need, and its crew works as producers; so do the members kept for the root's own site. Cash runs on every open route, and spare couriers crew each route. A planned player lowers its plans while stock piles up or its cash is stranded away from home. The aggressive strategy keeps three vouched searches open, makes at most four offers a month, and makes none while a lab is due. The launderer buys a further front only while its dirty cash is more than its fronts launder in a year. PL-M9c's strategies crewed labs with two couriers (4-7% of capacity), so methamphetamine was a trap, and they left the crewed labs' sales in the markets.
    - **Keys.** `ephedrine_era.cost_bp` 10,000 → 7,000, `p2p_era` 8,000 → 5,600, `synthetic_opioid_era` 10,000 → 8,000, cannabis `ref_price_cents` 20,000 → 26,000, `books.exposure_decay_bp` 300 → 1,000, `rivals.inform.intel_bp` 1,500 → 500. Each comment gives its value before PL-M10.
    - **Reading.** T-M9c-1 is met (one growth seed), and so are T-S18-1 to T-S18-4 (39/40; 33/40; 40/40; 22 against 1), T-M7c-1 39/40, T-M7d-1 39/40, T-M10-3, T-M10-6 to T-M10-9 and every phase-1 row. T-M10-4 reads 36/40 for aggressive, 35 for warlord and 34 for importer; T-M10-2 reads 34-38 across runs; T-M7c-3 reads 27 of 39 against 70%.
    - **Tests.** `tests/unit/test_logistics.py` read cannabis's price as a constant; it now reads `products.yaml`, and the below-threshold consignment is sized from the threshold. `tests/timing/test_turn_time.py` plays seed 2, because seed 1's load campaign ends on turn 203 after phase 1 (the nightly's timing job raised `GameOverError`).
    - **Waiting on Reece.** (a) T-M3c-4 cannot be restored with T-M3c-2 met: whenever stage 3's threshold is at or above stage 2's, stage 3 names 0.57-1.44 a month against 3-5. Both readings are in the report, and the brief says to stop here. (b) T-M10-1's reading (`GameReading.clean`) is documented as clean cash plus the leader's account but reads clean cash only, and the launderer pays its leader each December. Changing it changes how the row is measured. (c) `rivals_ai._inform` lets intel pass `informants.intel_max_bp`, and intel never decays: a rule fix is proposed for PL-M10c, tuned around here.
8. **T-M3c-4 retired (Reece, 2026-12-13).** A means, not an end: the reference player's consignments do not grow with stage, so a value threshold that rises with stage cannot hold T-M3c-2, which stays the target. The runner records the row as retired. Follow-up for PL-M10b: name each month's largest consignments by a count or percentile rule instead of a value threshold.
9. **T-M10-1's reading fixed (Reece, 2026-12-13).** `GameReading.clean` now reads clean cash plus the leader's account, as its comment and the row say; it read clean cash alone, and the launderer pays its leader each December. This corrects the measurement, not the target.
10. **Rivals' informing keeps the intel cap (Reece, 2026-12-13).** Every source of the agency's intel stops at `agency.informants.intel_max_bp` (3,000): informants did, and an informing rival now does too (intel already above it is not lowered). A new key, `agency.informants.intel_decay_bp` (400), takes 4% of each target's intel a month, rounded up, before the month's intel is added, so a lone report halves in about 17 months and stale intel goes. Probed on seeds 1-40: at 500 T-S18-4 read 11 against 0 (one short); at 300, 15 against 0 but T-M10-2 34; at 400, T-S18-4 14 against 0, T-M10-2 35, T-M5b-2 26. `rivals.inform.intel_bp` is back at 1,500. The defector's `contacts_intel_bp` feeds the rival's own intel on the player (its war strength), not the agency's, so the cap does not apply to it; its comment said "agency intel" and now says what it does. Tests: `test_informing_keeps_the_intel_cap`, `test_intel_fades_each_month_and_spent_intel_goes`, `test_the_informant_month_decays_intel_before_adding` and the Hypothesis property `test_decay_never_raises_intel_and_always_reaches_zero`.
11. **T-M10-10, the start pays its way (Reece, 2026-12-13).** On every seed 1-40 the starting position covers its first year's payroll from home-plaza tax and sales, with tolls received left out. Read on the idle instrument (events off), from the first December's dirty-book lines: sales and plaza tax, less supply, site running, logistics and plaza upkeep, less payroll. Before: short on all 40 seeds, not only 21, 22 and 35 (the least margin -$18,443 on seed 29; the start plaza's tax $14-16k a year against payroll $32-45k and logistics $35-50k). Tolls received ($75-434k a year on 37 seeds) hid it. The fix is a new key, `territory.start_tax_bp` 25,000: the start plaza pays 250% of its kind-and-trade tax base, whoever holds it (the crew's home ground). Plaza 4's `trade_bp` stays, because it also sets its garrison and rivals' valuation of it; the 2% toll rate stays. After: 40/40, least margin $3,227 (seed 29). The plaza's Explain names the home-ground share.
12. **Phase 2 closed (Reece, 2026-12-13; `docs/reports/PL-M10-phase-2.md`).** T-M10-4, T-M10-2 and T-M7c-3 are carried to the close: each is met within noise if within two seeds of its band there, otherwise a known miss owned by PL-M10b. At phase 2's close T-M10-4 is met (36-40 for each strategy), T-M10-2 reads 35/40 against 36 and T-M7c-3 25 of 40 scored against 70%. T-S18-4 reads 14 against 0, T-M10-1 40/40 and T-M10-10 40/40. Phase 2 also makes phase 3's named small fix: a rival's war on the organisation now reaches the month's report (`rivals_ai.contest`).
13. **Phase 3 closed (2026-12-13; `docs/reports/PL-M10-phase-3.md`).** New key `agency.targets.rival_size_ref_members` 200 (a rival's size term had read every rival at full size against the player's ref of 50). `conflict.agency.stand_down_stage` action → trial; `war_utility_bp` 250 → 0 and `all_out_utility_bp` 750 → 0; `conflict.endurance.streak` 2 → 3; `conflict.ai.contest_cash_months` 4 → 2; each personality's `toward_player_bp` x1.5; `agency.cases.base_bp.person` 1,500 → 2,200. Readings: T-M7b-1 24, T-M7b-2 29, T-M10-5 24, T-M5b-2 24, T-M10-2 37, T-S18-4 13 against 2; T-M7c-3 26 of 40 (carried by item 12); T-M8-1 29 breaches (phase 4). `test_the_agency_reads_wars` now reads the war terms with nonzero keys, since the shipped values are 0. T-M10-6 reads an empty council (no strategy appoints a holder); the default stands unless Reece decides otherwise: carry it as met with a note to PL-M10b.
14. **Phase 4 closed (2026-12-13; `docs/reports/PL-M10-phase-4.md`).**
    - **T-M8-1's rule (Reece's decision).** All 29 breach months had a third storyline: the leader's capture is a crisis, and sim-core's director starts its `succession` storyline past `events.max_storylines`. No key reached 0. `rival_peak_months` 6 left 10 months on seed 35, where the rival's rise, the investigation and the capture start in months 78-80; the `rival_rise` trigger strength changed nothing. Reece chose a Plaza rule over a measurement change or a known miss. When a crisis leaves more than the cap running, the oldest running rival's rise ends that month as peaked, and its ending is queued (`events_story.make_room`). `rival_peak_months` stays 12. The `rival_peaked` text drops "a year on". It is the third rule change after sub-tasks 3 and 9 (with decisions 10 and 11's), and it is Reece's.
    - **Cash effects (PL-M8 follow-up).** `events.cash_revenue_months` 3 → 12. A growing organisation's major cash effect rises from about 5% to about 18% of a month's revenue. The cautious player's base is its cash and does not change. The `caps.cash` shares are unchanged.
    - **Reading.** T-M8-1 0 breaches; T-M10-7 37-40 in band for each strategy; T-M10-8 40/40 for each (at most 4 critical in a game, which settles PL-M8b follow-up 3); every earlier row as at phase 3. T-M7c-3 reads 26 of 40, two seeds short (item 12).
    - **`main` merged** after the reading: PL-M9d (presentation) and research dossier v2. Neither touches `plaza/sim`, the balance data or the runner, so the reading stands. The final reading (sub-task 17) is taken on the merge candidate.
15. **Handed-over follow-ups (sub-task 13).**

    | From | Follow-up | Disposition |
    | --- | --- | --- |
    | PL-M5b (d)-(g); PL-M5a (e), (f) | no-action producer captured; site-or-leader at threshold; insolvent reference; the agency's and heat's placeholders | settled in phase 1: T-M5a-1/2 and T-M5b-1/2/3 met on seeds 1-40, seed 6's xfail removed, informants read (item 6). The reference's insolvency is T-M9c-1, met |
    | PL-M7b decisions 21, 25, 28; PL-M7c decisions 3, 4, 5, 12 | richer warlord; site-or-leader miss; nightly seed 6; drift; shared case capacity; insolvent imports player | phases 1-3: T-M7b-1/2, T-M10-5, T-M5b-2 met; `rival_size_ref_members` separates rivals' size from the player's (item 13); seizure rates read in phase 2 |
    | PL-M3c (Reece, 2026-12-05) | the threshold rises with stage | retired (item 8); follow-up for PL-M10b below |
    | PL-M8 decision 13, `caps.cash`; PL-M8b readings and follow-up 3 | event bands; cash effects; crisis frequency | phase 4 (item 14): T-M10-7, T-M10-8 and T-M8-1 met; at most 4 criticals in a game |
    | PL-M8b follow-up 1 | a rival war's report line | made in phase 2 (`rivals_ai.contest`) |
    | PL-M5c findings; PL-M6 decision 13; PL-M7 decision 18 | holder confidence; council placeholders; confidence with rivals | read in phase 3 (`docs/reports/PL-M10-phase-3.md`); council keys unchanged; T-M10-6 carried to PL-M10b (below) |
    | PL-M3b follow-up; PL-M7c decision 12; PL-M9a follow-up | production against headcount; seizure rates; imports at a crossing | read in phase 2 (`docs/reports/PL-M10-phase-2.md`) |
    | PL-M1a, PL-M1b, PL-M2, PL-M3a placeholders | people, pay, hiring, morale, desertion, compartments, territory | unchanged, and their comments say "unchanged at PL-M10: no v1 target reads it", except `territory.start_tax_bp` (item 11) |
    | PL-M8b follow-up 4 | PL-M7a's invariant against a claim-against-claim war | question 8's default: the invariant stands; the player's claim waits for the war, fixed in PL-M10c |
    | PL-M4 (a), (b); PL-M5b question 8, (b), (c); PL-M8 question 9 | rule changes | re-owned to PL-M10c, v1 rule fixes (question 8) |
    | PL-M7d follow-up | harm in more markets | PL-M14 |
    | PL-M3b decision 2 | crews counted by skill | PL-M11 |
    | PL-M6 follow-up (d) | holders in the load | not balance: unchanged |

16. **Rows carried to the close (Reece's decision 5).** T-M10-4 reads 37-40 (met). T-M10-2 reads 37/40 (met). T-M7c-3 reads 26 of 40 scored against 70% (28): two seeds short, so **met within noise**. It is left out of `targets.GUARDED`: the nightly reports it without failing on it.

## Follow-ups

- **PL-M10b (playtest balance):**
  - name each month's largest consignments by a count or percentile rule instead of a value threshold (T-M3c-4's retirement, item 8);
  - read T-M10-6 with holders: no reference strategy appoints one, so the council is empty. With PL-M5c's appointment rule the aggressive strategy is deposed on 19 of 40 seeds by 2016 (item 13);
  - T-M7c-3, met within noise at 26 of 40 (item 16);
  - a new holder's confidence falls about 20 points in a year with no action (phase 3's reading).
- **sim-core:** the director starts a crisis's storyline past `max_storylines`. Plaza's `make_room` handles this on the game's side; a core option to cap crisis storylines would let other games share the rule.
- **PL-M10c:** the rule follow-ups of item 15.
- **Reece (design pack):** `docs/roadmap.md` is a copied design-pack file (`test_design_pack.py`), so its PL-M10 row, and rows for PL-M10b and PL-M10c, are for the Claude doc and a fresh copy.
- **Practice saves:** when a pinned seed misses, its periodic backup can race the miss's cleanup ("disk I/O error"), and the next seed's build then finds the save in place (`SaveExistsError`). It happens only on a miss.

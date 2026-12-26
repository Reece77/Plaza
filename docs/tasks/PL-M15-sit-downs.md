# PL-M15: Sit-downs (brief)

Dec 26, 2026 · drafted by the PL-M15 session from Reece's instructions of 2026-12-26; **approved by Reece on 2026-12-26 with all six defaults**

**Goal:** the leader can sit down with four kinds of counterpart and bargain: a rival at war (a truce), a supplier or an Andean producer (price), a rival whose plazas toll the organisation's cargo (the toll), and a council member before a vote (support). Each counterpart has a hidden zone and hidden patience, and a sit-down lasts a few rounds. The player chooses moves and what to ask for; the engine decides the answer. The result is a report line and a term that runs for a set time. Plaza moves from sim-core v1.0.0 to **v1.1.0** for its conversations. **A game in which nobody sits down plays exactly as on `main`.**

**ADRs:** new **PL-0023** (sit-downs; written in sub-task 2); PL-0003, PL-0007, PL-0008 (in full), PL-0009 (append-only), PL-0010 §4, PL-0015, PL-0021 (energy); inherited SC-0002, SC-0008, SC-0022, SC-0023, TST ADR-0005. **Spec:** §2.2, §11.4, §16. **Builds on:** PL-M3b, PL-M5a, PL-M6, PL-M7b, PL-M7c, PL-M8, PL-M14, all merged; `main` at `d59a417`. **Runs beside:** PL-M19c.

The id PL-M15 first named "wars and alliances", which the v2 pack dropped. Reece's instructions reuse it for sit-downs.

## Findings on `main`

1. **sim-core 1.1.0 has no zone and no patience.** `simcore.talks` gives prompts (rounds), a closed move set, hidden receptiveness, skill and personality factors, and an outcome clamped to a step. SC-0023 leaves offers to the game. Plaza therefore builds the zone, the patience and an early close on top, in its own package; no sim-core change is needed. The package is marked experimental, which a tag pin makes safe.
2. **A truce can be asked for without limit.** `propose_truce` has no monthly limit, and each repeat takes a new draw. Clicking until a rival agrees would always beat sitting down (question 1).
3. **PL-M6 already has a "sit-down":** `lobby` with `method: sitdown` adds a flat, certain 0.3 to a member's vote, 3 a meeting, for 5 energy and some personal heat. `propose_truce` is the same idea: one step, no conversation.
4. **No reference strategy uses the council.** In a probe of the five strategies (seeds 1-6, 30 years) none ever seated a holder. All five buy from suppliers, only the importer buys from producers, and wars with the player were few (0-14 months a game). The readings need players that sit down (sub-task 10).
5. **PL-M7b's truce chance is hidden** and computed by one function, `truce_chance_bp`. The zone can be built on it, so a truce is no easier to get than today unless the player talks well.

## The model

Every number is a first value, tagged A, in a new `sitdowns` section of `balance.yaml`.

### 1. What is on the table

Each kind has one term with four steps. The player asks for a step.

| Kind | Who | Steps | The counterpart's base chance reads | Runs for |
| --- | --- | --- | --- | --- |
| **Truce** | the rival in an active war with the player | a truce of 6, 12, 18 or 24 months | `truce_chance_bp` x 1.25, 1.0, 0.7, 0.45 | its months |
| **Supply** | a trading supplier, or a producer that is not refusing the player | supplier: price down 3, 6, 9 or 12%; producer: 4, 8, 12 or 16% | 80, 60, 35, 15%, moved by the record with the player: months ordered, or months paid on time and late; for a producer, also a plaza held in the Andean region | 12 months |
| **Toll** | a rival, not at war with the player, holding a plaza on one of the player's open routes or import lanes | its toll down 15, 30, 45 or 60% | personality and relation | 12 months; ends at once if the two go to war |
| **Council** | a seated member on an open motion the leader may lobby on | 0.15, 0.30, 0.45 or 0.60 added to that member's vote | 95, 75, 45, 20%, moved by confidence | that vote |

A price or toll term multiplies the existing price or toll in one place, so it moves no draw. An allied toll cut (PL-M14) applies first. Explain names each term.

### 2. Zone, patience and rounds

- **Opening** draws once, on new stream row **61 `sitdown`**, key `(kind, subject, member)`: sim-core's own opening draws (2-4 rounds, then receptiveness), then the counterpart's **bar** and its **patience** (2-4). Reloading and reopening in the same month gives the same counterpart.
- **The zone** is every step whose chance, plus the goodwill earned so far, is above the bar. With neutral talk a rival accepts a 12-month truce exactly as often as it accepts `propose_truce` today.
- **Each round** the player picks up to two moves and may ask for a step. The moves are `respect`, `reason` (cites a shown fact), `reassure`, `common_ground` (needs a shared enemy, an alliance or a clean payment record), `press` and `neutral`. sim-core scores them; goodwill moves the zone by at most **25 points** either way.
- **The answer** is one of three phrases: agreed, not that far (one step outside), or far from it.
- **An agreed step stands.** The player may close on it, or ask for more and risk it.
- **Patience** falls by 1 for a refused ask, by 2 for one far outside, and by 1 for `press`. At 0 the counterpart leaves and **nothing is agreed, a standing step included**.
- **Closing** ends a sit-down at any time with the standing step or with nothing. A sit-down still open at Continue closes the same way.

### 3. What it costs

- **Energy:** 10 of the leader's 60 a month (council: PL-M6's 5, and its limit of 3 a meeting).
- **Heat:** PL-M5a's `sitdown_bp` on the leader, for every kind.
- **Waiting:** the same counterpart will not sit down again for 6 months, or 12 after leaving. A rival that leaves also takes 5 points off the relation.
- **Custody:** in custody only council sit-downs are possible, at PL-M5b's reduced share. A deposed player cannot sit down.

### 4. Hidden values and words

- Hidden: the bar, patience, chances, goodwill, receptiveness, skill and personality factors. All are `hidden_field()`s. The API and prompts read a `SitDownView` built on sim-core's `TalkView`.
- The view shows rounds left, the moves played, the answers, the standing step, and a mood word worded **only from what the player did** (refused asks and presses), never from the patience left.
- An answer does tell the player something about the zone. That is the bargaining itself; no number, chance or range is served.
- **Text:** round answers are fixed template lines. The end of a sit-down writes one inbox report, a new text kind `sitdown_report`, through the template adapter by default. If the player has chosen Claude in Settings, it words that report from public facts only, checked by PL-M8's validator, with the template as fallback. It never scores a move.

**Content rules (PL-0008).** A sit-down is moves by name, an answer and a term. Reports say what was agreed or that nothing was. No place, threat, scene or method is described; `press` is firmness in bargaining and its text says no more. Every counterpart is generated.

## Rules for this milestone

- **No sit-down, no change:** every other sub-state, ledger balance and log line equals `main`'s.
- No existing balance key is retuned. No money changes hands at a sit-down (question 2).
- **Lanes.** PL-M19c has not pushed its brief yet, so its area is taken from its instructions: `.github/`, `Makefile` test targets, the calibration runner (`plaza/balance/calibrate.py`), `run_action` in `plaza/db/saves.py`, the People list, the `getOrganisation` and `getSeats` routes, and the Help drawer. This lane edits none of them. I read its brief when it is pushed and adjust. The generated API client is regenerated by whichever lane merges second. Shared indexes take appended lines only.

## Out of scope

- Buying a truce, tribute to or from a rival, supply volumes, credit, reliability or new suppliers as terms.
- Alliances, financiers, officials and recruits as counterparts; rivals asking the player to sit down (PL-M7b's truce offers stay as they are).
- Sit-downs held by a seat or an area owner (PL-M17); free text typed by the player.
- Tuning beyond this section, and any change to sim-core. No stubs for any of these.

## Sub-tasks (commit after each)

1. **sim-core v1.1.0.** The pin and lock file only. Golden snapshots, state cache, v1 window and no-reach record must pass **unchanged**; if one moves, I stop and report.
2. **ADR PL-0023 and data:** the ADR and its index row, stream row 61 in PL-0009's table, the `sitdowns` section with its validators.
3. **State:** `plaza/sim/sitdowns/` with a `sitdowns` sub-state (the open sit-down, running terms, waits, results); migration `0026_sitdowns` (schema v26); data dictionary. Older saves load with none.
4. **The engine:** opening, zone, rounds, patience, closing.
5. **Truce and council,** through `end_war` and the member's seat.
6. **Supply and tolls,** through `unit_cost_cents`, producers' prices and rivals' tolls, on routes and import lanes.
7. **Costs:** energy, heat, waits, custody and standing; expiry in the month.
8. **API, CLI and text:** actions `open_sitdown`, `sitdown_round` and `close_sitdown` through `POST /actions`; `GET /sitdowns`; the report kind; `plaza inspect`.
9. **Front end:** a Sit-downs screen (who will sit down, the conversation, running terms, past results), opened also from War, Supply chain, Shipments and Council; help and navigation entries; keyboard use; e2e `m15.spec.ts`; a practice save `pt-sitdown`.
10. **30-year readings** (below).
11. **Verify, document, merge.**

## 30-year readings for PL-M20

Seeds 1-40 to December 2035, events on, from a new module `plaza/balance/sitdown_readings.py`, so the runner PL-M19c is changing is untouched. Each of the five strategies is played plain and with a **sit-down overlay** that sits down whenever it can, asks for the second step first and closes on what stands. The overlay reads only what the player sees. For the council, `cautious` also appoints a holder when it can and is played twice: quick lobbying against sit-downs. That is 480 games, about 35 minutes on four processes from the probe's timing, split into parts.

| Id | Reading |
| --- | --- |
| T-M15-1 | sit-downs held, agreed and walked out of, by kind and strategy |
| T-M15-2 | months at war with the player and truce length, plain and overlay |
| T-M15-3 | supply, import and toll cost a lot, plain and overlay |
| T-M15-4 | December motions passed, quick lobbying against sit-downs |
| T-M15-5 | survival at December 2025 and 2035, and leader heat, plain and overlay |

They go in `docs/balance-targets.md` as readings without bands, with a report in `docs/reports/PL-M15-readings.md`.

## Acceptance criteria

1. Plaza pins `v1.1.0`, and sub-task 1 moves no recorded result.
2. With no sit-down, 360 months equal `main`'s in every other sub-state, balance and log line: the empty game (seeds 1-3) and `cautious` (seed 1), and the five strategies (seeds 1-3) nightly. Golden snapshots and the state cache are re-recorded once, only because the sub-state is added, with the reason in `CHANGELOG.md`.
3. Each of the four kinds can end agreed, closed with nothing and walked out of, with its effect, expiry and Explain tested.
4. With neutral moves, a 12-month truce is accepted at `truce_chance_bp`'s rate (seeded test).
5. Properties (Hypothesis), for any moves and asks: goodwill stays within its step, no term leaves its table, patience never rises, a sit-down always ends, every entry balances.
6. No hidden value reaches the API, a log line, an error message or a prompt: a full dump test, and `MockLLMAdapter` tests that include a hostile draft.
7. The same seed and actions give the same sit-down; opening one moves no other system's draws in that month.
8. Every v1 target keeps its verdict on seeds 1-40; T-M15-1 to T-M15-5 are recorded.
9. Year 30 stays under 500 ms a month.
10. `make check`, `make e2e` and CI's `check`, `e2e` and `determinism` are green; the content guard passes unweakened, with any new term listed for Reece; the merge commit ends with `Milestone-Tag: pl-m15-done` and the tag appears.

## Manual check (Reece)

Open `pt-sitdown`. From War, sit down with the rival, ask for 12 months, then push for 18 and read the answer. From Supply chain, sit down with a supplier, close on a cut and find it in the price's Explain next month. In November, sit down with a council member and watch the predicted range move. Push one counterpart until they leave, and read the report.

## Questions for Reece (each with a proposed default)

1. **Today's quick actions.** *Default:* keep both. `propose_truce` and the flat lobbying sit-down stay as "send word", with today's results, because the reference strategies use the first; but a truce may be proposed only **once a month in each war**, which closes finding 2. The reference strategies propose at most once a month, so no reading should move. *Alternative:* the screens offer only the conversation, and the quick actions remain for scripts.
2. **Money at the table.** *Default:* none; the only terms are the four in the table. *Alternative:* the player may add dirty cash to move a rival's zone, which needs a new account and its own balance work.
3. **Walking out.** *Default:* a standing step is lost too, so pushing on is a real risk. *Alternative:* the standing step is kept, and pushing costs only the wait.
4. **Tolls.** *Default:* the rival's toll on the player's cargo only. *Alternative:* also the toll the player charges that rival, as something to give in return.
5. **Which council votes.** *Default:* every motion PL-M6 lets the leader lobby on, so December's agenda and also a challenge or an alliance vote. *Alternative:* December's agenda only, as your instructions word it.
6. **Claude's part.** *Default:* it may word the final report only. *Alternative:* the player may also type free text, which Claude sorts into the listed moves, as Partner Track does.

## Decisions made

By the session, within the approved brief. The design ones are in ADR PL-0023.

1. **Council support is a term in the `sitdowns` sub-state**, keyed by motion and member, not a new field on the motion's seat, so the council's records and tables are unchanged.
2. **A rival that has offered a truce** accepts the usual one, or a shorter one, from the start; if it leaves the table, its offer goes with it.
3. **A producer's cut starts with next month's offer** and covers 12 offers, because this month's was already made.
4. **A new agreement replaces the one that runs** on the same subject.
5. **The wait is kept per counterpart:** a rival's covers truce and toll, and a member's every motion.
6. **Each fact is named once** in a sit-down, and topics turn with the month and the counterpart, without a draw.
7. **Rivals that toll us** include those holding an import lane's plaza once the player has bought an import.
8. **A sit-down that the month overtakes** (the war ended, or a war began) closes with nothing.
9. **The mood word** comes only from the refused asks and presses on the player's own screen, never from the patience left.
10. **The council reading is played by `importer`, not `cautious`.** `cautious` never holds a plaza beyond its home, so it can seat no one and the brief's T-M15-4 would have been empty.
11. **A second, sparing overlay was added to the readings.** The brief's overlay sits down whenever it can, up to six times a month, and the leader's heat from it ends most of those games. The sparing overlay holds at most one a quarter. That makes 680 games, not 480.

## Acceptance evidence

1. **Pin.** `tests/unit/test_core_pin.py`; sub-task 1 (`7469b47`) moved no golden snapshot, state cache, v1 window or no-reach record.
2. **No sit-down, no change.** The no-reach record, taken before this milestone, passes unedited: the empty game (seeds 1-3) and `cautious` (seed 1) in `check`, and the five strategies (seeds 1-3) in the nightly (run 51897439522). The re-recorded snapshots differ only in the `sitdowns` digest and the whole-state digest.
3. **Each kind, each end.** `tests/unit/test_sitdowns.py` (truce, supplier, producer, toll, council; agreed, closed, walked out; expiry) and `tests/unit/test_sitdown_views.py` (Explain).
4. **PL-M7b's chance.** `test_neutral_talk_accepts_the_usual_truce_at_pl_m7bs_chance`.
5. **Properties.** `tests/property/test_sitdowns.py`.
6. **Hidden values.** `test_nothing_hidden_leaves`, `test_a_hostile_draft_is_refused_and_changes_no_state`, `test_the_screen_is_the_same_whatever_the_hidden_draws` and `tests/unit/test_prompts_hidden.py`.
7. **Draws.** `test_the_same_seed_and_moves_give_the_same_sit_down` and `test_a_sit_down_moves_no_other_systems_draws_that_month`.
8. **Targets.** The 1,470 calibration games on seeds 1-40 are identical to `main`'s (`docs/balance-targets.md`, "Not moved at PL-M15"). T-M15-1 to T-M15-5: `docs/reports/PL-M15-readings.md`.
9. **Turn time.** `make check-timing`, alone: the slowest year-30 month is 298 ms (every region live, 18 rivals).
10. **Checks.** `make check` and `make e2e` locally, and CI on the pull request. No term or pattern was added to the content guard, and no allow marker.

## Follow-ups

- **PL-M20:** the heat of a sit-down against what it saves; suppliers that nearly always agree; the council, where lobbying by word passes more motions than sitting down (report, "What PL-M20 should know").
- A reference player that pushes for the higher steps, so that PL-M20 can read the risk side of a sit-down.

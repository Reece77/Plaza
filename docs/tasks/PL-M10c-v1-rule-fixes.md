# PL-M10c: v1 rule fixes (brief)

Dec 19, 2026 · drafted by the PL-M10c session from Reece's instructions of 2026-12-19; **approved by Reece on 2026-12-19: all eleven defaults accepted**

**Goal:** the rule follow-ups that PL-M10 handed on (its decision 15, from question 8) are fixed in the v1 game, each with a test. There are five: (1) the player's claim on a plaza a rival already claims waits for the war, so PL-M7a's invariant (no two organisations claim one plaza) holds again; (2) the dirty book's other costs are limited by dirty cash, as payroll is, and pay owed to a member who leaves is settled when they go; (3) product inventory is valued in the books; (4) a leader in custody does their own work at custody's share; (5) colleague relationships are adopted. None of these is a retune. Every row in `docs/balance-targets.md` stays met or within noise on seeds 1-40, events off and on. The milestone merges as `pl-m10c-done` and is tagged Plaza **v1.0.1**.

**ADRs:** PL-0003 (two books), PL-0004 (territory), PL-0006 (the agency; custody), PL-0007 (council), PL-0010 (conflict), PL-0008 (content rules, in full), PL-0009 (streams; no new row), SC-0008 (hidden values), SC-0011 (determinism is the contract) · **Spec:** §2.1 and §2.3 (the leader), §10 (books), §11.1 (council), §12 (rivals and conflict), §13 (custody), §16 (events) · **Sources:** PL-M10 decision 15 and follow-ups; PL-M8b follow-up 4 and decision 16; PL-M4 question 6, decision 9 and follow-ups (a), (b); PL-M3b question 4; PL-M5b question 8, question 11, decisions 4 and 7, follow-ups (b), (c); PL-M6 question 8; PL-M8 question 9 · **Rules:** CLAUDE.md §11 (Partner Track's §12 by analogy: rule 4 for a row that moves out of band, rule 5 for bands) · **Core:** sim-core v1.0.0 with `exact=True`, as pinned; no core change. `simcore.events.colleagues` is used as released · **Depends on:** v1.0.0 (`pl-m10-done`) and PL-M13 (`pl-m13-done`), both merged · **Lane:** A (the spine). PL-M17 (delegation) runs beside it.

## Where this milestone starts (state on 2026-12-19)

| Item | Source | State on `main` (`53c04ce`) |
| --- | --- | --- |
| 1. Claim against claim | PL-M8b follow-up 4; PL-M10 question 8 | `territory_actions.assign_unit` opens a war on a rival's claim and then lays the player's claim beside it, so two organisations claim one plaza. **The recorded case (seed 126, crew 1 to plaza 1, January 2008) now passes on `main`:** PL-M10's tuning moved that world, so rival 100 no longer claims plaza 1 then. The defect stands: the same move fails the invariant on seed 2 (crew 1 to plaza 1, January 2008; rival 104) and seed 3 (crew 2 to plaza 1, January 2007; rival 100), found by a scan of seeds 1-3. Rivals never claim a plaza the player claims (`rivals_ai`, the "unclaimed" check), so only the player's side is at fault. |
| 2a. Other costs gated on cash | PL-M4 question 6, follow-up (a) | Only payroll and financiers' instalments are limited by dirty cash. Supply, site running, haul and cash runs, plaza upkeep, patronage and a war's monthly cost can drive dirty cash below zero. The solvency reading counts "cash below zero" as one cause of an insolvent month. |
| 2b. Pay owed on departure | PL-M4 decision 9, follow-up (b) | A member who leaves keeps their row in `Books.owed`. `settle_owed` goes on paying it when cash allows, and each row counts in the council's "members owed" term. |
| 3. Inventory valued | PL-M3b question 4; PL-M5b question 8 | Product is held in lots only; `D1100_product_inventory` is declared and never posted. Supply and site running are costs the month they are paid. Seized and stolen product moves no money. |
| 4a. Custody and personal work | PL-M5b question 11, decision 4, follow-up (b) | In custody, only the leader's lobbying is scaled (`council.custody_influence`, used once, in the vote's lobby term). The leader still counts at full weight in a site's crew, a route's crew, a plaza's presence and the leadership term of members' morale. |
| 4b. Expulsion as a council loss | PL-M5b decision 7, follow-up (c) | **Already fixed by PL-M5c** (its decision 4): `"expelled"` is in `council.LOSS_REASONS`, and `test_an_expulsion_counts_as_a_loss_in_the_holders_plaza` holds it. PL-M10's table listed it again by mistake. Question 6. |
| 5. Colleague relationships | PL-M6 question 8; PL-M8 question 9 | Not adopted. sim-core v1.0.0 ships `simcore.events.colleagues` (pairs, start from temperament, drift, labels), and `EventsState` has a `colleagues` field, but `plaza.db.events_io` refuses any pair ("Plaza keeps no ... colleague pairs"). The council's relationship term reads the holder's loyalty, from its revealed midpoint, plus the appointment bonus. One template choice targets a `pair` (`rising_star` C). |

## Rules this milestone works under

- **Rules, not numbers.** No existing key in `balance.yaml` or any data file changes value. New keys are added only where a fix needs one, each with its unit and intent. Values tagged S or D never change.
- **Calibration is a check, not a goal.** PL-M9c's runner (`make calibrate`, seeds 1-40, events off and on) reads every row before the first fix, after each fix, and on the merge candidate. "Within noise" is PL-M10 decision 12's rule: within two seeds of the band. **If a fix moves a row out of band, beyond noise, I stop and bring you the table** (PT §12 rule 4), rather than retune.
- **Measurement.** No target's band or way of measuring changes without you (PT §12 rule 5). Question 3 asks one such question.
- **Determinism.** No new stream row; no draw is added, removed or reordered except where a fix changes what happens (a site that cannot pay for supply draws no quality for lots it does not make). Golden snapshots and the state cache are re-recorded once, at the end, with a CHANGELOG line per fix. `tests/determinism/` (Linux and Windows agree) stays green.
- **Hidden values.** Nothing new reaches the API, Explain or a prompt except shown values: relationship labels, inventory value (a book balance), and amounts paid or written off.
- **Lanes.** PL-M17 (delegation, branch `claude/cool-brahmagupta-sqy5rc`) is in progress and touches `actions.py`, `data_models.py`, `errors.py`, `state.py`, `streams.py`, `turn.py`, `events_data.py`, `events_texts.py`, `balance.yaml`, `db/models.py`, `db/rows.py`, `db/state_io.py`, `docs/data-dictionary.md`, migration `0018_automation`, the golden snapshots and the state cache. I do not touch its `plaza/sim/automation/` package, its routes, screens or ADR. In shared files I add lines and do not rewrite PL-M17's; the one exception is `turn.py`, where three phase bodies gain a dirty-cash argument (question 9). PL-M13 has merged (`pl-m13-done`); its history files and the world phase are left alone. `main` is brought in by merge commit, never by rebase or force-push.

## Out of scope

- PL-M10b's feel items: counting named shipments by rank, holders in the reference strategies, a holder's confidence decay. They wait for the playtest.
- Retuning any key, here or in another system, to absorb a fix's effect (stop instead, as above).
- Behaviour tags for members (Plaza has none), so relationships get no monthly tag push. Relationships between rivals' people, and between the player's members and a rival's.
- Anything in v2: research, delegation (PL-M17), corridors, wars and alliances beyond the claim fix, corruption, the leader's life (PL-M18).
- A depreciation rule for sites, or valuing fronts at anything but their book value.

## Sub-tasks (commit after each)

### Start

1. **Brief and branch.** This brief, approved, on `claude/modest-tesla-ij0jfu` from `main` (`53c04ce`).
2. **Baseline.** One full reading on `main`, seeds 1-40, events off and on, committed as `docs/reports/PL-M10c-baseline.md`. It must reproduce `docs/reports/PL-M10-calibration.md` on every 2006-2016 row (PL-M13's v1 window guard says the history change did not move that window), or the difference is explained before any fix.

### The fixes

3. **The claim waits for the war** (item 1; question 1).
   - `assign_unit` on a plaza a rival **claims** opens the war (or adds the plaza to the player's war on that rival) as now, and lays **no** player claim. The unit works the plaza; its presence counts in the war's strength, as now.
   - When the war leaves that plaza: if the player took it, the player holds it at the capture control (PL-M7b's `_change_hands`, unchanged); if the rival's claim is gone and the plaza is unaligned and unclaimed, the player's claim starts that month (`claim_started`), provided the unit still works it; if the rival still claims or holds it, the unit is withdrawn and the month's report says the claim could not be made.
   - Tests: a unit test of each ending; the property `test_a_campaign_keeps_the_rivals_invariants` gains `@example`s for seed 126 (as recorded) and the two reproducing cases (seeds 2 and 3, the yearly lists above), so CI meets them every run. Both new examples fail on `main` and pass here.
   - PL-0010 gains an amendment: "a claim meeting a rival's claim waits for the war".
4. **Other dirty costs gated on cash** (item 2a; questions 2 and 3). Each phase that spends dirty cash on its own spends only what dirty cash covers at that point in the month, in phase order, and an unpaid cost is not owed: what it would have bought does not happen.
   - **Production:** a site buys supply and pays its running cost only while cash covers them, in site id order; a site that cannot pay its running cost stands idle for the month (no output, no running cost, its crew still paid by payroll); a site that can pay running but not all its supply makes what the supply bought.
   - **Logistics:** haul and tolls for cargo leaving home, and cash runs, are paid lot by lot while cash covers them; cargo not paid for stays in the home stock.
   - **Territory:** plaza upkeep and patronage are spent up to cash, in plaza id order; control and loyalty drift on what was spent.
   - **Conflict:** a war's monthly spending is capped at dirty cash; the shortfall lowers the war's spending term as a lower setting would.
   - Unchanged: payroll and instalments (already gated), producers' bills (owed, with due dates), the holders' share (taken from what their plaza earns), seizures, theft and audit penalties (losses, not choices), and player actions that spend (they already refuse without the cash).
   - Each gate writes one report line a month naming what went unpaid. Each gated amount has an Explain line ("not paid: dirty cash ran out").
   - Tests: a unit test per gate; Hypothesis property: over 360 months of random actions, dirty cash never ends a phase below zero because of a gated cost, and every entry still balances.
   - PL-0003 gains an amendment: the costs gated, their order, and that unpaid costs are not owed.
5. **Pay owed settled on departure** (item 2b; question 4). When a member leaves for any reason (deserted, defected, expelled, arrested, lost in conflict, laid off), their owed pay is settled at once if dirty cash covers it, and otherwise written off: debit `D2200_pay_owed`, credit a new dirty income account `D4900_pay_written_off`. Their row leaves `Books.owed`, so the council no longer counts them and `settle_owed` no longer pays them. The departure's report line names the amount paid or written off. Tests: each branch; the property "pay owed never negative and clears when cash allows" extended with "no departed member is owed".
6. **Inventory valued in the books** (item 3; question 5).
   - Each product carries a mean cost a lot (lot-weighted, integer cents): production adds the month's supply and running cost of the sites making it over the lots they made; an import adds its price and toll over its arrived lots.
   - At the end of the books' month, `D1100_product_inventory` is set to every lot the organisation owns (home stock, cargo in transit, lots at a market unsold, imports arrived) at that product's mean cost. The change posts against a new dirty equity account, `D3200_inventory_reserve`, so no cost line, no cash balance and no planner input moves.
   - A seizure, theft or loss of product names the value lost at cost in its report line; the reserve falls at the month's end.
   - The Books screen shows the inventory balance with Explain by product (lots × mean cost, summing to the balance).
   - Persistence: one column on the product stock row for the mean cost (Alembic, question 8); `docs/data-dictionary.md` updated.
   - Tests: unit tests of the mean cost, the month-end entry and Explain; Hypothesis property: inventory equals lots × mean cost every month, and each book still balances (assets = liabilities + equity).
   - PL-0003 gains an amendment for valuation.
7. **Custody and personal work** (item 4a; question 7). In custody, the leader's own work counts at custody's share (`custody_influence`: `influence_bp`, or `extradition_influence_bp` in the extradition era) wherever the leader is counted as a worker or a leader: a site's crew weight, a route's crew weight, a plaza's presence weight, and the leadership term of members' morale. Lobbying stays as it is. Explain on each shows "the leader in custody". Tests: each term at liberty and in custody, before and after the extradition shock. PL-0006 gains an amendment.
8. **Expulsion as a council loss** (item 4b; question 6). Already met by PL-M5c. I re-run its test and record it here; no code.
9. **Colleague relationships** (item 5; question 10).
   - sim-core's `colleagues_month` runs each month in the people phase over pairs that work together: each member and the leader of their unit, and each seated holder and the leader. A pair forms at its start value from the two temperaments; with no tags, it drifts back toward its start; it is dropped when either person leaves. No draw.
   - `balance.yaml` gains `events.colleagues` (sim-core's `ColleaguesBalance`: start base, per-temperament term, clamp, drift, label bounds, range; an empty tag push), each with its unit and intent.
   - Events: `rising_star`'s C choice ("learn from the leader") also raises the pair's value; two new minor templates in `members.yaml`, **a clash** (a pair at strained or below) and **a bond** (a pair at good or above), each with an offline template, a cautious first choice, effects on the pair's relationship and morale only, and text checked by the content-rules guard. Pair events name the pair's label, never its value.
   - The council's relationship term reads the holder-leader pair's **label**, mapped to the same span (`relationship` 10) at each label's midpoint, in place of loyalty; the appointment bonus stays. Explain names the label. A holder with no pair yet reads neutral.
   - The Person screen shows the member's relationship with their unit leader and with the leader, as labels.
   - Persistence: a colleague-pair table (Alembic, question 8), through PL-M3a.1's row sync; `events_io`'s refusal goes. `docs/data-dictionary.md` updated. API and client regenerated.
   - Tests: pairs form, step and drop; labels; the council term by label and Explain summing; the two templates' triggers and effects; the hidden-values guard (no value, only labels, in views, Explain and prompts); Vitest for the label; the e2e Person spec extended.
   - PL-0007 gains an amendment.

### Close

10. **Readings.** After each of sub-tasks 3-7 and 9, one full reading, so any row that moves is tied to its fix. The merge candidate's reading is committed as `docs/reports/PL-M10c-calibration.md`, with each fix's reading in a table beside the baseline, and `docs/balance-targets.md`'s "Now" column refreshed. Any row out of band beyond noise: stop and report (Rules).
11. **Snapshots and saves.** Golden snapshots and the state cache re-recorded once, after the last fix, with one CHANGELOG line per fix. Practice saves re-pinned only if a pinned seed misses (`docs/playtest.md`'s procedure), each with a CHANGELOG line.
12. **Timing.** `make check-timing` alone: year 30 under 500 ms, readings recorded.
13. **Plaza v1.0.1.** `backend/pyproject.toml` and `frontend/package.json` to 1.0.1; a `## [1.0.1]` section in `CHANGELOG.md`. The merge commit carries `Milestone-Tag: pl-m10c-done` and `Release-Tag: v1.0.1`; both tags confirmed with `git ls-remote --tags origin`.
14. **Merge.** Decisions made filled; `docs/tasks/README.md` gains this brief's row; pull request, merge commit, trailers above.

## Acceptance criteria

- [ ] A player's claim never stands beside a rival's: the three `@example`s pass, the two new ones fail on `main`, and the endings are unit-tested.
- [ ] Every gated cost is paid only from dirty cash on hand; unpaid costs are reported and explained; the property holds.
- [ ] A departing member's owed pay is paid or written off on departure, and nobody who has left is owed.
- [ ] `D1100_product_inventory` holds every lot owned at its product's mean cost each month, against `D3200_inventory_reserve`; no cost or cash balance changes because of it; Explain sums to the balance.
- [ ] In custody the leader's crew, presence and leadership count at custody's share, in both eras.
- [ ] Expulsion as a council loss: PL-M5c's test passes, recorded.
- [ ] Colleague pairs form, drift, drop and persist; the council's relationship term reads the holder-leader label; two pair events pass the content rules; no relationship value leaves the engine.
- [ ] Every row of `docs/balance-targets.md` met or within noise on seeds 1-40, events off and on, read before the first fix, after each fix and on the merge candidate.
- [ ] No existing key changed; no new stream row; migrations and the data dictionary in step.
- [ ] Golden snapshots and the state cache re-recorded once, with a CHANGELOG line per fix; practice saves re-pinned only if needed.
- [ ] `make check-timing` alone: year 30 under 500 ms.
- [ ] `make check`, `make e2e` and CI's `check`, `e2e` and `determinism` green.
- [ ] Merged by pull request with `Milestone-Tag: pl-m10c-done` and `Release-Tag: v1.0.1`; tags `pl-m10c-done` and `v1.0.1` on the remote.

## Manual check (Reece)

Start a game, send a crew to a plaza a rival claims, and watch the war: the Territory map shows no claim of yours there until the war ends. Run dirty cash to zero (buy fronts and launder hard): the month's report names what went unpaid and the cash stays at or above zero. Open Books: the product inventory line, with Explain by product. In `pt-captured`, the Explain on a crew's weight names the leader in custody. In `pt-council`, a holder's Explain names their relationship with the leader.

## Questions for Reece (each with a proposed default)

1. **When the waiting claim resolves.** *Default:* as sub-task 3: taken by the war, the player holds it; the rival's claim gone and the plaza free, the claim starts then if the unit still works it; the rival's claim still standing, the unit is withdrawn and the report says so. *Alternative:* the unit stays as a standing claim-in-waiting, which starts whenever the plaza comes free.
2. **What "gated" means, and in what order.** *Default:* as sub-task 4: phase order is spending order (production, logistics, territory, conflict), within a phase by id; an unpaid cost is not owed and what it would buy does not happen. *Alternative:* the month's payroll is reserved first, so production and logistics spend only cash above the pay bill.
3. **The solvency reading (T-M9c-1, T-M9c-2).** Once costs are gated, dirty cash no longer falls below zero, so the cause "cash below zero" can no longer fire, though the same distress shows as unpaid costs. *Default:* the reading counts "a gated cost unpaid" as that cause's successor, so the row measures what it measured. This is a change to how a target is measured, so it is yours. *Alternative:* the reading is left as written, and the row is judged on pay owed and overdue bills alone.
4. **Owed pay on departure.** *Default:* settled from dirty cash if it covers the debt, otherwise written off to `D4900_pay_written_off`, for every reason of leaving. *Alternative:* always written off (nobody is paid after leaving), or kept owed (today's behaviour, made deliberate).
5. **How inventory is valued.** *Default:* lot-weighted mean cost by product, revalued at the month's end against a dirty equity reserve, so no cost line, cash balance, planner input or reading moves. *Alternative:* full cost of sales: production costs go to inventory and leave as a cost of sales when lots sell and as losses when they are seized. That is the textbook method, but it moves supply and running costs between months, which changes T-M10-10's first-year lines, T-M10-4's margins and the planner's month of costs.
6. **Expulsion as a council loss.** *Default:* recorded as met by PL-M5c (decision 4), no work. *Alternative:* none proposed.
7. **Custody and personal work.** *Default:* the leader's crew, presence and leadership count at custody's share (5,000 bp; 2,500 bp in the extradition era), as your PL-M5b question 11 default said of "personal work". *Alternative:* the leader works nothing from custody (crew and presence 0), and only leadership counts at custody's share.
8. **Migrations beside PL-M17.** Two schema changes (the stock's mean cost; colleague pairs) in one revision. *Default:* written on the head current when built; whichever of PL-M10c and PL-M17 merges second re-parents its revision onto the other's (a new revision, never an edit to an applied one), as PL-M8 did with PL-M7b. *Alternative:* reserve numbers now (`0018_automation` for PL-M17, `0019_rule_fixes` here).
9. **`turn.py` beside PL-M17.** The production, logistics and territory phase bodies must be given dirty cash, which changes three existing lines in a shared file. *Default:* those three lines change; nothing of PL-M17's is touched, and the merge resolves any overlap. *Alternative:* strictly appended lines: the three phases are wrapped by new functions appended to the file, and their registrations point to the wrappers.
10. **Colleague relationships.** *Default:* as sub-task 9: pairs are each member with their unit leader and each holder with the leader (linear in headcount, for the turn-time gate); the council's relationship term reads the holder-leader label in place of loyalty (your PL-M6 question 8 default: "colleague relationships replace it at PL-M8 if adopted"); two new pair events, a clash and a bond. *Alternative:* adopt pairs and events, but leave the council's loyalty term as it is.
11. **If a fix moves a row out of band.** *Default:* I stop and bring you the table with the fix's reading beside the baseline, as you instructed; the fix is not retuned around. *Alternative:* none proposed.

## Notes for the session

- One full reading is about 20 minutes on this container's four cores; seven readings (baseline, six fixes, the candidate, less any fix that touches no measured path) is about two and a half hours. Each run writes to a file.
- The reference players act only on what the screens show; a fix that changes a view (inventory, labels, unpaid lines) does not change what they read unless the planner reads it, and the planner reads none of these.
- Content rules bind the two new templates, every report line and every comment.
- sim-core is used as released. A defect goes to you.

## Decisions made

1. **Approval (Reece, 2026-12-19).** The brief was approved as drafted, with all eleven defaults.

## Follow-ups

(Filled by the session.)

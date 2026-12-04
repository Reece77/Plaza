# PL-M4: Two books (brief)

Dec 4, 2026 · drafted by the PL-M4 session from Reece's instructions of 2026-12-04; **approved by Reece as drafted (2026-12-04): every question's default accepted**

**Goal:** the clean book comes alive. The organisation buys **fronts**, clean-book businesses of five types, each with its own lawful revenue and costs. The laundering bridge declared at PL-M0 goes live: each month the player sets how much dirty cash each front takes, up to its monthly capacity, and the bridge moves it to the clean book less the front's fee and leakage. Running a front above its plausible capacity raises its **exposure**, a stored value PL-M5's heat will read, and its audit risk. Dirty cash held in quantity can be stolen. **Financiers**, generated lenders, advance dirty cash at a price and remember who defaulted. When dirty cash cannot meet the pay bill, pay is missed and morale takes a shock (PL-M1b's follow-up). The leader's personal wealth sits in the clean book. The **Books** screen shows both books side by side, the fronts and the laundering capacity used, with Explain on every number. Asset seizure is a hook only.

**ADRs:** PL-0003 (in full: the two books, laundering at a loss, fronts, seizure, dirty cash's theft risk, the chart), PL-0008 (content rules, in full), PL-0009 (row 28 `laundering`; two new rows, question 9), PL-0005 (exposure stored for heat, not read), PL-0004 (fronts sit in held plazas), PL-0011 (questions 5 and 16); `sim-core` SC-0002, SC-0004 (books and bridges), SC-0006, SC-0008, SC-0011, SC-0019 (0.5) · **Spec:** §2.1 (the Accountant's "a first front, lower laundering loss"), §2.3 (the leader's personal account in the clean book), §4.1 (laundering after markets and sales), §5.4 (pay in dirty cash), §10.1-10.4, §13.3 (asset seizure, its cause), §17 (Books; Explain) · **Reuse map:** §1.3 (finance and the ledger), §4 (Books screen) · **Roadmap:** PL-M4, lane A ("dirty and clean ledgers on the double-entry kernel, fronts, laundering capacity and leakage, audit risk, asset seizure"; depends on PL-M3b) · **Research:** none needed: every number is a balance-tuned fiction (A) · **Core:** `sim-core` v0.5.0 (`fb98e32`) · **Depends on:** PL-M3b (merged) · **Lane:** A, beside PL-M3c (logistics, lane C)

## Out of scope

Heat and what reads exposure, audits beyond their clean-book outcome, and the cause of any seizure (PL-M5): seizure is a hook with unit tests and no caller. Routes, shipments, cash travelling home and its seizure risk (PL-M3c, spec §8.4): sales cash arrives in the dirty book as now, and PL-M4 touches no file PL-M3c owns. Tribute (PL-M6). Rivals stealing, poaching fronts, or financiers' enforcement as conflict (PL-M7): a default is remembered, nothing more. Conspicuous spending from the leader's account and its personal heat (PL-M5, spec §2.3). The legitimacy exit (PL-M19; v1 shows clean wealth as a score line, questions 5). Valuing product inventory in `D1100_product_inventory` (PL-M5, with product seizure). Delegated laundering (PL-M17). Finance research (PL-M11). Gating any cost other than payroll on dirty cash (question 6). No stubs for any of these.

## Content rules for this milestone (PL-0008)

Every new data file, comment, prompt, test name and screen string is under the guard. In addition:

- A **front type** is a category (retail, hospitality, construction, transport, property) with abstract stats: price, lawful revenue, cost share, plausible capacity, a ceiling, fee, leakage and audit risk. Nothing says how value is moved through it, how records are kept or how an audit is avoided.
- **Laundering** is one verb with numbers: an amount in, a fee, a leakage, an amount out. No method, sequence or technique is named in data, code, comments, screens or log text.
- **Financiers** are generated names with a rate, a limit and a memory. No real person, bank or institution.
- **Theft and seizure** are outcomes in a log line ("dirty cash was lost"), never a scene.
- Every number is tagged A. The milestone's data review is Reece's manual check below.

## Sub-tasks (commit after each)

1. **Upgrade sim-core v0.4.1 to v0.5.0** (*done*). Pin `v0.5.0` and lock it (`fb98e32`); `git diff v0.4.1 v0.5.0 -- ui/` is empty, so `tools/check_ui.py` names the new tag with the same manifest sha256.
   - **Desertion:** `TEXT = HiringText(..., resign_reason="deserted")`; `_desertions` and `CORE_RESIGNED` are deleted.
   - **The sponsor:** `PlazaRecruiting.check_search` checks `request.actor_id` (an active member; a recruiter for the `recruiter` channel). PL-M1b's check in the action dispatcher is deleted. Errors and messages are unchanged.
   - **Energy:** `energy_per_month` stays 0 (Plaza tracks no energy), so `starting_pay` creates no energy record. `start_recruitment`'s strip is deleted.
   - **Hours:** no `WorkedHoursRule`. Since PL-M3a every hour a member works, coordination overhead included, is an area hour in their plaza, so sim-core's default `area_worked_tenths` is already Plaza's rule.
   - **Never-hired recruits:** `retire_unhired(h, after_months=hiring.retire_after_months)` runs in the people phase after `expire_candidates` (placeholder 12 months, a balance key). Plaza keeps no rows of its own for such people (sponsors are kept for hired members, regions for searches), so the retired ids need no further step.
   - Golden snapshots and the state cache pass unchanged with retirement off and with it on at 12: the golden and state-cache runs open no recruitment search, so nobody retires there. They were therefore not re-recorded (a re-record would rewrite identical files); the CHANGELOG line says so, and a unit test covers retirement.
2. **Books data.** Validated at load (sim-core `DataRegistry`), cross-checked by `check_consistency`, linted by the guard, every value line tagged.
   - New `front_types.yaml`: the five types, each with `price_cents`, `revenue_cents` (a month's lawful revenue at standard), `cost_bp` (its lawful costs as a share of revenue), `plausible_bp` (plausible laundering a month as a share of its lawful revenue), `ceiling_bp` (the most it can take, as a share of plausible), `fee_bp`, `leakage_bp`, `audit_bp` (monthly audit chance at plausible), `revenue_noise_bp`, `zones` (the zones it may open in), and a one-line news-level description.
   - `balance.yaml` gains a `books` section: exposure terms (gain per unit of excess, monthly decay, cap); audit outcome (penalty as a share of the month's lawful revenue, months frozen); theft (dirty cash above which theft is possible, chance per $100,000 above it, share lost); missed pay (morale points per month owed); financier generation (count, rate range, limit range, term range, hidden patience range, name lists); the Accountant's perks (question 4). `laundering.fee_bp` and `leakage_bp` (PL-M0's placeholders) are replaced by the per-type values.
   - `accounts.yaml` gains, appended: dirty `D2200_pay_owed` (liability), `D5250_financier_interest`, `D5910_laundering_fees`; clean `C1300_leader_account` (asset), `C5100_audit_penalties`.
3. **The books sub-state.** Register a `books` sub-state, records sorted by id:
   - a **front**: id, type, plaza, opened turn, book value, the planned monthly amount, `exposure_bp` (0-10,000), frozen-until turn, and last month's figures (revenue, costs, laundered in, fee, leakage, arrived, audit outcome) for display and Explain;
   - a **financier**: id, generated name, rate (bp a month), limit, term (months), a hidden `patience` (`hidden_field()`, SC-0008) and its **memory** (loans made, repaid, instalments missed, defaults);
   - a **loan**: id, financier, principal, outstanding, instalment, months left, missed in a row, status (`open`, `repaid`, `defaulted`);
   - the members owed pay (person, amount, months owed).
4. **Fronts and the player's actions** (spec §10.2), through the dispatcher and `POST /actions`, each refused with a domain error and no change when a rule is broken:
   - `buy_front(type, plaza_id)`: in a held plaza in one of the type's zones; paid from clean cash (debit `C1100_fronts`, credit `C1000_cash`). With too little clean cash, question 1.
   - `sell_front(front_id)`: its book value returns to clean cash (no gain or loss in v1).
   - `set_laundering(front_id, amount_cents)`: the monthly amount, 0 up to its ceiling.
   - `pay_leader(amount_cents)` and `pay_back(amount_cents)`: move clean cash to and from the leader's account (`C1300_leader_account`), within the clean book (question 5).
   - `borrow(financier_id, amount_cents)` and `repay(loan_id, amount_cents)`.
5. **The laundering phase** (slot `financing`, `laundering`; PL-0002 §5, after markets and sales). For each front in id order, on row 28 `laundering`, key `(front_id,)`, drawn every month whether or not it launders, in a fixed order (revenue noise, then the audit uniform), so no draw depends on play:
   - **Lawful revenue** = `revenue_cents × (1 + noise)`; costs = revenue × `cost_bp`. Clean-book entry: debit `C1000_cash`, credit `C4000_front_revenue`; debit `C5000_front_costs`, credit `C1000_cash`; with the front as a dimension.
   - **Capacity**: plausible = revenue × `plausible_bp`; ceiling = plausible × `ceiling_bp`. The amount laundered is `min(planned, ceiling, dirty cash available)`; frozen fronts take nothing.
   - **The transfer** (PL-0003 §2: clean = dirty × (1 − fee) − leakage): the fee posts in the dirty book (debit `D5910_laundering_fees`, credit `D1000_cash`), then the rest crosses the front type's bridge (question 2), arriving less its leakage. Both entries carry the front as a dimension.
   - **Exposure**: the excess above plausible raises `exposure_bp` by `exposure_gain × excess / plausible`; otherwise it decays by `exposure_decay_bp`; capped at 10,000. Stored for PL-M5; shown as a band.
   - **Audit**: chance = `audit_bp × (1 + exposure_bp / 10,000)`. On an audit the front pays a penalty (debit `C5100_audit_penalties`, credit `C1000_cash`) and is frozen for `audit_frozen_months`; a log line says so as an outcome. No seizure in this milestone.
6. **Dirty cash's theft risk** (PL-0003 §5). After laundering, if dirty cash exceeds `theft_floor_cents`, one draw on the new `theft` row, key `(entity_id,)`, drawn every month whether or not cash is above the floor: with chance `theft_bp_per_100k × excess / $100,000` (capped), `theft_share_bp` of the excess is lost (debit `D5500_losses`, credit `D1000_cash`) and logged as an outcome.
7. **Financiers** (spec §10.4). Generated at new game on the new `financier` row, key `(financier_id,)`, at turn -1 (as PL-M3b's suppliers, decision 1), so no existing draw moves.
   - **Borrowing**: up to the financier's limit less what is owed it, refused by one who remembers a default within `memory_months` or whose patience the record has used up. Debit `D1000_cash`, credit `D2100_financier_loans`.
   - **Each month** in the `financing` slot, before laundering, every open loan's instalment (principal over the term plus the month's interest at the rate) is paid from dirty cash if it covers it: debit `D2100_financier_loans` and `D5250_financier_interest`, credit `D1000_cash`. Otherwise the instalment is missed: interest is added to the loan (capitalised), `missed in a row` rises and the financier's memory records it. At `default_after_missed` in a row the loan defaults: it stays owed, the financier's rate for this organisation rises by `default_rate_step_bp`, and it lends no more for `memory_months`. No draw: missed and default follow from cash. Patience (hidden) sets how many missed instalments a financier tolerates before refusing new loans; the player learns it from the record only.
8. **Missed pay and its morale shock** (PL-M1b's follow-up; question 3). In the people phase, payroll pays members in id order while dirty cash covers each member's month; the rest is **owed** (debit `D5000_payroll`, credit `D2200_pay_owed`). Next month, pay owed is paid first, before the month's pay. Each member owed pay gets a morale nudge of `missed_pay_morale` points per month owed (sim-core's `add_nudge`, applied by PL-M2's `nudged_morale`), and their informant-risk drift counts the unpaid share as underpayment (PL-M1b's drift, unchanged formula). A log line names how many members were not paid. The leader is never paid, as before.
9. **The leader's personal wealth** (spec §2.3). `C1300_leader_account` is the leader's lawful wealth inside the clean book; `pay_leader` and `pay_back` move clean cash to and from it. A `leader_wealth_cents` KPI reads it. Nothing spends from it yet.
10. **Asset seizure, as a hook** (PL-0003 §4). `seize(state, balances, kind, target, amount)` with kinds `dirty_cash`, `product` (lots from inventory), `front` and `clean_cash`, returning the new state, the entries (dirty losses to `D5500_losses`; clean losses to `C5500_losses` with a court record: turn, kind, target, amount) and a log line. Nothing calls it until PL-M5. Unit tests cover every kind.
11. **Plaza's providers.** `BooksKpis`, a `LedgerKpiProvider`: `laundered_cents`, `laundering_capacity_cents` (the month's ceiling summed), `capacity_used_bp`, `fees_and_leakage_cents`, `front_revenue_cents`, `debt_cents`, `pay_owed_cents`, `leader_wealth_cents`, `theft_cents`, and `months_of_cash` (dirty cash over the month's dirty costs). An addendum to `docs/reports/PL-M3a-core-interfaces.md` says whether the bridge API fitted unchanged.
12. **Explain** (spec §17). Pure functions from the same numbers the phases use, from displayed values only:
    - every **account balance** in either book: its posted lines (PL-M0's KPI Explain, widened to any declared account);
    - a front's **laundering**: planned, ceiling (revenue × plausible × ceiling), dirty cash available, the amount taken, fee, leakage, arrived;
    - a front's **capacity used** and **exposure** (last month's band, the excess, gain or decay);
    - a loan's **instalment** (principal share, interest, capitalised interest) and a financier's **record**;
    - **pay owed** by member.
13. **Persistence.** Alembic `0007_books`: fronts, financiers (the hidden patience never served), financier memory, loans, pay owed and the court records, with mappers both ways, rows written only when they change (PL-M3b's rule) and the round-trip test. Update `docs/data-dictionary.md`. If PL-M3c merges first with its own migration, `0007_books` is renumbered onto it before this branch merges.
14. **API and CLI.**
    - `GET /api/saves/{slug}/books`: both books' balances by account (side by side), front list, laundering capacity and use, loans, financiers and their records, pay owed, the leader's account.
    - `GET /api/saves/{slug}/books/explain/account/{code}`, `.../fronts/{id}/explain/{laundering|exposure}`, `.../loans/{id}/explain`.
    - The new actions through `POST /api/saves/{slug}/actions`.
    - `plaza inspect` prints both books' cash, fronts with capacity used, debt and pay owed. Regenerate OpenAPI and the client.
15. **Front end** (spec §17), dark shell, TanStack tables, keyboard reachable:
    - **Books** (appended to the navigation, so earlier number keys stay): two columns, dirty and clean, each a table of accounts by type with balances and totals, Explain on every balance; below, **Fronts** (type, plaza, revenue, planned, ceiling, capacity used, exposure band, frozen) with a panel to buy, sell and set the amount, and Explain on laundering and exposure; **Financiers and loans** with borrow and repay; **Pay owed**; the leader's account with pay and pay back.
    - The Overview gains a Books card (clean cash, laundered this month, capacity used, debt). The Territory map's plaza panel lists its fronts.
    - Playwright `m4.spec.ts`: buy a front, set an amount, continue, see clean cash rise and open each Explain; borrow and see the loan.
16. **Guards and snapshots.**
    - Unit tests: data and consistency per file; each action's rules and refusals (state digest unchanged); revenue, capacity, the transfer formula, exposure gain and decay, audits; theft; instalments, missed, default and refusals; missed pay and owed pay paid first; seizure kinds; KPIs; Explain sums to the values shown.
    - Seeded tests: same seed and actions, same revenue, audits, thefts and loans; one front's draws do not change when another opens; theft draws do not depend on cash; financier generation moves no earlier draw.
    - Hypothesis properties (360 months, random actions): every entry balances within its book; only the declared laundering bridges cross books; arrived = amount − fee − leakage exactly; laundered never above the ceiling or dirty cash; exposure in 0-10,000; loans' outstanding never negative and memory adds up; pay owed never negative and clears when cash allows; assets = liabilities + equity in each book every month.
    - Hidden values: the full API dump covers the new endpoints; no response or Explain carries a financier's patience.
    - Content: the guard passes on every new file; a test holds that front types carry no free text beyond their one-line description.
    - Turn time over 360 months with three fronts and a loan, recorded beside PL-M3b's figures.
    - Golden seeds 1-3 and the state cache re-recorded once more, because the books sub-state joins the state and theft and missed pay can move dirty cash. Before re-recording: on seeds 1-3 for 120 months, with theft and missed pay switched off and no front, every other sub-state and every ledger balance is identical to sub-task 1's. The reason goes in `CHANGELOG.md`.

## Acceptance criteria

- [x] Sub-task 1: Plaza runs on sim-core v0.5.0; desertion, the sponsor check and energy use the core's 0.5 hooks with no result moved; never-hired recruits retire after `hiring.retire_after_months`. *Met: full backend suite green; golden and state cache unchanged (not re-recorded, CHANGELOG); `test_never_hired_recruits_retire_after_the_balance_months`.*
- [ ] Five front types load as data with abstract stats; the content-rules guard passes on every new file, comment, prompt and screen string (tests).
- [ ] The player buys, sells and sets the laundering amount of a front in a held plaza; every refused action changes nothing (tests).
- [ ] Each month a front earns lawful revenue in the clean book, and the bridge moves dirty cash to clean at `dirty × (1 − fee) − leakage`, never above the front's ceiling or the dirty cash held (property tests).
- [ ] Laundering above plausible raises exposure and the audit chance; below it exposure decays (tests).
- [ ] Dirty cash above the floor can be stolen, on draws that do not depend on play (seeded tests).
- [ ] Financiers lend, collect instalments, record missed instalments and defaults, and refuse a defaulter (tests).
- [ ] When dirty cash cannot cover the pay bill, the unpaid members are owed, their morale falls, and owed pay is paid first when cash returns (tests).
- [ ] The leader's personal account sits in the clean book and moves only within it (tests).
- [ ] `seize` removes each kind of asset with balanced entries and a court record for clean assets (unit tests; no caller).
- [ ] The Books screen shows both books side by side, fronts, capacity used, loans and pay owed, with Explain on every number summing to the value shown (Vitest, Playwright).
- [ ] Financiers' patience never appears in any response or Explain (full API dump test).
- [ ] `make check`, `make e2e` and CI's `check`, `e2e` and `determinism` green; golden snapshots and the state cache re-recorded with CHANGELOG lines.
- [ ] Merged through a pull request with `Milestone-Tag: pl-m4-done`.

## Manual check (Reece)

Start a game with the Accountant background: a retail front sits in the home plaza. Open Books: dirty and clean side by side. Set the front's monthly amount below plausible and continue: clean cash rises by the amount less fee and leakage; open Explain on clean cash and on the front's laundering. Raise the amount above plausible and continue a few months: exposure rises. Borrow from a financier, let dirty cash run short, and watch a missed instalment and missed pay (morale falls on People). Pay the leader from clean cash and see the leader's account. Start a game with another background and buy a first front (question 1). Read `front_types.yaml` and the new `balance.yaml` section as the milestone's data review (PL-0008 §6). Close and reopen the save.

## Questions for Reece (each with a proposed default)

1. **The first front without clean cash.** The clean book starts empty (questions 16), and a front is a clean-book asset. *Default:* `buy_front` with too little clean cash may be paid from dirty cash through the type's bridge at its fee and leakage plus a `cash_purchase_premium_bp` (placeholder 2,000 bp), outside any front's capacity; the bridged amount lands in clean cash and buys the front at once, so only the declared bridge crosses books. *Alternative:* fronts are bought only with clean cash; a non-Accountant leader cannot launder until an event or a later milestone provides one.
2. **Leakage by type.** sim-core's `BookBridge` carries one fixed `leakage_bp`. *Default:* one bridge per front type (`launder.retail`, ...), declared in the chart from `front_types.yaml`, each with its type's leakage; PL-M0's single `launder` bridge is replaced (no entry has used it). The property test's "only the bridge crosses books" becomes "only a declared laundering bridge". *Alternative:* one bridge with a common leakage, and per-type differences carried by the fee alone.
3. **Missed pay.** *Default:* as sub-task 8: pay is owed, not forfeited; owed pay is paid first; each member owed loses `missed_pay_morale` (placeholder 6) morale points a month owed, and the unpaid share counts as underpayment in PL-M1b's informant drift. *Alternative:* missed pay is forfeited (no liability), with a larger one-off shock.
4. **The Accountant's perks** (spec §2.1). *Default:* starts with a retail front in the home plaza at no cost (book value 0, as PL-M3b's start site), and a 20% lower laundering fee on every front (`accountant_fee_bp` 8,000 of the type's fee). The fee, not the leakage, carries the discount, so the bridges stay one per type and the same for every background. *Alternative:* the front only.
5. **The leader's account.** *Default:* an asset account inside the clean book (`C1300_leader_account`), moved only by `pay_leader` and `pay_back`; the "clean wealth" score line is clean cash + fronts + legitimate assets + the leader's account. *Alternative:* a third, personal book with its own bridge from clean, as Partner Track's personal book.
6. **Other costs when dirty cash runs out.** Supply, site running, upkeep and patronage may still drive dirty cash below zero (PL-M1b question 3). *Default:* only payroll and instalments are gated on cash in this milestone; gating the rest is a follow-up for PL-M10's balance. *Alternative:* every dirty cost is gated now.
7. **Audits.** *Default:* an audit costs a penalty of `audit_penalty_bp` (placeholder 30,000, three months' lawful revenue) and freezes the front's laundering for `audit_frozen_months` (placeholder 3); nothing is seized and no case opens until PL-M5. *Alternative:* audits are stored as risk only, with no outcome until PL-M5.
8. **Financiers.** *Default:* four generated at new game (placeholders): rate 300-600 bp a month, limit $50,000-$250,000, term 6-18 months, `default_after_missed` 3, `memory_months` 60, rate step 200 bp; patience hidden, 1-4 missed instalments tolerated before refusing new loans. No contracts, sit-downs or enforcement. *Alternative:* financiers appear by stage.
9. **Streams.** *Default:* row 28 `laundering` keeps key `(front_id,)` and covers revenue noise and the audit draw (its "leakage" word is amended: leakage is a fixed rate). New rows **39 `theft`** `(entity_id,)` and **40 `financier`** `(financier_id,)`, appended to `OWN_ROWS` and PL-0009's table (you amend the Claude doc, as for rows 33 and 37). If PL-M3c appends a row first, these take the next free ids.
10. **Front types' placeholders.** *Default (A, recorded in Decisions made):*

    | Type | Price | Revenue a month | Costs | Plausible | Ceiling | Fee | Leakage | Audit a month |
    | --- | --- | --- | --- | --- | --- | --- | --- | --- |
    | retail | $60,000 | $20,000 | 85% | 30% of revenue | 200% of plausible | 1,200 bp | 400 bp | 60 bp |
    | hospitality | $150,000 | $45,000 | 80% | 40% | 200% | 1,500 bp | 500 bp | 80 bp |
    | transport | $250,000 | $70,000 | 85% | 30% | 180% | 1,300 bp | 500 bp | 70 bp |
    | construction | $400,000 | $120,000 | 88% | 25% | 200% | 1,000 bp | 600 bp | 70 bp |
    | property | $800,000 | $40,000 | 50% | 60% | 150% | 800 bp | 300 bp | 50 bp |

    All five may open in the producing region and the transit corridor; retail, hospitality and property also in the US Southwest market.
11. **Theft placeholders.** *Default:* floor $250,000; 50 bp chance a month per $100,000 above it, capped at 2,500 bp; 1,000 bp of the excess lost.

## Notes for the session

- sim-core is used as released: `Chart`, `BookBridge`, `bridge_transfer`, `LedgerKpiProvider`, `hidden_field()`, `add_nudge`, the phase registry. A defect goes to Reece.
- PL-M3c owns routes, shipments and `logistics`; this milestone writes nothing there. Shared files (`turn.py`, `streams.py`, `accounts.yaml`, `balance.yaml`, the action dispatcher, the API router list, the navigation) take appended lines only, to keep the merge mechanical.
- PL-M1b's payroll (`recruitment.py`) gains the cash gate and the owed pay: an integration edit in a merged lane's files (CLAUDE.md §11, TST rule 8 by analogy).
- Placeholder numbers are recorded with their values in Decisions made; tuning is PL-M10's.

## Decisions made

1. **Upstream commit (sub-task 1).** sim-core `v0.5.0` (`fb98e32`), locked in `backend/uv.lock`. The UI shell is unchanged between the tags.
2. **No `WorkedHoursRule` (sub-task 1).** Every hour in `plaza.sim.members.work_month` is an area hour when the member has a plaza, coordination overhead included, so the core's default reads Plaza's month as it is.
3. **Retirement (sub-task 1).** `hiring.retire_after_months` 12 (placeholder). A recruit who left the pool in month t is retired by month t + 12's people phase. Golden snapshots and the state cache pass unchanged with retirement off and on, because their runs open no search; they were not re-recorded.
4. **Reece's answers (2026-12-04).** Every question's default accepted, as drafted: questions 1-11 above stand as decisions, with their placeholder values in `front_types.yaml` and `balance.yaml`'s `books` section (all tagged A).
5. **Data (sub-task 2).** `front_types.yaml`: five types with the question-10 table's values; `revenue_noise_sd_bp` 800 / 1,000 / 900 / 1,200 / 500 (A) for the month's revenue draw. `balance.yaml` `books`: `exposure_gain_bp` 5,000 (a plausible amount's worth taken above plausible adds half the scale), `exposure_decay_bp` 300 a month, `audit_penalty_bp` 30,000, `audit_frozen_months` 3, `cash_purchase_premium_bp` 2,000, `accountant_fee_bp` 8,000, `background_front` {accountant: retail}, `missed_pay_morale` 6, theft {floor $250,000, 50 bp per $100,000, cap 2,500 bp, share 1,000 bp}, financiers {4; 300-600 bp; $50,000-$250,000 in $1,000 steps; 6-18 months; patience 1-4; default after 3 missed; memory 60 months; rate step 200 bp}. PL-M0's placeholder `laundering` section is replaced by `books` (nothing read it). New accounts, appended: `D2200_pay_owed`, `D5250_financier_interest`, `D5910_laundering_fees`, `C1300_leader_account`, `C5100_audit_penalties`.
6. **The transfer (sub-task 5).** The front takes `min(planned, ceiling, dirty cash)` (0 while frozen); the fee (`taken × fee_bp`, with the Accountant's discount) is posted in the dirty book (`D5910` against `D1000`), and the rest crosses the type's bridge, which leaks its `leakage_bp` (sim-core's half-even rounding). So arrived = taken − fee − leakage exactly. Revenue = standard × (1 + noise), never below 0; costs = revenue × `cost_bp`; plausible = revenue × `plausible_bp`; ceiling = plausible × `ceiling_bp`. Audit chance = `audit_bp × (1 + exposure)`, capped at 10,000. An audit's penalty is `revenue × audit_penalty_bp` and the front takes nothing for the next `audit_frozen_months` months.
7. **Exposure band (sub-task 15).** The screen names the stored value: low below 2,500 bp, raised to 5,000, high to 7,500, severe above. Display only; PL-M5's heat reads the number.
8. **Order inside the books phase.** Financiers' instalments, then the fronts, then theft, each from the dirty cash the last left. Payroll (people phase, later in the turn) sees what the books phase left. A missed instalment capitalises its interest; principal is not capitalised.
9. **Missed pay (sub-task 8).** Payroll posts the whole bill as before; the unpaid part moves from cash to `D2200_pay_owed` (debit cash, credit pay owed, per region), so dirty cash falls only by what was paid. Owed pay is settled first, before the month's pay, in person id order while cash covers each member's whole debt. The leader is never paid. A member who leaves while owed keeps the row (a follow-up for PL-M10: write off or settle on departure).
10. **The months-of-cash KPI (sub-task 11).** `months_of_cash_tenths`: dirty cash over the dirty costs posted between the last two books phases (the transfer to the clean book excepted), in tenths of a month (integers: the money guard refuses float division). A save brought forward by 0007 reads one month high on its first books phase (no mark yet).
11. **API (sub-task 14).** `GET /books`, `GET /books/explain/account/{code}` (any declared account; an unknown code is a 404), `GET /books/fronts/{id}/explain/{laundering|exposure}`, `GET /books/loans/{id}/explain`, `GET /books/pay-owed/explain`. `StateOut` gains `laundered_cents`, `capacity_used_bp` and `debt_cents` for the Overview's Books card; `MapPlazaOut` gains `fronts` (type and id) for the Territory panel. A plaza with a front cannot be released (`release_plaza` refuses), so no front sits outside a held plaza.
12. **Streams (sub-task 9's question).** Rows 39 `theft` `(entity_id,)` and 40 `financier` `(financier_id,)` are in `OWN_ROWS`; PL-0009's Claude doc is Reece's to amend (the design pack's copy is guarded and unchanged). Row 28 `laundering` draws twice a month per front (revenue noise, then the audit uniform) whether or not the front launders.
13. **Turn time (sub-task 16).** Seed 1, Accountant, played for 360 months through the save (fsync on, `run_turn` alone timed): a $50,000 loan at the start, a second retail front bought in month 0 and a third in month 4, all three laundering $5,000 a month. Measured while the integration suite ran on the same machine, so read as an upper bound.

    | Year | Mean turn (PL-M3b) | Mean turn (PL-M4) |
    | --- | --- | --- |
    | 1 | 70 ms | 78 ms |
    | 5 | 96 ms | 89 ms |
    | 10 | 102 ms | 114 ms |
    | 20 | 89 ms | 88 ms |
    | 30 | 81 ms | 90 ms |

    Over the run: mean 90 ms, p95 168 ms, max 232 ms, total 32 s (PL-M3b: 81, 133, 207 ms, 29 s). Every month is under PL-M3a.1's 500 ms gate.
14. **Golden and state cache (sub-task 16).** Re-recorded once. Before re-recording, seeds 1-3 were played for 120 months on sub-task 1's commit (`22f37ed`) and on this branch: every sub-state other than books and every ledger balance was identical, with theft off and on. Over the full golden runs, theft first falls in months 131, 203 and 299 (seeds 1-3); nothing else moves.
15. **Follow-ups.** (a) Gating supply, site running, upkeep and patronage on dirty cash (question 6; PL-M10). (b) Pay owed to a member who leaves: settle or write off on departure (PL-M10). (c) PL-0009's Claude doc gains rows 39 and 40 (Reece). (d) The months-of-cash mark for a save brought forward reads high for one month. (e) Buying a front with mixed clean and dirty cash crosses outside any front's capacity by design (question 1); PL-M5's heat may want to count it.

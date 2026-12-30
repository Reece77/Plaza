## PL-0018: The legitimacy exit

- Status: **Accepted** (Reece, 2026-12-22, PL-M19 brief, all ten defaults). Proposed in the "Plaza v2 Design Pack v0.1" (Claude doc, section 3), whose text the first paragraph keeps unchanged. Not part of the v1 pack.
- Builds on: PL-0003 (two books, the `launder` bridge), PL-0006 (cases), PL-0008 (content rules), PL-0009 (the stream table, append-only), PL-0014 (capability levels), PL-0021 (the leader's account); sim-core SC-0004 (books), SC-0008 (hidden values)

**The pack's decision (verbatim).** A win condition, not an ending screen: clean wealth above a threshold, held in lawful businesses that have run clean for a set number of years, with organisation heat in the low band and no open case on the leader. Scrutiny of fronts and asset tracing rise as the exit nears. The exit can fail.

**How PL-M19 carries it out.**

1. **The lawful group.** The leader founds it once, at no cost, with a front that is not frozen. A front that joins stops laundering and cannot launder again while it is a member, whoever owns the area.
   - Businesses have five levels. A level costs the type's price in clean cash, takes `build_months`, and earns a falling share of the type's revenue (`level_return_bp`).
   - A front's price stays in `C1100_fronts`; levels are held in `C1200_legitimate_assets`. Leaving the group sells the levels at book value. A front lost another way writes them off to `C5500_losses`.
   - A plaza holds one front of each type for new purchases; older saves keep what they have. This changes a v1 rule (question 3).
2. **The clean record.** A business gains a month for each month in the group with no audit finding, freeze, known case or trace; any of them returns it to 0. The longer the record, the less often an audit finds anything, down to `finding_floor_bp`.
3. **The four conditions.** Each is read from shown facts:
   - *wealth*: the group's seasoned book value (a level counts after `season_months`) is at least `threshold_cents`;
   - *clean years*: the businesses that hold the threshold, longest records first, have each run clean for `clean_months`;
   - *heat*: the organisation's heat is in the low band;
   - *case*: no known open case on the leader, who is free and in charge.
4. **The exit.** The player declares when all four are met. A review of `review_months` checks them each month. A broken one fails the exit and bars another declaration for `wait_months`. At the end, an unknown open case on the leader surfaces and fails it. Otherwise the campaign ends with the status `lawful_exit`: no dynasty follows, and the result has its own screen. The player may withdraw, with no wait. A change of leader ends the review.
5. **Scrutiny and tracing rise as the exit nears.** *Nearness* is the share of the way to the threshold times the share of the way to the clean record, and full during a review.
   - Scrutiny multiplies the group's audit chance, by nearness and by the era (`scrutiny.eras`).
   - A trace is drawn once a month for the group: nearness, times the share of recent clean income that came from the dirty book, times the agency's financial intelligence and the era. It takes `seized_bp` of one business, leaves a `business` court record, and resets its record.
6. **What is hidden.** The trace's chance is a `hidden_field()`; the screen shows a band and its terms. An unknown case on the leader appears in no view, refusal or Explain until it surfaces: the condition says "none known".
7. **The score.** Seven parts, each points per unit up to a cap (`legitimacy.score`): spec section 3's five, clean wealth retained, and years since the last known case. It is computed for the end screens and never read by the simulation. The values are tuned at PL-M20.

**Stream (amends PL-0009, append-only).** PL-0009 is a hashed pack file, so the row is recorded here. PL-M19 starts a new block at 60, clear of the lanes running beside it.

| id | name | key | draws |
| --- | --- | --- | --- |
| 60 | `asset_trace` | `(org_id)` | the month's trace: whether it lands, then on which business |

**What stays out.** Nothing in the data, screens or comments says how an audit or a trace is met or avoided (PL-0008): the terms are chances and shares. Playing on as the lawful group is v3.

## Amendment (PL-M20b, 2026-12-30)

`clean_months` is 84 (60 before): seven clean years. Clean wealth retained scores 5 points for each $400,000 ($200,000 before). The conditions and the score's caps are unchanged (PL-M20 brief, decisions 65 and 66).

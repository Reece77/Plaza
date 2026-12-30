## PL-0017: Delegation on sim-core v1.0.0's area machinery

- Status: **Accepted** (Reece, 2026-12-19, PL-M17 brief, all six defaults). Proposed in the v2 design pack v0.1 §3 ("Delegation on sim-core automation"). Not part of the v1 design pack, so it is not one of the hashed ADR files.
- Builds on: TST `docs/formulas.md` §40 and §17.1 and TST brief M27a (the model, ported as PATTERN); sim-core v1.0.0's `simcore.interfaces.run_areas`, `simcore.org` (seats, authority, delegated plans) and `simcore_llm`; TST ADR-0005, ADR-0007, ADR-0013, ADR-0014, ADR-0015; SC-0008, SC-0022; PL-0002, PL-0003, PL-0008, PL-0009.

**Context.** The pack's PL-0017 says that Plaza adopts sim-core's automation, founder and family modules, "lifted in 0.6". No release of sim-core holds them. SC-0019, SC-0020 and SC-0021 moved the lift from 0.5 to 0.6, from 0.6 to 0.7, and then to "the next minor release, with Plaza's PL-M17/M18 as its second caller". v1.0.0 lists the lift as a 1.x candidate, and v1.1.0 lifted conversations instead. TST's package (`tst/sim/automation/`, 3,917 lines) and PT's (`ptk/sim/automation/`, 2,550 lines) stay game-side and have diverged.

**Decision.**

1. **Where it lives.** Plaza builds delegation on v1.0.0, in its own package `plaza/sim/automation/`, with no change to its sim-core pin. Every module carries a header naming the TST file it follows. Where v1.0.0 offers machinery, Plaza uses it:
   - **owners' quality:** `run_areas`;
   - **seats and their authority:** `org.authority`;
   - **hiring plans worked by a delegate:** `org.delegates`;
   - **fit bands and shown values:** `people.reveal` and `org.seats`;
   - **the digest's paragraph:** `simcore_llm`, through PL-M8's text pipeline.

   A sim-core lift built from PT's and Plaza's packages, as two real callers, is a follow-up for a sim-core session. A later Plaza milestone adopts it. PL-M18 (founder and family) faces the same finding.
2. **Five areas** (`automation.yaml`), in this order: production, logistics, laundering, security and recruitment.
   - Each area has one owner: the player ("Manage myself", the default) or a member.
   - Each area's seat holder may own it: no seat for production; head of logistics, chief accountant, head of security and second-in-command for the other four, in order.
   - The second-in-command may own any area.
   - An area lead may own an area: a member at `automation.lead_min_rank` or above, whose role is one of the area's lead roles.
   - The leader never owns an area.
   - For the head of security and the second-in-command, giving their seat's area to its holder and giving the seat its authority are one setting. Authority given the old way creates no area, so v1 games play as before.
   - Conflict, territory, the council, cases and the leader's own account are never areas.
3. **Money.**
   - A decision's **commitment** is measured in dirty cash at home: its cost over the next 12 months, plus each fixed obligation it creates.
   - An owner acts below its area's limit. The default limit is 2% of dirty cash at home at appointment, rounded down to $1,000, and at least $5,000.
   - A decision at or above the limit becomes a proposal. So does a decision that would take the month's commitments to 3 times the limit or more; that one is logged "over this month's budget".
   - **One-offs** (`automation.yaml` `one_off`) are always proposals, whoever owns the area and whatever their size.
   - Proposals wait for Approve, Modify or Decline, and expire as "expired" after 3 months. After a decline or an expiry, the same move is not proposed again for 6 months.
   - Approving a proposal runs the action through the ordinary dispatcher, with every check it applies to the player.
4. **Quality and draws.**
   - Each automated area's month runs through `run_areas` on stream `automation`, row **42** of Plaza's table (PL-0009, append-only), keyed (area index in key order, entity id).
   - The owner's skill share is their **true** area score / 20; a seat holder uses its seat score. Quality `q` is that share plus normal noise of sd `spread`, clamped to 0..1.
   - The month takes the area's right rule when `q >= right_from`, and its stated mistake otherwise. With `spread` 0.282 and `right_from` 0.172, P(right) is about 0.79 at score 8 and 0.98 at score 15, which is TST §24.2's curve.
   - The existing seat rules keep `seat_act`, and plan delegates keep `delegate`.
   - Each owner has `owner_energy` a month, spent on their areas in the player's priority order. An area the energy does not reach is logged "no time this month".
5. **Shown values only.** Area rules decide from what the screens show: margins, stock and sales, supplier records, route ratings, plausible laundering, shown suspicion, departures. The owner's own true skill moves only `q`.
   - A mistake is never labelled: the flag stays in the engine, as for PL-M2's seat holders.
   - A weak owner shows in **results**: the area's KPIs against last month, and the owner's record of the area's KPIs while they owned it.
   - No true score, `q`, probability, mistake flag or informant risk reaches a view, the API, the digest or a prompt.
6. **Routine events.** A non-critical event in an automated area's categories (production: operations; security: enforcement; recruitment: members), still open at Continue, is answered by the area's owner. The owner picks the choice with the best displayed effect and breaks ties toward the first, cautious choice; a mistake takes the second best. Critical events, and events of the council, conflict and rivals, always stay with the player.
7. **The phase.** A `delegates` phase runs in the `decisions` slot, after `world_and_policy_shocks` and before `answers`. With no area automated it reads nothing, draws nothing and writes nothing.
8. **The digest.** Each month in which an area is automated:
   - the inbox shows the digest: what each owner did, their commitments against the limit, proposals waiting, the area's KPIs against last month, and notes on time and budget;
   - an opening paragraph is written after the commit by PL-M8's text pipeline, as text kind `monthly_digest`, by the LLM or its offline template, and checked by PL-0008's validator;
   - lines that owners' actions write carry an `auto_<area>` kind, and the inbox's default view leaves them to the digest.
9. **Holiday** plays Continue until a chosen month, or until the first interruption, and names it:
   1. game over;
   2. an event at or above the stop severity (a critical event always stops it);
   3. a proposal, if the setting is on (the default);
   4. dirty cash at home below 3 months of costs, the first time in the holiday;
   5. a case against the leader or a seat holder moves a stage;
   6. a war declared on the organisation;
   7. the December council, if the setting is on (the default);
   8. the end month;
   9. Stop.

   Each month is one Continue in its own transaction, so N months of Holiday give the same save as N presses of Continue. The holiday is not game state: it is kept in the save's `holiday` table.

**Consequences.**
- The player can run Plaza at any depth, and the people he appoints matter.
- v1 games are untouched. The new sub-state is empty, the phase is idle, and every v1 calibration target reads the same.
- Plaza and its two sibling games now each have their own automation package. Lifting it into sim-core is a follow-up for a sim-core session.

## Amendment (PL-M18, 2026-12-20): the owner's temper

Reece accepted PL-M18's question 11 (PL-M17 follow-up 3). Each owner has a **temper**, set by the player on the Automation screen and stored per owner in the `automation` sub-state; it applies to every area the owner holds.

- **Steady** (the default) is PL-M17's rule, unchanged. With every owner steady, PL-M17's results are identical.
- **Cautious** changes only the production area's right course while the organisation's shown heat band is at `automation.temper.cautious_from_band` (raised) or worse: each site's plan steps down one step and never up, the last import is not repeated, and no upgrade is proposed. The month's mistake is to hold every plan where it is.

The temper reads only a shown value (the heat band), so section 5 holds. ADR PL-0021 records the rest of PL-M18.

## Amendment 2 (PL-M20b, 2026-12-30)

- **Workload.** An owner runs `automation.free_areas` (2) areas without loss. Each area past that takes `automation.overload_bp` (1000, two points of score out of 20) off the skill share of **every** area they run (Reece, PL-M20 question 9). The Automation screen says how many areas are free.
- **Sites.** The production owner gives a site without a crew an idle crew of its plaza (ordinary). A crew that has lost its site is proposed a new one at the lowest tier, making the product last sold (a one-off, so always the player's say).
- **Upgrades** are an owner setting, `propose_upgrades`, off by default. A bigger site is the player's decision, because it multiplies revenue and heat.
- **Hiring** counts the leader's own crew by its members and hires for it. It has no unit, so it had always counted as empty and its plan was always refused, which also kept every other crew from a plan.
- Not adopted: holding production back at raised heat for steady owners. The bands are met without it.

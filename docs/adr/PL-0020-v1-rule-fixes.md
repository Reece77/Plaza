# PL-0020: v1 rule fixes (PL-M10c)

- Status: **Accepted** (Reece, 2026-12-19, PL-M10c brief, all eleven defaults). Not part of the v1 pack: the pack's ADRs PL-0001 to PL-0011 are copied files and are not edited (`test_design_pack.py`), so the rule changes PL-M10 handed on are recorded here, each naming the ADR it amends. Plaza v1.0.1.

## 1. A claim meeting a rival's claim waits for the war (amends PL-0010 and PL-0004)

PL-M10 question 8; PL-M10c question 1; PL-M8b follow-up 4. PL-M7a's invariant stands: no two organisations claim one plaza. A unit the player sends to a plaza a rival holds **or claims** opens the war (or adds the plaza to the player's war on that rival) and lays no claim; the unit works the plaza for the war. Once the plaza is in no active war and the player has no hold on it, the territory phase settles it (`territory.settle_waiting`): if no one holds or claims it and the player holds a plaza next to it, the player's claim starts then; otherwise the unit is withdrawn and the month's report says so. A plaza the player takes in the war is held at the capture control, as before.

## 2. Other dirty costs gated on cash (amends PL-0003)

PL-M4 question 6 and follow-up (a); PL-M10c questions 2 and 3. Every dirty-book cost a phase spends on its own is paid only while dirty cash covers it, as payroll and instalments were from PL-M4. Phase order is spending order, and within a phase, id order:

- **production:** a site's running cost, then its supply. A site that cannot pay its running cost stands idle (no supply bought, nothing made); one that can buys the supply cash still covers and makes what it bought;
- **logistics:** haul and tolls on cargo leaving; cargo not paid for stays where it is;
- **territory:** each plaza's upkeep, then patronage, from the cash at the phase's start; control and loyalty drift on what was paid.

An unpaid cost is **not owed**: what it would have bought does not happen. Each gate records what went unpaid (`Books.unpaid`, table `unpaid_cost`), writes one report line (`costs_unpaid`) and an Explain note on the site, route or plaza. Not gated: payroll and instalments (already gated), producers' bills (owed with due dates), a war's cost (paid as far as cash goes since PL-M7b), cash runs (paid from the cash they carry home; gating them on home cash would strand cash away from home), the holders' share, seizures, theft and audit penalties (losses, not choices), and player actions (they refuse without the cash). The solvency reading counts "cost unpaid" as the successor of "cash below zero".

## 3. Pay owed settled when a member leaves (amends PL-0003)

PL-M4 follow-up (b); PL-M10c question 4. When a member leaves for any reason (resignation, desertion, a split, an expulsion, arrest or death), their owed pay is settled at once if dirty cash covers the whole debt, and otherwise written off: debit `D2200_pay_owed`, credit a new dirty income account `D4900_pay_written_off`. Leavers are settled in person-id order; a debt is paid whole or written off whole, never split. Either way the `pay_owed` row goes, so nobody who has left is owed.

The sweep runs once a month, at the end of the people phase, after the month's departures and after payroll. A member who leaves later in the month (the council's splits and expulsions, an event) is settled at the next month's people phase, from that month's cash. One report line per month (`pay_settled_on_leaving`) counts the members paid and written off.

## 4. Product inventory valued at mean cost (amends PL-0003)

PL-M3b question 4; PL-M10c question 5. Each product carries a lot-weighted mean cost a lot (`Stock.cost_cents`, integer cents, floored) over every lot of it the organisation owns: home stock, cargo in transit, lots at a market unsold and imports waiting at a crossing. Imports still on their lane are not owned (they are paid for only on arrival). A site's month adds its supply and running cost over the lots it made; an import adds its price and its toll over the lots that arrived. Lots leave at the mean, so shipping, selling or losing them does not move it. A save made before schema v19 starts every mean at zero.

At the month's end (phase `inventory`, slot `report`, after the events), `D1100_product_inventory` is set to every lot owned at its product's mean cost, and the change posts against a new dirty equity account, `D3200_inventory_reserve`. Supply and site running stay costs of the month they are paid, so no cost line, cash balance, planner input or reading moves: the valuation is shown, not used. The Books screen explains the balance by product. A product seizure, an interdicted route and a named shipment's cargo losses name the value lost at cost in their report lines; the reserve falls at the month's end.

The alternative (full cost of sales: production costs held in inventory until the lots sell) was not taken, because it moves costs between months and so changes T-M10-10's first-year lines, T-M10-4's margins and the planner's costs.

## 5. The leader's own work in custody (amends PL-0006)

PL-M5b question 8 and follow-up (b); PL-M10c question 7. In custody the leader's own work counts at custody's share, the same share PL-M5b gave their lobbying and sit-downs: `custody.influence_bp`, or `custody.extradition_influence_bp` in the extradition era (`plaza.sim.custody.custody_share`, which `council.custody_influence` now returns). It scales the leader's role weight wherever they are counted as a worker: the crew weight of the site and of the route they work, and the presence weight of the plaza they work. It scales the leadership term of every member's morale. Headcounts are unchanged: the leader is still a member and still in the chart. Lobbying is as it was. The Explain on a site's output, a route's capacity and a plaza's control names "the leader in custody" and the share, where the leader works there. Plaza has no Explain of a member's morale terms (morale is shown as a band), so the morale term has no note.

Expulsion counting as a council loss (PL-M5b follow-up c) was settled by PL-M5c (its decision 4; `test_an_expulsion_counts_as_a_loss_in_the_holders_plaza`); PL-M10c adds nothing.

## 6. Colleague relationships (amends PL-0007)

PL-M8 question 9; PL-M10c question 10. Plaza adopts sim-core's colleague relationships (`simcore.events.colleagues`). Once a month, at the end of the people phase, `colleagues_month` steps every pair that works together: each member and the leader of their unit (a member of the root pairs with the leader), and each seated plaza holder and the leader. A pair forms at its start value from the two temperaments, drifts back toward it (Plaza has no behaviour tags, so nothing else pushes it) and is dropped when either person leaves. Nothing draws. With events off the step does not run: only events move a pair off its start, and every start is neutral under `events.colleagues`, so the council reads the same either way.

A pair's value is a true value. Only its label (hostile, strained, neutral, good, close) leaves the engine: on the Person screen (the member's relationship with their unit leader and with the leader), in the council's Explain, and in event texts (placeholder `relationship`).

Events: the `colleagues` effect (target `pair`, capped by severity) moves a pair; a pair named by one person is that person and the leader, and a pair not yet formed forms first. `rising_star`'s "learn from the leader" now also raises the pair. Two new minor member events, each with an offline template and a cautious first choice that does nothing: **a clash** (a working pair of members, the leader's pairs left out, at strained or below) and **a bond** (at good or above).

The council's relationship term reads the holder-leader pair's label at its band's midpoint, on the same span as before (`relationship_span` at the top of the range), in place of the holder's revealed loyalty. A holder with no pair yet reads neutral (0). The appointment bonus stays. Explain names the label.

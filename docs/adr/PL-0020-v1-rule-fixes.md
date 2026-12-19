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

## PL-0023: Sit-downs

- Status: **Accepted** (Reece, 2026-12-26, PL-M15 brief, all six defaults)
- Builds on: PL-0003 (two books), PL-0007 (the council), PL-0008 (content rules), PL-0009 (the stream table, append-only), PL-0010 section 4 (truces), PL-0015 (producers and allied tolls), PL-0021 (the leader's energy); sim-core SC-0002 (streams), SC-0008 (hidden values), SC-0022 and SC-0023 (conversations, v1.1.0); TST ADR-0005 (the LLM proposes)

**Decision.** The leader can sit down with one counterpart at a time and bargain over one term, for a few rounds. sim-core's `simcore.talks` runs the conversation (moves, topics, hidden receptiveness, skill and personality factors). Plaza adds what SC-0023 leaves to a game: a zone, patience and the terms.

1. **What is on the table.** Each kind has one term with four steps (`sitdowns` in `balance.yaml`):
   - *truce*: with a rival in an active war with the player, 6 to 24 months;
   - *supply*: a supplier's price, or a producer's offers from the next month, for 12 months;
   - *toll*: a rival's toll on the player's cargo, for 12 months, after an ally's cut (PL-0015) and never while the two are at war;
   - *council*: a seated member's support on one open motion the leader may lobby on.
   No money changes hands.
2. **The zone.** The counterpart's chance of accepting each step is computed from the game: PL-0010's truce chance, the payment record, personality and relation, or confidence. One uniform draw is its *bar*. A step is inside the zone when its chance plus the goodwill earned is above the bar. With nothing said, a 12-month truce is therefore accepted exactly as often as PL-0010's proposal is. Goodwill is sim-core's one output, held to 25 points either way.
3. **Rounds and patience.** A round is up to two moves and, if the player likes, an ask. The answer is a phrase: agreed, not that far (one step outside), or far from it. A refused ask takes 1 patience, one far outside takes 2, and `press` takes 1. At 0 the counterpart leaves and **a standing step is lost too**. The player may close at any time; a sit-down still open when the month is played closes on what stands.
4. **Costs.** Energy; heat on the leader (PL-M5a's `sitdown_bp`); a wait of 6 months before the same counterpart sits down again, 12 after it left. A rival that leaves thinks less of the player and withdraws an offer of truce it had made. In custody the leader sits down with the council only, at custody's share. A council sit-down takes PL-M6's energy and one of its three a meeting.
5. **Effects are read in one place each:** `unit_cost_cents`, `next_offers`, the two toll terms, `utility_terms` and `end_war`. None draws, so a term moves no other system's draws. The council's records are unchanged: support is a term keyed by motion and member.
6. **The quick actions stay** as "send word", with their results: `propose_truce`, and `lobby` with `sitdown`. A truce may be proposed by word **once a month in each war**, because each proposal takes a new draw. A member may be sat down with or sent word on a motion, not both.
7. **What is hidden.** The bar, patience, chances, goodwill, receptiveness and factors are `hidden_field()`s. The player sees the rounds left, their own moves and asks, the answers, the standing step, and a mood word taken only from their own refused asks and presses. An answer does tell the player something about the zone: that is the bargaining, and no number, chance or range is served.
8. **Words.** Topics and answers are fixed lines. The end writes one inbox report (text kind `sitdown_report`) through the template adapter by default. If the player has chosen Claude, it words that report from public facts only, checked by PL-M8's validator, with the template as fallback. It never scores a move, and the player types no free text.

**Stream (amends PL-0009, append-only).** PL-0009 is a hashed pack file, so the row is recorded here.

| id | name | key | draws |
| --- | --- | --- | --- |
| 61 | `sitdown` | `(about, subject_id, member_id)` | the opening: sim-core's rounds and receptiveness, then the bar, then patience |

`about` is 1 truce, 2 supplier, 3 producer, 4 toll, 5 council; `member_id` is 0 except for a council member. The key holds no sequence number: reopening in the same month meets the same counterpart.

**A game in which nobody sits down plays as before**, except that a second proposal of a truce in the same war and month is refused.

**Content (PL-0008).** A sit-down is moves by name, an answer and a term. No place, threat, scene or method is described; `press` is firmness in bargaining and its text says no more. Every counterpart is generated.

**What stays out.** Buying a truce, tribute with rivals, supply volumes and credit as terms, other counterparts, rivals asking the player to sit down, and sit-downs held by anyone but the leader.

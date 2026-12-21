# PL-M16 readings: influence and corruption

Brief `docs/tasks/PL-M16-influence.md`, sub-task 10. These are readings for PL-M20, not targets (question 8): no band is set and no guard reads them.

## How they were read

- **Players.** `aggressive` (PL-M9c's strategy) and `reach` (`plaza/balance/influence_reference.py`, `ReachAggressive`): the same strategy, buying reach at level 3. It buys police and courts in each plaza it holds, and customs in each port or crossing where it may buy reach (its routes' paths and its imports' arrivals).
  - It buys one line at a time, while its dirty cash covers 12 months of its whole reach bill, the new line included.
  - After any month with reach unpaid, it drops its dearest line.
  - It never buys politics.
- **Why the player is narrowed** (Decisions made 14). The brief's player also bought police and courts wherever it crosses. In the first smoke test it bought some 37 lines from its first year, paid none in full and built nothing. It went under by year 7.
- **Run.** Seeds 1-40, 10 years (January 2006 to December 2015), events and rivals as the strategies play them.
  - Command: `uv run python -m plaza.balance.influence_reference --seeds 1-40 --years 10 --jobs 4`
  - About 4 minutes on 4 cores.
  - Branch commit: `47f1dc6`, plus the reference player.

## Readings

| Row | `aggressive` | `reach` |
| --- | --- | --- |
| Games still active in December 2015 | 39 of 40 | 35 of 40 |
| **T-M16-1** reach's cost as a share of dirty spending (all games; median game) | 0% | 17.9% (median 15.3%) |
| **T-M16-2** named shipments seized a month | 0.78 | 0.58 |
| Seized of named, a game | 93.1 of 549.3 (16.9%) | 67.3 of 408.8 (16.5%) |
| **T-M16-3** cases reaching action, a game | 20.25 | 17.55 |
| Convictions and pleas, a game | 8.75 | 7.60 |
| **T-M16-4** lines turned, a game (range) | 0 | 0.28 (0-2) |
| Lines exposed, a game (range) | 0 | 5.17 (0-13) |
| Lines with points in December 2015 (median) | 0 | 2 |

Paired by seed:
- the reach player's seized share is lower on 21 of 40 seeds;
- it has fewer convictions on 21 seeds and more on 9.

## What they say (for PL-M20)

- **Reach is costly for little return** for this player. Seizures a month fall by a quarter, but mostly because it ships about a quarter less: its cash goes to reach. The seized share barely moves (16.9% to 16.5%). Cases to action and convictions fall by about 13%. The player loses four more games.
- **Exposure is common.** A line held through the late 2000s is exposed about five times a game. The player buys it back after each 12-month cooldown, and the flipped members the aggressive player gathers keep naming it. Turned lines are rare (0.28 a game), as the informant-risk weights intend at the agency's early programme levels.
- **No target.** Question 8 left these as readings. If PL-M20 wants reach to pay, its levers are:
  - `influence.cost_cents`;
  - `influence.relief` (the seizure and case keys);
  - `influence.exposure.scale_bp`;
  - `influence.cooldown_months`.

## The v1 rows

`make calibrate --guard` on seeds 1-40, before and after, is in the brief's Decisions made 15 and in `docs/balance-targets.md`, "Moved at PL-M16". No reference player buys reach, and the equivalence guard (sub-task 2) proves the month identical to `main` without reach. Every row reads as on `main`.

## Timing (sub-task 11)

`make check-timing`, run alone, seed 7, year 30, each month the fastest of three runs:

| Load | Mean | Max |
| --- | --- | --- |
| As on `main` | 119 ms | 168 ms |
| Every area automated (PL-M17) | 135 ms | 174 ms |
| Reach on every qualifying line (34 lines at level 5) | 136 ms | 174 ms |

For the reach row, each line is set at its target's points at the end of year 29. The load cannot pay for them, so they decay over the year, from 34 lines with points to 0. Every line draws while it holds points.

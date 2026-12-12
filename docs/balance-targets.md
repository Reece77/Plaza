# Balance targets

PL-M9c (brief `docs/tasks/PL-M9c-balance-groundwork.md`, sub-tasks 7-9). Every calibration target set from PL-M3b to PL-M8b, spec §18's v1 targets and the guards that are not calibration targets, in one table. Each row's id is the calibration runner's (`plaza/balance/targets.py`): `make calibrate` reads every row it can measure and writes its reading and verdict to `calibration/calibration.md`. PL-M10 owns every band from here.

**Status** is one of:

- **met**: the row's current reading is inside its band;
- **known miss, owned by PL-M10**: a miss Reece recorded as PL-M10's, with the decision that made it one;
- **replaced**: by which row, why, and by whom;
- **reading**: no band was set (PL-M10 sets it);
- **guard**: an invariant checked by a test, listed for completeness; the runner does not read it.

**Measured** names the player, seeds, horizon and switches (A agency, R rivals, C conflict, E events; "off" lists those turned off, everything else is on). The players are `plaza/balance/`'s: PL-M9c rebuilt every earlier reference player on the budget planner, except PL-M3c's (row T-M3c-1). **Now** is PL-M9c's reading on its merge commit, from `docs/reports/PL-M9c-calibration.md`, seeds 1-40 unless the row names seeds 1-10 (then 1-10 first, all 40 beside it).

{TABLE}

## Notes on the rows

- **PL-M3b** set no target (placeholders only). Its follow-up, "read production against headcount" (decision 18), is PL-M10's.
- **T-M3c-1 to T-M3c-3** keep PL-M3c's player, frozen (`plaza.balance.players.FrozenLogistics`, the same game as `tests/logistics_reference.py`'s, a unit test shows): Reece, 2026-12-12 (PL-M9c decision 2). Rebuilt on the planner, the logistics player hires only what it can pay, and with agency, rivals and events off its economy loses money on every seed: it never passes stage 1 in 20 years on seeds 1-10, so the guard could not be read. The frozen player reaches stage 3 by hiring while it owes pay (PL-M5b decision 17, PL-M7c decision 12), a known defect it keeps as an instrument. The readings with events on and with rivals on are PL-M10's inputs (PL-M8 decision 18, PL-M7a decision 18).
- **T-M5a-1 to T-M5a-3** were read over 30 years on seeds 1-3 at PL-M5a; the runner reads T-M5a-1 and T-M5a-2 over 10 years on seeds 1-40 with the rebuilt players. T-M5a-3 is a figure worked from the decay curve (PL-M5a decision 7: a crewed small lab reaches high at about month 20; the start field stays low, about 16-20 at month 36), not a player's reading.
- **T-M5b-1 to T-M5b-3** were set with no events, rivals or conflict in the game; since PL-M8 every earlier target is measured with events off (Reece, 2026-12-09, PL-M8 question 7). The drift section reads them at each merge since PL-M5b.
- **T-M7b-2** is met as written at PL-M7b, but every war ended in its first or second month (PL-M7b decision 21): "a richer warlord script is for PL-M10". PL-M9c's `warlord` strategy is that script.
- **T-M7c-1 and T-M7c-3** use PL-M7c's import player, rebuilt on the planner: it buys a lot only when the toll and the producer's whole bill fit in its budget, where PL-M7c's bought when its cash covered the toll and the bills already owed.
- **T-M7d-1** plays the same import player twice a seed, every cut at none and at heavy.
- **T-M9c-1** is this milestone's solvency target, as Reece decided on 2026-12-12 (PL-M9c decision 3).
- **Spec §18** ("v1 targets to December 2016") is read at December 2015, 10 years (brief question 7), on the five strategies with every system on. "Most seeds" is PL-M5b's convention, at least 6 in 10 (24 of 40); "grows faster" is the aggressive strategy's median members and revenue in year 10 above the cautious strategy's; "captured or deposed more often" counts games.

## Drift: PL-M5b's targets on `main`

{DRIFT}

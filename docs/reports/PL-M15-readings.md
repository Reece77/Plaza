# PL-M15 readings: sit-downs

Brief `docs/tasks/PL-M15-sit-downs.md`, sub-task 10. These are readings for PL-M20, not targets: no band is set and no guard reads them.

## How they were read

- **Players** (`plaza/balance/sitdown_reference.py`). Each reads only what the Sit-downs screen shows.
  - The five reference strategies, played plainly.
  - The same five with the **eager** overlay (`cautious/sitdowns` and so on): it sits down with every rival at war, supplier or producer it buys from and tolling rival, whenever it can.
  - The same five with the **sparing** overlay (`cautious/sparing` and so on): the same bargaining, at most one sit-down in three months.
  - `importer` with a council, lobbying for its own December motions **by word** (`council-word`) or **at sit-downs** (`council-sat`). `cautious` never holds a second plaza, so it never has a council.
  - At the table each overlay asks for the second step, takes the first if refused, and closes. It never pushes further, so it reads the lower end of what a sit-down can bring.
- **Run.** Seeds 1-40, to December 2035, events and rivals on; 680 games. `uv run python -m plaza.balance.sitdown_readings --seeds 1-40`, on the simulation as at `4e4f672`. Later commits on the branch change no result.
- **Ratios** pool every game's months, so longer games weigh more. A plain player and its overlay do not survive the same months, so costs a lot also reflect which years and products each game reached.

## Readings

T-M15-1 is sit-downs held and how they ended (first table). In the second: T-M15-2 months at war and truces; T-M15-3 what a lot costs to supply, an import's price and the rivals' toll; T-M15-4 December's tribute and expansion motions passed; T-M15-5 survival and the leader's heat (0-100).

| player | truce, held: agreed / closed / walked | supplier, held: agreed / closed / walked | producer, held: agreed / closed / walked | toll, held: agreed / closed / walked | council, held: agreed / closed / walked |
|---|---|---|---|---|---|
| cautious/sitdowns | 12: 10 / 0 / 2 | 2447: 2396 / 10 / 41 | - | 5104: 4021 / 354 / 729 | - |
| cautious/sparing | 22: 18 / 1 / 3 | 2201: 2194 / 0 / 7 | - | 2223: 1692 / 189 / 342 | - |
| aggressive/sitdowns | 17: 10 / 2 / 5 | 8873: 8571 / 69 / 233 | - | 3398: 2677 / 240 / 481 | - |
| aggressive/sparing | 28: 24 / 1 / 3 | 1552: 1543 / 3 / 6 | - | 1577: 1217 / 112 / 248 | - |
| launderer/sitdowns | 10: 6 / 1 / 3 | 2044: 2004 / 9 / 31 | - | 4299: 3349 / 316 / 634 | - |
| launderer/sparing | 17: 14 / 2 / 1 | 1951: 1943 / 0 / 8 | - | 1978: 1526 / 157 / 295 | - |
| warlord/sitdowns | 39: 31 / 2 / 6 | 9736: 9409 / 72 / 255 | - | 3526: 2765 / 255 / 506 | - |
| warlord/sparing | 46: 40 / 2 / 4 | 1657: 1649 / 3 / 5 | - | 1685: 1296 / 114 / 275 | - |
| importer/sitdowns | 18: 13 / 0 / 5 | 9831: 9532 / 70 / 229 | 2494: 2424 / 15 / 55 | 4162: 3200 / 332 / 630 | - |
| importer/sparing | 40: 35 / 1 / 4 | 1165: 1161 / 1 / 3 | 1167: 1134 / 10 / 23 | 1146: 876 / 92 / 178 | - |
| importer/council-sat | - | - | - | - | 1068: 1043 / 6 / 19 |

| player | games | months at war a game | median truce at a sit-down (number) | supply cost a lot | import price a lot | rivals' toll, of cargo | December motions passed | alive 2025 / 2035 | leader heat, mean |
|---|---|---|---|---|---|---|---|---|---|
| cautious | 40 | 2.9 | - | $25 | - | 16.37% | - | 38 / 38 | 0.8 |
| cautious/sitdowns | 40 | 0.8 | 12 (10) | $24 | - | 12.50% | - | 29 / 29 | 12.3 |
| cautious/sparing | 40 | 1.8 | 12 (18) | $24 | - | 14.34% | - | 37 / 34 | 7.0 |
| aggressive | 40 | 2.9 | - | $443 | - | 10.77% | - | 27 / 16 | 8.7 |
| aggressive/sitdowns | 40 | 1.6 | 12 (10) | $352 | - | 8.34% | - | 5 / 5 | 51.2 |
| aggressive/sparing | 40 | 0.5 | 12 (24) | $440 | - | 10.05% | - | 20 / 13 | 13.6 |
| launderer | 40 | 2.7 | - | $26 | - | 16.15% | - | 34 / 30 | 8.9 |
| launderer/sitdowns | 40 | 1.2 | 12 (6) | $25 | - | 12.52% | - | 24 / 18 | 20.0 |
| launderer/sparing | 40 | 1.2 | 12 (14) | $24 | - | 14.02% | - | 31 / 25 | 14.5 |
| warlord | 40 | 7.8 | - | $462 | - | 10.73% | - | 28 / 21 | 8.9 |
| warlord/sitdowns | 40 | 3.1 | 12 (31) | $361 | - | 8.59% | - | 6 / 6 | 51.0 |
| warlord/sparing | 40 | 1.8 | 12 (40) | $427 | - | 10.03% | - | 24 / 17 | 12.8 |
| importer | 40 | 3.3 | - | $584 | $488 | 10.83% | - | 31 / 19 | 2.2 |
| importer/sitdowns | 40 | 1.4 | 12 (13) | $394 | $456 | 8.68% | - | 6 / 5 | 53.5 |
| importer/sparing | 40 | 0.9 | 12 (35) | $557 | $471 | 9.99% | - | 29 / 14 | 7.7 |
| importer/council-word | 40 | 4.0 | - | $556 | $486 | 10.80% | 927/1454 (64%) | 35 / 29 | 4.8 |
| importer/council-sat | 40 | 4.0 | - | $569 | $484 | 10.85% | 786/1450 (54%) | 36 / 29 | 3.8 |

## What PL-M20 should know

1. **Sitting down at every chance ends games.** Each sit-down adds personal heat (`heat.leader.sitdown_bp`, 150). The eager overlay holds 159 to 413 a game; the leader's mean heat reaches 51 to 54 for `aggressive`, `warlord` and `importer`, and 5 or 6 of their 40 games survive to December 2035, against 16 to 21 played plainly.
2. **One a quarter still costs survival.** With the sparing overlay fewer games reach December 2035 under every strategy: 34 against 38 (`cautious`), 13 against 16, 25 against 30, 17 against 21 and 14 against 19. The savings do not pay for the heat.
3. **Suppliers and producers nearly always agree.** At the first two steps 97-100% of supplier sit-downs end in an agreement, against 76-79% for tolls. The first steps carry little risk.
4. **Lobbying at a sit-down is weaker than by word.** Motions pass 54% of the time against 64%, and less often on 29 of the 36 seeds where both players had motions (more often on 5). In three games counted closely (seeds 2-4), word lobbying made 141 approaches at a flat 0.30, and sit-downs 87 at 0.27 on average: the wait after a sit-down is per member, so a member can be asked about only one of December's two motions. A player who pushes to the higher steps (0.45, 0.60) could do better; the overlay does not try. Candidates: the council wait, the first steps, or `council.lobby.sitdown_utility`.
5. **Tolls fall by 20-24%** with the eager overlay (`aggressive` 10.8% to 8.3% of cargo) and by 6-13% with the sparing one.
6. **Months at war fall with either overlay**, from 2.9 to 0.5 a game for `aggressive/sparing`, but wars are few, and some of the fall under the eager overlay is only its shorter games.

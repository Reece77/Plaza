# PL-M19 readings: the legitimacy exit

Brief `docs/tasks/PL-M19-legitimacy-exit.md`, sub-task 10. These are readings for PL-M20, not targets: no band is set and no guard reads them.

## How they were read

- **Players** (`plaza/balance/exit_reference.py`).
  - The five reference strategies, played plainly. None of them founds a group or declares, so their exit rate is 0 by construction.
  - The same five with the **exit overlay** (`cautious/exit` and so on; question 8). From January 2016 it founds the group, moves every front in, brings the leader's account back, buys and expands businesses, and declares when the screen shows every condition met.
  - `launderer-to-exit`: the Accountant with the overlay from January 2014. It winds its dirty side down for the last year of the clean record.
- **Run.** Seeds 1-40, to December 2035, events and rivals on; 440 games.
  - Command: `uv run python -m plaza.balance.exit_readings --seeds 1-40`, then `--render`.
  - Code: the simulation as at `1dce971`. No file under `plaza/sim`, `plaza/balance` or `plaza/data` that the games read changed during or after the run.

## Readings

T-M19-1 is lawful exits and their median year; T-M19-2 failed reviews by the condition that broke; T-M19-3 clean wealth retained; T-M19-4 the score by part (medians, each part on its own, so the parts need not add up to the median total). A review can break on two conditions at once. "Unmet at the end" counts the conditions still unmet in games that did not exit.

| player | games | lawful exits | median year (range) | declared | failed reviews, by condition | unmet at the end | traces a game | median retained, all | median retained, exits | ends |
|---|---|---|---|---|---|---|---|---|---|---|
| cautious | 40 | 0 | - | 0 | - | wealth 40, clean_years 40, heat 4 | 0.00 | $2,117,332 | - | campaign_complete 37, game_over 3 |
| aggressive | 40 | 0 | - | 0 | - | wealth 40, clean_years 40, heat 28, case 3 | 0.00 | $0 | - | game_over 25, campaign_complete 15 |
| launderer | 40 | 0 | - | 0 | - | wealth 40, clean_years 40, heat 7, case 1 | 0.00 | $4,573,245 | - | campaign_complete 32, game_over 8 |
| warlord | 40 | 0 | - | 0 | - | wealth 40, clean_years 40, heat 26, case 1 | 0.00 | $0 | - | game_over 23, campaign_complete 17 |
| importer | 40 | 0 | - | 0 | - | wealth 40, clean_years 40, heat 36, case 2 | 0.00 | $0 | - | game_over 21, campaign_complete 19 |
| cautious/exit | 40 | 27 | 2027 (2023-2034) | 41 | heat 10, clean_years 5 | clean_years 13, wealth 11, heat 3 | 0.50 | $8,514,077 | $10,542,844 | lawful_exit 27, campaign_complete 10, game_over 3 |
| aggressive/exit | 40 | 0 | - | 0 | - | wealth 40, clean_years 40, heat 28, case 3 | 0.00 | $0 | - | game_over 25, campaign_complete 15 |
| launderer/exit | 40 | 20 | 2028 (2022-2034) | 60 | heat 27, case 6, clean_years 5, leader 1, hidden_case 1, wealth 1 | clean_years 13, heat 7, wealth 5 | 0.60 | $12,928,051 | $12,928,051 | lawful_exit 20, game_over 15, campaign_complete 5 |
| warlord/exit | 40 | 0 | - | 0 | - | wealth 40, clean_years 40, heat 26, case 1 | 0.00 | $0 | - | game_over 23, campaign_complete 17 |
| importer/exit | 40 | 0 | - | 0 | - | wealth 40, clean_years 40, heat 36, case 2 | 0.00 | $0 | - | game_over 21, campaign_complete 19 |
| launderer-to-exit | 40 | 24 | 2026 (2020-2030) | 39 | heat 9, clean_years 3, hidden_case 2, case 1 | clean_years 9, wealth 6, heat 2, case 1 | 0.38 | $11,119,436 | $11,241,884 | lawful_exit 24, game_over 11, campaign_complete 5 |

| player | median score | revenue | territory | survival | clean_wealth | legacy | wealth_retained | since_last_case |
|---|---|---|---|---|---|---|---|---|
| cautious | 328 | 20 | 10 | 150 | 11 | 20 | 52 | 99 |
| aggressive | 342 | 183 | 30 | 116 | 0 | 20 | 0 | 0 |
| launderer | 402 | 17 | 10 | 150 | 26 | 20 | 114 | 48 |
| warlord | 363 | 200 | 30 | 123 | 0 | 20 | 0 | 0 |
| importer | 370 | 200 | 30 | 130 | 0 | 20 | 0 | 0 |
| cautious/exit | 470 | 17 | 10 | 115 | 48 | 20 | 212 | 60 |
| aggressive/exit | 342 | 183 | 30 | 116 | 0 | 20 | 0 | 0 |
| launderer/exit | 484 | 14 | 10 | 112 | 67 | 20 | 250 | 2 |
| warlord/exit | 363 | 200 | 30 | 123 | 0 | 20 | 0 | 0 |
| importer/exit | 370 | 200 | 30 | 130 | 0 | 20 | 0 | 0 |
| launderer-to-exit | 474 | 12 | 10 | 98 | 59 | 20 | 250 | 33 |

## What they say (for PL-M20)

- **The exit is possible and not certain**, as the brief requires. `launderer-to-exit` exits on 24 of 40 seeds, 18 of them at the first review. Of the 16 others, 6 declared and never got through, and 10 never declared.
- **Aiming at it early buys time, not certainty.** Against `launderer/exit`, `launderer-to-exit` exits more often (24 against 20) and about two years sooner (2026 against 2028), with 39 reviews against 60. By seed, 14 exit with both, 10 only with `launderer-to-exit` and 6 only with `launderer/exit`.
- **The cautious strategy exits most often (27).** Its low heat matters more than the Accountant's larger clean income. It retains less ($10.5M against $11.2M and $12.9M in the games that exit).
- **Heat is the main reason a review fails:** 10 of 15 breaks for `cautious/exit`, 27 of 41 for `launderer/exit`, 9 of 15 for `launderer-to-exit`.
- **The aggressive, warlord and importer strategies never come near it.** They launder nothing and own no front, so the overlay never founds a group and their games equal the plain ones. An exit for them needs a player that builds a clean side first; the overlay does not.
- **Asset tracing is mild:** 0.38 to 0.60 traces a game, and 12 to 16 of 40 games see one.
- **Score.** An exit strategy's median score (470 to 484) is above every plain strategy's (328 to 402). Wealth retained sits at its cap of 250 for both Accountant players.
- **Levers**, all in the `legitimacy` section of `balance.yaml`: the threshold, the clean months, the review and wait lengths, the trace's base chance, and the score's units and caps.

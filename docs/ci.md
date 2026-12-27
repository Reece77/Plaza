# CI

How the checks run on GitHub (from PL-M19c). Locally nothing is split: `make check`, `make e2e`, `make calibrate` and `make nightly` each run everything on one machine.

| Workflow | Job | Runs | Limit |
| --- | --- | --- | --- |
| `check.yml` (every push and pull request) | `check (tests K/3)` | a third of the backend tests | 30 min |
| | `check (timing)` | `make check-timing`, alone on its runner | 30 min |
| | `check (static)` | lint, format, types, API sync, UI shell, frontend | 30 min |
| | **`check`** | fails unless every job above succeeded | 5 min |
| `nightly.yml` (nightly when `main` moved in the last 25 hours; on demand) | `nightly` | `make nightly` | 60 min |
| | `calibration (shard K/5)` | every fifth calibration game | 45 min |
| | `calibration` | merges the shards, applies the guard, prints the table of targets on the run's summary page and keeps the `calibration` artifact | 10 min |
| | `thirty (shard K/12)` | every twelfth 30-year game: the headline players each night, the full set (events off too) on Sundays or with the `thirty: full` input | 60 min |
| | `thirty` | merges them, applies the 30-year guard and keeps the `calibration-30` artifact | 10 min |
| `e2e.yml`, `determinism.yml`, `windows.yml` | | one job each, or one a system | 20 to 40 min |

Branch protection requires `check`, `e2e` and `golden`. Those names must not change. `check` is a summary job, so shards can be added without touching the repository's settings. `backend/tests/unit/test_ci_shards.py` fails if the workflows stop covering what the Makefile runs.

## The test shards

`pytest --shard K/N` (`backend/tests/conftest.py`) sorts the selected tests longest first by `backend/tests/durations.json` and gives each to the shard with the least time so far. A test that is not in the file counts as the mean and still runs.

When the shards drift apart, or one passes 20 minutes, measure again and commit the file:

```bash
cd backend && uv run pytest -q -n auto --dist worksteal -m "not nightly and not timing" --durations-out tests/durations.json
```

If that is not enough, add a shard: the matrix, the job's name and the `/3` in its command. Never lengthen a limit.

## The calibration shards

`python -m plaza.balance.calibrate --shard K/N --out DIR` plays every Nth game of the same job list as `make calibrate`, starting at the Kth, and `--merge DIR` writes the files one run would have written, apart from the `timing` line. The games are interleaved because their costs are uneven: a `warlord` game takes about twenty times a `warlord_7b` game, so shards by strategy would not match. The merge fails if a shard or a game is missing or doubled, if the shards' commits differ, or if a game raised an error.

The 30-year runs (PL-M20) are sharded the same way with `--years 30`. `--scope headline` plays the players the headline targets read, with events on (23 players, 920 games); `--scope full`, the default, adds events off and the players shown beside them (60 runs, 2,400 games, about 15 core-hours, which is why it is weekly). The shards must share one scope. The guard reads `GUARDED_30` in `plaza/balance/v2.py`: rows join it when their phase of PL-M20 closes.

To run it on a branch, dispatch `nightly` from the Actions tab. Its `thirty` input chooses the 30-year scope.

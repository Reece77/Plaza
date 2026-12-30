# Plaza

A single-player, turn-based management game on the shared [sim-core](https://github.com/Reece77/sim-core) engine: a breakaway organisation from January 2006 to December 2035, told through reports, ledgers and briefings. Personal use.

**Plaza v2** (2.0.0) plays the whole thirty years. To the v1 campaign (2006-2016) it adds:

- history to 2025, then seeded cycles to 2035; precursor controls and the races to work round them;
- the world map: the Andean, Pacific and Caribbean corridors, the US and Europe markets, and a second agency;
- a research tree, influence, and delegation of any area to an owner you choose;
- the leader's life: stress, family, heirs, and playing on through a successor;
- sit-downs with rivals, suppliers and your own council;
- a lawful exit, scored as a win.

It is balanced over forty seeds and thirty years; [docs/reports/PL-M20-calibration.md](docs/reports/PL-M20-calibration.md) has every target. What changed is in [CHANGELOG.md](CHANGELOG.md).

- Play: double-click `Plaza.cmd` (Windows; needs `uv` and Node.js once), or `make dev` and open http://localhost:5173.
- Practice saves for playtests: `make practice-saves`, then Saves in the game ([docs/playtest.md](docs/playtest.md)).
- Headless: `cd backend && uv run plaza new-game --name dev && uv run plaza advance --save dev --turns 12`.
- Read first: [CLAUDE.md](CLAUDE.md), [docs/README.md](docs/README.md) (the design pack) and [docs/adr/](docs/adr/README.md).
- Check: `make check` (and `make e2e`).

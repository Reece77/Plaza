# PL-M9d: Presentation (brief)

Dec 12, 2026 · drafted by the PL-M9d session from Reece's instructions of 2026-12-12; **approved by Reece on 2026-12-12: all twelve defaults accepted**

**Goal:** the game tells its own story and teaches itself, without changing a single result. **(1) Chronicle:** History gains a view of the organisation's turning points, read from what is already logged (storyline endings, the agency's December target choices, wars, council votes, captures and successions), and a **"what brought us down"** page after game over. **(2) Statistics:** history graphs over time (revenue by product, dirty and clean cash, plazas held, the organisation's heat band, members, rivals' strength bands) with comparisons to rivals on shown values only. **(3) Onboarding and help:** a skippable guided first year from New game, a glossary, and help text for every screen. **(4) Achievements**, stored in a per-player profile outside every save, and **two scenario starts** (January 2010 at stage 2, January 2013 at stage 3), each built by playing from January 2006 through the real save path.

**No game rule, balance key, data value or random draw changes.** Nothing under `backend/plaza/sim/`, `backend/plaza/events/`, `backend/plaza/llm/` or `backend/plaza/loader.py` changes, and no existing file under `backend/plaza/data/` changes: `git diff main --stat` on those paths is empty at merge, except for new files under `backend/plaza/data/presentation/`. Golden snapshots (seeds 1-3) and the state cache stay **byte-identical and are not re-recorded**. If either moves, the session stops.

**ADRs:** PL-0008 (content rules, in full: every new string), PL-0002 §1 (turn 0 is the scenario's start month), PL-0007 §5 (succession and game over), PL-0011 questions 8 and 9 (capture, a successor; no leader death); TST ADR-0004 (one turn, one transaction), ADR-0007 and ADR-0023 (hidden values never leave the engine), ADR-0001 (the stack: `recharts` for charts, question 7); sim-core SC-0008 (`hidden_field()`, views), SC-0011 (determinism is the contract), SC-0016 (log and inbox) · **Spec:** §2.5 (succession, game over), §3 (stages: 20, 60, 200 members), §17 (Interface: History; "every number has an Explain"), §20 ("what brought us down", built from the event log); roadmap "Ideas to expand" (the retrospective screen), PL-M10's row (History, onboarding) and v3 (scenario starts) · **Precedent:** TST M25 (achievements in a profile file, `glossary.yaml`), TST M29 (the guided first year), TST M51 (scenario results beside the profile), TST M65 (onboarding); PL-M5c and PL-M9a (positions reached by play through `saves.create_save`, `saves.run_action`, `saves.run_turn`); PL-M8 (History's Events and Reports tabs, the validator's text rules) · **Core:** sim-core v0.5.0, unchanged (already pinned) · **Depends on:** PL-M8b and PL-M9a (merged; `main` at `dd9abc6`) · **Lane:** C (screens), beside PL-M9c (lane A, balance groundwork)

## Lanes: what PL-M9c owns

PL-M9c runs at the same time. This milestone does not touch: `backend/plaza/balance/`, every `backend/tests/*_reference.py`, `backend/tests/practice.py`, `backend/tests/load.py`, `tools/practice_save.py`, the `calibrate` Makefile target, `nightly.yml`'s `calibration` job, or `docs/balance-targets.md`. Shared files take appended lines only: `CHANGELOG.md`, `docs/tasks/README.md`, the API router list in `plaza/api/app.py`, `frontend/src/lib/nav.ts`, `frontend/src/App.tsx`. The scenario starts' builder is this milestone's own code (sub-task 9): it copies moves from `tests/practice.py` at `dd9abc6` with a provenance header, and never imports it or `plaza.balance`.

## Out of scope

- Any tuning, or a new reading of a balance target. Achievements and starts read thresholds from their own presentation data; they never set or move a game threshold.
- LLM text for the Chronicle or the downfall page: both are offline templates over logged lines (question 11). No new text kind.
- An end-of-campaign page for a campaign that completes in December 2035 (question 8), a Hall of Fame, scenario goals and scores (TST M51), a tutorial campaign (TST M65), first-unlock cards for each system, and mods. Follow-ups.
- Any new Explain breakdown, or a change to an existing screen's figures. Existing screens gain only the help button and, on History, the new tabs.
- Holiday (multi-month advance in the UI, PL-M10).
- PL-M10's History items beyond these: news-level history 2006-2016 is PL-M10's.

## Content rules for this milestone (PL-0008)

- **Every new string lives in YAML under `backend/plaza/data/presentation/`**, which the guard already reads (every YAML under `backend/plaza/data/`), and passes the validator's text rules (PL-M8 sub-task 9: procedural or method detail, graphic violence or a scene, children, real people and organisations). One test runs every glossary entry, help text, guide step, achievement and Chronicle template through both. Front-end files carry labels only (button text, column headers), and the guard is extended to read string literals in `frontend/src` (question 10).
- **The Chronicle and the downfall page reuse lines the game already wrote** (the turn log's messages, the events' words, the texts), and add only headings and joining sentences from templates. Outcomes, never scenes: "the leader was taken into custody in March 2013", "Durango was lost to the Río Claro organisation".
- **Achievements reward management outcomes only:** growth, survival, clean money, low heat, the council's trust, a truce. None rewards violence, a war won by force, a seizure, harm, or the harm band. Appendix A lists them for Reece's review.
- **The glossary and help say what a thing is in the game and what the player can decide,** never how anything is made, moved, hidden or laundered in the world. Route and laundering entries name the game's categories and their stats only.
- Generated names only, from the save; places and products at news level, from the data.

## Hidden values

Every new read uses only what the screens already show: KPI snapshots (bands for heat and press, counts, cents posted), the turn log and the events' stored words, the registered views (`*_views`), and the rival record of sub-task 2, which is built from `rivals_views`. A hidden-value test, as PL-M5c's printout test, re-draws every `hidden_field()` of a played state from another seed and requires the same rival record, Chronicle, statistics, downfall page, achievements check and guide checks. The forbidden-key guard on API responses (PL-M5b's hidden words) covers the new endpoints.

## Size

Thirteen sub-tasks, under the guide of about 15: **one milestone, tag `pl-m9d-done`**.

## Sub-tasks (commit after each)

### Part 1: data and storage

1. **Presentation data.** `backend/plaza/data/presentation/` with `glossary.yaml`, `help.yaml`, `guide.yaml`, `achievements.yaml`, `chronicle.yaml` (the Chronicle's categories, the log templates each one reads, headline templates, the downfall page's section headings) and `starts.yaml` (the two scenario starts: id, name, description, handover month, target stage, the builder's settings). A Pydantic loader in `plaza/presentation/data.py`, outside `plaza.sim` and outside `GameData`, validated at the API's and CLI's start: an unknown screen, glossary term, log template, KPI key or condition kind fails at start-up. Numbers in these files are presentation thresholds (an achievement's "ten plazas"), each with a comment, and none is read by the game.

2. **Rivals over time, and the start record** (migration `0017_presentation`, on `0016_market_quality`):
   - `rival_shown`: one row a month per known rival (turn, rival id, size band, shown strength range low and high, plazas held), written in the turn's own transaction by `plaza/db/presentation_io.py` from `rivals_views` after the sim returns, so it holds exactly what the Rivals screen showed that month. It is not part of `CoreState`, so state digests, golden records and the state cache are unchanged. Saves made before this milestone have no rows for earlier months; the statistics read PL-M7a's December `rival_history` rows for those years (size band and plazas, no strength).
   - `save_start`: one row per save (start id or `standard`, the handover turn, the seed asked for and the seed used).
   - Data dictionary updated; round-trip and hidden-value tests (question 6).

3. **The profile** (`plaza/presentation/profile.py`). One JSON file per player profile, `<save_dir>/profiles/<PLAZA_PROFILE or default>.json`, written atomically (a temporary file, then replace). It holds: the achievements earned (key, save slug, game month, real date, scenario, difficulty), the saves started from New game (slug and `save_meta`'s creation stamp, so a reused slug is a new save), the guide's state per save (on, step, skipped), and help seen. Deleting a save keeps its achievements. A corrupt file is moved aside as `<name>.bad-<date>.json` and a new one started, with a warning in the log. Never read by the game; never inside a save (question 4).

### Part 2: the Chronicle and the downfall page

4. **The Chronicle** (`plaza/presentation/chronicle.py`): a pure function from a save's stored rows (turn log, events, storylines, texts, KPI snapshots, `save_start`) to dated entries (month, category, headline, the source line, a link to its screen), oldest first. Categories and what each reads:

   | Category | Read from |
   | --- | --- |
   | Growth | the first sale and first cash home; each stage reached (the `members` KPI crossing spec §3's 20, 60 and 200, read from `balance.yaml`, unchanged); the first plaza beyond the home plaza |
   | Storylines | each storyline's ending (investigation, informant suspicion, succession, a rival's rise), with its first event's month |
   | The agency | each December's target choices as the player saw them (`agency_attention`: watched or targeted, by subject); a case discovered, dropped or closed; an informant revealed |
   | Wars and alliances | a war opened, a plaza won or lost, a truce offered, accepted or refused, a war ended; an alliance formed or broken; a betrayal |
   | The council | December meetings' outcomes and confidence votes, motions carried or failed, a challenge, a deposition, a split |
   | Leadership | a capture, a release, a successor chosen, the player restored, no successor |

   Filters by year and category; a "turning points only" switch keeps the entries marked major in `chronicle.yaml` (stages, storyline endings, captures, successions, depositions, splits, wars opened and ended). For a scenario start, the months before the handover are marked "before you took charge" (question 3).

5. **"What brought us down"** (`plaza/presentation/downfall.py`), shown when the save's status is `game_over` (PL-0007 §5: succession found nobody). From the same rows: the end (month and the logged reason); the chain of the last three years' turning points that led to it (the case on the leader from discovery to verdict, the capture, each council vote and deposition, splits, wars and plazas lost, members lost by cause as logged); the peak (most members, plazas, revenue, and the month of each); and four curves over the whole game (members, plazas held, heat band, dirty and clean cash). Template text only. A `campaign_complete` save shows no downfall page (question 8).

6. **API.** `GET /api/saves/{slug}/history/chronicle?year=&category=&major=`; `GET /api/saves/{slug}/downfall` (409 `not_game_over` while the game runs). OpenAPI and the generated client regenerated; the API dump test covers both.

### Part 3: statistics

7. **Statistics** (`plaza/presentation/statistics.py`), monthly series from the KPI snapshots and `rival_shown`:
   - **Money:** revenue by product (`sales_cents.<product>`) and plaza tax, by month and by year; dirty and clean cash (`dirty_cash_cents`, `clean_cash_cents`).
   - **Territory:** plazas held and contested; beside each rival's plazas held.
   - **Organisation:** members, with the stage lines; the organisation's heat band and press band as step series (bands, never points).
   - **Rivals:** each rival's size band and shown strength range by month; the player's size band by the same rule (`rivals_views`' members band applied to the player's member count, a shown value).
   - **Comparison:** a table per year of the organisation against each rival on shown values only (plazas, size band, strength range for rivals, wars between them). No rival's cash, true strength, heat, revenue or market share, which the game does not show.
   `GET /api/saves/{slug}/statistics?from=&to=` returns every series in one response (a 30-year save: about 360 points a series); a timing test keeps it under 200 ms on a 360-month save.

### Part 4: achievements and the scenario starts

8. **Achievements** (`plaza/presentation/achievements.py`). About 26 (Appendix A), each a condition of a closed set of kinds over shown facts: a KPI at or above a threshold, a KPI held for N months, a stage reached, a log template seen, months played as active, the save's status, a start played to a month. **Checked after each committed turn the player plays through the API or the CLI** and after an answered event, outside the turn's transaction (a failed check never touches the save), and only for saves the profile recorded as started from New game, from the handover month on. Practice saves, the builder's months and test saves earn none. An achievement is earned once per profile, so a replayed or reloaded month never awards twice. `GET /api/profile` (name, earned count), `GET /api/profile/achievements` (earned, locked, and hidden ones as "???"); the advance and answer responses gain `achievements_earned` (keys and titles) for the toast.

9. **Scenario starts** (`plaza/presentation/starts.py`; question 1). `Network, January 2010` (stage 2: at least 20 members) and `Organisation, January 2013` (stage 3: at least 60 members). Each is a standard new game (January 2006, the player's name, organisation, background and difficulty) played to its handover month through `saves.create_save`, `saves.run_action` and `saves.run_turn`, one transaction a month, by a **builder** whose moves are copied from `tests/practice.py`'s growth and logistics players at `dd9abc6` (recruiting to the stage's members, opening sites and routes as `pt-growth` does, a lieutenant named as successor, every event answered with its first choice). The builder reads views only and holds once the stage is reached. If the position is not reached on the seed asked for (the stage missed, the game over, the leader in custody at handover), it tries derived seeds (`seed + 1000 k`, k = 1 to 4) and records the seed used in `save_start`; if none reaches it, New game answers 422 with the reason (question 2). `POST /api/saves` gains `start`; the build runs as a job (`202` with a job id; `GET /api/jobs/{id}`: month n of N, then the save's slug), so the browser shows progress. CLI: `plaza new-game --start network_2010`. Each start's seeds 1-20 are read once and recorded: reached, build time, members, plazas, heat band at handover.

### Part 5: onboarding and help

10. **The guided first year** (`guide.yaml`). Twelve monthly steps from the handover month (January 2006 in a standard game): what to look at, the decision the month asks for, the screen to open, and, where a shown value can tell, a check that marks the step done (a recruitment search open, a route planned, a front laundering, the December council met); every step can also be marked done by hand. New game offers "Guide me through the first year" (on for a profile's first game, off after). The guide panel docks on the right of every in-game screen, can be skipped at any step or for good, and replayed from Help. Its state lives in the profile (question 9).

11. **Glossary and help.**
    - `glossary.yaml`: about 60 terms (plaza, control, local loyalty, stage, cell, seat, confidence, mandate, tribute, the December council, dirty and clean book, front, laundering capacity, leakage, named shipment, route category, heat band, attention, press, case stages, informant suspicion, size band, strength range, war intensity, truce, alliance, cut level, quality tier, producer, lot, and the rest the screens use), each with a short definition, the screens that show it and related terms. A **Glossary** screen, reachable from the Main menu and in game, with search.
    - `help.yaml`: an entry for **every screen** (every route in `App.tsx`, the Main menu, New game, Saves and Settings included): what the screen shows, what can be decided there, and its glossary terms. A **Help** button in the header and the `?` key open it as a drawer. A test fails if any route lacks an entry, or an entry names an unknown screen or term.

### Part 6: front end, guards, merge

12. **Front end** (dark shell, TanStack tables, keyboard reachable; `frontend/src/core` unchanged):
    - **History:** a **Chronicle** tab, first (filters, turning-points switch, "before you took charge" marking); PL-M7a's December table, Events and Reports keep their tabs. A **What brought us down** page, opened from the game-over banner and from History.
    - **Statistics** (appended to the navigation): Money, Territory, Organisation, Rivals and Comparison tabs; line, stacked-area and step charts with `recharts` (question 7), each with a table view of the same numbers; a range selector (all, 10 years, 3 years, 1 year). Money through `formatMoney()`; no value computed in the front end beyond scaling an axis.
    - **Achievements** screen and a toast on `achievements_earned`; the earned count on the Main menu.
    - **New game:** the start picker (Standard, Network 2010, Organisation 2013) with the build's progress; the guide switch.
    - **Guide panel**, **Help drawer**, **Glossary** screen.
    - Vitest for each new component; Playwright `m9d.spec.ts`: a new game with the guide, skip a step, open Help on every screen in the navigation, search the glossary, play to the first sale and see its achievement toast, read the Chronicle and Statistics, build the 2010 start and land in January 2010 at stage 2; the downfall page on a game-over save (question 12).

13. **Guards, readings, merge.**
    - **No game change:** `git diff main --stat` on the game's paths (above) empty; golden (seeds 1-3) and the state cache byte-identical and not re-recorded; `make check-timing` alone with the `rival_shown` write in each month (year 30 under 500 ms).
    - **Content:** every new string through the guard and the validator's text rules; the guard's string-literal extension (question 10) with its fixture test.
    - **Hidden values:** the re-draw test (above) and the forbidden-key guard.
    - Unit tests per module; seeded tests (the same save gives the same Chronicle, statistics and achievements; each start on seed 1 twice gives identical saves); Hypothesis: the profile store survives any sequence of earn, record and skip, and never awards twice.
    - Docs: `docs/data-dictionary.md` (the two tables and the profile file), `docs/playtest.md` (a line: the scenario starts are in New game, unlike practice saves), `CHANGELOG.md`, `docs/tasks/README.md`.
    - `make check`, `make e2e`; CI's `check`, `e2e`, `determinism` and `windows` green; merge with a merge commit ending `Milestone-Tag: pl-m9d-done`.

## Acceptance criteria

- [ ] No game change: the diff on the game's paths is empty but for new presentation data; golden snapshots and the state cache byte-identical, not re-recorded.
- [ ] The Chronicle lists storyline endings, the agency's December choices, wars, council votes, captures and successions from logged lines, filterable, with turning points; a game-over save shows "what brought us down" (unit, API, Playwright).
- [ ] Statistics show revenue by product, dirty and clean cash, plazas held, heat band, members and rivals' size and strength bands over time, with a rival comparison on shown values only (unit, API, Playwright).
- [ ] No new endpoint, record or check reads a hidden value (the re-draw test, the forbidden-key guard).
- [ ] A skippable guided first year from New game; a glossary; help for every screen, enforced by a test.
- [ ] Achievements are earned once per profile, from play after the handover only, stored in the profile file and never in a save; practice saves and the builder earn none (tests).
- [ ] The two starts build through the real save path to January 2010 at stage 2 and January 2013 at stage 3, deterministic for a seed, with the seed used recorded; seeds 1-20 read and recorded.
- [ ] Every new string passes the content-rules guard and the validator's text rules.
- [ ] `make check-timing` alone; `make check`, `make e2e`; CI green; merged with `Milestone-Tag: pl-m9d-done`.

## Manual check (Reece)

Start a new game with the guide on: follow two steps, skip one, then turn it off. Press `?` on three screens. Search the glossary for "mandate". Continue to the first sale and see the toast; open Achievements. Open History → Chronicle after a few years of `pt-council` (turning points only), and Statistics' Rivals and Comparison tabs. Build the 2010 start from New game and read the Chronicle's "before you took charge" months. Load a save where the game ended (the session will name one in Decisions made) and read "what brought us down". Read every file in `backend/plaza/data/presentation/` as the data review (PL-0008 §6). Delete a save and see its achievements kept.

## Questions for Reece (each with a proposed default)

1. **How a scenario start is built.** *Default:* played from January 2006 to the handover month through the real save path by the builder (sub-task 9), so the save has a full history, every number reconciles, and no game code changes; about 10-20 s for 2010 and 20-40 s for 2013 (measured in the work). *Alternative:* a constructed January 2010 or 2013 state (new setup code in `plaza.sim`, a rule change outside this brief).
2. **The builder and its seeds.** *Default:* its own copy of `pt-growth`'s and the logistics player's moves (PL-M9c is rebuilding those players, so this milestone copies, never imports); if the seed asked for misses the position, up to four derived seeds, the seed used shown on New game and recorded. *Alternative:* the seed asked for only, and New game reports a miss so the player picks another.
3. **The months before the handover.** *Default:* shown in the Chronicle and Statistics, marked "before you took charge"; achievements count only from the handover. *Alternative:* hidden from both.
4. **The profile.** *Default:* one file per profile, `<save_dir>/profiles/<PLAZA_PROFILE or default>.json`, as TST M25; achievements count in any difficulty, ironman or not (the difficulty is recorded with each), and only in saves started from New game. *Alternative:* ironman only.
5. **The achievements** (Appendix A). *Default:* the 26 listed; none rewards violence, force, seizures or harm. *Alternative:* name any to drop, add or rename.
6. **Rivals' strength over time.** The game keeps rivals' history only each December (size band and plazas, no strength). *Default:* a monthly `rival_shown` record from the Rivals screen's own views, written in each turn's transaction (migration `0017`; outside the state, so no digest moves); older saves fall back to the December rows for earlier years. *Alternative:* December rows only (yearly size band and plazas, no strength range).
7. **Charts.** *Default:* add `recharts`, TST ADR-0001's chart library (as TST's `Sparkline` and `CashChart`), the one new dependency. *Alternative:* hand-drawn SVG charts, no dependency.
8. **The downfall page.** *Default:* game over only, as you asked; a campaign that reaches December 2035 keeps the Chronicle and a follow-up proposes an end-of-campaign page. *Alternative:* both endings, now.
9. **The guide.** *Default:* twelve monthly steps with checks from shown values where one exists and a manual "done"; on by default for a profile's first game; state in the profile. *Alternative:* state in the save (a table), so a copied save carries it.
10. **The guard on front-end strings.** The guard reads comments in `.tsx`, not string literals. *Default:* extend it to string literals in `frontend/src` (a stronger guard, not a new term); any existing hit is reported to you, not suppressed. *Alternative:* keep every new prose string in YAML only and leave the guard as it is.
11. **Chronicle and downfall text.** *Default:* templates over lines the game already wrote; no LLM call. *Alternative:* a fifth text kind for the downfall page through PL-M8's validator.
12. **The game-over save for tests.** *Default:* the session finds a pinned seed on which a plain reference play ends the game (PL-M8 recorded captures with no successor on aggressive seeds 3 and 4), builds it in the e2e fixture through the save path with its own copied moves, and records it. *Alternative:* a unit fixture of logged lines only, with the Playwright check skipped.

## Notes for the session

- sim-core is used as released; a defect goes to Reece.
- Ported files (TST's `profile/store.py`, `AchievementsScreen.tsx`, `GuideScreen.tsx`, `Sparkline.tsx`, `CashChart.tsx`; PT's History tabs; `tests/practice.py`'s moves) carry a header naming their upstream path and commit and what changed.
- The presentation package never writes the game's state, and the db layer's `rival_shown` write is the only new row in a turn.
- Long runs (the starts over seeds 1-20) write their output to files.

## Appendix A: achievements (draft, for Reece's review)

| Key | Title | Earned when (shown values only) |
| --- | --- | --- |
| `first_sale` | First sale | the first sale is logged |
| `money_home` | Money home | the first cash reaches home |
| `network` | A network | stage 2 (20 members) |
| `organisation` | An organisation | stage 3 (60 members) |
| `cartel_stage` | Stage four | stage 4 (200 members) |
| `five_plazas` | Five plazas | five plazas held |
| `ten_plazas` | Ten plazas | ten plazas held |
| `clean_million` | Clean million | clean cash of $1,000,000 |
| `clean_ten_million` | Clean ten million | clean cash of $10,000,000 |
| `first_front` | Open for business | a front laundering in a month |
| `two_years` | Through the escalation | active in January 2008, from a standard start |
| `five_years` | Five years | 60 months played as active |
| `a_decade` | A decade | 120 months played as active |
| `full_term` | Full term | the campaign complete in December 2035 |
| `quiet_years` | Quiet years | organisation heat band at low for 36 months in a row at stage 2 or above |
| `case_dropped` | Nothing to show | a case on the organisation closed without action |
| `council_trust` | The council's trust | mean confidence at 70 or above after a December meeting |
| `challenge_survived` | Still in charge | a challenge to the leader failed |
| `back_in_charge` | Back in charge | the leader released, or the player restored |
| `succession` | The line holds | a successor chosen, and the game goes on |
| `truce` | A truce | a war ended by truce |
| `held_the_line` | Held the line | a war ended with no plaza lost |
| `first_import` | First import | a bought lot delivered |
| `five_lines` | Five lines | sales in all five products in one month |
| `start_2010` | Network to 2016 | the 2010 start played to December 2016 as active |
| `start_2013` | Organisation to 2018 | the 2013 start played to December 2018 as active |

## Reece's decisions (2026-12-12)

Approved as written: all twelve defaults accepted, and Appendix A's achievements as listed.

## Decisions made

Engineering decisions the brief and ADRs left open, with the numbers behind them.

1. **Starts build as a job on their own endpoint.** `POST /api/saves/start` (202, a job id) and `GET /api/jobs/{id}` (month n of N, then the slug, or the failure's code), rather than a `start` field on `POST /api/saves`: the existing endpoint keeps its 201 response and its generated client type. A failed build removes its half-made save; a start no seed reaches reports `start_not_reached` with the seeds tried. The CLI's `new-game --start` builds in the foreground with a progress line.
2. **The builder keeps three searches open (one per sponsor, the lowest-id active members), not one.** With one search the 2013 start missed stage 3 on every seed tried (about 44 members by January 2013). Every other move is the faithful copy of `tests/load.py`, `tests/logistics_reference.py` and `tests/practice.py` at `dd9abc6`. Two other changes were tried and reverted: a cash-reserve guard on recruiting, and letting every route carry cash home. Both left the organisation at 11-14 members by 2013, because the copied economy cannot carry a payroll above 60.
3. **Pay owed at the handover is reported, not fixed.** The builder recruits to a headcount and does not manage money, so on many seeds the player inherits members who are owed pay. The game is unchanged and the start descriptions say so ("Money is often tight, and some members may be owed pay"; "Its pay bill often outruns its dirty cash"). Follow-up: PL-M9c's rebuilt reference players or PL-M10's balance work can give the builder better money management. The seed readings (`uv run python` over `plaza.presentation.starts.build`, seeds 1-20, templates adapter):

**network_2010 (A network, January 2010)**, seeds 1-20, each reached on the seed asked for (one try):

| Seed | Build (s) | Members | Plazas | Heat | Dirty cash | Clean cash | Pay owed |
| ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: |
| 1 | 20 | 30 | 3 | raised | $2,768 | $144,757 | $97,780 |
| 2 | 22 | 29 | 3 | raised | $2,656 | $82,299 | $27,260 |
| 3 | 23 | 29 | 3 | raised | $1,348,289 | $145,089 | $0 |
| 4 | 25 | 30 | 3 | low | $2,889 | $145,001 | $103,110 |
| 5 | 29 | 30 | 3 | raised | $19,251 | $144,272 | $0 |
| 6 | 28 | 30 | 3 | raised | $418,741 | $85,419 | $0 |
| 7 | 26 | 29 | 2 | raised | $2,087 | $145,389 | $226,820 |
| 8 | 34 | 30 | 3 | low | $3,008 | $142,764 | $411,500 |
| 9 | 28 | 29 | 3 | low | $2,816 | $141,905 | $506,880 |
| 10 | 27 | 30 | 3 | raised | $728,883 | $145,793 | $0 |
| 11 | 24 | 29 | 3 | low | $244,001 | $144,633 | $0 |
| 12 | 27 | 30 | 3 | low | $549,117 | $139,951 | $0 |
| 13 | 23 | 30 | 3 | raised | $1,337,436 | $145,572 | $0 |
| 14 | 22 | 30 | 3 | raised | $635,292 | $146,348 | $0 |
| 15 | 24 | 27 | 3 | raised | $1,104,071 | $146,100 | $0 |
| 16 | 27 | 29 | 4 | raised | $594,284 | $144,195 | $0 |
| 17 | 26 | 30 | 3 | low | $2,258 | $89,382 | $442,550 |
| 18 | 27 | 30 | 3 | low | $562,101 | $143,931 | $0 |
| 19 | 28 | 29 | 3 | low | $3,222 | $143,979 | $184,040 |
| 20 | 26 | 29 | 3 | low | $1,161,743 | $144,333 | $0 |

**organisation_2013 (An organisation, January 2013)**, seeds 1-20, each reached on the seed asked for (one try):

| Seed | Build (s) | Members | Plazas | Heat | Dirty cash | Clean cash | Pay owed |
| ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: |
| 1 | 63 | 72 | 3 | raised | $3,157 | $254,613 | $508,470 |
| 2 | 77 | 74 | 3 | raised | $3,052 | $191,034 | $663,670 |
| 3 | 79 | 72 | 3 | high | $1,482,261 | $251,210 | $0 |
| 4 | 77 | 72 | 3 | raised | $2,647 | $189,043 | $537,650 |
| 5 | 70 | 73 | 2 | raised | $2,058 | $250,939 | $296,160 |
| 6 | 73 | 71 | 3 | raised | $324,937 | $193,795 | $0 |
| 7 | 71 | 73 | 2 | raised | $2,374 | $254,267 | $1,210,010 |
| 8 | 73 | 73 | 3 | raised | $3,315 | $182,700 | $1,137,960 |
| 9 | 76 | 74 | 3 | raised | $3,255 | $249,537 | $1,653,750 |
| 10 | 74 | 73 | 3 | raised | $704,580 | $252,216 | $0 |
| 11 | 76 | 75 | 3 | low | $2,881 | $252,666 | $213,590 |
| 12 | 71 | 75 | 3 | low | $545,122 | $247,049 | $0 |
| 13 | 81 | 70 | 3 | raised | $1,807,125 | $118,311 | $0 |
| 14 | 72 | 74 | 5 | high | $2,090,548 | $254,779 | $0 |
| 15 | 72 | 74 | 3 | high | $1,225,449 | $252,817 | $0 |
| 16 | 74 | 73 | 4 | high | $2,425,565 | $251,723 | $0 |
| 17 | 78 | 75 | 3 | low | $2,581 | $197,217 | $1,445,700 |
| 18 | 76 | 73 | 3 | raised | $361,309 | $251,247 | $0 |
| 19 | 81 | 75 | 3 | raised | $2,573 | $251,707 | $816,160 |
| 20 | 74 | 74 | 3 | raised | $1,719,489 | $250,453 | $0 |

   Both starts are reached on the seed asked for on all 20 seeds, so the derived seeds (`seed + 1000 k`) were never needed. 2010 takes 20-34 s; 2013 takes 63-81 s, above the brief's 20-40 s estimate, because the builder plays 84 months at 70 members.
4. **The game-over save (question 12): seed 3**, built by `tests/presentation_fixture.py` through the save path. It uses the builder's moves, plus heavy tax in every held plaza each January (PL-M5b's aggressive player, copied), no successor named, a headcount of 90 and the smuggler background. The agency's cases take the leader into custody in March 2017, and no successor can be found in August 2017 (month 139), which ends the game. The build takes about two minutes. Seeds 1 and 4 were still active at month 240, and seed 5 also ends (month 187). `e2e/m9d.spec.ts` builds it and reads the page from the game-over banner. For Reece's manual check: `cd backend && uv run python -m tests.presentation_fixture <save dir> ended` writes the save `ended`.
5. **Lines of one kind in one month are one Chronicle entry.** The fixture showed that the agency's December warning (`agency_attention`) logs one line per watched member, about 90 each December, so the downfall chain held 308 rows. The Chronicle now shows the month's first line with "(and N more like it that month)" (`chronicle.yaml`'s `more_like_it`). The same save's chain is 26 rows. The December target choices stay visible.
6. **Rivals' own wars and alliances are filtered out of the Chronicle.** Those lines reach the turn log for World news. The Chronicle keeps a war the organisation is in, and an alliance it is party to.
7. **The achievements' locked-and-unseen flag is `secret` in the API, not `hidden`.** `hidden` is a word the forbidden-key guard rejects in any response. The guard checks JSON keys.
8. **Vitest covers the front end's helpers (`src/lib/presentation.ts`), in Node; components are covered by Playwright.** The front end has no DOM test environment, and adding jsdom would be a new dependency. This replaces the brief's "Vitest for each new component".
9. **History opens on the Chronicle.** `e2e/m7a.spec.ts` gains one line that opens the December tab it reads.
10. **Help entries are keyed by route path.** `tests/unit/test_help_routes.py` checks that every route in `App.tsx` has an entry and every entry is a route. In-game screens show a Help button in the header; the Main menu, New game, Saves, Glossary and Achievements show a fixed Help button. The `?` key works everywhere outside text fields.
11. **The content guard reads the front end's strings (question 10).** For `frontend/src`, `tools/content_rules/lint.py` reads string literals and JSX text as well as comments; e2e specs and scripts keep the comment-only reading. Nothing was found in the existing front end, and no term was added. The validator's real-name rule required "Claude" (the Settings screen's adapter name) in the UI word list of `test_presentation_data.py`, and it rejected a capitalised "And" mid-template.
12. **The modules are `history.py` (Chronicle, downfall, statistics), `achievements.py`, `guide.py`, `starts.py`, `profile.py`, `record.py` and `data.py`** under `plaza/presentation/`, rather than one module each for the Chronicle, downfall and statistics: the three share the record reader and the KPI keys.
13. **The 360-month timing fixture is synthetic.** `tests/timing/test_presentation_time.py` writes 360 months of snapshots, logs and `rival_shown` rows directly, because playing 360 months is a nightly-length run. Statistics on it took 80 ms (fastest of three; the bound is 200 ms).
14. **Statistics' range selector cuts the one response in the browser** (`lastMonths`: the last 120, 36 or 12 months, rivals' points from the same month). It does not refetch with `from_turn`, which the API still accepts. The December comparison is kept whole.
15. **Rivals' strength charts:** each rival's chart uses that rival's colour from the plazas chart. The upper band is dashed, so colour follows the rival, not its position in the list.
16. **PL-M3a.1's persistence reference follows the new writes.** `tests/reference.py`'s full-rewrite turn now writes `rival_shown`, as `saves.run_turn` does. Its `dump` leaves out `save_start.token`, as it already leaves out the slug: the token is a random identity for each save file, which the profile uses so that a reused slug counts as a new save. Without both changes, `test_live_saves.py` compared a turn that writes the row against a reference that does not, and two saves whose tokens differ.
17. **Presentation reads use the kept state.** `read_record` takes the state this process kept at its last commit (`plaza.db.live`, checked against the file's stamp under the save's lock) and falls back to a cold read. Opening a save already keeps its state, and the event words' write after each turn keeps the new one. Without this, the achievement check after every Continue made a second cold read: about 0.9 s on the game-over save at month 140, against 0.05-0.2 s now for the downfall page. The state is recalled without the save's lock, because an action arriving while a read held it would answer busy. Every in-game screen asks for the guide, so when the guide is not eligible or is off, `GET /guide` answers from the profile and the save's start row alone (`open_save(..., keep=False)`), with no steps. The first e2e run showed why: on a fixture save's first load, the guide's full read alongside the screen's own cold reads took the page past 5 s (`m3c.spec.ts`'s named-shipments test), and an e2e game earning "First sale" in the shared profile hid the m9d toast (the spec now starts from an empty profile).
18. **The header on a game-over save shows the month the game ended and "Game over".** Since PL-M0 it showed the campaign's last month (December 2035) and "Campaign complete" for any ended save. `GET /state` gains `ended_date_label`. A completed campaign is unchanged.
19. **sim-core v1.0.0.** The work was built on v0.5.0. PL-M9b (v1.0.0, exact draws) merged into `main` first and then into this branch with no conflict outside `CHANGELOG.md` and `docs/tasks/README.md`. `make check`, `make e2e` and CI (`check`, `e2e`, `determinism`, `windows`) are green on the merge. The game-over fixture still ends on seed 3 in August 2017. The seed readings in decision 3 were taken on v0.5.0; PL-M9b's calibration moved none of 1,030 games.

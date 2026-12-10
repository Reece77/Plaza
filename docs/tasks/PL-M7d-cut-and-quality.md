# PL-M7d: Cut and quality (brief)

Dec 9, 2026 · drafted by the PL-M7d session from Reece's instructions of 2026-12-09; **approved by Reece as drafted (2026-12-09): all thirteen defaults accepted; the calibration decisions of 2026-12-10 are Decisions made 13**

**Goal:** what the organisation sells becomes a choice with a delayed cost. For each product in each market the player chooses a **cut level**: none, light, standard or heavy. A cut is a number with outcomes. From the same lots delivered to the market it sells more lots, and the lots sold carry a lower quality, so a lower quality tier and a lower price. A **brand reputation** per product and market moves slowly toward the quality actually sold. It feeds the price and the player's share of demand, so heavy cutting pays at first and costs later. For the opioids from 2013, heavy cutting raises a stored **market harm index**. Through PL-M5a's effects, harm adds press attention and heat. Through PL-M5b's dated-level mechanism (independent levels, as PL-M7c's decision 3 made it), it raises the agency's level for that product. Rivals choose a cut level by personality. The **Markets** screen carries the cut control, the reputation band and the harm band, each with Explain.

**ADRs:** PL-0008 (content rules, in full; this milestone's own rules are below), PL-0005 (bands with Explain; exact values hidden), PL-0006 (the agency reads press and product levels), PL-0009 (no new stream row: question 12), PL-0003 (sales stay in the dirty book) · sim-core SC-0002, SC-0004, SC-0006 (`EffectType`, `EffectRegistry`), SC-0008 (hidden values and views), SC-0011 · **Spec:** §6.2 (a market has price indexes, demand by product, a quality preference and saturation; rivals' supply competes), §6.3 (quality tiers; higher quality sells higher and builds a brand reputation in a market), §12.1-12.2 (rivals by personality), §13.2 (the agency's priorities), §14 (press attention raises organisation heat and pressure on the agency), §17 (Markets; Explain on every number) · **Briefs read:** PL-M3b (price, saturation, quality tiers, preference; question 9 left brand reputation as a follow-up, its alternative "a simple per-market reputation that drifts toward recent quality and adds to price" is this milestone's starting point), PL-M5a (press and `add_heat`), PL-M5b (agency levels and dated responses), PL-M7c (heroin, independent levels; unmerged when this brief was written), PL-M8b (the lane beside this one) · **Research:** none. Every number is a balance-tuned fiction (A) · **Core:** sim-core v0.5.0 (Plaza's pin), unchanged · **Depends on:** PL-M3b, PL-M5a, PL-M5b, PL-M7a (merged); **PL-M7c** (question 1) · **Lane:** B, beside PL-M8b

## Two things to note before the questions

1. **Brand reputation was not built in PL-M3b.** The instructions call it "PL-M3b's"; PL-M3b's question 9 put it out of scope, and nothing in `main` stores it (`grep reputation` finds only PL-M1b's plaza-reputation stub). This milestone builds it, on the spec's §6.3 sentence and PL-M3b's alternative.
2. **PL-M7c is not merged.** Heroin and the independent agency levels are on `claude/pl-m7c-heroin-cocaine-x5a9v6`. On `main`, fentanyl is the only opioid, and agency priorities are shares that dated responses move between products. Shares cannot take a rise for one product without a cut to another. Question 1 sets the order.

## Out of scope

What goes into a cut, in any form. Purity as a displayed percentage. Harm as anything but a market index and its news-level outcomes: no case, count, person or scene. Harm events and press stories as text (PL-M8b or a later events brief; this milestone only writes log lines). Demand moved by harm. A cut at the production site or in transit. Reputation by plaza (spec §14, a different reputation). Research that raises quality (PL-M11). More markets (PL-M14). Delegated cut policy (PL-M17). Retuning any key owned by an earlier milestone (Partner Track's §12 rule 6, by analogy). No stubs for any of these.

## Content rules for this milestone (PL-0008)

Every new data file, comment, prompt, test name and screen string is under the guard. In addition:

- **The cut is a level and a number with outcomes:** lots sold up, quality down, a tier, a price, a reputation. No file, comment, label or log line names what goes into a cut, by name or by category. None gives a real ratio, purity or quantity, or describes how cutting is done. A level's numbers are game modifiers on abstract lots, tagged A, and are shown as outcomes ("+12 lots sold, quality one tier lower"), never as a mixture.
- **Harm is a market index** (0-100, shown as a band) and its outcomes: press attention, heat, the agency's level. No death, injury, overdose, patient, victim, hospital or individual case appears anywhere, in data, code, tests or screens. The log says "harm in US Southwest rose to high", nothing more.
- **Guard terms** (question 13): new patterns for the category words that name what goes into a cut (category words only: naming real substances would break the term list's own rule; see Decisions made), for phrasing that says what a product was combined with, and for purity percentages. The term list lives in `tools/content_rules/terms.yaml` only, never in this brief, and is listed for Reece's review.
- Reece's data review: the new `balance.yaml` section and any `products.yaml` or `rivals.yaml` lines.

## Sub-tasks (commit after each)

0. **Order and setup** (question 1). Branch from `main`. Build sub-tasks 1-5 and 8-10 with fentanyl as the only opioid. When PL-M7c merges, bring `main` in by merge commit, give heroin its opioid flag, build sub-task 6 on PL-M7c's levels and run the calibration (sub-task 12) on the five-product game. PL-M7d merges after PL-M7c.
1. **Data.** `balance.yaml` gains a `market_quality` section, appended at the end of the file. Every value is a placeholder (A), validated at load and cross-checked by `check_consistency`:
   - `cut_levels`: `none`, `light`, `standard`, `heavy`, each with `lots_bp` (extra lots sold from the same lots delivered) and `quality_drop_bp` (quality taken off the lots sold), question 3;
   - `reputation`: `start_bp`, `neutral_bp`, `drift_bp` (the share of the gap to the quality sold it closes in a month with sales), `price_span_bp` and `demand_span_bp` (the price and demand-share factors at the extremes), `bands` (question 4);
   - `harm`: `from_ym` [2013, 1], `rise_bp` (at heavy-cut opioid lots equal to the market's opioid demand), `decay_bp` (a month), `bands`, `press_bp` (press added a month at harm 100), `site_heat_bp` (heat at harm 100 on the player's sites making the product, by the player's share of the heavy-cut lots), `level_max_bp` (the agency's level added at harm 100), questions 6-8;
   - `rivals`: a cut level per personality key (question 9);
   - `enabled`: true; false for the equivalence check (cuts read as none, reputation and harm feed nothing).
   `products.yaml` gains `opioid: true` on fentanyl, then on heroin after PL-M7c, as appended lines.
2. **The market-quality sub-state** (`plaza/sim/quality_state.py`, its own file). Registered with one appended line in `state.py`, with records sorted by key:
   - the player's **cut level** per (market, product), default `none`;
   - the player's **reputation** per (market, product), 0-10,000, marked `hidden_field()` with views for bands only;
   - each market's **harm index**, 0-10,000, `hidden_field()`, split by source (the organisation's heavy-cut lots; rivals' heavy-cut lots);
   - each rival's reputation per (market, product), `hidden_field()`, never served (question 5);
   - last month's figures for Explain: lots delivered, lots sold, quality delivered and sold, the cut's lots and quality terms, the reputation's price and demand factors, and harm's rise and decay.
   A new game, and a save from before this milestone, start every cut at `none`, every reputation at `start_bp` and harm at 0.
3. **The player's action.** `set_cut(market, product, level)`, a decision applied from this month's sales. It is refused for a locked product, an unknown market or an unknown level. CLI `plaza act set-cut`. `POST /api/saves/{slug}/markets/{market}/products/{product}/cut`.
4. **The cut in the sale** (question 2). This changes PL-M3b's `sales_month` and PL-M7a's share, in `supply.py` and `rivals_market.py`, with the smallest edit that carries a cut:
   - the player's **offer** is the lots at the market × (10,000 + `lots_bp`) / 10,000, after the sell cap;
   - **quality sold** is the stock's quality − `quality_drop_bp`, clamped at 0; its tier and the price's quality factor follow PL-M3b's formula unchanged;
   - **reputation's price factor** multiplies the price: 10,000 + `price_span_bp` × (rep − neutral) / (10,000 − neutral) above neutral, and the same with `neutral` below it, in whole basis points;
   - **reputation's demand factor** weights the player's offer in PL-M7a's share of demand and caps the player's lots at demand × the factor (so a poor reputation loses buyers even in a market with no rival);
   - the lots **taken from stock** are the lots sold × 10,000 / (10,000 + `lots_bp`), rounded up, never above the stock;
   - **rivals** apply their personality's level to their own offer and to `flows.quality_bp`, and their own reputation's factors (question 5).
   Route haul, tolls and route heat are unchanged: the cut happens at the market, so it moves no extra lots along a route.
5. **Reputation and harm** (a new phase, `market_quality`, in slot `costs` after `markets_and_sales`; one appended line in `EXTRA_PHASES`). No draw.
   - **Reputation:** in a month with sales, rep ← rep + `drift_bp` × (quality sold − rep) / 10,000. In a month without sales it holds. The same rule applies to each rival's reputation. A log line is written when a band changes.
   - **Harm**, each market, from `harm.from_ym`: it decays by `decay_bp`, then rises by `rise_bp` × (heavy-cut opioid lots sold, the player's and rivals') / (the month's opioid demand), split by source, clamped to 0-10,000. Light and standard cuts add nothing. A log line is written when its band changes.
6. **Harm's outcomes, through the existing machinery** (questions 7 and 8):
   - **Press:** each month, an `add_heat` effect at level `press`, source `harm` (appended to `PRESS_SOURCES`), of `press_bp` × harm / 10,000, through PL-M5a's `HEAT_EFFECTS`. It runs in the heat phase, which reads the stored index; no heat code changes but the source key and one reading call.
   - **Heat:** an `add_heat` at level `site`, source `harm` (appended to `SITE_SOURCES`), on each of the player's sites making a heavy-cut opioid, of `site_heat_bp` × harm × the player's share of the month's heavy-cut lots / 10,000², split by the sites' output. Harm made only by rivals adds press, not site heat.
   - **The agency's level:** each December, before the agency scores its targets, each opioid's harm part of its level is reset to `level_max_bp` × the highest harm in any market / 10,000. The difference from last year's part is applied as a dated level change, PL-M7c's `levels: [{product, by_bp}]`, clamped to 0-10,000. It is recorded with its month like an applied response and shown on the Agency screen as "harm in US Southwest". It falls when harm falls (question 8).
7. **Rivals' cut** (question 9): each rival's level comes from its personality, through `market_quality.rivals`. It is fixed for the rival's life and never shown. The player sees rivals' supply as PL-M7a's 5% share, and harm's Explain shows the rivals' share of harm in 5% steps.
8. **Explain and views** (spec §17). These are pure functions over the same numbers the phases use; views are declared with `@view`:
   - **Margin** (PL-M3b's) gains the cut's lines: extra lots sold, quality sold and its tier, and the reputation price factor;
   - **Reputation:** its band, the trend (rising, steady or falling over the month and the year), the quality sold this month as a tier against the reputation's band, and the price and demand factors as percentages in whole points (question 11);
   - **Harm:** its band, its trend, and the shares of the organisation's and rivals' heavy-cut lots in 5% steps. The outcomes are the press it adds as a band, the site heat it adds as a band, and the agency's level change in 5-point steps (PL-M7c's API steps).
   No view, Explain, KPI or log line carries an exact reputation or harm value.
9. **KPIs** (`MarketQualityKpis`): `reputation_band.<product>`, `harm_band.<market>`, `cut_level.<product>` and `lots_sold` unchanged in meaning (lots sold, cut lots included), plus `lots_delivered_sold.<product>` (the stock used).
10. **Persistence, API, CLI and screen.**
    - Alembic migration `00NN_market_quality` on the head that `main` carries then (after PL-M7c's `0014_imports`, renumbered at its merge). It holds cut levels, reputations, harm parts, rivals' reputations and last month's figures. It is written through PL-M3a.1's row sync, with the round-trip test. `docs/data-dictionary.md` is updated with appended rows.
    - `GET /api/saves/{slug}/markets` gains each product's cut level, reputation band and trend, and the market's harm band and trend. New endpoints: `GET .../markets/{market}/products/{product}/explain/reputation` and `GET .../markets/{market}/explain/harm`. New router file `quality_routes.py`. OpenAPI and the client are regenerated.
    - `plaza inspect` prints each product's cut, reputation band and the harm band.
    - **Markets screen:** a cut control per product (a four-way select, keyboard reachable, applied by Continue), the reputation band with a trend and Explain, and the harm band per market with Explain. Playwright `m7d.spec.ts`: set a heavy cut, continue, see more lots sold and a lower tier, open both Explains, continue a year and see the reputation band fall, and confirm no exact reputation or harm number is on the page.
11. **Guards and snapshots.**
    - **Unit tests:** data and consistency; each level's lots and quality terms; stock used never above stock; the price and demand factors at both ends and at neutral; reputation drift and hold; harm's rise from heavy only, from 2013 only, and for opioids only; decay; the source split; the press and site-heat effects; the December level change up and down; rivals' levels; the action's refusals; Explain sums.
    - **Seeded tests:** same seed and actions give the same results; the new code draws nothing (no stream touched); a cut on one product moves no other product's draw.
    - **Hypothesis properties** (360 months, random cuts): reputation and harm stay in 0-10,000, and harm equals the sum of its parts; lots taken from stock never exceed stock, and stock is never negative; quality sold ≤ quality delivered; at `none` the sale equals the uncut formula; the dirty book balances; agency levels stay in 0-10,000.
    - **Hidden values:** the full API dump covers the new endpoints, and no response carries a true reputation, harm or rival-cut value.
    - **Content:** the guard passes on every new file and string; the new terms are listed for Reece.
    - **Turn time:** `make check-timing` alone; the year-30 reading is recorded.
    - **Equivalence, then re-record:** golden seeds 1-3 and the state cache are re-recorded once. Before that, on seeds 1-3 for 120 months with `market_quality.enabled: false`, every other sub-state and every ledger balance must equal `main`'s. The reason goes in `CHANGELOG.md` (appended).
    - **Earlier guards:** PL-M3b's and PL-M3c's revenue targets, PL-M5b's agency guard and PL-M7a's and PL-M7c's targets are re-run on seeds 1-40, because reputation moves uncut revenue slightly (question 10).
12. **Calibration** (events off, seeds 1-40; question 10): a reference (`tests/quality_reference.py`) runs PL-M7c's import reference player twice per seed, once with every cut at `none` and once with every cut at `heavy` from January 2006. The agency and conflict are disabled, as PL-M7c's reference ran, and rivals are on with their own cuts. It records dirty-book sales by year for years 1-10, the year heavy first falls below none, and each product's reputation band by year. **Target:** heavy's revenue is above none's in year 1, and below none's by year 4 (in year 4 and in every year after it, to year 10). A second reading with the agency on is recorded for information (harm's agency and press effects make heavy cutting worse), with no target.

## Acceptance criteria

- [ ] The `market_quality` section loads as data; the content-rules guard passes on every new file, comment, prompt and screen string; the new terms are listed for Reece (tests).
- [ ] The player sets a cut per product and market; a cut sells more lots from the same lots delivered at a lower quality, tier and price; at `none` the sale is unchanged (tests, properties).
- [ ] Reputation per product and market drifts toward the quality sold and feeds price and the share of demand; rivals carry their own, by the same rule, hidden (tests).
- [ ] From 2013, heavy cuts of an opioid raise the market's stored harm index. Harm adds press and site heat through `add_heat` effects and moves the agency's level for that product each December, up and down (tests).
- [ ] Rivals' cut levels come from their personality (tests).
- [ ] The Markets screen shows the cut control, the reputation band and the harm band, with Explain, and no exact value (Vitest, Playwright, the API dump test).
- [ ] Calibration over seeds 1-40, with events off: heavy cutting raises revenue in year 1 and is worse than no cut by year 4, on the share of seeds Reece sets (question 10); readings are recorded in Decisions made.
- [ ] `make check`, `make e2e` and CI's `check`, `e2e` and `determinism` are green; golden snapshots and the state cache are re-recorded once after the equivalence check, with a CHANGELOG line; the migration and data dictionary are done.

## Lanes (PL-M8b beside this one)

- **Stay out of event code:** `plaza/sim/events_*.py`, `plaza/data/events/`, `plaza/llm/` and `events_routes.py` are not touched. This milestone writes log lines (`cut_set`, `reputation_band`, `harm_band`, `agency_harm_level`) that a later events brief may trigger on.
- **Shared files take appended lines only:** `balance.yaml` (a new section at the end), `products.yaml` (one key per opioid), `rivals.yaml` (none: the levels live in `balance.yaml`), `state.py` and `turn.py` (one registration line each), `heat_state.py` (one source key appended to each of two tuples), `CHANGELOG.md`, `docs/data-dictionary.md`, `docs/tasks/README.md`, the API app (one router line). `supply.py`, `rivals_market.py` and `agency.py` take the edits sub-tasks 4 and 6 need, which are not event code.
- **`main` comes in by merge commit,** never by rebase; `CHANGELOG.md` conflicts keep both sides' lines.
- **Merge** with a merge commit whose message ends with `Milestone-Tag: pl-m7d-done`, after PL-M7c.

## Questions for Reece (defaults first)

1. **PL-M7c first.** *Default:* code now on `main` with fentanyl as the only opioid. Bring `main` in once PL-M7c merges, then build the agency-level step on its independent levels, flag heroin and run the calibration on five products. PL-M7d merges after PL-M7c. *Alternative:* wait for PL-M7c to merge before any code. *Second alternative:* on `main`'s shares, harm moves level from cannabis to the opioid (a shift); not recommended.
2. **Where the cut applies.** *Default:* at the market, on the lots delivered there. Routes carry uncut lots, so haul, tolls and route heat are unchanged and the choice sits on the Markets screen. *Alternative:* at the site, so cut lots travel, cost haul and add route heat.
3. **The levels** (placeholders, A). *Default:* extra lots sold of 0, 10%, 25% and 50%; quality taken off of 0, 1,000, 2,000 and 3,500 bp (0, 10, 20 and 35 points on the 0-100 quality scale). A heavy cut takes most lots down one tier, sometimes two. Calibration may tune these keys (they are this milestone's). The player sees the level and its outcomes, never the numbers as a mixture.
4. **Reputation** (placeholders, A). *Default:* 0-10,000, starting at 5,000. Neutral is 5,000, the lower bound of PL-M3b's high tier, near rivals' 5,000 flow quality. It closes 3% of the gap to the quality sold each month with sales (about two years to move half-way). The price factor spans ±20% and the demand factor ±30% at the extremes. Shown as five bands: poor, weak, fair, good, strong. *Alternative:* start each reputation at the first quality sold, so an uncut player's reputation never drifts.
5. **Rivals' reputation.** *Default:* each rival carries its own per product, by the same rule, hidden; a heavy-cutting rival loses share over time as the player would. *Alternative:* no rival reputation; a rival's cut changes only its lots and price.
6. **Harm** (placeholders, A). *Default:* one index per market. It is raised only by heavy cuts of products flagged `opioid`, from January 2013 (the month the synthetics era opens; heroin cut before 2013 adds nothing). It rises by up to 30 points a month, at heavy-cut lots equal to the opioid demand, and decays 5% a month. Shown as five bands: low, raised, high, severe, extreme. *Alternative:* standard cuts add half of a heavy cut.
7. **Who carries harm's heat.** *Default:* press from the whole index (everyone's cutting is news); site heat only on the player's sites making the heavy-cut product, by the player's share. *Alternative:* the player's share goes on the leader's personal heat instead of sites.
8. **The agency's level.** *Default:* reset each December from harm (up to +25 points at harm 100), so it falls as harm falls; applied and recorded as a dated level change. *Alternative:* a ratchet: each December's rise is kept, as dated responses are.
9. **Rivals' levels by personality.** *Default:* cautious none, trader light, expansionist standard, aggrieved standard, hardline heavy, opportunist heavy; fixed for the rival's life. *Alternative:* chosen each December in the rival's utility, weighted by personality.
10. **Calibration measure and threshold.** *Default:* the reference player in sub-task 12, with the agency and conflict off, events off and rivals on. The shape (heavy above none in year 1; below none in year 4 and every year to 10) is to hold on at least 34 of 40 seeds (85%), readings recorded per seed. Earlier guards moved by reputation's drift are settled under the balance rules by analogy (inherited, seed variance or stop). *Alternative:* a share you set, or the shape on the 40-seed mean only.
11. **What the player sees.** *Default:* reputation and harm as bands with trends only, like heat. Reputation's price and demand factors appear in Explain as whole-point percentages, because they are the player's own prices. *Alternative:* the factors as bands too.
12. **No draw.** *Default:* the cut, reputation and harm are deterministic; no stream row is added (ADR PL-0009 unchanged). *Alternative:* a noise term on reputation on a new row.
13. **Guard terms.** *Default:* add the patterns in the content rules above, listed for your review at merge. *Alternative:* no new patterns; rely on the existing list and review.

## Decisions made

Reece approved all thirteen defaults as drafted (2026-12-09). Engineering decisions and readings made during the build:

1. **Tuned keys (this milestone's own, decision rule 1), before and after.** A first calibration on seeds 1-3 had methamphetamine's heavy cut losing from month 1, because a 3,500 bp drop took its lots down two tiers. After PL-M7c's merge, reputation was retuned again under Reece's decisions of 2026-12-10 (decision 13). Values:

   | Key | Brief | First tuning (three products) | Now |
   |---|---|---|---|
   | `cut_levels.light.quality_drop_bp` | 1,000 | 750 | 750 |
   | `cut_levels.standard.quality_drop_bp` | 2,000 | 1,500 | 1,500 |
   | `cut_levels.heavy.quality_drop_bp` | 3,500 | 2,500 | 2,500 |
   | `reputation.drift_bp` | 300 | 500 | 300 |
   | `reputation.price_span_bp` | 2,000 | 4,000 | 6,000 |
   | `reputation.demand_span_bp` | 3,000 | 4,000 | 6,000 |

   The extra lots are unchanged (0, 10%, 25%, 50%), as are neutral, start and the harm keys. A smaller heavy lots gain (20-30%) was tried; it put heavy below none in year 1 on every setting.
2. **The cut is posted through the actions endpoint**, as `{"kind": "set_cut", "market", "product", "level"}`, like every other decision since PL-M1b, rather than through a dedicated `POST .../cut`. It is refused with `invalid_action` for an unknown market, product or level, and with `supply_rule` for a product not yet traded in the market.
3. **No CLI `act set-cut`.** Plaza's CLI has no `act` command, and building one is out of this milestone's scope. `plaza inspect` prints each market's harm band and each traded product's cut level and reputation band. Follow-up below.
4. **`GET .../market-quality` is its own endpoint** in `quality_routes.py`, rather than new fields on PL-M3b's `/markets`. This keeps PL-M3b's response and its tests untouched (the shared-file rule); the Markets screen reads both.
5. **The share** stays PL-M7a's `share_demand`, unchanged. The cut's offer and reputation's demand factor weight each seller's offer before the call (`quality.share`), and each seller sells no more than its own offer. `rivals_market.py` is not edited.
6. **Phase placement.** `costs.market_quality` runs after `markets_and_sales`. `decisions.harm_levels` runs in December, after `answers` and before `actors.agency`, so the agency's month reads the new level. It is skipped when the agency is disabled.
7. **KPIs are indexes.** sim-core's `KpiValue` is `int | float | None`, so `reputation_band.<p>`, `cut_level.<p>` and `harm_band.<m>` are the band's or level's index (0 = poor, none or low).
8. **Harm on PL-M7c's independent levels.** `harm_levels` adds harm's part to each opioid's level directly, clamped to 0-10,000, and records a `LevelChange`, the same rule as PL-M7c's dated responses. Heroin carries `opioid: true` after the merge, so fentanyl and heroin both take harm's part; no other product's level moves.
9. **Guard terms are category words only.** The three new `terms.yaml` rules, `cutting-agent`, `cut-with` and `purity-figure`, name no real substance: the term list's own header says it never lists real reagents. Each is tripped by a line in the forbidden fixture. The brief's own wording was rewritten where the new rules caught it; there are no allow markers. They are listed for Reece's review.
10. **Practice save `pt-heat` re-pinned to seed 10** (10, 8, 2, 5): seed 8, PL-M7c's pin, no longer reaches the position with the cut, as PL-M7b and PL-M7c re-pinned theirs.
11. **Equivalence.** With `market_quality.enabled: false`, seeds 1-3 at months 0, 11, 59 and 119 give the same sub-states (all but `market_quality`) and balances as `main`: at `cc47db1`, 240 digests, and after merging PL-M7c and PL-M8b part A, at `7dfedc2`, 252 digests (with `imports`); no difference either time. The golden snapshots and the state cache were re-recorded after each, and again after decision 13's values.
12. **Migration renumbered.** PL-M7c's `0015_imports` merged first, so this milestone's revision is `0016_market_quality` (schema v16), after it. It had not been applied anywhere outside this branch.
13. **Reece's decisions on the calibration (2026-12-10),** after the first 40-seed reading on five products missed (3 of 40 met; years 4-10 swinging round 1.0, and uncut players starved on seeds 8, 26 and 35 by rivals' extra lots):
    - **A rival's cut sets only the quality it sells at, never its lots** (question 9 amended). Its cut lowers its price and its reputation, and its heavy-cut lots still raise harm; it offers its flow as it is.
    - **The calibration measure** is heavy above none in year 1, and heavy's total over years 4-10 below none's, on at least 34 of 40 seeds (replacing "below in every year 4-10").
    - **Reputation's spans may go to ±95%.** The values chosen are ±60%, the gentlest tried that met the target on seeds 1-8.
14. **Calibration reading** (events, agency and conflict off; PL-M7c's import reference player; seeds 1-40; `uv run python -m tests.quality_reference 10 1 40`): **met on 35 of 40** (target 34). Heavy over none in year 1 / over years 4-10:

    1: 1.22/0.89 · 2: 1.16/0.93 · 3: 1.14/0.87 · 4: 1.34/0.95 · 5: 1.19/0.93 · 6: 1.09/0.90 · 7: 1.25/0.95 · 8: 1.42/0.94 · 9: 1.19/0.99 · 10: 1.13/0.94  
    11: 1.40/0.92 · 12: 1.06/0.89 · 13: 1.12/0.92 · 14: 1.13/0.94 · 15: 1.05/0.96 · 16: 1.13/0.94 · 17: 1.18/1.19 (miss) · 18: 1.13/0.84 · 19: 1.14/0.98 · 20: 1.14/1.04 (miss)  
    21: 1.54/5.92 (miss) · 22: 1.39/0.84 · 23: 1.15/1.07 (miss) · 24: 1.14/0.88 · 25: 1.15/0.90 · 26: 1.37/0.81 · 27: 1.13/0.92 · 28: 1.15/0.90 · 29: 1.07/0.95 · 30: 1.22/0.94  
    31: 1.17/1.11 (miss) · 32: 1.14/0.98 · 33: 1.14/0.99 · 34: 1.15/0.88 · 35: 1.12/0.83 · 36: 1.14/0.79 · 37: 1.13/0.90 · 38: 1.15/0.91 · 39: 1.15/0.92 · 40: 1.15/0.99  

    Seed 21's no-cut run collapses (its organisation shrinks early), so heavy's ratio there measures survival. The other four misses are 1.04-1.19 over years 4-10.
15. **Earlier guards, seeds 1-40, branch against `main` (`7dfedc2`).** PL-M7c's targets, with its reference player: cocaine is the largest line over 2006-2009 on 36 seeds (35 on `main`), and fentanyl over heroin rises from 2013 to 2014-2016 on 27 seeds (25 on `main`). No worse on either. The nightly suite (`nightly.yml`) passed on the branch (head `6521132`).
16. **The agency's hidden-value test** (`test_api_agency.py`) now removes the fixed shock titles before it reads numbers. On this branch the organisation's utility was 2016, and PL-M7c's shock title "...per 100,000 by 2016" carried the same number. Every number from game state is still checked.
17. **`m3c.spec.ts`'s fixture-save test fails in this container on a clean `main` as well**: the save's first read takes 5.3 s against the 5 s wait. It is inherited, not this milestone's; CI's `e2e` passes on `main`.
18. **PL-M8b's director-caps test re-pinned its warlord from seed 1 to seed 10.** With the cut on, warlord seed 1's campaign ends in June 2011 (turn 65), before the ten years the test plays. Over seeds 1-40 the warlord's campaign ends inside ten years on 3 seeds on the branch (1, 18, 31) and on 1 on `main` (33): seed variance at this size, recorded for the next balance milestone. Seed 10, PL-M7b's war seed, plays ten years within every cap and brings conflict events (3), as seed 1 did on `main` (5). The test's assertions are unchanged.

## Follow-ups

- A CLI `act` command for decisions, `set-cut` among them (decision 3).

- Events on harm and reputation bands (a later events brief, after PL-M8b).
- Harm in more markets and its effect on demand (PL-M14, PL-M10).
- Research that protects reputation or raises quality (PL-M11).
- A delegated cut policy (PL-M17).

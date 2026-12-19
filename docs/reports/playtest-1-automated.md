# Playtest 1: automated run of the Script tab

**For Reece.** An automated tester walked every step of the "Plaza Playtest 1" Sheet's Script tab (rows 0.1 to 21.1) in a real browser against Plaza 1.0.0 (`main` at `3b58fe9`, PL-M10's merge). It records whether each control the step names exists where the step says, what happened, and any error or confusing label. It changes no game code. It does not score the Scorecard: the verdicts and the overall feel are yours.

## How it was run

- **Build:** `main` at `3b58fe9` (Plaza 1.0.0), fresh `uv sync` and `pnpm install`.
- **Saves:** `make practice-saves` built all seven in 54 s (1 to 13 s each). Each script row started from an untouched copy of its save, which is the same as rebuilding it (step 0.4).
- **Game:** the API (`uvicorn plaza.api.app:app`, port 8000) and Vite (port 5173), the same pair `make dev` starts. The LLM adapter was the default with no key, **templates**, as on your machine without `ANTHROPIC_API_KEY`.
- **Browser:** headless Chromium driven by Playwright at 1440 × 900. There is a full-page screenshot per step, under `docs/reports/playtest-1-screenshots/`, resized to 1000 px wide as JPEG to keep the repository small.
- **Critical events:** where one blocked Continue, the tester answered it with option A (the cautious first choice) and noted it.
- **Not reproducible here:** GitHub Desktop, PowerShell and `Plaza.cmd` (steps 0.1 to 0.3) are Windows-only. Their Linux equivalents were run instead.
- **Hidden values:** the tester read one hidden value, read-only from a scratch copy of the save, to judge step 12.4 (who turned in `pt-heat`). It is **not named here**, so row 12 is still a fair exercise for you.

**Legend.** *Control*: **found** (where the step says), **found elsewhere** (exists, but not where the step says), **not found** (no such control in the game), **broken** (exists but misbehaves). *Check*: whether the step's "Check" column held: **met**, **partly**, **not met**, or **n/a** (could not be tested).

## Summary

| | Steps (60 in all) |
| --- | --- |
| Control found | 44 |
| Control found elsewhere | 5 (3.2's Sponsor, 4.2, 5.1, 12.1, 19.1) |
| Control not found | 4 (5.4, 5.5, 9.2, and 20.1's multi-month Continue) |
| Control broken | 2 (8.3, 12.3: the screen shows the old state until reloaded) |
| Not automatable | 5 (0.1, 0.3 and 0.4 are Windows or manual steps; 12.2 is your guess; 21.1 is your score) |

The game ran without a single crash, server error or failed turn in about 400 Continues. The one HTTP error was a harmless 400 after buying an import (fix 14). The most important things for you to know before you play:

1. **`docs/playtest.md` and the Script are out of date for four saves.** PL-M10 re-pinned seeds, so `pt-heat`, `pt-captured`, `pt-war` and `pt-import` now build at other dates and positions (table below). The Script's "Saves > pt-captured (August 2013)" and "pt-import (October 2007)" will not match what you load.
2. **All seven practice saves look identical on the Saves screen.** Every one is listed as "Practice / The Leader". The save name (`pt-start`, `pt-heat` …) is shown nowhere, so only the Turn and Date columns tell them apart.
3. **Three script steps ask for controls the game does not have:** paying an import producer (5.4), moving an imported lot to market (5.5) and planning a named shipment (9.2). All three happen automatically.
4. **Two screens show stale state after an action until you reload the page:** a site upgrade (8.3) and cutting out a suspect (12.3).
5. **Several scenarios fall apart within a month or two.** In `pt-war` both wars end by "the agency's pressure" at the first Continue. In `pt-council` both holders are gone by May 2013. In `pt-growth`, Río Claro takes plazas, which hides the effect of a heavy cut.

## Practice saves: documented against built

| Save | `docs/playtest.md` says | Built at 1.0.0 |
| --- | --- | --- |
| `pt-start` | seed 1, January 2006 | seed 1, Jan 2006: 9 members, 1 site, 1 route, 1 front. **Matches.** |
| `pt-growth` | seed 1, January 2009; 24 members, cell, 3 sites, 4 routes, investigation open on a route | seed 1, Jan 2009: 26 members, 3 sites, 4 routes, investigation on Highway 15. **Also an open war** (Río Claro attacks Sierra Madre (Durango)), whose critical event blocks Continue at once. |
| `pt-heat` | seed **10**, January **2011** | seed **2**, **Aug 2011**: raised heat, 2 open cases, 16 members under suspicion. |
| `pt-council` | seed 21, December 2012, mean confidence about 34 | seed 21, Dec 2012, mean 34. **Matches.** |
| `pt-captured` | seed **4**, **August 2013** | seed **1**, **Jul 2010**: the leader in custody, trial open. |
| `pt-war` | seed 1, February 2010; **the organisation attacked** a rival's plaza in January 2010 and fights at open conflict | seed 1, Feb 2010: **the organisation is the defender in two wars** (Río Claro over Sierra Madre (Durango) at pressure; Los Robles over Sierra Madre (Chihuahua), where it fights at open conflict). Both end at the next Continue. |
| `pt-import` | seed 1, **October 2007** | seed 1, **Aug 2007**: 15 lots from Andes Associates due this month at Nogales, and **two** other offers open (Ribera Trading, Ribera Brothers). |

## Step by step

Screenshot paths are relative to `docs/reports/`.

### Prep

| Step | Control | Check | What happened | Screenshot |
| --- | --- | --- | --- | --- |
| 0.1 | n/a | met | GitHub Desktop is Windows-only. `git fetch` showed `main` at `3b58fe9` with nothing to pull. | — |
| 0.2 | found | partly | `make practice-saves` built seven saves in 54 s, each printing its path and position. Four positions differ from `docs/playtest.md` (table above). | — |
| 0.3 | n/a | met | `Plaza.cmd` is Windows-only. With the API and Vite running, the Main menu rendered 1.4 s after navigation, offering New game, Saves, Achievements (0 of 26), Glossary, Settings and Help. | `playtest-1-screenshots/0.3-main-menu.jpg` |
| 0.4 | n/a | met | Each row started from a fresh copy of its save. | — |

### Row 2: New game

| Step | Control | Check | What happened | Screenshot |
| --- | --- | --- | --- | --- |
| 2.1 | found | met | New game has Organisation name, Leader name, Leader age, Background (Smuggler, Producer, Enforcer, Accountant, Fixer), Difficulty (Lieutenant, Boss, Kingpin), Start, "Guide me through the first year" and Ironman. **The button is "Break away", not "Start".** "Start" is the label of the scenario picker, so the step's wording points at the wrong control. The Overview showed Jan 2006 and $100,000.00 dirty cash. | `playtest-1-screenshots/2.1-new-game-form.jpg`, `playtest-1-screenshots/2.1-overview-Smuggler.jpg` |
| 2.2 | found | met | Smuggler: 9 members, $100,000.00 dirty cash, 1 site (makeshift cannabis field), 1 open route of 9 (Highway 15 to Nogales). **Routes are not on Shipments**, which lists shipments only; they are in the Territory map's Routes panel. | `playtest-1-screenshots/2.2-people-Smuggler.jpg`, `playtest-1-screenshots/2.2-sites-Smuggler.jpg`, `playtest-1-screenshots/2.2-shipments-Smuggler.jpg` |
| 2.3 | found | partly | The four numbers are **the same for all five backgrounds**: 9 members with the same nine roles, $100,000.00 dirty cash, $3,760.00 payroll, 1 site, 1 plaza, 1 open route. The differences are a small-lab site for the Producer, a retail front for the Accountant, a lower seizure risk on Highway 15 for the Smuggler (8.0% against 11.0%), slightly different tolls, and the one-line "lean" under Background. Month one looks much the same whichever background you pick. | `playtest-1-screenshots/2.1-overview-*.jpg`, `playtest-1-screenshots/2.2-*-*.jpg` |

### Row 3: First year (`pt-start`)

| Step | Control | Check | What happened | Screenshot |
| --- | --- | --- | --- | --- |
| 3.1 | found | met | **Saves lists every practice save as "Practice / The Leader"**, so `pt-start` could be told apart only by "Turn 0, Jan 2006". Explain on dirty cash lists "Jan 2006, Starting stake, dirty, $100,000.00". | `playtest-1-screenshots/3.1a-saves.jpg`, `playtest-1-screenshots/3.1-explain-dirty-cash.jpg` |
| 3.2 | found elsewhere | met | **Open search stays disabled until a Sponsor ("Who vouches") is chosen**, and nothing says so. After one Continue a recruit appeared with attribute ranges and "Potential: limited to good". **Make offer is disabled until you press Meet**; a hint does say so. The script's "Offer a month" is the amount field "Offer a month ($)" beside the "Make offer" button. The offer was accepted the next month ("Cesar Aguilar joined as Producer"). He left in the autumn and was reported twice: "has walked away from the organisation" (October Inbox), then "has gone (deserted)" (November). | `playtest-1-screenshots/3.2a-recruitment.jpg` to `playtest-1-screenshots/3.2g-inbox-offer-answer.jpg` |
| 3.3 | found | met | The Person screen shows role, rank, pay, morale, loyalty and every attribute as a range, and no informant value. The header line repeats itself ("Cell leader · Cell leader · age 33") when role and rank share a name. | `playtest-1-screenshots/3.3-person.jpg` |
| 3.4 | found | partly | The Pay policy card (match, lag, lead), "Share of market (%)" and "Set policy" all work: the line changed to "Now: lag (85% of each member's market rate)". Payroll on Books in the following month was **not verified**. The Books screen shows income, equity and liabilities **as negative numbers** (for example "Sales (by market) −$6,991.92", "Leader's equity −$100,000.00"), which reads like losses. | `playtest-1-screenshots/3.4-pay-policy.jpg`, `playtest-1-screenshots/3.4c-books-payroll.jpg` |
| 3.5 | found | met | Continued April to December 2006. Six of nine Inboxes said "Nothing needs an answer this month". The events were "Catalina Vargas has been talking about leaving" (July and again November) and "A quiet month" (September). The recruitment search stays open and reports "N recruit(s) came forward" every month. Turns took 0.75 to 0.94 s. The first-year guide ("The first year, 0 of 12") on the Overview helps say what to do. | `playtest-1-screenshots/3.5-inbox-1.jpg` to `playtest-1-screenshots/3.5-inbox-9.jpg` |

### Row 4: Territory (`pt-start`, fresh)

| Step | Control | Check | What happened | Screenshot |
| --- | --- | --- | --- | --- |
| 4.1 | found | met | Selecting Sierra Madre (Sinaloa) showed holder "Yours", control "60 → 67", local loyalty 55, and Explain for heat, control and tax yield. Control Explain lists base, presence, upkeep, loyalty, pressure and heat. **The panel says "Tax a month $0.00" while Tax yield Explain says "Tax this month $3,000.00"** (turn 0). | `playtest-1-screenshots/4.1a-home-selected.jpg`, `playtest-1-screenshots/4.1-explain-control.jpg`, `playtest-1-screenshots/4.1-explain-tax-yield.jpg` |
| 4.2 | found elsewhere | partly | **`pt-start` has no crew or cell**: all nine members sit in no unit, so Culiacán showed no "Claim with a crew or cell" control and no reason why. After creating a crew on Organisation (New unit) and moving two members into it, the control appeared with a "Start claim" button. Culiacán turned "Your claim" (contested, control 15). **No months-to-held range was shown**, only "Not held at this target: more members or upkeep needed". On New unit, Kind defaults to Crew, and choosing Crew again *clears* it, which silently disables Create. | `playtest-1-screenshots/4.2a-culiacan-no-crew.jpg`, `playtest-1-screenshots/4.2b-crew-created.jpg`, `playtest-1-screenshots/4.2c-members-moved.jpg`, `playtest-1-screenshots/4.2e-claim-started.jpg` |
| 4.3 | found | partly | The Light / Standard / Heavy control works. Yield fell from the $3,000 standard figure to $1,840–$1,925 a month, but **loyalty did not visibly rise** (55.0, 55.0, 55.5, 54.3, 54.7, 54.5, 54.6 over six months). | `playtest-1-screenshots/4.3-tax-light.jpg` |
| 4.4 | found | not met | With a two-member crew and no upkeep, control went 15 → 13–14 and the target sat near 13, so the claim never moved. The panel's "more members or upkeep needed" was the only explanation. Plaza upkeep on Books stayed $0.00 because none was set. | `playtest-1-screenshots/4.4-after-six-months.jpg`, `playtest-1-screenshots/4.4b-books-upkeep.jpg` |

On the Territory route panel the "Set" buttons beside each product's "lots a month" field are clipped to "Se" or "Sel" at 1440 px (visible in 4.4). At 900 px tall, the bottom of the left navigation ("Main menu") is cut off.

### Row 5: Cocaine imports (`pt-import`, built at Aug 2007)

| Step | Control | Check | What happened | Screenshot |
| --- | --- | --- | --- | --- |
| 5.1 | found elsewhere | met | The Imports panel is **not on the Supply chain screen as it opens**. You must click the "Imports: Cocaine" node in the graph. Shipments has only an "Imports: Cocaine" results card, with no offers. The panel showed Andes Associates "Delivery in transit" (15 lots), Ribera Trading offering 27 lots and Ribera Brothers offering 35, with each producer's record (bought, delivered, lost, late months, owed). | `playtest-1-screenshots/5.1-supply-imports.jpg`, `playtest-1-screenshots/5.1b-shipments-imports.jpg` |
| 5.2 | found | met | Ribera Trading on "Pacific, maritime": landed cost = price $584.35 + toll $62.50 = $646.85 a lot, lane loss 0–20%, onward to Phoenix $51.00. **The "Delivered to" option says "toll 2.5%", but the Explain shows $62.50 a lot** (about 11% of the price). Maritime lanes deliver only to Mazatlán (rival-held). Buying needs a Confirm, then shows "Bought. The lots are on their way." | `playtest-1-screenshots/5.2-landed-cost.jpg`, `playtest-1-screenshots/5.2-bought.jpg` |
| 5.3 | found | partly | Inbox: "Import 133 from Andes Associates, Nogales crossing: 15 arrived, 0 lost." **Imports resolved shows the same lot as Outcome "delayed", with 15 of 15 arrived.** Import stock showed "No imported lots waiting". | `playtest-1-screenshots/5.3-inbox-arrival.jpg`, `playtest-1-screenshots/5.3-imports-resolved.jpg` |
| 5.4 | **not found** | n/a | There is no control to pay a producer, so no way to pay on time or late. Payment is automatic a month after arrival: Andes showed "Owed $6,714.60", then $0.00 the next month. The game's actions include no "pay producer". | `playtest-1-screenshots/5.4-producers-owed.jpg`, `playtest-1-screenshots/5.4b-producers-next-month.jpg` |
| 5.5 | **not found** | partly | There is no control to move a lot to market. The 15 lots **sold automatically** in their arrival month, Aug 2007, at $1,843.89 a lot, about four times the $451 Andes price. That sale is visible **only by selecting Cocaine on Markets** to see its twelve-month history. The table's main row shows the current month (0 sold, 0 in stock), so it looks as if the lot vanished. Methamphetamine, the home product, sold at about $860 a lot. | `playtest-1-screenshots/5.5-markets.jpg`, `playtest-1-screenshots/5.5-import-stock.jpg` |

### Row 6: Cut and quality (`pt-growth`, fresh)

| Step | Control | Check | What happened | Screenshot |
| --- | --- | --- | --- | --- |
| 6.1 | found | met | The biggest product is Methamphetamine: $40,497 last month, 49 lots at $826, quality Standard, reputation "fair (steady)". | `playtest-1-screenshots/6.1-markets.jpg`, `playtest-1-screenshots/6.1b-meth-selected.jpg` |
| 6.2 | found | not met | "Cut level for Methamphetamine" offers None, Light, Standard and Heavy. Right after choosing Heavy, the table's Cut column still read "None"; it updated later. **Revenue fell at once instead of rising**: $40,497 → $20,059 in February 2009, averaging about $17,000 a month over the year. Quality went from 47.7% to about 23%. Reputation "fair (falling)", then **weak** from April 2010, 15 months in. | `playtest-1-screenshots/6.2-cut-heavy.jpg`, `playtest-1-screenshots/6.3a-after-24-months-heavy.jpg` |
| 6.3 | found | n/a | Methamphetamine sales went to 0 from October 2010 to the end. The organisation lost its meth site during the Río Claro wars (Sierra Madre (Durango) taken July 2009, home attacked January 2010), so recovery after removing the cut could not be seen. Reputation was still "weak (falling)" in January 2012. | `playtest-1-screenshots/6.3b-after-12-months-none.jpg` |

### Row 7: Organisation (`pt-growth`, fresh)

| Step | Control | Check | What happened | Screenshot |
| --- | --- | --- | --- | --- |
| 7.1 | found | met | The cell diagram shows each unit with its kind, leader and member count, and the leader box reads "span 25 of 8 · stretched". Every unit shows "no leader". Summary: "26 members · 5 units · coordination 70%". | `playtest-1-screenshots/7.1-organisation.jpg` |
| 7.2 | found | partly | "Compartment level" (Open, Standard, Tight) has a one-line summary ("Members know the leaders of the cells beside theirs.") but **no Explain**. Changing Cell 1 from Standard to Open left the organisation's coordination at 70% before, after and a month later, so the trade-off was not visible on this screen. | `playtest-1-screenshots/7.2-compartment-changed.jpg` |

### Row 8: Supply and sites (`pt-growth`, fresh)

| Step | Control | Check | What happened | Screenshot |
| --- | --- | --- | --- | --- |
| 8.1 | found | met | The graph reads as inputs → process families → products, with "requires" as solid lines. Methamphetamine lists three reagent categories under "Requires", with no method detail. | `playtest-1-screenshots/8.1-supply-graph.jpg`, `playtest-1-screenshots/8.1b-supply-meth.jpg` |
| 8.2 | found | met | The "Open a site" form has Plaza (held plazas only), Kind, Product, Equipment tier (Makeshift $5,000, Small lab $25,000, Industrial $120,000) and Process family. Kinds show as raw keys in lower case ("field", "small lab", "industrial lab"). Opening a makeshift field cost exactly $5,000 dirty cash, and sites went from 3 to 4. Site heat was not followed. | `playtest-1-screenshots/8.2a-sites.jpg`, `playtest-1-screenshots/8.2b-site-opened.jpg` |
| 8.3 | **broken** | met | A tier can only go up ("Upgrade ($20,000.00)"); there is no other tier control. Explain output and Explain quality are thorough. **After Upgrade the panel still said MAKESHIFT until the page was reloaded** (re-checked: after reload it read SMALL LAB). Two months later output was 26 → 58 lots and quality 45% → 49%. | `playtest-1-screenshots/8.3-explain-output.jpg`, `playtest-1-screenshots/8.3-explain-quality.jpg`, `playtest-1-screenshots/8.3-upgraded.jpg`, `playtest-1-screenshots/8.3b-after-two-months.jpg` |

### Row 9: Shipments (`pt-growth`, fresh)

| Step | Control | Check | What happened | Screenshot |
| --- | --- | --- | --- | --- |
| 9.1 | found | met | "Fixtures: named shipments in transit" and "Results" read like match results ("ARRIVED", "ARRIVED LATE", lots lost). The header shows a figure labelled **"Flat seizure rate (placeholder) 5.0%"**, a development label visible to the player (`frontend/src/screens/ShipmentsScreen.tsx:202`). | `playtest-1-screenshots/9.1-shipments.jpg` |
| 9.2 | **not found** | n/a | There is no control to plan a named shipment by cargo, route and crew, on Shipments or anywhere else, and no such action in the API. Shipments are generated each month from each route's loads. Territory's route panel sets loads per product and the route's crew. | `playtest-1-screenshots/9.1-shipments.jpg` |

### Row 10: Books and laundering (`pt-growth`, fresh)

| Step | Control | Check | What happened | Screenshot |
| --- | --- | --- | --- | --- |
| 10.1 | found | met | The dirty and clean books sit side by side, with 46 "?" Explain buttons (one per line). "Laundered $0.00 of $11,700.00 capacity". The negative-sign display from 3.4 applies here too. | `playtest-1-screenshots/10.1-books.jpg` |
| 10.2 | found | partly | The front panel has "Dirty cash a month ($)" and Set. At the plausible amount ($5,850): capacity used 48%, exposure 0%. At three times that: exposure 50% → 91% → 100% over three months, with no audit. Exposure rises **on the Books front panel**; the **Heat screen does not list fronts** (people, sites, routes and plazas only). | `playtest-1-screenshots/10.2-books-over-capacity.jpg`, `playtest-1-screenshots/10.2b-heat-after-laundering.jpg` |
| 10.3 | found | met | Borrow from El Prestamista Finance, $50,000: the loan appears with 4.7% a month over 15 months, and the liability line shows "−$50,000.00". The next month it read "$46,666.66; Next: $3,333.34 + $2,211.99 interest; 14 months left", with a "Repay ($)" field and Repay button. Paying late was not tried. | `playtest-1-screenshots/10.3-loan.jpg`, `playtest-1-screenshots/10.3b-repaid.jpg` |

### Row 11: Heat (`pt-heat`, built at Aug 2011)

| Step | Control | Check | What happened | Screenshot |
| --- | --- | --- | --- | --- |
| 11.1 | found | met | Organisation RAISED ("This month: steady; Over the year: rising"). Explain gives each source's share in 5% steps (hottest members 70%, leader 10%, routes 10%, press 5%, other 5%), with bands only. | `playtest-1-screenshots/11.1-heat.jpg`, `playtest-1-screenshots/11.1b-heat-explain.jpg` |
| 11.2 | found | partly | Explain works per person, site and route. **Every hot member's heat reads "Heavy tax 100%"**, couriers included (the leader's is 95%). That does not say why a courier carries tax heat. Both sites and every route were LOW. | `playtest-1-screenshots/11.2-people.jpg`, `playtest-1-screenshots/11.2-sites.jpg`, `playtest-1-screenshots/11.2-routes.jpg` |
| 11.3 | found | not met | Cut the cannabis site's plan to 25% (all sites were already LOW). The organisation stayed RAISED for six months and turned "rising" in February 2012. Here the heat came from heavy tax on members, so the step's lever does not apply to this save. | `playtest-1-screenshots/11.3-site-plan-25.jpg`, `playtest-1-screenshots/11.3b-heat-after-six-months.jpg` |

### Row 12: Informant (`pt-heat`, fresh)

| Step | Control | Check | What happened | Screenshot |
| --- | --- | --- | --- | --- |
| 12.1 | found elsewhere | met | **The Agency screen has no suspicion readings** (it shows the agency's warnings and policy shocks). Readings are only in each member's Person screen, under "Suspicion", and there is no list of them. Opening all 36 members one by one gave 18 "none to some", 14 "slight to strong", 2 "some to grave" and 2 with no reading, all dated June 2011 (two months old). All are ranges. | `playtest-1-screenshots/12.1-agency.jpg`, `playtest-1-screenshots/12.3a-suspect-person.jpg` |
| 12.2 | n/a | n/a | The tester's guess was the first "some to grave" member. | — |
| 12.3 | **broken** | met | Reassign to, Cut out and Expel are there, each with a Confirm ("Cut Mateo Carvalho out of the loop?"). **After Confirm the card did not change until the page was reloaded**; it then showed "CUT OUT OF THE LOOP". The next month's Inbox reported "Mateo Carvalho was cut out of the loop." Nothing was shown as a scene. | `playtest-1-screenshots/12.3-cut-out.jpg` |
| 12.4 | found | partly | Checked read-only in the save: **the member who turned had a middle reading ("slight to strong", shared by 14 members), and both "some to grave" members were innocent.** In this save the readings point at the wrong people. The open case on another member rose from 23–44% to 59–80% and ended in an arrest; a new case opened at surveillance. Odds did not ease, as expected with the wrong suspect. The game never named the informant. | `playtest-1-screenshots/12.4-investigations-after-six.jpg` |

### Row 13: Investigation (`pt-heat`, fresh)

| Step | Control | Check | What happened | Screenshot |
| --- | --- | --- | --- | --- |
| 13.1 | found | partly | Each open case shows subject, kind, stage, odds as a range, and a "STAGE ENDS SOON" badge. Case Explain lists the factors by band. The one response button, "Retain counsel", **does not say what it costs**. Cases at investigation or action stage offer no response. | `playtest-1-screenshots/13.1-investigations.jpg`, `playtest-1-screenshots/13.1b-case-explain.jpg` |
| 13.2 | found | partly | Retained counsel on the indictment case (odds 0–6%); it was dropped the next month. The other case was flagged "stage ends soon" in December 2011, moved to action in January and to indictment, with the member arrested, in February. That is **about one month of warning**, and no response was available before the arrest. | `playtest-1-screenshots/13.2-response-taken.jpg`, `playtest-1-screenshots/13.2b-investigations-later.jpg` |

### Row 14: Council (`pt-council`, Dec 2012)

| Step | Control | Check | What happened | Screenshot |
| --- | --- | --- | --- | --- |
| 14.1 | found | met | Two holders: Daniela Santos (35) and Renata Campos (32); mean confidence 34. Confidence Explain is detailed: earnings −8.1, losses −14.0, appointment +2.5, heat −2.0, target 29.0. | `playtest-1-screenshots/14.1-council.jpg`, `playtest-1-screenshots/14.1b-confidence-explain.jpg` |
| 14.2 | found | partly | Each holder has "Sit down" (lobby) and "Pay $5,000.00" on each motion, and "Propose a tribute rule" offers 5% to 50%. Sitting down with Renata changed nothing visible. Proposing 10% moved "Predicted yes" to 56.3–100% with a pass chance of 91.7%. **The motion then failed in December, 7 for and 9 against**: Daniela, shown at 91.7%, voted No. The default agenda item reads "Proposed: 20.0% tribute; if it fails: 20.0% tribute", the status quo against itself, and was rejected 0 to 16. | `playtest-1-screenshots/14.2-lobby-propose.jpg`, `playtest-1-screenshots/14.2b-minutes-after-proposal.jpg` |
| 14.3 | found | n/a | "Appoint a plaza holder" is there, but its Plaza and Member lists were empty because every held plaza had a holder. | `playtest-1-screenshots/14.1-council.jpg` |
| 14.4 | found | n/a | The minutes are on the Council screen ("Minutes", with each holder's vote), **not in the Inbox**. Mean confidence went 32 (January), 31, 29 (one month under), 30. **From May 2013 both holders were gone** ("Seats 0 of 9", mean "—"), so the six-months-under-30 challenger test could not run. "0 of 6 months under 30" kept showing with no holders. The January Inbox had warned "the agency's attention is on Daniela Santos" and on Renata Campos. | `playtest-1-screenshots/14.4-council-january.jpg`, `playtest-1-screenshots/14.4b-inbox-minutes.jpg`, `playtest-1-screenshots/14.4c-council-july.jpg` |

### Row 15: Capture and succession (`pt-captured`, built at Jul 2010)

| Step | Control | Check | What happened | Screenshot |
| --- | --- | --- | --- | --- |
| 15.1 | found | met | "THE LEADER IS IN CUSTODY"; the case on the organisation is at Trial, 21–42%, marked "HOLDS THE LEADER", with a "Plead" response. A critical event blocks Continue on load. | `playtest-1-screenshots/15.1-investigations.jpg` |
| 15.2 | found | met | Continued August to December 2010. October brought "The council weighs a successor". In December the case ended "acquitted" and the event "The Leader is back" followed. This was the acquittal path, so succession was not seen. | `playtest-1-screenshots/15.2-inbox-verdict.jpg` |
| 15.3 | found | met | Council, People and the Overview all name "The Leader", with no stale references. The council has no holders (0 of 9 seats). **25 of 29 members show Strain "100 (burnt out)"** on People. | `playtest-1-screenshots/15.3-council-after-verdict.jpg`, `playtest-1-screenshots/15.3b-people-after-verdict.jpg`, `playtest-1-screenshots/15.3c-overview-after-verdict.jpg` |

### Row 16: Rivals (`pt-growth`, fresh)

| Step | Control | Check | What happened | Screenshot |
| --- | --- | --- | --- | --- |
| 16.1 | found | met | The Rivals table shows leader, personality, size, strength as a band range ("Fair to dominant"), plazas, products and last move. A rival's page shows council, territory, products, routes through our plazas, last moves, yearly history and "Propose an alliance". | `playtest-1-screenshots/16.1-rivals.jpg`, `playtest-1-screenshots/16.1b-rival-page.jpg` |
| 16.2 | found | partly | Over twelve months World news changed only in July 2009 ("The Río Claro organisation took Sierra Madre (Durango) from Practice") and December 2009. The December moves are few and repetitive: two "approached the organisation's members; none left", one "declined to contest", one war. The screen does say "Rivals decide in December". | `playtest-1-screenshots/16.2-world-news-dec.jpg`, `playtest-1-screenshots/16.2b-rivals-after-year.jpg` |

### Row 17: Wars (`pt-war`, Feb 2010)

| Step | Control | Check | What happened | Screenshot |
| --- | --- | --- | --- | --- |
| 17.1 | found | met | The war report (Rivals / War) for Los Robles against Practice: active, Practice defending at open conflict, Sierra Madre (Chihuahua) at control 24 "(slipping)", last month +7.5. "Our strength" lists each member's weight × security × morale (1.24). "Theirs" gives a range (strength between 2.70 and 16.80). "Shift" shows k × intensity × share (+7.5, capped at 25 a month). | `playtest-1-screenshots/17.1-war-report.jpg`, `playtest-1-screenshots/17.1-explain-our-strength.jpg`, `playtest-1-screenshots/17.1-explain-their-strength.jpg`, `playtest-1-screenshots/17.1-explain-shift.jpg` |
| 17.2 | found | partly | Intensity offers Pressure, Open conflict and All-out. All-out showed "Cost a month: $60,000.00; months of cash at this cost: 7". **At the first Continue both wars ended "THE AGENCY'S PRESSURE"**, labelled "ended Feb 2010" while the game had reached March. Heat went from raised to high, and Books' Conflict costs reached $173,000. Dirty cash rose over the two months regardless. A second month of fighting could not be played. | `playtest-1-screenshots/17.2-war-all-out-two-months.jpg` |
| 17.3 | found | partly | "Propose a truce" works **only before the first Continue**: "the Los Robles organisation refused a truce." The freeze and the one-year bar could not be seen because the agency ended the war the next month. The Inbox lists "The war is now fought at open conflict." twice, then "at pressure", without naming which war. | `playtest-1-screenshots/17.3-truce-proposed.jpg`, `playtest-1-screenshots/17.3b-inbox-after-truce.jpg` |

### Row 18: Events and inbox (`pt-growth`, fresh)

| Step | Control | Check | What happened | Screenshot |
| --- | --- | --- | --- | --- |
| 18.1 | found | met | Twelve events in about ten months: 1 critical, 5 major, 6 minor (supplier short deliveries, case updates, shipment trouble, a member making a name, a member talking about leaving, a quiet month). Five were answered with B. The rest resolved at Continue with the first choice, as each card says ("Unanswered at Continue, the first response is taken."). The critical war event blocks Continue with a banner and the tooltip "Answer the critical event first". Repeats show across saves ("… has been talking about leaving", "A quiet month"). | `playtest-1-screenshots/18.1-inbox-first.jpg`, `playtest-1-screenshots/18.1-event-answered.jpg`, `playtest-1-screenshots/18.1b-history-events.jpg` |

### Row 19: Year-end report (`pt-start`, fresh)

| Step | Control | Check | What happened | Screenshot |
| --- | --- | --- | --- | --- |
| 19.1 | found elsewhere | partly | **The January 2007 Inbox does not contain the year-end report** (only a policy line and two war lines). The report is under History → Reports: one paragraph covering revenue $77,409, plaza tax $37,256, plazas held, both cashes, members (9 joined, 0 lost), heat, council, critical events and rivals' strength. It is useful, but a dense single block. | `playtest-1-screenshots/19.1-inbox-january-2007.jpg`, `playtest-1-screenshots/19.1b-history-year-end-report.jpg` |

### Row 20: Long run (new game, Boss)

| Step | Control | Check | What happened | Screenshot |
| --- | --- | --- | --- | --- |
| 20.1 | not found (multi-month) | partly | **There is no "Continue several months" control**; each press plays one month. 120 Continues (February 2006 to January 2016), with no decisions made, averaged **0.78 s a turn** end to end in the browser (maximum 3.9 s, in January 2009 when a war opened). Left alone, the organisation shrank from 9 members to 2 and lost its home plaza to Casa Vargas in December 2012. **It then sat with 0 plazas, 0 sites and $689,000 for three years, with no game-over and no warning.** Rivals kept fighting and poaching. | `playtest-1-screenshots/20.2d-overview-end.jpg` |
| 20.2 | found | met | Statistics has Organisation, Money, Revenue, Heat, Rivals and Comparison tabs, each chart with a Chart/Table toggle. The Plazas chart's axis shows fractional ticks (0, 0.25, 0.5 …) for a count. History → Chronicle lists the turning points (first sale, wars, the loss of the home plaza). | `playtest-1-screenshots/20.2-statistics.jpg`, `playtest-1-screenshots/20.2b-history-chronicle.jpg`, `playtest-1-screenshots/20.2c-world-news.jpg` |

### Row 21: Overall

| Step | Control | Check | What happened | Screenshot |
| --- | --- | --- | --- | --- |
| 21.1 | n/a | n/a | The overall feel is yours to score. Tester's notes: the screens are dense, consistent and fast, and almost every number has an Explain. The weak spots are in what happens between screens: scenarios that collapse within a month, actions whose effect is invisible until a reload or a Continue, and script steps that assume controls the game automates. | — |

## Fixes

Ordered by how much they would get in the way of your playtest. "Docs" fixes are in `docs/playtest.md` or the Sheet's Script; the rest are game changes for a follow-up brief.

**Before you play (docs and Script)**

1. **Update `docs/playtest.md`'s table and "What to try"** for the PL-M10 re-pins: `pt-heat` (seed 2, Aug 2011), `pt-captured` (seed 1, Jul 2010), `pt-import` (Aug 2007, two other offers), `pt-war` (the organisation **defends** in two wars). Make the same edits to Script rows 5.1, 15.1 and 17.1. A test could compare the table with `backend/tests/practice.py` and each scenario's built date.
2. **Script 5.4 and 5.5:** producers are paid automatically a month after arrival, and imported lots move and sell on their own. Change these steps to "watch Owed go to $0 the next month" and "select Cocaine on Markets to see the sale".
3. **Script 9.2:** there is no shipment planner. Change it to "set a route's loads and crew on Territory, then watch Shipments".
4. **Script 12.1:** the readings are on each Person screen, not Agency. The same goes for `docs/playtest.md`'s pt-heat line.
5. **Script 2.1:** the button is "Break away". **Script 4.2:** create a crew on Organisation first; `pt-start` has none. **Script 14.4 and 19.1:** the minutes and the year-end report are on Council and History → Reports, not in the Inbox. **Script 20.1:** Continue plays one month a press.

**Game: makes play confusing or misleading**

6. **Saves screen: show the save's name** (slug). All seven practice saves read "Practice / The Leader". Alternatively, give each practice save its own organisation name.
7. **Stale screens after an action:** refresh the site panel after Upgrade (8.3) and the Person screen's Suspicion card after Cut out, Reassign or Expel (12.3). Both show the old state until the page is reloaded; the action's mutation probably does not invalidate that query.
8. **A game with no plazas, no sites and two members runs on forever** (20.1). Consider a game-over or at least a warning when the organisation has no territory and no production.
9. **`pt-war` and `pt-council` do not hold their position:** both wars end by agency pressure at the first Continue, and both holders are gone by May 2013. Pin seeds where the war survives two or three months and the holders survive six, or add those checks to `tests/integration/test_practice_saves.py`.
10. **Informant readings in `pt-heat`:** both top readings were innocent, while the informant shared a middle band with 13 others. If 12.4 is meant to be a fair deduction, the head of security's readings, or the scenario's seed, need a look.
11. **Council vote against its prediction:** a motion shown at "chance it passes 91.7%" failed 7 to 9, and the holder shown at 91.7% voted No. That can be luck, but check that the vote draws on the same chance the screen shows. Also, the default "20% tribute; if it fails: 20%" agenda item is meaningless.
12. **Heavy cut lowers revenue at once** (6.2: $40k → $20k in the first month). The spec and the step expect a short-term gain. Either the balance or the step is wrong.
13. **Heat source "Heavy tax 100%" on couriers** (11.2) does not explain itself. Name the plaza or the reason.

**Game: smaller issues**

14. The landed-cost Explain asks the server again after the offer is bought and gets HTTP 400 twice (console errors). It is harmless, but should not be requested once the offer is gone.
15. Imports resolved says "delayed" for a lot that arrived in full and that the Inbox calls arrived (5.3).
16. The toll is shown as "2.5%" in the Delivered-to list but as $62.50 a lot in the Explain (5.2). Show one basis.
17. The Imports panel is reachable only through the Supply chain graph's "Imports: Cocaine" node (5.1). Add a tab or button.
18. Open search stays disabled with no hint until a Sponsor is chosen (3.2).
19. New unit's Kind select clears when you pick the option already chosen, which disables Create silently (4.2). `allowDeselect={false}` would match the other selects.
20. The Territory panel shows "Tax a month $0.00" at turn 0 while its Explain says $3,000.00 this month (4.1).
21. Claims show no months-to-held range when the target is below the threshold (4.2); a "never at this target" note would read better.
22. Light tax showed no visible loyalty gain in six months (4.3). It is worth a balance look.
23. Compartment level has no Explain, and changing it does not move the coordination figure (7.2).
24. Retain counsel and the other responses do not show their cost (13.1).
25. The Books screen shows income, equity and liabilities as negatives (3.4, 10.1). Show them unsigned, or with the usual debit and credit headings.
26. "Flat seizure rate (placeholder)" is visible on Shipments (9.1).
27. A departure is reported twice in successive months, "walked away" then "has gone (deserted)" (3.2).
28. The Person header repeats role and rank when they match ("Cell leader · Cell leader") (3.3).
29. Site kinds show raw keys ("small lab") (8.2); the Heat screen lists two identical "Cannabis site in Sierra Madre (Sinaloa)" rows in `pt-growth`.
30. The war Inbox lines "The war is now fought at open conflict." do not name the war (17.3). A war ended by the agency shows "ended Feb 2010" a month after the fact (17.2).
31. Territory's route "Set" buttons are clipped ("Se", "Sel") at 1440 px, and the bottom of the left navigation is cut off at 900 px tall (4.4).
32. The Statistics Plazas chart shows fractional ticks (20.2).
33. The year-end report is one dense paragraph; a short table or bullets would read better (19.1).
34. `pt-captured`: 25 of 29 members at strain 100 ("burnt out") in 2010 (15.3). It is worth a balance look.

## Files

- This report: `docs/reports/playtest-1-automated.md`.
- Screenshots: `docs/reports/playtest-1-screenshots/` (138 JPEGs, about 7 MB), named by script step.
- No game code, data, tests or other docs were changed.

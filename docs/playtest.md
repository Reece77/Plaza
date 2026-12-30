# Playtesting Plaza: practice saves

PL-M5c, with two more from PL-M9a, one from PL-M17, one from PL-M18, one from PL-M11, one from PL-M12, two from PL-M14, two from PL-M19 and one from PL-M15. Sixteen prepared positions, each an ordinary save reached by play: a reference player makes its moves through the same save path the game uses (every action, then Continue), and stops at the scenario's position. Nothing is edited by hand. Playing a practice save changes it; rebuild it to start again.

| Save | Position | Seed | Reached |
| --- | --- | --- | --- |
| `pt-start` | A new game, accountant background: one site, one route, a retail front, nine members. | 1 | January 2006 |
| `pt-growth` | Stage 2 (26 members), a cell, three sites, four routes, the retail front and named shipments on the road. An investigation is already open on a route. | 1 | January 2009 |
| `pt-heat` | An aggressive organisation at **raised** heat, an investigation open, and **exactly one member who has turned**. The head of security reads every member, so the Agency screen shows many readings: finding the informant is the exercise. | 2 | August 2011 |
| `pt-council` | December 2012: two seated holders whose confidence averages about 34, in the band 30-40 just above the deposition line of 30, with November's agenda open. | 21 | December 2012 |
| `pt-captured` | The leader in custody before conviction (a case on the leader at trial), with a lieutenant who could succeed. | 1 | July 2010 |
| `pt-war` | An **open war**: the organisation sent its war crew into a rival's plaza next to its own in January 2010 and fights at **open conflict**. A month has been fought, so the war report shows a front. A truce sit-down may be proposed. | 2 | February 2010 |
| `pt-import` | A **cocaine lot bought** from an off-map producer and **in transit** to a crossing plaza (Nogales), due this month, with a **second producer's offer** open beside it. | 1 | October 2007 |
| `pt-auto` | Stage 2 (21 members), three sites, four routes and a retail front; **every seat filled** and someone who may own each area, but **nothing automated** yet. | 1 | August 2007 |
| `pt-family` | A leader with **a partner and children** (accountant background), played until the **first adult heir has just come of age** and has not yet been brought in. | 15 | July 2010 |
| `pt-research` | Stage 2 (27 members), three sites, four routes and a retail front, with **two research projects running** (Yield I in production, Routing I in logistics, each well past half done with a researcher), low heat, no war and no open case. | 2 | January 2009 |
| `pt-substitution` | Mid-2017, with **a fentanyl lab running** and the **first substitution race open** since March: its research can start, its whole cost is in cash, and NPP and 4-ANPP are controlled from October. No war. | 3 | June 2017 |
| `pt-coast` | **Mazatlán held** by the organisation's Coast crew, next to **Manzanillo** and the Pacific corridor, which is still an estimate: no one has entered it. | 28 | December 2008 |
| `exit-ready` | A **lawful group** with every exit condition met and nothing declared. Declared at once and played on with Continue alone, the review ends in a **lawful exit**. | 28 | October 2022 |
| `exit-fails` | The same position on another seed. Declared at once and played on, the review **fails**. | 10 | February 2021 |
| `pt-europe` | **Cocaine selling in Europe**: bought from an Andean producer, landed at Colón and shipped to **Antwerp**, with its cash waiting there and a cash run open to bring it home. Four products still sell in the US Southwest. | 1 | December 2007 |
| `pt-sitdown` | **Three people to sit down with**: a rival in an open war, a council member before the December vote, and the suppliers. No one has been sat down with. | 3 | December 2010 |

## Building the saves

From the repository's root folder:

```bash
make practice-saves                                                   # all sixteen, replacing older copies
uv run --project backend python tools/practice_save.py --all --replace            # the same, without make
uv run --project backend python tools/practice_save.py pt-heat pt-heat --replace   # one
uv run --project backend python tools/practice_save.py pt-council my-council       # under another name
uv run --project backend python tools/practice_save.py --list                      # the scenarios
```

Each build takes a few seconds (under ten on a laptop; the two exit saves play fifteen to seventeen years and take a minute or two; the nightly test fails if any takes three minutes). It prints the save's path and its position, using only what the screens show. `--all` builds every scenario under its own name and stops at the first one that fails.

**On Windows**, `make practice-saves` works in PowerShell and in cmd (PL-M9a: the Makefile's recipes avoid shell-only syntax, and the `windows` CI job runs them through cmd.exe). Without make, run the `--all` line above from the repository's folder. The saves go to the game's save folder (`saves/`, or `PLAZA_SAVE_DIR`); `--save-dir` writes elsewhere. A name already in use is refused unless you pass `--replace`, so a game in progress is never overwritten by accident.

## Loading one

With the launcher (Windows):

1. Build the saves (above). The launcher does not build them.
2. Double-click `Plaza.cmd` (or the "Plaza" desktop shortcut). It installs what it needs, starts the game and opens the browser at the Main menu.
3. Main menu → **Saves** → choose the save by name.
4. If the launcher was already running, the Saves screen lists new saves when you open it again.

From a terminal instead: `make dev`, then open http://localhost:5173 and go to **Saves**.

## What to try in v2

Three things only a long game shows, each from a new game with the start "January 2006" (or a scenario start, to save the first years):

- **Reach December 2035.** Name a successor early and keep another member of holder rank: over thirty years most first leaders are convicted, step down or are removed, and the organisation plays on. A careful organisation is still active at the end in about four games of five, a bold one in about half.
- **Leave lawfully.** The exit asks for $3 million in businesses that have run clean for seven years, low heat and no open case, then a year's review. Start buying businesses about ten years before you mean to leave.
- **Hand areas over.** One owner runs two areas well and more of them less well; site upgrades are proposed only if you turn them on in the production area's settings.

## What to try


- **`pt-start`**: the first year. Recruit, set pay, open a crew, read the Overview's Explain.
- **`pt-growth`**: Organisation (the cell, seats), Shipments (named results), Supply chain, Books (the front, laundering), and Investigations for the open case.
- **`pt-heat`**: the Heat screen and its Explain; Investigations (stage, odds as ranges, responses); the Agency screen's suspicion readings. Reassign, cut out or expel a suspect and watch what is reported. The tool knows who turned but never says.
- **`pt-council`**: the Council screen before December's meeting: lobby, propose a tribute rate, then Continue and read the minutes. Watch the months below 30 afterwards; six in a row raise a challenger.
- **`pt-captured`**: Continue until the trial ends. On conviction the council chooses the successor, you play on as them, and the Council screen names them as leader. On an acquittal the leader is released.
- **`pt-war`**: the war report and its Explain (strength and the month's shift; the rival's side as ranges), the cost against your months of cash, and the Territory and Shipments screens under war. Raise spending, or go all-out and watch the cost and heat; or call a truce sit-down (propose a truce) and read the answer. The rival decides once, at once; a truce freezes the holdings and bars a new war between the two for a year.
- **`pt-import`**: the Imports panel: the producers' records, the lot on its way (due this month) and the offers open. Buy the second producer's offer or let it lapse, then Continue and read the arrival; pay what is owed on time, or late and watch that producer's price rise.
- **`pt-research`**: the Research screen. Read each branch's nodes, what they need and what they cost; open a node's Explain (a concealment node's shows the agency level it is rated against). Start a project in another branch with a researcher, stop one and start it again (progress is kept), Continue and watch the instalments in Books and the progress in tenths. The Rival screen shows how much each rival has researched, as a band.
- **`pt-substitution`**: the Supply chain screen. Select NPP and read its era: the control lands in October. In the Substitution race panel, follow Research to the second precursor era and start it, then Continue. In October read NPP's Explain (cost, scheduling risk, tracking), and the Inbox for suppliers that stopped. World news names whoever is first through. When your research completes, change the lab's family on the Sites screen and compare its output Explain. Or research nothing: the family opens to everyone in October 2019.
- **`exit-ready`**: the Legitimacy screen. Read each condition's Explain, then Scrutiny's and Asset tracing's; declare the exit, Continue for twelve months and read the result and the score.
- **`exit-fails`**: declare, Continue until the review ends, and read under Past attempts which condition broke. Then see from when the exit can be declared again.
- **`pt-auto`**: the Automation screen. Give each area an owner (or press Automate everything), set a limit, Continue and read the digest at the top of the Inbox; answer a proposal; take an area back from its screen's header. Press H for Holiday and read the summary when it stops.
- **`pt-family`**: the Family screen: the partner, the relationship and family time, and the heir just come of age with their readiness band. Bring the heir in (it costs the leader's energy), then read the Leader screen (stress and its causes, energy, the persona, lifestyle and protection) and the council's succession panel under the Council screen's seats. Minors never appear: the younger children show only when they come of age.
- **`pt-coast`**: the Territory screen. Choose **World** in the region selector and read the Pacific corridor: its shares are ranges and its traffic a word. Open its map, choose Manzanillo and send the Coast crew there: this enters the region for good, and its plazas and organisations appear. A rival that holds the port means a war. Return to the world view: the Pacific corridor now reads as present, with exact shares.
- **`pt-europe`**: the Markets screen. Choose **Europe** in the market selector and compare its cocaine price, demand and preference with the US Southwest's; set a sales cap there. On Shipments, read the cash waiting in each market and the cash run from Antwerp. On the Agency screen, read the **Continental Narcotics Office** beside the FND. To open the route yourself, close Gulf to Antwerp on the Territory screen and open it again.
- **`pt-sitdown`**: the Sit-downs screen. Sit down with the rival, ask for 12 months, then push for 18 and read the answer: does a refusal tell you enough to go on? Sit down with a supplier, close on a cut, and find it in the site's inputs on the Sites screen. Sit down with a council member and watch the motion's predicted range move on the Council screen. Push one of them until they leave, and next month read the report in History.

## When a build fails

A scenario plays its pinned seed and, if that misses the position, three fallback seeds. `pt-war` and `pt-import` follow the same rule. Their players never propose a truce or take the second offer: those choices are left to you. If all miss, it exits naming the position it could not reach. Balance work (PL-M10, PL-M20) can move a seed; the nightly test `tests/integration/test_practice_saves.py` then fails and the seed is re-pinned in `backend/tests/practice.py`.

## Scenario starts and a game-over save (PL-M9d)

The two scenario starts, **A network, January 2010** and **An organisation, January 2013**, are in New game's start picker. They are not practice saves: each is a new game of your own (your names, background and difficulty), built through the real save path from January 2006 to its handover month while New game shows the progress (about half a minute for 2010, and a minute or more for 2013). It earns achievements from the handover on. The Chronicle and Statistics show the earlier months as "before you took charge". From a terminal: `uv run plaza new-game --name net --start network_2010` (or `organisation_2013`).

For "what brought us down", build the game-over save: `cd backend && uv run python -m tests.presentation_fixture <save dir> ended` (seed 9, about a minute and a half; the game ends in October 2013 when no successor can be found). Then load `ended` from Saves and follow the game-over banner's link.

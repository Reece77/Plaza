# PL-M2: Cells and structure (brief)

Dec 1, 2026 · drafted by the PL-M2 session; **approved by Reece: all defaults accepted (2026-12-01)**; all sub-tasks built, sub-task 9 after PL-M1b merged

**Goal:** the organisation has a shape. The player groups members into crews, cells and regions under leaders; each leader has a span of control and a manager quality that move their people's growth; four seats (second-in-command, chief accountant, head of security, head of logistics) are filled from the members, scored, and given authority within guardrails. Each cell is set somewhere between compartmentalised and open: a tighter cell knows less of the organisation, which bounds what an informant can expose from PL-M5, but costs more to coordinate. A cell or crew leader can be given a recruitment plan to work on the organisation's behalf. The Organisation screen draws the structure as a cell diagram.

**ADRs:** PL-0001 (decision 1: an upgrade is its own sub-task), PL-0007 (seats beside the council), PL-0009 (stream table), PL-0011; `sim-core` SC-0002, SC-0003, SC-0008, SC-0015, SC-0017 · **Spec:** §3 (stages), §5.2 (roles and ranks), §11.2 (seats), §13.4 (informants: what PL-M5 will read), §17 (Organisation screen) · **Reuse map:** §1.2 (`org/` row: "units become cells and crews; span of control and manager quality port; compartmentalisation against coordination is new"), §4 (Organisation) · **Roadmap:** PL-M2, lane B · **Core:** `sim-core` v0.4.0 (`b87f230`, `simcore.org`) · **Depends on:** PL-M1a (merged); PL-M1b for sub-task 9 only · **Lane:** B

## Out of scope

Recruitment pools, sponsors, searches, offers, pay, promotion, morale, desertion and members lost (PL-M1b; this lane does not edit hiring code). The council and its seats, confidence and tribute (PL-M6). Territory holdings, plaza assignment of lieutenants and cells (PL-M3a). Seat effects on systems that do not exist yet: the chief accountant's books (PL-M4), the head of logistics' routes (PL-M3c), the head of security's informant suspicions (PL-M5). Pitches (TST 27; no pitch kinds until those systems exist). Automation areas and the monthly digest (PL-M17). The second-in-command's briefing (`coo.py`, later). No stubs for any of these.

## Sub-tasks (commit after each)

1. **Upgrade sim-core v0.3.0 to v0.4.0.** Pin `v0.4.0` and lock it; apply 0.4's Plaza adoption notes that change no result (`Book("clean", "C")` with `default_book`, `CashKpis` as a `LedgerKpiProvider`, ruff's `extend-immutable-calls`); re-copy `ui/` into `frontend/src/core/` and pin its manifest. Golden snapshots and the state cache must be unchanged and are not re-recorded. *PL-M1b's session is making the same upgrade as its sub-task 1: if its upgrade reaches `main` first, this sub-task is replaced by a rebase onto it.*
2. **Org data.** Add `backend/plaza/data/org.yaml` (unit kinds) and `seats.yaml` (sim-core `SeatsSchema`, subclassed to narrow `who` and `slots` to Plaza's words), and balance sections `org` (sim-core's `OrgTerms`, the unlock thresholds, the reorganisation rules), `compartments` (the levels below), `seats` (`SeatScoreTerms`, effect coefficients) and `authority` (`QualityTerms`, energy, decision retention). All validated at load, cross-checked by `check_consistency`, linted by the content-rules guard.
   - **Unit kinds:**
     - `crew`: a working group (stage 1). Sits at the root or under a cell. Leader: rank `member` or above. Everyone in a crew and the root knows everyone else there: crews have no compartment setting.
     - `cell`: a compartmentalised unit (spec §3 stage 2). Sits at the root or under a region. Leader: rank `cell_leader` or above. Has a compartment level.
     - `region`: a zone of the map (`plazas.yaml`'s `producing_region`, `transit_corridor`, `consumer_market`) as the unit's `area`. Sits at the root. Leader: rank `lieutenant` or above. One region per zone.
   - **Manager quality** uses sim-core's formula with Plaza's keys: leadership as leadership, `charisma` as communication, `management` as mentoring (question 4).
3. **Streams.** Add row **38 `seat_act`**, key `(seat_index, entity_id, slot)`, for a seat holder's month under authority (sim-core `run_holders`; PT's row 45 has the same meaning). Everything else in this milestone is deterministic: structure, span, exposure and coordination draw nothing. *If PL-M1b appends a row first, `seat_act` takes the next free id; the call-site check covers it either way.*
4. **Org and leadership sub-states.** Register sim-core's `OrgState` (`org`) and `LeadershipState` (`leadership`). A new game starts with no units and no seat holders: the breakaway crew reports to the leader at the root, so turn 0 draws nothing new and the start is unchanged.
5. **Structure and player actions.** Plaza's first player actions, applied at once (TST ADR-0014) through `simcore.actions.ActionRegistry`, each a frozen dataclass with a `kind`, each refused with a domain error and no change when a rule is broken:
   - `create_unit` (kind, name, parent, area for a region; refused before the kind unlocks), `rename_unit`, `dissolve_unit` (members go to the parent), `set_unit_leader`, `move_member`, `set_compartment` (a cell's level).
   - `appoint_seat` and `vacate_seat`; `set_authority` (enable, guardrails within the seat's ranges, sim-core `merged_guardrails`).
   - Reorganisation nudges (sim-core `add_nudge`) are recorded with their points from `org.reorg` so PL-M1b's morale applies them; until morale exists `phase.cleared` drops them each month (question 6).
   - Each applied action is written to a new `decision_log` table (turn, sequence, kind, payload by `simcore.actions.action_payload`), so a save replays. *If PL-M1b adds the action registry or a decision log first, this sub-task registers into it instead.*
6. **Span, manager quality, compartmentalisation and coordination in the people phase.** Before `people_month`:
   - Build the `OrgView` (sim-core `build_org_view`, the leader as root leader). For each member, `supervisor_terms` gives span, Q, W_mgr and M_growth. M_growth is passed to `people_month` as its `mentoring` map, so a good leader with a manageable span grows their people faster and an overstretched one slows them. W_mgr and the manager label (`strong`, `fine`, `stretched`) are computed and shown; they reach morale when PL-M1b's morale reads them (an interface, `ManagerTerms` by person, not a morale formula here).
   - **Exposure** (new; question 2): for each member, the set of members they can name. Root and crew members know their unit, the root and every unit leader. A cell member knows their cell and its leader, plus, by level: `open`: every sibling cell's members; `standard`: sibling cells' leaders; `tight`: nothing more. A region's members and leader know the region's cell leaders. A member's **exposure** is the share of active members they can name (0-1, integer basis points). The cell's exposure is its highest member's. Derived, never stored. PL-M5's informant reads it to bound what a flipped member gives the agency.
   - **Coordination** (new; question 2): each cell's level sets an overhead share of its members' month (`compartments.<level>.overhead_bp`), plus `org.layer_overhead_bp` per layer between the member and the leader, plus span overload (`org.overspan_overhead_bp` per report above the leader's span limit, on that leader's reports). Overhead hours are added to the work month (strain) and taken from the substantive share (learning). The organisation's mean coordination factor (1 - overhead) is a KPI, `coordination_bp`, which production and logistics will multiply onto output from PL-M3b and PL-M3c.
   - Placeholder numbers (to tune in PL-M10): `tight` overhead 1,000 bp, `standard` 500, `open` 200; layer 200 bp; overspan 300 bp per extra report. The head of security's effect cuts the overhead of `tight` and `standard` cells by `seats.effects.security_overhead` x e.
7. **Seats** (spec §11.2; TST formulas 18.3, 24). All four are `slots: one`, held by an active member at rank `member` or above who is not the leader, and open from stage 1 (question 3). The true seat score `s` and its effect `e` stay in the engine; the views show a fit band from the displayed ranges (sim-core `shown_score`, `fit_band_of`).
   - **Second-in-command** (leadership 0.3, management 0.3, judgement 0.2, composure 0.2). *Effect:* takes part of the leader's load: the leader's span limit rises by `seats.effects.second_span` x e (rounded down). *Authority:* "Puts a leader in each leaderless crew and cell, the best displayed fit of its members." Guardrail: `appointments_per_month` (default 1, 0-5).
   - **Head of security** (security 0.3, counter_surveillance 0.3, discretion 0.2, judgement 0.2). *Effect:* coordination overhead as above. *Authority:* "Tightens a cell whose exposure is above the limit by one level." Guardrail: `exposure_limit_bp` (default 4,000, 1,000-10,000), `changes_per_month` (default 1, 0-5). Suspicions of informants are its PL-M5 effect.
   - **Chief accountant** (finance 0.5, discretion 0.3, judgement 0.2) and **head of logistics** (logistics 0.5, management 0.3, counter_surveillance 0.2). Appointed, scored and shown now; `effect` text names their milestone; `authority.does` is empty until then (question 3).
   - A holder with authority acts in the `people` phase's slot before the org's month, through sim-core `holders_acting` and `run_holders` on stream `seat_act`, with P(right rule) = `right_chance(s)`. A wrong-rule month picks a worse candidate or level; the `mistake` flag stays in the engine (`SeatDecision` views omit it). Decisions are kept `authority.keep_decision_turns` months.
8. **Unlocks** (question 1). Crews from the start. Cells and regions unlock at `org.cells_unlock_members` active members (spec §3: stage 2 at 20). The unlock is shown on the Organisation screen with its threshold.
9. **Delegated recruitment** (spec §5.6 through a leader; TST 13.10; sim-core `delegates.work_plans`). *Built after PL-M1b merges, on a branch rebased onto it* (question 5).
   - `open_plan` and `close_plan` actions: a `HiringPlan` (role, target, ratio of ask, focus, unit) owned by a crew or cell leader or the second-in-command, never the leader.
   - A Plaza `Delegation` maps sim-core's requests (`open_search`, `interview`, `scout`, `offer`, `close_search`) onto PL-M1b's recruitment actions and views, read-only use of its code; hires join the plan's unit. Plans pause when their owner no longer qualifies. Draws use core stream `delegate`, key `(person_id, n)`.
   - The delegate chooses from what the organisation can see (revealed ranges), so a leader with poor judgement of talent picks worse. Anything PL-M1b's API lacks is reported, not added to its files.
10. **Persistence.** One Alembic revision (schema v3, or v4 if PL-M1b's lands first): tables for units, memberships, org people, nudges, hiring plans, seat holders, authorities, seat decisions and the decision log, with mappers both ways and the round-trip test. Update `docs/data-dictionary.md`.
11. **API and CLI.**
    - `GET /api/saves/{slug}/organisation`: units (kind, name, parent, leader, level, members), each member's unit and supervisor, each leader's span and limit and manager label, exposure by member and cell, coordination by unit and overall, unlocks.
    - `GET /api/saves/{slug}/seats`: holders, fit bands, effect text, authority and guardrails, recent decisions (without the mistake flag), and for a vacant seat the best displayed candidates.
    - `POST /api/saves/{slug}/actions` for the actions above, one transaction each; a domain error maps to HTTP 400 with its code.
    - `plaza inspect` prints units with leader and headcount, and the seat holders. The snapshot gains `coordination_bp`. Regenerate OpenAPI and the client.
12. **Front end: the Organisation screen** (spec §17).
    - **Cell diagram:** an SVG tree (no new dependency): the leader at the top, regions, cells and crews as boxes with leader, headcount, span (n of limit, stretched in amber), compartment level and exposure; members listed in each box; click a box to select it. Drag is not required: moves go through the side panel.
    - **Side panel:** the selected unit's members (TanStack table), leader, level and actions (create, rename, dissolve, set leader, move, set level).
    - **Leadership panel:** the four seats with holder, fit band, effect, authority toggle and guardrails, and recent decisions.
    - **Plans panel** (with sub-task 9): plans, owner, progress, last activity.
    - Nav, command palette, hotkey appended after People; Overview gains a Coordination card; Playwright smoke test `m2.spec.ts`.
13. **Guards and snapshots.**
    - Unit tests: data loading and consistency, every action's rules and refusals, `OrgView` from Plaza's state, the skill mapping, exposure at each level, coordination, seat score, effect and fit band, each seat's rule, the views, the mappers.
    - Seeded tests: same seed and same authority grants, same seat decisions; the delegate's requests in order (sub-task 9).
    - Hypothesis properties: every active member is in at most one active unit and the unit tree is acyclic after any sequence of actions; exposure is in 0-10,000 bp and never rises when a cell is tightened; coordination overhead is within its bounds; attributes stay 1-20 with mentoring applied.
    - Hidden values: no view or response carries `s`, `e`, `mistake` or any hidden person field; the full API dump test covers the new endpoints.
    - Golden seeds 1-3 and the state cache are re-recorded once, because the org sub-states join the state and M_growth now moves growth for members with a supervisor. The reason goes in `CHANGELOG.md`, with a check that balances and the other KPIs are unchanged.

## Acceptance criteria

- [x] Sub-task 1: Plaza runs on sim-core v0.4.0, the UI shell matches its manifest, and nothing moved (or the upgrade arrived from PL-M1b). *Met: PL-M1b's upgrade commit, `make check` green with snapshots unchanged.*
- [x] The player can create, rename and dissolve crews (from the start) and cells and regions (from the unlock), set leaders within rank rules, move members and set a cell's compartment level; every refused action changes nothing. *Met: `test_structure.py`, the property test `test_structure_invariants`, `test_structure_saves.py` (a refused action writes nothing).*
- [x] Span of control and manager quality come from the supervisor's true skills; M_growth moves growth; an over-span leader is shown stretched. *Met: `test_the_leader_supervises_the_crew_with_sim_cores_formulas`, `test_supervision_moves_growth`, `test_an_overstretched_leader_costs_coordination`; the diagram marks an over-span leader in amber.*
- [x] Tightening a cell lowers its members' exposure and raises its coordination overhead, shown on the Organisation screen and in the coordination KPI (unit and property tests). *Met: `test_exposure_by_level`, `test_tightening_raises_overhead_and_lowers_coordination`, property `test_tightening_never_raises_exposure`.*
- [x] The four seats can be filled and vacated; holders with authority act within their guardrails, drawing on `seat_act` (seeded test); the true score and mistake flag never leave the engine. *Met: `test_seat_rules.py` (seeded), `test_seats_show_fit_bands_only`, the full API dump.*
- [x] A cell or crew leader works a recruitment plan through PL-M1b's recruitment, and hires join the plan's unit. *Met: `test_delegation.py` (seeded), `test_plans_through_the_api`.*
- [x] The Organisation screen shows the cell diagram, the leadership panel and plans, with the Playwright smoke test. *Met: `e2e/m2.spec.ts`.*
- [ ] `make check`, `make e2e` and CI's `check`, `e2e` and `determinism` are green. Golden snapshots and the state cache are re-recorded once with a CHANGELOG line.
- [ ] Merged through a pull request with `Milestone-Tag: pl-m2-done`.

## Manual check (Reece)

Start a game and open Organisation: the leader and the crew of eight at the root. Make two crews, give each a leader and move members; the leader's span falls. Appoint a second-in-command and give them authority. Press Continue 12 months; members under the better crew leader have grown more. With a save of 20 or more members (after PL-M1b), make a cell, set it tight, and see its exposure fall and its coordination overhead rise. Give a cell leader a plan for two couriers, continue, and see them join the cell. Close and reopen the save.

## Reece's decisions (2026-12-01)

All seven defaults below are accepted: cells and regions unlock at 20 members; the compartmentalisation model as written, recorded as an ADR; all four seats open from stage 1, two of them inert until their systems; charisma and management stand for communication and mentoring; delegated recruitment is built last, after PL-M1b merges, and PL-M2 merges after PL-M1b; nudges are recorded and cleared until morale exists; row 38 `seat_act`.

## Questions for Reece (as asked; answered above)

1. **When cells unlock.** Spec §3 puts cells at stage 2 (20-60 members), but PL-M1a's starting crew of nine already includes a cell leader, and until PL-M1b's recruitment merges nobody can reach 20.
   - *Default:* follow the spec: crews from the start, cells and regions at 20 active members (`org.cells_unlock_members`, a balance key). The starting cell leader leads a crew until then.
   - *Alternative:* cells from the start (the cell leader leads one), regions at 20.
2. **The compartmentalisation model** (new design; the reuse map names it, nothing specifies it). Three levels per cell (`open`, `standard`, `tight`); exposure as the share of the organisation a member can name, as sub-task 6 defines; coordination as overhead hours that add strain, slow learning and, from PL-M3b and PL-M3c, cut output through `coordination_bp`.
   - *Default:* as written, recorded as new ADR PL-0013 (or PL-0013 if the proposed product-quantities ADR takes 0012).
   - Should exposure later also count sites, routes and plazas a cell works? *Default:* yes, appended by PL-M3a-c when those exist, without changing the member part.
3. **Seats whose systems are not built.** The chief accountant and head of logistics have nothing to act on until PL-M4 and PL-M3c.
   - *Default:* all four seats open from stage 1, appointable and scored now; those two have no effect and no authority until their milestones, which add them as data. The second-in-command and head of security have the effects and authority in sub-task 7.
4. **Manager quality's skills.** sim-core's formula reads leadership, communication and mentoring; Plaza has neither of the last two.
   - *Default:* `charisma` stands for communication and `management` for mentoring, passed through `supervisor_terms(keys=...)`. No new attributes.
5. **Delegated recruitment and PL-M1b.** sim-core's delegate works plans through the game's hiring system, which PL-M1b is building now in lane A.
   - *Default:* sub-tasks 1-8 and 10-13 proceed now; sub-task 9 is built last, after PL-M1b merges, on this branch rebased onto `main`; PL-M2 merges after PL-M1b. I read PL-M1b's code and do not edit it.
   - *Alternative:* merge PL-M2 without sub-task 9 and run delegated recruitment as PL-M2b.
6. **Reorganisation nudges before morale exists.** Moves and leader changes record morale nudges (TST 13.7) that only PL-M1b's morale applies.
   - *Default:* record them from this milestone; until morale is on `main`, the org's month clears them unapplied. Whichever lane merges second wires morale to read them.
7. **Stream row 38 `seat_act`.** *Default:* added to `OWN_ROWS`; you amend PL-0009's table in the Claude doc, as for row 37, and the next copy of the pack picks it up.

## Notes for the session

- `simcore.org` is used as released: `OrgState`, `LeadershipState`, `build_org_view`, `supervisor_terms`, the seat schema and scoring, `run_holders`, `work_plans`. Plaza's rules (unit kinds, rank rules, seat rules, exposure, coordination, the `Delegation`) are Plaza's code. sim-core files are never edited; a defect goes to Reece.
- Plaza has no behaviour tags (PL-M1a decision 3), so `mentor_teammate` is always false and the mentor bonus never applies.
- Lane overlap with PL-M1b (lane A): `pyproject.toml`/`uv.lock` and `frontend/src/core/` (the upgrade), `streams.py` (row ids), `decisions.py` or an actions module, `state.py` (sub-state list), the Alembic chain, `app.py`, the nav. The lane that merges second rebases and renumbers; neither edits the other's system files.
- The leader is the root leader and never sits in a unit, holds a seat, owns a plan or is moved.

## Decisions made

1. **Upgrade (sub-task 1).** PL-M1b's session pushed its v0.4.0 upgrade first (`66bcddb` on its branch), so this branch cherry-picks that commit unchanged rather than repeating it. After PL-M1b merges, the rebase drops it as identical. `make check` passed on it with golden snapshots and the state cache unchanged.
2. **ADR number.** The compartmentalisation model is ADR **PL-0013**: the design pack's proposed PL-0012 (product quantities) awaits your review. PL-0013 is not part of the pack, so `test_design_pack.py` is untouched; the ADR index lists it.
3. **Vacant seats and poor holders.** `seats.vacant_effect` is 0: every seat opens at stage 1, and the start crew could not fill them sensibly, so a vacant seat neither helps nor harms. A poor holder (e < 0) does harm, within sim-core's `effect_range` [-0.5, 1]: a poor second-in-command lowers the leader's span limit (`floor(4 x e)`), and a poor head of security raises cell overhead (`1 - 0.3 x e`).
4. **The leader** is the root leader (the founder on the books). The leader never sits in a unit, holds a seat or is moved.
5. **Exposure (ADR PL-0013).** The denominator is the other active members. The leader knows everyone. A member outside every cell (the open core: the root, crews at the root, regions) knows the open core and every unit's leader. A crew inside a cell belongs to that cell's compartment.
6. **Coordination.** A unit's own leader counts one layer less than its members. Overspan applies to the reports of a supervisor above their true span limit. Each member's overhead is capped at 3,000 bp. The overhead hours are `total x bp / 10,000` (integer), added to the month's hours and taken from its substantive hours.
7. **What the screens show (SC-0008).**
   - A leader's span limit is worked out from the displayed leadership midpoint.
   - The manager label (strong, fine, stretched) comes from the true W_mgr as a coarse band, as TST 13.4 shows it.
   - Overhead, the cell means and the `coordination_bp` KPI are rounded to whole percent, because the head of security's true effect moves them. Unrounded, they would reveal e, and through it the holder's true score.
   - Seats show fit bands only. A decision shows its text, never its mistake flag.
8. **Seat rules (sub-task 7).** One draw a month per holder (sim-core's `run_holders`). On a wrong month, the second-in-command picks the second-best displayed fit; with only one candidate, the pick is the same and is no mistake. A wrong month for the head of security tightens cells *under* the limit, and only when some cell is over the limit: a month with nothing to do has nothing to get wrong. Plaza tracks no energy yet, so holders are not limited by it (`authority.energy_per_month` is passed to sim-core for later).
9. **Unlocks.** Cells and regions can be created while the active headcount is at least 20. Existing cells stay if the headcount later falls.
10. **Action rules.**
    - A unit leader must be a member of the unit and lead no other.
    - Moving a unit's leader out is refused until they are removed as its leader.
    - Dissolving a unit is refused when a child unit could not sit under the dissolved unit's parent (a crew under a cell under a region).
    - A member holds at most one seat, and appointing to a held seat replaces its holder.
    - A region needs one of the map's zones, one region per zone.
    - Names are unique, case-insensitive (sim-core's `clean_name`).
11. **Action log.** PL-M1b merged first with its own action log and `POST /actions`. So PL-M2's actions go through PL-M1b's dispatcher (`plaza.sim.actions` dispatches them to `plaza.sim.org_actions`), its `action_log` (sequence, turn, kind, payload) and its endpoint, whose body is discriminated on `kind`. PL-M2's own `decision_log` table and endpoint, built before the merge, were dropped. A test replays the action log on the pure sim and gets the save's sub-state digests.
12. **Morale nudges** (Reece's decision 6). Nudges are recorded at the state's turn. After each month's people phase, sim-core's `nudged_morale` adds them to PL-M1b's morale (members whose morale is tracked and who are still on the books), and they are cleared. They therefore move morale after that month's desertion roll, not before it.
13. **Display text.** The head of security's effect text first said "suspicions of informants". The full API dump guard (`test_api_people.py`) refuses that word in any response, so the text was reworded ("suspicions about members"), not the test.
14. **API.** The Organisation routes live in `plaza/api/org_routes.py` (an `APIRouter`) to keep clear of PL-M1b's edits to `app.py`. `POST /api/saves/{slug}/actions` takes a body discriminated on `kind` and returns the organisation. `unknown_unit` and `unknown_seat` map to HTTP 404, and `org_rule` and `invalid_action` to 400.
15. **Snapshots (sub-task 13).** Golden seeds 1-3 and the state cache were re-recorded once. Before re-recording I checked that every December's balances, both cash KPIs and the `members` KPI are unchanged on all three seeds. Only `org`, `leadership`, `cell_levels` and `members` (M_growth) moved, and `coordination_bp` was added. It reads 9,700 in some months of seeds 1 and 3, when the leader's eight reports exceed a span limit that falls as leadership declines.
16. **No tags.** Plaza has no behaviour tags, so sim-core's mentor bonus never applies (`mentor_teammate` is always false).
17. **Merging with PL-M1b (CLAUDE.md §5: merge `main` into the branch).**
    - Schema v4 (`0004_structure`) follows PL-M1b's `0003_recruitment`, and row 38 `seat_act` is unchanged (PL-M1b added no row).
    - The people phase (`plaza.sim.org_month`) runs in this order: members who left lose their places; seat holders act; PL-M1b's `recruitment_month` runs with each supervisor's M_growth and the coordination overhead; the plans' delegates act; the nudges are added to morale.
    - `recruitment_month` and `work_month` gained optional `mentoring` and `overhead` arguments, so PL-M1b's hours term in morale sees the overhead hours. This is an integration edit in PL-M1b's files, which CLAUDE.md §9 rule 8 allows once its lane has merged.
    - The organisation's routes add their request bodies to PL-M1b's action union.
18. **The manager's morale term (W_mgr) is not applied.** PL-M1b's morale already has a leadership term (the leader's leadership against 10, for everyone). Adding sim-core's supervisor term on top would retune PL-M1b's morale, which is its milestone's system (Partner Track's rule 6, applied by analogy). W_mgr is computed and shown as the manager label; wiring it into morale is a follow-up for the next balance milestone.
19. **Delegated recruitment (sub-task 9).**
    - A plan is run by a crew or cell leader, or the second-in-command, never the leader.
    - It recruits in the zone of the region its unit sits in, else the home region, through any PL-M1b channel the owner may work.
    - It offers 80-130% of the ask (`org.plan_ratio_bp`), and PL-M1b's lowball floor still applies.
    - Each delegate has a month's budget of 40 energy points (`org.delegate_energy`), spent per request (`org.delegate_costs`), because Plaza tracks no other energy.
    - The delegate is the search's actor, so they sponsor the recruits, their judgement of talent scouts them, and their charisma is the offer's pitch (PL-M1b's rules).
    - Choosing reads revealed ranges only (sim-core's `rank_candidates`): the role's shown rating, or the potential midpoint for a potential plan, which considers only associates.
    - Hires join the plan's unit the month their offer is accepted.
    - Plans pause when their owner stops leading or leaves (sim-core's `pause_plans`).
    - Draws use core row 14 `delegate`; none are made, because Plaza has no tags.
20. **Snapshots after the merge.** Golden seeds 1-3 and the state cache were re-recorded on the merged code. Against `main`'s recordings after PL-M1b, on all three seeds, every December's balances and the cash, members and payroll KPIs are identical; only the `members` digest (M_growth) and PL-M2's own sub-states moved.
21. **A flaky smoke test step, fixed by waiting on state** (CLAUDE.md §9 rule 5). The test pressed Continue while the authority save was still in flight, because the switch shows checked before the server answers. `m2.spec.ts` now waits for the save's response.

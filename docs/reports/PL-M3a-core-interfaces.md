# PL-M3a: sim-core's interfaces against Plaza's territory

Dec 2, 2026 · written by the PL-M3a session, for Reece and sim-core's 1.0 freeze

sim-core's `docs/adoption.md` makes Plaza's first territory milestone the gate for freezing the core's interfaces at 1.0 (`simcore.interfaces`: "0.x interfaces: changeable in a minor release until the third game's PL-M3a milestone runs on them"). PL-M3a ran on sim-core **v0.4.1** (`c974fdd`; the same library as v0.4.0). This report says, for each interface, how Plaza's real territory uses it, whether it fits unchanged, and what Reece may want settled before 1.0. No sim-core file was edited.

## Summary

- **Fit unchanged:** `KpiProvider`, `WorkSource` with `gather_work`, `simcore.people`'s areas (with the append rule), `LedgerEntry` dimensions, the phase registry's `after=`, the `DataRegistry`, the multi-book chart.
- **Not used by territory, so not tested by it:** `AreaRule` with `run_areas`, `EffectType` with `EffectRegistry`, and `Hooks`. Plaza's first callers are PL-M5, PL-M7 and PL-M17.
- **Two notes for 1.0** (neither blocks Plaza):
  1. hiring's `hours_ratio` counts only area hours;
  2. `AreaContext` carries no game data.
- **plaza_like's territory fixture** matches Plaza's real model in shape: control in basis points, and tax at the control share. It differs in rules. Plaza has no automated collection area, and a contest never flips a plaza before PL-M7. Neither difference touches an interface.

## Interface by interface

| Interface | `plaza_like` (sim-core `tests/consumers/`) | Plaza's real provider (PL-M3a) | Fits unchanged? |
| --- | --- | --- | --- |
| `KpiProvider` | `TerritoryKpis`: plazas held, mean control | `plaza.sim.territory.TerritoryKpis`: `plazas_held`, `plazas_contested`, `mean_control_pct` (None with none held), `plaza_tax_cents`; registered in the snapshot phase beside the other providers | Yes |
| `WorkSource`, `gather_work` | `PlazaTaxes`: one item per plaza, its tax at the control share | `plaza.sim.territory.PlazaTaxes`: one item per held plaza (claims excluded) with the month's yield after the tax level and the contested share; the territory phase posts what `gather_work` returns as dirty-book entries | Yes (see the naming note below) |
| `AreaRule`, `run_areas` | `Collection`: an owner's quality firms up control | Not used. Plaza's control drifts toward a target from presence, upkeep, loyalty and pressure (brief sub-task 6); a plaza run by an owner at a drawn quality is PL-M17's delegation | Untested by Plaza |
| `EffectType`, `EffectRegistry` | `AddHeat` | Not used: nothing yet changes control or loyalty from outside the territory phase. PL-M5 (seizures), PL-M7 (conflict outcomes) and PL-M8 (events) will need `plaza_control` and `plaza_loyalty` effects; `Effect(type, target, params)` with the plaza id as `target` fits that shape | Untested by Plaza |
| `Hooks` | none | Not used | Untested by Plaza |
| `simcore.people` areas (`PeopleData.area_keys`, `familiarity_main_draws`) | territories as areas, by the adoption note | The 24 plazas, by key in id order, appended after PL-M1a's draws with `familiarity_main_draws` 0; hours fall in the plaza a member works; a recruit's home plaza is the organisation's in their region | Yes. A seeded test (`tests/unit/test_territory_draws.py`) holds that every earlier draw and reveal offset is unchanged |
| `LedgerEntry`/`LedgerLine` dimensions | none | Each territory line carries `("plaza", <key>)` | Yes |
| `PhaseRegistry.register(..., after=)` | n/a | `territory` registered in the `world` slot after `people` (PL-0002 amended) | Yes |
| `simcore.org` units' `area` | n/a | Used for a region's zone only; a crew's or cell's plaza lives in Plaza's own `territory` sub-state | Yes |

## Notes for Reece before 1.0

1. **hiring's `hours_ratio` counts only area hours** (`simcore.hiring.phases.hours_ratio`: `worked = sum(area_tenths) - pro_bono + credited`). Partner Track means billable area hours against a billable target, so this is right for it. Before PL-M3a, Plaza had no areas and put every hour in `other_tenths`, so morale's hours term always saw zero hours and gave every member the idle penalty (−5). PL-M3a puts members' hours in the plaza they work, which ends the penalty. Measured at 120 months, mean headcount moves from 4.6 to 4.7 on seeds 1-10 and from 4.43 to 4.50 on seeds 11-40. The coupling is easy to miss for a game whose hours are not "area" hours. *Suggestion for 1.0:* let the game choose which hours count (a `RecruitingContext` method, say `worked_tenths(work)`), with PT's rule as the default. Plaza needs no change either way.
2. **`AreaContext` has no game data.** An `AreaRule` must close over its data in its constructor (Plaza's `PlazaTaxes` work source does the same for `WorkSource`). That works, but every game will write the same constructor. *Suggestion:* add `data: object` to `AreaContext` before 1.0, or document the pattern. Plaza does not use `AreaRule` until PL-M17.
3. **Naming.** `WorkSource` and `WorkItem.units` read oddly for a plaza's tax: Plaza sets `units` to 1. Nothing breaks. A docstring calling it "the items of value an entity takes in this month" would cover tax, fees and PT's matters alike.

## What PL-M3a did not test

Rival holders and contests that change hands (PL-M7), heat on a plaza (PL-M5), sites in a plaza (PL-M3b) and routes through plazas (PL-M3c) are outside this milestone. When they arrive, `EffectType` (outcomes on control and loyalty) and probably `AreaRule` (PL-M17) will be exercised against Plaza for the first time. If 1.0 is tagged before then, those two are frozen on PT's and TST's use alone.

## Addendum: PL-M3b (products and supply, 2026-12-03)

PL-M3b's brief (sub-task 6) asked whether a site's output fits sim-core's interfaces unchanged.

| Interface | Plaza's provider (PL-M3b) | Fits unchanged? |
| --- | --- | --- |
| `KpiProvider` | `plaza.sim.supply.ProductionKpis` (key `production`): `output_lots`, `lots_sold`, `sales_cents`, `supply_cents`, `sites`, and `lots_sold.<product>`, `sales_cents.<product>` and `price_cents.<product>` for the Markets screen's twelve months; registered in the snapshot phase beside the other providers | Yes |
| `WorkSource`, `gather_work` | Not used for sites | No, and not needed |
| `LedgerEntry`/`LedgerLine` dimensions | Supply, running-cost, sales and transit lines carry `site`, `product`, `market` and `node` dimensions | Yes |
| `@view(source=...)`, `hidden_field()` | `Supplier.reliability_bp` is hidden; `SupplierView` is declared on `Supplier` and carries no reliability | Yes |

**Why a site is not a `WorkSource`.** A `WorkItem` is a unit of value an entity takes in this month, to be posted as an entry. A site's month is not that:

- it makes lots, not money;
- it buys inputs first, with a draw per supplier;
- it changes state (stock, the supplier's record);
- its output earns money only in the markets phase, after another draw on demand.

Forcing it into `WorkItem` would mean posting a cost as negative value and keeping the stock change outside the interface. So the production and markets phases post their own entries directly, as PL-M1b's payroll does.

**Effect on sim-core.** No interface change is needed, and nothing here blocks 1.0. When PL-M17 delegates a plaza's sites to an owner, `AreaRule` is the likelier fit, and that is the first time it will be exercised against Plaza.

## Addendum: PL-M4 (two books, 2026-12-04)

PL-M4's brief (sub-task 11) asked whether sim-core's bridge API fitted the live laundering bridge unchanged.

| Interface | Plaza's use (PL-M4) | Fits unchanged? |
| --- | --- | --- |
| `Chart`, `BookBridge`, `bridge_transfer` | One bridge per front type (`launder.<type>`), declared from `front_types.yaml` with the type's leakage; the fee is posted in the dirty book first, then the rest crosses with `bridge_transfer`, linked by `launder-<turn>-<front>` | Yes |
| `LedgerKpiProvider` | `plaza.sim.fronts.BooksKpis` (key `books`): laundered, capacity and its use, fees and leakage, front revenue, debt, pay owed, the leader's account, theft, months of cash (tenths) | Yes |
| `hidden_field()`, `@view(source=...)` | `Financier.patience` is hidden; `FinancierView` is declared on `Financier` and carries no patience | Yes |
| `add_nudge` | Missed pay: one nudge a month per member owed, reason `missed_pay` | Yes |

**One limit.** `BookBridge` carries a single fixed `leakage_bp`, so a game whose leakage varies by the channel declares one bridge per channel (Reece's decision 2). That is a data choice, not a missing feature, and it keeps the bridge's arithmetic in the core. A fee that varies by the actor (the Accountant's discount) lives in the game, before the bridge. **Effect on sim-core:** none needed; nothing here blocks 1.0.
## Addendum: PL-M3c (logistics, 2026-12-04)

| Interface | Used for | Fit |
| --- | --- | --- |
| `KpiProvider` | `plaza.sim.logistics.LogisticsKpis` (key `logistics`): `lots_shipped`, `lots_lost`, `named_shipments`, `cash_home_cents`, `cash_lost_cents`, `logistics_cents` | Yes |
| `LedgerKpiProvider` | `plaza.sim.logistics.CashAwayKpi` (key `cash_away`): `cash_away_cents`, the balance of `D1050_cash_away` | Yes |
| `WorkSource`, `gather_work` | Not used for routes | No, and not needed |
| `LedgerEntry`/`LedgerLine` dimensions | Haul, toll, cash-run, loss and cash-home lines carry `route`, `product`, `kind` and `shipment` dimensions | Yes |
| `RngFactory.stream` | Row 22 `shipment`, key `(shipment id,)`: one call site, two draws a named shipment whatever its outcome | Yes |
| Multi-book chart | `D1050_cash_away` is a dirty-book asset; sales land there and the cash run moves it to `D1000`; no bridge is crossed | Yes |

**Why a route is not a `WorkSource`.** For the same reasons as a site: a route's month moves lots and cash between places and between two dirty accounts. It earns nothing, costs haul and tolls, and changes state (home stock, consignments, market stock). A named shipment's outcome is drawn when it leaves and resolved months later. None of that is a `WorkItem` taken in this month, so the logistics phase posts its own entries.

**Effect on sim-core.** None. Named versus flow fidelity (ADR PL-0002) needed nothing from the core beyond keyed streams. A future shared "consignment in transit" record would be a module under the rule of two, once TST's supply chains need one. That is not a 1.0 item.

# PL-0022: precursor eras and substitution (PL-M12)

- Status: **Accepted** (Reece, 2026-12-22, PL-M12 brief, all seven defaults). Not part of the v1 pack.
- Builds on: PL-0005 (heat reads tracking), PL-0008 (content rules), PL-0009 (stream table; row 45 recorded here), PL-0014 (research; founding families), PL-0019 (dated and generated history), PL-0020 (costs gated on cash); spec 7.1 and 7.2.

## 1. The timeline is computed, never stored

`precursor_eras.yaml` names, for each dated control in `policy_shocks.yaml`, the precursors it reaches and a step: shown, listing or tightening. A control is announced in its entry's month and lands in `in_force_ym` (else the same month; `lands` overrides). From 2026 each of PL-M13's generated precursor controls lands `eras.generated_lands_months` later on the newest group then in trade for the product it drew: a listing the first time, a tightening after. `plaza.sim.precursors.timeline` rebuilds this from the data and the save's seed; `policy` (row 36) gains no draw, and the generated calendar is not read before 2026. No schema change.

A node's cost, scheduling risk and tracking in a month are its constants in `precursors.yaml` plus every step landed by then, within the caps. Every read site (supply cost, delivery chance, heat's tracking, the views) uses this one function. **Nothing acts before 2017**: controls before then are shown with no step, since v1's constants already hold them (question 1), and the loader refuses a step before 2017. Records to December 2016 are byte-identical.

A control on "every synthetic precursor" reaches those a public list has already reached when it lands. A control cannot tighten what no list names.

## 2. Names (PL-0008)

A precursor shows its name only from the month a public list names it; until then it is "Unlisted fentanyl precursor 2". One listed by a generated control stays generic for good ("Precursors listed in 2028, generated"). Data keys reach the API, so they are neutral (`fentanyl_2a`). New precursors name no substitute. The only link is `accepts`, shown as "requires". Families follow the order of the controls that prompt them and no other order, and the text says nothing of how one stands in for another. A family, its precursors and its research node appear nowhere until the control that prompts it is announced.

## 3. Families

Each substitution family is a founding node with an `early` project, as PL-M11 made the P2P era. It may be researched from the month its prompting control is announced, and opens to everyone `eras.opens_months` after that control lands (question 6). The dated ones carry their dates in the data and the loader checks them against the controls; a generated control dates the product's next undated family. When a product's families run out, later controls add steps up to the caps.

## 4. Suppliers

A family's precursors gain suppliers the month it can first be researched, by New game's own keyed draws (row 31), with ids after every existing supplier. When a control lands, each trading supplier of the node may stop for good (`available_turn` out of reach). The last one never does. A site that bought from one that left moves to the lowest-id trading supplier its family accepts, and the report says so (question 7).

## 5. Rivals

A rival works in the newest family open to it. Its output and supply cost in the product carry that family's squeeze: the player's own terms, through the least squeezed precursor the family accepts. Each month a rival that makes the product, runs no project and holds the project's whole cost in cash starts the newest substitution it may with `eras.rival_start_bp` (question 4). PL-0014's 12-month cash gate and December choice are unchanged for every other node. What a rival is researching stays hidden (SC-0008).

## 6. The lead

The first live organisation to complete a family before it opens to everyone makes `eras.lead_output_bp` more of that product while it works in that family, for `eras.lead_months` from the month after, or until the family opens to everyone (question 3). It is computed from PL-M11's completion turns. Two in one month: the lower id leads. If the first collapses, the next still inside its own window leads. World news names the first through (question 5).

## 7. Stream (amends PL-0009, append-only)

| id | name | key | draws |
| --- | --- | --- | --- |
| 45 | `precursor` | `(0, supplier_id)` | whether a supplier stops trading, the month a control lands on its node |
| 45 | `precursor` | `(1, rival_id)` | whether a rival starts a substitution it can pay for, that month |

Rows 46-49 stay free for the lanes running beside this one.

## Consequences

`eras.enabled: false` is PL-M11's game exactly, checked against its recorded digests to December 2035. History after 2016 changes: synthetics cost more and arrive less surely after each control, for the player and for rivals. PL-M20 tunes the sizes.

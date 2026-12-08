# PL-M7: sim-core's interfaces under rivals and conflict, for the 1.0 freeze

PL-M7b sub-task 25. sim-core SC-0019 holds the 1.0 freeze of `simcore.interfaces` until a
third `EffectType` consumer has used it, and until Plaza has run an `AreaRule` and a second
governing body. PL-M7 is all three. This note records how each held up on v0.5.0 (`fb98e32`),
used unchanged throughout PL-M7a and PL-M7b, and what should be settled before 1.0. It reads
again PL-M5a's six points (`docs/reports/PL-M5a-effects.md`) against conflict.

Nothing in PL-M7 needed a change to sim-core, and nothing was worked around in a way that would
need undoing once sim-core settles the points below.

## `EffectType`: the third consumer

`plaza.sim.conflict_effects.conflict_effects(data)` builds a second `EffectRegistry`,
`CONFLICT_EFFECTS`, holding PL-M5a's three types (`add_heat`, `plaza_control`,
`plaza_loyalty`) and two of its own:

| Type | Target | Params | Bounds (`clamp_param`) | Applies to |
|---|---|---|---|---|
| `war_shift` | a contested plaza's id | `holder` (int), `delta_bp` (int) | `delta_bp` within ±`conflict.max_shift_bp` (2,500) | the holder's control (the player's hold or a rival's holding), kept within 0-10,000 |
| `member_loss` | an organisation's id | `person_id` (int) for the player; `count` (int) for a rival | `count` within 0-`conflict.max_member_losses` (10) | the player: PL-M1b's `lose_member(..., "conflict")`; a rival: its largest pools, one member at a time |

The conflict phase (`plaza.sim.conflict.conflict_month`) is the only caller: one `war_shift`
per contested plaza a month, `member_loss` for each side's losses, and `add_heat` (members
working the plaza, the leader, the press) and `plaza_loyalty` (all-out) for the player's side.
A rival's heat is one number on its record and is set directly, as PL-M7a decided.

**Fitted unchanged.** Two registries over the same three types worked without friction:
each registry is built from the balance, and the shared types are the same classes. Two
registries rather than one is a Plaza choice (each phase builds the registry it needs); the
interface did not force it.

## `AreaRule`: `RivalHolding`

PL-M7a's `plaza.sim.rivals_holdings.RivalHolding` is Plaza's first `AreaRule`: one rule per
plaza on the map, keyed `plaza:NNN` so a rule's index (and so its draws) never moves; the
figure who holds the plaza is the owner, and the owner's quality is the rival's members per
plaza against `members_full`; control and loyalty drift toward their targets; the noise is the
machinery's quality draw on `rival_org`. `run_areas` is called once a month with
`data=GameData`.

**Fitted, with one rough edge.** The protocol declares `key: str` as a plain attribute, which
a frozen dataclass's field does not satisfy under `mypy --strict`, so `RivalHolding` is a
plain class with `__slots__`. Conflict did not touch the rule: a war's shift is a separate
`war_shift` effect on the same holding, applied after the rule's drift in the month's phase
order (rivals, then conflict), which was the right split: the rule says where control drifts,
the war says what a fight did to it.

## The governing body: a second council and a second motion space

Each rival has a sim-core `Body` (its figures) and puts its commitments to it with `tally`
and `ballot_noise` (`council_vote`, keyed (motion id, figure id)). Its motion ids run from
1,000,000, so the player's motions' draws never move when rivals vote. PL-M7b added `contest`
and `ally` to the commitments a rival's council votes on, and `break_alliance` to the
player's motion kinds (PL-M6's motion table, appended), voted in the next council phase at
its own threshold (`conflict.alliance.break_threshold_bp`, 5,000).

**Fitted unchanged.** Two bodies with separate id spaces on one stream worked because the
key carries the motion id. A per-motion threshold was already a `Motion` field.

## PL-M5a's six points, read again against conflict

1. **No `source` on `Effect`.** Conflict needed one again. `add_heat` carries its source as a
   param (`conflict`), and Explain reads the heat record's split by source. For
   `war_shift`, the cause of a shift is the war; Explain on the shift is rebuilt from the
   war's front record (both strengths, the factor, `k`, the noise), not from the effect.
   **Still worth settling:** a standard optional `source: str` on `Effect`.
2. **Params are flat scalars.** Enough again: one effect per plaza, per side, per member.
3. **`clamp_param` checks numbers only.** Plaza's `_int_param` helper was reused from
   `plaza.sim.effects` for the two new types. **Still worth settling:** a
   `require_param(effect, name, kind)` in sim-core.
4. **`apply` returns state only.** This mattered twice in conflict.
   - Money: a war's costs post as ledger entries beside the effects, as PL-M5b decided. That
     rule held without strain: a cost is a decision of the phase, not an outcome on a target.
   - Log lines: `member_loss` for the player calls `lose_member`, which returns an inbox item;
     `apply` cannot return it, so it is dropped and the loss is reported in the month's war
     report instead (one line a war, not one a member). That is the better report, but the
     drop is silent. **Settle before 1.0:** either `apply` may return log items, or the
     documentation says that effects never report and the caller does.
5. **The clamp is silent.** Conflict needed to know the clamped value: the front records the
   shift actually applied, and Explain on the shift must sum to it. The phase calls
   `registry.validate` itself, reads the clamped `delta_bp`, then calls `apply` (which
   validates again, harmlessly). That works, but every consumer that must report a clamped
   value will do the same. **Settle before 1.0:** a flag on the validated effect, or
   `validate` returning (effect, clamped).
6. **Bounds come from data.** Two registries are now built per data load (heat, conflict).
   Still cheap; still worth a line in the consumer fixtures.

## Recommendation for 1.0

Freeze `EffectType`, `EffectRegistry`, `AreaRule` and `run_areas` as they are, with three
additions that are backward-compatible and that all three games would use: an optional
`source` on `Effect`, a `require_param` helper, and a way to see that a clamp happened.
Decide point 4 by rule (effects move no money and write no log; the caller does), which is
what Plaza does today, and document it. Relax the `AreaRule.key` declaration to a read-only
property so frozen dataclasses satisfy it.

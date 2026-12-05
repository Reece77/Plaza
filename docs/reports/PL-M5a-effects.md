# PL-M5a: Plaza's effect types, for sim-core's 1.0 freeze

PL-M5a sub-task 10. sim-core SC-0019 holds the 1.0 freeze of `simcore.interfaces` until a third
`EffectType` consumer has used it; PL-M7's conflict outcomes are that third consumer. This note
records how Plaza's first three effect types used the interface as released in v0.5.0
(`fb98e32`), unchanged, and what is worth settling before 1.0.

## What Plaza built

`backend/plaza/sim/effects.py` registers three types in one `EffectRegistry`, built from the
balance so each type's bounds are data (`heat_effects(terms)`):

| Type | Target | Params | Bounds (`clamp_param`) | Applies to |
|---|---|---|---|---|
| `add_heat` | the record's id | `level` (str), `source` (str), `points_bp` (int) | `points_bp` within ±`max_effect_bp` (2,500) | one source's part of a person's, site's, route's or the press record |
| `plaza_control` | a held or claimed plaza's id | `delta_bp` (int) | within ±`seizure_control_bp` (200) | the plaza's control, kept within 0-10,000 |
| `plaza_loyalty` | a held or claimed plaza's id | `delta_bp` (int) | within ±`seizure_loyalty_bp` (300) | the plaza's local loyalty, kept within 0-10,000 |

There are two callers, both in the heat phase (`plaza.sim.heat.heat_month`). Every heat
source, including the `HeatRelief` hook's negative relief, becomes an `add_heat` effect. Each
named shipment seized or partly seized this month becomes a `plaza_control` and a
`plaza_loyalty` effect in each held plaza on its path, times the share lost. The phase builds
the list and calls `registry.apply(state, effects)` once; nothing else writes heat, or writes
control or loyalty for a seizure.

## How each part of the interface fitted

- **`Effect`**: fitted unchanged. `Effect.of(type, target, **params)` with sorted params
  gives a stable, hashable value, which the determinism tests rely on.
- **`EffectType`**: fitted unchanged. `validate` checks the param kinds and names (an unknown
  level, or a source the level does not have, is an `InvalidEffectError`), then clamps.
  `apply` raises `InvalidEffectError` for a missing record or a plaza not held or claimed.
- **`EffectRegistry`**: fitted unchanged. `apply` validates, then applies in order, which is
  what the phase needs: a later `add_heat` on the same record sees the earlier one.
- **`clamp_param`**: fitted unchanged for the numeric bounds.

## To settle before 1.0

1. **No label or source on `Effect`.** Explain needs to know which source moved a value.
   `add_heat` carries the source as a string param, and the heat record keeps its own split
   by source, so Explain reads the record, not the effect. Effects whose Explain must name a
   cause (PL-M7's conflict outcomes, for example "a raid on X cost control in Y") will each
   need their own record or a convention for a `source` param. A standard optional
   `source: str` field on `Effect` would serve all three games.
2. **Params are flat scalars** (`int | float | str`). This was enough here. A structured
   effect, such as one change spread over several plazas, must be sent as several effects,
   which is also what the seizure caller does. Worth stating in the 1.0 documentation as the
   intended shape.
3. **`clamp_param` checks numbers only.** Each type writes its own `_str_param` and
   `_int_param` helpers to check a string param or reject a float where an int is meant.
   A `require_param(effect, name, kind)` helper in sim-core would remove that repetition.
4. **`apply` returns state only.** An effect cannot post a ledger entry or write a log line.
   The seizure's inbox line ("a seizure on {route} cost control in {plaza}") is written by the
   caller, beside the effects, not by the effect. That is enough for heat, control and
   loyalty, which move no money. PL-M7's outcomes, or PL-M5b's asset seizure if built as an
   effect, would need to move money, so 1.0 should decide whether `apply` may return entries
   and log items, or whether money stays outside effects by rule.
5. **The clamp is silent.** `validate` returns the clamped effect with no sign that it was
   clamped. The engine-disposes rule (TST ADR-0005) is met, but an LLM-proposed effect that
   was clamped cannot be reported as such. A flag, or a returned pair, would allow it.
6. **Bounds come from data.** The types are built from the balance, so a registry is built
   per data load. This is cheap, but it means the registry is not a module constant. Fine
   for 1.0; worth noting for the consumer fixtures.

None of these blocked PL-M5a, and none was worked around in a way that would need undoing
once sim-core settles them.

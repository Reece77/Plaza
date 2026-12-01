# Changelog

Golden snapshots and the state cache are regenerated only with a line here saying why.

## PL-M1a (members)

- Sub-task 1: sim-core upgraded from v0.1.0 to v0.3.0 (`520374d`, docs/adoption.md "0.2: Plaza" and "0.3: Plaza and Tech Startup Tycoon"). `frontend/src/core/` re-copied from `ui/` at the tag (ranges are `{lo, hi}`; no Plaza file used `attr.ts` or `byStrength`), and `tools/check_ui.py` pins the new manifest. No result moves: golden snapshots and the state cache are unchanged, not re-recorded.

## PL-M0b (seed data and the territory map)

- The v1 world as validated data: `plazas.yaml` (24 plazas, 28 edges), `products.yaml`, `markets.yaml` (demand indexes 2006-2016), `routes.yaml`, `agencies.yaml` (one fictional agency) and `policy_shocks.yaml` (18 dated entries, each checked against its source), every value tagged S, D or A.
- `GET /api/saves/{slug}/map` and a read-only, keyboard-navigable Territory map screen.
- No simulation change: golden snapshots and the state cache unchanged.

## PL-M0 follow-up (2026-11-28)

- Content rules: the `lab-quantity` rule is removed at Reece's review of `terms.yaml`. Quantities are game numbers (balance-tuned fictions); the milestone reviewer still checks data files for real figures. The news-level fixture now carries quantities to keep them passing.

## PL-M0 (foundation)

- New repository on sim-core v0.1.0: the design pack copied into `docs/`, the content-rules guard, Plaza's stream table (20-36), the January 2006 calendar, the dirty and clean books with the laundering bridge, the twelve-phase turn, persistence (schema v1), the API and CLI, the LLM seam, the front-end shell and the launcher.
- Golden snapshots for seeds 1-3 (360 empty turns) and the state cache recorded for the first time.

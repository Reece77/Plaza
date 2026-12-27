# Root tasks (adapted from Partner Track's Makefile). Recipes avoid shell-specific syntax so
# they run under sh and cmd.exe: PL-M9a's guard (backend/tests/unit/test_makefile.py) holds every
# recipe to that, and the `windows` workflow runs make there with no sh.exe on the PATH.

.PHONY: calibrate calibrate-30 check check-fast check-backend check-timing check-lint nightly-timing check-api check-ui check-frontend golden golden-twice nightly e2e dev gen-api practice-saves

check: check-backend check-timing check-api check-ui check-frontend

# Lint, format, types and every test except the nightly ones. The content-rules guard
# (backend/tests/test_content_rules.py) and the tag-pin test (tests/unit/test_core_pin.py) run here.
# `--dist worksteal`: an idle worker takes waiting tests from a busy one, so the longest tests do not
# leave the others idle at the end.
check-backend: check-lint
	cd backend && uv run pytest -q -n auto --dist worksteal -m "not nightly and not timing"

# Turn-time budgets run alone, after the parallel suite (Partner Track's check-timing, T12;
# PL-M3a.1): year 30 of PL-M3a decision 18's load, every month under 500 ms.
check-timing:
	cd backend && uv run pytest -q -n 0 -m "timing and not nightly" -s

check-lint:
	cd backend && uv run ruff check .. && uv run ruff format --check .. && uv run mypy

# For local iteration only: the same without the golden seeds.
check-fast: check-lint
	cd backend && uv run pytest -q -n auto --dist worksteal -m "not nightly and not timing" --ignore=tests/golden

# The generated client must match the API (TST ADR-0009).
check-api:
	cd frontend && pnpm gen:api && git diff --exit-code -- src/api

# The UI shell under frontend/src/core is sim-core's ui/ at the pinned tag, unchanged.
check-ui:
	uv run --project backend python tools/check_ui.py

check-frontend:
	cd frontend && pnpm lint && pnpm typecheck && pnpm test

golden:
	cd backend && uv run pytest tests/golden -q --update-golden

# Same seed, same results on two processes (the determinism job): each run is its own
# Python process compared with the recorded snapshots and state cache.
golden-twice:
	cd backend && uv run pytest tests/golden tests/unit/test_state_cache.py -q
	cd backend && uv run pytest tests/golden tests/unit/test_state_cache.py -q

# The long runs (CI: nightly.yml; dispatch it on a branch for long runs).
nightly: nightly-timing
	cd backend && uv run pytest -q -n auto --dist worksteal -m "nightly and not timing"

# The 360-month turn-time reading (PL-M3a.1), alone so no other test shares its cores.
nightly-timing:
	cd backend && uv run pytest -q -n 0 -m "nightly and timing" -s

# PL-M9c: every reference strategy and instrument player over seeds 1-40, ten years, events off
# and on; writes calibration/calibration.md and .json (git-ignored). Other seeds or years:
# uv run --project backend python -m plaza.balance.calibrate --help
calibrate:
	cd backend && uv run python -m plaza.balance.calibrate --out ../calibration

# PL-M20: the full 30-year set, events on and off (2,400 games: hours on one machine; docs/ci.md)
calibrate-30:
	cd backend && uv run python -m plaza.balance.calibrate --years 30 --out ../calibration-30

gen-api:
	cd frontend && pnpm gen:api

e2e:
	cd frontend && pnpm exec playwright test

# PL-M5c: every practice save for playtests (docs/playtest.md), replacing older copies. PL-M9a:
# the loop lives in the tool (`--all`), since Windows' make runs recipes through cmd.exe.
practice-saves:
	uv run --project backend python tools/practice_save.py --all --replace

dev:
	cd backend && uv run python ../tools/dev.py

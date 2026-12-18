# legacy/ — Phase 1 gate scripts

Kept only so the Phase 1 gate runs (`runs/full_*`, `runs/diff_1*`, `runs/zero_context*`) can be
reproduced. They are **not** part of the `changelie` CLI and are not maintained.

- `gate_run.py` — single-pass request (`full` / `diff`), up to 12 probes, no deprecations page.
- `gate_verify.py` — one run per version (Phase 2 uses 3× per version).
- `gate_evaluate.py` — verify + attribution against fix-release venvs, keyword tagging.

Run from the repo root: `cd legacy && uv run python gate_run.py full <name>`.
Note: packs now include `deprecations.rst`, so Msg2 is no longer byte-identical to the gate runs.

# Contributing to CombTrail

CombTrail welcomes focused bug reports, reproducible history cases, documentation fixes, and narrowly scoped changes that strengthen frame-lineage auditing.

## Set up

```console
git clone https://github.com/KanadeK/combtrail.git
cd combtrail
uv sync --frozen --extra dev
uv run python examples/run_examples.py
```

## Change discipline

1. Define the user-visible failure and success criterion.
2. Add a failing test that exercises the public or nearest relevant boundary.
3. Make the smallest complete root-cause fix.
4. Keep the JSON history as the single source of truth; do not add shadow state or silent fallback behavior.
5. Run the focused test, then the full release gate.

Do not add health or treatment rules, network services, automatic history repair, runtime dependencies, or schema-breaking behavior without an accepted design discussion. Errors should fail fast and remain actionable.

## Full verification

```console
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/release-gate.ps1
```

The gate must pass without lowering coverage, lint, type, audit, packaging, or example checks. Pull requests should explain the root cause, changed behavior, and evidence.

## Commit and pull request scope

Keep commits reviewable and avoid unrelated cleanup. Never commit real apiary records, credentials, generated evidence, virtual environments, build artifacts, or local caches.

By contributing, you agree that your contribution is licensed under the MIT License.

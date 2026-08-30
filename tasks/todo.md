# CombTrail 0.1.0 task list

## Task 1: Repository and contract

- [ ] Spec, idea brief, research, plan, contributor rules, packaging metadata, and initial fixtures exist.
- Verify: `git diff --check` and manual spec checklist.
- Files: repository/docs/config only.

## Task 2: Strict typed loader

- [ ] RED tests reject invalid roots, keys, IDs, positions, timestamps, limits, and event variants.
- [ ] GREEN loader returns typed history and boundary errors with stable paths.
- Verify: `uv run pytest tests/test_loader.py -q`.
- Files: loader/model tests and modules.

## Task 3: Replay engine

- [ ] RED tests cover introduce, move, inspect, retire, due state, as-of cutoff, and contradictions.
- [ ] GREEN engine preserves last proven state and returns deterministic diagnostics.
- Verify: `uv run pytest tests/test_replay.py -q`.
- Files: replay tests and module.

## Task 4: Safe deterministic outputs

- [ ] RED tests cover artifact names, ordering, determinism, markup escaping, formula safety, and clean output rules.
- [ ] GREEN renderers produce the five specified artifacts.
- Verify: `uv run pytest tests/test_render.py -q`.
- Files: render tests and modules.

## Task 5: CLI behavior

- [ ] RED tests cover check/build/version and exit codes 0/1/2/3.
- [ ] GREEN CLI leaves no generated output on replay or input failure.
- Verify: `uv run pytest tests/test_cli.py -q`.
- Files: CLI tests/module and package entrypoints.

## Task 6: End-to-end examples

- [ ] Healthy, contradiction, and invalid examples traverse real code paths.
- [ ] Acceptance script verifies artifacts and expected failure exits.
- Verify: `uv run python examples/run_examples.py`.
- Files: examples and acceptance script.

## Task 7: Documentation

- [ ] README, guide, troubleshooting, security, contributing, changelog, ADR, and release notes match behavior.
- Verify: documented commands are exercised by the release gate.
- Files: Markdown documents only.

## Task 8: CI and packaging

- [ ] Full gate runs lint, format, strict types, >=90% branch coverage, build, audit, examples, archive inspection, clean wheel, and zipapp smoke.
- [ ] CI covers Windows/Python 3.11 and Linux/Python 3.14; tag workflow creates promised release assets.
- Verify: `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/release-gate.ps1`.
- Files: scripts, workflows, lockfile.

## Task 9: Quality review

- [ ] Correctness, simplicity, architecture, security, and performance review has no unresolved required findings.
- Verify: review record plus full gate after repairs.
- Files: review record and any required fixes.

## Task 10: Public release and notification

- [ ] Intended author only; clean worktree; public main/tag CI; annotated tag; non-draft release; all assets/checksums; anonymous clean install; public contributors verified.
- [ ] Gmail self-notice is sent only after every remote gate passes.
- Verify: public API/CLI evidence and Gmail sent response.
- Files: no uncommitted local changes.


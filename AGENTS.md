# CombTrail contributor instructions

## Goal

CombTrail replays a reviewed beekeeping frame history and proves frame/location consistency. It is an offline record-auditing tool, not animal-health guidance, a treatment recommender, or hive-monitoring hardware.

## Commands

- Install: `uv sync --frozen --extra dev`
- Focused test: `uv run pytest tests/<test_file>.py -q`
- Full test: `uv run pytest -p no:cacheprovider --basetemp .pytest-tmp --cov=combtrail --cov-branch --cov-fail-under=90`
- Lint: `uv run ruff check .`
- Format check: `uv run ruff format --check .`
- Types: `uv run mypy src tests`
- Release gate: `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/release-gate.ps1`

## Conventions

- Validate the complete JSON document once at the file boundary; internal replay code trusts typed dataclasses.
- New behavior starts with a failing test.
- Diagnostics have stable codes and deterministic ordering.
- Render user text with escaping in HTML, SVG, and CSV.
- Keep the model bounded and dependency-free at runtime.

## Boundaries

- Never infer bee health, disease, treatment, queen status, or biological timing.
- Never fetch remote data, execute scenario content, overwrite unrelated files, or emit partial build directories after blocking diagnostics.
- Do not add compatibility readers or a second schema source without an explicit migration requirement.
- Do not weaken resource limits, semantic checks, tests, or release gates to make a fixture pass.


# Specification: CombTrail 0.1.0

## Objective

CombTrail is an offline CLI that replays a beekeeper-reviewed frame history and proves that each frame occupies at most one declared slot, every move names the actual source, no event uses a retired frame, and the resulting layout is reproducible. The primary user is a small-apiary keeper or tool builder who labels frames and needs trustworthy split/combine/storage history.

Success means real healthy and failure fixtures exercise the same parser/replay path, a contradiction blocks artifact creation with an actionable diagnostic, and a clean history produces deterministic machine- and human-readable evidence.

## Assumptions

1. Users assign stable IDs to frames before recording movement.
2. Input timestamps are explicit RFC 3339 UTC values and event order is authoritative.
3. Review intervals are user policy; CombTrail does not choose them.
4. A hive is a set of named boxes with numbered slots; `storage` is a declared location with its own slots.
5. The user's broad autonomy instruction approves the product direction and implementation plan without an intermediate confirmation stop.

## Tech stack

- Python 3.11+ and the standard library at runtime.
- Hatchling for wheel/sdist builds.
- Pytest/pytest-cov, Ruff, mypy, pip-audit, and `build` as development-only quality tools.
- GitHub Actions on Windows and Linux.

## Public commands

```text
combtrail --version
combtrail check INPUT.json [--format text|json] [--at RFC3339]
combtrail build INPUT.json --out DIRECTORY [--at RFC3339]
```

Exit codes are stable: `0` clean/success, `1` structurally valid input with replay contradictions, `2` invalid command/input/I/O, and `3` an internal generated-artifact invariant failure.

`build` requires an absent or empty output directory. On exit 1 or 2 it leaves no generated files. It never removes unknown files.

## Input contract

The UTF-8 JSON root has exactly:

- `schema_version`: `"1.0"`.
- `apiary`: non-empty display name.
- `inspection_due_days`: integer 1..3650.
- `locations`: 1..100 locations, each with unique `id`, display `name`, `kind` (`hive` or `storage`), and 1..20 boxes. Each box has unique `id`, display `name`, and `slots` 1..20.
- `initial_frames`: 0..5,000 unique frames with `id`, optional `label`, and a unique location/box/slot.
- `events`: 0..50,000 events in strictly increasing `(at, id)` order.

Identifiers match `[A-Za-z0-9][A-Za-z0-9._-]{0,63}`. Strings are bounded. Unknown fields fail validation.

Event variants use `type` as a discriminator:

- `introduce`: `id`, `at`, `type`, `frame_id`, optional `label`, and `to`.
- `move`: `id`, `at`, `type`, `frame_id`, `from`, and `to`.
- `inspect`: `id`, `at`, `type`, `frame_id`, `at_location`, and optional bounded `note`.
- `retire`: `id`, `at`, `type`, `frame_id`, `from`, and optional bounded `reason`.

A position is `{ "location": ID, "box": ID, "slot": INTEGER }` with no extra fields.

## Replay semantics

- Initial positions must exist and be unique.
- `introduce` requires an unknown frame and an empty destination.
- `move` requires a known active frame at the exact `from` position and an empty distinct destination.
- `inspect` requires a known active frame at `at_location`; it updates that frame's last-inspected timestamp and retains the note in lineage.
- `retire` requires a known active frame at the exact `from` position; it frees the slot and permanently retires the frame.
- Events after `--at` are not replayed and do not appear in reports.
- Replay collects deterministic diagnostics instead of mutating through a contradictory event. Later events are evaluated against the last proven state, making each repair location explicit.
- A frame is due when it is active and either never inspected or the as-of date is at least `inspection_due_days` after its last inspection. This is a record-review flag, not animal-health advice.

## Artifacts

- `state.json`: schema/version, as-of time, current locations, active/retired frames, due flags, and replay counts.
- `lineage.csv`: one spreadsheet-safe row per initial state or replayed event.
- `checklist.csv`: active due frames and their current positions.
- `layout.svg`: accessible labelled hive/storage boxes and slots.
- `report.html`: self-contained escaped summary embedding the SVG and lineage/checklist tables.

Artifact ordering and JSON formatting are deterministic. HTML/SVG text is escaped; CSV fields beginning with spreadsheet formula prefixes are prefixed with an apostrophe.

## Project structure

```text
src/combtrail/       typed model, loader, replay engine, renderers, CLI
tests/               unit, integration, CLI, and artifact tests
examples/            healthy, contradictory, and invalid reviewed fixtures
docs/                research, idea, architecture decision, guide, release notes
scripts/             release gate and release-asset packaging
tasks/               implementation plan and checked task list
.github/workflows/   CI and tag release automation
```

## Code style

```python
def replay(history: History, as_of: datetime) -> ReplayResult:
    state = ReplayState.from_initial(history)
    for event in history.events:
        if event.at > as_of:
            break
        state.apply(event)
    return state.finish(as_of)
```

Use typed dataclasses, explicit discriminated event classes, short pure render helpers, 100-character lines, deterministic sorting, and no broad exception swallowing.

## Testing strategy

- Focused RED/GREEN tests for strict loading and each event invariant.
- Replay tests for introduction, moves, inspection, retirement, as-of cutoff, due calculations, and deterministic diagnostics.
- Artifact tests for escaping, CSV formula safety, deterministic output, blocked-build cleanup, and schema content.
- CLI integration tests for all exit-code classes and a clean installed-artifact smoke test.
- Full branch coverage threshold: at least 90%.

## Security model

Trust boundary: one local JSON file, CLI arguments, and output paths. Assets are user files and report integrity; there is no authentication, network, database, PII requirement, subprocess execution, or remote fetch.

Controls: 2 MiB input cap, collection/string bounds, strict keys/types, no scenario-driven paths or commands, escaped HTML/SVG, formula-safe CSV, empty-output requirement, and deterministic failures. Abuse tests cover oversized input, traversal-like identifiers, HTML text, formula text, and output-directory collisions.

## Boundaries

- Always: validate at input boundary, start behavior with a failing test, preserve source strings in JSON evidence, escape display formats, run the full release gate before release commits.
- Ask first: schema-breaking changes, runtime dependencies, health/treatment rules, network integration, or automatic history repair.
- Never: execute input, fetch remote data, infer biological facts, overwrite unrelated files, commit secrets, lower gates to pass, or claim professional/physical validation.

## Success criteria

1. Healthy example checks and builds five promised artifacts; contradictory and invalid examples fail with distinct exit codes and no build directory.
2. Tests cover every event and error class with at least 90% branch coverage; Ruff, formatting, strict mypy, build, dependency audit, archive inspection, and clean wheel/zipapp smoke tests pass.
3. README includes install, five-minute example, exact acceptance commands, boundaries, and a failure-to-fix table.
4. CI passes on Windows/Python 3.11 and Linux/Python 3.14.
5. Public `KanadeK/combtrail`, annotated `v0.1.0`, non-draft Release, downloadable artifacts/checksums, anonymous fresh install, and sole-contributor verification are confirmed before Gmail notification.

## Open questions

No blocking product question remains for 0.1.0. CSV import and interoperability adapters are explicitly deferred.


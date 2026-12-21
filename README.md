# CombTrail

[![CI](https://github.com/KanadeK/combtrail/actions/workflows/ci.yml/badge.svg)](https://github.com/KanadeK/combtrail/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/KanadeK/combtrail)](https://github.com/KanadeK/combtrail/releases)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB)](https://www.python.org/)
[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](LICENSE)

CombTrail is an offline audit compiler for labelled beekeeping frames. Give it a reviewed JSON event history and it proves where every frame is now, preserves accepted lineage, identifies records due for review, and refuses to build a report when the history contradicts itself.

It is deliberately not another hive dashboard. There is no account, server, sensor, image model, or hidden database. The JSON file is the source of truth and every report can be rebuilt from it.

## Why it exists

Frames move during splits, combines, storage, and replacement. Notes can say a frame moved without proving that the claimed source was its last known slot—or that the destination was actually free. CombTrail replays four explicit events (`introduce`, `move`, `inspect`, and `retire`) and applies each only when the prior state proves it is possible.

On a contradiction, the event is rejected, the last proven state remains authoritative, and the diagnostic names the record to repair.

## Five-minute run

Requirements: Python 3.11 or newer. The project has no runtime dependencies.

From a source checkout:

```console
git clone https://github.com/KanadeK/combtrail.git
cd combtrail
python -m pip install .
combtrail check examples/healthy-history.json --at 2026-01-20T09:00:00Z
combtrail build examples/healthy-history.json --at 2026-01-20T09:00:00Z --out evidence
```

The build creates exactly:

- `state.json` — current machine-readable state and replay counts.
- `lineage.csv` — accepted per-frame lineage, safe to open in spreadsheets.
- `checklist.csv` — active frames due under your declared review interval.
- `layout.svg` — accessible visual placement map.
- `report.html` — self-contained human-readable audit report.

Try the fail-closed path:

```console
combtrail check examples/contradictory-history.json
```

It returns exit code `1` and identifies `E-001` as a `SOURCE_MISMATCH`; `build` creates no evidence directory for that history.

## Commands

```text
combtrail --version
combtrail check INPUT.json [--format text|json] [--at RFC3339]
combtrail build INPUT.json --out DIRECTORY [--at RFC3339]
```

Without `--at`, replay ends at the final event timestamp. A history with no events uses `1970-01-01T00:00:00Z`, keeping repeated output deterministic. `build` accepts only an absent or empty output directory and never removes unknown files.

| Exit | Meaning |
| ---: | --- |
| `0` | Clean check or successful build |
| `1` | Structurally valid history contains replay contradictions |
| `2` | Invalid command, input, or output operation |
| `3` | CombTrail broke an internal artifact invariant |

## Small input example

```json
{
  "schema_version": "1.0",
  "apiary": "North Yard",
  "inspection_due_days": 14,
  "locations": [{
    "id": "HIVE-A",
    "name": "Hive A",
    "kind": "hive",
    "boxes": [{"id": "BROOD-A", "name": "Brood", "slots": 10}]
  }],
  "initial_frames": [{
    "id": "F-001",
    "label": "Blue 01",
    "position": {"location": "HIVE-A", "box": "BROOD-A", "slot": 1}
  }],
  "events": [{
    "id": "E-001",
    "at": "2026-01-01T09:00:00Z",
    "type": "inspect",
    "frame_id": "F-001",
    "at_location": {"location": "HIVE-A", "box": "BROOD-A", "slot": 1},
    "note": "Record reviewed"
  }]
}
```

The full schema, movement rules, and repair workflow are in the [user guide](docs/guide.md).

## Fix the record, not the symptom

| Diagnostic | What it proves | Repair |
| --- | --- | --- |
| `SOURCE_MISMATCH` | The event's source differs from the last accepted position | Correct the event or add the missing earlier move |
| `SLOT_OCCUPIED` | Another active frame already owns the destination | Correct the destination or record that frame's move first |
| `UNKNOWN_POSITION` | A location, box, or slot is not declared | Correct the position or declare the real topology |
| `UNKNOWN_FRAME` | The frame has no initial or introduce record | Add the missing `introduce` event |
| `FRAME_EXISTS` | An ID is being introduced twice | Keep one identity history; do not rename around the conflict |
| `RETIRED_FRAME` | An event tries to reuse a permanently retired frame | Correct the frame ID or the retirement record |

CombTrail never guesses a repair.

## Boundaries

- The review interval is user policy, not a biological recommendation.
- “Due” means due for record review; it is not a colony-health diagnosis.
- CombTrail does not infer comb age, disease, treatment, or management action.
- Structured JSON entry and stable physical labels are adoption requirements for v0.1.0.

See [research and differentiation](docs/research.md), [troubleshooting](docs/troubleshooting.md), [security policy](SECURITY.md), and [contributing](CONTRIBUTING.md).

## Development acceptance

```console
uv sync --frozen --extra dev
uv run python examples/run_examples.py
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/release-gate.ps1
```

The release gate runs tests with branch coverage, lint, formatting, strict typing, dependency audit, builds, archive inspection, and clean wheel/zipapp smoke tests.

## License

MIT. See [LICENSE](LICENSE).

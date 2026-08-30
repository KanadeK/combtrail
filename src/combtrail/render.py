"""Safe deterministic evidence renderers for successful replays."""

from __future__ import annotations

import csv
import io
import json
import shutil
import tempfile
from collections.abc import Sequence
from datetime import datetime
from html import escape
from pathlib import Path
from typing import Final

from . import __version__
from .model import Position
from .replay import LineageEntry, ReplayResult, format_position

ARTIFACT_NAMES: Final = (
    "state.json",
    "lineage.csv",
    "checklist.csv",
    "layout.svg",
    "report.html",
)
FORMULA_PREFIXES: Final = ("=", "+", "-", "@")


class ArtifactError(RuntimeError):
    """Raised when evidence cannot be rendered or placed safely."""


class ArtifactInvariantError(ArtifactError):
    """Raised when an internal renderer promise is broken."""


def _timestamp(value: datetime | None) -> str:
    if value is None:
        return ""
    return value.isoformat().replace("+00:00", "Z")


def _position_data(position: Position | None) -> dict[str, str | int] | None:
    if position is None:
        return None
    return {
        "location": position.location,
        "box": position.box,
        "slot": position.slot,
    }


def _safe_csv(value: str | int | None) -> str:
    if value is None:
        return ""
    text = str(value)
    if text.lstrip().startswith(FORMULA_PREFIXES):
        return "'" + text
    return text


def _csv_text(headers: tuple[str, ...], rows: Sequence[Sequence[str | int | None]]) -> str:
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(headers)
    writer.writerows(tuple(_safe_csv(value) for value in row) for row in rows)
    return output.getvalue()


def _state_json(result: ReplayResult) -> str:
    due_ids = set(result.due_frame_ids)
    occupant_by_position = {
        frame.position: frame.id
        for frame in result.frames
        if frame.status == "active" and frame.position is not None
    }
    document = {
        "apiary": result.history.apiary,
        "as_of": _timestamp(result.as_of),
        "counts": {
            "diagnostics": len(result.diagnostics),
            "events_applied": result.events_applied,
            "events_considered": result.events_considered,
            "frames": len(result.frames),
        },
        "frames": [
            {
                "due": frame.id in due_ids,
                "id": frame.id,
                "label": frame.label,
                "last_inspected": _timestamp(frame.last_inspected) or None,
                "last_note": frame.last_note,
                "position": _position_data(frame.position),
                "retired_at": _timestamp(frame.retired_at) or None,
                "status": frame.status,
            }
            for frame in result.frames
        ],
        "inspection_due_days": result.history.inspection_due_days,
        "locations": [
            {
                "boxes": [
                    {
                        "id": box.id,
                        "name": box.name,
                        "slots": [
                            {
                                "frame_id": occupant_by_position.get(
                                    Position(location.id, box.id, slot)
                                ),
                                "number": slot,
                            }
                            for slot in range(1, box.slots + 1)
                        ],
                    }
                    for box in location.boxes
                ],
                "id": location.id,
                "kind": location.kind,
                "name": location.name,
            }
            for location in result.history.locations
        ],
        "schema_version": result.history.schema_version,
        "tool": {"name": "combtrail", "version": __version__},
    }
    return json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def _lineage_csv(result: ReplayResult) -> str:
    labels = {frame.id: frame.label for frame in result.frames}
    rows = [
        (
            entry.event_id,
            _timestamp(entry.at),
            entry.frame_id,
            entry.action,
            format_position(entry.from_position) if entry.from_position else None,
            format_position(entry.to_position) if entry.to_position else None,
            labels.get(entry.frame_id),
            entry.note,
        )
        for entry in result.lineage
    ]
    return _csv_text(
        ("event_id", "at", "frame_id", "action", "from", "to", "label", "note"),
        rows,
    )


def _checklist_csv(result: ReplayResult) -> str:
    due_ids = set(result.due_frame_ids)
    rows = [
        (
            frame.id,
            frame.label,
            frame.position.location,
            frame.position.box,
            frame.position.slot,
            _timestamp(frame.last_inspected),
            _timestamp(result.as_of),
        )
        for frame in result.frames
        if frame.id in due_ids and frame.position is not None
    ]
    return _csv_text(
        (
            "frame_id",
            "label",
            "location",
            "box",
            "slot",
            "last_inspected",
            "due_as_of",
        ),
        rows,
    )


def _layout_svg(result: ReplayResult) -> str:
    frames_by_position = {
        frame.position: frame
        for frame in result.frames
        if frame.status == "active" and frame.position is not None
    }
    row_count = sum(len(location.boxes) for location in result.history.locations)
    height = 150 + row_count * 105
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="960" height="{height}" '
        'viewBox="0 0 960 {height}" role="img" '
        'aria-labelledby="layout-title layout-description">'.format(height=height),
        f'<title id="layout-title">CombTrail layout for {escape(result.history.apiary)}</title>',
        '<desc id="layout-description">Declared boxes and current proven frame positions.</desc>',
        "<style>text{font-family:system-ui,sans-serif;fill:#172019}.heading{font-size:24px;font-weight:700}"
        ".location{font-size:18px;font-weight:650}.box{fill:#f2eadb;stroke:#594b35;stroke-width:2}"
        ".slot{fill:#fffdf7;stroke:#8a7859}.occupied{fill:#d8edcf}.small{font-size:12px}</style>",
        f'<rect width="960" height="{height}" fill="#fbf8ef"/>',
        f'<text class="heading" x="30" y="42">{escape(result.history.apiary)}</text>',
        f'<text class="small" x="30" y="67">As of {escape(_timestamp(result.as_of))}</text>',
    ]
    y = 105
    for location in result.history.locations:
        lines.append(
            f'<text class="location" x="30" y="{y}">{escape(location.name)} '
            f"({escape(location.kind)})</text>"
        )
        y += 15
        for box in location.boxes:
            lines.append(f'<rect class="box" x="30" y="{y}" width="900" height="70" rx="8"/>')
            lines.append(
                f'<text class="small" x="44" y="{y + 20}">'
                f"{escape(box.name)} [{escape(box.id)}]</text>"
            )
            slot_width = min(110, 780 // box.slots)
            for slot in range(1, box.slots + 1):
                position = Position(location.id, box.id, slot)
                frame = frames_by_position.get(position)
                x = 145 + (slot - 1) * slot_width
                css_class = "slot occupied" if frame else "slot"
                lines.append(
                    f'<rect class="{css_class}" x="{x}" y="{y + 12}" '
                    f'width="{slot_width - 6}" height="44" rx="4" data-slot="{slot}"/>'
                )
                label = str(slot)
                if frame is not None:
                    label += f": {frame.id}"
                    if frame.label:
                        label += f" — {frame.label}"
                lines.append(f'<text class="small" x="{x + 7}" y="{y + 39}">{escape(label)}</text>')
            y += 85
        y += 5
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def _lineage_rows(entries: tuple[LineageEntry, ...]) -> str:
    return "".join(
        "<tr>"
        f"<td>{escape(entry.event_id)}</td>"
        f"<td>{escape(_timestamp(entry.at))}</td>"
        f"<td>{escape(entry.frame_id)}</td>"
        f"<td>{escape(entry.action)}</td>"
        f"<td>{escape(format_position(entry.from_position)) if entry.from_position else ''}</td>"
        f"<td>{escape(format_position(entry.to_position)) if entry.to_position else ''}</td>"
        f"<td>{escape(entry.note or '')}</td>"
        "</tr>"
        for entry in entries
    )


def _checklist_rows(result: ReplayResult) -> str:
    due_ids = set(result.due_frame_ids)
    return "".join(
        "<tr>"
        f"<td>{escape(frame.id)}</td>"
        f"<td>{escape(frame.label or '')}</td>"
        f"<td>{escape(format_position(frame.position))}</td>"
        f"<td>{escape(_timestamp(frame.last_inspected) or 'never')}</td>"
        "</tr>"
        for frame in result.frames
        if frame.id in due_ids and frame.position is not None
    )


def _report_html(result: ReplayResult, layout_svg: str) -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CombTrail report — {escape(result.history.apiary)}</title>
<style>
body{{max-width:1100px;margin:2rem auto;padding:0 1rem;
font:16px/1.5 system-ui,sans-serif;color:#172019;background:#fbf8ef}}
h1,h2{{line-height:1.2}}
.summary{{display:flex;gap:1rem;flex-wrap:wrap}}
.summary p{{padding:.7rem 1rem;background:#e7efdc;border-radius:.5rem}}
table{{width:100%;border-collapse:collapse;margin:1rem 0 2rem}}
th,td{{border:1px solid #b8ad98;padding:.45rem;text-align:left;vertical-align:top}}
th{{background:#ece3d2}}svg{{max-width:100%;height:auto;border:1px solid #b8ad98;background:white}}
</style>
</head>
<body>
<main>
<h1>CombTrail report: {escape(result.history.apiary)}</h1>
<div class="summary">
<p><strong>As of</strong><br>{escape(_timestamp(result.as_of))}</p>
<p><strong>Applied</strong><br>{result.events_applied} events</p>
<p><strong>Due for record review</strong><br>{len(result.due_frame_ids)} frames</p>
</div>
<p>This report audits recorded frame placement.
It does not diagnose colony health or recommend treatment.</p>
<h2>Current layout</h2>
{layout_svg}
<h2>Due review checklist</h2>
<table><thead><tr><th>Frame</th><th>Label</th><th>Position</th>
<th>Last inspected</th></tr></thead>
<tbody>{_checklist_rows(result)}</tbody></table>
<h2>Accepted lineage</h2>
<table><thead><tr><th>Event</th><th>At</th><th>Frame</th><th>Action</th>
<th>From</th><th>To</th><th>Note</th></tr></thead>
<tbody>{_lineage_rows(result.lineage)}</tbody></table>
</main>
</body>
</html>
"""


def render_artifacts(result: ReplayResult) -> dict[str, str]:
    """Render the five promised artifacts entirely in memory."""

    if result.diagnostics:
        raise ArtifactError("replay has contradictions; artifacts were not rendered")
    layout = _layout_svg(result)
    artifacts = {
        "state.json": _state_json(result),
        "lineage.csv": _lineage_csv(result),
        "checklist.csv": _checklist_csv(result),
        "layout.svg": layout,
        "report.html": _report_html(result, layout),
    }
    if tuple(artifacts) != ARTIFACT_NAMES or any(not content for content in artifacts.values()):
        raise ArtifactInvariantError("generated artifact invariant failed")
    return artifacts


def write_artifacts(result: ReplayResult, output: Path) -> tuple[Path, ...]:
    """Write one complete evidence directory without overwriting user files."""

    artifacts = render_artifacts(result)
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        raise ArtifactError("output directory must be absent or empty")
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary: Path | None = None
    try:
        temporary = Path(tempfile.mkdtemp(prefix=f".{output.name}-", dir=output.parent))
        for name, content in artifacts.items():
            (temporary / name).write_text(content, encoding="utf-8", newline="\n")
        if output.exists():
            output.rmdir()
        temporary.replace(output)
    except OSError as error:
        if temporary is not None and temporary.exists():
            shutil.rmtree(temporary)
        raise ArtifactError(f"cannot write artifact directory: {error}") from error
    return tuple(output / name for name in ARTIFACT_NAMES)

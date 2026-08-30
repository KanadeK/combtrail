# CombTrail user guide

## 1. Model the physical topology

A location is either a `hive` or `storage`. Each location contains named boxes, and each box declares a slot count. A position always names all three parts:

```json
{"location": "HIVE-A", "box": "BROOD-A", "slot": 4}
```

IDs must match `[A-Za-z0-9][A-Za-z0-9._-]{0,63}`. Names and labels are display text; IDs are the stable references used by events.

## 2. Record the starting state

`initial_frames` is the last trusted snapshot before the event history begins. Each item has a unique frame ID, an optional label, and one declared position. Two frames cannot own the same slot.

If there is no trusted snapshot, use an empty list and introduce each known frame with an event.

## 3. Append ordered events

Events must be in strictly increasing `(at, id)` order. Timestamps are RFC 3339 UTC values ending in `Z`.

### Introduce

Creates a new frame identity in an empty declared position.

```json
{
  "id": "E-010",
  "at": "2026-01-10T09:00:00Z",
  "type": "introduce",
  "frame_id": "F-010",
  "label": "Green 10",
  "to": {"location": "HIVE-A", "box": "BROOD-A", "slot": 4}
}
```

### Move

Requires the frame's exact last proven source, a different destination, and an empty declared destination slot.

```json
{
  "id": "E-011",
  "at": "2026-01-11T09:00:00Z",
  "type": "move",
  "frame_id": "F-010",
  "from": {"location": "HIVE-A", "box": "BROOD-A", "slot": 4},
  "to": {"location": "STORE", "box": "RACK-1", "slot": 2}
}
```

### Inspect

Requires the exact current position. It updates the last-inspected timestamp and preserves the optional note in lineage.

```json
{
  "id": "E-012",
  "at": "2026-01-12T09:00:00Z",
  "type": "inspect",
  "frame_id": "F-010",
  "at_location": {"location": "STORE", "box": "RACK-1", "slot": 2},
  "note": "Storage record reviewed"
}
```

### Retire

Requires the exact current position, frees that slot, and permanently retires the frame ID.

```json
{
  "id": "E-013",
  "at": "2026-01-13T09:00:00Z",
  "type": "retire",
  "frame_id": "F-010",
  "from": {"location": "STORE", "box": "RACK-1", "slot": 2},
  "reason": "Removed from service"
}
```

## 4. Check before building

```console
combtrail check history.json
combtrail check history.json --format json
combtrail check history.json --at 2026-01-31T12:00:00Z
```

The JSON format is intended for scripts and integrations. A contradiction is reported with the exact event ID, frame ID, stable diagnostic code, and evidence. The rejected event does not mutate state; later events are checked against the last accepted state.

## 5. Build evidence

```console
combtrail build history.json --at 2026-01-31T12:00:00Z --out evidence
```

`evidence` must be absent or empty. CombTrail renders all five artifacts in memory, writes them to a temporary sibling directory, then places the complete directory. It refuses to overwrite existing files.

All artifact order and formatting are deterministic for the same input and cutoff. HTML and SVG display text is escaped. CSV cells beginning with `=`, `+`, `-`, or `@` are prefixed with an apostrophe before writing.

## Due-review semantics

An active frame is due when it has never been inspected or when the as-of calendar date is at least `inspection_due_days` after its last accepted inspection. Retired frames are never due.

This is only a records workflow. Choose the interval yourself; CombTrail does not select or interpret a beekeeping policy.

## Limits

- Input file: 2 MiB maximum.
- Locations: 100 maximum.
- Boxes per location: 20 maximum.
- Slots per box: 20 maximum.
- Initial frames: 5,000 maximum.
- Events: 50,000 maximum.
- IDs: 64 ASCII letters, digits, dots, underscores, or hyphens.

Unknown fields and wrong types fail immediately. No event can execute a command, select an output filename, or fetch remote content.

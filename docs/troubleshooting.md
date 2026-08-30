# Troubleshooting

## `SOURCE_MISMATCH`

The event's source is not the frame's last accepted position. Read the diagnostic's claimed and proven positions. Correct the event if it was entered incorrectly; otherwise add the real missing move before it. Do not change a frame ID merely to silence the error.

## `SLOT_OCCUPIED`

Another active frame already owns the destination. Move or retire that frame first if the physical history supports it, or correct the destination.

## `UNKNOWN_POSITION`

The location, box, or slot does not exist in `locations`. Check spelling and slot bounds. Add topology only when it represents a real box; do not create a fake slot as a workaround.

## `UNKNOWN_FRAME`, `FRAME_EXISTS`, or `UNPLACED_FRAME`

- `UNKNOWN_FRAME`: add the missing initial or `introduce` record.
- `FRAME_EXISTS`: remove the duplicate introduction and keep a single identity history.
- `UNPLACED_FRAME`: repair the invalid or colliding initial position first.

## `RETIRED_FRAME`

Retirement is permanent for an ID. Correct a mistaken retirement or use the real different frame ID. CombTrail does not revive identities automatically.

## `input is not valid JSON`

Use a JSON-aware editor and start at the reported line and column. JSON requires double-quoted keys and strings and does not allow trailing commas.

## `events must be strictly ordered`

Sort by timestamp first and event ID second. Timestamps must end in `Z`; local offsets are intentionally rejected so histories have one time basis.

## `output directory must be absent or empty`

Choose a new directory or move your existing files elsewhere. CombTrail will not merge with or delete an existing evidence bundle.

## A build returned 1 but left no report

That is the intended fail-closed behavior. Run `combtrail check INPUT.json --format json`, repair the source history, and build again. Reports are evidence of a contradiction-free replay, not partial best-effort output.

## The due list does not match a management recommendation

`inspection_due_days` is your records policy. CombTrail does not encode biological timing, health guidance, local regulation, or treatment advice.

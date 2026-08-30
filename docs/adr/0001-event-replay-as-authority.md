# ADR 0001: Event replay is the only state authority

- Status: accepted
- Date: 2026-08-30

## Context

Frame location is easy to duplicate across a dashboard, current-state file, and movement log. Once those copies disagree, a tool must guess which one is true. That would undermine the audit job CombTrail is intended to perform.

## Decision

The versioned input history is the only authority. Current layout, frame status, last inspection, due-review state, lineage, and every report are derived by deterministic replay.

Each event carries enough evidence to prove its transition. A contradictory event emits a diagnostic and does not mutate state. Later events are evaluated against the last proven state. The tool never writes repairs back into the history.

Artifact creation is all-or-nothing and allowed only for a replay with no diagnostics. The five output files are views over one `ReplayResult`, not independent state stores.

## Consequences

- Repeated builds from the same history and cutoff are reproducible.
- Integrations can consume JSON/CSV without becoming another authority.
- Users must keep stable frame IDs and explicit events.
- Correcting a contradiction requires editing the source record; there is no automatic repair or compatibility path around it.
- A future schema change requires an explicit migration design and deletion condition for any old authority path.

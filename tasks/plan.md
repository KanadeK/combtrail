# Implementation plan: CombTrail 0.1.0

## Overview

Build the smallest complete offline path from strict reviewed history to proven replay state and deterministic evidence, then package and publish exactly that path.

## Architecture decisions

- One JSON document is the only source of truth; no database, cache, fallback reader, or inferred state.
- Dataclass event variants cross the validation boundary; replay and renderers do not revalidate.
- Replay owns all frame/location invariants; renderers consume only a clean `ReplayResult`.
- A contradiction blocks `build` rather than generating a plausible partial layout.

## Dependency graph

```text
contract/spec
  -> strict typed loader
    -> replay state machine
      -> deterministic artifact model
        -> JSON/CSV/SVG/HTML renderers
          -> CLI and package entrypoint
            -> CI/release assets/public release
```

## Task list

### Phase 1: Contract and replay

- [ ] Task 1: Initialize repository, contract, examples, and strict loader tests.
- [ ] Task 2: Implement typed loader until focused tests pass.
- [ ] Task 3: Add failing replay tests, then implement event replay and due state.

### Checkpoint: core proof

- [ ] Healthy history reaches the expected state.
- [ ] Contradictory histories return stable ordered diagnostics.

### Phase 2: Outputs and CLI

- [ ] Task 4: Add failing renderer tests, then produce deterministic safe artifacts.
- [ ] Task 5: Add failing CLI tests, then implement `check`, `build`, exit codes, and blocked-build behavior.
- [ ] Task 6: Add real examples and an end-to-end acceptance script.

### Checkpoint: user flow

- [ ] One documented command builds five inspectable artifacts.
- [ ] Contradictory and invalid fixtures demonstrate separate repair paths.

### Phase 3: Engineering and release

- [ ] Task 7: Complete README, guide, troubleshooting, security, contributing, changelog, and ADR.
- [ ] Task 8: Add cross-platform CI, release workflow, release packaging, and full local gate.
- [ ] Task 9: Review all five quality axes; repair required findings and rerun changed gates.
- [ ] Task 10: Commit, create public repository, verify CI, tag/release/assets/install/contributors, then email the owner.

### Checkpoint: complete

- [ ] Every SPEC success criterion has current evidence.
- [ ] Local and remote release states match exactly.

## Risks and mitigations

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Structured entry is too burdensome | Medium | Ship clear examples and keep schema narrow; do not invent a UI before field feedback |
| A late contradiction causes misleading downstream state | High | Do not mutate state through a failed event; block build and name the event |
| HTML/SVG/CSV turns notes into active content | High | Escape markup and neutralize spreadsheet formula prefixes at render boundaries |
| Auth prevents remote closure | High | Finish local gates first; verify network identity and try the documented exact-scope GitHub routes before declaring a blocker |
| Scope expands into bee-health advice | High | Keep review interval user-supplied and repeat the non-diagnostic boundary in output/docs |

## Open questions

None blocking for 0.1.0.


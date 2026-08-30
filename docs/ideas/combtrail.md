# CombTrail

## Problem statement

How might we help a small-apiary beekeeper prove where every labelled hive frame went across inspections, splits, combines, storage, and retirement without moving their records into a cloud service?

## Recommended direction

Build a local command-line compiler for a reviewed JSON history. It replays explicit `introduce`, `move`, `inspect`, and `retire` events against declared hive boxes and slots. A successful replay produces a current layout, per-frame lineage, and a review checklist based only on the keeper's declared interval. A contradiction blocks the build and names the exact event and repair.

This is narrower than a hive-management app. The missing job is not note entry; it is state consistency after frames move between colonies. A versionable input and deterministic report make that job inspectable and suitable for backups, associations, research handoffs, and integrations.

## Key assumptions to validate

- [x] Keepers do move frames and ask for frame-level tracking. Community requests explicitly mention recording what frames moved and when.
- [x] Existing open-source projects primarily provide hive/inspection management or sensor monitoring; sampled searches did not find a frame-lineage consistency compiler.
- [ ] Labelled frame IDs are practical enough for real apiaries. The release must describe this as an adoption assumption, not a confirmed universal workflow.

## MVP scope

- Versioned, bounded JSON input with hive topology, optional initial frames, user policy, and ordered events.
- Deterministic replay with source-location, destination-slot, duplicate-ID, timestamp, retirement, and as-of checks.
- `check` and `build` commands with stable exit codes and text/JSON diagnostics.
- `state.json`, `lineage.csv`, `checklist.csv`, `layout.svg`, and self-contained `report.html`.
- Healthy, contradictory, and invalid examples plus automated tests, CI, wheel/sdist/zipapp packaging, and a public v0.1.0 release.

## Not doing (and why)

- Health diagnosis or treatment advice — requires biological evidence and professional validation outside this product.
- Image recognition, QR printing, sensors, accounts, sync, or a data-entry dashboard — obscures the consistency engine and overlaps existing platforms.
- Automatic repair of contradictory histories — guessing would destroy provenance; the keeper must correct the named source event.
- Biological aging rules for comb — policy varies; v0.1 only applies an explicit user-supplied inspection interval.

## Open questions

- Whether users prefer CSV event entry over JSON after the core model is proven.
- Whether associations need a future interchange profile for existing hive-management exports.


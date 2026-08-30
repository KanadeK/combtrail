# Research and differentiation snapshot

Research date: 2026-08-30.

## Demand evidence

- A beekeeper sharing an open-source hive tool received a concrete request for a frame tracker that records what moved and when: <https://www.reddit.com/r/Beekeeping/comments/1pqpon9/sharing_a_free_beekeeping_tools_hub_ive_been/>.
- Another open-source tool discussion describes yard checklists and hive-specific exceptions as a real workflow: <https://www.reddit.com/r/Beekeeping/comments/1q6lomy/free_opensource_hive_management_tool_would_love/>.
- Inspection-record discussions show both the value and burden of frame-level notes: <https://www.reddit.com/r/Beekeeping/comments/16hmdlw/how_i_keep_inspection_records/>.

## Representative adjacent projects

| Project | Primary job | Boundary from CombTrail |
| --- | --- | --- |
| [Hive-Pal](https://docs.hivepal.app/) | Self-hosted hive and inspection management | Broad application; CombTrail is a portable replay/consistency engine for identified frames |
| [Hiveeyes](https://www.hiveeyes.org/) | Open sensor and telemetry toolkit | Hardware/time-series monitoring, not manual frame identity and movement consistency |
| [Gratheon](https://gratheon.com/) | Image-backed colony and frame observation | Visual monitoring platform; CombTrail consumes explicit reviewed events and performs no recognition |
| [Hivemunk](https://hivemunk.com/) | Commercial voice-first apiary management with frame-level data | Full hosted workflow; CombTrail is offline, versionable, deterministic, and narrowly fail-closed |

## Bounded repository/name search

Multiple searches covered `beekeeping frame inventory`, `apiary frame movement`, `frame tracker hive`, `frame lineage`, exact `CombTrail`, and PyPI name variants. Results surfaced monitoring hardware, hive-management apps, bee video trackers, and an unrelated interactive-video project named FrameTrail. No exact `CombTrail` name conflict or highly isomorphic open-source frame-lineage auditor was found in the sampled results.

This is a bounded dated scan, not a claim of global uniqueness. The strongest differentiation is the authoritative event replay: each labelled frame has one state and one location, contradictions block compilation, and reports remain derivable from the same source history.

## Adoption thesis

The project can attract attention because it demonstrates a concrete physical-world invariant with a visual output, has no account or server, and offers an integration-friendly schema. Stars and views cannot be guaranteed; the largest risk is the effort of labelling frames and maintaining structured events.


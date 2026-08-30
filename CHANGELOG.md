# Changelog

All notable changes follow [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and semantic versioning.

## [0.1.0] - 2026-08-30

### Added

- Strict bounded JSON schema for declared locations, initial frame positions, and ordered events.
- Deterministic replay of `introduce`, `move`, `inspect`, and `retire` events.
- Actionable contradictions that preserve the last proven state.
- Text and JSON `check` output with stable process exit codes.
- Transactional `build` output containing state JSON, two safe CSV files, accessible SVG, and a self-contained HTML report.
- Healthy, contradictory, and invalid end-to-end examples.
- Windows/Python 3.11 and Linux/Python 3.14 continuous integration and release packaging.

[0.1.0]: https://github.com/KanadeK/combtrail/releases/tag/v0.1.0

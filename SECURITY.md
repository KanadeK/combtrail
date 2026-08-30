# Security policy

## Supported version

Security fixes are provided for the latest published release.

## Reporting a vulnerability

Please use GitHub's private vulnerability reporting for this repository. Do not open a public issue with an unpatched exploit or sensitive local data. Include the affected version, operating system, minimal input, observed result, and expected boundary.

## Security model

CombTrail processes one local UTF-8 JSON file and writes a fixed set of local evidence files. It has no runtime dependencies, authentication, network calls, database, templating engine, plugin execution, or subprocess invocation.

The external boundaries are the input file, command arguments, and output path. Controls include strict fields and types, bounded input and collections, safe IDs, UTC timestamps, HTML/SVG escaping, spreadsheet-formula neutralization, and an absent-or-empty transactional output directory.

Scenario data never controls output filenames or commands. A replay contradiction blocks all artifact creation. CombTrail does not attempt to sanitize or recover malformed histories into a guessed state.

The generated HTML is self-contained and contains no script. As with any local report, review the source and release provenance before opening files obtained from another person.

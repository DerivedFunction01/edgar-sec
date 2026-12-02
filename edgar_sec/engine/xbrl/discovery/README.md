# discovery

Layer 3 engine helpers for XBRL linkbase classification and statement placement, consumed by the filing parser, storage, and the client catalog.

## Purpose

Two helpers remain in this package. `discovery.py` is the pure classifier that identifies XBRL linkbases and data files from filing index entries (`LinkbaseType`, `classify_linkbase`); the filing parser and storage classify through it. `placement_slices.py` derives statement placement slices from presentation-arc roots and tokenizes fact concepts; the client catalog consumes it.

## Contracts

- **Pure classification**: Linkbase classification is a pure transformation over parsed index entries — no I/O, no network.
- **Downward imports only**: This package imports from `domain`, `infra`, and `foundation` and from sibling engine packages; nothing here imports `pipelines`, `apps`, or `tools`.
- **Engine helpers only**: Evaluation and generation machinery does not live here; tools import these helpers downward, never the reverse.

## Deliberate gaps

- **Cohort acquisition and mining live in tools**: Fetching cohort linkbases (`acquisition`, `fetcher`) is `tools/xbrl_discovery`; mining fixture and relation evidence (`fixture_miner`, `relation_miner`) is `tools/xbrl_eval`. They consume this package's helpers from the tools plane.

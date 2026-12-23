# filing_catalog — Phase 2: zero-network catalog materialization and target planning

Turns a finalized Phase 1 snapshot dataset into an immutable filing catalog and
then into immutable, content-addressed **target plans** that Phase 2.5 consumes.
It performs no network I/O at all: it is not a fetcher, and nothing in it
constructs an HTTP client.

## Purpose

Phase 2 is the first *downstream consumer* of a Phase 1 artifact and the first
zero-network pipeline: read the published Phase 1 snapshot, unnest its nested
`filings` arrays into flat document targets, and publish a selectable work order
for a future acquisition phase.

Planning scopes with genuinely different jobs:

- **Deterministic** (`plan --scope deterministic`, the default) — a fast,
  rule-based slice filtered by forms, document suffixes, a date selection,
  and an optional per-form row limit or global accession limit, producing the base locator projection. The date
  selection narrows which rows are *eligible*; this scope deliberately refuses
  to reason about eras or cohort balance.
- **Policy** (`plan --scope policy`) — the selection engine against a declared
  quota profile, producing the policy locator projection plus a reserve pool.
  The only scope that stratifies: era bands and a form-by-era allocation.
- **Seed** (`seed` scope) — an accession-seeded plan built directly from a
  metadata-sync snapshot's submissions when no catalog is published, in the
  deterministic bundle layout with the same form, suffix, date, and limit
  filters; its identity names the seed and the source snapshot, never a
  catalog that does not exist.

Status: **Complete.**

The zero-network property is proved, not asserted:
`tests/test_network_isolation.py` walks the import graph by AST from every module
of this package and asserts none reaches `edgar_sec.infra.sec_http`. A grep would
miss a re-export, an alias import, and a function-local import; all three are real
ways a network dependency creeps in.

## Contracts

**Guarantees to callers**

- **Zero network, proved structurally.** No module here imports
  `edgar_sec.infra.sec_http` or constructs a `SecHttpClient`.
- **Accession key index.** `filing_targets` declares `accession` as an index
  key; materialization builds the `filing_targets_key_index_accession`
  relation into the same snapshot manifest (one index part per target part),
  and its row and byte counts are recorded in the snapshot metadata under
  `key_index`. Batch accession resolution goes through the DAG key index
  (`RemoteCatalogRoot.resolve_key` remotely) instead of streaming parts.
- **`materialize` refuses rather than repairs.** It rejects a transient source path,
  a source column list that does not match the submissions schema exactly, an
  existing snapshot directory, and source parts that share a CIK. A Phase 1 schema
  change fails loudly instead of producing a silently truncated catalog, and an
  explicit `--artifacts` root cannot silently destroy published state.
- **`materialize` writes one target shard per source part.** For a checkpoint,
  occurrence dedup is per shard and keyed on `source_cik`, so parts sharing a CIK
  are refused rather than repaired. For a delta source — one whose handoff names
  a parent snapshot already in the catalog — each shard instead excludes the
  parent's occurrences, so the child's shards hold only what the parent lacks.
  Peak memory is set by the densest single part rather than by the cohort.
- **Target shards are not globally sorted, and the manifest says so.** Each shard
  is ordered by the projection key; shards follow Phase 1 source-part order, whose
  CIK ranges overlap. `sort_order: "source_part_order"` is recorded so a consumer
  cannot read one shard's ordering as a dataset-wide guarantee.
- **Publication is atomic and never partially visible.** A catalog is staged under
  the transient tree and published with a single `os.replace`; staging is removed on
  any failure.
- **Only the durable tree advances `current`.** With an explicit artifacts root the
  snapshot directory is still written atomically but the pointer is not moved, so a
  scratch directory can be planned from without disturbing published state.
- **Durable publication is CAS-backed.** A durable `materialize` stages the catalog and
  compares-and-swaps the target branch pointer under the shared publication lock
  (`--branch`, default `main`; `--expected-branch-tip` pins the branch tip expected at
  commit). A stale tip leaves the pointer unchanged. Scratch materialization (an explicit
  artifacts root) writes the snapshot but never moves the pointer.
- **`plan --catalog` selects input; it does not publish a catalog.** It is a read
  selector over published catalog snapshots (an id or `current`) for `plan` use.
  Source identity, inferred lineage, and scratch roots are governed by
  `materialize`, whose durable path advances the DAG catalog pointer.
- **Plan identity is a function of the request.** The same catalog and the same
  filters always resolve to the same published bundle, and an exact rerun reuses it
  instead of forking a new one. A directory that exists but describes a different
  request, is incomplete, or no longer matches its recorded selection fingerprint is
  a `PlanConflictError`, never a rewrite.
- **Plan fingerprints have one domain contract.** The pipeline streams and sorts locator keys from Parquet; `domain.plan.fingerprint` hashes those keys with plan identity while preserving the published digest bytes.
- **A plan bundle is complete when it matches its recorded manifest.** That requires
  every required file, the seed sidecar for a policy plan, and a match between the
  on-disk partition set and the one recorded in `plan.json`, so a legitimately empty
  plan remains complete while a bundle that lost a shard is rejected. Plans at the
  target-plan schema version declared in `domain.filing_catalog.schemas` also
  verify each selected target part's row count, byte size, and SHA-256.
- **A zero-row plan is still structurally complete and reusable.** The `targets/`
  directory and `locator_groups.parquet` are always written.
- **Cohort inputs are content-bound and fail closed.** Deterministic `--cohort`
  planning semi-joins target `source_cik` values to the cohort's integer CIKs, and
  includes the resolved cohort id and dataset digest in plan identity. Policy
  `--seed-cohort` uses its dataset rows instead of the configured seed CSV and
  fingerprints both the normalized seeds and cohort provenance. Missing, unreadable,
  count-inconsistent, or digest-mismatched cohort datasets fail planning; an empty
  deterministic cohort selects zero targets.
- **Policy plans consume immutable, pre-published family indexes.** The active index
  must belong to the active SEC universe, match the current rule fingerprint, and
  pass dataset digest and Parquet schema checks. Its id participates in plan identity;
  planning never builds or refreshes the taxonomy.
- **One row per document locator.** Grouping is on `document_locator_key` alone,
  with representative columns chosen by a total order, so the representative is
  deterministic even when co-filers share a locator.
- **Form filters are exact allowlists.** A form is selected only when it is named
  verbatim, so an amendment variant such as `10-K/A` is selected by listing it
  explicitly; `--forms 10-K` never reaches `10-K/A`.
- **Exhibit-like classification is filename-only.** `primary_exhibit_like` applies the
  statutory exhibit filename grammar to `primary_document`; it does not infer that a
  link is valid or inspect child links from an index page. Missing primary names are false.
- **Accession limits preserve accession groups.** `--limit` remains a per-form target-row
  cap. `--accession-limit` is a mutually exclusive global cap on distinct accessions and
  publishes all matching co-filer rows for each selected accession, so target-row count
  can exceed the accession cap. Accessions are considered in ascending accession order.
  `--min-exhibit-like N` reserves at least N qualifying accessions within that cap, then
  fills remaining capacity. It can also assert a minimum
  over an uncapped cohort, but cannot be combined with per-form `--limit`; infeasible
  deterministic minimums refuse publication.
- **Policy exhibit coverage is opt-in.** A `primary_exhibit_like=true` floor counts
  distinct accessions and consumes the existing locator-based policy budget. Policy
  floors retain their best-effort behavior and report any shortfall.
- **The date filter is one selection, not separate bounds.** Per-field date flags are
  a `TypeError` at the signature: the selection is one union over `report_date`.
- **Expansion retains 100% of the parent, and checks compatibility first.** The
  child's selection runs with the parent's keys as `parent_active_keys`, so they are
  in the exclusion set before any candidate pool is drawn; a mismatched scope,
  catalog, corpus, form set, seed set, schema version, or selection fingerprint fails
  before selection rather than after an expensive feature build.
- **`status` reads the DAG database only.** It never opens a Parquet payload, never
  materializes a catalog, and never contacts the network, so it stays cheap enough
  for a menu loop. The one Parquet reader is `auto_policy`, a separate command-time
  derivation.
- **Identifiers are validated as path segments.** `safe_identifier` rejects any
  character outside `[A-Za-z0-9_.-]`, so a caller-supplied catalog id can never
  escape the tree it is resolved against.
- **Progress goes to stderr, result to stdout.** `_emit_progress` writes to
  `sys.stderr` so `... | jq` works; mixing a human-readable trace into stdout would
  corrupt the payload.
- **Resource limits are not parameters.** `materialize` accepts no `threads`,
  `memory_limit`, or batch size: `connect()` derives resource limits from the
  cgroup-aware `derive_resources()`, and the source part is the unit of work. Heap is
  reclaimed between the profile and target passes and between target shards.

**Obligations callers place on this package**

- Publish a Phase 1 snapshot before materializing. With no explicit source, the
  Phase 1 `current` pointer resolves the dataset and `CatalogError` is raised if
  nothing is published.
- Treat a published catalog or plan bundle as permanent. To change one, remove it
  deliberately; the code will not do it for you and will not repair it in place.
- Do not expect a `run` command. There is none: nothing in this phase performs
  network work, so Phase 1's resumable-chunk lifecycle has no analogue here.
- For `plan --scope policy`, supply exactly one of `--policy PATH` or
  `--auto-policy`. A policy plan built from an assumed quota profile would be
  indistinguishable from a deliberate one in the published `plan.json`.
- Publish the official universe and its family index before policy planning. Use the
  cohort pipeline's family-index command; planning refuses missing, stale, or corrupt
  indexes rather than building them on demand.
- Cohort records and datasets must be available under the same `--artifacts` root
  used for planning. Use `--cohort` only with deterministic scope and
  `--seed-cohort` only with policy scope; seed cohorts replace, rather than merge
  with, policy-configured seed CSV rows.
- Do not widen `plan()` with policy-only parameters. `selection_policy_path`,
  `seed_cik_path`, `parent_plan_dir`, and `target_units` are absent from that
  signature by design; they reappear with the policy scope and with expansion.
- Do not treat a shortfall as a failure of a fresh plan. A fresh policy plan
  publishes whatever the corpus could supply, reporting the shortfall in
  `underfilled_floors`. Only an *expansion* is refused for failing to reach
  `target_units`.

## Command surface

<!-- AUTOGEN:COMMANDS:START -->
| Subcommand | Description | Arguments |
| :--- | :--- | :--- |
| `dag` | Snapshot DAG operations | `[--root]`, `[--json]` |
| `expand` | scale a policy plan while retaining every parent locator | `--parent-plan`, `--target-units`, `[--artifacts]` |
| `materialize` | build a catalog snapshot from a Phase 1 snapshot | `[--source]`, `[--source-snapshot]`, `[--source-artifacts]`, `[--artifacts]`, `[--branch]` |
| `plan` | publish a deterministic or policy-driven target plan | `--catalog`, `[--scope]`, `[--policy]`, `[--auto-policy]`, `[--cohort]`, `[--seed-cohort]`, `[--artifacts]`, `[--forms]`, `[--suffixes]`, `[--dates]`, `[--limit]`, `[--accession-limit]`, `[--min-exhibit-like]`, `[--xbrl-only]` |
| `status` | report published catalogs and plans from the DAG catalog | `[--artifacts]` |
<!-- AUTOGEN:COMMANDS:END -->

### Usage examples

```bash
# Materialize a catalog from a Phase 1 snapshot
python run.py filing-catalog materialize --source-snapshot 2024-01-15T120000Z

# Plan a deterministic target list
python run.py filing-catalog plan --catalog --scope deterministic --forms 10-K --dates 2023-01-01..2023-12-31 --limit 100

# Cap the global accession count while ensuring exhibit-like primary coverage
python run.py filing-catalog plan --catalog --scope deterministic --accession-limit 100 --min-exhibit-like 10

# Plan a policy-driven target list
python run.py filing-catalog plan --catalog --scope policy --auto-policy --seed-cohort curated

# Expand a policy plan to meet target units
python run.py filing-catalog expand --parent-plan plan-2024-01-15 --target-units 500

# View current catalog state
python run.py filing-catalog status
```

### `materialize`

`resolve_source` picks the Phase 1 dataset by an explicit Parquet path, an explicit
snapshot id, or the `current` pointer. Snapshot ids resolve only through the Phase 1
DAG catalog; relation order and digests come from its SQLite records, not folder scans.

`catalog_id` is the Phase 1 `snapshot_id` when the handoff supplies one, otherwise a
digest over the source dataset's identity and this package's schema versions.

For the exact `primaryDocument` names `0000.txt`, `0000.htm`, `0001.txt`, and
`0001.htm`, `build_archive_url()` qualifies the submissions child as
`<hyphenated-accession>-<primaryDocument>`; for example, `0001.htm` becomes
`0000899681-00-000405-0001.htm`. The submissions builder retains the
`primary_document_stub:<name>` fallback reason, while the SQL fallback applies the
same exact-name qualification and retains the primary-document stub classification
rather than treating the name as a missing-primary bundle path. This is locator
construction, not evidence authorizing retrieval; planning leaves catalog-only
placeholder targets unresolved without inventory sequence and bundle evidence. It
does not rewrite secondary-document hrefs from an index.

The catalog is built one source part at a time, and each part's occurrences are
written to its own `filing_targets/part-NNNNN.parquet`. The DAG node records output
relations, schema versions, form counts, and source provenance in SQLite. Staging is
published before the durable DAG record is advanced; no JSON snapshot sidecar is
written or used to classify snapshot folders. When the source is a metadata
delta, the node is published as kind `delta` with a parent ref to the base
catalog, its profiles are the base and delta profiles unioned with newer rows
superseding by `fetched_at`, and readers compose the full target set through DAG
lineage rather than from the child's shards alone.

Sharding bounds peak memory to the densest single part instead of the whole cohort,
and it adds one precondition: because occurrence dedup is per shard, source parts
sharing a CIK are refused rather than repaired.

### `plan` and `plan_policy`

Both derive a `request` dict, hash it to a `plan_id`, ask `reuse_existing_plan`
whether the bundle is already published (raising on a conflict), and only then
enter `staged_plan_bundle`.

An optional deterministic cohort is resolved from the cohort catalog under the
planning artifacts root. Its stored relative path is resolved by `CohortPaths`, its
dataset digest and catalog row counts are checked, and a bound semi-join compares
`try_cast(source_cik AS BIGINT)` with `try_cast(cik_padded AS BIGINT)`. Policy seed
cohorts follow the same input checks; their `cik_padded` rows become `SeedFiler`
records with `seed_group="cohort"`, cohort-name coverage tags, and cohort provenance
notes. Both cohort id and dataset digest enter the request before its identity is
computed. Omitting these flags retains the existing unfiltered and configured-seed
behavior.

The deterministic scope discovers the available forms *after* applying the form,
suffix, and date filters, writes one `targets/form=<FORM>/data.parquet` per form
ordered by document locator, and applies `--limit` within each form partition. The
mutually exclusive `--accession-limit` selects distinct accessions globally and keeps
all matching target rows for a selected accession. `--min-exhibit-like` gives
exhibit-like accessions priority within that cap, or validates an uncapped cohort.
`primary_exhibit_like` is derived from `primary_document` using the statutory exhibit
filename grammar; the already-constructed `archive_url` is unchanged. Both scopes
always write `locator_groups.parquet`. The policy scope builds a feature snapshot over the
catalog's target and profile files, runs the quota selector, loads the selected and
reserve keys into temp tables, and writes the policy locator projection and the
reserve pool. Both write `plan.json` and `selection_report.json`, stamping
  `plan_fingerprint` from the locator groups the bundle actually holds.

Policy authors opt into exhibit-like coverage with a floor on
`primary_exhibit_like=true`. That floor counts distinct accessions, while the policy's
overall `base_content_units` budget continues to count unique locators; any floor
shortfall remains visible in `underfilled_floors`.

**Composites with primary_exhibit_like:** A policy can declare composite strata that
require a minimum number of locators satisfying specific filter combinations. The
`primary_exhibit_like` dimension is supported in composite filters, enabling
requirements like "at least 20 amendment filings with exhibit-like primary documents."
To add composites to a policy corpus:

```json
{
  "composites": [
    {
      "filters": {
        "form": "10-K/A",
        "primary_exhibit_like": true
      },
      "min": 20
    }
  ]
}
```

The feasibility checker counts locators (not accessions) in the composite stratum;
if the count falls short of `min`, the feasibility report marks it infeasible.
Composites are processed after floors in selection, drawing from locators not yet
assigned.

The deterministic scope's date selection is a *date selection* over `report_date`:
`--dates` takes one comma-separated union of absolute intervals and recurring
calendar periods. The grammar, its canonical form, and its persisted
representation live in `domain.filing_catalog.filters`; both the CLI and the wizard
go through that one parser. Consequences worth knowing:

- The **normalized** clauses, not the caller's spelling, enter the request, so two
  spellings of one selection resolve to one published plan rather than forking
  near-duplicate bundles.
- An empty selection is no date predicate at all and keeps rows whose
  `report_date` is unreadable; a nonempty one cannot place such a row and excludes
  it. Form discovery runs the date predicate too, so a form excluded only by date
  publishes no partition rather than an empty one.
- The filter runs on a parsed `DATE` column the planner projects once into a
  `catalog_dated` view, so the predicate does not re-parse `report_date` per
  reference. Partitions project `TARGET_COLUMNS` by name rather than taking that
  view's shape — selecting it would publish a column no consumer declared.

### What a policy plan publishes

A policy's **date selection** uses the same grammar `--dates` uses, over
`report_date`, and is enforced by the selection engine rather than applied to the
published rows afterwards. The engine's stage order, its per-stage guarantees, and
the era-band, seed-manifest, and determinism contracts it owns are in
`engine/selection/README.md`. What the planner in this package adds:

- **Era bands are resolved before the request is hashed and written into
  `plan.json`.** An empty `era_bands` list means *derived*, not unstratified: the
  planner resolves bands from the report years the policy's own forms and date
  selection can reach, so no band is empty by construction. A selection matching no
  dated row falls back to the catalog's own year range rather than a synthetic one.
  Because the published plan embeds its *resolved* policy, expansion compares a
  derived-band draft against those bands leniently, so editing strata produces a new
  root plan rather than an expansion.
- **`form_era_allocation`** records each cell's starting count, cap-eligible capacity,
  equalized final target, selected count, and shortfall, plus the unallocated global
  budget and candidates excluded by the classification cap. Earlier policy selections
  are retained when calculating the cell targets.
- **`inventory_feasibility`** reports, per declared floor and composite, how many
  locators the corpus held against how many the policy asked for. It is advisory and
  cannot fail a fresh plan: a shortfall is still reported in `underfilled_floors` and
  the plan publishes. Each known reason for declining to check is reported as
  `checked: false`; an unexpected error still propagates, because a snapshot that
  cannot be read is a broken run rather than a shortfall.
- **`seed_filers.csv`** is the normalized seed set, loaded once before anything
  consumes it, so a plan cannot disagree with itself about which registrants are
  mandatory. Its fingerprint participates in the plan identity. Expansion reads the
  set from the **parent's published sidecar**, not the configured CSV, so a child
  reproduces its parent's selection even if the original file has moved, been
  edited, or been deleted.

### `expand`

Expansion gates run in order: the parent's scope is checked before anything else;
`selection_policy` must be embedded in the parent's `plan.json`; the schema and
fingerprint gate re-runs; `target_units` below the parent's selected locator count
is a contraction and is refused; the child policy derives from the **parent's
embedded policy** rather than the caller's draft, so the child inherits the era
bands the parent was stratified under and reuses its feature snapshot; and a child
whose `unique_locators_count` falls short of `target_units` publishes nothing.

Lineage keys are written last, as a rewrite of an already-published `plan.json`,
because lineage is a function of the selection the plan just recorded. That rewrite
is atomic and only ever gains keys, and it carries the stamped `plan_fingerprint`
with it.

## Artifact layout

<!-- AUTOGEN:PATHS:START -->
```text
{artifacts_root}/
├── filing_catalog/  # Root of the published catalog dataset.
│   ├── plans/  # Root of published target-plan bundles.
│   │   └── {plan_id}/  # Directory holding one immutable target-plan bundle.
│   │       └── seed_filers.csv  # The plan's normalized seed sidecar, published with a policy plan.
│   ├── policies/  # Root of published selection policies.
│   └── snapshots/  # Root of published catalog snapshot directories, and of the pointer.
│       ├── {catalog_id}/  # Directory holding one immutable catalog snapshot.
│       │   ├── filing_targets/  # Directory holding the sharded filing-target dataset.
│       │   └── company_profiles.parquet  # Deduplicated registrant profile dataset for one snapshot.
│       └── catalog.sqlite  # SQLite DAG catalog database for published catalog snapshots.
└── transient/
    └── filing_catalog/
        └── {catalog_id}/  # Staging directory for one catalog, never published.
```
<!-- AUTOGEN:PATHS:END -->

## Deliberate gaps

- **`locator_groups.parquet` does not scale past a mid-sized plan.** Known defect,
  not a design choice. Planning a full-corpus catalog fails with
  `OutOfMemoryException` at the locator copy, identically with and without a date
  selection. The determinism the grouping buys — a representative chosen by a total
  order rather than by scan order — is worth keeping; the untried remedy is narrowing
  the aggregate to colliding keys, which changes the collapse rule's implementation
  but not its output, and needs equality tests against the current query first. Until
  then, a large deterministic plan must be narrowed with `--forms`, `--dates`, or
  `--limit`.
- **Selection feature snapshots are catalogued, but are not filing catalogs.**
  They are published as DAG nodes on `features/<hash>` branches in the same
  snapshots root; loading one requires its DAG registration. They carry no
  `filing_targets` relation, so catalog discovery surfaces them with zero targets
  and no form counts rather than as selectable catalogs.
- **Target shards are not globally sorted, and no consumer can make them so
  without a full re-sort.** Restoring a dataset total order would mean one sort
  over the whole occurrence set, which is the memory ceiling this layout exists to
  avoid; `plan` imposes its own order per form partition instead.
- **No chunk workers, no resume, no partial progress.** There is nothing to fetch
  here. If fetching is ever needed, it must be a new pipeline rather than a `run`
  command added here.
- **The wizard cannot target a non-default artifacts root.** The registered
  `artifacts.root` setting is the single authority.
- **`selection_report.json` is an audit artifact.** No production machine reads it or
  the feasibility prediction inside it; they exist for a human reviewing a run.
- **Selection identity and payload integrity are separate.** `plan_fingerprint`
  covers selected locator keys; the current target-plan schema (declared in
  `domain.filing_catalog.schemas`) adds `target_parts` digests for the selected
  occurrence Parquet files. Other sidecars remain governed by their own
  schema and validation contracts.
- **A fresh policy plan tolerates an underfilled quota; an expansion does not.**
  A first plan reflects a corpus; an expansion is a promise the caller made.
- **A deterministic plan cannot be expanded.** It is a slice, not a selection, so
  there is nothing to extend.
- **Catalog references accept an id or `current`, not a path.** A snapshot outside
  the configured artifacts root requires pointing the root at its parent.
- **No cross-plan lineage traversal.** `plan.json` records `parent_plan_id`, so the
  link is present, but resolving a multi-generation chain means reading the parents
  yourself.
- **No snapshot, plan, or policy deletion command.** Nothing here prunes the catalog
  tree; immutability is enforced by refusing, and pruning is a manual act.

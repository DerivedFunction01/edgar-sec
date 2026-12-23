# document_acquisition

Layer 4 pipeline contract foundation for accession-document acquisition.

## Purpose

Projects published target plans into bounded work orders and owns append-only run state and fixture evidence. Each resumable run acquires eligible targets and then processes acquired targets under the same run lock; review and snapshot publication remain separate.

The CLI implements project, status, combined run/process, fixture/review, snapshot
publication, and snapshot-query tracks. The fixture/review console follows the shared
review menu: create and fill discovered fixtures, switch the active plan with `s`, and
generate parser reviews from captured selected bodies. Fixture fill fetches directly from
the pinned plan and does not require an acquisition run.

The package also carries a Feed-archives source leg: per-day SEC Feed tarballs are
stored and inventoried into a published relation the planning machinery consumes,
without acquiring any payload.

## Contracts

- **Pinned selection policy**: Catalog-direct selection is exactly `submitted_primary` or `exact_form_with_lazy_index`; acquisition cannot replace or upgrade it.
- **Snapshot key indexes**: Snapshot publication builds DAG key indexes for the keys its specs declare (the entity key on most relations, `accession` foremost) into the same manifest; the payload relations carry none, since their content hash is already their bounds and lookup key.
- **Ephemeral run intents are run-scoped**: A run may carry non-primary target intents; the runner then fetches each filing's index page through the transport, enumerates the intents against it inside the run's worker pool, and acquires the matches. Resolutions live only in the run's state store (`ephemeral_targets`) and die with the run; no plan, manifest, or inventory record is created for them, and the complete-submission bundle is never fetched to obtain them.
- **Pinned retrieval mode**: acquisition executes the source and sequence selected by planning.
  It does not compare advertised sizes, group targets into a shared bundle fetch,
  or fall back from an ordinary failed direct request to the accession bundle.
  planning treats only the exact observed primary filenames `0000.txt`, `0000.htm`,
  `0001.txt`, and `0001.htm` as placeholder signals, independent of form/date;
  nested paths and arbitrary suffix matches are excluded. It selects the bundle route
  only with an observed positive sequence and pinned bundle URL. Catalog-only
  exceptions are pinned by planning, not decided here: a `0001.*` placeholder primary
  is a constructed accession-numbered `direct_url`, and a primary target with no
  usable primary is a constructed `bundle_sequence` at sequence 1 (filing year 2000
  or later, exact-form lazy families only) or a `bundle_scan` (before 2000).
  Accession-qualifying a catalog child URL is
  not retrieval authorization; acquisition executes only the mode pinned by planning.
- **Distinct evidence**: Processing role, requested type, expected statutory type, index designation, physical sequence, and observed body type remain separate facts.
- **Role-sensitive operations**: Form-specific XML renderers are primary-only; exhibits may use generic text where their route supports it. Unsupported rendered operations do not replace the independent raw result.
- **Finite response limit**: Acquisition runs and fixture body capture resolve `acquisition.max_response_bytes` through the shared settings registry; no unbounded sentinel is accepted.
- **Plan-driven fixture capture**: Fixture fill validates the pinned bundle and fetches its selected parser inputs directly; the interactive console requires explicit live-network consent.
- **Lazy-index evidence**: Exact-form lazy selection fetches and caches the accession index in the fixture only when no inventory entry pins the selected document. Repeated targets for that accession reuse the cached page.
- **Catalog-direct and bundle identity**: Candidate primary document screening is owned by `engine.document.screening`. With the exact-form selector, candidate bodies are screened across SGML `<TYPE>`, filename, exhibit headers, and registered family structure markers; mismatch or unverifiable identity triggers lazy-index recovery.
- **Bundle scan (pre-2000)**: A `bundle_scan` target fetches its pinned complete-submission bundle once and selects the one sub-document whose SGML `<TYPE>` matches the filing form (alias-normalized, non-text documents excluded) via streaming extraction; no index page is fetched, because pre-2000 indexes carry no further selection evidence. Exactly one match is acquired, multiple matches are `ambiguous`, and no match is `required_missing` (or `not_filed` when the target is optional). The outcome is recorded as a `sgml_bundle_scan` target-slot resolution (no initial sequence, no index attempt; the resolution schema version is owned by `run_state/evidence.py`) with result `selected_in_bundle` on success.
- **Unresolved primary recovery**: If exact-form recovery cannot select or verify a primary, the candidate remains available for raw and supported generic text operations, while specialized XML is suppressed.
- **Processing boundary**: Engine owns candidate screening and resolves operation capability/handler pins from path facts; pipeline code owns source selection, the pinned operation contract, and staged outputs. SGML child filenames use content routes even when their names contain slashes.
- **Transient ownership**: Acquired bodies remain under the shared transient root. Receipt-based cleanup is implemented in `snapshot/cleanup.py`: it removes a run's staging tree only when the publication receipt verifies against the snapshot DAG, or on explicit discard, and refuses a locked run.
- **Payload boundary**: Snapshot payloads use separate binary and text Parquet relations; this package does not introduce an external CAS or durable payload directory.
- **Feed archives are an inventory source, not an acquisition path**: `feed ingest --start --end` enumerates the stated range's per-day `.nc.tar.gz` units from the Feed directory listing, stores each in the shared bulk-archive store under source id `feed_archives`, and streams its SGML bundles into `feed_inventory` records (accession, CIK, form, filing date, bundle identity, archive SHA as lineage). Nothing enters the document store; payloads enter acquisition snapshots only through pinned plans over the published inventory.
- **Feed inventory is streamed, never materialized**: Tarballs are read in stream mode one bundle at a time and only a bounded header segment of each bundle is parsed; a day's tarball is never held whole in memory and never extracted to disk outside the store.
- **Feed publication is branch-isolated and delta-only**: The `feed_inventory` relation publishes on the dedicated `feed_archives` DAG branch in the existing snapshots root through the anti-join publish, so re-publishing known bundles is a no-op and run-publication lineage on `main` is untouched; the existing snapshot query and status machinery consumes the relation unchanged.
- **Feed ingest resumes by content identity**: A day is skipped only when it is both in the store by its source URL and its archive SHA is already in the published inventory, so a crash between store-put and publish re-inventories from the stored bytes with no network fetch, and a fully ingested day is never re-fetched.
- **Feed tarballs follow bulk-store default retention**: Stored tarballs prune to the newest per-source retention like every bulk source; the DAG-published inventory is the durable record, and a pruned day re-downloads on demand because the surface is static.

## Deliberate gaps

- **Family screening evidence**: Lazy-index recovery is enabled for report forms, ownership forms (3/4/5), Form 144, and Schedules 13D/13G. Structural markers are conservative gates, not a representative issuer/time holdout; broader confidence and false-positive assessment remain deferred.
- **Parser-body fixtures**: The fixture store (whose schema version is declared in `fixture_store/schema.py`) stores selected parser inputs and any lazy-index page used to resolve them. Failed targets are reported but their failed request history is not retained.
- **Bounded production processing**: Derived operations run through the populated default handler registry; a target whose family or route has no registered handler fails closed for that operation, while raw identity remains available without materializing the body.
- **Fixture review boundary**: `review generate` verifies each body digest and runs the current raw/text/XML handlers offline. It writes versioned diagnostic records and handler outputs, not results.
- **Offline review analysis**: `review analyze` validates manifest, per-case artifact, and label sidecar digests before summarizing operation outcomes and label errors. `review holdout` requires an explicit issuer/time partition. Neither command fetches SEC data or mutates acquisition runs.
- **Frozen holdout partition**: `review holdout` requires a versioned JSON spec with an explicit accession century, training cutoff, non-overlapping holdout year range, and sorted issuer CIK roster. The report rejects repeated selected-body digests; near-duplicate review is not performed.
- **Large-run publication memory**: The publisher and snapshot reader are implemented, but publication currently materializes run data before writing. Production-scale use remains unverified until publication ingestion is bounded.
- **Diagnostic exhibit review only**: Eligible planned-exhibit TEXT results can carry a version-pinned, non-authoritative opening-view assessment into result and review artifacts. `review label` writes immutable human-label sidecars; `review analyze` reports per-form/family counts. This does not establish accuracy, enable a production transform, or activate a family.
- **No representative holdout**: `review holdout` requires a frozen issuer/time partition and independent labels. Current evidence has no representative labeled corpus; the report marks near-duplicate review as not performed and cannot approve family activation.
- **No cost-based selection or bundle grouping**: Child, complete-submission, and
  Catalog-reported sizes remain distinct evidence and do not select transport. A
  size-aware direct-versus-bundle optimizer and multi-target bundle reuse are
  deferred.
- **No authorized XBRL ZIP execution or asset filtering**: A constructed ZIP
  candidate is not authorization to fetch/unzip it. Availability and selection of
  assets inside a complete-submission text file also lack a policy.
- **No Feed payload leg**: The Feed-archives leg publishes inventory only; turning
  an inventoried bundle into an acquired payload still requires a pinned plan, and
  the firehose never becomes an unpinned acquisition path.

## Command surface

<!-- AUTOGEN:COMMANDS:START -->
| Subcommand | Description | Arguments |
| :--- | :--- | :--- |
| `feed` | Feed-archives source leg | — |
| `fixture` | manage parser-body fixtures | — |
| `project` | project a published target plan | `--plan-id`, `[--artifacts]`, `[--json]` |
| `publish` | publish a completed run to the snapshot DAG | `--run-id`, `[--branch]`, `[--expected-branch-tip]`, `[--allow-errors]`, `[--artifacts]`, `[--json]` |
| `review` | generate, label, and evaluate offline review runs | — |
| `run` | acquire pending target bodies | `--run-id`, `[--retry-failures]`, `[--retain-response-evidence]`, `[--workers]`, `[--max-response-bytes]`, `[--confirm-stale-lock]`, `[--artifacts]`, `[--json]` |
| `snapshot` | inspect snapshot status | — |
| `status` | inspect resumable acquisition runs | `[--run-id]`, `[--target-id]`, `[--artifacts]`, `[--json]` |
<!-- AUTOGEN:COMMANDS:END -->

### Usage examples

```bash
python run.py acquisition --help
python run.py acquisition project --help
python run.py acquisition run --help
python run.py acquisition fixture create --fixture local-review --plan-id PLAN_ID
python run.py acquisition fixture fill --fixture local-review --allow-network --limit 100
python run.py acquisition fixture list --fixture local-review
python run.py acquisition review generate --fixture local-review
python run.py acquisition review compare --base ./review-runs/run-BASE --new ./review-runs/run-NEW
python run.py acquisition review analyze --run ./review-runs/run-NEW
python run.py acquisition review label --artifact ./review-runs/run-NEW/cases/CASE/processing-review.json --outcome positive --observed-kind exhibit --observed-authority reg_s_k_item_601 --observed-code 3.1 --annotator-id REVIEWER --annotated-at-utc 2026-10-13T20:00:00Z --evidence-ref normalized-text:chars-0-43
python run.py acquisition review holdout --run ./review-runs/run-NEW --spec ./holdout-spec.json
python run.py acquisition publish --run-id RUN_ID --branch main
python run.py acquisition snapshot status --branch main
python run.py acquisition snapshot query --relation source_assets --branch main
python run.py acquisition feed ingest --start 2026-11-02 --end 2026-11-06
python run.py acquisition snapshot query --relation feed_inventory --branch feed_archives
```

## Artifact layout

<!-- AUTOGEN:PATHS:START -->
```text
{artifacts_root}/
├── bulk_archives/
├── document_acquisition/
│   ├── fixtures/
│   │   └── {fixture_id}/
│   │       ├── fixture.sqlite
│   │       └── manifest.json
│   ├── review-runs/
│   └── snapshots/
│       ├── {snapshot_id}/
│       ├── .publication.lock
│       └── catalog.sqlite
├── document_planning/
│   └── plans/
│       └── {plan_id}/
├── runtime/
└── transient/
    └── document_acquisition/
        ├── feed_archives/
        └── {run_id}/
            ├── handoff/
            │   └── receipts/
            │       └── {target_id}/
            │           └── {selected_sha256}.json
            ├── staging/
            ├── work_order/
            ├── cancelled.json
            ├── publication_receipt.json
            ├── run.lock
            ├── run_manifest.json
            └── state.sqlite
```
<!-- AUTOGEN:PATHS:END -->

The run reports acquisition and processing outcomes together. Fixture fill instead
fetches parser inputs from the validated pinned plan, stores them in SQLite, and caches
lazy-index pages when needed. Review generation verifies those bodies and executes the
current parser handlers offline; review generation, comparison, and analysis make no
HTTP requests or publish artifacts.

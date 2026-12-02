# Viewer API — what it should serve

Status: spec for the viewer API rescope. Owner direction: the UI is dropped and disabled by default until a rebuild is commissioned; this spec covers the API only.
Scope: `edgar_sec/apps/viewer` — layer 5, a read-only consumer of published artifacts. The API fetches nothing, transforms nothing, and writes nothing; nothing in this spec changes that.

## Findings first

- The API's loader set predates the snapshot system. Of the publishers that now write to the artifacts root, five publish in the shared DAG snapshot shape and only two of those have loaders; the rest of the artifact universe is file-tree-only or invisible.
- The DAG shape is already one shape: every DAG publisher keeps `<dataset root>/snapshots/catalog.sqlite` plus one directory per snapshot whose relations are Parquet parts, and every snapshot is described by the same manifest (`infra/storage/dag/manifest.py`: `snapshot_id`, kind `delta`/`checkpoint`, parents, `relations` → part descriptors with path, row count, byte size, sha256, min/max, plus free `metadata`; `manifest_sha256` is the revision). `DAGCatalog` (`infra/storage/dag/catalog.py`) is the single reader, and the two existing DAG loaders already build on it.
- The per-family residue is small and enumerable: where a family's snapshots root lives (its pipeline's Paths class), what each relation is called as a dataset kind, and two verification/layout details (§ Loader contract). Everything else — listing, revision, part resolution, digest — is the catalog's.

## Census — the artifact universe as it stands

Verified against each pipeline's paths/catalog modules. "Visible" means listed by `GET /api/datasets` as a dataset; "tree-only" means reachable through `/api/tree` and the per-file reads but carrying no dataset semantics (no revision, no part union).

| Product | Publisher | On-disk shape | Visible today? |
| :--- | :--- | :--- | :--- |
| Metadata submissions snapshots | `pipelines/metadata_sync` | DAG catalog at `metadata/snapshots/`; relations `submissions`, `cik_index` | **Yes** — kinds `metadata_snapshot`, `metadata_cik_index` |
| Company-facts snapshots | `pipelines/metadata_sync` (facts) | DAG catalog at `metadata/facts/snapshots/`; relations `company_facts`, `fact_members`, `fact_archives`, published as flat `{snapshot_id}/{relation}.parquet` parts | No — tree-only |
| Series/class snapshots | `pipelines/metadata_sync` (reference) | DAG catalog at `metadata/series_class/snapshots/`; relations `series_class_tickered`, `series_class_sources` | No — tree-only |
| Filing catalog snapshots | `pipelines/filing_catalog` | DAG catalog; relations `company_profiles`, `filing_targets` | **Yes** — kinds `catalog_profiles`, `catalog_targets` |
| Document snapshots | `pipelines/document_acquisition` | DAG catalog at `document_acquisition/snapshots/`; 19 relations (`accession_ciks`, `source_assets`, `acquisition_slots`, `slot_types`, `logical_documents`, `target_results`, `target_slot_selections`, `acquisition_attempts`, `source_payloads`, `operation_results`, `operation_attempts`, `representations`, `representation_inputs`, `payload_index`, `binary_payloads`, `text_payloads`, `document_sections`, `document_notes`, `feed_inventory`) | No — invisible as datasets; payload parts browse as plain files |
| Feed ledger snapshots | `pipelines/feeds` | DAG catalog at `feeds/snapshots/`; one relation per snapshot carried as `feed_events.parquet` | No — tree-only |
| Dataset index snapshots (bulk vintages) | `pipelines/datasets` | DAG catalog at `datasets/snapshots/`; relations `dataset_vintages`, `dataset_vintage_tables`, `bdc_population` | No — tree-only |
| Live DuckDB stores | `metadata_sync` facts + series/class, `pipelines/datasets`, XBRL corpus index (`infra/storage/corpus_index`) | Single `.duckdb` files: `companyfacts.duckdb`, `series_class.duckdb`, `datasets.duckdb`, corpus index | Tree-only — a database node with table children; not datasets, and the console refuses them |
| SQLite stores (incl. fixture stores) | several; fixtures via `foundation/runtime/fixtures.py` | `.sqlite`/`.db` files anywhere under the root | **Yes** — kind `sqlite_table`, one record per table |
| Transient runs | `metadata_sync`, `filing_catalog` | Chunk files under `transient/<dataset>/runs/<run_id>/` | **Yes** — per-run chunk/union records, stat-composite revisions |
| Transient runs of other pipelines | `document_acquisition`, `datasets`, others | Run dirs with their own layouts (`state.sqlite`, work orders, staging) | Tree-only |
| Review runs | review system (`infra/storage/review`), used by `document_acquisition`, `xbrl_review` | `review-runs/<dataset>/run-*/` directories: `manifest.json`, `summary.json`, `cases/`, patches, diff manifests — JSON/text, not relations | Tree-only |
| Fixtures | `foundation/runtime/fixtures.py`, per dataset | `fixtures/<dataset>/<fixture_id>/`: `manifest.json` + a storage file (sqlite/DuckDB) | Tree-only, except a fixture's sqlite storage rides the sqlite loader |
| Published plans | `document_planning`, `metadata_sync` | One directory per plan under the pipeline's plans root (target parts + plan manifest) | Tree-only |
| Text search index | `pipelines/text_search` over `infra/storage/text_index` | Plain Parquet relation files under the `text_search` index root, keyed by payload sha256 | Tree-only — plain files |
| Bulk archives | shared store (`bulk_archives/`) | Zip archives, transport containers for the vintages that land as snapshots | Not listed (binary, unknown suffix class) |
| Plain published files | any pipeline | Parquet/CSV/JSONL/text files outside every catalog | Tree-only — per-file schema/stats/rows/text/blob |

## Target served surface

### Datasets

The API serves as **datasets** — with `manifest_sha256` as the revision and the relation's parts as the browsable union — every relation of every snapshot in every registered DAG catalog (§ Loader contract), plus the two non-DAG dataset kinds that already work:

- **DAG snapshot relations** (new scope in **bold**): metadata `submissions`, `cik_index`; **facts `company_facts`, `fact_members`, `fact_archives`**; **series/class `series_class_tickered`, `series_class_sources`**; filing catalog `company_profiles`, `filing_targets`; **all 19 document-acquisition relations**; **feeds ledger events**; **datasets index relations**.
- **SQLite tables** — unchanged: one dataset per table of every sqlite store under the root.
- **Transient run chunks/unions** — unchanged, for the two datasets whose run layout is a plain chunk directory (`metadata`, `filing_catalog`).

Dataset kind naming: `<phase>:<relation>` is the wire kind's basis — the existing kinds (`metadata_snapshot`, `catalog_profiles`, …) are grandfathered as aliases of their (phase, relation) pairs so existing ids do not churn; new families take kind = relation name under their phase. `ArtifactSummary`'s and `TreeEntry`'s field names remain the binding wire contract, unchanged.

### What stays file-tree-only, and why

- **Live DuckDB stores** — the mutable heads of stores whose *published* form is the DAG snapshot above; the snapshot is the browsable truth, and a listing-time ATTACH of every store is a cost the listing path should not carry. (Open question 2 offers the alternative.)
- **Review runs and fixtures** — case artifacts (JSON manifests, summaries, per-case files), not relations; the tree and text reads already serve them. (Open question 1.)
- **Published plans** — operator inputs to runs, one directory per plan; the tree serves them, and nothing consumes a plan as a relation.
- **Text search index files** — plain Parquet relations with no catalog and no revision; per-file reads serve them. If the index ever publishes through a catalog it enters the dataset surface by registration, not by a new loader.
- **Bulk archives** — transport containers; their contents enter as dataset index snapshots. Listing archive members is a different product (open question 3).
- **Other pipelines' transient runs** — layouts are per-pipeline state (state databases, work orders), not chunk directories; grouping them is per-layout work, not a loader registration (open question 6).

### Routes

Unchanged in shape; the UI rows are the disposition § UI states:

| Route | Serves |
| :--- | :--- |
| `GET /api/health` | liveness |
| `GET /api/datasets` | every dataset above, combined, sorted as today |
| `GET /api/tree` | lazy physical tree with virtual dataset nodes mixed in, as today |
| `GET /api/files/{id}/text` | bounded byte-range text |
| `GET /api/datasets/{id}/schema` · `/stats` · `/rows` | DESCRIBE; opt-in column stats; bounded paged rows (sort/filter validated against the reported schema, as today) |
| `GET /api/datasets/{id}/blob` | full payload for blob-bearing parts (document payloads decompress, as today for files) |
| `POST /api/datasets/{id}/sql` | the SQL console (§ SQL console) |
| `GET /` | service identity JSON (§ UI disposition) — no UI is served |

All standing contracts survive untouched: opaque base64 ids resolved against the artifacts root with escape refused; connections only from `infra.storage.duckdb.connect` with its budgets; reads bounded by page and payload caps; discovery re-run per request, uncached; a loader or snapshot that fails is logged and skipped, never shown with wrong contents, and never hides healthy datasets.

## Loader contract

**Recommendation: one generic DAG-catalog loader over a registry of dataset sources.** A source registration is data, not code:

- `phase` — the wire phase (`metadata`, `facts`, `series_class`, `filing_catalog`, `document_acquisition`, `feeds`, `datasets`);
- a root resolver — the owning pipeline's Paths property that yields its `snapshots_root` (a known path per pipeline, never a naming-convention guess; the viewer's README contract stands);
- an optional relation→kind alias map — only where a grandfathered kind name exists; unmapped relations take kind = relation name.

The loader opens each registered root's `DAGCatalog` read-only, and for every snapshot emits one dataset per relation: revision = `manifest_sha256`, parts resolved per source (the catalog's `resolve_relation` by default; a registered part-resolver hook where the family carries one), run/phase metadata from the manifest's `metadata` where the family records it. A root with no catalog yet contributes nothing. Registering a future DAG publisher is adding a registry row and a fixture, not a loader.

Two family details the generic form must absorb, both verified in source:

- **Digest verification is the catalog's default.** `DAGCatalog.resolve_relation` verifies each part against its declared digest unless told otherwise, so the default part resolver already refuses a tampered relation rather than serving it. Two sources still register a part-resolver hook, for their descriptor base (next bullet): metadata's hook is `metadata_sync`'s own `resolve_snapshot_parts`, which carries the family's verification in its own terms; the document source's hook is the registry's snapshot-dir resolver. Verification is uniform across families — the hook exists for bases and family resolvers, not because the default lacks the check.
- **Descriptor bases differ by family; the base is a registry property.** Facts, series/class, filing-catalog, feeds, and datasets descriptors are snapshots-root-relative and resolve through the catalog default. Metadata and document descriptors are snapshot-dir-relative: metadata through its own resolver, documents through the snapshot-dir resolver hook (`resolve_relation(..., relative_to=<snapshots_root>/<snapshot_id>)`). Part *layout* within those bases is descriptor-carried — flat files (`{snapshot_id}/{relation}.parquet`) for the flat families, the relation-dir layout for documents — so the loader never constructs a part path itself, but it must know each family's base.

**Rejected alternative: keep per-family loaders** (the current growth path — one loader function, its tests, and a viewer change per family). Rejected because the census is its cost made visible: five DAG publishers exist in the shared shape and three-plus have no loader, not because their shapes differ but because nobody wrote the per-family code; each future publisher would repeat the omission. The generic form's risk — a family whose manifest semantics genuinely diverge — is handled by the resolver hook above and by registration being opt-in per source, not by pre-writing five loaders.

The non-DAG loaders (sqlite, transient) stay as they are: their shapes are not the catalog shape and forcing them into the registry would bend the contract.

## SQL console

Scope follows the dataset surface, guards unchanged:

- **Queryable**: any dataset whose parts resolve to DuckDB-readable relations under the existing one-dataset scope — all Parquet part unions (which is every DAG dataset, including the newly surfaced families), CSV/JSONL files, and sqlite tables via `sqlite_scan`, exactly as today.
- **Refused, as today**: native DuckDB sources (an ATTACH makes the whole file addressable by name and breaks the one-table scope); write attempts and table functions (400). The row and payload caps (`MAX_SQL_ROWS`, `MAX_PAYLOAD_BYTES`) and interruptibility are unchanged.
- Payload relations (`binary_payloads`, `text_payloads`) are Parquet and therefore queryable as relations; the *filing text* inside them is a `/blob` read, not a console result — the console returns rows, it does not decompress payloads.

## UI disposition

Specified here; executed by the plan.

- **The server is API-only.** `create_app` mounts no static files; `GET /` returns the service identity JSON (the placeholder route's honest core, without build instructions). A `dist/` directory, if one exists on disk, is not served.
- **The generate-at-start machinery is removed**, as a consequence, not a deprecation: `ensure_ui_built`/`build_ui` and the `--allow-unbuilt` flag leave `cli.py`; there is no build to generate, refuse, or opt out of. `--api-only` leaves with them — API-only is the only mode (open question 5 offers the compat alternative).
- **`run.py`'s viewer entry and the network-isolation posture are unchanged**: same module, same loopback default and remote-bind warning, no network access.
- **What remains of `ui/`**: a primitive `package.json` (name, `private`, version, `type`, and only the `format`/`lint` scripts over the pinned `@biomejs/biome` devDependency — the lint/format toolchain is the repo's only check over any future UI source and over the surviving config files themselves), `biome.json` with its `files.includes` re-scoped to the surviving files, the ui `.gitignore`, and `bun.lock` regenerated to the primitive manifest. `ui/src/`, `index.html`, `vite.config.ts`, and `tsconfig.json` are deleted; the React/TypeScript/vite dependency set goes with them.

## Open questions — owner rulings

Each is a served-content or contract question the spec does not decide; the recommendation is marked, with the cost of each option.

1. **Review runs and fixtures: datasets or tree-only?** Recommendation: tree-only (this spec's position). Dataset-ising costs a manifest reader per shape (review `summary.json`, fixture `manifest.json`) and puts case artifacts in the console's scope; tree-only costs the operator the revision/part-union view of a review run, which nothing currently consumes.
2. **Live DuckDB stores: datasets (one per table, mirroring the sqlite loader) or tree-only?** Recommendation: tree-only — the published snapshots carry the same relations with revisions. Datasets cost a read-only ATTACH per store on the listing path and a second, mutable view of data the snapshots already serve; tree-only costs a direct "what is in the live store right now" dataset view during a run.
3. **Bulk archives: list members in the tree or stay unlisted?** Recommendation: stay unlisted. Member listing costs a zip central-directory read per archive on tree expansion and shows transport contents whose browsable form is the datasets index snapshot; unlisted costs nothing functionally — the archives remain on disk for the pipelines that read them.
4. **`GET /` with no UI: service identity JSON or 404?** Recommendation: identity JSON (it is what an operator's health check and the placeholder already converge on). 404 costs a special case in every probe of the service; identity JSON costs one route kept.
5. **`--api-only`: remove, or keep as an accepted no-op until the UI rebuild?** Recommendation: remove, with `run.py` and the README updated in the same step. Keeping it costs a flag whose help text describes a choice that no longer exists; removing it costs any scripted invocation that passes it (it would fail loudly on an unknown flag rather than silently serving the same API).
6. **Other pipelines' transient runs: extend run grouping beyond `metadata`/`filing_catalog`?** Recommendation: not in this rescope. Each additional layout (document_acquisition's state/work-order dirs, datasets' staging) is its own grouping rule and its own fixture; the cost of including them is per-layout work with no operator request on record, and the tree already shows the files.
7. **Document payload relations: datasets like every relation, or held back?** Recommendation: datasets (this spec's position) — they are Parquet relations in the catalog, and `/blob` already serves filing text from payload parts. Holding them back costs a per-relation exclusion mechanism in the generic loader and makes the document snapshot's own index (`payload_index`) point at datasets that do not exist.

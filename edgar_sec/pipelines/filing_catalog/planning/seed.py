"""Accession-seed target planning over a metadata-sync snapshot.
Publishes the deterministic bundle layout under the seed scope, so document
planning consumes it unchanged; identity names the seed, never a catalog.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from edgar_sec.domain.filing_catalog.filters import (
    DEFAULT_DOCUMENT_SUFFIXES,
    date_selection_to_json,
    format_date_selection,
    normalize_suffixes,
    parse_date_selection,
)
from edgar_sec.domain.filing_catalog.schemas import (
    LOCATOR_BASE_SCHEMA,
    SCOPE_SEED,
    TARGET_COLUMNS,
    TARGET_SCHEMA,
)
from edgar_sec.domain.submissions.schemas import SUBMISSION_METADATA_SCHEMA
from edgar_sec.engine.selection.predicates import (
    date_projection_sql,
    date_selection_sql,
    suffix_sql,
)
from edgar_sec.foundation.runtime.paths import DATA_FILE_NAME
from edgar_sec.foundation.runtime.progress import ProgressCallback, emit_progress
from edgar_sec.foundation.runtime.settings.parquet import resolve_row_group_size
from edgar_sec.infra.storage.duckdb import (
    arrow_table,
    connect,
    copy_query_to_parquet,
    sql_literal,
)
from edgar_sec.infra.storage.parquet import read_parquet_schema
from edgar_sec.pipelines.filing_catalog.accessions import (
    selected_accession_counts,
    validate_limit_options,
)
from edgar_sec.pipelines.filing_catalog.catalog_job import (
    CatalogError,
    SourceDataset,
    resolve_source,
)
from edgar_sec.pipelines.filing_catalog.materialization import (
    build_part_unnest_query,
)
from edgar_sec.pipelines.filing_catalog.paths import (
    LOCATOR_GROUPS_FILE,
    PLAN_TARGETS_DIR,
    form_partition_directory,
    resolve_filing_catalog_paths,
)
from edgar_sec.pipelines.filing_catalog.publication import (
    TARGET_PLAN_SCHEMA_VERSION,
    plan_identity,
    reuse_existing_plan,
    staged_plan_bundle,
    write_plan_documents,
)
from .shared import locator_groups_query, validate_forms


class SeedPlanSourceError(RuntimeError):
    """The metadata-sync submissions source a seed plan needs is absent."""


def _resolve_seed_source(artifacts_root: Path) -> tuple[SourceDataset, str]:
    """Resolve the current metadata snapshot and its submissions parts."""
    try:
        source = resolve_source(None, source_artifacts_root=artifacts_root)
    except CatalogError as exc:
        raise SeedPlanSourceError(str(exc)) from exc
    snapshot_id = str((source.handoff or {}).get("snapshot_id") or "")
    if not snapshot_id:
        raise SeedPlanSourceError(
            "metadata-sync source carries no snapshot id; "
            "run 'metadata merge' first or pass a catalogued snapshot"
        )
    expected = SUBMISSION_METADATA_SCHEMA.names
    for path in source.paths:
        actual = read_parquet_schema(path).names
        if list(actual) != list(expected):
            missing = [name for name in expected if name not in actual]
            extra = [name for name in actual if name not in expected]
            raise CatalogError(
                f"source artifact columns do not match submission_metadata schema; "
                f"missing={missing} unexpected={extra} ({path})"
            )
    return source, snapshot_id


def plan_seed(
    accessions: tuple[str, ...],
    output_root: str | Path | None = None,
    *,
    forms: tuple[str, ...] | None = None,
    document_suffixes: tuple[str, ...] | None = None,
    dates: str | None = None,
    limit: int | None = None,
    progress: ProgressCallback = None,
    row_group_size: int | None = None,
) -> dict[str, Any]:
    """Publish one immutable seed target-plan bundle for ``accessions``."""
    row_group_size = resolve_row_group_size(row_group_size)
    seeded = tuple(sorted({str(a).strip() for a in accessions if str(a).strip()}))
    if not seeded:
        raise ValueError("a seed plan requires at least one accession")
    validate_limit_options(limit, None, None)
    suffixes = normalize_suffixes(
        document_suffixes
        if document_suffixes is not None
        else DEFAULT_DOCUMENT_SUFFIXES
    )
    requested_forms = validate_forms(tuple(forms or ()))
    date_selection = parse_date_selection(dates or "")

    paths = (
        resolve_filing_catalog_paths(output_root)
        if output_root is not None
        else resolve_filing_catalog_paths()
    )
    source, snapshot_id = _resolve_seed_source(paths.artifacts_root)

    request = {
        "seed": True,
        "source_snapshot_id": snapshot_id,
        "row_group_size": row_group_size,
        "scope": SCOPE_SEED,
        "forms": list(requested_forms),
        "document_suffixes": list(suffixes),
        "date_selection": date_selection_to_json(date_selection),
        "limit": limit,
        "accessions": list(seeded),
        "plan_schema_version": TARGET_PLAN_SCHEMA_VERSION,
    }
    plan_id = plan_identity(request)
    final_dir = paths.plan_dir(plan_id)

    existing = reuse_existing_plan(final_dir, plan_id, SCOPE_SEED)
    if existing is not None:
        emit_progress(
            progress,
            {"type": "merge_stage", "stage": "reuse_plan", "plan_id": plan_id},
        )
        return existing

    emit_progress(
        progress,
        {
            "type": "merge_stage",
            "stage": "plan",
            "plan_id": plan_id,
            "source_snapshot_id": snapshot_id,
        },
    )

    unnest = " UNION ALL ".join(
        f"SELECT * FROM ({build_part_unnest_query(str(path))})" for path in source.paths
    )
    with connect() as con:
        con.execute(
            "CREATE OR REPLACE TEMP VIEW seed_targets AS "
            f"SELECT * FROM ({unnest}) WHERE form IS NOT NULL"
        )
        source_view = "seed_targets"
        if date_selection:
            con.execute(
                "CREATE OR REPLACE TEMP VIEW seed_dated AS SELECT *, "
                f"{date_projection_sql('report_date')} FROM seed_targets"
            )
            source_view = "seed_dated"

        shared_where: list[str] = []
        if requested_forms:
            form_list = ", ".join(sql_literal(form) for form in requested_forms)
            shared_where.append(f"form IN ({form_list})")
        suffix_clause = suffix_sql("document_path", suffixes)
        if suffix_clause != "TRUE":
            shared_where.append(f"({suffix_clause})")
        date_clause = date_selection_sql(date_selection)
        if date_clause != "TRUE":
            shared_where.append(date_clause)
        acc_list = ", ".join(sql_literal(a) for a in seeded)
        shared_where.append(f"accession IN ({acc_list})")
        discovery = " AND ".join(shared_where)

        # An accession can surface under several source CIKs, with
        # conflicting dates and primary paths, and the document scope
        # refuses both. The filer's own record (source CIK equal to the
        # accession's filer prefix) is the accession's authoritative
        # surfacing: the selected rows are the filer's own wherever the
        # filer surfaces the accession, and every surfacing only where
        # it does not.
        con.execute(
            f"CREATE OR REPLACE TEMP VIEW seed_discovered AS "
            f"SELECT * FROM {source_view} WHERE {discovery}"
        )
        con.execute(
            "CREATE OR REPLACE TEMP VIEW seed_selected AS "
            "SELECT * FROM seed_discovered "
            "WHERE source_cik = substring(accession, 1, 10) "
            "OR accession NOT IN (SELECT accession FROM seed_discovered "
            "WHERE source_cik = substring(accession, 1, 10))"
        )

        # One date identity per accession over the selected rows; ties
        # break by CIK, then document path, matching the locator order.
        con.execute(
            "CREATE OR REPLACE TEMP VIEW seed_accession_dates AS "
            "SELECT accession, "
            "arg_min(report_date, date_order) AS report_date, "
            "arg_min(filing_date, date_order) AS filing_date "
            "FROM (SELECT *, (CASE WHEN source_cik = substring(accession, 1, 10) "
            "THEN '0' ELSE '1' END) || '|' || source_cik || '|' || document_path "
            "AS date_order FROM seed_selected) "
            "GROUP BY accession"
        )

        available = arrow_table(
            con,
            "SELECT DISTINCT form FROM seed_selected ORDER BY form",
        )
        form_names = [str(value) for value in available.column(0).to_pylist()]

        target_columns = ", ".join(
            f"seed_dates.{name}" if name in ("filing_date", "report_date") else name
            for name in TARGET_COLUMNS
        )
        plain_columns = ", ".join(TARGET_COLUMNS)
        counts: dict[str, int] = {}
        total_rows = 0
        with staged_plan_bundle(final_dir, plan_id) as staging:
            targets_root = staging / PLAN_TARGETS_DIR
            targets_root.mkdir(parents=True, exist_ok=True)
            written: list[Path] = []
            for form_name in form_names:
                destination = (
                    targets_root / form_partition_directory(form_name) / DATA_FILE_NAME
                )
                query = (
                    f"SELECT {target_columns} FROM seed_selected "
                    "JOIN seed_accession_dates seed_dates USING (accession) "
                    f"WHERE form = {sql_literal(form_name)} "
                    f"ORDER BY document_locator_key, occurrence_id"
                )
                if limit is not None:
                    query = f"SELECT {plain_columns} FROM ({query}) LIMIT {int(limit)}"
                written.append(destination)
                counts[form_name] = copy_query_to_parquet(
                    con, query, destination, row_group_size, schema=TARGET_SCHEMA
                )
                total_rows += counts[form_name]
                emit_progress(
                    progress,
                    {
                        "type": "merge_stage",
                        "stage": f"targets:{form_name}",
                        "rows": counts[form_name],
                    },
                )

            if written:
                file_list = ", ".join(sql_literal(str(path)) for path in written)
                locator_source = f"read_parquet([{file_list}])"
            else:
                locator_source = f"(SELECT * FROM {source_view} WHERE false)"
            (
                selected_accessions_count,
                selected_exhibit_like_count,
            ) = selected_accession_counts(con, locator_source)
            locator_count = copy_query_to_parquet(
                con,
                locator_groups_query(locator_source),
                staging / LOCATOR_GROUPS_FILE,
                row_group_size,
                schema=LOCATOR_BASE_SCHEMA,
            )
            selection_report = {
                "scope": SCOPE_SEED,
                "catalog_id": snapshot_id,
                "source_snapshot_id": snapshot_id,
                "plan_id": plan_id,
                "date_selection": date_selection_to_json(date_selection),
                "date_selection_text": format_date_selection(date_selection),
                "active_targets_count": total_rows,
                "unique_locators_count": locator_count,
                "selected_accessions_count": selected_accessions_count,
                "selected_exhibit_like_accessions_count": selected_exhibit_like_count,
                "counts": counts,
            }
            plan_meta = {
                "plan_schema_version": TARGET_PLAN_SCHEMA_VERSION,
                "plan_id": plan_id,
                "catalog_id": snapshot_id,
                "source_snapshot_id": snapshot_id,
                "scope": SCOPE_SEED,
                "seed": True,
                "forms": list(requested_forms),
                "document_suffixes": list(suffixes),
                "date_selection": date_selection_to_json(date_selection),
                "date_selection_text": format_date_selection(date_selection),
                "limit": limit,
                "accession_limit": None,
                "min_exhibit_like": None,
                "xbrl_only": False,
                "accessions": list(seeded),
                "counts": counts,
                "selected_rows": total_rows,
                "active_targets_count": total_rows,
                "unique_locators_count": locator_count,
                "selected_accessions_count": selected_accessions_count,
                "selected_exhibit_like_accessions_count": selected_exhibit_like_count,
                "request_fingerprint": hashlib.sha256(
                    json.dumps(request, sort_keys=True).encode("utf-8")
                ).hexdigest(),
            }
            plan_meta = write_plan_documents(staging, plan_meta, selection_report)

    return plan_meta


__all__ = ["SeedPlanSourceError", "plan_seed"]

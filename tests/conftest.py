"""Fixtures needed by more than one test package; the rest live in their package."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from edgar_sec.foundation.runtime.settings.paths import DEFAULT_ARTIFACTS_ROOT
from tests.support.fixtures import catalog_fixture_path

SAMPLE_SUBMISSION_METADATA = "sample_submission_metadata.parquet"


@pytest.fixture
def sample_source() -> Path:
    """Consumed by the catalog pipeline and the company-family engine tests."""
    return catalog_fixture_path(SAMPLE_SUBMISSION_METADATA)


@pytest.fixture(scope="session", autouse=True)
def regenerable_fixtures_seeded() -> None:
    """Seed regenerated fixture data when any of it is absent (fresh clone).

    Archive slices and catalog outputs are untracked regenerated data.
    """
    import fcntl

    from edgar_sec.engine.xbrl.paths import resolve_xbrl_paths
    from edgar_sec.engine.xbrl.taxonomy.archive_build import releases
    from edgar_sec.tools.xbrl_discovery.build_taxonomy_archive import build

    # The cache dir mirrors the builder CLI's --cache-dir default.
    cache_dir = Path.home() / "workspace" / "xbrl-triage" / "taxonomy-archive-src"
    cache_dir.mkdir(parents=True, exist_ok=True)
    # One worker seeds while the rest wait: concurrent builds rewrite
    # the same slices under each other's readers (torn parquet reads).
    with open(cache_dir / ".seed.lock", "a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        archive_dir = resolve_xbrl_paths().default_taxonomy_archive_dir
        missing = [
            (taxonomy, version)
            for taxonomy, version, _url in releases()
            if not (archive_dir / taxonomy / f"{version}.parquet").is_file()
        ]
        if missing:
            build(cache_dir, archive_dir)
        _seed_catalog_fixtures()


def _seed_catalog_fixtures() -> None:
    import importlib.util
    import json

    fixtures_dir = Path(__file__).resolve().parent / "fixtures" / "catalog"
    expected = [
        fixtures_dir / "cohort_observations.json.sha256",
        fixtures_dir / "cohort_observations_plan_fixture.sha256",
        fixtures_dir / "s1_plan" / "plan.json",
    ]
    cohort_manifest = fixtures_dir / "cohort_observations.json.sha256"
    if cohort_manifest.is_file():
        entries = json.loads(cohort_manifest.read_text(encoding="utf-8"))["fixtures"]
        expected += [fixtures_dir / f"{entry['name']}.parquet" for entry in entries]
        plan_manifest = json.loads(
            (fixtures_dir / "cohort_observations_plan_fixture.sha256").read_text(
                encoding="utf-8"
            )
        )
        expected += [
            fixtures_dir / "s1_plan" / "targets" / form / "data.parquet"
            for form in plan_manifest
        ]
    if all(path.is_file() for path in expected):
        return
    spec = importlib.util.spec_from_file_location(
        "_author_cohort_fixtures", fixtures_dir / "_author_cohort_fixtures.py"
    )
    if spec is None or spec.loader is None:
        raise RuntimeError("catalog fixture generator could not be loaded")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.main()


@pytest.fixture(scope="session", autouse=True)
def no_production_artifact_writes() -> Iterator[None]:
    """Fail session if tests write to this repository's own artifacts tree."""
    guarded = ("cohorts", "cache", "document_planning")
    before = {
        sub: (
            {p.name for p in (DEFAULT_ARTIFACTS_ROOT / sub).iterdir()}
            if (DEFAULT_ARTIFACTS_ROOT / sub).is_dir()
            else set()
        )
        for sub in guarded
    }
    yield
    for sub in guarded:
        root = DEFAULT_ARTIFACTS_ROOT / sub
        after = {p.name for p in root.iterdir()} if root.is_dir() else set()
        leaked = sorted(after - before[sub])
        assert not leaked, (
            f"tests wrote production artifacts under {root}: {leaked}. "
            "Pass tmp_path as the artifacts_root when running operations in tests."
        )


# The corpus layer: tests reading the regenerated bundle corpora,
# deselected by default; "*" marks a whole file, a tuple those tests.
_CORPUS_LAYER: dict[str, tuple[str, ...] | str] = {
    "tests/apps/client/corpus/test_corpus_index.py": "*",
    "tests/apps/client/search/test_corpus_search.py": "*",
    "tests/apps/client/search/test_search.py": (
        "test_search_revenue_ranks_filed_concepts_by_the_ladder",
        "test_search_partial_term_marks_partial_and_still_ranks",
        "test_search_unknown_head_returns_empty_partial_result",
        "test_search_limit_truncates_the_ranked_prefix",
    ),
    "tests/apps/client/test_facade_cache.py": ("test_cache_holds_real_facades_by_key",),
    "tests/apps/client/statements/test_presentation.py": "*",
    "tests/apps/client/xbrl/test_probe_absence.py": "*",
    "tests/apps/client/xbrl/test_xbrl_facade.py": "*",
    "tests/engine/xbrl/schema/test_human_capital.py": "*",
    "tests/engine/xbrl/solve/evaluation/counter_solver/test_bundle_magnets.py": "*",
    "tests/engine/xbrl/solve/statements/test_composer.py": "*",
    "tests/engine/xbrl/solve/test_filing_evidence.py": "*",
    "tests/engine/xbrl/solve/test_grounded_seed_fixtures.py": "*",
    "tests/engine/xbrl/solve/test_grounded_seed_fixtures_bac_eras.py": "*",
    "tests/engine/xbrl/solve/test_grounded_seed_fixtures_cohort.py": (
        "test_render_ascii_inspection",
        "test_coin_grounded_seed_fixture_verification",
        "test_nvda_grounded_seed_fixture_verification",
        "test_nee_grounded_seed_fixture_verification",
        "test_v_grounded_seed_fixture_verification",
        "test_unh_grounded_seed_fixture_verification",
        "test_unp_grounded_seed_fixture_verification",
        "test_lmt_grounded_seed_fixture_verification",
        "test_wmt_grounded_seed_fixture_verification",
        "test_all_2022_grounded_seed_fixture_verification",
        "test_mstr_grounded_seed_fixture_verification",
        "test_fcx_grounded_seed_fixture_verification",
        "test_cme_grounded_seed_fixture_verification",
        "test_t_grounded_seed_fixture_verification",
        "test_bmy_grounded_seed_fixture_verification",
        "test_tsla_grounded_seed_fixture_verification",
        "test_alk_grounded_seed_fixture_verification",
        "test_bac_grounded_seed_fixture_verification",
        "test_adm_grounded_seed_fixture_verification",
        "test_tsn_grounded_seed_fixture_verification",
        "test_cf_grounded_seed_fixture_verification",
        "test_de_grounded_seed_fixture_verification",
        "test_pep_grounded_seed_fixture_verification",
        "test_afrm_grounded_seed_fixture_verification",
        "test_alb_grounded_seed_fixture_verification",
        "test_asml_grounded_seed_fixture_verification",
        "test_gis_grounded_seed_fixture_verification",
    ),
    "tests/engine/xbrl/solve/test_grounded_seed_fixtures_queries.py": "*",
    "tests/engine/xbrl/solve/test_smoke_fixtures.py": "*",
    "tests/apps/client/core/test_catalog.py": (
        "test_msft_catalog_lists_all_presentation_roles",
        "test_msft_statement_titles",
        "test_msft_detail_role_on_equity_abstract_is_disclosure",
        "test_get_resolves_uri_exact_title_and_casefolded_title",
        "test_msft_statement_entry_carries_family_roots_and_tree",
        "test_by_category_partitions_the_catalog",
        "test_msft_category_split_from_derivation",
        "test_catalog_is_empty_without_presentation_arcs",
        "test_jpm_catalog_split_and_titles",
        "test_afrm_components_title_is_not_split",
        "test_search_matches_every_term_token_in_title",
    ),
    "tests/apps/client/core/test_composition.py": (
        "test_compose_unit_mismatch_is_conflict_naming_operand",
        "test_compose_free_cash_flow_worked_preset",
        "test_compose_unavailable_operand_carries_no_value",
        "test_compose_antichain_veto_on_ancestor_operand",
        "test_compare_compositions_cohort_form",
        "test_compose_operands_carry_name_provenance",
        "test_benchmark_chains_hold_with_evidence_on_and_off",
    ),
    "tests/apps/client/core/test_location.py": (
        "test_unknown_concept_location_is_empty",
        "test_msft_revenue_location_names_instance_document",
        "test_dimensioned_fact_dimensions_are_humanized",
        "test_msft_revenue_location",
    ),
    "tests/apps/client/statements/test_statements.py": (
        "test_plan_absence_on_seed_annual",
    ),
    "tests/apps/client/xbrl/test_cohort_facts.py": (
        "test_from_snapshot_published_arcs_match_bundles",
        "test_jnj_operating_income_query_promotion_is_a_known_artefact",
        "test_operating_income_absent_filings_serve_no_artefact",
        "test_from_snapshot_parity_with_bundle_facade",
        "test_visa_cfo_query_resolves_the_annual_reported_fact",
        "test_from_cohort_carries_the_filings_evidence_record",
        "test_from_cohort_unknown_accession_raises",
        "test_from_cohort_agrees_with_loaded",
        "test_from_cohort_query_battery_matches_loaded",
        "test_from_lookup_records_carry_tier_and_rule",
        "test_from_lookup_filters_other_accessions",
        "test_from_snapshot_records_come_from_table_when_given",
    ),
    "tests/apps/client/xbrl/test_lazy_arcs.py": (
        "test_cohort_facade_linkbases_materialize_the_full_arcs",
        "test_financials_surface_is_built_on_first_access",
        "test_cohort_facade_loads_no_arcs_until_a_surface_walks_them",
    ),
    "tests/engine/xbrl/evidence/test_subsumption.py": (
        "test_member_subsumed_by_aggregate_panel_specimens",
        "test_panel_axes_answer_every_fact_member_pair",
        "test_default_member_subsumes_tree_and_only_itself",
        "test_frontier_drops_subsumed_members",
    ),
    "tests/engine/xbrl/schema/test_commodities.py": (
        "test_derived_links_reproduce_attested_set",
        "test_two_firms_producing_gold_unify",
    ),
    "tests/engine/xbrl/solve/cohort/test_cohort_lookup.py": (
        "test_bare_head_crowding_demoted_on_seed_cohort",
        "test_incompatible_unit_specimen",
        "test_parent_alone_slice_flagged_for_consolidated_source",
        "test_parent_alone_pair_exact_within_scope",
        "test_per_accession_fact_specimen",
        "test_seed_filing_local_specimen",
        "test_pair_set_holds_over_the_seed_cohort",
        "test_payables_exact_across_firms",
        "test_bare_payables_near_forms",
    ),
    "tests/engine/xbrl/solve/cohort/test_cohort_scan.py": (
        "test_full_cohort_scan_covers_every_row",
    ),
    "tests/engine/xbrl/solve/cohort/test_evidence_index.py": (
        "test_aapl_payables_calc_horizon_specimen",
        "test_msft_cash_placement_speaks_for_silent_atom",
        "test_aapl_lease_extensible_list_presentation_horizon",
        "test_seed_build_is_deterministic",
        "test_long_term_debt_current_real_conflict_is_silence_plus_flag",
        "test_fcx_impairment_attested_placed",
        "test_msft_impairment_calc_weight_is_signed",
        "test_aapl_payables_placement_blocks_verbatim",
        "test_absence_is_silence",
        "test_fcx_impairment_fires_under_its_own_evidence",
        "test_msft_impairment_fires_under_its_own_evidence",
        "test_unattested_impairment_pair_fires_under_synthetic_records",
        "test_gated_claim_does_not_fire_under_another_filings_record",
    ),
    "tests/engine/xbrl/solve/concepts/test_concept_table.py": (
        "test_cohort_qnames_reads_bundle_parquets",
        "test_full_cohort_table_population",
    ),
    "tests/engine/xbrl/solve/core/test_query_derivation.py": (
        "test_common_fundamentals_resolve_instant_duration_units_and_citations",
        "test_graph_only_gross_profit_reconciles_with_withheld_fact",
        "test_derivative_netting_and_notional_reconcile_to_msft_filing_rows",
    ),
    "tests/engine/xbrl/solve/core/test_query_resolution.py": (
        "test_camel_case_and_spaced_concept_terms_resolve_equivalently",
        "test_specific_customer_revenue_query_skips_the_contract_liability_burn_down",
        "test_unscoped_repeated_concept_is_ambiguous_not_iteration_ordered",
        "test_unknown_term_is_unavailable_with_no_candidates",
        "test_unavailable_concept_has_no_candidate_qname",
        "test_scope_filters_period_unit_and_dimensions",
        "test_controlled_aliases_resolve_or_return_explicit_ambiguity",
    ),
    "tests/engine/xbrl/solve/evaluation/counter_solver/test_dimensional_consumption.py": (
        "test_bac_dimensioned_only_parent_consumed_per_context",
    ),
    "tests/engine/xbrl/solve/statements/test_statement.py": (
        "test_statement_graph_construction_and_rollup",
        "test_statement_graph_multi_year_and_filter",
        "test_multi_firm_statement_graphs_across_8_fixtures",
    ),
    "tests/apps/client/xbrl/battery/test_statement_battery_audit.py": "*",
    "tests/apps/client/xbrl/battery/test_statement_battery_cash.py": "*",
    "tests/apps/client/xbrl/battery/test_statement_battery_level3.py": "*",
    "tests/apps/client/xbrl/battery/test_statement_battery_pension_equity.py": "*",
    "tests/apps/client/xbrl/test_xbrl_query.py": "*",
    "tests/apps/client/xbrl/test_xbrl_query_specimens.py": "*",
    "tests/apps/client/xbrl/test_xbrl_rendering.py": "*",
    "tests/apps/client/xbrl/test_xbrl_search.py": "*",
    "tests/apps/client/xbrl/test_xbrl_statements_views.py": "*",
    "tests/pipelines/xbrl_review/test_execution.py": "*",
    "tests/tools/xbrl_eval/test_statement_view_census.py": "*",
    "tests/tools/xbrl_eval/test_xbrl_census.py": "*",
    "tests/tools/xbrl_eval/test_xbrl_census_gates.py": "*",
    "tests/tools/xbrl_eval/test_xbrl_screen.py": "*",
    "tests/apps/client/core/test_facts.py": (
        "test_atom_filter_consumes_stored_records",
        "test_builder_axis_family_filters_by_declared_family",
        "test_builder_latest_period_keeps_principal_coordinate",
        "test_builder_member_filters_by_member_on_any_axis",
        "test_builder_text_contains_searches_string_values_only",
        "test_close_to_narrows_builder_to_search_hits",
        "test_facade_axes_delegates_to_fact_set_dimensions",
        "test_facade_fact_set_and_financials_share_records",
        "test_fact_set_dimensions_discovers_axes_with_families_and_members",
        "test_fact_set_dimensions_empty_for_dimension_free_facts",
        "test_fact_set_export_carries_residual_mass",
        "test_fact_set_records_computed_once_and_shared_with_builder",
        "test_item_type_and_text_coordinate_ride_the_record",
        "test_records_match_decomposer_on_every_seed_concept",
    ),
    "tests/apps/client/core/test_kernel.py": (
        "test_axes_are_memoized",
        "test_fact_indexes_partition_the_kernel_facts",
        "test_kernel_compositions_build_once_and_are_shared",
        "test_kernel_filed_metadata_reads_the_dei_block",
        "test_kernel_view_graphs_build_once_and_are_shared",
        "test_second_sweep_recomputes_nothing_and_matches",
        "test_series_results_are_memoized_and_caller_isolated",
    ),
    "tests/apps/client/financials/test_financials_core.py": (
        "test_core_machinery_serves_through_the_catalogue",
        "test_eps_derived_posture_when_eps_is_unfiled",
        "test_eps_filed_posture_on_seed_specimen",
        "test_eps_filed_value_is_not_displaced_by_the_quotient",
        "test_eps_missing_leg_serves_not_available",
        "test_per_share_metrics_wire_into_value_and_span_class",
        "test_revenue_parallel_extension_total_stands",
        "test_weighted_shares_serve_filed_counts",
    ),
    "tests/apps/client/financials/test_financials_ttm.py": (
        "test_msft_bundle_revenue_ttm_closes_on_the_annual_span",
    ),
    "tests/apps/client/xbrl/battery/test_statement_battery_segments_eps.py": (
        "test_eps_specimens_dispositioned_by_the_identity_route",
        "test_segment_breakdown_reports_googl_gap",
        "test_segment_breakdown_reproduces_aapl_china_specimen",
        "test_segment_breakdown_reproduces_msft_specimen",
        "test_segment_breakdown_serves_msft_statement_declared_partition",
        "test_series_pins_headline_the_larger_filed_revenue_total",
    ),
    "tests/apps/client/xbrl/test_future_taxonomy_2032.py": (
        "test_future_2032_cross_company_and_time_comparison",
    ),
    "tests/apps/client/xbrl/test_xbrl_query_dimension_policy.py": (
        "test_compose_dimension_policy_propagates_to_operands",
        "test_panel_query_fixed_year_all_answered",
        "test_panel_query_latest_per_filer_with_policy",
        "test_panel_query_names_unanswered_filers",
        "test_xbrl_query_dimension_policy_amzn_specimen",
        "test_xbrl_query_unknown_dimension_policy_raises",
    ),
    "tests/apps/client/xbrl/test_xbrl_query_spans.py": (
        "test_xbrl_query_msft_revenue_fiscal_year_ignores_rpo_instants",
        "test_xbrl_query_pld_revenue_fiscal_year_reports_annual_headline",
    ),
    "tests/tools/xbrl_eval/test_fixture_miner.py": (
        "test_evaluate_taxonomy_fact_coverage",
        "test_mine_fact_token_ngrams",
    ),
    "tests/pipelines/xbrl_review/review_artifacts/test_adapter.py": (
        "test_build_review_artifacts_and_compare",
    ),
    "tests/pipelines/xbrl_review/test_bundles.py": (
        "test_bundle_dir_for_sp100_accession_resolves_sp100_root",
        "test_bundle_dir_for_vintage_accession_resolves_vintage_root",
        "test_corpus_registry_path_recognizes_only_corpus_registries",
        "test_every_registry_accession_has_a_bundle",
        "test_load_filing_reads_bundle_artefacts",
        "test_load_filing_reads_vintage_bundle",
    ),
    "tests/pipelines/xbrl_review/test_cli.py": ("test_cli_promote_command",),
    "tests/pipelines/xbrl_review/test_review.py": (
        "test_bac_parent_is_a_dimensional_target_only",
        "test_real_filing_quarantine_rows_carry_vocabulary_reasons",
    ),
    "tests/tools/section_corpus/test_build.py": (
        "test_bank_specimen_reproduces_the_pinned_baseline",
        "test_bank_specimen_writes_index_and_taxonomy",
    ),
    "tests/tools/xbrl_eval/test_audit_xbrl_token_coverage.py": (
        "test_audit_cli_over_one_bundle",
    ),
    "tests/tools/xbrl_eval/test_facade_battery.py": (
        "test_cohort_folders_subset_and_order",
        "test_face_value_check_msft_revenue",
        "test_pool_path_matches_sequential",
    ),
}


def pytest_collection_modifyitems(items) -> None:
    """Mark the corpus layer's tests with the `corpus` marker."""
    import pytest

    for item in items:
        rel = str(item.path.relative_to(Path(__file__).resolve().parent.parent))
        entry = _CORPUS_LAYER.get(rel)
        if entry is None:
            continue
        if entry == "*" or item.originalname in entry:
            item.add_marker(pytest.mark.corpus)

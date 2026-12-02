"""CLI benchmark tool for multi-firm XBRL lattice verification and robustness testing."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from edgar_sec.engine.xbrl.review.benchmark import (
    BenchmarkReport,
    BenchmarkTestResult,
    run_benchmark,
)
from edgar_sec.engine.xbrl.review.benchmark_census import score_census
from edgar_sec.engine.xbrl.review.census_expectations import CENSUS_EXPECTATIONS
from edgar_sec.tools.xbrl_discovery.accession_lists import (
    canonical_seed_cohort_path,
)
from edgar_sec.tools.xbrl_discovery.cohort import load_seed_cohort
from edgar_sec.engine.xbrl.taxonomy.domain import load_domain_taxonomy
from edgar_sec.engine.xbrl.evidence.evidence import EvidenceKnowledgeBase
from edgar_sec.engine.xbrl.solve.core.solver import XbrlConstraintSolver
from edgar_sec.infra.storage.atomic import atomic_write_json
from edgar_sec.pipelines.xbrl_review.paths import xbrl_paths

__all__ = [
    "BenchmarkReport",
    "BenchmarkTestResult",
    "main",
    "run_benchmark",
]


def _build_parser() -> argparse.ArgumentParser:
    """Build CLI argument parser for benchmark runner."""
    parser = argparse.ArgumentParser(
        description="Run multi-firm XBRL lattice robustness benchmark across seed cohort.",
    )
    parser.add_argument(
        "--output",
        "-o",
        type=Path,
        default=None,
        help="Optional destination path for benchmark report JSON.",
    )
    parser.add_argument(
        "--cohort-file",
        type=Path,
        default=None,
        help="Optional path to custom seed cohort JSON.",
    )
    parser.add_argument(
        "--taxonomy-dir",
        type=Path,
        default=None,
        help="Optional path to custom taxonomy directory.",
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Print per-test execution details.",
    )
    parser.add_argument(
        "--census",
        action="store_true",
        help="Also run the scored census regression (probe and span populations).",
    )
    parser.add_argument(
        "--cross-form",
        action="store_true",
        help="Also run the cross-form census over the probe cohort registry.",
    )
    parser.add_argument(
        "--pairs",
        action="store_true",
        help="Also evaluate the seeded cross-firm pair set (tier regression gate).",
    )
    parser.add_argument(
        "--battery",
        action="store_true",
        help="Also evaluate the answerability battery (value regression gate).",
    )
    parser.add_argument(
        "--k1",
        action="store_true",
        help="Also run the K1 dimensioned-only census (quarantine mass gate).",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Run the complete standing gate stack in this one invocation.",
    )
    parser.add_argument(
        "--census-out",
        type=Path,
        default=None,
        help="Directory for census recordings and summary JSON.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for XBRL robustness benchmark runner."""
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.all:
        args.census = args.cross_form = args.pairs = args.battery = args.k1 = True

    cohort_source = (
        Path(args.cohort_file) if args.cohort_file else canonical_seed_cohort_path()
    )
    if not cohort_source.exists():
        sys.stderr.write(f"Cohort file not found: {cohort_source}\n")
        return 1

    cohort = load_seed_cohort(cohort_source)
    tax = load_domain_taxonomy(args.taxonomy_dir)
    kb = EvidenceKnowledgeBase(taxonomy=tax)
    solver = XbrlConstraintSolver(kb)

    report = run_benchmark(cohort, solver)

    sys.stdout.write(
        f"\n{'=' * 60}\n"
        f"XBRL LATTICE MULTI-FIRM ROBUSTNESS BENCHMARK REPORT\n"
        f"{'=' * 60}\n"
        f"Firms evaluated: {report.firm_count}\n"
        f"Total tests:     {report.total_tests}\n"
        f"Passed:          {report.passed_tests}\n"
        f"Failed:          {report.failed_tests}\n"
        f"Accuracy:        {report.accuracy_pct}%\n"
        f"Total latency:   {round(report.total_latency_ms, 2)} ms "
        f"({round(report.total_latency_ms / max(report.total_tests, 1), 3)} ms/test)\n"
        f"{'-' * 60}\n"
        f"Battery Breakdown:\n"
    )
    for b_id, stats in sorted(report.battery_stats.items()):
        pct = round(stats["passed"] / max(stats["total"], 1) * 100.0, 1)
        sys.stdout.write(
            f"  [{b_id}] Passed {stats['passed']}/{stats['total']} ({pct}%)\n"
        )

    sys.stdout.write(f"{'-' * 60}\nResolution Tiers:\n")
    for tier, count in sorted(report.tier_counts.items()):
        sys.stdout.write(f"  {tier}: {count}\n")
    sys.stdout.write(f"{'=' * 60}\n\n")

    if args.verbose:
        for r in report.results:
            status = "PASS" if r.passed else "FAIL"
            sys.stdout.write(
                f"[{status}] {r.battery} {r.firm} {r.target} tier={r.tier} "
                f"exp={r.expected} act={r.actual} ({round(r.latency_ms, 2)}ms)\n"
            )

    out_path = args.output or (xbrl_paths().transient_root / "benchmark_report.json")
    atomic_write_json(out_path, report.to_dict(), indent=2)
    sys.stdout.write(f"Report written to: {out_path}\n")

    verdict = 0 if report.failed_tests == 0 else 1
    if args.census:
        from edgar_sec.tools.xbrl_eval.xbrl_census import run_census

        census_out = args.census_out or (xbrl_paths().transient_root / "census")
        summary = run_census(["probe", "span"], [], census_out)
        atomic_write_json(census_out / "summary.json", summary, indent=2)
        expected = {name: CENSUS_EXPECTATIONS[name] for name in summary["populations"]}
        score = score_census(summary, expected)
        sys.stdout.write(f"{'-' * 60}\nScored Census Regression:\n")
        for name, pop in sorted(summary["populations"].items()):
            sys.stdout.write(
                f"  [{name}] n={pop['n']} classification={pop['classification']}\n"
            )
        if score.passed:
            sys.stdout.write("Census gate: PASS\n")
        else:
            verdict = 1
            sys.stdout.write("Census gate: FAIL\n")
            for failure in score.failures:
                sys.stdout.write(f"  {failure}\n")
    if args.cross_form:
        from edgar_sec.engine.xbrl.review.cross_form import (
            CROSS_FORM_EXPECTATIONS,
            FACT_EXPECTATIONS,
            score_cross_form,
            score_dei_presence,
            score_fact_matrix,
        )
        from edgar_sec.tools.xbrl_eval.xbrl_cross_form_census import run_cross_form

        cross_out = args.census_out or (xbrl_paths().transient_root / "cross_form")
        cross_summary = run_cross_form(cross_out)
        sys.stdout.write(f"{'-' * 60}\nCross-Form Census:\n")
        for key, block in sorted(cross_summary["blocks"].items()):
            sys.stdout.write(
                f"  [{key}] n={block['n']} solved={block['solved']} "
                f"honest={block['honest']} conflict={block['conflict']} "
                f"quarantined={block['quarantined_facts']} "
                f"adverse={block['adverse']}\n"
            )
        expected = {
            name: CROSS_FORM_EXPECTATIONS[name]
            for name in cross_summary["blocks"]
            if name in CROSS_FORM_EXPECTATIONS
        }
        cross_score = score_cross_form(cross_summary, expected)
        if cross_score.passed:
            sys.stdout.write("Cross-form gate: PASS\n")
        else:
            verdict = 1
            sys.stdout.write("Cross-form gate: FAIL\n")
            for failure in cross_score.failures:
                sys.stdout.write(f"  {failure}\n")
        fact_expected = {
            name: FACT_EXPECTATIONS[name]
            for name in cross_summary.get("fact_matrix", {})
            if name in FACT_EXPECTATIONS
        }
        fact_score = score_fact_matrix(cross_summary, fact_expected)
        if fact_score.passed:
            sys.stdout.write("Fact-matrix gate: PASS\n")
        else:
            verdict = 1
            sys.stdout.write("Fact-matrix gate: FAIL\n")
            for failure in fact_score.failures:
                sys.stdout.write(f"  {failure}\n")
        dei_score = score_dei_presence(cross_summary)
        if dei_score.passed:
            sys.stdout.write("Dei-presence gate: PASS\n")
        else:
            verdict = 1
            sys.stdout.write("Dei-presence gate: FAIL\n")
            for failure in dei_score.failures:
                sys.stdout.write(f"  {failure}\n")
    if args.pairs:
        from edgar_sec.tools.xbrl_eval.xbrl_census_gates import run_pair_gate

        pair_report = run_pair_gate()
        sys.stdout.write(f"{'-' * 60}\nSeeded Cross-Firm Pair Set:\n")
        sys.stdout.write(f"  Pairs passed: {pair_report.passed}/{pair_report.total}\n")
        if pair_report.passed_all:
            sys.stdout.write("Pair gate: PASS\n")
        else:
            verdict = 1
            sys.stdout.write("Pair gate: FAIL\n")
            for failure in pair_report.failures:
                sys.stdout.write(f"  {failure}\n")
    if args.battery:
        from edgar_sec.tools.xbrl_eval.xbrl_census_gates import run_battery_gate

        battery_report = run_battery_gate()
        sys.stdout.write(f"{'-' * 60}\nAnswerability Battery:\n")
        sys.stdout.write(
            f"  Entries passed: {battery_report.passed}/{battery_report.total}\n"
        )
        if battery_report.passed_all:
            sys.stdout.write("Battery gate: PASS\n")
        else:
            verdict = 1
            sys.stdout.write("Battery gate: FAIL\n")
            for failure in battery_report.failures:
                sys.stdout.write(f"  {failure}\n")
    if args.k1:
        from edgar_sec.engine.xbrl.review.cross_form import score_k1
        from edgar_sec.tools.xbrl_eval.xbrl_k1_census import run_k1

        k1_out = args.census_out or (xbrl_paths().transient_root / "k1")
        k1_summary = run_k1(k1_out)
        k1_total = sum(block["k1_facts"] for block in k1_summary["k1_blocks"].values())
        sys.stdout.write(f"{'-' * 60}\nK1 Dimensioned-Only Census:\n")
        sys.stdout.write(f"  Filings: {k1_summary['filings']}  K1 facts: {k1_total}\n")
        k1_score = score_k1(k1_summary)
        if k1_score.passed:
            sys.stdout.write("K1 gate: PASS\n")
        else:
            verdict = 1
            sys.stdout.write("K1 gate: FAIL\n")
            for failure in k1_score.failures:
                sys.stdout.write(f"  {failure}\n")
    return verdict


if __name__ == "__main__":
    sys.exit(main())

"""Install battery: prove the packaged form works from a bare directory.
Three legs (wheel, local-directory, git+file://) state what each proves.
The wheel and directory legs exercise the facade surface offline; the
live legs form a named layer run only with ``--live``, never in the gate.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from edgar_sec.foundation.runtime.paths import resolve_paths
from edgar_sec.infra.storage.atomic import atomic_write_json

REPO_ROOT = Path(__file__).resolve().parents[3]

# The taxonomy archive is a seeded generated class, not shipped wheel
# data: build_taxonomy_archive (or the test conftest seeding) writes it
# beside the taxonomy JSONs, so a bare wheel legitimately carries none.
_TAXONOMY_PROBE = (
    "from edgar_sec.engine.xbrl.taxonomy.archive import archived_taxonomies\n"
    "names = archived_taxonomies()\n"
    "print(f'taxonomies={len(names)} (seeded archive; none on a bare wheel)')\n"
)

_PRESENCE_PROBE = (
    "from edgar_sec.foundation.runtime.paths import package_data_status\n"
    "status = package_data_status()\n"
    "assert status.taxonomy_dir_present, status\n"
    "print(f'package-data taxonomy present at {status.taxonomy_dir}; '\n"
    "      f'taxonomy archive seeded={status.archive_dir_present}')\n"
)

# The facade contract the installed legs pin: the operation registry's
# size, the one-home empty-fetch refusal text, and the catalog build route
# a pipeline fetch must name when no filing catalog exists.
_EXPECTED_OPERATIONS = 64
_SEED_REFUSAL = "seed refused"
_CATALOG_ROUTE = "filing-catalog materialize"

_SEEDED_SET_CONFIG = {
    "format_version": "1.0",
    "session": {"mode": "fast", "workers": 2},
    "sets": {
        "probe": {
            "seed": {
                "forms": ["10-K"],
                "limit": 1,
                "tickers": ["AAPL"],
                "dates": "2024",
            }
        }
    },
    "operations": [
        {"op": "fetch", "options": {"set_name": "probe"}},
        {"op": "peek", "options": {}},
    ],
}

# Offline lazy-build probe: the XSD fetch is doubled at the urllib seam.
# First need builds only the requested vintage into the workspace cache;
# a failed fetch answers empty with the failure named, never a traceback.
_LAZY_BUILD_PROBE = (
    "import urllib.error, urllib.request\n"
    "from edgar_sec.engine.xbrl.taxonomy import archive\n"
    "XSD = (\n"
    '    \'<?xml version="1.0" encoding="UTF-8"?>\'\n'
    "    '<xs:schema xmlns:xs=\"http://www.w3.org/2001/XMLSchema\" '\n"
    "    'xmlns:xbrli=\"http://www.xbrl.org/2003/instance\" '\n"
    "    'targetNamespace=\"http://fasb.org/us-gaap/2024\" '\n"
    "    'elementFormDefault=\"qualified\">'\n"
    '    \'<xs:element name="Assets" type="xbrli:monetaryItemType" \'\n'
    '    \'substitutionGroup="xbrli:item" xbrli:periodType="instant" \'\n'
    "    'xbrli:balance=\"debit\"/></xs:schema>'\n"
    ").encode()\n"
    "calls = []\n"
    "class _Resp:\n"
    "    def __enter__(self): return self\n"
    "    def __exit__(self, *a): return False\n"
    "    def read(self): return XSD\n"
    "def _fake(req, *a, **k):\n"
    "    calls.append(req.full_url)\n"
    "    return _Resp()\n"
    "urllib.request.urlopen = _fake\n"
    "rows = archive.load_slice('us-gaap', '2024')\n"
    "assert len(rows) == 1, rows\n"
    "fetched = len(calls)\n"
    "assert fetched <= 1 and all('us-gaap' in url for url in calls), calls\n"
    "again = archive.load_slice('us-gaap', '2024')\n"
    "assert len(again) == 1 and len(calls) == fetched, calls\n"
    "def _boom(req, *a, **k):\n"
    "    raise urllib.error.URLError('offline')\n"
    "urllib.request.urlopen = _boom\n"
    "assert archive.load_slice('us-gaap', '2019') == ()\n"
    "failure = archive.archive_fetch_failure('us-gaap', '2019')\n"
    "assert failure and 'taxonomy archive fetch failed' in failure, failure\n"
    "print(f'lazy-build offline probe OK (fetches={fetched})')\n"
)

# Offline produce probe: the batch's new write operations exercised
# in-process over the bare directory's own artifacts root (absence,
# round trips, and the seed bypass's typed both-absent refusal).
_PRODUCE_PROBE = (
    "import json\n"
    "from pathlib import Path\n"
    "from edgar_sec.apps.client.facade import Edgar\n"
    "from edgar_sec.apps.client.operator.operator import REGISTRY\n"
    "from edgar_sec.apps.client.operator.operator_execution import execute_operation\n"
    "from edgar_sec.apps.client.operator.operator_session import ClientSession\n"
    "session = ClientSession(Edgar())\n"
    "from edgar_sec.apps.client.operator.rows.operator_search import LocalSearchBuildOptions\n"
    "built = execute_operation(REGISTRY['local_search_build'], session, LocalSearchBuildOptions())\n"
    "assert built.error_code == 'absent', built.to_payload()\n"
    "session.add_set('probe', ['0000320193-24-000123'])\n"
    "from edgar_sec.apps.client.operator.operator_state import SnapshotCreateOptions\n"
    "created = execute_operation(REGISTRY['snapshot_create'], session, SnapshotCreateOptions(set_name='probe'))\n"
    "assert created.error_code is None, created.to_payload()\n"
    "snapshot_id = created.data['snapshot_id']\n"
    "from edgar_sec.apps.client.snapshots import SnapshotConsole\n"
    "console = SnapshotConsole()\n"
    "assert snapshot_id in {i['snapshot_id'] for i in console.list()}\n"
    "rows = console.working_set_rows(snapshot_id)\n"
    "assert rows and rows[0]['accession'] == '0000320193-24-000123', rows\n"
    "from edgar_sec.apps.client.operator.operator_config import (\n"
    "    LoadConfigOptions, SaveConfigOptions, parse_config)\n"
    "config = {\n"
    "    'format_version': '1.0',\n"
    "    'session': {'mode': 'fast', 'workers': 2},\n"
    "    'sets': {'probe': {'seed': {'tickers': ['AAPL'], 'forms': ['10-K'], 'limit': 1}}},\n"
    "    'operations': [{'op': 'fetch', 'options': {'set_name': 'probe'}}],\n"
    "}\n"
    "source = Path('battery-produce-config.json')\n"
    "from edgar_sec.infra.storage.atomic import atomic_write_json\n"
    "atomic_write_json(source, config)\n"
    "loaded = execute_operation(REGISTRY['load_config'], session, LoadConfigOptions(path=source))\n"
    "assert loaded.error_code is None, loaded.to_payload()\n"
    "target = Path('battery-produce-config-saved.json')\n"
    "saved = execute_operation(REGISTRY['save_config'], session, SaveConfigOptions(path=target, force=True))\n"
    "assert saved.error_code is None, saved.to_payload()\n"
    "assert parse_config(json.loads(target.read_text(encoding='utf-8'))) == parse_config(config)\n"
    "from edgar_sec.apps.runner.config import PipelineConfig\n"
    "from edgar_sec.apps.runner.coordinator import (\n"
    "    CatalogSeedUnavailableError, PipelineRunner)\n"
    "runner = PipelineRunner(PipelineConfig(\n"
    "    accessions=('0000320193-24-000123',), artifacts_root=Path('battery-bare-root')))\n"
    "try:\n"
    "    runner.run()\n"
    "    raise SystemExit('seed bypass should have refused with no metadata snapshot')\n"
    "except CatalogSeedUnavailableError as exc:\n"
    "    assert 'metadata' in str(exc) and 'catalog' in str(exc), exc\n"
    "print('produce probe OK')\n"
)

# Live first-need build: a published vintage nobody pre-builds, fetched
# from its official release URL into the workspace cache.
_LAZY_LIVE_PROBE = (
    "from edgar_sec.engine.xbrl.paths import resolve_xbrl_paths\n"
    "from edgar_sec.engine.xbrl.taxonomy import archive\n"
    "rows = archive.load_slice('us-gaap', '2019')\n"
    "assert len(rows) > 1000, len(rows)\n"
    "path = (\n"
    "    resolve_xbrl_paths().taxonomy_archive_cache_dir\n"
    "    / 'us-gaap' / '2019.parquet'\n"
    ")\n"
    "assert path.is_file(), path\n"
    "print(f'first-need build rows={len(rows)} at {path}')\n"
)

_IMPORT_SWEEP = (
    "import importlib, pkgutil\n"
    "import edgar_sec\n"
    "failures = []\n"
    "count = 0\n"
    "for info in pkgutil.walk_packages(edgar_sec.__path__, 'edgar_sec.'):\n"
    "    if info.name.startswith('edgar_sec.tools'):\n"
    "        continue\n"
    "    count += 1\n"
    "    try:\n"
    "        importlib.import_module(info.name)\n"
    "    except Exception as exc:\n"
    "        failures.append(f'{info.name}: {exc!r}')\n"
    "print(f'modules={count} failures={len(failures)}')\n"
    "for failure in failures:\n"
    "    print('FAIL', failure)\n"
    "raise SystemExit(1 if failures else 0)\n"
)


@dataclass
class LegResult:
    """One install leg: what it proves, its checks, and its verdict."""

    name: str
    proves: str
    checks: list[str] = field(default_factory=list)
    install_seconds: float = 0.0
    passed: bool = True

    def check(self, label: str, ok: bool, detail: str = "") -> None:
        self.checks.append(f"{'PASS' if ok else 'FAIL'} {label} {detail}".rstrip())
        self.passed = self.passed and ok


def _find_uv() -> str:
    """Resolve uv the way init_venv does: PATH first, then the user install."""
    found = shutil.which("uv")
    if found:
        return found
    candidate = Path.home() / ".local" / "bin" / "uv"
    if candidate.exists():
        return str(candidate)
    raise SystemExit(f"uv not found on PATH or at {candidate}")


def _run(
    argv: list[str], *, cwd: Path, env: dict | None = None
) -> subprocess.CompletedProcess:
    return subprocess.run(argv, cwd=cwd, env=env, capture_output=True, text=True)


def _timed_install(uv: str, venv: Path, source: str, bare: Path) -> float:
    """Create a clean venv and install one source form into it, timed.
    The venv is built from the launching interpreter, whose Python satisfies
    the package floor, while a host default may not.
    """
    created = _run([uv, "venv", "--python", sys.executable, str(venv)], cwd=bare)
    if created.returncode != 0:
        raise RuntimeError(f"venv creation failed: {created.stderr.strip()}")
    started = time.perf_counter()
    installed = _run(
        [uv, "pip", "install", "--python", str(venv / "bin" / "python"), source],
        cwd=bare,
    )
    elapsed = time.perf_counter() - started
    if installed.returncode != 0:
        raise RuntimeError(f"install of {source} failed: {installed.stderr.strip()}")
    return elapsed


def _exercise_installed(leg: LegResult, venv: Path, bare: Path) -> None:
    """Run the installed-form checks from a bare working directory."""
    python = str(venv / "bin" / "python")
    command = str(venv / "bin" / "edgar-sec")

    help_run = _run([command, "--help"], cwd=bare)
    leg.check("edgar-sec --help", help_run.returncode == 0)

    listing = _run([command, "--list-operations", "--json"], cwd=bare)
    operations: list = []
    if listing.returncode == 0:
        try:
            operations = json.loads(listing.stdout).get("operations", [])
        except json.JSONDecodeError:
            operations = []
    leg.check(
        "edgar-sec --list-operations --json (offline operation)",
        listing.returncode == 0 and len(operations) > 0,
        f"operations={len(operations)}",
    )
    leg.check(
        "operation registry count",
        len(operations) == _EXPECTED_OPERATIONS,
        f"operations={len(operations)} expected={_EXPECTED_OPERATIONS}",
    )
    if operations:
        first = operations[0]["id"] if isinstance(operations[0], dict) else ""
        op_help = _run([command, "--op", str(first), "--help"], cwd=bare)
        leg.check(f"edgar-sec --op {first} --help", op_help.returncode == 0)
    tag_help = _run([command, "--op", "snapshot_tag", "--help"], cwd=bare)
    leg.check("edgar-sec --op snapshot_tag --help", tag_help.returncode == 0)
    for new_op in (
        "snapshot_create",
        "bulk_fetch",
        "feed_capture",
        "local_search_build",
        "save_config",
    ):
        new_help = _run([command, "--op", new_op, "--help"], cwd=bare)
        leg.check(f"edgar-sec --op {new_op} --help", new_help.returncode == 0)

    classic = [python, "-m", "edgar_sec.apps.client.cli"]
    empty = _run([*classic, "--json"], cwd=bare)
    empty_out = empty.stdout + empty.stderr
    leg.check(
        "classic host refuses an unconstrained fetch",
        empty.returncode == 2
        and _SEED_REFUSAL in empty_out
        and "Traceback" not in empty_out,
        f"rc={empty.returncode}",
    )
    pipeline = _run(
        [*classic, "--tickers", "AAPL", "--mode", "pipeline", "--json"],
        cwd=bare,
    )
    pipeline_out = pipeline.stdout + pipeline.stderr
    leg.check(
        "classic host codes the missing filing catalog",
        pipeline.returncode == 2
        and _CATALOG_ROUTE in pipeline_out
        and "Traceback" not in pipeline_out,
        f"rc={pipeline.returncode}",
    )
    op_pipeline = _run(
        [
            command,
            "--op",
            "fetch",
            "--options",
            json.dumps({"tickers": ["AAPL"], "mode": "pipeline"}),
            "--json",
        ],
        cwd=bare,
    )
    leg.check(
        "operator codes the missing filing catalog",
        op_pipeline.returncode == 1
        and "external_failure" in op_pipeline.stdout
        and _CATALOG_ROUTE in op_pipeline.stdout
        and "Traceback" not in op_pipeline.stdout,
        f"rc={op_pipeline.returncode}",
    )

    for label, probe in (
        ("taxonomy archive lazy build (offline, doubled fetch)", _LAZY_BUILD_PROBE),
        ("taxonomy archive enumeration (seeded class)", _TAXONOMY_PROBE),
        ("package-data presence probe", _PRESENCE_PROBE),
        ("produce operations (offline round trips)", _PRODUCE_PROBE),
        ("import sweep layers 0-5", _IMPORT_SWEEP),
    ):
        run = _run([python, "-c", probe], cwd=bare)
        detail = run.stdout.strip().splitlines()[-1] if run.stdout.strip() else ""
        leg.check(label, run.returncode == 0, detail)


def _exercise_live(leg: LegResult, venv: Path, bare: Path) -> None:
    """Run the named live layer against the wheel install: real SEC reads.

    On demand only (``--live``); the default battery stays offline.
    """
    command = str(venv / "bin" / "edgar-sec")

    def op(op_id: str, options: dict) -> subprocess.CompletedProcess:
        return _run(
            [
                command,
                "--op",
                op_id,
                "--options",
                json.dumps(options),
                "--json",
            ],
            cwd=bare,
        )

    fast = op(
        "fetch",
        {
            "tickers": ["AAPL"],
            "forms": ["10-K"],
            "dates": "2024",
            "limit": 1,
            "mode": "fast",
        },
    )
    leg.check(
        "live fast fetch (AAPL 10-K 2024)",
        fast.returncode == 0 and "0000320193-24-" in fast.stdout,
        f"rc={fast.returncode}",
    )

    config_path = bare / "battery-seeded-set.json"
    atomic_write_json(config_path, _SEEDED_SET_CONFIG)
    configured = _run([command, "--config", str(config_path), "--json"], cwd=bare)
    runs_root = resolve_paths(bare).artifacts_root / "operator-runs"
    records = sorted(runs_root.glob("*.json"))
    record_text = records[-1].read_text(encoding="utf-8") if records else ""
    leg.check(
        "live seeded-set config completes on the fast drive",
        configured.returncode == 0 and '"fast"' in record_text,
        f"rc={configured.returncode} records={len(records)}",
    )

    search = op("efts_search", {"text": "revenue", "forms": ["10-K"]})
    search_ok = search.returncode == 0
    if search_ok:
        try:
            search_ok = json.loads(search.stdout).get("error_code") is None
        except json.JSONDecodeError:
            search_ok = False
    leg.check("live EFTS search", search_ok, f"rc={search.returncode}")

    company = op("company", {"identifier": "AAPL"})
    leg.check(
        "live company profile carries the real registrant name",
        company.returncode == 0 and "Apple" in company.stdout,
        f"rc={company.returncode}",
    )

    capture = op("feed_capture", {})
    capture_ok = capture.returncode == 0
    if capture_ok:
        try:
            capture_ok = json.loads(capture.stdout).get("error_code") is None
        except json.JSONDecodeError:
            capture_ok = False
    leg.check(
        "live feed capture publishes ledger events",
        capture_ok and "snapshot_id" in capture.stdout,
        f"rc={capture.returncode}",
    )

    bulk = op("bulk_fetch", {"set_id": "mfrr", "vintage": "2010q4"})
    leg.check(
        "live bulk fetch (mfrr 2010q4)",
        bulk.returncode == 0
        and "archive_sha" in bulk.stdout
        and "Traceback" not in bulk.stdout,
        f"rc={bulk.returncode}",
    )
    bulk_again = op("bulk_fetch", {"set_id": "mfrr", "vintage": "2010q4"})
    leg.check(
        "live bulk fetch repeat is already-present",
        bulk_again.returncode == 0 and '"already_present": true' in bulk_again.stdout,
        f"rc={bulk_again.returncode}",
    )

    python = str(venv / "bin" / "python")
    build = _run([python, "-c", _LAZY_LIVE_PROBE], cwd=bare)
    spoken = build.stdout.strip() or build.stderr.strip()
    detail = spoken.splitlines()[-1] if spoken else ""
    leg.check(
        "live first-need taxonomy build (us-gaap 2019)",
        build.returncode == 0,
        detail,
    )


def run_battery(
    repo: Path, scratch: Path, *, keep: bool = False, live: bool = False
) -> int:
    """Run all three legs, print the summary, and write the run record."""
    uv = _find_uv()
    bare = scratch / "bare"
    bare.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    legs: list[LegResult] = []

    started = time.perf_counter()
    built = _run(
        [uv, "build", "--wheel", "--out-dir", str(scratch / "dist"), str(repo)],
        cwd=bare,
    )
    build_seconds = time.perf_counter() - started
    wheels = list((scratch / "dist").glob("*.whl"))
    lines.append(
        f"build: {'PASS' if built.returncode == 0 and wheels else 'FAIL'} "
        f"in {build_seconds:.1f}s"
    )
    if built.returncode != 0 or not wheels:
        lines.append(built.stderr.strip())
        _finish(lines, legs, repo, scratch, keep=keep)
        return 1

    head = _run(["git", "-C", str(repo), "rev-parse", "HEAD"], cwd=bare)
    head_sha = head.stdout.strip() or "unknown"

    full_legs = (
        (
            "wheel",
            "validates the built wheel of the current tree end to end",
            str(wheels[0]),
        ),
        (
            "directory",
            "validates the NEW code end to end: a local-directory install "
            "builds from the working tree, uncommitted changes included",
            str(repo),
        ),
    )
    for name, proves, source in full_legs:
        leg = LegResult(name=name, proves=proves)
        try:
            leg.install_seconds = _timed_install(
                uv, scratch / f"venv-{name}", source, bare
            )
            _exercise_installed(leg, scratch / f"venv-{name}", bare)
        except RuntimeError as exc:
            leg.check("install", False, str(exc))
        legs.append(leg)

    git_leg = LegResult(
        name="git",
        proves=(
            "mechanism proof only: clone + build + install via git+file:// "
            f"against committed HEAD {head_sha}; says nothing about "
            "uncommitted changes"
        ),
    )
    try:
        git_leg.install_seconds = _timed_install(
            uv, scratch / "venv-git", f"git+file://{repo}", bare
        )
        probe = _run(
            [
                str(scratch / "venv-git" / "bin" / "python"),
                "-c",
                "import edgar_sec; print(edgar_sec.__version__)",
            ],
            cwd=bare,
        )
        git_leg.check(
            "git-form install imports",
            probe.returncode == 0,
            probe.stdout.strip(),
        )
    except RuntimeError as exc:
        git_leg.check("install", False, str(exc))
    legs.append(git_leg)

    if live:
        live_leg = LegResult(
            name="live",
            proves=(
                "named live layer over the wheel install: fast fetch, the "
                "seeded-set config drive, EFTS search, company profile, "
                "feed capture, and bulk fetch "
                "against the real SEC surface"
            ),
        )
        _exercise_live(live_leg, scratch / "venv-wheel", bare)
        legs.append(live_leg)

    return _finish(lines, legs, repo, scratch, keep=keep)


def _finish(
    lines: list[str],
    legs: list[LegResult],
    repo: Path,
    scratch: Path,
    *,
    keep: bool,
) -> int:
    """Print per-leg verdicts, write the run record, and clean the scratch."""
    for leg in legs:
        verdict = "PASS" if leg.passed else "FAIL"
        lines.append(
            f"{leg.name} leg: {verdict} (install {leg.install_seconds:.1f}s) — {leg.proves}"
        )
        lines.extend(f"  {check}" for check in leg.checks)
    overall = all(leg.passed for leg in legs) and any(
        line.startswith("build: PASS") for line in lines
    )
    lines.append(f"BATTERY: {'PASS' if overall else 'FAIL'}")

    from edgar_sec.foundation.runtime.settings.paths import DEFAULT_ARTIFACTS_ROOT

    record_dir = repo / DEFAULT_ARTIFACTS_ROOT / "run-logs"
    record_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%d-%H%M%S")
    record = record_dir / f"{stamp}-install-battery.md"
    record.write_text(
        "# Install battery run\n\n" + "\n".join(f"- {line}" for line in lines) + "\n",
        encoding="utf-8",
    )
    lines.append(f"run record: {record}")
    print("\n".join(lines))
    if not keep:
        shutil.rmtree(scratch, ignore_errors=True)
    return 0 if overall else 1


def main(argv: list[str] | None = None) -> int:
    """Battery entrypoint: repo and scratch default to this tree and its sibling."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=REPO_ROOT)
    parser.add_argument(
        "--scratch",
        type=Path,
        default=REPO_ROOT.parent / "edgar-sec-pkg-battery-scratch",
    )
    parser.add_argument("--keep", action="store_true", help="keep the scratch tree")
    parser.add_argument(
        "--live",
        action="store_true",
        help="also run the named live layer (real SEC reads) over the wheel leg",
    )
    args = parser.parse_args(argv)
    return run_battery(
        args.repo.resolve(), args.scratch.resolve(), keep=args.keep, live=args.live
    )


if __name__ == "__main__":
    sys.exit(main())

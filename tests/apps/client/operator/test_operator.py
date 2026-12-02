"""Tests for the client operator registry and hosts."""

from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import dataclass, field, is_dataclass

import pytest

from edgar_sec.apps.client import cli
from edgar_sec.apps.client.operator import (
    operator,
    operator_execution,
    operator_session,
)
from edgar_sec.apps.client.operator.operator_discovery import operation_listing
from edgar_sec.foundation.runtime.interactive import MenuAction
from edgar_sec.foundation.runtime.render import Grid, KeyValueRow
from tests.support.fixtures import TESTS_ROOT


class _FakeFacade:
    """A facade stand-in; the skeleton must not call it."""

    def __init__(self) -> None:
        self.calls: list[str] = []


class _FakeResult:
    def __init__(self, accessions: list[str]) -> None:
        self.accessions = accessions


@dataclass(frozen=True)
class _ProbeOptions:
    limit: int = field(
        default=5,
        metadata={"help": "Selects the maximum rows shown. Refused below 1."},
    )


def _probe_executor(options, session):
    rows = (("a", "1"), ("b", "2"))[: options.limit]
    return operator_execution.OpResult(
        kind="grid",
        title="Probe",
        components=(Grid(headers=("k", "v"), rows=rows),),
        data={"rows": [list(row) for row in rows]},
        total=2,
        shown=len(rows),
    )


def _probe_spec(**overrides):
    values = {
        "id": "probe",
        "label": "Probe operation",
        "options_type": _ProbeOptions,
        "effect": "reads_state",
        "requires": "current_filing",
        "result_kind": "grid",
        "hints": ("session_summary",),
        "executor": _probe_executor,
    }
    values.update(overrides)
    return operator_execution.OperationSpec(**values)


def _session() -> operator_session.ClientSession:
    return operator_session.ClientSession(facade=_FakeFacade())


def test_registry_integrity() -> None:
    assert operator.REGISTRY
    ids = [spec.id for spec in operator.REGISTRY.values()]
    assert len(ids) == len(set(ids))
    for spec in operator.REGISTRY.values():
        assert is_dataclass(spec.options_type)
        assert callable(spec.executor)
        assert spec.effect in operator_execution.EFFECTS
        assert spec.requires in operator_execution.REQUIREMENTS
        assert spec.result_kind in operator_execution.RESULT_KINDS


def test_closed_vocabularies_reject_outside_values() -> None:
    with pytest.raises(ValueError):
        _probe_spec(effect="writes_everywhere")
    with pytest.raises(ValueError):
        _probe_spec(requires="everything")
    with pytest.raises(ValueError):
        operator_execution.OpResult(kind="grid", error_code="made_up_code")
    with pytest.raises(ValueError):
        operator.assemble_registry((_probe_spec(),), (_probe_spec(),))


def test_registry_walking_listing_and_json() -> None:
    listing = operation_listing(operator.REGISTRY)
    assert listing["total"] == listing["shown"] == len(operator.REGISTRY)
    entries = {entry["id"]: entry for entry in listing["operations"]}
    session = _session()
    for spec in operator.REGISTRY.values():
        entry = entries[spec.id]
        assert entry["label"] == spec.label
        assert entry["effect"] == spec.effect
        assert entry["requires"] == spec.requires
        assert entry["result_kind"] == spec.result_kind
        schema_names = [item["name"] for item in entry["options"]]
        assert schema_names == [
            item.name for item in spec.options_type.__dataclass_fields__.values()
        ]
        result = operator_execution.execute_operation(
            spec, session, spec.options_type()
        )
        assert result.kind == spec.result_kind
        assert (
            result.error_code is None
            or result.error_code in operator_execution.ERROR_CODES
        )
        payload = json.loads(json.dumps(result.to_payload()))
        assert payload["total"] == result.total
        assert payload["shown"] == result.shown
        assert payload["data"] == result.data


def test_session_header_renders_four_facts() -> None:
    session = _session()
    session.read_context.mode = "snapshot"
    session.read_context.snapshot = "v1"
    session.add_set("tech", ["A1", "A2"])
    session.select_filing("A1")
    header = operator.render_session_header(session)
    assert "mode: snapshot" in header
    assert "snapshot: v1" in header
    assert "current set: tech (2)" in header
    assert "current filing: A1" in header


def _menu_labels(session, registry=None) -> list[str]:
    menu = operator.build_operator_menu(session, registry=registry)
    return [item.label for item in menu if isinstance(item, MenuAction)]


def test_menu_gates_rows_on_requirement() -> None:
    registry = operator.assemble_registry(operator.REGISTRY.values(), (_probe_spec(),))
    session = _session()
    labels = _menu_labels(session, registry)
    assert "Probe operation" in labels
    assert "Session summary" in labels
    assert "List operations" in labels
    assert "Operation help" in labels
    session.select_filing("A1")
    assert "Probe operation" in _menu_labels(session, registry)


def test_menu_unmet_row_refuses_without_gathering(monkeypatch, capsys) -> None:
    registry = operator.assemble_registry(operator.REGISTRY.values(), (_probe_spec(),))
    gathered: list[bool] = []
    monkeypatch.setitem(
        operator.GATHERERS, "probe", lambda session: gathered.append(True)
    )
    menu = operator.build_operator_menu(_session(), registry=registry)
    action = next(
        item
        for item in menu
        if isinstance(item, MenuAction) and item.label == "Probe operation"
    )
    action.callback()
    assert gathered == []
    assert "missing_context" in capsys.readouterr().out


def test_menu_gather_value_error_renders_invalid_options(monkeypatch, capsys) -> None:
    def bad_gather(session):
        raise ValueError("invalid year '1'")

    monkeypatch.setitem(operator.GATHERERS, "session_summary", bad_gather)
    menu = operator.build_operator_menu(_session())
    action = next(
        item
        for item in menu
        if isinstance(item, MenuAction) and item.label == "Session summary"
    )
    action.callback()
    out = capsys.readouterr().out
    assert "invalid_options" in out
    assert "invalid year '1'" in out


def test_session_summary_result_is_key_value() -> None:
    session = _session()
    session.add_set("tech", ["A1"])
    result = operator_execution.execute_by_id(
        "session_summary", session, {"include_sets": False}
    )
    assert result.kind == "key_value"
    assert result.data["current_set"] == "tech"
    assert "sets" not in result.data
    assert all(isinstance(row, KeyValueRow) for row in result.components)
    assert result.total == result.shown == len(result.data)


def test_argv_list_operations_text_and_json(capsys) -> None:
    assert operator.main(["--list-operations"]) == 0
    out = capsys.readouterr().out
    assert "session_summary" in out
    assert "include_sets" in out
    assert operator.main(["--list-operations", "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["total"] == len(operator.REGISTRY)
    entry = payload["operations"][0]
    assert entry["id"] == "session_summary"
    assert entry["options"][0]["name"] == "include_sets"
    assert entry["options"][0]["default"] is True


def test_argv_op_executes_with_options_json(capsys) -> None:
    session = _session()
    session.add_set("tech", ["A1", "A2"])
    argv = ["--op", "session_summary", "--options", '{"include_sets": false}']
    assert operator.main(argv, session=session) == 0
    out = capsys.readouterr().out
    assert "Session summary" in out
    assert "tech" in out
    argv = ["--op", "session_summary", "--options", '{"include_sets": true}', "--json"]
    assert operator.main(argv, session=session) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["error_code"] is None
    assert payload["data"]["sets"] == {"tech": 2}
    assert payload["total"] == payload["shown"]


def test_argv_op_help_is_generated(capsys) -> None:
    assert operator.main(["--op", "session_summary", "--help"]) == 0
    out = capsys.readouterr().out
    assert "include_sets" in out
    assert "Selects whether named working sets are listed" in out
    assert "True" in out
    assert "--op session_summary --options" in out


def test_runpy_route_sibling_result_and_refusal() -> None:
    repo = TESTS_ROOT.parent
    done = subprocess.run(
        [sys.executable, "run.py", "fetch", "--op", "vars", "--json"],
        cwd=repo,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert done.returncode == 0, done.stderr
    payload = json.loads(done.stdout)
    assert payload["kind"] == "grid"
    assert payload["error_code"] is None
    assert payload["message"] is None
    refused = subprocess.run(
        [
            sys.executable,
            "run.py",
            "fetch",
            "--op",
            "seed_query",
            "--options",
            '{"limit": 5}',
            "--json",
        ],
        cwd=repo,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert refused.returncode == 1, refused.stderr
    payload = json.loads(refused.stdout)
    assert payload["error_code"] == "refused"
    assert "no constraining input" in payload["message"]


def test_argv_unknown_op_and_bad_options(capsys) -> None:
    assert operator.main(["--op", "nope", "--json"]) == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["error_code"] == "unknown_operation"
    assert operator.main(["--op", "session_summary", "--options", "{bad"]) == 1
    assert "invalid_options" in capsys.readouterr().out
    argv = ["--op", "session_summary", "--options", '{"bogus": 1}', "--json"]
    assert operator.main(argv) == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["error_code"] == "invalid_options"


def test_argv_fetch_vocabulary_dispatches_to_step1_cli(monkeypatch, capsys) -> None:
    calls: list[list[str]] = []

    def fake_cli_main(argv: list[str]) -> int:
        calls.append(argv)
        print("step1 cli")
        return 0

    monkeypatch.setattr(cli, "main", fake_cli_main)
    assert operator.main(["--forms", "10-K", "--mode", "fast"]) == 0
    assert calls == [["--forms", "10-K", "--mode", "fast"]]
    assert "step1 cli" in capsys.readouterr().out


def _patch_package_status(monkeypatch, tmp_path, *, tree: bool, archive: bool):
    from edgar_sec.foundation.runtime import paths

    taxonomy_dir = tmp_path / "taxonomy"
    status = paths.PackageDataStatus(
        taxonomy_dir=taxonomy_dir,
        taxonomy_dir_present=tree,
        archive_dir=taxonomy_dir / "archive",
        archive_dir_present=archive,
    )
    monkeypatch.setattr(paths, "package_data_status", lambda: status)
    monkeypatch.setattr(paths, "resolve_paths", lambda: None)
    return status


def test_startup_error_absent_archive_is_not_a_refusal(monkeypatch, tmp_path) -> None:
    from edgar_sec.apps.client.operator import operator_argv

    _patch_package_status(monkeypatch, tmp_path, tree=True, archive=False)
    assert operator_argv._startup_error() is None


def test_startup_error_missing_tree_names_the_missing_slices(
    monkeypatch, tmp_path
) -> None:
    from edgar_sec.apps.client.operator import operator_argv

    status = _patch_package_status(monkeypatch, tmp_path, tree=False, archive=False)
    error = operator_argv._startup_error()
    assert error is not None
    assert str(status.taxonomy_dir) in error
    assert str(status.archive_dir) in error
    assert "reinstall" not in error


def test_main_starts_with_present_tree_and_absent_archive(
    monkeypatch, tmp_path, capsys
) -> None:
    _patch_package_status(monkeypatch, tmp_path, tree=True, archive=False)
    argv = ["--op", "session_summary", "--json"]
    assert operator.main(argv, session=_session()) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["error_code"] is None


def test_main_refuses_a_missing_tree(monkeypatch, tmp_path, capsys) -> None:
    status = _patch_package_status(monkeypatch, tmp_path, tree=False, archive=False)
    argv = ["--op", "session_summary", "--json"]
    assert operator.main(argv, session=_session()) == 2
    err = capsys.readouterr().err
    assert str(status.taxonomy_dir) in err
    assert str(status.archive_dir) in err
    assert "reinstall" not in err


def test_discovery_routes_before_the_startup_check(monkeypatch, capsys) -> None:
    def forbidden_startup_error():
        raise AssertionError("discovery consulted the startup check")

    monkeypatch.setattr(operator, "_startup_error", forbidden_startup_error)
    assert operator.main(["--list-operations"]) == 0
    assert "session_summary" in capsys.readouterr().out
    assert operator.main(["--op", "session_summary", "--help"]) == 0
    assert "include_sets" in capsys.readouterr().out
    calls: list[list[str]] = []
    monkeypatch.setattr(cli, "main", lambda argv: calls.append(argv) or 0)
    assert operator.main(["--help"]) == 0
    assert calls == [["--help"]]


def test_non_discovery_still_consults_the_startup_check(monkeypatch, capsys) -> None:
    monkeypatch.setattr(operator, "_startup_error", lambda: "refused for test")
    assert operator.main(["--op", "session_summary"], session=_session()) == 2
    assert "refused for test" in capsys.readouterr().err


def test_main_wires_menu_host_with_header(monkeypatch) -> None:
    captured: dict[str, object] = {}

    def fake_entrypoint(title, menu, cli_main, argv, **kwargs):
        captured["title"] = title
        captured["header"] = kwargs["before_menu"]()
        resolved = menu() if callable(menu) else menu
        captured["labels"] = [
            item.label for item in resolved if isinstance(item, MenuAction)
        ]
        captured["menu_callable"] = callable(menu)
        return 0

    monkeypatch.setattr(operator, "operator_entrypoint", fake_entrypoint)
    session = _session()
    session.add_set("tech", ["A1"])
    assert operator.main([], session=session) == 0
    assert captured["title"] == operator.MENU_TITLE
    assert captured["menu_callable"] is True
    assert "current set: tech (1)" in str(captured["header"])
    assert "Session summary" in list(captured["labels"])


def test_menu_action_executes_and_renders(capsys) -> None:
    session = _session()
    menu = operator.build_operator_menu(session)
    action = next(
        item
        for item in menu
        if isinstance(item, MenuAction) and item.label == "Session summary"
    )
    action.callback()
    out = capsys.readouterr().out
    assert "Session summary" in out
    assert "mode" in out

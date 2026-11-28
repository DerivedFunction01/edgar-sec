"""Tests for the denylist scanner's provisioning and withholding."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from edgar_sec.foundation.scanners import ALL_SCANNERS
from edgar_sec.foundation.scanners.base import SEVERITY_ERROR, SEVERITY_NOTICE
from edgar_sec.foundation.scanners.content import denylist
from edgar_sec.foundation.scanners.content.denylist import scan_tree

LITERAL = "Zxqwv Testperson"
ENV_VAR = "STARTER_DENYLIST_FILE"


def _write(root: Path, relpath: str, text: str) -> None:
    path = root / relpath
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


@pytest.fixture(autouse=True)
def _no_provisioning(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(ENV_VAR, raising=False)


def test_unprovisioned_reports_nothing(tmp_path: Path) -> None:
    _write(tmp_path, "note.md", "plain text\n")
    assert scan_tree(tmp_path) == []


def test_env_provisioned_literal_is_an_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _write(tmp_path, "list.txt", LITERAL + "\n")
    _write(tmp_path, "note.md", f"ask {LITERAL} about it\n")
    monkeypatch.setenv(ENV_VAR, str(tmp_path / "list.txt"))
    findings = scan_tree(tmp_path)
    errors = [f for f in findings if f.severity == SEVERITY_ERROR]
    assert len(errors) == 1
    assert errors[0].path == "note.md"
    assert errors[0].line == 1
    for finding in findings:
        assert LITERAL not in str(finding)


def test_denylist_file_itself_is_never_scanned(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _write(tmp_path, "list.txt", LITERAL + "\n")
    monkeypatch.setenv(ENV_VAR, str(tmp_path / "list.txt"))
    assert scan_tree(tmp_path) == []


def test_unreadable_env_path_does_not_fall_back(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _write(tmp_path, "var/config/denylist.txt", LITERAL + "\n")
    _write(tmp_path, "note.md", f"ask {LITERAL} about it\n")
    monkeypatch.setenv(ENV_VAR, str(tmp_path / "missing.txt"))
    assert scan_tree(tmp_path) == []


def test_default_path_provisioned(tmp_path: Path) -> None:
    _write(tmp_path, "var/config/denylist.txt", LITERAL + "\n")
    _write(tmp_path, "note.md", f"ask {LITERAL} about it\n")
    findings = scan_tree(tmp_path)
    errors = [f for f in findings if f.severity == SEVERITY_ERROR]
    assert len(errors) == 1


def test_scanner_is_registered() -> None:
    assert denylist.SCANNER in ALL_SCANNERS
    assert "denylist" in {scanner.name for scanner in ALL_SCANNERS}


LITERAL_B = "Qjvbn Othername"
COMPANION_NAME = "denylist-acceptances"


def _plant_two(tmp_path: Path) -> Path:
    plant = tmp_path / "list.txt"
    plant.write_text(LITERAL + "\n" + LITERAL_B + "\n", encoding="utf-8")
    return plant


def _companion(tmp_path: Path, plant: Path, entries: list[str]) -> None:
    digest = hashlib.sha256(plant.read_bytes()).hexdigest()
    text = "\n".join([digest, *entries]) + "\n"
    _write(tmp_path, COMPANION_NAME, text)


def _errors(findings: list) -> list:
    return [f for f in findings if f.severity == SEVERITY_ERROR]


def _notices(findings: list) -> list:
    return [f for f in findings if f.severity == SEVERITY_NOTICE]


def test_accepted_finding_is_a_notice_not_an_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plant = _plant_two(tmp_path)
    _write(tmp_path, "note.md", f"ask {LITERAL} about it\n")
    _write(tmp_path, "other.md", f"ask {LITERAL_B} about it\n")
    _write(tmp_path, "third.md", f"ask {LITERAL} about it\n")
    _companion(tmp_path, plant, ["note.md\t1"])
    monkeypatch.setenv(ENV_VAR, str(plant))
    findings = scan_tree(tmp_path)
    notices = _notices(findings)
    errors = _errors(findings)
    assert len(notices) == 1
    assert notices[0].path == "note.md"
    assert "list line 1" in notices[0].message
    assert sorted(f.path for f in errors) == ["other.md", "third.md"]
    for finding in findings:
        assert LITERAL not in str(finding)
        assert LITERAL_B not in str(finding)


def test_unaccepted_line_in_same_file_still_errors(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plant = _plant_two(tmp_path)
    _write(tmp_path, "note.md", f"{LITERAL}\n{LITERAL_B}\n")
    _companion(tmp_path, plant, ["note.md\t1"])
    monkeypatch.setenv(ENV_VAR, str(plant))
    findings = scan_tree(tmp_path)
    assert len(_notices(findings)) == 1
    errors = _errors(findings)
    assert len(errors) == 1
    assert errors[0].line == 2


def test_every_suppressed_pair_is_reported(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plant = _plant_two(tmp_path)
    _write(tmp_path, "note.md", f"{LITERAL}\nagain {LITERAL}\n")
    _companion(tmp_path, plant, ["note.md\t1"])
    monkeypatch.setenv(ENV_VAR, str(plant))
    findings = scan_tree(tmp_path)
    assert _errors(findings) == []
    notices = _notices(findings)
    assert len(notices) == 2
    assert [f.line for f in notices] == [1, 2]


def test_companion_sha_mismatch_fails_closed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plant = _plant_two(tmp_path)
    _write(tmp_path, "note.md", f"ask {LITERAL} about it\n")
    wrong = hashlib.sha256(b"some other plant").hexdigest()
    _write(tmp_path, COMPANION_NAME, wrong + "\nnote.md\t1\n")
    monkeypatch.setenv(ENV_VAR, str(plant))
    findings = scan_tree(tmp_path)
    assert _notices(findings) == []
    assert len(_errors(findings)) == 1


def test_malformed_companion_fails_closed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plant = _plant_two(tmp_path)
    _write(tmp_path, "note.md", f"ask {LITERAL} about it\n")
    _companion(tmp_path, plant, ["not-a-pair"])
    monkeypatch.setenv(ENV_VAR, str(plant))
    findings = scan_tree(tmp_path)
    assert _notices(findings) == []
    assert len(_errors(findings)) == 1


def test_companion_first_line_must_be_a_sha(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plant = _plant_two(tmp_path)
    _write(tmp_path, "note.md", f"ask {LITERAL} about it\n")
    _write(tmp_path, COMPANION_NAME, "not-a-sha\nnote.md\t1\n")
    monkeypatch.setenv(ENV_VAR, str(plant))
    findings = scan_tree(tmp_path)
    assert _notices(findings) == []
    assert len(_errors(findings)) == 1


def test_no_companion_no_notices(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plant = _plant_two(tmp_path)
    _write(tmp_path, "note.md", f"ask {LITERAL} about it\n")
    monkeypatch.setenv(ENV_VAR, str(plant))
    findings = scan_tree(tmp_path)
    assert _notices(findings) == []
    assert len(_errors(findings)) == 1

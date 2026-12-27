"""The publish script's spec, naming, and index checks."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

import pytest

from edgar_sec.tools.packaging.publish import (
    DEFAULT_SPEC,
    PublishError,
    load_target,
    published_versions,
    resolve_token,
    wheel_identity,
    with_distribution_name,
)


def test_the_spec_declares_a_name_per_repository() -> None:
    testpypi = load_target(DEFAULT_SPEC, "testpypi")
    pypi = load_target(DEFAULT_SPEC, "pypi")

    assert testpypi.package_name == "edgar-sec"
    assert "test.pypi.org" in testpypi.upload_url
    assert pypi.package_name != testpypi.package_name
    assert "upload.pypi.org" in pypi.upload_url
    assert testpypi.token_env != pypi.token_env


def test_an_undeclared_repository_is_refused() -> None:
    with pytest.raises(PublishError):
        load_target(DEFAULT_SPEC, "nowhere")


def test_the_name_rewrite_touches_only_the_project_name() -> None:
    text = '[build-system]\nrequires = []\n\n[project]\nname = "edgar-sec"\n'

    rewritten = with_distribution_name(text, "edgar-sec-engine")

    assert 'name = "edgar-sec-engine"' in rewritten
    assert rewritten.count("edgar-sec-engine") == 1


def test_a_nameless_pyproject_is_refused() -> None:
    with pytest.raises(PublishError):
        with_distribution_name("[project]\n", "edgar-sec-engine")


def test_published_versions_reads_the_index_releases() -> None:
    target = load_target(DEFAULT_SPEC, "testpypi")
    body = json.dumps({"releases": {"2.0.0": [], "2.1.0": []}}).encode()

    versions = published_versions(target, fetch=lambda _i, _n: (200, body))

    assert versions == {"2.0.0", "2.1.0"}


def test_published_versions_treats_404_as_a_new_project() -> None:
    target = load_target(DEFAULT_SPEC, "testpypi")

    assert published_versions(target, fetch=lambda _i, _n: (404, b"")) is None


def test_published_versions_refuses_other_http_errors() -> None:
    target = load_target(DEFAULT_SPEC, "testpypi")

    with pytest.raises(PublishError):
        published_versions(target, fetch=lambda _i, _n: (500, b""))


def test_resolve_token_reads_the_process_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    target = load_target(DEFAULT_SPEC, "testpypi")
    monkeypatch.setenv("TESTPYPI_API_TOKEN", "pypi-test-token")

    assert resolve_token(target, None) == "pypi-test-token"


def test_resolve_token_reads_the_env_file(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    target = load_target(DEFAULT_SPEC, "pypi")
    env_file = tmp_path / ".env"
    env_file.write_text("PYPI_API_TOKEN=pypi-file-token\n", encoding="utf-8")
    monkeypatch.delenv("PYPI_API_TOKEN", raising=False)

    assert resolve_token(target, env_file) == "pypi-file-token"


def test_resolve_token_without_a_token_is_refused(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    target = load_target(DEFAULT_SPEC, "testpypi")
    monkeypatch.delenv("TESTPYPI_API_TOKEN", raising=False)
    monkeypatch.delenv("PYPI_API_TOKEN", raising=False)

    with pytest.raises(PublishError):
        resolve_token(target, tmp_path / "absent.env")


def test_wheel_identity_reads_the_metadata(tmp_path: Path) -> None:
    wheel = tmp_path / "edgar_sec_engine-2.0.0-py3-none-any.whl"
    with zipfile.ZipFile(wheel, "w") as archive:
        archive.writestr(
            "edgar_sec_engine-2.0.0.dist-info/METADATA",
            "Metadata-Version: 2.1\nName: edgar-sec-engine\nVersion: 2.0.0\n",
        )

    assert wheel_identity(wheel) == ("edgar-sec-engine", "2.0.0")

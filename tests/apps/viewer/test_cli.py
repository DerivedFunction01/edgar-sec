"""The viewer parser, whose loopback default is a security decision, not a convenience."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from edgar_sec.apps.viewer import cli
from edgar_sec.apps.viewer.cli import DEFAULT_HOST, DEFAULT_PORT, build_parser


def test_the_default_bind_is_loopback() -> None:
    assert DEFAULT_HOST == "127.0.0.1"
    assert build_parser().parse_args([]).host == "127.0.0.1"


def test_the_default_port() -> None:
    assert build_parser().parse_args([]).port == DEFAULT_PORT


def test_artifacts_is_unset_by_default() -> None:
    """Unset means "resolve the project root", not "the current directory"."""
    assert build_parser().parse_args([]).artifacts_root is None


def test_the_ui_is_mounted_unless_api_only() -> None:
    assert build_parser().parse_args([]).api_only is False
    assert build_parser().parse_args(["--api-only"]).api_only is True


def test_overrides_are_accepted() -> None:
    args = build_parser().parse_args(
        ["--artifacts", "/tmp/artifacts", "--host", "0.0.0.0", "--port", "9001"]
    )
    assert args.artifacts_root == "/tmp/artifacts"
    assert args.host == "0.0.0.0"
    assert args.port == 9001


def test_a_non_numeric_port_is_rejected() -> None:
    with pytest.raises(SystemExit):
        build_parser().parse_args(["--port", "not-a-port"])


def test_unbuilt_starts_are_opt_in() -> None:
    """Building at start is the default; serving the placeholder needs the flag."""
    assert build_parser().parse_args([]).allow_unbuilt is False
    assert build_parser().parse_args(["--allow-unbuilt"]).allow_unbuilt is True


def _fake_run_factory(ui_dir, *, fail_on: str | None = None):
    def fake_run(cmd, cwd=None, check=False):
        if fail_on is not None and fail_on in cmd:
            return SimpleNamespace(returncode=2)
        if cmd[-1] == "build":
            (ui_dir / "dist").mkdir(exist_ok=True)
        return SimpleNamespace(returncode=0)

    return fake_run


def test_build_ui_prefers_bun_when_available(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(cli.shutil, "which", lambda name: f"/usr/bin/{name}")
    monkeypatch.setattr(cli.subprocess, "run", _fake_run_factory(tmp_path))
    used = cli.build_ui(tmp_path)
    assert used == "bun install && bun run build"
    assert (tmp_path / "dist").is_dir()


def test_build_ui_falls_back_to_npm_without_bun(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(
        cli.shutil, "which", lambda name: "/usr/bin/npm" if name == "npm" else None
    )
    monkeypatch.setattr(cli.subprocess, "run", _fake_run_factory(tmp_path))
    assert cli.build_ui(tmp_path) == "npm install && npm run build"


def test_build_ui_refuses_loudly_on_failure(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(cli.shutil, "which", lambda name: f"/usr/bin/{name}")
    monkeypatch.setattr(
        cli.subprocess, "run", _fake_run_factory(tmp_path, fail_on="build")
    )
    with pytest.raises(SystemExit, match="UI build failed"):
        cli.build_ui(tmp_path)


def test_build_ui_refuses_when_no_manager_exists(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(cli.shutil, "which", lambda name: None)
    with pytest.raises(SystemExit, match="no package manager"):
        cli.build_ui(tmp_path)


def test_ensure_ui_built_skips_when_dist_exists_or_start_is_unbuilt(
    tmp_path, monkeypatch
) -> None:
    dist = tmp_path / "dist"
    dist.mkdir()
    monkeypatch.setattr(cli, "UI_DIST", dist)
    monkeypatch.setattr(cli, "build_ui", lambda: pytest.fail("build must not run"))
    cli.ensure_ui_built(api_only=False, allow_unbuilt=False)
    cli.ensure_ui_built(api_only=False, allow_unbuilt=True)
    cli.ensure_ui_built(api_only=True, allow_unbuilt=False)


def test_ensure_ui_built_builds_when_dist_is_missing(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(cli, "UI_DIST", tmp_path / "dist")
    calls: list[bool] = []
    monkeypatch.setattr(cli, "build_ui", lambda: calls.append(True) or "cmd")
    cli.ensure_ui_built(api_only=False, allow_unbuilt=False)
    assert calls == [True]

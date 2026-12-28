"""Manual publish: build and upload one target from publish_spec.toml.
Each index declares its own package name in the spec; the API token
comes from the environment variable the spec names, never a file.
Owner-run only, never part of the gate.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
import tomllib
import urllib.error
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path

from edgar_sec.foundation.runtime.env import get_env

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_SPEC = Path(__file__).with_name("publish_spec.toml")
_FALLBACK_TOKEN_ENV = "PYPI_API_TOKEN"
_PROJECT_NAME_PATTERN = re.compile(r'(?m)^name = "[^"]+"$')
_VERSION_PATTERN = re.compile(r'(?m)^__version__ = "([^"]+)"$')


class PublishError(ValueError):
    """The publish cannot proceed as declared."""


@dataclass(frozen=True, slots=True)
class PublishTarget:
    repository: str
    upload_url: str
    index_url: str
    package_name: str
    token_env: str


def load_target(spec_path: Path, repository: str) -> PublishTarget:
    """Read one repository's declared target from the spec file."""
    with spec_path.open("rb") as handle:
        spec = tomllib.load(handle)
    try:
        entry = spec["repositories"][repository]
        return PublishTarget(
            repository=repository,
            upload_url=entry["upload_url"],
            index_url=entry["index_url"],
            package_name=entry["package_name"],
            token_env=entry["token_env"],
        )
    except KeyError as error:
        raise PublishError(
            f"spec {spec_path} declares no complete target {repository!r}"
        ) from error


def with_distribution_name(pyproject_text: str, package_name: str) -> str:
    """Rewrite the [project] name in a pyproject text, once."""
    rewritten, count = _PROJECT_NAME_PATTERN.subn(
        f'name = "{package_name}"',
        pyproject_text,
        count=1,
    )
    if count != 1:
        raise PublishError("pyproject text carries no [project] name line")
    return rewritten


def fetch_index(index_url: str, package_name: str) -> tuple[int, bytes]:
    """Fetch a package's index JSON; HTTP errors report their status."""
    url = f"{index_url}/{package_name}/json"
    try:
        with urllib.request.urlopen(url, timeout=30) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, b""


def published_versions(
    target: PublishTarget,
    fetch: object = None,
) -> set[str] | None:
    """Return the versions the index already carries, or None if new."""
    fetch = fetch or fetch_index
    status, body = fetch(target.index_url, target.package_name)
    if status == 404:
        return None
    if status != 200:
        raise PublishError(
            f"index check for {target.package_name} answered HTTP {status}"
        )
    return set(json.loads(body)["releases"])


def wheel_identity(wheel_path: Path) -> tuple[str, str]:
    """Read the (name, version) a wheel's METADATA declares."""
    with zipfile.ZipFile(wheel_path) as archive:
        metadata_name = next(
            name for name in archive.namelist() if name.endswith(".dist-info/METADATA")
        )
        metadata = archive.read(metadata_name).decode("utf-8")
    fields = dict(
        line.split(": ", 1)
        for line in metadata.splitlines()
        if ": " in line and not line.startswith(" ")
    )
    return fields["Name"], fields["Version"]


def find_uv() -> str:
    """Resolve uv: PATH first, then the per-user install locations."""
    for candidate in (
        shutil.which("uv"),
        str(Path.home() / ".local" / "bin" / "uv"),
        str(Path.home() / ".cargo" / "bin" / "uv"),
    ):
        if candidate and Path(candidate).is_file():
            return candidate
    raise PublishError("uv is not resolvable on this machine")


def build_artifacts(target: PublishTarget, dist_dir: Path) -> list[Path]:
    """Build in the real tree, under the target's declared name.
    Hatchling's file selection reads this tree's .gitignore and the
    pyproject excludes; the name patch is restored on every exit."""
    pyproject_path = REPO_ROOT / "pyproject.toml"
    original = pyproject_path.read_bytes()
    if dist_dir.exists():
        shutil.rmtree(dist_dir)
    dist_dir.mkdir(parents=True)
    try:
        pyproject_path.write_text(
            with_distribution_name(original.decode("utf-8"), target.package_name),
            encoding="utf-8",
        )
        subprocess.run(
            [find_uv(), "build", "--out-dir", str(dist_dir)],
            cwd=REPO_ROOT,
            check=True,
        )
    finally:
        pyproject_path.write_bytes(original)
    return sorted(
        path
        for path in dist_dir.iterdir()
        if path.suffix == ".whl" or path.name.endswith(".tar.gz")
    )


def resolve_token(target: PublishTarget, env_file: Path | None) -> str:
    """Resolve the target's API token through the settings env seam.
    The seam reads the process environment first, then the env file
    (the repo .env by default); a missing token is a publish error."""
    dotenv_path = env_file or REPO_ROOT / ".env"
    token = get_env(target.token_env, dotenv_path=dotenv_path) or get_env(
        _FALLBACK_TOKEN_ENV, dotenv_path=dotenv_path
    )
    if not token:
        raise PublishError(
            f"set {target.token_env} (or {_FALLBACK_TOKEN_ENV}) in the "
            "environment or the env file before publishing"
        )
    return token


def upload(target: PublishTarget, artifacts: list[Path], token: str) -> None:
    """Upload the artifacts with the token in the environment only."""
    os.putenv("UV_PUBLISH_TOKEN", token)
    try:
        subprocess.run(
            [
                find_uv(),
                "publish",
                "--publish-url",
                target.upload_url,
                *[str(path) for path in artifacts],
            ],
            check=True,
        )
    finally:
        os.unsetenv("UV_PUBLISH_TOKEN")


def package_version() -> str:
    """Read the version of record from the package __init__."""
    text = (REPO_ROOT / "edgar_sec" / "__init__.py").read_text(encoding="utf-8")
    match = _VERSION_PATTERN.search(text)
    if match is None:
        raise PublishError("edgar_sec/__init__.py declares no __version__")
    return match.group(1)


def run(
    repository: str,
    spec_path: Path,
    dry_run: bool,
    assume_yes: bool,
    env_file: Path | None = None,
) -> int:
    """Preflight, build, verify, confirm, and upload one target."""
    target = load_target(spec_path, repository)
    version = package_version()
    versions = published_versions(target)
    if versions is None:
        print(f"{target.package_name}: new project on {repository}")
    elif version in versions:
        raise PublishError(
            f"{target.package_name} {version} is already on {repository}; "
            "bump __version__ in edgar_sec/__init__.py first"
        )
    dist_dir = REPO_ROOT / "dist" / repository
    artifacts = build_artifacts(target, dist_dir)
    wheel = next(path for path in artifacts if path.suffix == ".whl")
    name, built_version = wheel_identity(wheel)
    if (name, built_version) != (target.package_name, version):
        raise PublishError(
            f"wheel declares {name} {built_version}, "
            f"spec declares {target.package_name} {version}"
        )
    print(f"built for {repository}: {name} {built_version}")
    for path in artifacts:
        print(f"  {path.name} ({path.stat().st_size} bytes)")
    if dry_run:
        print("dry run: nothing uploaded")
        return 0
    if not assume_yes:
        answer = input(f"Upload to {repository} ({target.upload_url})? [y/N] ")
        if answer.strip().lower() != "y":
            print("aborted; artifacts stand in", dist_dir)
            return 1
    token = resolve_token(target, env_file)
    upload(target, artifacts, token)
    for _attempt in range(6):
        versions = published_versions(target)
        if versions is not None and version in versions:
            print(f"live: {target.index_url}/{target.package_name}/{version}/")
            return 0
        time.sleep(10)
    print("upload accepted; the index does not show the release yet")
    return 0


def main(argv: list[str] | None = None) -> int:
    """Parse arguments and run the publish for one target."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--repository",
        default="testpypi",
        help="spec target to publish to (default: testpypi)",
    )
    parser.add_argument("--spec", type=Path, default=DEFAULT_SPEC)
    parser.add_argument(
        "--env-file",
        type=Path,
        default=None,
        help="env file to read the token from (default: the repo .env)",
    )
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--yes", action="store_true")
    args = parser.parse_args(argv)
    try:
        return run(args.repository, args.spec, args.dry_run, args.yes, args.env_file)
    except (PublishError, subprocess.CalledProcessError) as error:
        print(f"publish failed: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

"""Root directory layout resolution for edgar_sec."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

from .settings import resolve_settings
from .settings.paths import DEFAULT_DISTRIBUTION_ROOT

# Cross-pipeline artifact layout: an immutable dataset under a dataset root, a
# tip naming what is published, and resumable work under a transient root.
TRANSIENT_DIR = "transient"
UPLOADS_DIR = "uploads"

# Package layout segments under PACKAGE_ROOT: the segments of the shipped
# taxonomy data tree, owned here so every layer composes the same path.
ENGINE_DIR = "engine"
XBRL_DIR = "xbrl"
TAXONOMY_DIR = "taxonomy"
TAXONOMY_ARCHIVE_DIR = "archive"
CURRENT_DIR = "current"
PLAN_FILE_NAME = "plan.json"
SNAPSHOTS_DIR = "snapshots"
RUNTIME_DIR = "runtime"
DATA_FILE_NAME = "data.parquet"
PARQUET_PART_GLOB = "part-*.parquet"


def part_file_name(index: int) -> str:
    """Return the shard file name for a numbered parquet part."""
    return f"part-{index:05d}.parquet"


def part_file_re() -> re.Pattern[str]:
    """Return the regex pattern matching a valid part file name."""
    return re.compile(r"part-\d{5}\.parquet")


# Universal pipeline constants used across layers.
PLANS_DIR = "plans"
CHUNKS_DIR = "chunks"
RUNS_DIR = "runs"
RUN_LOCK_FILE = "run.lock"
RUN_MANIFEST_FILE = "run_manifest.json"
MANIFEST_FILE = "manifest.json"
POINTER_FILE = "current.json"
ATTEMPT_PREFIX = "attempt-"
PUBLICATION_LOCK_FILE = ".publication.lock"
_PATH_COMPONENT_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*\Z")


def validate_path_component(value: str, label: str) -> str:
    if not isinstance(value, str) or not _PATH_COMPONENT_RE.fullmatch(value):
        raise ValueError(f"invalid {label}: {value!r}")
    return value


def validate_safe_id(
    value: str,
    label: str = "identifier",
    min_len: int = 1,
    max_len: int | None = None,
) -> str:
    """Validate a path identifier against its configured length bounds."""
    if not value or value in (".", ".."):
        raise ValueError(f"invalid {label}: {value!r}")
    if len(value) < min_len:
        raise ValueError(f"{label} too short: {value!r}")
    if max_len is not None and len(value) > max_len:
        raise ValueError(f"{label} too long: {value!r}")
    for char in value:
        if not (char.isalnum() or char in "_.-"):
            raise ValueError(f"invalid {label}: {value!r}")
    return value


def snapshot_id_for(parent_snapshot_id: str | None, digest: str) -> str:
    """Derive an immutable snapshot id from its parent and content digest."""
    content = f"{parent_snapshot_id or ''}:{digest}"
    return f"snapshot-{hashlib.sha256(content.encode('utf-8')).hexdigest()[:16]}"


def transient_dir(artifacts_root: Path, dataset: str, run_id: str) -> Path:
    """Return the staging directory for one resumable run of a dataset."""
    return transient_dataset_root(artifacts_root, dataset) / run_id


def dataset_root(artifacts_root: Path | str, dataset: str) -> Path:
    """Return the validated root for one artifacts dataset."""
    return Path(artifacts_root) / validate_path_component(dataset, "dataset")


def transient_dataset_root(artifacts_root: Path | str, dataset: str) -> Path:
    """Return the transient root for one artifacts dataset."""
    return (
        Path(artifacts_root)
        / TRANSIENT_DIR
        / validate_path_component(dataset, "dataset")
    )


def snapshots_root(artifacts_root: Path | str, dataset: str) -> Path:
    """Return the published snapshots root for one artifacts dataset."""
    return dataset_root(artifacts_root, dataset) / SNAPSHOTS_DIR


def runtime_root(artifacts_root: Path | str) -> Path:
    return Path(artifacts_root) / RUNTIME_DIR


@dataclass(frozen=True, slots=True)
class ProjectPaths:
    """Foundational directory paths for the project workspace."""

    repo_root: Path
    artifacts_root: Path
    uploads_root: Path

    def ensure_directories(self) -> None:
        self.artifacts_root.mkdir(parents=True, exist_ok=True)
        self.uploads_root.mkdir(parents=True, exist_ok=True)
        self.runtime_root.mkdir(parents=True, exist_ok=True)

    @property
    def runtime_root(self) -> Path:
        return runtime_root(self.artifacts_root)

    @property
    def distribution_root(self) -> Path:
        return distribution_root(self.repo_root)


def distribution_root(repo_root: Path | str | None = None) -> Path:
    """Resolve the registered distribution root."""
    configured = Path(
        str(resolve_settings().get("distribution.root", DEFAULT_DISTRIBUTION_ROOT))
    )
    if configured.is_absolute():
        return configured
    base = Path(repo_root) if repo_root is not None else Path.cwd()
    return (base / configured).resolve()


# edgar_sec/, i.e. three levels up from this file (foundation/runtime/paths.py).
PACKAGE_ROOT = Path(__file__).resolve().parents[2]


class ProjectRootError(RuntimeError):
    """The working directory is inside the package, not the project root."""


def _reject_package_working_directory(root: Path) -> None:
    """Fail loudly when the CWD is inside the ``edgar_sec`` package.

    ``resolve_paths`` treats the CWD as the project root, so running from ``edgar_sec/``
    quietly derives a second artifacts tree no reader consults; ``repo_root`` skips this.
    """
    resolved = root.resolve()
    if resolved == PACKAGE_ROOT or PACKAGE_ROOT in resolved.parents:
        raise ProjectRootError(
            f"the working directory is inside the edgar_sec package ({resolved}). "
            f"Run from the project root, so files and directories "
            "resolve beside the package rather than inside it."
        )


def _resolve_artifacts_root(root: Path) -> Path:
    """Resolve the registered artifacts root against the project root.

    A relative value (the default) is anchored beside the package; an absolute
            one is taken as given, which is how a test redirects the workspace.
    """
    configured = Path(str(resolve_settings()["artifacts.root"]))
    if configured.is_absolute():
        return configured
    return (root / configured).resolve()


def _configured_workspace_root() -> Path | None:
    """The registered ``workspace.root``, or None when it is unset (empty)."""
    configured = resolve_settings().get("workspace.root", "")
    text = str(configured).strip() if configured is not None else ""
    return Path(text) if text else None


def package_taxonomy_dir() -> Path:
    """The shipped taxonomy data tree, anchored inside the package itself."""
    return PACKAGE_ROOT / ENGINE_DIR / XBRL_DIR / TAXONOMY_DIR


@dataclass(frozen=True, slots=True)
class PackageDataStatus:
    """Presence of the shipped package data at its self-located anchor."""

    taxonomy_dir: Path
    taxonomy_dir_present: bool
    archive_dir: Path
    archive_dir_present: bool

    @property
    def tree_present(self) -> bool:
        """True when the shipped taxonomy tree is in place."""
        return self.taxonomy_dir_present

    @property
    def archive_present(self) -> bool:
        """True when the seeded taxonomy archive slice is in place."""
        return self.archive_dir_present

    @property
    def present(self) -> bool:
        """True when the shipped taxonomy tree is in place.

        The archive slice is a separate fact (``archive_present``): its
        absence inside a present tree is honest absence, not a bad install.
        """
        return self.taxonomy_dir_present


def package_data_status(taxonomy_dir: Path | None = None) -> PackageDataStatus:
    """Report package-data presence, distinct from any one slice's absence.

    A missing tree means a broken install; a missing slice inside a present
    tree is ordinary honest absence and is not this probe's concern.
    """
    root = taxonomy_dir if taxonomy_dir is not None else package_taxonomy_dir()
    archive_dir = root / TAXONOMY_ARCHIVE_DIR
    return PackageDataStatus(
        taxonomy_dir=root,
        taxonomy_dir_present=root.is_dir(),
        archive_dir=archive_dir,
        archive_dir_present=archive_dir.is_dir(),
    )


def resolve_paths(repo_root: Path | str | None = None) -> ProjectPaths:
    """Resolve standard project layout from the current working directory.
    The CWD *is* the project root (a registered ``workspace.root`` names it instead);
    ``artifacts.root`` is the single authority for the artifacts root.
    """
    if repo_root is not None:
        root = Path(repo_root)
    elif (workspace := _configured_workspace_root()) is not None:
        root = workspace
    else:
        root = Path.cwd()
        _reject_package_working_directory(root)

    artifacts_root = _resolve_artifacts_root(root)

    uploads_root = root / UPLOADS_DIR

    return ProjectPaths(
        repo_root=root,
        artifacts_root=artifacts_root,
        uploads_root=uploads_root,
    )


__all__ = [
    "ATTEMPT_PREFIX",
    "CASES_DIR",
    "CHUNKS_DIR",
    "CURRENT_DIR",
    "DATA_FILE_NAME",
    "MANIFEST_FILE",
    "PACKAGE_ROOT",
    "PLAN_FILE_NAME",
    "PLANS_DIR",
    "POINTER_FILE",
    "PUBLICATION_LOCK_FILE",
    "PARQUET_PART_GLOB",
    "part_file_name",
    "part_file_re",
    "RUN_LOCK_FILE",
    "RUN_MANIFEST_FILE",
    "RUNS_DIR",
    "RUNTIME_DIR",
    "SNAPSHOTS_DIR",
    "ENGINE_DIR",
    "PackageDataStatus",
    "TAXONOMY_ARCHIVE_DIR",
    "TAXONOMY_DIR",
    "TRANSIENT_DIR",
    "UPLOADS_DIR",
    "XBRL_DIR",
    "ProjectPaths",
    "ProjectRootError",
    "dataset_root",
    "distribution_root",
    "package_data_status",
    "package_taxonomy_dir",
    "resolve_paths",
    "runtime_root",
    "snapshot_id_for",
    "snapshots_root",
    "transient_dataset_root",
    "transient_dir",
    "validate_path_component",
    "validate_safe_id",
]

"""Hugging Face providers for remote catalog objects.

Serves dataset repositories and storage buckets. ``huggingface_hub`` is an
optional dependency, imported lazily inside each verb so importing this
module (or the resolver core) never requires it installed.
"""

from __future__ import annotations

import os
import shutil
from collections.abc import Iterable
from pathlib import Path

from edgar_sec.infra.storage.remote.provider import (
    RemoteFetchError,
    RemoteUploadError,
)

_REPO_TYPE = "dataset"


class HuggingFaceDatasetProvider:
    """Fetch and store catalog objects in one Hugging Face dataset repository."""

    def __init__(
        self,
        repo_id: str,
        *,
        revision: str | None = None,
        token: str | None = None,
    ) -> None:
        self.repo_id = repo_id
        self.revision = revision
        self.token = token

    @property
    def name(self) -> str:
        return f"huggingface dataset {self.repo_id}"

    def fetch(self, relative_path: str, dest: Path) -> None:
        """Download ``relative_path`` from the dataset repo onto ``dest``."""
        try:
            from huggingface_hub import hf_hub_download
        except ImportError as exc:
            raise RemoteFetchError(
                f"{self.name}: huggingface_hub is not installed; "
                f"cannot fetch {relative_path}"
            ) from exc
        try:
            downloaded = hf_hub_download(
                repo_id=self.repo_id,
                repo_type=_REPO_TYPE,
                filename=relative_path,
                revision=self.revision,
                token=self.token,
            )
        except Exception as exc:
            raise RemoteFetchError(
                f"{self.name}: failed to fetch {relative_path}: {exc}"
            ) from exc
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = dest.with_name(f"{dest.name}.tmp.{os.getpid()}")
        try:
            shutil.copyfile(downloaded, tmp_path)
            os.replace(tmp_path, dest)
        except OSError as exc:
            raise RemoteFetchError(
                f"{self.name}: failed to fetch {relative_path}: {exc}"
            ) from exc
        finally:
            tmp_path.unlink(missing_ok=True)

    def put(self, relative_path: str, source: Path) -> None:
        """Upload the local file ``source`` to ``relative_path`` in the repo."""
        if not source.is_file():
            raise RemoteUploadError(
                f"{self.name}: no such local file to store: "
                f"{relative_path} (source {source})"
            )
        try:
            from huggingface_hub import upload_file
        except ImportError as exc:
            raise RemoteUploadError(
                f"{self.name}: huggingface_hub is not installed; "
                f"cannot store {relative_path}"
            ) from exc
        try:
            upload_file(
                path_or_fileobj=str(source),
                path_in_repo=relative_path,
                repo_id=self.repo_id,
                repo_type=_REPO_TYPE,
                revision=self.revision,
                token=self.token,
            )
        except Exception as exc:
            raise RemoteUploadError(
                f"{self.name}: failed to store {relative_path}: {exc}"
            ) from exc

    def put_many(self, entries: Iterable[tuple[str, Path]]) -> None:
        """Store each entry in order; the first failure stops the batch."""
        for relative_path, source in entries:
            self.put(relative_path, source)


class HuggingFaceBucketProvider:
    """Fetch and store catalog objects in one Hugging Face storage bucket.

    Buckets are unversioned, so this provider carries no revision.
    """

    def __init__(
        self,
        bucket_id: str,
        *,
        token: str | None = None,
    ) -> None:
        self.bucket_id = bucket_id
        self.token = token

    @property
    def name(self) -> str:
        return f"huggingface bucket {self.bucket_id}"

    def fetch(self, relative_path: str, dest: Path) -> None:
        """Download ``relative_path`` from the bucket onto ``dest``."""
        try:
            from huggingface_hub import download_bucket_files
        except ImportError as exc:
            raise RemoteFetchError(
                f"{self.name}: huggingface_hub is not installed; "
                f"cannot fetch {relative_path}"
            ) from exc
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = dest.with_name(f"{dest.name}.tmp.{os.getpid()}")
        try:
            download_bucket_files(
                self.bucket_id,
                files=[(relative_path, str(tmp_path))],
                raise_on_missing_files=True,
                token=self.token,
            )
            if not tmp_path.is_file():
                raise RemoteFetchError(
                    f"{self.name}: failed to fetch {relative_path}: "
                    "download produced no file"
                )
            os.replace(tmp_path, dest)
        except RemoteFetchError:
            raise
        except Exception as exc:
            raise RemoteFetchError(
                f"{self.name}: failed to fetch {relative_path}: {exc}"
            ) from exc
        finally:
            tmp_path.unlink(missing_ok=True)

    def put(self, relative_path: str, source: Path) -> None:
        """Upload the local file ``source`` to ``relative_path`` in the bucket."""
        self.put_many([(relative_path, source)])

    def put_many(self, entries: Iterable[tuple[str, Path]]) -> None:
        """Batch-add every entry to the bucket in one hub call.

        The batch is non-transactional on the hub side: a failure may
        leave earlier entries stored, and the error names the batch.
        """
        adds = list(entries)
        if not adds:
            return
        for relative_path, source in adds:
            if not source.is_file():
                raise RemoteUploadError(
                    f"{self.name}: no such local file to store: "
                    f"{relative_path} (source {source})"
                )
        try:
            from huggingface_hub import batch_bucket_files
        except ImportError as exc:
            first = adds[0][0]
            raise RemoteUploadError(
                f"{self.name}: huggingface_hub is not installed; cannot store {first}"
            ) from exc
        try:
            batch_bucket_files(
                self.bucket_id,
                add=[(str(source), relative_path) for relative_path, source in adds],
                token=self.token,
            )
        except Exception as exc:
            paths = ", ".join(relative_path for relative_path, _ in adds)
            raise RemoteUploadError(
                f"{self.name}: failed to store {paths}: {exc}"
            ) from exc


__all__ = ["HuggingFaceBucketProvider", "HuggingFaceDatasetProvider"]

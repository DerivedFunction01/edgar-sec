"""Offline HTTP doubles: fake session/response and test client builders."""

from __future__ import annotations

import json
import threading
from typing import Any
import urllib.error

from edgar_sec.infra.sec_http.client import SecHttpClient
from edgar_sec.infra.sec_http.rate_limit import RateLimiter
from edgar_sec.infra.sec_http.retry import RetryPolicy
from edgar_sec.pipelines.metadata_sync.core.sec_client import SubmissionsClient


class FakeResponse:
    def __init__(
        self, status_code: int = 200, content: bytes = b"{}", headers: Any = None
    ) -> None:
        self.status_code = status_code
        self.content = content
        self.headers = headers or {}


class FakeSession:
    """Thread-safe because workers fetch concurrently; an unknown URL 404s."""

    def __init__(self) -> None:
        self.payloads: dict[str, Any] = {}
        self.raw: dict[str, bytes] = {}
        self.calls: list[str] = []
        self._lock = threading.Lock()

    def register(self, url: str, payload: Any) -> None:
        with self._lock:
            self.payloads[url] = payload

    def register_bytes(self, url: str, content: bytes) -> None:
        with self._lock:
            self.raw[url] = content

    def get(self, url: str, headers: Any = None, timeout: Any = None) -> FakeResponse:
        with self._lock:
            self.calls.append(url)
            if url in self.raw:
                return FakeResponse(200, self.raw[url])
            if url in self.payloads:
                return FakeResponse(200, json.dumps(self.payloads[url]).encode("utf-8"))
        return FakeResponse(404, b"not found")


class FakeUrlOpenResponse:
    """Context-manager response body for the urllib transport double."""

    def __init__(self, payload: bytes) -> None:
        self._payload = payload

    def __enter__(self) -> "FakeUrlOpenResponse":
        return self

    def __exit__(self, *exc: object) -> None:
        return None

    def read(self) -> bytes:
        return self._payload


class FakeUrlOpen:
    """urllib.request.urlopen double: registered bytes answer, the rest fail.

    An unregistered URL raises ``error`` (a URLError by default).
    """

    def __init__(self, error: Exception | None = None) -> None:
        self.payloads: dict[str, bytes] = {}
        self.calls: list[str] = []
        self.error = error or urllib.error.URLError("offline")

    def register(self, url: str, payload: bytes) -> None:
        self.payloads[url] = payload

    def __call__(self, request: Any) -> FakeUrlOpenResponse:
        url = getattr(request, "full_url", request)
        self.calls.append(str(url))
        if str(url) in self.payloads:
            return FakeUrlOpenResponse(self.payloads[str(url)])
        raise self.error


def build_test_http(session: FakeSession) -> SecHttpClient:
    """Pacing collapses to near-zero; retry, cache, and ledger still run for real."""
    return SecHttpClient(
        user_agent="TestClient/1.0 test@example.com",
        rate_limiter=RateLimiter(min_interval_s=0.001),
        retry_policy=RetryPolicy(max_retries=1, backoff_base_s=0.001, jitter=0.0),
        timeout_s=1.0,
        session_factory=lambda: session,
    )


def build_test_client(session: FakeSession) -> SubmissionsClient:
    return SubmissionsClient(http=build_test_http(session))


__all__ = [
    "FakeResponse",
    "FakeSession",
    "FakeUrlOpen",
    "FakeUrlOpenResponse",
    "build_test_client",
    "build_test_http",
]

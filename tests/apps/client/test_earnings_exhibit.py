"""Tests for the facade earnings-exhibit surface."""

from edgar_sec.apps.client.facade import Edgar
from edgar_sec.apps.client.surfaces import FeedSearchSurfaces


def test_facade_exposes_earnings_exhibit() -> None:
    """The earnings surface lives on the facade mixin, not the facade body."""
    assert Edgar.earnings_exhibit is FeedSearchSurfaces.earnings_exhibit

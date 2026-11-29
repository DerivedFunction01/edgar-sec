"""The derivatives series overlay: combined by construction."""

from edgar_sec.engine.tables.extraction.cascade.derivatives_overlay import (
    compete_filing_with_series,
    derivatives_series,
)
from edgar_sec.engine.tables.extraction.cascade.filing_competition import (
    compete_filing,
)
from edgar_sec.engine.tables.extraction.cascade.geometry.geometry_scoring import (
    CompetitionResult,
)
from edgar_sec.engine.tables.extraction.cascade.geometry.geometry_text import (
    GeometryText,
)


def _result(claims: tuple[str, ...]) -> CompetitionResult:
    return CompetitionResult(claims=claims, contested=(), scores={})


def test_series_carries_host_claims_unchanged():
    geometry = GeometryText(
        caption="derivative instruments",
        stubs=("derivative assets at fair value",),
        table_index=7,
    )
    results = [_result(("balance_sheet",))]
    series = derivatives_series([geometry], results)
    assert len(series) == 1
    assert series[0].table_index == 7
    assert series[0].host_claims == ("balance_sheet",)
    assert "bs-derivative-asset" in series[0].tagging.tags
    assert results[0].claims == ("balance_sheet",)


def test_untagged_geometry_has_no_entry():
    geometry = GeometryText(caption="revenue", stubs=("product revenue",))
    assert derivatives_series([geometry], [_result(("income_statement",))]) == ()


def test_companion_results_are_compete_filings_exactly():
    geometries = [
        GeometryText(
            caption="derivative instruments",
            stubs=("interest rate swap notional amount",),
            table_index=0,
        ),
        GeometryText(caption="revenue", stubs=("product revenue",), table_index=1),
    ]
    results, series = compete_filing_with_series(geometries)
    assert results == compete_filing(geometries)
    assert [entry.table_index for entry in series] == [0]

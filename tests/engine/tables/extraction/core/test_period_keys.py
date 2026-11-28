"""Period keys: the shared line-level period vocabulary."""

from __future__ import annotations

from edgar_sec.engine.tables.extraction.core.text.period_keys import (
    normalized_period_keys,
    period_keys,
    period_keys_with_abbrev,
    priced_years,
    starts_with_period,
    stub_date_key,
    year_month_keys,
)


def test_priced_years_read_the_full_range() -> None:
    assert priced_years("fiscal 2024 and 2100") == ["2024", "2100"]
    assert priced_years("in 1899 and 1900") == ["1900"]


def test_period_keys_carry_a_post_2099_year() -> None:
    assert ("y", "2100") in period_keys("ended december 31, 2100")


def test_starts_with_period_opens_on_a_post_2099_year() -> None:
    assert starts_with_period("2100 | 100")
    assert not starts_with_period("1899 | 100")


def test_period_keys_with_abbrev_counts_only_priced_abbreviations() -> None:
    line = "balance at sept. 30, 2024 and december 31, 2023"
    keys = period_keys_with_abbrev(line, ("sept.",))
    assert ("am", "sept.") in keys
    assert ("m", "december") in keys
    assert ("y", "2024") in keys
    assert ("am", "sept.") not in period_keys_with_abbrev(line, ("oct.",))


def test_normalized_period_keys_expand_against_the_reference_year() -> None:
    assert ("d", "12/31/2024") in normalized_period_keys("12/31/24", 2025)
    assert ("d", "12/31/2024") in normalized_period_keys("12/31/2024", 2025)
    assert ("d", "12/31/24") in normalized_period_keys("12/31/24", None)


def test_stub_date_key_reads_the_priced_stub_shapes() -> None:
    assert stub_date_key("balance, december 31") == (12, 31)
    assert stub_date_key("allowance for credit losses, jan. 1") == (1, 1)
    assert stub_date_key("march 3rd") == (3, 3)
    assert stub_date_key("beginning balance") is None


def test_year_month_keys_read_the_four_priced_shapes() -> None:
    assert year_month_keys("december 31, 2024") == {(2024, 12)}
    assert year_month_keys("december 2024") == {(2024, 12)}
    assert year_month_keys("12/31/2024") == {(2024, 12)}
    assert year_month_keys("2024-12-31") == {(2024, 12)}


def test_year_month_name_legs_read_strict_months_only() -> None:
    assert year_month_keys("dec. 2024") == set()
    assert stub_date_key("balance, dec. 31") == (12, 31)

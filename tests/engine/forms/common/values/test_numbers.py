"""Unit tests for common numbers module."""

import pytest

from edgar_sec.engine.forms.common.values.numbers import (
    clean_numeric,
    extract_schema_number,
    extract_schema_number_or_token,
    format_scaled_number_string,
    normalize_decimal_stripping_currency,
    normalize_integer_stripping_units,
    normalize_schema_decimal,
    normalize_schema_integer,
    normalize_schema_integral_decimal,
    normalize_schema_number,
    parse_scaled_number,
)


def test_clean_numeric_basic_integers_and_floats() -> None:
    assert clean_numeric("5,000") == 5000
    assert clean_numeric("129,323.50") == 129323.50
    assert clean_numeric("0") == 0


def test_clean_numeric_currencies_and_prefixes() -> None:
    assert clean_numeric("$276,487.25") == 276487.25
    assert clean_numeric("€10,000") == 10000
    assert clean_numeric("£8,500.25") == 8500.25
    assert clean_numeric("¥50,000") == 50000
    assert clean_numeric("C$12,000") == 12000
    assert clean_numeric("Up to 6,025") == 6025
    assert clean_numeric("approx. $1,500") == 1500


def test_clean_numeric_negatives_and_nulls() -> None:
    assert clean_numeric("(1,000)") == -1000
    assert clean_numeric("-") is None
    assert clean_numeric("None") is None
    assert clean_numeric("N/A") is None
    assert clean_numeric("") is None
    assert clean_numeric(None) is None


@pytest.mark.parametrize("value", ("", "   ", "-", "--", "none", "n/a", "nil", "null"))
def test_clean_numeric_common_null_markers(value: str) -> None:
    assert clean_numeric(value) is None


def test_parse_scaled_number_basic() -> None:
    assert parse_scaled_number("25,000") == 25000
    assert parse_scaled_number("$612,007.46") == 612007.46
    assert parse_scaled_number("8,405.104") == 8405.104


def test_parse_scaled_number_magnitudes() -> None:
    assert parse_scaled_number("$250M") == 250000000
    assert parse_scaled_number("133.1M") == 133100000
    assert parse_scaled_number("2.5B") == 2500000000
    assert parse_scaled_number("$1.2 billion") == 1200000000
    assert parse_scaled_number("10.5 thousand") == 10500
    assert parse_scaled_number("150 MM") == 150000000


def test_parse_scaled_number_guardrails() -> None:
    assert parse_scaled_number("10b-5") is None
    assert parse_scaled_number("Rule 10b5-1") is None
    assert parse_scaled_number("Form 10-K") is None
    assert parse_scaled_number("1(b)") is None
    assert parse_scaled_number("3(b)") is None
    assert parse_scaled_number("1b") is None
    assert parse_scaled_number("Suite 10B") is None
    assert parse_scaled_number("Apt 1M") is None
    assert parse_scaled_number("Schedule 13D") is None
    assert parse_scaled_number("001-14649") is None
    assert parse_scaled_number("CUSIP 03783310B") is None


def test_format_scaled_number_string() -> None:
    assert format_scaled_number_string("133.1M") == "133100000"
    assert format_scaled_number_string("$250M") == "250000000"
    assert format_scaled_number_string("$612,007.46") == "612007.46"
    assert format_scaled_number_string("invalid") is None


def test_schema_numeric_normalizers_preserve_decimal_precision() -> None:
    assert normalize_schema_decimal("50.0004") == "50.0004"
    assert normalize_schema_decimal("$50.0004") is None
    assert normalize_schema_decimal("10,642,388") == "10642388"
    assert normalize_schema_decimal("-0.00") == "0"
    assert normalize_schema_integer("10,642,388") == "10642388"
    assert normalize_schema_integer("3.5") is None
    assert normalize_schema_integer("10,64,388") is None
    assert normalize_schema_integer("-5") is None


def test_schema_extraction_accepts_whitespace_in_thousands_grouping() -> None:
    assert extract_schema_number("13, 875") == "13875"
    assert extract_schema_number("13,\t875") == "13875"
    assert extract_schema_number_or_token("13, 875") == "13875"
    assert extract_schema_number("13, 87") is None


def test_spaced_thousands_healing_shared_by_normalize_and_extract() -> None:
    # Attested space-corruption specimens heal to the printed digits.
    assert normalize_schema_number("20,621,7 00", integer=True) == "20621700"
    assert normalize_schema_number("20,621,7 00", integer=False) == "20621700"
    assert (
        normalize_schema_number(
            "20,621,7 00", integer=True, extract_leading_number=True
        )
        == "20621700"
    )
    assert normalize_schema_integral_decimal("20,621,7 00") == "20621700"
    assert extract_schema_number("20,621,7 00") == "20621700"
    # The comma-space shape heals identically on both paths, never truncated.
    assert normalize_schema_number("20,621, 700", integer=True) == "20621700"
    assert (
        normalize_schema_number(
            "20,621, 700", integer=True, extract_leading_number=True
        )
        == "20621700"
    )
    assert extract_schema_number("20,621, 700") == "20621700"
    assert (
        normalize_schema_number("20,621,7 00 shares", integer=True, strip_units=True)
        == "20621700"
    )
    # Tab is a separator of the same class and must heal, never crash.
    assert normalize_schema_number("13,\t875", integer=True) == "13875"
    assert normalize_schema_number("20,621,7\t00", integer=True) == "20621700"


def test_spaced_thousands_healing_refuses_nonconforming_shapes() -> None:
    # A short group after a comma-space is not a thousands group.
    assert normalize_schema_number("13, 87", integer=True) is None
    # Healing never invents digits for prose or multi-value text.
    assert normalize_schema_number("20,621,7 00 shares", integer=True) is None
    assert extract_schema_number("13, 87") is None


def test_spaced_thousands_healing_requires_a_split_final_group() -> None:
    # A space splitting the final thousands group heals ("79,6 00").
    assert normalize_schema_number("79,6 00", integer=True) == "79600"
    # A digit-complete head plus a stray tail token (a footnote marker
    # merged by extraction) never glues: its final group is over-long.
    assert normalize_schema_number("7,379731 1", integer=True) is None
    assert (
        normalize_schema_number("7,379731 1", integer=True, extract_leading_number=True)
        is None
    )


def test_spaced_thousands_healing_never_overrides_a_complete_head() -> None:
    # Two complete values in one string keep the leading-number behaviour:
    # the head is already complete, so no cross-value value is fabricated.
    assert (
        normalize_schema_number(
            "5,000 6,000", integer=True, extract_leading_number=True
        )
        == "5000"
    )
    assert normalize_schema_number("1,234 567", integer=True) is None
    assert normalize_schema_number("40 827268", integer=True) is None
    assert extract_schema_number("5,000 6,000") == "5000"


def test_clean_numeric_refuses_partially_consumed_tokens() -> None:
    # Baseline fabricated 206217 from the attested specimen; now refused.
    assert clean_numeric("20,621,7 00") is None
    assert clean_numeric("20,621, 700") is None
    assert clean_numeric("12/31/2024") is None
    assert clean_numeric("5,000 6,000") is None
    # Fully consumed tokens still parse.
    assert clean_numeric("20,621,700") == 20621700
    assert clean_numeric("$1,234.56") == 1234.56


def test_integral_decimal_normalizer_collapses_integral_values() -> None:
    assert normalize_schema_integral_decimal("150000.00") == "150000"
    assert normalize_schema_integral_decimal("150000.50") == "150000.50"
    assert normalize_schema_integral_decimal("$1,234.00", strip_currency=True) == "1234"


def test_policy_partials_strip_units_and_currency() -> None:
    assert normalize_integer_stripping_units("6,025 shares") == 6025
    assert normalize_integer_stripping_units("6,025") == 6025
    assert (
        normalize_integer_stripping_units("6,000,000 Class A Ordinary Shares")
        == 6000000
    )
    assert normalize_integer_stripping_units("298,299 shares") == 298299
    assert normalize_integer_stripping_units("abc") is None
    assert normalize_decimal_stripping_currency("$276,487.25") == "276487.25"
    assert normalize_decimal_stripping_currency("(1,234.50)") == "-1234.50"
    assert normalize_decimal_stripping_currency("-42.5") == "-42.5"
    assert normalize_decimal_stripping_currency("abc") is None


def test_normalize_schema_number_disclaimers_and_leading_numbers() -> None:
    from edgar_sec.engine.forms.common.values.numbers import normalize_schema_number

    val1 = "15,945,410 Beneficial ownership disclaimed pursuant to Rule 13d-4"
    assert (
        normalize_schema_number(val1, integer=True, strip_footnotes=True) == "15945410"
    )

    val2 = "92,407."
    assert normalize_schema_number(val2, integer=True) == "92407"

    val3 = "[**] 404,350"
    assert normalize_schema_number(val3, integer=True) == "404350"

    val4 = "2,672,712 (1) See Item 5"
    assert (
        normalize_schema_number(val4, integer=True, strip_footnotes=True) == "2672712"
    )

    val5 = "9,135,000 shares Series A"
    assert (
        normalize_schema_number(
            val5, integer=True, strip_units=True, extract_leading_number=True
        )
        == "9135000"
    )

    val6 = "1438118 **see Note 1**"
    assert (
        normalize_schema_number(val6, integer=True, strip_footnotes=True) == "1438118"
    )

    val7 = "8.8% (see Item 4)"
    assert (
        normalize_schema_number(
            val7, integer=False, strip_percent=True, strip_footnotes=True
        )
        == "8.8"
    )

    val8 = "41,310 Shares of Common stock"
    assert normalize_schema_number(val8, integer=True, strip_units=True) == "41310"

    val9 = "9,670,510 shares of Common Stock consisting of...\n other entities"
    assert (
        normalize_schema_number(
            val9, integer=True, strip_units=True, extract_leading_number=True
        )
        == "9670510"
    )
    assert (
        normalize_schema_number(
            "; 13.0%(1)",
            integer=False,
            strip_percent=True,
            strip_footnotes=True,
            extract_leading_number=True,
        )
        == "13.0"
    )
    assert (
        normalize_schema_number(
            "4.0%* (See Items 3, 4, 5 and 6)",
            integer=False,
            strip_percent=True,
            strip_footnotes=True,
            extract_leading_number=True,
        )
        == "4.0"
    )
    assert (
        normalize_schema_number(
            "85.3%/2/",
            integer=False,
            strip_percent=True,
            strip_footnotes=True,
            extract_leading_number=True,
        )
        == "85.3"
    )
    assert (
        normalize_schema_number(
            "Less than 1%",
            integer=False,
            strip_percent=True,
            strip_footnotes=True,
        )
        == "0"
    )
    assert (
        normalize_schema_number(
            ".3",
            integer=False,
            strip_percent=True,
        )
        == "0.3"
    )
    assert normalize_schema_number("BENFICIALLY 0", integer=True) == "0"

    val10 = "Approx. 11.6%"
    assert (
        normalize_schema_number(
            val10, integer=False, strip_percent=True, extract_leading_number=True
        )
        == "11.6"
    )

    val11 = "54.2% of total Common Shares,("
    assert (
        normalize_schema_number(
            val11, integer=False, strip_percent=True, extract_leading_number=True
        )
        == "54.2"
    )

    val12 = "8.3% (12,902,921 of 156,157,58)"
    assert (
        normalize_schema_number(
            val12, integer=False, strip_percent=True, extract_leading_number=True
        )
        == "8.3"
    )

    val13 = "Less than 5% (closing filing)"
    assert normalize_schema_number(val13, integer=False, strip_percent=True) == "0"

    val_sub = "* (A) 714,850 (B) 714,850"
    assert (
        normalize_schema_number(
            val_sub,
            integer=True,
            strip_units=True,
            strip_footnotes=True,
            extract_leading_number=True,
        )
        == "714850"
    )

    val_ent = "Riva Capital Partners III, L.P. – 1,458,275 shares"
    assert (
        normalize_schema_number(
            val_ent,
            integer=True,
            strip_units=True,
            strip_footnotes=True,
            extract_leading_number=True,
        )
        == "1458275"
    )

    val_pct = "Riva Capital Partners III, L.P. – 6.89%"
    assert (
        normalize_schema_number(
            val_pct,
            integer=False,
            strip_percent=True,
            strip_footnotes=True,
            extract_leading_number=True,
        )
        == "6.89"
    )


@pytest.mark.parametrize(
    "text",
    [
        "NONE",
        "nil.",
        "None Beneficially Owned",
        "NONE BENEFICIALL Y",
        "NONE ) )",
        ") ) NONE ) )",
    ],
)
def test_zero_markers_normalize_to_zero(text: str) -> None:
    assert normalize_schema_number(text, integer=True) == "0"


def test_prose_starting_with_none_is_not_zero() -> None:
    assert normalize_schema_number("None of the 500 shares", integer=True) is None


def test_closing_percent_and_glued_footnote_normalization() -> None:
    assert normalize_schema_number("<0.1%", integer=False, strip_percent=True) == "0"
    assert (
        normalize_schema_number("less than 5%", integer=False, strip_percent=True)
        == "0"
    )
    assert (
        normalize_schema_number(
            "Approximately 5.3%(4) as of the date of this filing",
            integer=False,
            strip_percent=True,
            extract_leading_number=True,
        )
        == "5.3"
    )


def test_is_narrative_numeric_reference() -> None:
    from edgar_sec.engine.forms.common.values.numbers import (
        is_narrative_numeric_reference,
    )

    assert is_narrative_numeric_reference("See response to Item 4")
    assert is_narrative_numeric_reference("See rows 5 and 6")
    assert is_narrative_numeric_reference("See cover page")
    assert is_narrative_numeric_reference("See line 9 above.")
    assert is_narrative_numeric_reference("Responses to items")
    assert not is_narrative_numeric_reference("123,456")


def test_row_prefixes_and_inlined_names_normalize() -> None:
    assert (
        normalize_schema_number(
            "7. 4,420,895", integer=True, extract_leading_number=True
        )
        == "4420895"
    )
    assert (
        normalize_schema_number(
            "Daniel B. O'Brien 4,420,895", integer=True, extract_leading_number=True
        )
        == "4420895"
    )
    assert (
        normalize_schema_number(
            "Gregg J. Powers 1.18%",
            integer=False,
            strip_percent=True,
            extract_leading_number=True,
        )
        == "1.18"
    )
    assert (
        normalize_schema_number("None 8", integer=True, extract_leading_number=True)
        == "0"
    )
    assert (
        normalize_schema_number("6. 0", integer=True, extract_leading_number=True)
        == "0"
    )
    assert (
        normalize_schema_number(
            "52.0%1,2,3 -",
            integer=False,
            strip_percent=True,
            extract_leading_number=True,
        )
        == "52.0"
    )
    assert (
        normalize_schema_number(
            "177,250,7851,2", integer=True, extract_leading_number=True
        )
        == "177250785"
    )
    assert (
        normalize_schema_number(
            "1,661,1041(1)", integer=True, extract_leading_number=True
        )
        == "1661104"
    )
    assert extract_schema_number("(See Item 5)") is None
    assert (
        normalize_schema_number(
            "Of the 50,129,326 shares... held 5.10%",
            integer=False,
            strip_percent=True,
            extract_leading_number=True,
        )
        == "5.10"
    )
    assert (
        normalize_schema_number(
            "9,953(1))",
            integer=True,
            strip_footnotes=True,
            extract_leading_number=True,
        )
        == "9953"
    )
    assert normalize_schema_number("-", integer=True) == "0"
    assert normalize_schema_number("--", integer=True) == "0"
    assert normalize_schema_number("—", integer=True) == "0"

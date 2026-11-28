"""Witness tests for the shared separator-text home.

Each family's priced form is exercised at the points where the
forms diverge: joins, row hygiene, caption carriage, and the
R1-R5 parameter points of the purity/step reads.
"""

from __future__ import annotations

from edgar_sec.engine.tables.extraction.note_separators.credit_separator_evidence import (
    CreditSeparatorText,
)
from edgar_sec.engine.tables.extraction.note_separators.deferred_tax_separator_evidence import (
    DeferredTaxSeparatorText,
)
from edgar_sec.engine.tables.extraction.note_separators.lease_separator_evidence import (
    LeaseSeparatorText,
    block_purity,
    column_mass_shares,
    period_purity,
    period_step_count,
    stub_ladder_purity,
    year_span_prod,
)
from edgar_sec.engine.tables.extraction.note_separators.separator_text import (
    mass_count,
    stub_cells,
)
from edgar_sec.engine.tables.extraction.note_separators.stock_comp_separator_evidence import (
    StockCompSeparatorText,
    year_span,
)
from edgar_sec.engine.tables.extraction.note_separators.tax_reconciliation_separator_evidence import (
    TaxReconciliationSeparatorText,
)


def test_credit_join_caption_and_stubs():
    text = CreditSeparatorText.from_rows(
        [["Beginning balance", "100"], ["", "Charge-offs", "5"]],
        caption_stack=("Note 5", "Loans"),
    )
    assert text.table_text == "Beginning balance|100\n|Charge-offs|5"
    assert text.drawn == "note 5 loans \n beginning balance|100\n|charge-offs|5"
    assert text.stubs == ("beginning balance", "charge-offs")
    assert text.has_rows


def test_deferred_and_tax_rows_keep_trailing_empties():
    rows = [
        ["Deferred tax assets", "", ""],
        ["", "", ""],
        ["Valuation allowance", "3", ""],
    ]
    deferred = DeferredTaxSeparatorText.from_rows(rows, caption_stack=["Cap"])
    tax = TaxReconciliationSeparatorText.from_rows(rows)
    assert deferred.rows == [
        ["Deferred tax assets", "", ""],
        ["Valuation allowance", "3", ""],
    ]
    assert deferred.rows == tax.rows
    assert deferred.caption_stack == ["Cap"]
    assert deferred.stub_phrases[0] == "deferred tax assets"
    assert tax.stub_phrases == deferred.stub_phrases


def test_stock_rows_keep_all_empty_lines_rows():
    text = StockCompSeparatorText("Header | 2024\n | \nOptions granted | 5")
    assert text.rows == [["Header", "2024"], ["", ""], ["Options granted", "5"]]


def test_lease_rows_pop_trailing_and_carry_prose():
    text = LeaseSeparatorText.from_rows(
        [["Year", "Amount", ""], ["2025", "10", ""], ["", "", ""]],
        caption_stack=("Leases",),
        prose_before="The following table presents maturities",
    )
    assert text.rows == [["Year", "Amount"], ["2025", "10"]]
    assert text.caption_stack == ("Leases",)
    assert text.prose_before.startswith("The following")


def test_r1_r2_purity_denominators_and_numerators():
    text = LeaseSeparatorText(
        "Stub | Amount\n2024 | 1\nNotes payable | 2\nThereafter | 3\nTotal | 4"
    )
    # R2: ladder numerator (year/thereafter/total) over stub cells.
    assert stub_ladder_purity(text) == 0.75
    # R2: anchored-period numerator is narrower on the same cells.
    assert period_purity(text) == 0.75
    # R1: block denominator is the first-to-last-step slice only
    # (3 cells here, against the ladder's 4).
    assert block_purity(text) == 2 / 3
    assert period_step_count(text) == 2


def test_r1_block_excludes_tail_outside_block():
    text = LeaseSeparatorText(
        "Stub | Amount\nRent expense | 1\n2024 | 2\nThereafter | 3\nReconciliation | 4"
    )
    assert block_purity(text) == 1.0
    assert stub_ladder_purity(text) == 0.5


def test_r3_count_form_and_row_scope():
    rows = [["2024"], ["2025"], ["Total"]]
    assert stub_cells(rows, scope="all") == ["2024", "2025", "Total"]
    assert stub_cells(rows, scope="body") == ["2025", "Total"]
    assert mass_count(stub_cells(rows, scope="all"), lambda c: c.isdigit()) == 2


def test_r5_year_span_surfaces():
    lease = LeaseSeparatorText("Year | 2023\n2024 | 1\n2025 | 2")
    assert year_span_prod(lease) == 3
    stock = StockCompSeparatorText("Granted in 2019 | 1\nVested in 2020 | 2")
    assert year_span(stock) == 2


def test_r4_column_mass_shares_foreign_is_largest_single():
    text = LeaseSeparatorText(
        "Stub | Lease A | Foreign B | Foreign C\n"
        "2024 | 30 | 10 | 20\n"
        "2025 | 10 | 30 | 20"
    )
    shares = column_mass_shares(text)
    assert shares is not None
    lease_share, foreign_share = shares
    assert lease_share == 40 / 120
    # Largest single foreign column (40 or 40) over the total,
    # not the foreign sum (80).
    assert foreign_share == 40 / 120

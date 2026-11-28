"""Seat text: the shared construction and its form rows."""

from __future__ import annotations

from types import SimpleNamespace

from edgar_sec.engine.tables.extraction.core.text.seat_text import (
    ADMISSION_FORM,
    ARO_FORM,
    CORE_FORM_FORM,
    CREDIT_FORM,
    DERIVATIVES_FORM,
    EPS_FORM,
    EPS_REFUSAL_FORM,
    FORM_SEPARATION_FORM,
    INVENTORY_FORM,
    LABOR_FORM,
    LEASE_FORM,
    PPE_FORM,
    RESTRUCTURING_FORM,
    ROLLFORWARD_FORM,
    STOCK_COMP_FORM,
    TAX_FORM,
    WARRANTY_FORM,
    SeatText,
    distinct_year_count,
    norml,
)


def test_canonical_rows_strip_pop_and_drop() -> None:
    seat = SeatText(
        form=LEASE_FORM,
        rows=((" A ", "1", ""), ("", ""), ("B", "", "")),
        caption_stack=("Note", "One"),
        prose_before="Lead Prose",
    )
    assert seat.rows == (("A", "1"), ("B",))
    assert seat.caption_text == "note one"
    assert seat.lead == "lead prose"
    assert seat.stub_low == ("a", "b")
    assert seat.stub_text == "a b"
    assert seat.header_text == "a 1"
    assert seat.all_text == "a 1 b"


def test_lease_year_zones_read_stub_and_header() -> None:
    seat = SeatText(form=LEASE_FORM, rows=(("2024", "x"), ("2025", "y")))
    assert seat.year_tokens() == frozenset({"2024", "2025"})
    assert seat.year_count() == 2
    assert distinct_year_count("in 2024 and 2024 and 2025") == 2


def test_ppe_form_carries_no_caption() -> None:
    seat = SeatText(form=PPE_FORM, rows=(("A",),), caption_stack=("Cap",))
    assert seat.caption_text == ""
    assert seat.all_text == "a"


def test_eps_form_lowers_the_prose_after() -> None:
    seat = SeatText(form=EPS_FORM, rows=(), prose_after="Tail Prose")
    assert seat.prose_after == "tail prose"


def test_stock_comp_lead_is_carried_raw() -> None:
    seat = SeatText(
        form=STOCK_COMP_FORM,
        rows=((" A ", ""), ("", "")),
        prose_before="  Mixed Case ",
    )
    assert seat.rows == (("A",),)
    assert seat.lead == "  Mixed Case "


def test_inventory_keeps_trailing_and_empty_rows() -> None:
    seat = SeatText(form=INVENTORY_FORM, rows=((" A ",), (), ("",)))
    assert seat.rows == (("A",), (), ("",))
    assert seat.stubs == ("a", "", "")


def test_aro_lines_are_per_row_joins() -> None:
    seat = SeatText(
        form=ARO_FORM,
        rows=(("a\nb", "c"),),
        caption_stack=("Cap",),
        prose_before="Raw Prose",
    )
    assert seat.lines == ("a\nb | c",)
    assert seat.caption_text == "Cap"
    assert seat.prose == "Raw Prose"


def test_credit_drawn_stubs_and_head_line() -> None:
    seat = SeatText(
        form=CREDIT_FORM,
        rows=(("  Allowance , ", "x"), ("", "y"), (" Beginning balance,", "z")),
        caption_stack=("Note",),
        prose_before="Prose",
    )
    assert seat.drawn == "note \n   allowance , |x\n|y\n beginning balance,|z"
    assert seat.prose == "prose"
    assert seat.stubs == ("allowance", "beginning balance")
    assert seat.head_line == "  allowance ,  | x"


def test_warranty_caps_prose_tail_and_grid() -> None:
    seat = SeatText(
        form=WARRANTY_FORM,
        rows=(("y" * 6005,),),
        caption_stack=("Cap",),
        prose_before="HEAD" + "x" * 6000,
        filing_year=2024,
    )
    assert seat.prose == "x" * 6000
    assert seat.lines == ("y" * 6000,)
    assert seat.caption_text == "Cap"
    assert seat.filing_year == 2024


def test_warranty_empty_grid_splits_to_one_empty_line() -> None:
    seat = SeatText(form=WARRANTY_FORM, rows=())
    assert seat.lines == ("",)


def test_restructuring_carries_the_note_title() -> None:
    seat = SeatText(
        form=RESTRUCTURING_FORM, rows=(("a", "b"),), note_title="Note T"
    )
    assert seat.lines == ("a | b",)
    assert seat.note_title == "Note T"


def test_eps_refusal_folds_cells_and_keeps_empty_rows() -> None:
    form = EPS_REFUSAL_FORM.with_prose_cap(4)
    seat = SeatText(
        form=form,
        rows=(("  ", "2024  "), ("", "")),
        caption_stack=("Note", "X"),
        prose_before="prefix TAIL",
        note=SimpleNamespace(label="Note 3", title="Title"),
    )
    assert seat.rows == (("2024",), ())
    assert seat.row_labels == ("2024", "")
    assert seat.row_texts == ("2024", "")
    assert seat.prose == "tail"
    assert seat.caption_text == "note x"
    assert seat.note_text == "note 3 title"


def test_labor_clean_header_stub_count_and_lead() -> None:
    seat = SeatText(
        form=LABOR_FORM,
        rows=(("H1", "H2"), ("S", "1"), ("T", "2")),
        prose_before="",
    )
    assert seat.header_text == "h1 | h2 | s | 1"
    assert seat.stub_text == "h1 | s | t"
    assert seat.cell_count == 6
    cleaned = SeatText(form=LABOR_FORM, rows=(("a\u200bb",),))
    assert cleaned.rows == (("a b",),)
    lead = SeatText(form=LABOR_FORM, rows=(("  Lead Cell ", "x"),))
    assert lead.lead == "Lead Cell"


def test_tax_stub_text_reads_typed_labels() -> None:
    seat = SeatText(
        form=TAX_FORM,
        typed_labels=(" Total ", "", "Other"),
        prose_before=" Lead ",
    )
    assert seat.stub_text == "total other"
    assert seat.lead == "lead"


def test_core_form_packet_keeps_every_line() -> None:
    seat = SeatText.from_packet(
        {
            "table_text": "a | b\n\n c|d ",
            "caption_stack": ["Cap One"],
            "prose_before": "Prose",
        },
        form=CORE_FORM_FORM,
    )
    assert seat.rows == (("a", "b"), ("",), (" c|d ",))
    assert seat.rows_nb == (("a", "b"), (" c|d ",))
    assert seat.table_norml == "a | b c|d"
    assert seat.all_norml == "a | b c|d cap one prose"
    assert norml("  A  B ") == "a b"


def test_form_separation_packet_drops_blank_lines() -> None:
    seat = SeatText.from_packet(
        {"table_text": " a | b \n\n c|d", "caption_stack": []},
        form=FORM_SEPARATION_FORM,
    )
    assert seat.rows == (("a", "b"), ("c", "d"))
    assert seat.raw_stubs == ("a", "c")
    assert seat.stubs == ("a", "c")
    assert seat.headers == ("a", "b", "c", "d")


def test_rollforward_rows_join_raw() -> None:
    seat = SeatText.from_rows(((" x ", "c"), ("d",)), form=ROLLFORWARD_FORM)
    assert seat.table_text == " x  | c\nd"
    packet = SeatText.from_packet(
        {"table_text": "t", "caption_stack": ["A", "B"]}, form=ROLLFORWARD_FORM
    )
    assert packet.caption_text == "A B"


def test_admission_prose_tail_flat_and_years() -> None:
    seat = SeatText(
        form=ADMISSION_FORM,
        rows=(("2023", "2024"), ("2024", "")),
        caption_stack=("Cap",),
        prose_before="a" * 705,
    )
    assert seat.prose == "a" * 700
    assert seat.flat_text == "2023 2024 2024"
    assert seat.year_tokens() == frozenset({"2023", "2024"})


def test_derivatives_geometry_framing_and_grid() -> None:
    geometry = SimpleNamespace(
        caption=" Cap ",
        notehead="N",
        lead_title="T",
        leadin="L",
        stubs=(" Stub A ",),
        headers=(" H1 ",),
    )
    seat = SeatText.from_geometry(geometry, form=DERIVATIVES_FORM)
    assert seat.framing == ("cap", "n", "t", "l")
    assert seat.stubs == ("stub a",)
    assert seat.headers == ("h1",)
    assert seat.grid == ("stub a",)

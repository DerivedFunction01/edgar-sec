"""Byte-exactness lives or dies here: tables must survive projection unchanged,
and every rule either protects a table or reshapes prose.
"""

from __future__ import annotations

import re

from edgar_sec.engine.document.html.cleaner import CleaningOptions
from edgar_sec.engine.document.html.normalizer import (
    decompose_html_structures,
    normalize_html_document,
)
from tests.support.fixtures import fixture_path


def _tokens(text: str) -> list[str]:
    """The token stream a whitespace-blind tokenizer would read."""
    return re.findall(r"[A-Za-z0-9]+(?:[.,][0-9]+)*|\$|%", text)


TAGGED_TABLE = (
    "<TABLE><TR><TD>  A  </TD><TD>\tB\t</TD></TR>\n"
    "<TR><TD>Widgets</TD><TD>$1,000</TD></TR>\n"
    "  ragged   spacing  </TABLE>"
)


def test_empty_input() -> None:
    assert decompose_html_structures("") == ""


def test_paragraphs_become_blank_line_separated() -> None:
    html = "<p>First paragraph.</p><p>Second paragraph.</p>"
    assert decompose_html_structures(html) == "First paragraph.\n\nSecond paragraph."


def test_headings_and_containers_become_lines() -> None:
    html = "<div><h1>Title</h1><p>First</p><h2>Sub</h2></div>"
    result = decompose_html_structures(html)
    assert "Title" in result
    assert "Sub" in result
    assert result.count("\n") >= 2


def test_inline_tags_do_not_introduce_breaks() -> None:
    html = "<p>a <b>bold</b> and <i>italic</i> word</p>"
    assert decompose_html_structures(html) == "a bold and italic word"


SPACER_DIV = '<div style="display:inline-block;width:6px">&#160;</div>'


def test_inline_block_spacer_divs_join_words() -> None:
    html = f"<div>The{SPACER_DIV}willingness{SPACER_DIV}of{SPACER_DIV}consumers</div>"
    assert decompose_html_structures(html) == "The willingness of consumers"


def test_inline_div_inside_block_joins_surrounding_text() -> None:
    html = '<div>alpha <div style="display:inline">beta</div> gamma</div>'
    assert decompose_html_structures(html) == "alpha beta gamma"


def test_nested_inline_divs_join() -> None:
    html = '<div style="display:inline">a <div style="display:inline">b</div> c</div>'
    assert decompose_html_structures(html) == "a b c"


def test_block_divs_still_break() -> None:
    assert decompose_html_structures("<div>one</div><div>two</div>") == "one\n\ntwo"


def test_inline_div_at_paragraph_boundary_unchanged() -> None:
    html = '<p>first</p><div style="display:inline">loose</div><p>second</p>'
    assert decompose_html_structures(html) == "first\n\nloose\n\nsecond"


def test_unclosed_inline_div_unchanged() -> None:
    html = '<p>x</p><div style="display:inline">dangling'
    assert decompose_html_structures(html) == "x\n\ndangling"


def test_inline_div_wrapping_block_keeps_block_breaks() -> None:
    html = '<div style="display:inline">a <div>block</div> b</div>'
    assert decompose_html_structures(html) == "a\nblock\nb"


def test_double_br_inside_a_paragraph_collapses_to_a_space() -> None:
    """The break stage makes a blank line and the later wrap pass collapses it; only
    a pair sitting *between* block tags survives.
    """
    assert decompose_html_structures("<p>para one<br><br>para two</p>") == (
        "para one para two"
    )


def test_break_pair_between_blocks_becomes_a_paragraph_break() -> None:
    assert decompose_html_structures("<p>a</p><p>b<br><br>c</p>") == "a\n\nb c"


def test_single_br_becomes_a_space() -> None:
    assert decompose_html_structures("<p>one<br>two</p>") == "one two"


def test_entities_are_unescaped() -> None:
    assert decompose_html_structures("<p>a &amp; b</p>") == "a & b"


def test_comments_and_declarations_are_removed() -> None:
    html = "<!DOCTYPE html><!-- hidden --><p>body</p>"
    assert decompose_html_structures(html) == "body"


def test_conditional_comment_wrapping_a_table_keeps_the_table() -> None:
    # Distilled from accession 0001387131-18-001057: conditional comments
    # in PDF-converted filings can open before a table and close after it.
    html = (
        "<p>before</p>"
        "<!--[if IE]><TABLE><TR><TD>S-i</TD></TR></TABLE><![endif]-->"
        "<p>after</p>"
    )
    result = decompose_html_structures(html)
    assert "before" in result
    assert "after" in result
    assert "<TABLE><TR><TD>S-i</TD></TR></TABLE>" in result
    assert "[if IE]" not in result


def test_comment_between_tables_drops_only_the_comment() -> None:
    html = f"{TAGGED_TABLE}<!-- hidden -->{TAGGED_TABLE}"
    result = decompose_html_structures(html)
    assert result.count(TAGGED_TABLE) == 2
    assert "hidden" not in result


def test_prose_rating_token_before_a_table_does_not_swallow_it() -> None:
    # Distilled from accession 0001031235-12-000027: a ratings bucket
    # written "<BBB." reads as a tag open to an ungrammatical strip, whose
    # run crossed the masked table and the shareholder letter after it.
    html = (
        "<p>rated <BBB. and falling</p>"
        f"{TAGGED_TABLE}"
        "<p>Dear Fellow Shareholders: fees > prior year</p>"
    )
    result = decompose_html_structures(html)
    assert TAGGED_TABLE in result
    assert "Dear Fellow Shareholders" in result
    assert "<BBB" in result


def test_prose_rating_token_without_a_table_keeps_the_text() -> None:
    # The silent twin of the same shape: with no table in the span, the
    # strip dropped the prose between "<BBB." and the next ">" quietly.
    html = "<p>rated <BBB. and the fees > 5% threshold held</p>"
    result = decompose_html_structures(html)
    assert result == "rated <BBB. and the fees > 5% threshold held"


def test_prose_angle_shapes_are_not_tags() -> None:
    assert decompose_html_structures("<p>a < b and c > d</p>") == "a < b and c > d"
    assert decompose_html_structures("<p>i <3 this</p>") == "i <3 this"
    html = "<p>rated <BBB, outlook negative</p>"
    assert decompose_html_structures(html) == "rated <BBB, outlook negative"


def test_unfamiliar_tags_still_strip() -> None:
    html = '<p>before</p><frobnicate size="3">inner</frobnicate><p>after</p>'
    assert decompose_html_structures(html) == "before\n\ninner\n\nafter"
    html = '<p><ix:nonNumeric name="x">42</ix:nonNumeric></p>'
    assert decompose_html_structures(html) == "42"
    assert decompose_html_structures("<p>a<custom-tag/>b</p>") == "ab"


def test_tag_fragment_wrapping_a_table_keeps_the_table() -> None:
    # A tag fragment can open before a masked table and close after it;
    # the strip keeps the sentinel, so the span restores byte-for-byte.
    html = f"<p>lead</p><weird {TAGGED_TABLE} tail > prose"
    result = decompose_html_structures(html)
    assert TAGGED_TABLE in result
    assert "prose" in result


def test_nested_divs_unroll() -> None:
    html = "<div><div><div><p>deep</p></div></div></div>"
    assert decompose_html_structures(html) == "deep"


def test_table_bytes_survive_projection_exactly() -> None:
    html = f"before\n{TAGGED_TABLE}\nafter"
    result = decompose_html_structures(html)
    assert TAGGED_TABLE in result


def test_table_entity_content_is_not_unescaped() -> None:
    """The table is masked before unescaping, so its bytes stay untouched."""
    html = "<p>" + TAGGED_TABLE.replace("Widgets", "Wid&amp;gets") + "</p>"
    result = decompose_html_structures(html)
    assert "Wid&amp;gets" in result


def test_prose_around_an_embedded_table_is_kept_on_one_line() -> None:
    html = f"<p>Intro prose {TAGGED_TABLE} trailing prose</p>"
    result = decompose_html_structures(html)
    assert "Intro prose" in result
    assert "trailing prose" in result
    assert TAGGED_TABLE in result


def test_definition_list_bullets_fuse_into_their_description() -> None:
    html = "<dl><dt>&bull;</dt><dd>first item</dd></dl>"
    result = decompose_html_structures(html)
    assert "first item" in result
    assert "\u2022 first item" in result or "• first item" in result


def test_source_line_wraps_collapse_to_spaces() -> None:
    assert decompose_html_structures("<p>one\ntwo</p>") == "one two"


def test_excessive_blank_runs_collapse() -> None:
    result = decompose_html_structures("<p>a</p>\n\n\n\n\n<p>b</p>")
    assert result == "a\n\nb"


def test_raw_newlines_between_adjacent_tables_stay_separate() -> None:
    """Collapsing the separator would fuse two tables onto one line."""
    html = f"{TAGGED_TABLE}\n{TAGGED_TABLE}"
    result = decompose_html_structures(html)
    lines = [line for line in result.split("\n") if line.strip()]
    assert len(lines) >= 2


def test_list_items_become_one_line_each() -> None:
    html = "<ul><li>one</li><li>two</li><li>three</li></ul>"
    lines = [line for line in decompose_html_structures(html).split("\n") if line]
    assert lines == ["one", "two", "three"]


def test_output_is_stripped() -> None:
    assert decompose_html_structures("   <p>body</p>   ") == "body"


def test_malformed_markup_does_not_raise() -> None:
    for html in ("<p>unclosed", "<<>>", "</p></div>", "<p>a</p", ""):
        assert isinstance(decompose_html_structures(html), str)


def _table_html(rows: int = 3) -> str:
    body = "".join(f"<tr><td>Item {i}</td><td>{i * 100}</td></tr>" for i in range(rows))
    return f'<table border="1"><tr><th>Label</th><th>Amount</th></tr>{body}</table>'


def test_normalize_html_document_projects_paragraphs() -> None:
    html = "<html><body><h1>Title</h1><p>First.</p><p>Second.</p></body></html>"
    result = normalize_html_document(html)
    assert "Title" in result
    assert "First." in result
    assert "Second." in result


def test_normalized_html_text_behaves_as_a_string() -> None:
    result = normalize_html_document("<p>body</p>")
    assert isinstance(result, str)
    assert result == "body"
    assert result.strip() == "body"
    assert result.upper() == "BODY"


def test_normalized_html_text_on_empty_input() -> None:
    result = normalize_html_document("")
    assert str(result) == ""
    assert result.table_geometries == ()


def test_normalize_html_document_renders_a_table_to_ascii() -> None:
    result = normalize_html_document(_table_html())
    assert "<TABLE>" in result
    assert "</TABLE>" in result
    assert "Item 0" in result
    assert "<td>" not in result


def test_normalize_html_document_reports_geometry_per_rendered_table() -> None:
    result = normalize_html_document(_table_html())
    assert len(result.table_geometries) == 1
    geometry = result.table_geometries[0]
    assert geometry.table_index == 0
    assert geometry.render_result.confidence > 0.0


def test_geometry_indexes_match_the_tables_in_the_document() -> None:
    result = normalize_html_document(
        _table_html() + "<p>gap</p>" + _table_html() + "<p>gap</p>" + _table_html()
    )
    assert len(result.table_geometries) == 3
    assert [g.table_index for g in result.table_geometries] == [0, 1, 2]


def test_adjacent_tables_fuse_into_one_geometry() -> None:
    """Refusing to fuse would split every row, so a geometry count is not a
    ``<table>`` tag count.
    """
    result = normalize_html_document(_table_html() + _table_html() + _table_html())
    assert len(result.table_geometries) == 1
    assert result.table_geometries[0].table_index == 0


def test_document_without_tables_reports_no_geometry() -> None:
    result = normalize_html_document("<p>no tables here</p>")
    assert result.table_geometries == ()


def test_normalize_html_document_unwraps_a_false_table() -> None:
    """A one-cell layout grid is prose, not a table, so it produces no geometry."""
    html = "<table><tr><td><p>Single narrative cell</p></td></tr></table>"
    result = normalize_html_document(html)
    assert "<TABLE>" not in result
    assert "Single narrative cell" in result


def test_false_table_unwrapping_can_be_disabled_without_skipping_rendering() -> None:
    label = "Number of Shares Beneficially Owned by Each Reporting Person With"
    html = (
        "<table><tr><td colspan='3' rowspan='4'>"
        f"{label}</td><td>7.</td><td>Sole Voting Power 0</td></tr>"
        "<tr><td>8.</td><td>Shared Voting Power 100</td></tr>"
        "<tr><td>9.</td><td>Sole Dispositive Power 0</td></tr>"
        "<tr><td>10.</td><td>Shared Dispositive Power 100</td></tr></table>"
    )

    result = normalize_html_document(html, unwrap_false_tables=False)

    assert "<TABLE>" in result
    assert result.count(label) == 1
    assert all(value in result for value in ("7.", "8.", "9.", "10."))
    assert all(value in result for value in ("Sole Voting Power 0", "100"))
    assert len(result.table_geometries) == 1


def test_injected_cleanup_replaces_the_default_policy() -> None:
    seen: list[str] = []

    def _cleanup(text: str) -> str:
        seen.append(text)
        return text.replace("SECRET", "REDACTED")

    result = normalize_html_document("<p>SECRET value</p>", cleanup_tables=_cleanup)
    assert seen
    assert "REDACTED" in result


def test_hybrid_pre_payload_survives_projection() -> None:
    html = "<html><body><pre>MONOSPACE  COLUMN</pre><p>prose</p></body></html>"
    result = normalize_html_document(html)
    assert "MONOSPACE" in result


def test_normalized_html_text_repr_names_its_geometry() -> None:
    result = normalize_html_document(_table_html())
    assert "NormalizedHtmlText" in repr(result)
    assert "table_geometries" in repr(result)


def test_positioned_fixture_renders_statement_rows_as_single_lines() -> None:
    html = fixture_path("document/positioned_sample.html").read_text(encoding="utf-8")
    result = normalize_html_document(html)
    net_sales = next(line for line in result.split("\n") if "Net sales" in line)
    assert "$ 19,857.2" in net_sales
    assert "$ 20,094.2" in net_sales
    assert result.table_geometries


def test_positioned_fixture_survives_unwrap_disabled_profile() -> None:
    html = fixture_path("document/positioned_sample.html").read_text(encoding="utf-8")
    result = normalize_html_document(html, unwrap_false_tables=False)
    net_sales = next(line for line in result.split("\n") if "Net sales" in line)
    assert "19,857.2" in net_sales


def test_table_document_with_decorative_absolutes_is_unchanged() -> None:
    html = (
        "<div><p>intro</p>"
        '<div style="position:absolute;right:0;top:0;">decoration</div>'
        "<table><tr><td>cell</td></tr></table></div>"
    )
    result = normalize_html_document(html)
    assert "cell" in result
    assert "decoration" in result


def test_normalize_strips_non_displaying_blocks_by_default() -> None:
    html = (
        "<html><head><title>Secret Title</title>"
        "<style>.x{color:red}</style></head>"
        "<body><p>Visible prose.</p><script>var leak = 1;</script></body></html>"
    )
    result = normalize_html_document(html)
    assert "Visible prose." in result
    for gone in ("Secret Title", "color:red", "leak"):
        assert gone not in result


def test_normalize_non_displaying_strip_can_be_deselected() -> None:
    html = (
        "<html><head><title>Kept Title</title></head>"
        "<body><p>Visible prose.</p></body></html>"
    )
    result = normalize_html_document(
        html, options=CleaningOptions(strip_non_displaying=False)
    )
    assert "Kept Title" in result


def test_text_only_render_keeps_the_token_stream_and_drops_geometry() -> None:
    html = f"<p>Revenue was strong.</p>{_table_html()}"
    default = normalize_html_document(html)
    text_only = normalize_html_document(
        html, options=CleaningOptions(build_table_geometry=False)
    )
    assert text_only.table_geometries == ()
    assert len(default.table_geometries) == 1
    assert _tokens(str(text_only)) == _tokens(str(default))
    assert "<TABLE>" in text_only
    assert "Item 0" in text_only


def test_text_only_render_matches_on_the_positioned_fixture() -> None:
    html = fixture_path("document/positioned_sample.html").read_text(encoding="utf-8")
    default = normalize_html_document(html)
    text_only = normalize_html_document(
        html, options=CleaningOptions(build_table_geometry=False)
    )
    assert text_only.table_geometries == ()
    assert _tokens(str(text_only)) == _tokens(str(default))


def test_text_only_render_unwraps_a_false_table() -> None:
    html = "<table><tr><td><p>Single narrative cell</p></td></tr></table>"
    result = normalize_html_document(
        html, options=CleaningOptions(build_table_geometry=False)
    )
    assert "<TABLE>" not in result
    assert "Single narrative cell" in result


def test_reflow_cosmetics_off_keeps_the_token_stream() -> None:
    html = (
        "<div><div><p>alpha<br>beta</p></div></div>"
        "<dl><dt>&bull;</dt><dd>first item</dd></dl>"
        "<div>one</div><div>two</div>"
    )
    default = decompose_html_structures(html)
    plain = decompose_html_structures(html, reflow_cosmetics=False)
    assert _tokens(plain) == _tokens(default)
    via_options = normalize_html_document(
        f"<p>lead</p>{html}", options=CleaningOptions(reflow_cosmetics=False)
    )
    assert _tokens(str(via_options)) == _tokens(
        str(normalize_html_document(f"<p>lead</p>{html}"))
    )


def test_normalize_unclosed_font_soup_completes_with_each_run_once() -> None:
    # The positioned-converter shape that OOM-killed review generate on
    # a filed 424B2: fonts opened per text run, never closed, wrapping
    # each block. The normalize path bounds the formatting scope before
    # parsing, so every run renders exactly once.
    parts = ["<html><body>"]
    serial = 0
    for _ in range(40):
        parts.append("<div>")
        for _ in range(4):
            serial += 1
            parts.append(f'<font style="left: {serial}.5pt">filing text ')
        parts.append("</div>")
    parts.append("</body></html>")
    normalized = normalize_html_document("".join(parts))
    assert str(normalized).count("filing text") == serial

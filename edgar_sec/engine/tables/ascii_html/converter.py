"""Public entry points for converting HTML tables to canonical ASCII.
Geometry is retained rather than discarded because a caller needs to know which rendered line is
which logical row, and that is not recoverable from the text.
"""

from __future__ import annotations

import re

from edgar_sec.engine.document.html.tree import FastHtmlNode, parse_html

from .continuation import detect_table_continuation, fuse_source_tables
from .model.model import (
    DEFAULT_RENDER_BUDGET,
    RenderBudget,
    ResolvedGrid,
    SourceCell,
    SourceTable,
    SpanGroup,
    TableGeometry,
    TableRenderResult,
)
from .quick_grid import quick_extract_table_grid
from .renderer import render_source_table
from .geometry.spans import build_span_matrix, extract_source_table

_RE_TABLE_WRAPPER = re.compile(
    r"<table\b[^>]*>(?P<body>.*)</table\s*>\s*$",
    re.IGNORECASE | re.DOTALL,
)


def convert_html_table(
    table_html: str | bytes | FastHtmlNode,
    *,
    table_index: int = 0,
    budget: RenderBudget = DEFAULT_RENDER_BUDGET,
) -> TableRenderResult:
    """Convert an HTML <table> string, bytes, or FastHtmlNode into canonical ASCII table format."""
    if isinstance(table_html, FastHtmlNode):
        table_node = table_html
    else:
        tree = parse_html(table_html)
        node = tree.css_first("table")
        if node is None:
            empty_grid = ResolvedGrid(
                rows=(),
                column_alignments=(),
                column_widths=(),
                confidence=0.0,
                veto_reasons=("No <table> tag found",),
            )
            return TableRenderResult(
                ascii_text="",
                resolved_grid=empty_grid,
                confidence=0.0,
                diagnostics=("No <table> tag found",),
            )
        table_node = node

    return render_source_table(table_node, table_index=table_index, budget=budget)


def resolve_html_table_grid(
    table_html: str | bytes | FastHtmlNode,
    *,
    table_index: int = 0,
) -> ResolvedGrid:
    """Resolve table rows and spans without calculating visual widths or ASCII output."""
    if isinstance(table_html, FastHtmlNode):
        table_node = table_html
    else:
        tree = parse_html(table_html)
        table_node = tree.css_first("table")
        if table_node is None:
            return ResolvedGrid(
                rows=(),
                column_alignments=(),
                column_widths=(),
                confidence=0.0,
                veto_reasons=("No <table> tag found",),
            )
    return render_source_table(
        table_node,
        table_index=table_index,
        render_ascii=False,
        browser_whitespace=False,
    ).resolved_grid


def _text_only_table_lines(table_node: FastHtmlNode) -> list[str]:
    """Cell texts for one table, rows in DOM order, cells kept apart.
    No span matrix, column widths, header scoring, or geometry object is
    built: each row is its cell texts joined by the column separator.
    """
    lines: list[str] = []
    for row in table_node.css("tr"):
        if row.find_parent("table") != table_node:
            continue
        cells: list[str] = []
        for cell in row.css("td, th"):
            if cell.find_parent("tr") != row:
                continue
            cells.append(" ".join(cell.text(separator=" ").split()))
        if cells and any(cells):
            lines.append("  ".join(cells).strip())
    return lines


def _convert_tables_text_only(
    html_content: str,
    *,
    convert_to_text: bool,
    early_unwrap_false_tables: bool,
) -> tuple[str, tuple[TableGeometry, ...]]:
    """Text-only table conversion: same cell separation, no geometry."""
    tree = parse_html(html_content)
    tables = tree.css("table")
    if not tables:
        if tree.root is None:
            return html_content, ()
        return (
            tree.root.text(separator="\n") if convert_to_text else str(tree),
            (),
        )
    top_tables = [tbl for tbl in tables if tbl.find_parent("table") is None]
    rendered_tables: list[tuple[str, str]] = []
    has_token_prefix = "__SEC_RENDERED_TABLE_" in html_content
    for tbl in top_tables:
        if early_unwrap_false_tables:
            from edgar_sec.engine.tables.false_tables.detector import is_false_grid
            from edgar_sec.engine.tables.false_tables.unwrapper import unwrap_grid

            quick = quick_extract_table_grid(tbl)
            if quick is not None and quick and is_false_grid(quick):
                tbl.raw_node.replace_with(f"\n{unwrap_grid(quick)}\n")
                continue
        lines = _text_only_table_lines(tbl)
        if not lines:
            tbl.decompose()
            continue
        ascii_text = "<TABLE>\n" + "\n".join(lines) + "\n</TABLE>"
        if convert_to_text:
            tbl.raw_node.replace_with(f"\n{ascii_text}\n")
        else:
            token = f"__SEC_RENDERED_TABLE_{len(rendered_tables)}__"
            if has_token_prefix:
                while token in html_content:
                    token += "_"
            rendered_tables.append((token, f"\n{ascii_text}\n"))
            tbl.raw_node.replace_with(token)
    root = tree.root
    if root is None:
        return html_content, ()
    rendered = root.text(separator="\n") if convert_to_text else str(tree)
    if rendered_tables:
        token_map = dict(rendered_tables)
        token_re = re.compile("|".join(re.escape(k) for k in token_map))
        rendered = token_re.sub(lambda m: token_map[m.group(0)], rendered)
    return rendered, ()


def convert_html_tables_to_ascii(
    html_content: str,
    *,
    budget: RenderBudget = DEFAULT_RENDER_BUDGET,
    convert_to_text: bool = True,
    text_only: bool = False,
) -> str:
    """Convert visual HTML tables to ASCII, optionally preserving markup."""
    rendered, _ = convert_html_tables_to_ascii_with_metadata(
        html_content,
        budget=budget,
        convert_to_text=convert_to_text,
        text_only=text_only,
    )
    return rendered


def convert_html_tables_to_ascii_with_metadata(
    html_content: str,
    *,
    budget: RenderBudget = DEFAULT_RENDER_BUDGET,
    convert_to_text: bool = True,
    early_unwrap_false_tables: bool = False,
    text_only: bool = False,
) -> tuple[str, tuple[TableGeometry, ...]]:
    """Convert HTML tables to ASCII, returning text and per-table geometry metadata.
    Wholly-empty decomposed tables are omitted, matching the string output behavior.
    With ``text_only``, no geometry is built and the geometry tuple is empty.
    """
    if text_only:
        return _convert_tables_text_only(
            html_content,
            convert_to_text=convert_to_text,
            early_unwrap_false_tables=early_unwrap_false_tables,
        )
    tree = parse_html(html_content)
    tables = tree.css("table")
    if not tables:
        if tree.root is None:
            return html_content, ()
        return (
            tree.root.text(separator="\n") if convert_to_text else str(tree),
            (),
        )

    top_tables = [tbl for tbl in tables if tbl.find_parent("table") is None]
    if not top_tables:
        return (
            tree.root.text(separator="\n")
            if convert_to_text and tree.root
            else str(tree),
            (),
        )

    _empty_cache: dict[int, bool] = {}

    def _is_empty(tbl: FastHtmlNode) -> bool:
        k = id(tbl.raw_node)
        v = _empty_cache.get(k)
        if v is None:
            v = not tbl.text(strip=True)
            _empty_cache[k] = v
        return v

    # Pre-filter obvious false tables with the fast DOM scan; colspan/rowspan or nested `<table>` hits
    # return None and fall through to full `extract_source_table`.
    is_false_list: list[bool] = [False] * len(top_tables)
    unwrapped_texts: list[str] = [""] * len(top_tables)

    if early_unwrap_false_tables:
        from edgar_sec.engine.tables.false_tables.detector import is_false_grid
        from edgar_sec.engine.tables.false_tables.unwrapper import unwrap_grid

        for i, tbl in enumerate(top_tables):
            quick = quick_extract_table_grid(tbl)
            if quick is not None and quick and is_false_grid(quick):
                is_false_list[i] = True
                unwrapped_texts[i] = unwrap_grid(quick)

    # `None` sentinels mark pre-classified false tables and are always guarded by is_false_list[i].
    source_tables: list[SourceTable | None] = []
    for i, tbl in enumerate(top_tables):
        if is_false_list[i]:
            source_tables.append(None)
        else:
            source_tables.append(extract_source_table(tbl, table_index=i)[0])

    matrix_cache: dict[
        int,
        tuple[
            list[list[SourceCell | None]],
            list[SpanGroup],
            tuple[tuple[str, ...], ...],
        ],
    ] = {}

    def _matrix_and_grid(
        idx: int, source: SourceTable
    ) -> tuple[
        list[list[SourceCell | None]],
        list[SpanGroup],
        tuple[tuple[str, ...], ...],
    ]:
        cached = matrix_cache.get(idx)
        if cached is None:
            matrix, span_groups = build_span_matrix(source)
            grid_rows = tuple(
                tuple(cell.text if cell else "" for cell in row) for row in matrix
            )
            cached = (matrix, span_groups, grid_rows)
            matrix_cache[idx] = cached
        return cached

    if early_unwrap_false_tables:
        from edgar_sec.engine.tables.false_tables.detector import is_false_grid
        from edgar_sec.engine.tables.false_tables.unwrapper import unwrap_grid

        for i, source in enumerate(source_tables):
            if is_false_list[i]:
                continue
            if source is None or not source.rows or _is_empty(top_tables[i]):
                continue
            _, _, grid_rows = _matrix_and_grid(i, source)
            if is_false_grid(grid_rows):
                is_false_list[i] = True
                unwrapped_texts[i] = unwrap_grid(grid_rows)

        for i in range(len(top_tables)):
            if is_false_list[i] or not (
                source_tables[i] is not None and source_tables[i].rows
            ):
                continue
            if (
                i + 1 < len(top_tables)
                and not is_false_list[i + 1]
                and source_tables[i + 1] is not None
                and source_tables[i + 1].rows
            ):
                source_i = source_tables[i]
                assert source_i is not None
                _, _, grid_rows = _matrix_and_grid(i, source_i)
                if is_false_grid(grid_rows, allow_footnote_context=True):
                    is_false_list[i] = True
                    unwrapped_texts[i] = unwrap_grid(grid_rows)

    clusters: list[list[int]] = []
    fused_sources: list[SourceTable] = []

    for i, tbl in enumerate(top_tables):
        if is_false_list[i]:
            tbl.raw_node.replace_with(f"\n{unwrapped_texts[i]}\n")
            continue

        if _is_empty(tbl):
            if not convert_to_text:
                tbl.decompose()
            continue

        source = source_tables[i]
        assert source is not None
        if not source.rows:
            clusters.append([i])
            fused_sources.append(source)
            continue
        if (
            clusters
            and fused_sources[-1].rows
            and len(fused_sources[-1].rows[0]) == len(source.rows[0])
        ):
            prev_idx = clusters[-1][-1]
            prev_tbl = top_tables[prev_idx]
            prev_source = fused_sources[-1]

            intervening_text_pieces = []
            curr = prev_tbl.raw_node.next
            too_far = False
            total_chars = 0
            while curr and curr != tbl.raw_node:
                tag = curr.tag
                if tag == "table":
                    too_far = True
                    break
                t = curr.text(deep=True) or ""
                if t.strip():
                    total_chars += len(t)
                    if total_chars > 100:
                        too_far = True
                        break
                    intervening_text_pieces.append(t)
                curr = curr.next

            if curr != tbl.raw_node:
                too_far = True

            if not too_far:
                intervening_text = " ".join(intervening_text_pieces)
                decision = detect_table_continuation(
                    prev_source, source, intervening_html=intervening_text
                )
                if decision.is_continuation:
                    clusters[-1].append(i)
                    fused_sources[-1] = fuse_source_tables(
                        prev_source, source, decision.header_rows_to_drop
                    )
                    continue
        clusters.append([i])
        fused_sources.append(source)

    rendered_tables: list[tuple[str, str]] = []
    geometries: list[TableGeometry] = []
    has_token_prefix = "__SEC_RENDERED_TABLE_" in html_content

    for cluster_idx, cluster in enumerate(clusters):
        primary_idx = cluster[0]
        primary_tbl = top_tables[primary_idx]
        fused_source = fused_sources[cluster_idx]

        prebuilt = None
        if fused_source is source_tables[primary_idx] and primary_idx in matrix_cache:
            cached_matrix, cached_groups, _ = matrix_cache[primary_idx]
            prebuilt = (cached_matrix, cached_groups)
        res = render_source_table(
            fused_source,
            table_index=len(geometries),
            budget=budget,
            span_matrix=prebuilt,
        )

        for sec_idx in cluster[1:]:
            top_tables[sec_idx].raw_node.replace_with("")

        if res.ascii_text:
            if convert_to_text:
                primary_tbl.raw_node.replace_with(f"\n{res.ascii_text}\n")
            else:
                token = f"__SEC_RENDERED_TABLE_{len(rendered_tables)}__"
                if has_token_prefix:
                    while token in html_content:
                        token += "_"
                rendered_tables.append((token, f"\n{res.ascii_text}\n"))
                primary_tbl.raw_node.replace_with(token)
            geometries.append(
                TableGeometry(
                    table_index=len(geometries),
                    render_result=res,
                )
            )
        elif not convert_to_text:
            if _is_empty(primary_tbl):
                primary_tbl.decompose()
                continue
            token = f"__SEC_RENDERED_TABLE_{len(rendered_tables)}__"
            if has_token_prefix:
                while token in html_content:
                    token += "_"
            raw_html = primary_tbl.raw_node.html or ""
            match = _RE_TABLE_WRAPPER.fullmatch(raw_html)
            inner_html = match.group("body") if match else raw_html
            rendered_tables.append((token, f"\n<TABLE>{inner_html}</TABLE>\n"))
            primary_tbl.raw_node.replace_with(token)
            geometries.append(
                TableGeometry(
                    table_index=len(geometries),
                    render_result=res,
                )
            )

    root = tree.root
    if root is None:
        return html_content, tuple(geometries)
    rendered = root.text(separator="\n") if convert_to_text else str(tree)
    if rendered_tables:
        token_map = dict(rendered_tables)
        token_re = re.compile("|".join(re.escape(k) for k in token_map))
        seen_tokens: set[str] = set()

        def _replace_token(match: re.Match[str]) -> str:
            t = match.group(0)
            seen_tokens.add(t)
            return token_map[t]

        rendered = token_re.sub(_replace_token, rendered)
        if len(seen_tokens) != len(rendered_tables):
            for token, _ in rendered_tables:
                if token not in seen_tokens:
                    raise ValueError(f"rendered table token missing: {token!r}")
    return rendered, tuple(geometries)


__all__ = [
    "convert_html_table",
    "convert_html_tables_to_ascii",
    "convert_html_tables_to_ascii_with_metadata",
    "resolve_html_table_grid",
]

"""HTML structural decomposition into plain text.
A string transform, not a DOM walk: table spans survive byte-for-byte when the tagged table is
masked out first, before entity unescaping, and source wraps collapse before block tags.
"""

from __future__ import annotations

import html as html_lib
import re
from collections.abc import Callable
from typing import Self

from edgar_sec.engine.document.html.cleaner import (
    CleaningOptions,
    bound_formatting_element_scope,
    clean_html_for_parsing,
)
from edgar_sec.engine.document.html.positioned import (
    detect_positioned_layout,
    reconstruct_positioned_html,
)
from edgar_sec.engine.document.html.tags import (
    CONTAINER_BLOCK_TAGS,
    INLINE_TAGS,
    PARAGRAPH_TAGS,
)
from edgar_sec.engine.tables.ascii_html.converter import (
    convert_html_tables_to_ascii_with_metadata,
)
from edgar_sec.engine.tables.ascii_html.model.model import TableGeometry
from edgar_sec.foundation.text.normalize import RE_MULTI_BLANKS
from edgar_sec.engine.tables.false_tables.unwrapper import (
    cleanup_false_tables_with_metadata,
)
from edgar_sec.engine.tables.hybrid.masker import (
    normalize_hybrid_pre_text,
    restore_hybrid_pre_text,
)
from edgar_sec.engine.tables.protection.constants import (
    SENTINEL_PREFIX,
    SENTINEL_SUFFIX,
)
from edgar_sec.engine.tables.protection.tags import (
    find_table_spans,
    mask_tagged_tables,
    restore_tagged_tables,
)
from edgar_sec.foundation.regex.builder import build_alternation
from edgar_sec.foundation.text.normalize import sanitize_unicode_whitespace
from edgar_sec.foundation.text.tokens import is_list_or_bullet_marker

_PARAGRAPH_TAGS_ALT = build_alternation(sorted(PARAGRAPH_TAGS), auto_escape=True)
_CONTAINER_TAGS_ALT = build_alternation(sorted(CONTAINER_BLOCK_TAGS), auto_escape=True)
_INLINE_TAGS_ALT = build_alternation(sorted(INLINE_TAGS), auto_escape=True)

_RE_PARAGRAPH_TAGS = re.compile(rf"</?(?:{_PARAGRAPH_TAGS_ALT})\b[^>]*>", re.IGNORECASE)
_RE_CONTAINER_TAGS = re.compile(rf"</?(?:{_CONTAINER_TAGS_ALT})\b[^>]*>", re.IGNORECASE)
_RE_INLINE_TAGS = re.compile(rf"</?(?:{_INLINE_TAGS_ALT})\b[^>]*>", re.IGNORECASE)
_RE_REMAINING_TAGS = re.compile(r"</?[a-zA-Z][a-zA-Z0-9:-]*(?=[\s/>])[^<>]*>")
_RE_COMMENTS = re.compile(r"<!--.*?-->", re.DOTALL)
_RE_DECLARATIONS = re.compile(r"<!DOCTYPE[^>]*>|<\?[^>]*\?>", re.IGNORECASE | re.DOTALL)
_RE_HORIZONTAL_SPACES = re.compile(r"[^\S\n]+")
_RE_MULTIPLE_NEWLINES = RE_MULTI_BLANKS

_RE_CONSECUTIVE_BR = re.compile(r"(?:<br\s*/?>\s*){2,}", re.IGNORECASE)
_RE_SINGLE_BR = re.compile(r"<br\s*/?>", re.IGNORECASE)
_RE_INLINE_DIV = re.compile(
    r"<div\b([^>]*style=[\x22\x27][^\x22\x27]*display\s*:\s*inline[^\x22\x27]*[\x22\x27][^>]*)>",
    re.IGNORECASE,
)
_RE_NESTED_DIV_OPEN = re.compile(r"<div\b[^>]*>\s*<div\b[^>]*>", re.IGNORECASE)
_RE_NESTED_DIV_CLOSE = re.compile(r"</div>\s*</div>", re.IGNORECASE)
_RE_P_CONTAINER = re.compile(r"<p\b[^>]*>(.*?)</p>", re.DOTALL | re.IGNORECASE)
_RE_DIV_TAG = re.compile(r"</?div\b[^>]*>", re.IGNORECASE)
_RE_RAW_SOURCE_WHITESPACE = re.compile(r"[\r\n\t]+")

_RE_DL_ITEM = re.compile(
    r"<dt\b[^>]*>(.*?)</dt>\s*(<dd\b[^>]*>)",
    re.IGNORECASE | re.DOTALL,
)
_RE_TRAILING_BR_DD = re.compile(r"(?:<br\s*/?>\s*)+(?=</dd>)", re.IGNORECASE)
_RE_TAG_STRIP = re.compile(r"<[^>]+>")

_RE_SENTINEL = re.compile(
    rf"({re.escape(SENTINEL_PREFIX)}\d+{re.escape(SENTINEL_SUFFIX)})"
)

_HEADING_TERMS_ALT = build_alternation(
    ["item", "part", "section", "rule", "paragraph"], auto_escape=True
)
_RE_HEADING_PREFIX = re.compile(rf"\b(?:{_HEADING_TERMS_ALT})\b$", re.IGNORECASE)


def _unify_dl_bullet(match: re.Match[str]) -> str:
    """Fuse a bullet-only ``<dt>`` into the ``<dd>`` that follows it.
    SEC cover pages put a bare glyph in the term slot; leaving it splits one item across two lines.
    """
    dt_content = match.group(1)
    dd_tag = match.group(2)
    clean_dt = _RE_TAG_STRIP.sub("", dt_content).strip()
    if is_list_or_bullet_marker(clean_dt):
        return f"{dd_tag}{clean_dt} "
    return match.group(0)


def _collapse_source_whitespace(match: re.Match[str]) -> str:
    """Collapse one raw source whitespace run outside a table span.
    A run between two masked tables is a rendered separator, so it becomes a newline - as does one before a bullet, except directly after a heading word.
    """
    text = match.string
    start, end = match.span()
    token = text[start:end]
    if not token.isspace():
        return token
    before = text[max(0, start - 40) : start].rstrip()
    after = text[end : min(len(text), end + 50)].lstrip()
    if before.endswith(SENTINEL_SUFFIX) or after.startswith(SENTINEL_PREFIX):
        return "\n"
    first_token = after.split(maxsplit=1)[0] if after else ""
    if first_token and is_list_or_bullet_marker(first_token):
        if _RE_HEADING_PREFIX.search(before):
            return " "
        return "\n"
    return " "


def _drop_comment(match: re.Match[str]) -> str:
    """Drop a comment, keeping any masked table sentinels it straddled.
    PDF-converted filings wrap page furniture in conditional comments, so a comment can open before a masked table and close after it.
    """
    return "\n".join(_RE_SENTINEL.findall(match.group(0)))


def _drop_remaining_tag(match: re.Match[str]) -> str:
    """Drop a leftover tag, keeping any masked table sentinels it straddled.
    A tag fragment can open before a masked table and close after it, and the pattern above cannot rule that shape out on grammar alone.
    """
    return "\n".join(_RE_SENTINEL.findall(match.group(0)))


def _clean_p_content(match: re.Match[str]) -> str:
    """Lift masked tables out of a ``<p>`` while keeping the prose above them.
    A table inside the paragraph's replacement gap would land mid-prose, so the sentinels follow the unified ``<p>``.
    """
    content = match.group(1)
    cleaned = _RE_DIV_TAG.sub(" ", content)

    parts = _RE_SENTINEL.split(cleaned)
    if len(parts) == 1:
        return f"<p>{cleaned}</p>"

    prose_parts = []
    sentinels = []
    for i, part in enumerate(parts):
        if i % 2 == 0:
            if part.strip():
                prose_parts.append(part.strip())
        else:
            sentinels.append(part)

    result_pieces = []
    if prose_parts:
        result_pieces.append(f"<p>{' '.join(prose_parts)}</p>")
    result_pieces.extend(sentinels)
    return "\n\n".join(result_pieces)


def _pair_inline_divs(html: str) -> str:
    """Rewrite inline divs as spans, the opening tag and its matching close together.
    An orphaned ``</div>`` would otherwise reach the container pass as a line break.
    """
    inline_opens = {m.start(): m for m in _RE_INLINE_DIV.finditer(html)}
    if not inline_opens:
        return html
    edits: list[tuple[int, int, str]] = []
    stack: list[tuple[int, int, str] | None] = []
    for tag in _RE_DIV_TAG.finditer(html):
        text = tag.group(0)
        if text.startswith("</"):
            if stack:
                open_edit = stack.pop()
                if open_edit is not None:
                    edits.append(open_edit)
                    edits.append((tag.start(), tag.end(), "</span>"))
        elif not text.endswith("/>"):
            match = inline_opens.get(tag.start())
            if match is None:
                stack.append(None)
            else:
                stack.append((tag.start(), tag.end(), f"<span{match.group(1)}>"))
    edits.extend(edit for edit in stack if edit is not None)
    if not edits:
        return html
    pieces: list[str] = []
    cursor = 0
    for start, end, replacement in sorted(edits):
        pieces.append(html[cursor:start])
        pieces.append(replacement)
        cursor = end
    pieces.append(html[cursor:])
    return "".join(pieces)


def decompose_html_structures(html: str, *, reflow_cosmetics: bool = True) -> str:
    """Decompose block and inline HTML markup into normalized plain text.
    Paragraphs stay cohesive on one line; masked ``<TABLE>`` blocks are restored byte-for-byte.
    With ``reflow_cosmetics`` off, only the token-neutral cosmetic passes skip.
    """
    if not html:
        return ""

    masked, spans = mask_tagged_tables(html)

    masked = html_lib.unescape(masked)
    masked = sanitize_unicode_whitespace(masked)
    masked = _RE_DECLARATIONS.sub("", masked)
    masked = _RE_COMMENTS.sub(_drop_comment, masked)

    if reflow_cosmetics:
        masked = _pair_inline_divs(masked)

        masked = _RE_TRAILING_BR_DD.sub("", masked)
        masked = _RE_CONSECUTIVE_BR.sub("\n\n", masked)
    masked = _RE_SINGLE_BR.sub(" ", masked)

    if reflow_cosmetics:
        for _ in range(3):
            collapsed = _RE_NESTED_DIV_OPEN.sub("<div>", masked)
            collapsed = _RE_NESTED_DIV_CLOSE.sub("</div>", collapsed)
            if collapsed == masked:
                break
            masked = collapsed

        masked = _RE_P_CONTAINER.sub(_clean_p_content, masked)

        masked = _RE_RAW_SOURCE_WHITESPACE.sub(_collapse_source_whitespace, masked)

        masked = _RE_DL_ITEM.sub(_unify_dl_bullet, masked)
    else:
        masked = _RE_RAW_SOURCE_WHITESPACE.sub(" ", masked)
    masked = _RE_PARAGRAPH_TAGS.sub("\n\n", masked)
    masked = _RE_CONTAINER_TAGS.sub("\n", masked)

    masked = _RE_INLINE_TAGS.sub("", masked)
    masked = _RE_REMAINING_TAGS.sub(_drop_remaining_tag, masked)

    if reflow_cosmetics:
        masked = _RE_HORIZONTAL_SPACES.sub(" ", masked)
        lines = [line.strip() for line in masked.split("\n")]
        masked = "\n".join(lines)
        masked = _RE_MULTIPLE_NEWLINES.sub("\n\n", masked)

    if spans:
        masked = restore_tagged_tables(masked, spans)
    return masked.strip()


class NormalizedHtmlText(str):
    """Normalized HTML text carrying the per-table geometry it was rendered from.
    A ``str`` subclass, so every comparison behaves as the plain text would.
    """

    __slots__ = ("_table_geometries",)

    def __new__(
        cls, text: str, table_geometries: tuple[TableGeometry, ...] = ()
    ) -> Self:
        instance = super().__new__(cls, text)
        instance._table_geometries = tuple(table_geometries)
        return instance

    @property
    def table_geometries(self) -> tuple[TableGeometry, ...]:
        """One geometry per table that produced rendered output."""
        return self._table_geometries

    def __repr__(self) -> str:
        return (
            f"NormalizedHtmlText({super().__repr__()!r}, "
            f"table_geometries={self._table_geometries!r})"
        )


def normalize_html_document(
    html: str,
    *,
    cleanup_tables: Callable[[str], str] | None = None,
    unwrap_false_tables: bool = True,
    options: CleaningOptions | None = None,
) -> NormalizedHtmlText:
    """Render an HTML document into normalized text without tree text extraction.
    Tables render while surrounding markup stays serialized, or paragraph cohesion is lost.
    The internal clean is the standing XBRL strip, so the output is XBRL-free.
    """
    if not html:
        return NormalizedHtmlText("", ())

    options = options or CleaningOptions()
    metadata_cleanup = cleanup_tables is None and unwrap_false_tables

    def render(cleaned: str) -> NormalizedHtmlText:
        hybrid = normalize_hybrid_pre_text(cleaned)
        rendered, geometries = convert_html_tables_to_ascii_with_metadata(
            hybrid.text,
            convert_to_text=False,
            early_unwrap_false_tables=metadata_cleanup,
            text_only=not options.build_table_geometry,
        )
        if metadata_cleanup:
            rendered, geometries = cleanup_false_tables_with_metadata(
                rendered, geometries
            )
        elif cleanup_tables is not None:
            rendered = cleanup_tables(rendered)
        normalized = decompose_html_structures(
            rendered, reflow_cosmetics=options.reflow_cosmetics
        )
        if hybrid.protected:
            normalized = restore_hybrid_pre_text(normalized, hybrid.protected)
        return NormalizedHtmlText(normalized, geometries)

    cleaned = clean_html_for_parsing(html, options)
    # Bound formatting scope after the final clean, at the parse seam:
    # every parse below (positioned detection/reconstruction and the
    # table converter) is then linear in the tag count. The pass is not
    # part of the cleaner chain — see its docstring for the glyph-scope
    # reason.
    cleaned = bound_formatting_element_scope(cleaned)
    if detect_positioned_layout(cleaned):
        reconstructed = reconstruct_positioned_html(cleaned)
        if reconstructed != cleaned:
            candidate = render(reconstructed)
            naive = render(cleaned)
            # A materially shorter reconstruction loses to the naive projection.
            if len(candidate) >= 0.9 * len(naive):
                return candidate
            return naive
    return render(cleaned)


__all__ = [
    "CleaningOptions",
    "NormalizedHtmlText",
    "decompose_html_structures",
    "normalize_html_document",
]

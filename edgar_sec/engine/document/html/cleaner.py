"""HTML pre-cleaning: strip transport and presentation noise before DOM work.
Preserved on purpose: symbolic fonts, keyed on by checkbox normalization, plus `colspan`/`rowspan`,
borders, alignment, `width`, and all text. Pass order is a contract - glyphs need unwrapped tags.
"""

from __future__ import annotations

from dataclasses import dataclass
import html as html_lib
import re

from edgar_sec.domain.forms.common.checkmarks import (
    CANONICAL_CHECKED,
    CANONICAL_UNCHECKED,
    font_bullet_glyph_state,
    font_glyph_state,
)
from edgar_sec.engine.document.html.tags import BLOCK_TAGS, NON_DISPLAYING_TAGS
from edgar_sec.foundation.regex.builder import build_alternation
from edgar_sec.foundation.text.normalize import sanitize_unicode_whitespace

# ix:header/ix:hidden hold only XBRL metadata, so they drop whole rather than unwrap.
_RE_IX_HEADER_BLOCK = re.compile(r"(?is)<ix:header\b.*?</ix:header>")
_RE_IX_HIDDEN_BLOCK = re.compile(r"(?is)<ix:hidden\b.*?</ix:hidden>")
_IXBRL_PREFIXES = build_alternation(["ix", "xbrl", "xbrli", "dei", "us-gaap"])
_RE_IXBRL_TAG = re.compile(rf"(?i)</?(?:{_IXBRL_PREFIXES}):[a-z][a-z0-9_.-]*[^>]*>")


# Standard families carry no downstream signal; symbolic fonts do.
_PRESERVED_FAMILIES = ("wingdings 2", "wingdings2", "wingdings", "webdings", "symbol")
_PRESERVED_FAMILIES_ALT = build_alternation(_PRESERVED_FAMILIES, auto_escape=True)
_RE_HAS_PRESERVED_FAMILY = re.compile(rf"(?i)\b(?:{_PRESERVED_FAMILIES_ALT})\b")

_BOX_SPACING_ALT = build_alternation(["margin", "padding"], auto_escape=True)
_TYPOGRAPHY_ALT = build_alternation(
    [
        "line-height",
        "letter-spacing",
        "word-spacing",
        "text-indent",
        "text-decoration",
    ],
    auto_escape=True,
)
_MISC_STYLE_ALT = build_alternation(
    [
        "cursor",
        "z-index",
        "overflow",
        "clear",
        "float",
        "box-sizing",
        "outline",
        "opacity",
    ],
    auto_escape=True,
)
_SIDE_SUFFIX_ALT = build_alternation(
    ["top", "bottom", "left", "right"], auto_escape=True
)

# One combined pass strips non-semantic typography, font, margin, padding, colour and flow
# properties while preserving structural borders, alignment, widths, page breaks, symbolic fonts.
_RE_BENIGN_STYLE_DECL = re.compile(
    r"(?i)(?<![a-z-])(?:"
    rf"(?:font-family|font)\s*:\s*(?!(?:&#?[a-zA-Z0-9]+;|[^;\"'\n>])*(?:{_PRESERVED_FAMILIES_ALT}))[^;\"'\n>]*"
    r"|font-size\s*:[^;\"'\n>]*"
    r"|(?:background-)?color\s*:[^;\"'\n>]*"
    rf"|(?:{_BOX_SPACING_ALT})(?:-(?:{_SIDE_SUFFIX_ALT}))?\s*:[^;\"'\n>]*"
    rf"|(?:{_TYPOGRAPHY_ALT})\s*:[^;\"'\n>]*"
    rf"|(?:{_MISC_STYLE_ALT})\s*:[^;\"'\n>]*"
    r");?"
)

_RE_REDUNDANT_SEPARATORS = re.compile(r";\s*;")
_RE_EMPTY_STYLE_ATTR = re.compile(r'(?i)(?<=[\s"])style\s*=\s*"\s*"')

_RE_TAG_OR_TEXT = re.compile(r"(?is)<!--.*?-->|<[^>]*>|[^<]+")
_RE_STYLE_FONT_FAMILY = re.compile(
    r"(?i)\bfont-family\s*:\s*((?:&#?[a-zA-Z0-9]+;|[^;\"])+)"
    r"|(?<=style=[\"'])\s*((?:&#?[a-zA-Z0-9]+;|[a-z0-9\s,'\"_-])+?)(?:;|\"|'|$)"
)
_RE_STYLE_FONT = re.compile(r"(?i)\bfont\s*:\s*((?:&#?[a-zA-Z0-9]+;|[^;\"])+)")
_RE_FACE_ATTR = re.compile(r"(?i)\bface\s*=\s*(?:\"([^\"]*)\"|'([^']*)'|([^\s>]+))")
_RE_GLYPH = re.compile(r"[\u00a8\u00a3\u00fe\u00fd\u00fc\uf078\uf0a3aSrRnNuUoOxX]")
_RE_NUMERIC_GLYPH_ENTITY = re.compile(r"&#(?:x([0-9a-f]+)|(\d+));?", re.IGNORECASE)

# Named entities for the Latin-1 glyph keys, which filers emit as entities
# (e.g. &uuml;) far more often than as numeric references.
_NAMED_GLYPH_ENTITIES = {
    "pound": "\u00a3",
    "uml": "\u00a8",
    "uuml": "\u00fc",
    "yacute": "\u00fd",
    "thorn": "\u00fe",
}
_NAMED_GLYPH_ALT = build_alternation(list(_NAMED_GLYPH_ENTITIES), auto_escape=True)
_RE_NAMED_GLYPH_ENTITY = re.compile(rf"&({_NAMED_GLYPH_ALT});")
_VOID_TAGS = frozenset(
    {
        "area",
        "base",
        "br",
        "col",
        "embed",
        "hr",
        "img",
        "input",
        "link",
        "meta",
        "param",
        "source",
        "track",
        "wbr",
    }
)


_RE_FONT_TAG = re.compile(r"(?i)<font\b([^>]*)>")
_RE_FONT_ATTRS = re.compile(
    r"""(?i)\s+(?:face=(?:"([^"]*)"|'([^']*)'|([^\s>]+))|(?:size|color)=(?:"[^"]*"|'[^']*'|[^\s>]+))"""
)

_NOISE_ATTRS_ALT = build_alternation(
    ["tabindex", "target", "shape", "coords"], auto_escape=True
)
_RE_NOISE_ATTRS = re.compile(
    rf"(?i)\s+(?:{_NOISE_ATTRS_ALT})=(?:[\"'][^>\"']*[\"']|[^>\s\"']+)"
)

_DECORATIVE_ATTRS_ALT = build_alternation(
    [
        "width",
        "height",
        "border",
        "cellspacing",
        "cellpadding",
        "align",
        "valign",
        "bgcolor",
        "background",
        "style",
        "hspace",
        "vspace",
    ],
    auto_escape=True,
)
_RE_DECORATIVE_ATTR = re.compile(
    rf"""(?i)\s+(?:{_DECORATIVE_ATTRS_ALT})\s*=\s*(?:"[^"]*"|'[^']*'|[^\s>]+)"""
)
_RE_BARE_FONT_TAG = re.compile(r"(?i)</?font\b[^>]*>")
_RE_FONT_CLOSE = re.compile(r"(?i)</font\s*>")


_METADATA_PREFIX_ALT = build_alternation(["mso", "data"], auto_escape=True)
_METADATA_LANG_ALT = build_alternation(["xml:lang", "lang"], auto_escape=True)

_RE_METADATA_ATTR = re.compile(
    rf"""(?i)\s+(?:(?:{_METADATA_PREFIX_ALT})-[a-z0-9_.-]+|(?:{_METADATA_LANG_ALT}))\s*=\s*(?:"[^"]*"|'[^']*')"""
)


def _replace_font_glyphs(text: str, font_family: str) -> str:
    """Expand symbolic-font glyphs inside one text node."""
    stripped = text.strip()
    is_standalone = len(stripped) <= 3

    def replace(match: re.Match[str]) -> str:
        glyph = match.group(0)
        if (
            glyph in {"r", "R", "o", "O", "x", "X", "s", "S", "n", "N", "u", "U", "a"}
            and not is_standalone
        ):
            return glyph
        # A pre-rendered [X] inside a symbolic-font scope must not become [[X]].
        start, end = match.start(), match.end()
        if (
            start > 0
            and end < len(text)
            and text[start - 1] in "[(/"
            and text[end] in "])/"
        ):
            return glyph
        if start >= 2 and end <= len(text) - 2:
            surrounding = text[start - 2 : end + 2]
            if (
                surrounding[0] in "[("
                and surrounding[-1] in "])"
                and surrounding[1] in "xXoOsSrRnNuU"
            ):
                return glyph
        bullet = font_bullet_glyph_state(font_family, glyph)
        if bullet is not None:
            return bullet
        state = font_glyph_state(font_family, glyph)
        if state == "checked":
            return CANONICAL_CHECKED
        if state == "unchecked":
            return CANONICAL_UNCHECKED
        return glyph

    return _RE_GLYPH.sub(replace, text)


def strip_ixbrl_inline_tags(html: str) -> str:
    """Unwrap inline XBRL tags while keeping their inner text content.
    `ix:header` and `ix:hidden` are dropped whole: they are pure metadata.
    """
    if ":" not in html:
        return html
    if "ix:header" in html or "IX:HEADER" in html:
        html = _RE_IX_HEADER_BLOCK.sub(" ", html)
    if "ix:hidden" in html or "IX:HIDDEN" in html:
        html = _RE_IX_HIDDEN_BLOCK.sub(" ", html)
    return _RE_IXBRL_TAG.sub("", html)


def normalize_font_qualified_glyphs(html: str) -> str:
    """Map glyphs only inside text nodes carrying an explicit symbolic font.
    A nested declaration replaces the inherited one, so text under a ``<font face="Arial">`` override is never read as a checkbox.
    """
    if not html:
        return html
    if not _RE_HAS_PRESERVED_FAMILY.search(html):
        return html

    output: list[str] = []
    font_stack: list[str | None] = []
    current_font: str | None = None
    opaque_depth = 0
    for match in _RE_TAG_OR_TEXT.finditer(html):
        token = match.group(0)
        if token[0] != "<":
            if opaque_depth or current_font is None:
                output.append(token)
            else:
                decoded = _RE_NUMERIC_GLYPH_ENTITY.sub(
                    _decode_numeric_glyph_entity, token
                )
                decoded = _RE_NAMED_GLYPH_ENTITY.sub(
                    _decode_named_glyph_entity, decoded
                )
                output.append(_replace_font_glyphs(decoded, current_font))
            continue

        if token.startswith("<!--"):
            output.append(token)
            continue

        is_closing = len(token) > 1 and token[1] == "/"
        output.append(token)

        if is_closing:
            tag_name = (
                token[2:].split()[0].rstrip(">").lower() if len(token) > 2 else ""
            )
            if tag_name in ("script", "style") and opaque_depth:
                opaque_depth -= 1
            if font_stack:
                current_font = font_stack.pop()
            continue

        tag_part = token[1:].split(None, 1)[0].rstrip("/>")
        tag_name = tag_part.lower()
        if tag_name in ("script", "style"):
            opaque_depth += 1
        if tag_name in _VOID_TAGS or token.endswith("/>"):
            continue

        font_stack.append(current_font)
        declared_font: str | None = None
        face_match = _RE_FACE_ATTR.search(token)
        if face_match:
            declared_font = next(
                (value for value in face_match.groups() if value is not None), ""
            ).strip()
        else:
            style_match = _RE_STYLE_FONT_FAMILY.search(token)
            if style_match:
                declared_font = (
                    style_match.group(1) or style_match.group(2) or ""
                ).strip()
            else:
                shorthand_match = _RE_STYLE_FONT.search(token)
                if shorthand_match:
                    declared_font = shorthand_match.group(1).strip()
        if declared_font is not None:
            declared_font = html_lib.unescape(declared_font)
            pres_match = _RE_HAS_PRESERVED_FAMILY.search(declared_font)
            current_font = pres_match.group(0) if pres_match else None

    return "".join(output)


def _decode_numeric_glyph_entity(match: re.Match[str]) -> str:
    value = int(match.group(1), 16) if match.group(1) else int(match.group(2))
    if value > 0x10FFFF:
        return match.group(0)
    glyph = chr(value)
    return glyph if _RE_GLYPH.fullmatch(glyph) else match.group(0)


def _decode_named_glyph_entity(match: re.Match[str]) -> str:
    glyph = _NAMED_GLYPH_ENTITIES[match.group(1)]
    return glyph if _RE_GLYPH.fullmatch(glyph) else match.group(0)


def strip_benign_font_styles(html: str) -> str:
    """Strip redundant standard font and layout declarations from style attributes.
    Symbolic fonts and structural declarations (borders, alignment, width, page breaks, ``display:none``) are never touched.
    """
    if "style=" not in html and "style =" not in html:
        return html
    html = _RE_BENIGN_STYLE_DECL.sub("", html)
    html = _RE_REDUNDANT_SEPARATORS.sub(";", html)
    return _RE_EMPTY_STYLE_ATTR.sub("", html)


def strip_office_metadata_attributes(html: str) -> str:
    """Strip ``mso-*``, ``data-*``, ``xml:lang``, and ``lang`` attributes."""
    if (
        "mso-" not in html
        and "data-" not in html
        and "lang=" not in html
        and "LANG=" not in html
    ):
        return html
    return _RE_METADATA_ATTR.sub("", html)


def strip_font_tag_and_noise_attributes(html: str) -> str:
    """Strip obsolete non-symbolic font face/size/color and noise attributes."""
    if "<font" in html or "<FONT" in html:

        def _clean_tag(match: re.Match[str]) -> str:
            attrs = match.group(1)

            def _clean_attr(m: re.Match[str]) -> str:
                face_val = m.group(1) or m.group(2) or m.group(3)
                if face_val and _RE_HAS_PRESERVED_FAMILY.search(face_val):
                    return m.group(0)
                return ""

            new_attrs = _RE_FONT_ATTRS.sub(_clean_attr, attrs)
            return f"<font{new_attrs}>" if new_attrs.strip() else ""

        html = _RE_FONT_TAG.sub(_clean_tag, html)
        html = _RE_FONT_CLOSE.sub("", html)
    if (
        "tabindex=" in html
        or "target=" in html
        or "shape=" in html
        or "coords=" in html
    ):
        html = _RE_NOISE_ATTRS.sub("", html)
    return html


# The HTML5 active-formatting-elements set: an element on the parser's
# list is cloned around every later insertion until closed, so unclosed
# runs allocate quadratically (see bound_formatting_element_scope).
_FORMATTING_TAGS: frozenset[str] = frozenset(
    {
        "a",
        "b",
        "big",
        "code",
        "em",
        "font",
        "i",
        "nobr",
        "s",
        "small",
        "strike",
        "strong",
        "tt",
        "u",
    }
)
_FORMATTING_ALT = build_alternation(sorted(_FORMATTING_TAGS), auto_escape=True)
_RE_FORMATTING_OPEN = re.compile(rf"(?i)<(?:{_FORMATTING_ALT})\b")
_BOUNDARY_TAGS: frozenset[str] = BLOCK_TAGS | frozenset({"html", "head", "body"})


def bound_formatting_element_scope(html: str) -> str:
    """Close still-open formatting elements at block boundaries.

    Placement is a contract: applied by the normalizer at the parse
    seam, never inside :func:`clean_html_for_parsing`.
    """
    if not html or not _RE_FORMATTING_OPEN.search(html):
        return html

    output: list[str] = []
    stack: list[str] = []
    opaque_depth = 0
    cursor = 0
    for match in _RE_TAG_OR_TEXT.finditer(html):
        if match.start() > cursor:
            # A "<" with no ">" after it matches no token alternative;
            # carry the gap verbatim so the pass is lossless by construction.
            output.append(html[cursor : match.start()])
        cursor = match.end()
        token = match.group(0)
        if token[0] != "<" or token.startswith(("<!", "<?")):
            output.append(token)
            continue
        is_closing = len(token) > 1 and token[1] == "/"
        if is_closing:
            tag_name = (
                token[2:].split()[0].rstrip(">").lower() if len(token) > 2 else ""
            )
        else:
            tag_name = token[1:].split(None, 1)[0].rstrip("/>").lower()
        if tag_name in ("script", "style"):
            if is_closing:
                opaque_depth = max(0, opaque_depth - 1)
            elif not token.endswith("/>"):
                opaque_depth += 1
            output.append(token)
            continue
        if opaque_depth:
            output.append(token)
            continue
        if tag_name in _BOUNDARY_TAGS:
            while stack:
                output.append(f"</{stack.pop()}>")
            output.append(token)
            continue
        if tag_name in _FORMATTING_TAGS:
            if is_closing:
                for i in range(len(stack) - 1, -1, -1):
                    if stack[i] == tag_name:
                        del stack[i]
                        break
            elif not token.endswith("/>"):
                stack.append(tag_name)
            output.append(token)
            continue
        output.append(token)
    output.append(html[cursor:])
    return "".join(output)


_TOC_NAV_PHRASES = build_alternation(
    [
        r"table\s+of\s+contents",
        r"return\s+to\s+table\s+of\s+contents",
        r"index\s+to\s+(?:financial\s+statements|exhibits)",
        r"back\s+to\s+top",
    ],
    auto_escape=False,
)
_RE_TOC_NAV_LINK = re.compile(
    rf"""(?is)<a\b[^>]*\bhref\s*=\s*["']#[^"']*["'][^>]*>\s*(?:<[^>]+>\s*)*(?:{_TOC_NAV_PHRASES})\s*(?:</[^>]+>\s*)*</a>"""
)


_RE_HAS_NON_DISPLAYING_BLOCK = re.compile(rf"(?i)<(?:{NON_DISPLAYING_TAGS})\b")
_RE_HEAD_SCRIPT_STYLE = re.compile(
    rf"(?is)<(?:{NON_DISPLAYING_TAGS})\b[^>]*>.*?</(?:{NON_DISPLAYING_TAGS})>"
)


def strip_toc_navigation_links(html: str) -> str:
    """Strip web-only intra-document TOC jump-links.
    ``<a href="#...">Table of Contents</a>`` is viewer chrome and would otherwise surface as prose.
    """
    if "href=" not in html and "href =" not in html and "HREF=" not in html:
        return html
    return _RE_TOC_NAV_LINK.sub("", html)


def strip_non_displaying_blocks(html: str) -> str:
    """Drop ``<head>``, ``<script>``, and ``<style>`` blocks wholesale.
    Never rendered, yet a title or stylesheet rule is indistinguishable from filing prose.
    """
    if not html:
        return html
    if not _RE_HAS_NON_DISPLAYING_BLOCK.search(html):
        return html
    return _RE_HEAD_SCRIPT_STYLE.sub(" ", html)


def strip_decorative_presentation_attributes(html: str) -> str:
    """Strip visual layout and presentation attributes from HTML markup."""
    if not html:
        return html
    cleaned = _RE_BARE_FONT_TAG.sub("", html)
    cleaned = _RE_DECORATIVE_ATTR.sub("", cleaned)
    return sanitize_unicode_whitespace(cleaned)


@dataclass(frozen=True, slots=True)
class CleaningOptions:
    """Selectable cleaning behavior for the composed entry points.
    Defaults match the standing pipeline, except ``strip_non_displaying``,
    whose blocks the unpacking layer already stripped before cleaning.
    """

    build_table_geometry: bool = True
    reflow_cosmetics: bool = True
    strip_attributes: bool = True
    strip_non_displaying: bool = True


def clean_html_for_parsing(html: str, options: CleaningOptions | None = None) -> str:
    """Unified HTML cleaning entry point.
    Order is a contract: XBRL first, so glyph normalization sees unwrapped tags; whitespace last.
    """
    options = options or CleaningOptions()
    if options.strip_non_displaying:
        html = strip_non_displaying_blocks(html)
    html = strip_ixbrl_inline_tags(html)
    html = normalize_font_qualified_glyphs(html)
    if options.strip_attributes:
        html = strip_benign_font_styles(html)
        html = strip_font_tag_and_noise_attributes(html)
        html = strip_office_metadata_attributes(html)
    html = strip_toc_navigation_links(html)
    return sanitize_unicode_whitespace(html)


__all__ = [
    "CleaningOptions",
    "bound_formatting_element_scope",
    "clean_html_for_parsing",
    "normalize_font_qualified_glyphs",
    "strip_benign_font_styles",
    "strip_decorative_presentation_attributes",
    "strip_font_tag_and_noise_attributes",
    "strip_ixbrl_inline_tags",
    "strip_non_displaying_blocks",
    "strip_office_metadata_attributes",
    "strip_toc_navigation_links",
]

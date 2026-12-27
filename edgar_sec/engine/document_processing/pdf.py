"""PDF text extraction for the render_to_txt capability.

Pages extract one at a time and join on a page marker. A document with
no font resources anywhere has no text layer by construction, so it
shortcuts to an empty yield instead of paying a full extraction walk.
Backends: PyMuPDF (the optional pdf extra) preferred, pypdf otherwise.
"""

from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
from typing import Protocol

_PDF_MAGIC = b"%PDF-"
_PAGE_SEPARATOR = "\n<page>\n"
_PROBE_PAGE_LIMIT = 16
_PROBE_STRIDE = 16
_MIN_PROBE_YIELD = 100


class PdfConversionError(ValueError):
    """Source bytes are not a readable PDF."""


@dataclass(frozen=True, slots=True)
class PdfConversion:
    text: str
    page_count: int
    empty_yield: bool


class _Document(Protocol):
    page_count: int

    def has_text_layer(self) -> bool: ...

    def page_text(self, index: int) -> str: ...

    def close(self) -> None: ...


class _MuPdfDocument:
    def __init__(self, document: object) -> None:
        self._document = document
        self.page_count: int = document.page_count

    def has_text_layer(self) -> bool:
        return any(
            self._document[page].get_fonts(full=True) for page in range(self.page_count)
        )

    def page_text(self, index: int) -> str:
        return self._document[index].get_text()

    def close(self) -> None:
        self._document.close()


class _PyPdfDocument:
    def __init__(self, reader: object) -> None:
        self._reader = reader
        self.page_count: int = len(reader.pages)

    def has_text_layer(self) -> bool:
        return any(self._page_fonts(page) for page in self._reader.pages)

    def page_text(self, index: int) -> str:
        return self._reader.pages[index].extract_text() or ""

    def close(self) -> None:
        close = getattr(self._reader, "close", None)
        if close is not None:
            close()

    @staticmethod
    def _page_fonts(page: object) -> tuple:
        resources = page.get("/Resources")
        if resources is None:
            return ()
        font = resources.get_object().get("/Font")
        if font is None:
            return ()
        return tuple(font.get_object())


def convert_pdf_to_text(raw_bytes: bytes) -> PdfConversion:
    """Extract a PDF's text layer, or refuse bytes that are not a PDF."""
    if not raw_bytes.startswith(_PDF_MAGIC):
        raise PdfConversionError("source does not carry PDF magic bytes")
    document = _open_document(raw_bytes)
    try:
        return _extract(document)
    except PdfConversionError:
        raise
    except Exception as error:
        raise PdfConversionError("source is not a readable PDF") from error
    finally:
        document.close()


def _open_document(raw_bytes: bytes) -> _Document:
    try:
        import pymupdf
    except ImportError:
        return _open_pypdf(raw_bytes)
    try:
        return _MuPdfDocument(pymupdf.open(stream=raw_bytes, filetype="pdf"))
    except Exception as error:
        raise PdfConversionError("source is not a readable PDF") from error


def _open_pypdf(raw_bytes: bytes) -> _Document:
    try:
        from pypdf import PdfReader
    except ImportError as error:
        raise PdfConversionError(
            "PDF extraction needs pypdf or the pdf extra (PyMuPDF)"
        ) from error
    try:
        return _PyPdfDocument(PdfReader(BytesIO(raw_bytes)))
    except Exception as error:
        raise PdfConversionError("source is not a readable PDF") from error


def _extract(document: _Document) -> PdfConversion:
    page_count = document.page_count
    if not document.has_text_layer():
        return PdfConversion("", page_count, True)
    probed = {page: document.page_text(page) for page in _probe_indices(page_count)}
    if sum(len(text) for text in probed.values()) < _MIN_PROBE_YIELD:
        return PdfConversion("", page_count, True)
    text = _PAGE_SEPARATOR.join(
        probed[page] if page in probed else document.page_text(page)
        for page in range(page_count)
    )
    return PdfConversion(text, page_count, False)


def _probe_indices(page_count: int) -> tuple[int, ...]:
    indices = list(range(min(3, page_count)))
    indices.extend(range(15, page_count, _PROBE_STRIDE))
    return tuple(indices[:_PROBE_PAGE_LIMIT])


__all__ = [
    "PdfConversion",
    "PdfConversionError",
    "convert_pdf_to_text",
]

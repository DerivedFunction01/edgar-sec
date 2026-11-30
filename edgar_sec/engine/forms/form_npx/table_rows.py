"""HTML vote tables for Form N-PX text-era filings.

The row-preserving event extractor, the header-mapped table walk,
and the rowspan-shattered ProxyEdge layout.
"""

from __future__ import annotations

from html.parser import HTMLParser
import re

from edgar_sec.domain.forms.families.form_npx.models import ProxyVoteRow
from edgar_sec.engine.forms.common.identity.entities import is_valid_cusip
from edgar_sec.engine.forms.form_npx.block_rows import (
    _CUSIP_VALUE_RE,
    _ISSUER_LABEL_RE,
    _LABEL_WORDS,
    _LONE_LABELS,
    _SECURITY_ID_BARE_RE,
    _SECURITY_ID_RE,
    _SECURITY_TOKEN_RE,
    _VOTE_TOKENS,
    _BlockContext,
    _apply_block_anchor,
)
from edgar_sec.engine.forms.form_npx.cover import _DASH_LINE_RE
from edgar_sec.engine.forms.form_npx.text_dates import _canonical_date, _full_dates
from edgar_sec.engine.tables.numeric_cells import DECIMAL_AMOUNT_RE
from edgar_sec.foundation.regex.builder import build_alternation

_NON_ALPHA_RE = re.compile(r"[^a-z]")
_VOTE_LEAD_ALT = build_alternation(
    ("For", "Against", "Withhold", "Withheld", "Abstain")
)
_VOTE_LEAD_RE = re.compile(rf"^({_VOTE_LEAD_ALT})\b", re.IGNORECASE)


class _TableEventExtractor(HTMLParser):
    """Ordered event stream: text lines and row-preserving tables."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.events: list[tuple[str, object]] = []
        self._tables: list[list[list[list[str]]]] = []
        self._cell: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: object) -> None:
        if tag == "table":
            self._tables.append([])
        elif tag == "tr" and self._tables:
            self._tables[-1].append([])
        elif tag in ("td", "th") and self._tables and self._tables[-1]:
            self._cell = []
            self._tables[-1][-1].append(self._cell)
        elif tag in ("p", "br") and not self._tables:
            self.events.append(("text", ""))

    def handle_endtag(self, tag: str) -> None:
        if tag == "table" and self._tables:
            table = self._tables.pop()
            if not self._tables:
                self.events.append(("table", table))
        elif tag in ("td", "th"):
            self._cell = None

    def handle_data(self, data: str) -> None:
        if self._cell is not None:
            self._cell.append(data)
        elif not self._tables:
            for piece in data.split("\n"):
                self.events.append(("text", piece))


def _cell_text(cell: list[str]) -> str:
    return " ".join(" ".join(cell).split())


def _header_roles(header: list[str]) -> dict[str, object]:
    """Map vote-table column roles from a header row's cell labels."""
    roles: dict[str, object] = {}
    vote_candidates: list[int] = []
    vote_columns: list[tuple[int, str]] = []
    for idx, cell in enumerate(header):
        label = _NON_ALPHA_RE.sub("", cell.lower())
        if not label:
            continue
        if "issuer" in label or label == "companyname":
            roles.setdefault("issuer", idx)
        elif "cusip" in label or label == "securityid":
            roles.setdefault("cusip", idx)
        elif "ticker" in label:
            roles.setdefault("ticker", idx)
        elif ("meeting" in label and "date" in label) or label == "mtgdate":
            roles.setdefault("date", idx)
        elif "proposal" in label or "matter" in label or "description" in label:
            roles.setdefault("proposal", idx)
        elif "proposedby" in label or "sponsor" in label or "whoproposed" in label:
            roles.setdefault("sponsor", idx)
        elif "foragainst" in label or "agnst" in label:
            roles.setdefault("mgmt", idx)
        elif "recommend" in label or label in ("mgtrec", "mgmtrec"):
            roles.setdefault("rec", idx)
        elif "shares" in label:
            roles.setdefault("shares", idx)
        elif label in ("for", "against", "abstain", "withhold", "withheld"):
            vote_columns.append((idx, cell.strip().title()))
        elif "vote" in label and label != "voted":
            vote_candidates.append(idx)
    if "proposal" in roles:
        if vote_candidates:
            roles["vote"] = vote_candidates[-1]
        elif len(vote_columns) >= 2:
            roles["votecols"] = tuple(vote_columns)
    return roles


def _is_header_row(roles: dict[str, object]) -> bool:
    return "proposal" in roles and ("vote" in roles or "votecols" in roles)


_COMBINED_CELL_RE = re.compile(r"^(.+?)\s+Meeting Date\s*:", re.IGNORECASE)
_TICKER_SUFFIX_RE = re.compile(r"/[A-Z.]{1,5}$")


def _combined_block_cell(
    ctx: _BlockContext, cell: str, reference_year: int | None
) -> bool:
    """Read a combined issuer/meeting/security cell into the context."""
    if "Meeting Date" not in cell or (
        "Security ID" not in cell and "Ticker" not in cell and "CUSIP" not in cell
    ):
        return False
    prefix = _COMBINED_CELL_RE.match(cell.strip())
    if prefix:
        name = _TICKER_SUFFIX_RE.sub("", prefix.group(1).strip()).strip()
        if name:
            ctx.issuer = name
            ctx.armed = True
    _apply_block_anchor(ctx, cell, reference_year)
    return True


def _row_context(
    ctx: _BlockContext, row: list[str], reference_year: int | None
) -> None:
    """Read one non-data row (issuer header / label-value) into context."""
    flat = [cell for cell in row if cell]
    if not flat:
        return
    if len(flat) == 1:
        cell = flat[0].strip()
        if _combined_block_cell(ctx, cell, reference_year):
            return
        if ":" not in cell and not _DASH_LINE_RE.match(cell):
            ctx.pending_name = cell
            ctx.issuer = cell
            ctx.armed = True
        else:
            _apply_block_anchor(ctx, cell, reference_year)
        return
    joined = " ".join(flat)
    token = _SECURITY_TOKEN_RE.search(joined)
    has_security = bool(
        _CUSIP_VALUE_RE.search(joined)
        or _SECURITY_ID_RE.search(joined)
        or _SECURITY_ID_BARE_RE.search(joined)
        or (token is not None and is_valid_cusip(token.group(1)))
    )
    for cell in flat:
        issuer_match = _ISSUER_LABEL_RE.match(cell.strip())
        if issuer_match:
            ctx.issuer = issuer_match.group(1).strip()
            ctx.cusip = None
            ctx.meeting_date = ""
            ctx.armed = True
    if has_security and not _ISSUER_LABEL_RE.match(flat[0].strip()):
        first = flat[0].strip()
        if (
            ":" not in first
            and any(char.isalpha() for char in first)
            and first.upper() not in _LABEL_WORDS
            and first.lower().rstrip(":") not in _LONE_LABELS
        ):
            ctx.issuer = first
            ctx.armed = True
    _apply_block_anchor(ctx, joined, reference_year)


class _TableWalk:
    """Stateful row walk over the event stream's tables."""

    def __init__(self, reference_year: int | None) -> None:
        self.reference_year = reference_year
        self.ctx = _BlockContext()
        self.roles: dict[str, object] = {}
        self.rows: list[ProxyVoteRow] = []
        self.pending_desc: list[str] = []
        self.mexico = False

    def _at(self, row: list[str], role: str) -> str:
        idx = self.roles.get(role)
        if isinstance(idx, int) and idx < len(row):
            return row[idx].strip()
        return ""

    def _emit(self, description: str, how: tuple[str, ...], row: list[str]) -> None:
        issuer = self._at(row, "issuer") or self.ctx.issuer
        if not issuer or not description:
            return
        cusip = self._at(row, "cusip") or self.ctx.cusip
        if cusip and not is_valid_cusip(cusip):
            found = _CUSIP_VALUE_RE.search(cusip) or _SECURITY_ID_RE.search(cusip)
            cusip = found.group(1) if found else None
        meeting_date = self.ctx.meeting_date
        date_value = self._at(row, "date")
        if date_value:
            dates = _full_dates(date_value)
            if dates:
                meeting_date = (
                    _canonical_date(dates[0], self.reference_year) or meeting_date
                )
        shares = self._at(row, "shares")
        self.rows.append(
            ProxyVoteRow(
                issuer_name=issuer,
                meeting_date=meeting_date or "",
                vote_description=description,
                cusip=cusip or None,
                shares_voted=shares or None,
                how_voted=how,
            )
        )

    def _data_row(self, row: list[str]) -> None:
        description = self._at(row, "proposal")
        how: tuple[str, ...] | None = None
        if "votecols" in self.roles:
            for idx, label in self.roles["votecols"]:  # type: ignore[union-attr]
                if idx < len(row) and row[idx].strip():
                    how = (label,)
                    break
        elif "vote" in self.roles:
            cell = self._at(row, "vote")
            if not cell:
                idx = self.roles["vote"]
                if isinstance(idx, int):
                    for j in (idx - 1, idx + 1):
                        if 0 <= j < len(row) and row[j].strip().upper() in (
                            _VOTE_TOKENS
                        ):
                            cell = row[j].strip()
                            break
            if cell.upper() in _VOTE_TOKENS:
                how = (cell,)
            elif cell:
                lead = _VOTE_LEAD_RE.match(cell)
                if lead and ("%" in cell or " ALL" in cell.upper()):
                    how = (lead.group(1).title(),)
                elif cell.upper() in ("N/A", "NA"):
                    how = ()
        if how is None:
            if description:
                self.pending_desc.append(description)
            return
        full = " ".join([*self.pending_desc, description]).strip()
        self.pending_desc = []
        self._emit(full, how, row)

    def _mexico_row(self, row: list[str]) -> None:
        """Emit one positional Mexico-Fund-layout row when it qualifies."""
        if len(row) < 10:
            return
        meeting = _canonical_date(row[4].strip(), self.reference_year)
        vote = row[9].strip().title()
        if not meeting or not row[0].strip() or not row[6].strip():
            return
        if vote.upper() not in _VOTE_TOKENS and row[8].strip().lower() not in (
            "yes",
            "no",
        ):
            return
        cusip = row[3].strip()
        how = (vote,) if row[8].strip().lower() == "yes" and vote else ()
        self.rows.append(
            ProxyVoteRow(
                issuer_name=row[0].strip(),
                meeting_date=meeting,
                vote_description=row[6].strip(),
                cusip=cusip if is_valid_cusip(cusip) else None,
                how_voted=how,
            )
        )

    def feed_table(self, raw_table: list[list[list[str]]]) -> None:
        """Walk one table's rows, carrying header state across tables."""
        text_rows = [[_cell_text(cell) for cell in raw_row] for raw_row in raw_table]
        if not self.mexico:
            head = [
                _NON_ALPHA_RE.sub("", cell.lower())
                for row in text_rows[:3]
                for cell in row
            ]
            if "mattervotedon" in head and "company" in head:
                self.mexico = True
        if self.mexico:
            for row in text_rows:
                if any(row):
                    self._mexico_row(row)
            return
        for raw_row in raw_table:
            row = [_cell_text(cell) for cell in raw_row]
            if not any(row):
                continue
            roles = _header_roles(row)
            if _is_header_row(roles):
                self.roles = roles
                self.pending_desc = []
                continue
            if self.roles and "proposal" in self.roles:
                nonempty = [c for c in row if c.strip()]
                if len(nonempty) == 1 and ":" not in nonempty[0]:
                    _row_context(self.ctx, row, self.reference_year)
                    self.pending_desc = []
                    continue
                if any(
                    c.strip().lower() in _LONE_LABELS
                    or c.strip().lower().rstrip(":") in _LONE_LABELS
                    for c in row
                ):
                    _row_context(self.ctx, row, self.reference_year)
                    self.pending_desc = []
                    continue
                self._data_row(row)
            else:
                _row_context(self.ctx, row, self.reference_year)

    def feed_text(self, line: str) -> None:
        """Feed one out-of-table text line to the context anchors."""
        stripped = line.strip()
        if stripped:
            _apply_block_anchor(self.ctx, stripped, self.reference_year)


def _html_table_rows(
    raw_bytes: bytes, reference_year: int | None = None
) -> list[ProxyVoteRow]:
    """Parse header-mapped HTML vote tables in document order."""
    extractor = _TableEventExtractor()
    extractor.feed(raw_bytes.decode("utf-8", errors="replace"))
    walk = _TableWalk(reference_year)
    for kind, payload in extractor.events:
        if kind == "text":
            walk.feed_text(str(payload))
        else:
            walk.feed_table(payload)  # type: ignore[arg-type]
    return walk.rows


_SHATTER_HEADER = ("item", "proposal", "vote")
_SHATTER_ITEM_RE = re.compile(rf"^\d+[A-Za-z]?\.?$|^{DECIMAL_AMOUNT_RE.pattern}$")


def _shattered_rows(
    raw_bytes: bytes, reference_year: int | None = None
) -> list[ProxyVoteRow]:
    """Parse the rowspan-shattered ProxyEdge table layout (Tortoise)."""
    extractor = _TableEventExtractor()
    extractor.feed(raw_bytes.decode("utf-8", errors="replace"))
    rows_out: list[ProxyVoteRow] = []
    issuer = ""
    cusip: str | None = None
    meeting = ""
    pending: list[object] | None = None
    item_count = 0

    def flush() -> None:
        nonlocal pending
        if pending is not None and issuer:
            item_cast, parts = pending
            description = " ".join(parts).strip()  # type: ignore[arg-type]
            if description:
                rows_out.append(
                    ProxyVoteRow(
                        issuer_name=issuer,
                        meeting_date=meeting,
                        vote_description=description,
                        cusip=cusip,
                        how_voted=(str(item_cast),),
                    )
                )
        pending = None

    for kind, payload in extractor.events:
        if kind != "table":
            continue
        table = payload  # type: ignore[assignment]
        text_rows = [[_cell_text(cell) for cell in raw_row] for raw_row in table]
        squashed = [
            [_NON_ALPHA_RE.sub("", c.lower()) for c in row] for row in text_rows
        ]
        if not any(
            tuple(cell for cell in row if cell)[:3] == _SHATTER_HEADER
            for row in squashed
        ):
            continue
        for row in text_rows:
            flat = [c.strip() for c in row if c.strip()]
            if not flat:
                continue
            if flat[0] == "Security" and len(flat) >= 2:
                cusip = flat[1] if is_valid_cusip(flat[1]) else None
                continue
            if "Meeting Date" in flat:
                at = flat.index("Meeting Date")
                if at + 1 < len(flat):
                    meeting = _canonical_date(flat[at + 1], reference_year) or ""
                continue
            if (
                len(flat) >= 3
                and _SHATTER_ITEM_RE.match(flat[0])
                and flat[1].upper() in _VOTE_TOKENS
                and flat[2].upper() in _VOTE_TOKENS
            ):
                flush()
                pending = [flat[1].title(), []]
                item_count += 1
                continue
            if len(flat) == 1:
                cell = flat[0]
                if cell in ("Management", "Shareholder", "Proposed", "by"):
                    continue
                if (
                    cell == cell.upper()
                    and len(cell) > 3
                    and any(char.isalpha() for char in cell)
                    and "VOTE" not in cell.upper()
                ):
                    flush()
                    issuer = cell
                    cusip = None
                    meeting = ""
                    continue
                if pending is not None:
                    pending[1].append(cell)  # type: ignore[union-attr]
                continue
        flush()
    return rows_out if item_count >= 2 else []

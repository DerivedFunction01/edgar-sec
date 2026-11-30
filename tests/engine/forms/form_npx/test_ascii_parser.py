"""Tests for the Form N-PX text-era parser."""

from edgar_sec.engine.forms.form_npx.ascii_parser import parse_npx_text

_SGML = b"""<DOCUMENT>
<TYPE>N-PX
<TEXT>
                                   FORM N-PX
               ANNUAL REPORT OF PROXY VOTING RECORD OF REGISTERED
                         MANAGEMENT INVESTMENT COMPANY
                   Investment Company Act file number: 811-41
                    General American Investors Company, Inc.
               (Exact name of registrant as specified in charter)
Date of reporting period:  July 1, 2003 - June 30, 2004
Item 1.  Proxy Voting Record.
<TABLE>
<CAPTION>
ALKERMES, INC.
CUSIP/CINS: 01642T
Meeting Type: ANNUAL
Ticker:  ALKS
Meeting Date: 09-Sep-03
Item            Proposal                                        Type                Vote
----------------------------------------------------------------------------------------------------------
<S>                                                             <C>                 <C>
1   DIRECTOR                                                    Mgmt
    1     FLOYD E. BLOOM                                                            For            For
    2     ROBERT A. BREYER                                                          For            For
</TABLE>
</TEXT>
</DOCUMENT>
"""

_COLUMNAR = b"""<html><body>
<table>
<tr><td>ISSUER NAME</td><td>TICKER</td><td>CUSIP</td><td>MTG DATE</td>
<td>Proposal</td><td>Type</td><td>MTG TYPE</td><td>Voted?</td><td>Vote</td>
<td>For/Agnst Mgmt</td></tr>
<tr><td>State</td><td>Street</td><td>STT</td><td>857477103</td>
<td>4/21/04</td><td>Annual</td></tr>
<tr><td>1.01</td><td>Elect Directors</td><td>MGMT</td><td>YES</td>
<td>FOR</td><td>FOR</td></tr>
<tr><td>1.02</td><td>Elect Directors</td><td>MGMT</td><td>YES</td>
<td>FOR</td><td>FOR</td></tr>
</table>
</body></html>
"""


def test_parse_sgml_block_layout() -> None:
    """The SGML issuer-block layout yields cover and vote rows."""
    doc = parse_npx_text(_SGML)
    assert doc.file_number == "811-41"
    assert doc.period_of_report == "06/30/2004"
    assert doc.reporting_person_name == "General American Investors Company, Inc."
    assert len(doc.vote_rows) == 2
    row = doc.vote_rows[0]
    assert row.issuer_name == "ALKERMES, INC."
    assert row.meeting_date == "09/09/2003"
    assert row.vote_description == "FLOYD E. BLOOM"
    assert row.how_voted == ("For",)


_FILE_NO_COVER = b"""<DOCUMENT>
<TYPE>N-PX
<TEXT>
                                        FORM N-PX
                        Investment Company Act File No. 811-21539
               First Trust Senior Floating Rate Income Fund II
              -------------------------------------------------------------
              Exact Name of Registrant as Specified in Declaration of Trust
                 Date of reporting period: July 1, 2003 - June 30, 2004
</TEXT>
</DOCUMENT>
"""

_SECURITY_BLOCK = b"""<DOCUMENT>
<TYPE>N-PX
<TEXT>
Item 1.  Proxy Voting Record.
<TABLE>
<CAPTION>
<S>    <C>                               <C>                       <C>        <C>
ADAMS EXPRESS COMPANY
       Security  006212104               Meeting Type   Annual
       Ticker Symbol ADX                 Meeting Date   4/27/2005
Item            Proposal                                           Type       Vote        For/Against Management
----------------------------------------------------------------------------------------------------------
01     DIRECTOR                                                    Mgmt
 1     ENRIQUE R. AZAC                                                        For         For
 2     PHYLLIS O. BONANNO                                                     For         For
</TABLE>
</TEXT>
</DOCUMENT>
"""

_SPLIT_COVER_HTM = b"""<html><body>
<p>Investment Company Act
file number: 811-22632</p>
<p>reporting period:</p><p><u>6/30/12</u></p>
</body></html>
"""


def test_parse_file_no_cover_variant() -> None:
    """The File No. cover variant yields number, name, and period."""
    doc = parse_npx_text(_FILE_NO_COVER)
    assert doc.file_number == "811-21539"
    assert doc.reporting_person_name == (
        "First Trust Senior Floating Rate Income Fund II"
    )
    assert doc.period_of_report == "06/30/2004"


def test_parse_security_anchor_block() -> None:
    """Issuer blocks anchored on a Security line yield vote rows."""
    doc = parse_npx_text(_SECURITY_BLOCK)
    assert len(doc.vote_rows) == 2
    row = doc.vote_rows[0]
    assert row.issuer_name == "ADAMS EXPRESS COMPANY"
    assert row.cusip == "006212104"
    assert row.meeting_date == "04/27/2005"
    assert row.vote_description == "ENRIQUE R. AZAC"
    assert row.how_voted == ("For",)


def test_parse_split_phrase_cover_htm() -> None:
    """Cover phrases split across lines or cells still extract."""
    doc = parse_npx_text(_SPLIT_COVER_HTM)
    assert doc.file_number == "811-22632"
    # The 2-digit period year has no in-document anchor, so the
    # reference-year rule leaves it unexpanded, as filed.
    assert doc.period_of_report == "6/30/12"


_SECURITY_ID_BLOCK = b"""<DOCUMENT>
<TYPE>N-PX/A
<TEXT>
                                   FORM N-PX/A
               ANNUAL REPORT OF PROXY VOTING RECORD OF REGISTERED
                         MANAGEMENT INVESTMENT COMPANY
                   Investment Company Act file number: 811-21980
                    Example Equity Fund
               (Exact name of registrant as specified in charter)
Date of reporting period: July 1, 2007 - June 30, 2008
Item 1.  Proxy Voting Record.
ALPHA NATURAL RESOURCES, INC.
Ticker:       ANR            Security ID:  02076X102
Meeting Date: MAY 19, 2008   Meeting Type: Annual
Record Date:  MAR 29, 2008
#     Proposal                                Mgt Rec   Vote Cast    Sponsor
1.1   Elect Director Michael J. Quillen       For       For          Management
1.2   Elect Director William J. Crowley Jr.   For       Against      Management
2     Ratify Auditors                         For       For          Management
</TEXT>
</DOCUMENT>
"""

_HTML_ISSUER_TABLES = b"""<html><body>
<p>FORM N-PX</p>
<p>ANNUAL REPORT OF PROXY VOTING RECORD OF REGISTERED MANAGEMENT
INVESTMENT COMPANY</p>
<p>Investment Company Act file number: 811-12345</p>
<p>Example Global Fund</p>
<p>(Exact name of registrant as specified in charter)</p>
<p>Date of reporting period: July 1, 2020 - June 30, 2021</p>
<table>
<tr><td>Issuer: VODAFONE GROUP PLC</td><td>CUSIP: 92857W209</td></tr>
<tr><td>Meeting Date: 07/28/2020</td><td>Meeting Type: Annual</td></tr>
</table>
<table>
<tr><td>Item</td><td></td><td>Proposal</td><td></td><td>Proposed by</td>
<td></td><td>Vote</td><td></td><td>For/Against Management</td></tr>
<tr><td>1</td><td></td><td>Elect Director A</td><td></td><td>Management</td>
<td></td><td>For</td><td></td><td>For</td></tr>
<tr><td>2</td><td></td><td>Approve Remuneration</td><td></td>
<td>Management</td><td></td><td>Against</td><td></td><td>For</td></tr>
</table>
</body></html>
"""

_EN_DASH_PERIOD = b"""<DOCUMENT>
<TYPE>N-PX
<TEXT>
FORM N-PX
Investment Company Act file number: 811-21926
Example China Fund, Inc.
Date of reporting period: 7/1/12 \xe2\x80\x93 6/30/13
Signed August 29, 2013
</TEXT>
</DOCUMENT>
"""

_PROSE_COVER = b"""<DOCUMENT>
<TYPE>N-PX
<TEXT>
COMPANY CONFORMED NAME: NOMURA ASSET MANAGEMENT USA INC.
FORM N-PX
ANNUAL REPORT OF PROXY VOTING RECORD OF REGISTERED MANAGEMENT
INVESTMENT COMPANY
FOR PERIOD JULY 1, 2005 TO JUNE 30, 2006
</TEXT>
</DOCUMENT>
"""

_SPLIT_NAME_HTM = b"""<html><body>
<table><tr><td>Investment Company Act file</td></tr>
<tr><td>number</td></tr>
<tr><td>811-06179</td></tr>
<tr><td>Flaherty &amp; Crumrine Preferred Income Fund Incorporated</td></tr>
<tr><td>(Exact name of registrant as specified in charter)</td></tr></table>
<p>Date of reporting period: July 1, 2015 - June 30, 2016</p>
</body></html>
"""


def test_parse_security_id_block_layout() -> None:
    """Security ID issuer blocks yield rows; the cast column wins."""
    doc = parse_npx_text(_SECURITY_ID_BLOCK)
    assert doc.submission_type == "N-PX/A"
    assert doc.report_type == "FUND VOTING REPORT"
    assert doc.period_of_report == "06/30/2008"
    assert len(doc.vote_rows) == 3
    row = doc.vote_rows[0]
    assert row.issuer_name == "ALPHA NATURAL RESOURCES, INC."
    assert row.cusip == "02076X102"
    assert row.meeting_date == "05/19/2008"
    assert row.vote_description == "Elect Director Michael J. Quillen"
    assert row.how_voted == ("For",)
    assert doc.vote_rows[1].how_voted == ("Against",)


def test_parse_html_issuer_tables_layout() -> None:
    """Per-issuer HTML tables yield rows under the header issuer."""
    doc = parse_npx_text(_HTML_ISSUER_TABLES)
    assert doc.report_type == "FUND VOTING REPORT"
    assert doc.period_of_report == "06/30/2021"
    assert len(doc.vote_rows) == 2
    row = doc.vote_rows[0]
    assert row.issuer_name == "VODAFONE GROUP PLC"
    assert row.cusip == "92857W209"
    assert row.meeting_date == "07/28/2020"
    assert row.vote_description == "Elect Director A"
    assert row.how_voted == ("For",)
    assert doc.vote_rows[1].how_voted == ("Against",)


def test_period_end_from_en_dash_range() -> None:
    """An en-dash range reduces to its end date, century anchored."""
    doc = parse_npx_text(_EN_DASH_PERIOD)
    assert doc.period_of_report == "06/30/2013"


def test_prose_period_and_conformed_name() -> None:
    """The prose-period cover yields period end and header name."""
    doc = parse_npx_text(_PROSE_COVER)
    assert doc.period_of_report == "06/30/2006"
    assert doc.reporting_person_name == "NOMURA ASSET MANAGEMENT USA INC."


def test_name_after_split_file_number_cells() -> None:
    """A name in the cell after a split file-number value extracts."""
    doc = parse_npx_text(_SPLIT_NAME_HTM)
    assert doc.file_number == "811-06179"
    assert doc.reporting_person_name == (
        "Flaherty & Crumrine Preferred Income Fund Incorporated"
    )


def test_parse_columnar_layout() -> None:
    """The columnar HTML table layout yields vote rows per proposal."""
    doc = parse_npx_text(_COLUMNAR)
    assert len(doc.vote_rows) == 2
    row = doc.vote_rows[0]
    assert row.issuer_name == "State Street"
    assert row.cusip == "857477103"
    # No in-document anchor for the 2-digit year: kept as filed.
    assert row.meeting_date == "4/21/04"
    assert row.vote_description == "Elect Directors"
    assert row.how_voted == ("FOR",)


_MEXICO_TABLES = b"""<html><body>
<p>FORM N-PX</p>
<p>Date of reporting period: July 1, 2005 - June 30, 2006</p>
<table>
<tr><td></td><td>Symbol</td><td>Cusip</td><td>Meeting</td><td>Type of</td>
<td></td><td>Who</td><td></td><td>Type of</td><td>For</td></tr>
<tr><td>Company</td><td>(NYSE)</td><td>(BMV)</td><td>No.</td><td>Date</td>
<td>MTG</td><td>Matter Voted On</td><td>From</td><td>Voted</td><td>Vote</td>
<td>Mgm</td></tr>
<tr><td>Alsea, S.A de C.V.</td><td>N/A</td><td>ALSEA</td><td>N/A</td>
<td>04/27/06</td><td>Annual</td><td>Payment of a cash dividend</td>
<td>Mgmt.</td><td>Yes</td><td>For</td><td>Yes</td></tr>
<tr><td>Grupo Financiero Banorte</td><td>N/A</td><td>GFNORTE</td>
<td>40052P107</td><td>07/4/2014</td><td>Extraordinary</td>
<td>Change of name of subsidiary</td><td>Mgmt.</td><td>Yes</td>
<td>Against</td><td>No</td></tr>
</table>
<table>
<tr><td>Gruma, S.A.B. de C.V.</td><td>GMK</td><td>GRUMA</td>
<td>400131306</td><td>07/17/2014</td><td>Ordinary</td>
<td>Approval of cash dividend payment</td><td>Mgmt.</td><td>Yes</td>
<td>For</td><td>Yes</td></tr>
</table>
</body></html>
"""


def test_parse_mexico_two_row_header_tables() -> None:
    """The two-row-header Mexico layout yields positional rows."""
    doc = parse_npx_text(_MEXICO_TABLES)
    assert len(doc.vote_rows) == 3
    row = doc.vote_rows[0]
    assert row.issuer_name == "Alsea, S.A de C.V."
    assert row.meeting_date == "04/27/2006"
    assert row.vote_description == "Payment of a cash dividend"
    assert row.how_voted == ("For",)
    assert doc.vote_rows[1].cusip == "40052P107"
    assert doc.vote_rows[1].how_voted == ("Against",)
    assert doc.vote_rows[2].issuer_name == "Gruma, S.A.B. de C.V."


_ISS_SUMMARY_TABLE = b"""<html><body>
<table>
<tr><td>Registrant: Example Fund</td></tr>
<tr><td></td><td>(a) Issuer's Name</td><td>(b) Exchange Ticker Symbol</td>
<td>(c)"CUSIP" #</td><td>(d) Shareholder Meeting Date</td>
<td>(e) Matter Identification</td><td>(f) Proposal Type</td><td>(g) Voted</td>
<td>(h) Vote Cast</td><td>(i) For/Against Management</td>
<td>Control Number</td></tr>
<tr><td></td><td>ARES CAPITAL CORP</td><td>ARCC</td><td>04010L103</td>
<td>8/13/2020</td><td>1. To authorize the Company</td><td>MGMT</td>
<td>FOR</td><td>FOR ALL</td><td>MGMT</td><td>3250277359274426</td></tr>
</table>
</body></html>
"""


def test_parse_iss_summary_blanket_vote() -> None:
    """A blanket FOR ALL vote cell still yields the issuer's row."""
    doc = parse_npx_text(_ISS_SUMMARY_TABLE)
    assert len(doc.vote_rows) == 1
    row = doc.vote_rows[0]
    assert row.issuer_name == "ARES CAPITAL CORP"
    assert row.cusip == "04010L103"
    assert row.meeting_date == "08/13/2020"
    assert row.how_voted == ("For",)


_SHIFTED_TABLE = b"""<html><body>
<table>
<tr><td></td><td>Security</td><td>22822V101</td><td></td><td></td>
<td></td><td>Meeting Date</td><td>17-May-2023</td></tr>
<tr><td></td><td>CROWN CASTLE INC.</td></tr>
<tr><td></td><td>Item</td><td>Proposal</td><td>Proposed by</td><td></td>
<td></td><td>Vote</td><td></td><td>For/Against Management</td><td></td>
<td></td></tr>
<tr><td></td><td>1a.</td><td>Election of Director: P. Robert</td>
<td>Management</td><td></td><td>For</td><td></td><td>For</td><td></td>
<td></td></tr>
<tr><td></td><td>2.</td><td>Ratification of auditors</td>
<td>Management</td><td></td><td>For</td><td></td><td>Against</td>
<td></td><td></td></tr>
</table>
</body></html>
"""


def test_parse_shifted_vote_column() -> None:
    """A vote column shifted by spacer cells reads its neighbor."""
    doc = parse_npx_text(_SHIFTED_TABLE)
    assert len(doc.vote_rows) == 2
    row = doc.vote_rows[0]
    assert row.issuer_name == "CROWN CASTLE INC."
    assert row.cusip == "22822V101"
    assert row.meeting_date == "05/17/2023"
    assert row.how_voted == ("For",)


_SHATTERED_TABLE = b"""<html><body>
<table>
<tr><td>Vote Summary</td></tr>
<tr><td>NEXTERA ENERGY PARTNERS, LP</td></tr>
<tr><td>Security</td><td>65341B106</td><td>Meeting Type</td>
<td>Annual</td></tr>
<tr><td>Ticker Symbol</td><td>NEP</td><td>Meeting Date</td>
<td>20-Apr-2021</td></tr>
<tr><td>Proposed</td></tr>
<tr><td>Item</td><td>Proposal</td><td>Vote</td><td>For/Against</td></tr>
<tr><td>by</td></tr>
<tr><td>Management</td></tr>
<tr><td>1A.</td><td>For</td><td>For</td></tr>
<tr><td>Election of Director: Susan D. Austin</td></tr>
<tr><td>Management</td></tr>
<tr><td>2.</td><td>For</td><td>For</td></tr>
<tr><td>Ratification of appointment of Deloitte</td></tr>
</table>
</body></html>
"""


def test_parse_shattered_proxyedge_table() -> None:
    """The rowspan-shattered ProxyEdge layout yields per-item rows."""
    doc = parse_npx_text(_SHATTERED_TABLE)
    assert len(doc.vote_rows) == 2
    row = doc.vote_rows[0]
    assert row.issuer_name == "NEXTERA ENERGY PARTNERS, LP"
    assert row.cusip == "65341B106"
    assert row.meeting_date == "04/20/2021"
    assert row.vote_description == "Election of Director: Susan D. Austin"
    assert row.how_voted == ("For",)
    assert doc.vote_rows[1].vote_description == (
        "Ratification of appointment of Deloitte"
    )


_ANCHORED_SHORT_RANGE = b"""<DOCUMENT>
<TYPE>N-PX
<TEXT>
FORM N-PX
ANNUAL REPORT OF PROXY VOTING RECORD OF REGISTERED
MANAGEMENT INVESTMENT COMPANIES
Investment Company Act file number: 811-00000
Example Fund, Inc.
(Exact name of registrant as specified in charter)
Date of reporting period: 07/01/21 - 06/30/22
Item 1. Proxy Voting Record.
Reporting period ended June 30, 2022.
</TEXT>
</DOCUMENT>
"""


def test_period_short_range_expands_on_anchor() -> None:
    """A 2-digit range expands against the document's anchor year."""
    doc = parse_npx_text(_ANCHORED_SHORT_RANGE)
    assert doc.report_type == "FUND VOTING REPORT"
    assert doc.period_of_report == "06/30/2022"


_ISS_TEXT_SUMMARY = b"""<DOCUMENT>
<TYPE>N-PX
<TEXT>
FORM N-PX
Date of reporting period: July 1, 2003 - June 30, 2004
VOTE SUMMARY REPORT
Mtg Ballot Issues Security Rec Cast Date Prpnent Voted
04/23/04 - A      THE STANLEY WORKS *SWK*      854616109       02/27/04   20,161
1       Elect Directors                  For         For                       Mgmt
1.1     Elect Director John G. Breen
--- For
</TEXT>
</DOCUMENT>
"""


def test_parse_iss_text_summary() -> None:
    """The ISS text summary yields rows with the cast token."""
    doc = parse_npx_text(_ISS_TEXT_SUMMARY)
    assert len(doc.vote_rows) == 2
    row = doc.vote_rows[0]
    assert row.issuer_name == "THE STANLEY WORKS"
    assert row.cusip == "854616109"
    assert row.how_voted == ("For",)
    assert doc.vote_rows[1].vote_description == ("Elect Director John G. Breen")


_KAYNE_TEXT = b"""<DOCUMENT>
<TYPE>N-PX
<TEXT>
FORM N-PX
Date of reporting period: July 1, 2007 - June 30, 2008
ISSUER   SYMBOL CUSIP   DATE   MATTER:   (I)SSUER OR (S)HRHLDR  CAST?  VOTED  MGMT
Constellation Energy Partners LLC     CEP    21038E101  11/2/2007   ELECT:                             I       yes    for     for
Richard Bachmann
Richard Langdon
Duke Energy Corp     DUK    26441C204  5/1/2008   ELECT DIRECTORS:                  I       yes    for     for
James Rogers
</TEXT>
</DOCUMENT>
"""


def test_parse_kayne_symbol_layout() -> None:
    """The symbol-column fixed-width layout yields issuer rows."""
    doc = parse_npx_text(_KAYNE_TEXT)
    assert len(doc.vote_rows) == 2
    row = doc.vote_rows[0]
    assert row.issuer_name == "Constellation Energy Partners LLC"
    assert row.cusip == "21038E101"
    assert row.meeting_date == "11/02/2007"
    assert "Richard Bachmann" in row.vote_description
    assert row.how_voted == ("For",)


_SPLIT_VOTE_TEXT = b"""<DOCUMENT>
<TYPE>N-PX
<TEXT>
FORM N-PX
Date of reporting period: July 1, 2007 - June 30, 2008
SECURITY SYMBOL CUSIP # MEETING DATE SUMMARY OF MATTER VOTED ON PROPOSED
Tempfund Fund Inst'l Shares        BLK                  09248U619       9/7/2007       Approve directors             Issuer
FUND'S VOTE FOR OR AGAINST PROPOSAL WHETHER FUND CAST VOTE ON MATTER
Yes              For                    For
</TEXT>
</DOCUMENT>
"""


def test_parse_split_matter_values_layout() -> None:
    """Matter lines paired with a values line yield rows."""
    doc = parse_npx_text(_SPLIT_VOTE_TEXT)
    assert len(doc.vote_rows) == 1
    row = doc.vote_rows[0]
    assert row.issuer_name == "Tempfund Fund Inst'l Shares"
    assert row.cusip == "09248U619"
    assert row.meeting_date == "09/07/2007"
    assert row.vote_description == "Approve directors"
    assert row.how_voted == ("For",)


_SPLIT_CAST_TEXT = b"""<DOCUMENT>
<TYPE>N-PX
<TEXT>
FORM N-PX
Date of reporting period: July 1, 2007 - June 30, 2008
GLOBAL INCOME FUND, INC.
Ticker: KMM Security ID: 23338L108
#     Proposal                                  Mgt Rec   Vote Cast  Sponsor
1.1   Elect Director F.J. Fahrenkopf, Jr.       For       Split*     Management
1.2   Elect Director Anthonie C. Van Ekris      For       For        Management
</TEXT>
</DOCUMENT>
"""


def test_parse_split_cast_token() -> None:
    """A Split cast token is a cast vote, not a dropped row."""
    doc = parse_npx_text(_SPLIT_CAST_TEXT)
    assert len(doc.vote_rows) == 2
    assert doc.vote_rows[0].how_voted == ("Split",)
    assert doc.vote_rows[1].how_voted == ("For",)

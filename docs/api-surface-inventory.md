# SEC and EDGAR API surface inventory

Census of every live SEC or EDGAR endpoint the workspace code actually
calls, taken 2026-12-26 from the source trees of `edgar-sec`,
`derivative-user-lifecycle`, and `acct-cik`. A surface with a URL builder
in `edgar_sec/domain/sec_urls.py` but no caller found is listed as
governed but uncalled, not as live. Test fixtures and archived copies
are not callers.

Specimen URLs use Apple Inc., CIK `0000320193`, and its 10-K accession
`0000320193-23-000106` (filed 2023-11-03) wherever a CIK or accession is
needed. The specimen watch that consumes this inventory is
`tools/api_specimen_watch.py`; its baseline is
`tools/api_watch_baseline.json`.

## Watched specimens (JSON)

| # | Endpoint pattern | Specimen URL | Callers (repo, module) | What breaks when the shape changes |
| --- | --- | --- | --- | --- |
| 1 | `GET https://data.sec.gov/submissions/CIK{cik10}.json` | `https://data.sec.gov/submissions/CIK0000320193.json` | edgar-sec `pipelines/metadata_sync/core/sec_client.py`; edgar-sec `apps/client/reference/resolver.py`; edgar-sec `apps/client/fast_query/submissions.py`; derivative-user-lifecycle `tools/gold_staging/stage_extract_base.py`; acct-cik `union/webpage.py` | Metadata sync loses the filings arrays and the historical shard list; the reference resolver and fast query lose the recent filings table; gold staging loses its filing roster. |
| 2 | `GET https://data.sec.gov/submissions/CIK{cik10}-submissions-{nnn}.json` | `https://data.sec.gov/submissions/CIK0000320193-submissions-001.json` | edgar-sec `pipelines/metadata_sync/core/sec_client.py`; edgar-sec `engine/submissions/filings.py`; derivative-user-lifecycle `tools/gold_staging/stage_extract_base.py`; acct-cik `union/webpage.py` | Historical filings augmentation fails; older filings silently drop out of every consumer that reads past the recent window. |
| 3 | `GET https://www.sec.gov/Archives/edgar/data/{cik}/{accession_nodash}/index.json` (directory listing form) | `https://www.sec.gov/Archives/edgar/data/320193/000032019323000106/index.json` | edgar-sec `pipelines/document_inventory/worker.py`; edgar-sec `tools/table_extraction_corpus/fetch.py`; edgar-sec `tools/measurement/efts_census.py`; derivative-user-lifecycle `tools/gold_staging/stage_extract_base.py` | Document inventory enumeration reads `directory.item[]`; a shape change empties or crashes the per-filing document list the acquisition pipelines plan from. |
| 4 | `GET https://www.sec.gov/Archives/edgar/data/{cik}/{accession_nodash}/{accession}-index.json` (filing detail form) | `https://www.sec.gov/Archives/edgar/data/320193/000032019323000106/0000320193-23-000106-index.json` | derivative-user-lifecycle `classifier/build_run.py` (`fetch_archives`, in the classifier tree carried by that programme) | This is the endpoint whose shape changed on 2026-12-26: it now returns the filing detail shape where the classic directory shape stood, and `fetch_archives` reading `directory.item[]` raised `KeyError: 'directory'` on every filing of the derivatives campaign (1,990 in the batch leg alone). Every campaign leg rides this one fetcher. |
| 5 | `GET https://efts.sec.gov/LATEST/search-index?q=&forms=&ciks=&from=` | `https://efts.sec.gov/LATEST/search-index?q=%22derivative%22&forms=10-K&ciks=0000320193&dateRange=custom&startdt=2023-01-01&enddt=2023-12-31&from=0` (the `ciks` filter without a date range returns HTTP 500, verified live at census time) | edgar-sec `apps/client/search/efts.py`; edgar-sec `tools/measurement/efts_census.py`; derivative-user-lifecycle `harvest/harvest_efts.py` | Full-text hit parsing (`hits.hits[]._source`, totals, aggregations) fails or silently returns zero hits; the derivative cascade and the EFTS census both price from this shape. |
| 6 | `GET https://data.sec.gov/api/xbrl/companyfacts/CIK{cik10}.json` | `https://data.sec.gov/api/xbrl/companyfacts/CIK0000320193.json` | edgar-sec `apps/client/reference/companyfacts.py` | The facts reader loses the `facts.{taxonomy}.{tag}.units` walk; per-company XBRL fact queries return nothing. |
| 7 | `GET https://data.sec.gov/api/xbrl/companyconcept/CIK{cik10}/{taxonomy}/{tag}.json` | `https://data.sec.gov/api/xbrl/companyconcept/CIK0000320193/us-gaap/Assets.json` | edgar-sec `apps/client/reference/concept.py` | Single-concept series parsing fails; concept lookups error instead of returning the unit series. |
| 8 | `GET https://data.sec.gov/api/xbrl/frames/{taxonomy}/{tag}/{unit}/{period}.json` | `https://data.sec.gov/api/xbrl/frames/us-gaap/Assets/USD/CY2023Q4I.json` | edgar-sec `apps/client/reference/frames.py` | Cross-company frame parsing fails; frame queries lose the `data[]` rows. |
| 9 | `GET https://www.sec.gov/files/company_tickers.json` | `https://www.sec.gov/files/company_tickers.json` | edgar-sec `pipelines/cohort/sources.py`; edgar-sec `pipelines/metadata_sync/reference/` (series and reference loaders) | Cohort construction loses the CIK to ticker map; every entry is parsed as an object with `cik_str`, `ticker`, and `title`. |
| 10 | `GET https://www.sec.gov/files/company_tickers_exchange.json` | `https://www.sec.gov/files/company_tickers_exchange.json` | edgar-sec `pipelines/cohort/sources.py` | Cohort construction loses the exchange fields form (`fields` plus `data[]` rows); a field order or name change corrupts the exchange mapping. |

## Watched specimens (XML)

| # | Endpoint pattern | Specimen URL | Callers (repo, module) | What breaks when the shape changes |
| --- | --- | --- | --- | --- |
| 11 | `GET https://www.sec.gov/Archives/edgar/data/{cik}/{accession_nodash}/FilingSummary.xml` | `https://www.sec.gov/Archives/edgar/data/320193/000032019323000106/FilingSummary.xml` | edgar-sec `engine/filing_summary/parser.py` | Filing summary parsing loses the report roster (`Reports.Report[]` with short and long names and the R file names). |
| 12 | `GET https://www.sec.gov/cgi-bin/browse-edgar?action=getcurrent&output=atom` | `https://www.sec.gov/cgi-bin/browse-edgar?action=getcurrent&type=10-K&CIK=0000320193&count=10&output=atom` | edgar-sec `engine/feeds/client.py` | The current-filings feed parser loses entry fields (form, CIK, accession links); feed ingest stalls. |
| 13 | `GET https://www.sec.gov/Archives/edgar/{feed}.rss.xml` (structured disclosure feeds) and the monthly archive form `monthly/xbrlrss-{yyyy}-{mm}.xml` | `https://www.sec.gov/Archives/edgar/usgaap.rss.xml` | edgar-sec `engine/feeds/client.py`; edgar-sec `pipelines/feeds/commands/backfill.py`; edgar-sec `apps/client/operator/operator_tools.py` | Structured disclosure feed parsing loses item fields; backfill and the operator feed tools read the same item shape. |

## Live but not shape-watched

These endpoints are live callers' targets whose payloads carry no JSON
or XML key shape worth signing. The watch excludes them by design; a
failure there surfaces as a fetch or parse failure in the owning
consumer, not as a silent shape drift.

| Endpoint pattern | Callers (repo, module) | Why excluded |
| --- | --- | --- |
| Archive index pages `.../{accession}-index.htm` and `-index.html` | edgar-sec `tools/xbrl_discovery/fetcher.py` and `acquisition.py` and `regenerate_corpus.py`; edgar-sec `pipelines/document_inventory/cohort.py`; edgar-sec `pipelines/document_acquisition/` (ephemeral and fixture capture); edgar-sec `apps/client/fast_query/loaders.py`; edgar-sec `tools/table_extraction_corpus/fetch.py` | HTML table layout, parsed by `engine/index_pages/parser.py`. A layout change is a parser defect class of its own; the two JSON forms above (rows 3 and 4) cover the same directory facts in machine form. |
| Archive documents (primary documents and exhibits under `Archives/edgar/data/`) | edgar-sec acquisition and fast query loaders; derivative-user-lifecycle `classifier/build_run.py` and gold staging; acct-cik `union/webpage.py` | Document bodies are content, not shape. |
| Complete submission bundle `.../{accession}.txt` | edgar-sec `pipelines/document_planning/matching.py`; edgar-sec `pipelines/document_acquisition/execution/lazy_runner.py`; edgar-sec `engine/index_pages/parser.py`; edgar-sec `engine/filing_summary/parser.py` | SGML text bundle; no key shape. |
| Feed directory listing `Archives/edgar/Feed/{yyyy}/QTR{n}/` and its tarballs | edgar-sec `pipelines/document_acquisition/feed/feed_ingest.py` | HTML listing plus binary tarballs. |
| Full index and daily index files (`full-index/`, `daily-index/` under `Archives/edgar/`) | edgar-sec `domain/index_urls.py` builders; edgar-sec `pipelines/metadata_sync/` reconciliation flows | Pipe-delimited and fixed-width text files. |
| Submissions bulk ZIP `Archives/edgar/daily-index/bulkdata/submissions.zip` | edgar-sec `pipelines/metadata_sync/core/sec_client.py` | Binary archive; its member files are rows 1 and 2 in aggregate. |
| Companyfacts bulk ZIP `Archives/edgar/daily-index/xbrl/companyfacts.zip` | edgar-sec `pipelines/metadata_sync/facts/companyfacts.py` | Binary archive; its member files are row 6 in aggregate. |
| Company tickers for mutual funds `files/company_tickers_mf.json` | edgar-sec `pipelines/cohort/sources.py`; edgar-sec `pipelines/metadata_sync/reference/series_class.py` | JSON, but its shape is the row 9 and 10 family with a different entry schema; left for a follow-up specimen if the fund surface gains a consumer that parses it deeply. |
| Ticker text `include/ticker.txt` and CIK lookup text `Archives/edgar/cik-lookup-data.txt` | edgar-sec `pipelines/cohort/sources.py` | Tab-delimited text files. |
| XBRL taxonomy archives (`xbrl.sec.gov`, `xbrl.fasb.org`) | edgar-sec `engine/xbrl/taxonomy/archive_build.py` | Binary archives and XSD linkbases; versioned by taxonomy year, not by live shape drift. |

## Governed but uncalled

`edgar_sec/domain/sec_urls.py` also builds URLs for the BDC, N-MFP,
MFRR, and FSDS dataset ZIPs and the BDC report CSV under
`www.sec.gov/files/`, and for `browse-edgar?action=getcompany`. The
census found no live caller for any of them in the three repos above.
They enter the watch only when a caller lands.

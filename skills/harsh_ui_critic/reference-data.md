# Harsh UI Critic — reference: data surfaces

The reference corpus carries the converged forms a run judges against, so references are loaded, not improvised. This module carries the data surfaces: tables and list rows, pagination and breadcrumbs, and dense spec surfaces. Each entry states the bar, the variants with their holders, dimensions and defaults where sources state them, and the evidence. Sources: the primitive-families and composite convergence research reports in the spec's research archive.

## Tables and list rows

- Bar: selection lives in a leading checkbox column whose header box is select-all and shows the indeterminate dash over a partial selection; a selected row is tinted; the sort arrow stands only on the sorted column; row actions trail, collapsing into one overflow beyond two or three; when a selection stands, a batch bar replaces the toolbar and carries the count; expandable rows open from a leading chevron. Text aligns left, numbers right, and the header follows its column.
- Dimensions: density is a surface-wide dial, and the header, toolbar, and pagination match the row height the dial sets. Published anchors disagree and are recorded as holders' values, not a bar: Carbon's rows at 24/32/40/48/64px with 40 the default, Material's row at 52dp and header at 56dp; Atlassian and Polaris publish no fixed row height.
- Variants: zebra striping is opt-in only in the systems' guidance, however common in shipped BI tools. Primer asks for a default sorted column where the other systems are silent — a holder's rule.
- Defaults: middle density; a declared default sort where the system names one, its key being the dataset's own.

## Pagination and breadcrumbs

- Bar, for content pagers: the indicator stands inside the control group — links in a nav list, first and last pages shown with the current page's neighbours, the current page filled and marked current, an ellipsis that is not interactive, and no pager at all for a single page. GOV.UK and USWDS agree on this form entire.
- Variants: the data-grid footer is a different intent with its own converged form — a bare range text ("x–y of N") with chevrons — and the two forms are not interchangeable: a document or content pager wearing the grid form fails, as does a grid footer wearing the content form.
- Breadcrumbs: separators are › chevrons, decorative; the current page is not a link, or is omitted (GOV.UK's form); on mobile the trail collapses toward Home and the parent.

## Dense spec and data surfaces

- Bar: label-value arrangement follows the table rules — text left, numbers right, tabular figures for aligned columns (proportional type with tabular numerals is the converged form; monospace for whole tables is not). Units stand in the header on web tables and with the value on engineering surfaces; both are reported forms, graded by the surface's own kind.
- Open cell: engineering tolerance display conventions are unresearched — no source was found in the research programme. A run that meets tolerance display records it as a corpus gap, never grades it from a neighbouring family's bar.

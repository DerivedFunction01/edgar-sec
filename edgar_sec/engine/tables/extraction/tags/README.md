# tags

## Purpose

Cross-cutting tag overlays: tag sets that annotate host tables without
claiming them. A tag is a value-class inside a cross-cutting subject
(ASC 815 derivatives), applied over whatever family hosts the table;
hosted geometries are combined by construction — a tag never kills,
never competes, and never displaces a host family's claim.

## Contracts

- **Overlay only**: taggers read geometry text and the host family's
  claim; they write nothing into competition results, claims, or scores.
- **The tag set is data**: the ASC 815 set of record (21 tags, 4 axes)
  is declared in `derivatives_tags.py`; triggers follow the taxonomy of
  record, and the FX value-class fires on FX-class instrument vocabulary
  with currencies extracted as values — multi-currency presence is a
  supporting signal only, never the firing rule.
- **Designation is extracted, not inferred**: a stated designation type
  is reported where the table's text states one; otherwise the
  not-stated tag carries the absence.
- **Strategy values and the IR anchor gate**: the objective-strategy
  tag carries its priced phrase splits as values (IR/FX/CP/CR plus the
  risk-management value); the IR carrier's anchor count is recorded
  as a candidate gate read, never enforced as a firing condition.

## Deliberate gaps

- The classification determination (ASC 815-40 / 480 / 470-20) is a
  determination, not a tag set; it is not built here.
- Equity and "other" splits of the objective-strategy tag priced at
  zero on the classifier's population (their phrases never fire
  there) and are not carried; the equity presence is the risk-axis
  tag itself.

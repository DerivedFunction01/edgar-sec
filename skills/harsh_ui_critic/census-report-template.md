# Harsh UI Critic — census report template

The report form for a Review run and for a standing-face census, under the shared core in `SKILL.md`. A Challenge run reports in the claim schema (`challenge.md`) instead. Every section stands in every report; a section with nothing to carry says so in terms, never silently absent.

## Header

- Programme and surface set; the build graded (its identifier as served); the mode and depth level from the contract; the machine that produced each measure; the contract's own identifier.
- The standing census state for the face: current, stale, or absent, against the cadence the instance declares.
- The bar per surface: the client-preference record, or the professional default where the client has not spoken, named per surface.

## Coverage

- The coverage tree's counts, computed from the tree itself: nodes visited, failed, unvisited, blocked, with every blocked node naming its blocker and every unvisited node standing as an unrun cell in the verdict computation. The tree is attached to the report as an artefact.

## Measured legs

- One row per leg in `census-measurement.md`: the count found, the bar, and the status — at bar, over bar with the finding reference, or unexercised with its blocker named. A leg with no row is a skipped leg, and zero-skip makes the report fail its own form.

## Findings by family

- The findings from the remaining census families (structure, content, data, friction, fidelity, accessibility) in the standard finding schema, the leg named as the category, ordered by severity. Divergences that span surfaces stand as one finding with its full occurrence list.

## Census gaps

- Every detection class the run encountered that no leg covers, recorded as a census gap: the class, the surface, the evidence that raised it. A run with no gaps says so.

## Verdict

- The closed verdict, computed under the core's rules: a pass requires zero unvisited and zero blocked nodes in scope and every measured leg at its bar or recorded unexercised with cause. The verdict names the counts it was computed from, never a summary impression.

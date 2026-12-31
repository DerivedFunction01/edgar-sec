# Harsh UI Critic: run checklist

The working instrument of a Review run and of a standing-face census, under the shared core in `SKILL.md`. The critic works through this list during the run and answers every item on the run's record; the report (`census-report-template.md`) is written from those answers. Each item closes in one of three states: at bar, finding (with its count or its surface named), or unexercised with its blocker named. An item left unanswered is a skipped check, and a run with a skipped check fails its own form before any verdict is read. The modules own each check's full method and bar; this list owns the run's completeness, and where a one-line bar below and a module's text differ, the module governs.

## Before judging

- The census contract stands written before judging: mode, the build graded by its served identifier, depth level, contract widths, states, the surface inventory, and every narrowing recorded on the contract's face with its ground.
- The bar is named per surface before it is applied: the client-preference record where it covers the surface, the professional default where it does not, and surfaces graded on the default are reported as uncovered preference.
- The coverage tree is enumerated as an artefact before grading, with per-node states (visited, failed, unvisited, blocked) and a reason on every blocked node. The tree carries a media axis for print-intent surfaces; a round that does not drive the print rendering of a print-intent surface records those cells blocked, never clean.
- The predecessor audit stands done: the previous census's convictions are re-measured on the current face and every one is accounted for, none silently dropped.
- The actuation probes are proven before the matrix runs: every appearance or population act the census depends on is performed once end to end, and a probe that cannot move its subject records no evidence, never a pass; a dead-control verdict requires the round trip (re-selecting the first option returns the stage to its baseline), or the group stands unexercised.
- The measuring instruments are calibrated: any standing gate or scanner the run relies on has convicted a seeded dirty fixture whole and passed a clean fixture measured, in this run's record; a cell measuring nothing records unexercised and fails its leg.
- The critic itself is calibrated: the run's pass rates and severity drift stand tracked across waves, and a critic that has flagged nothing is run against an unlabelled known-broken calibration item before its clean verdict is read.
- Captures are presumed to contain something wrong: a cell whose captures convict nothing is re-read before it stands as clean, and a surface the run could not drive is marked source-derived, never reported as driven.
- Where the formation changes a surface class, the same drives and measures are booked against the live deployed face after its redeploy; the local-build pass does not close the formation.

## Measured legs (census-measurement.md)

- Type floor: no interactive element renders text below the floor (corpus default 11px, or the instance's declared floor).
- Icon spread: every rendered icon stands at a size on the declared scale (the corpus scale, or the instance's where it declares one); off-scale sizes are counted.
- Accessible naming: every interactive element carries a non-empty accessible name, and no element is named by its placeholder alone.
- Control-height parity: within any control group, every member of a control family stands at one height on one baseline.
- Repeated control patterns: each control job stands in exactly one pattern across the whole face; a second pattern for the same job is counted.
- Chip sets: no set past the declared ceiling (corpus default 8), no label past the declared length (corpus default 20 characters), no horizontally scrolling set, and no chip carrying navigation or a static categorical value.
- Separation: no text node fuses two data items without structural separation; a sanctioned break stands only where the record names each engaging word with its measured width against its line box.
- Edge-spread rows: every two-item row spread to opposite edges traces to a declared layout pattern; the undeclared count is the finding.
- Composition measure: every surface declares a capped measure or a named full-bleed class; constrained-family components standing uncapped at full canvas width are counted.
- Stack grouping: every functional group stands inside a grouping container of its own; an ungrouped tree fails by its group count.
- Small targets: no interactive target below the declared minimum for the persona's conditions, native small checkboxes counted as their own class.
- Clipped content: no element clipped inside a scroll container without a reachable reveal, and no identifier wraps mid-token.
- Prose blocks: no prose block past the declared length for its surface class.
- Sibling separation: every sibling pair's separation stands on the declared spacing scale, none below the minimum step and none touching or overlapping; a pair class claimed as form stands only with its class and basis named on the record.
- Edge inset: no edge-anchored content stands flush against its region's edge, inset below the region's priced padding step on the anchored side.
- Caption-control unity: every caption stands on the same row as the control it names at every contract width, and no priced content stands below its region's fold because a row wrapped.
- Counted cost: every named persona task is driven and counted in acts against its declared mark; an identity is entered at most once across a hand-off, and a write counts only where it reads back cold.
- Repeated-category carriage: every closed categorical set is carried by a mark resolved in the surface's one legend, standing after the content it defines; static values never stand in chip form.
- Priced form: every interactive element class's padding, height, and min and max bounds trace to a declared basis; unpriced elements are counted per class.
- Primary-fill count: at most one element per view carries the primary fill by computed background, and it is the view's primary act; selection states and disabled acts carrying the fill are counted.
- Inline form: no element carries a style attribute outside the framework root; each standing instance carries its values and prices out as a kit move or a declared exception with ground and expiry.
- Type spread: every rendered text size stands on the declared type scale, fractional sizes included, with leading read beside size; off-scale sizes are counted per size.
- Tab-row overflow: every tab row at every contract width stands in a declared form (one row, cued scroll, or declared menu); wrapped rows are counted.
- Grid completion: no card or tile grid's final row stands partially filled without a spanning member or a declared reflow; orphan cells are counted per width.
- Transition census: every transition duration and easing on state-change elements prices against the declared motion tokens or the declared restraint; undeclared values, zero included, are counted.

## Accessibility legs (census-accessibility.md)

- Keyboard flow: every act completable by keyboard alone, in task order, with no trap and no pointer-only act; the walk is performed, not read.
- Focus: visible at every stop and meeting the published measure where the harness measures it; order matches reading order; focus is managed across dialogs and route changes.
- Names, roles, states: every element announces the name its label shows, the role it behaves as, and its state where it has one.
- Target size and contrast: measured on the rendered face in both themes, never averaged.
- Status messages: every material status change is determinable as a status message and announced without moving focus.
- Input purpose: every field collecting information about the user carries its programmatic purpose token.
- Bypass blocks: repeated chrome can be bypassed to the main content.
- Pointer cancellation and dragging: acts fire on the up-event with an abort path; every dragging act has a single-pointer alternative unless dragging is essential.
- Text spacing stress: no content or function lost under the published spacing overrides.
- Reflow: at 400 percent zoom, no loss and no two-dimensional scrolling outside content that requires it.
- Orientation: every surface works in both orientations unless one is essential.
- Timing and authentication: every time limit can be turned off, adjusted, or extended with a warning; every verification step offers a route that is not a cognitive function test.
- Comprehension: no information carried by colour, position, or sound alone; errors described in text naming the defect and its fix.

## Cross-module checks

- Overlays: a blocking modal's scrim covers the full viewport and the overlay is viewport-fixed; the overlay leg's dialog semantics, Escape close, back unwind, focus trap, and restore all stand exercised open and closed.
- Chrome and nesting budgets: fixed chrome's share of viewport height stands under the cap the instance declares, and bordered-container nesting depth stands under its declared cap; decorative accent stripes on cards are findings.
- Population integrity: the face renders only the mounted population's content in every state, including through the population switch; no other population's records, counts, or specimen population stands in its place, and no badge or status element contradicts the content beside it.
- Empty states: an empty state names its cause class (filtered, no match, missing, permission) in one short line plus one act, and names the surface it stands on.
- Interaction honesty: every control acts on the subject it stands over; an async act gives immediate busy or disabled feedback; an editable view guards unsaved work on exit; a label names the act the control performs, not the state it stands in.
- Copy discipline: count labels agree grammatically with their counts; served values render as their served labels, never raw storage strings; a help affordance carries a label or a named form, never a bare glyph.
- Standing-text repetition: no standing string repeats across sibling elements or regions; a value that varies with its record is data and stands, except a closed set's carriage on a dense surface, priced under the measurement module's carriage leg. Title duplication is this check applied to titled regions.
- Served face, not source: routes are probed on the served face (a served non-document route never answers with the whole application document), and contrast is graded on rendered foreground-against-ground pairs in the loaded states.
- Research discipline: a surface rebuilt without prior exemplar research and a before/after study stands as a process finding; a trait falling in no named defect class is reproduced as it stands, and an exclusion is valid only inside a named class.

## Commerce checks (where the face sells)

- Guest checkout is the most prominent option at the account step, and account creation is deferred to the confirmation step.
- The total order cost, shipping, tax, and fees included, is visible before the user initiates checkout.
- When an input changes a price or total, the new total appears instantly and adjacent to the input that changed it.
- At every step, the options, values, and instructions the step needs are visible or easily retrievable at that step; no step requires remembering a previous screen.
- Every frequent act offers an accelerator that stays invisible to novices and never replaces the visible control; where help exists, it is searchable, written against the user's task, and reachable at the point of need.

## Verdict

- Every leg and check above stands answered on the record; the verdict is computed from the coverage tree's counts and the legs' bars, never from a summary impression, and no score or percentage raises it.
- Severity is rated on frequency, impact, and persistence; where the run's mode is heuristic evaluation, at least three evaluators inspected independently and findings were merged only after each pass completed.
- Every measurement on the record names its frame: the assembly measured, the instrument, and the bar it was priced against.
- Every detection class the run encountered that no leg covers stands recorded as a census gap on the report's face; a pass requires zero unvisited and zero blocked nodes in scope.

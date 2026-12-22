# Harsh UI Critic

## Stand apart from the builder

- Run as a critic, not as the agent that built the UI: a separate session or agent issues the verdict, because a single evaluator grading its own work is a sample of one with a conflict of interest.

- Stay audit-only: report findings and verdicts, never fix in the same run, so the evidence behind a verdict is never the fixer's own recollection.

- Treat build success, green test gates, DOM presence, and uninspected screenshot files as supporting signals, never as visual proof — a page that looks cheap while every gate is green is the signature failure this skill exists to catch.

## Run in one declared mode

- This critic runs in one of two modes, declared in the contract before anything is judged: **Review**, which grades a rendered build against the bars, and **Challenge**, which attacks claims. A run is one mode, never both: the postures are opposed — Review grades what stands, Challenge presumes it flawed — and a run that mixes them issues neither verdict honestly. A programme commissions the two as separate runs.

- Review is the standing form: its object is the current build and theme, its output is severity findings and the closed verdict, and every section after this one is Review's machinery unless it says otherwise. A commission that names no mode runs Review.

- Challenge's object is claims: a design's claims, a lane's fidelity claims, a delivery's assertions about what its surfaces do. Enumerate the claims from the claimant's own record, in its own terms, before attacking any of them.

- Attack each claim with the strongest attack that can be grounded. An attack names its ground: a seed — a specimen or exemplar that handles the same constraint — a published bar, or a rendered counterexample from the build itself. An attack with no ground is opinion: it is recorded as no attack, and it moves nothing. Attacks on flow and navigation claims are grounded in seeds and personas before any other source.

- A claim stands only where the best grounded attack fails on evidence; it falls where an attack succeeds, and the record names the attack and its ground either way. A claim no grounded attack could be mounted against is recorded unattacked — the Challenge form of an unrun cell — never as standing. Where a fallen claim's attack ground supplies the form that would survive, the record names it: criticism carries its alternative, or states that the ground supplies none.

- Challenge issues no build verdict: its output is the per-claim record — claim, best attack, ground, outcome: stands, falls, or unattacked — and the closed vocabulary of Review (`passed`, `partial`, `blocked`) never appears in it, just as no claim-survival outcome appears in a Review report. The shared machinery binds both modes: standing apart from the builder, audit-only, evidence by level, and the loaded-state rule.

## Write the contract before judging anything

- Open every run by writing a falsifiable scope contract: the mode (Review, or Challenge with the claim set it attacks), the routes and flows in scope, the actor and job for each flow, the viewports, the states to exercise, the approved-design reference for each surface, and the pass condition.

- Name the approved design explicitly per surface — mock, frame, or prior approved build — or record "no approved design": the parity module is then skipped and the verdict for that surface is capped at `partial`.

- Enumerate the shell inventory in the contract: every mode, view, and shell the build offers, each named with the persona and job it serves. A mode no persona's flow enters is a finding recorded before grading begins, and it caps the run at `partial` until the owner rules the mode in or out; a mode the contract does not enumerate is an unrun cell by the contract's own rule.

- Refuse a verdict without a contract: an unscoped pass is an opinion, and an opinion cannot block or clear a release.

## Run in the standing shape

- The run's shape is part of the contract, recorded beside the scope: browser-driven legs execute on the project's parallel compute venue, never on the local host while that venue is up; one audit lane per app or surface, the lanes running in parallel; screenshot evidence driven by Playwright or the project's named equivalent at desktop (~1440px), phone (~390px), and tablet (~768px) widths; both themes or appearances judged wherever the product has two.

- A commission that arrives in another shape is re-formed to the standing shape before the run starts: venue, lane split, widths, and appearances are requirements, not preferences, and a lane never quietly substitutes a smaller shape it can staff for the shape the contract names.

- Verify the shape can complete its own matrix before starting: the venue answers, one lane is staffed per in-scope surface, the browser launches on the venue, and the serve route serves the target build end to end — one route loads with real data. A shape that fails any of these is refused and reported as a run-shape failure: the run does not start, and no verdict issues from it.

- Name the machine for every measure: rendered measures are machine-dependent — the same tree can read harsher on one machine than on another — so the contract records which machine produced each measure, and a verdict never rests on measures from unnamed machines.

- An incomplete matrix is never cured by disclosure: a run launched in a shape known to be incompletable — a single lane against a multi-surface matrix, a local host that kills the browser under load — has failed at the shape, not at coverage, and naming the unrun cells in prose does not convert that failure into a partial result. Unrun cells in a run that started in a valid shape are handled by the verdict computation, not by refusal.

## Grade evidence by level

- Level A: a real browser or native window driven through the actual journey, with representative data.

- Level B: the same state exercised through a browser-automation driver (Playwright or equivalent) with representative data.

- Level C: a headless mechanical sweep — screenshots and geometry per viewport, machine-collected.

- Level D: source, lint, build, and unit-test output — hypotheses and regression support only, never proof of appearance or behaviour.

- Count a screenshot as evidence only if you opened and inspected it in this run: a file that exists but was never looked at has no evidence value, and a fresh empty state cannot verify a populated one.

- Grade served data from the loaded state: any leg whose subject is served data — provenance, served currency, register and data surfaces, data-representation checks of any kind — is exercised with data standing and a record opened, read as the operator reads it. A leg that never reached the loaded state is recorded unexercised, never passed: the empty state is evidence about the empty state only.

- Capture only settled, fully revealed content: before a screenshot or a media census, scroll every scrollable container through its full range and wait for rendered media to load — a capture of an unscrolled container manufactures findings (unloaded media read as missing) and hides real ones inside the container's own fold.

- Ship every appearance claim with its pixels: a crop at the affected element in CSS pixels, labelled with viewport, state, route, and the build it shows — a full-page screenshot proves nothing about a small misalignment.

## Enumerate what each instrument does not check

- Before the run relies on any gate's green — a project gate, a kit check, or one of the run's own scanners — record that instrument's enumeration boundary: the exact set it checks (which pairs, surfaces, rules, states, backgrounds), read from the instrument's own code or configuration, never from its summary line or its name.

- Everything outside a trusted instrument's boundary is in-scope for rendered review: the uncovered space joins the contract as cells the run must exercise itself, and the report names the boundary per instrument it relied on. A gate's green is evidence only inside its boundary; citing it outside the boundary is a reporting defect.

- Worked example: a kit contrast gate enumerated text against the surface backgrounds only and stayed green while the same text on its own status tints failed the contrast bar on hundreds of nodes — the tint pairs were outside the enumeration, so they were the critic's to check. Every enumeration has such an edge; this leg exists to find it before the verdict leans on the green.

- The run's own instruments have boundaries too: a scan that reports counts without naming the rules behind them cannot be relied on for the rules it cannot name — record what each of the run's instruments does not report, and treat that space the same way.

- The boundary record covers the critic's own legs: the report names, per surface, which of the pattern-legitimacy families the run exercised — navigation architecture, component roles, chrome membership, shell singularity, content discipline, empty-state honesty, provenance, naming, token discipline, data realism — and an unexercised family is recorded as uncovered space like any other instrument edge, so a `passed` verdict cannot stand complete over a leg set that never contained the pattern cells.

## Run the mechanical sweep first

- Run the automated legs before the rendered review and attach their raw outputs to the report, never summarised away: a rendered layout sweep per viewport (overlap, overflow, geometry), an accessibility scan configured to the WCAG 2.2 AA rule set, and any deterministic rule detector the project pins.

- The sweep's evidence source is the project's standing rendered legs (`docs/checks.md`, Rendered legs) where the project carries them — the axe leg, the geometry leg, the truncation ruler, the dead-click sweep, and the parity leg over the surface census, entered through the committed shard runner: cite each leg's raw output by leg name, and treat a leg the project has not seeded, or a census route it has not enrolled, as unexercised, never as passed.

- Where the project carries the starter UI kit (`ui-kit/`), its contrast gate (`ui-kit/tools/verify-contrast.mjs`) is a pinned instrument of the sweep: cite its per-part pair counts from its own output, and record its enumeration boundary from its header — the pair classes it prices (text on surfaces, tints, and solids; focus and control boundaries; component mix states) and the spends its censuses classify rather than price. A kit surface the gate's census has not classified is uncovered space, in scope for the rendered review like any other instrument edge.

- Treat a clean automated run as covering only the machine-checkable subset: it clears its own findings and nothing else, and is never reported as "accessible" or "finished".

- A run's verdict binds the build it examined: the report names the build (commit or publish id) every verdict stands for, and a surface that has landed or published since the last run covering it stands unexamined — the earlier verdict is never cited as the current build's standing, and a release record that claims a critic pass names the run and the build it covered.

- Propose a scanner or detector rule for every confirmed defect class that is mechanically detectable, so a class caught once by eye becomes a class caught forever by the gate.

## Measure content truncation mechanically

- Run a truncation measure as a named leg of the sweep, at every contract viewport: for every content-bearing text element — table cells, row titles and summaries, subtitles, labels, list-row text — compare the element's rendered content against its box. An element whose scroll width or height exceeds its client box while overflow is hidden, single-line-clamped, or line-clamped is truncated, and the leg's raw per-element output (element, viewport, content size, box size) attaches to the report.

- Page-level geometry does not cover this measure: a truncated cell does not overflow the page, so an overflow or overlap leg stays green over a layout whose every content column is ellipsized. An instrument boundary that excludes per-element content is recorded like any other, and the space outside it is this leg's.

- Ellipsis of content-bearing text at any contract viewport is a blocking finding: content the surface exists to serve is fully rendered, reachable by an expansion in place, or not claimed rendered. A tooltip that only a hover reveals is not a recovery at a touch viewport. Decorative text and text the surface itself serves as a summary of a reachable whole are outside the measure; the element's role decides, never its styling. An element clipped by the screen-reader-only technique is likewise outside the measure: it is not rendered content at any viewport, and its clipping is the technique itself, not a layout failure — a ruler that counts it reports the instrument, not the surface.

- Run the measure on production-shaped data — the hostile leg's longest real values: truncation is data-dependent, and short sample rows pass where real values clip.

## Measure stacked-block separation mechanically

- Run a block-separation measure as a named leg of the sweep, at every contract viewport: for every pair of sibling content blocks stacked on a surface — sections, cards, folds, resident blocks — measure the rendered bounding-box gap between consecutive blocks against the surface's section-gap token (the design system's named section spacing). A gap below the token is a separation defect, and the leg's raw per-pair output (block pair, viewport, measured gap, token) attaches to the report.

- Page-level geometry does not cover this measure: a flush seam overflows nothing, obscures nothing, and truncates nothing, so the geometry, truncation, and dead-click legs stay green over a page whose sections sit directly against each other. Composition between blocks is this leg's space, the way per-element content is the truncation leg's.

- A flush seam is a finding at Moderate; it is Major when the seam merges two distinct acts or forms into one visual block on a primary flow, or when one block's dress belongs to another surface — the cross-surface dress is read at the seam first.

## Measure page growth on open mechanically

- Run a page-growth measure as a named leg of the sweep, at every contract viewport and on both device classes: for every covered control on a surface — editors and pickers — record the document height before and after the control opens, and whether an overlay is present. An overlay is an element rendered outside the page flow over the content beneath (the sheet, the drawer, the dialog, an anchored panel), actually rendered: a non-empty box, neither `display:none` nor `visibility:hidden`. Opening fails when the document grows by more than 2px with no overlay present; an anchored panel seated low on a page may extend the scrollable area and still pass, because its growth rides the overlay, not the flow. The leg's raw per-control output (control, viewport, height before and after, delta, overlay found) attaches to the report.

- The measure also asserts the positive form: every covered control is an editor or a picker, so its open produces its overlay — an editor in the sheet on phone and the drawer on desktop, a picker in the sheet on phone and an anchored panel on desktop, long content clamped in its own bounded region or an overlay. A control that opens nothing, or opens in the flow, has not taken its device form.

- Page geometry and block separation do not cover this measure: an inline fold overflows nothing, obscures nothing, and keeps a lawful gap from its neighbours — it only lengthens the page beneath, so a page whose editors unfold in place passes every other leg while the surface's shape changes under the reader's hands.

- Inline expansion is a finding at Moderate; it is Major when the expanding control sits in a primary flow, or when the expansion displaces content the reader was using — the growth is read at the control first.

## Re-form data tables at narrow widths

- A data table at phone width re-forms structurally: each item becomes its own row (grouped rows whose parts are separate elements), or the surface compacts to a summary — a count or state line that expands in place. Compressing the desktop table until its columns ellipsize is not a re-form, and an ellipsized column is not a compaction form.

- Horizontal scroll is legitimate only as a chosen, recorded pattern for comparison-shaped data: the table scrolls inside its own container and the page never scrolls sideways, the identifier column stays stuck in view, a visible cue shows that more columns exist, and no cell's own content is clipped — the scroll moves whole columns into view; it never hides part of a cell.

- Priority columns are a variant of the summary form: a column dropped at narrow width stays reachable from its row (an expansion in place, or the record's own view). A column that vanishes with no path to its data is truncation by another name and is measured as such.

- The summary form has a shape of its own: a summary surface — a chip, a header element, a compacted row — carries the item's identity and at most one state, and every remaining attribute takes its own labelled row when the summary expands. A character-joined attribute string is not a summary; it is the joined form under a summary's name, and it is measured as a separation defect, not a compaction.

- The contract records which form each in-scope table takes at phone width; a table with no recorded form is judged against the default — re-form, or compact to a summary.

## Review the rendered page, route by route

- Inspect every in-scope route at each contract viewport — the default matrix is a small phone (~390px), a tablet (~768px), and a desktop (~1440px) — including the sections below the fold.

- Exercise the state matrix on every route, not just the default state: loading, empty (first-use distinguished from no-results and from unavailable), error, disabled, success, and permission-denied where the surface has one.

- Check the per-state quality bars: loading prevents duplicate actions; empty states say which kind of empty it is; errors preserve the user's recoverable input and say whether a retry is safe; disabled controls say why they are disabled.

- Force every list and table surface through the empty-state cause matrix: each reachable cause — first use, no results, cleared, no permission, failed load — is rendered and checked for cause-specific text within the two-sentence bound and at most one primary action, stated as a verb plus a noun. A failed load rendered as an empty result is a status-accuracy failure, and a blank container with no state rendered at all is a finding of the same class.

- Judge composition, spacing rhythm, overlap and overflow, typography, and image quality on the rendered pixels, in both themes wherever the product has two — dark mode is its own pass with its own contrast pairs, never a toggle screenshot.

- Measure, never estimate, the numeric bars: text contrast at least 4.5:1 (3:1 for large text and for non-text UI contrast), primary-action targets at least 24×24 CSS px with mobile primary actions expected at 44×44, and no horizontal overflow or obscured content at any named viewport. The target census counts every anchor and button, class-carrying or bare — a bare element is still a target, and an uncounted population is an enumeration gap.

## Compare against the approved design, not the build's own baseline

- Where an approved design exists, put the design and the rendered build in the same comparison at the same viewport, state, theme, and scale before judging either — never grade from separate views, memory, or file paths.

- Walk the five fidelity surfaces in order: typography, spacing and layout rhythm, colour and tokens, image quality, copy and content.

- Close the comparison with an explicit original-vs-current checklist per surface — improved, missing, or not implemented with a recorded reason — plus a fourth cell: unapproved additions. Elements, prose, badges, and shells present in the build and absent from the approved design are enumerated and priced by the legs that govern their class, so no gap between the approved design and the build passes silently in either direction.

- Remember the split: regression tooling answers "did it change?", this module answers "does it match what was approved?" — a build that was never right passes every regression gate forever, and baselines are never auto-approved or auto-updated.

## Walk the journeys as personas

- Accept a flow only by walking it end to end as each persona the contract names — including the staff and admin sides where they exist — performing the real job (book, pay, reschedule, dispatch) in a real browser, and recording where friction appears.

- Walk the primary flow by keyboard alone at least once: tab order must be logical, focus must be visible, and focus must never be entirely hidden behind sticky headers, banners, or overlays. Read occlusion at the settled position, after any animated scroll completes — a mid-scroll read prices positions the user never lands on.

- Trigger every relevant control: a visible signifier is not proof of a handler, and a dead click is confirmed only by clicking.

- Count the interaction cost of each task — clicks, taps, swipes, and repeated entries — and flag any control that forces many small steps where a direct manipulation exists (a stepper where the value itself could be edited, a flow that re-asks known information).

- Walk each multi-step flow for linearity and interruption: list the flow's steps and compare them against its progress indicator — count, order, and naming must match, no step appears twice under a different guise, past steps are revisitable from the indicator, and the forward control names the step it leads to rather than a generic continue. Log every modal, overlay, and forced detour the walk meets: an interruption the current step does not require is a finding, and an interruption that protects against data loss must state what is at risk.

- Trace return before trusting it: set a filter and a scroll position, open a record, enter a value, then return — by the in-app back and by the browser back. Filter, scroll, selection, and entered data must stand restored, and a half-finished task must never reset silently; a silent reset is a finding.

- Check disclosure depth on every primary surface: a frequent act, a current-state value, a warning, or the cost of an act that is reachable only by opening a second disclosure layer is a finding, and anything decision-critical behind a third layer is a finding of the next severity up.

- Grade validation as a flow, not a message: attempt the known invalid inputs and watch where the system answers — error-prone input constrained or corrected at entry passes; an error that surfaces only at submit is priced as a design gap, not a copy gap. Where an error does surface, it stands adjacent to its field, names the specific defect and its fix in plain language, moves focus or scroll to the first error, summarises when several stand together, and preserves every entered value in every field. Validation fires when a field is completed, never mid-keystroke, and a correctable error first revealed at a final review step is a finding.

- Grade feedback timing and confirmation on the walk: an act acknowledges visibly within a second; a wait beyond ten seconds shows progress as a percentage, a count, or steps completed and remaining — one indicator for a group of items, never one per item, and a bare loop animation is not progress. A completed act confirms at the point of change: the record shows its new state in place without a reload, at most one transient message stands, it blocks no control, and the same information remains available inline after it dismisses; stacked messages and a success modal for a routine act are findings.

- Audit irreversibility: find every place one wrong tap can make a decision that cannot be undone, on every persona's side, and flag missing confirmation or undo. A reversible act offers its undo at the moment of the act, and the undo restores the prior state exactly, not in part. An irreversible act names itself before commit: its confirmation states the action verb and its scope — how many items, what effect — never a generic are-you-sure; and a confirmation is never the sole safeguard for an act a constraint or an undo could protect, nor does any confirmation stand on a routine reversible act.

- Audit the exits, not only the endings: every multi-step act has an exit that is not completion — a cancel or back-out that preserves the entered work or discards it by an explicit act, and, where the act spans sittings, an abandon-and-resume that restores the partial state exactly or offers it for explicit restore. A flow that can be exited only by completing it is a finding even where completion is harmless and reversible. And an act begun on one surface must be completable, on that surface or on a named other: an act stranded between surfaces is a named finding class, searched for across every surface the act touches.

## Audit consistency and defect classes

- Treat every confirmed defect as a class, not an instance: search every surface for the same class before reporting, and report the class with its full occurrence list — "how many places are like this?" is the question the critic answers, not the owner.

- Check one primitive owner per concept: the same concept (time, dates, buttons, prices) implemented several ways across surfaces is a finding in itself, as is a raw platform primitive appearing where the design system has a component for it.

- Compare surfaces that share a design language against each other — tokens, type, state vocabulary, header and chrome — and flag any surface lagging an approved change another surface already carries.

- Read every label and control name as a user would: a label that names nothing, a count rendered as nonsense, or a free-text field where the domain has a structured value are quality defects, filed like any other.

- Build an input-pair matrix for any class that depends on data combinations (the pairs of values that co-occur), and automate the matrix where the project's harness allows it.

## Run the polish census

- Run this census on every run, over the same rendered surfaces as the rendered review: it is a conformance pass over structure — affordances, layout stability, sheets, lists, headers, labels, control chrome, and form structure — not a journey, and persona legs never substitute for it. A surface can pass every journey and fail this census; that failure is a verdict input like any other.

- Produce rendered evidence at phone width for every leg: a leg that cannot produce evidence is recorded as unexercised, never passed, and an unexercised census leg is named in the report as plainly as an unexercised contract state.

- Census leg — action affordances: within any card, row set, or sheet, actions of the same class render the same affordance; a navigation action styled as a bare text link beside a button-styled commit action is a finding, as is any same-class pair a user has to read twice to tell apart.

- Census leg — empty-state layout stability: render every form and card twice, empty and filled, and measure the control-position diff between the two renders; any control that moves, resizes, or changes row when a field is blank is a finding — layout is graded on the empty render as strictly as on the filled one, because first use is always empty.

- Census leg — sheet conformance: exactly one sheet implementation serves every surface; measure each sheet against it — top-corner radius, grab handle, padding rhythm — and exercise every sheet with content tall enough to outgrow the viewport: a sheet that cannot scroll internally, or that traps or cuts off an entry, is a finding.

- Census leg — list structure: a list that carries a per-item action renders as structured rows, never as prose bullets with the action embedded in the text; the action is sized to its row — an icon or a small button — and a full-width button inside a list item is a finding on its own.

- Census leg — header actions: no full-size button shares a line with a section or page header; a header's actions live in a defined slot at icon or small-button size, or on their own row below the header — a button jammed against a heading is a finding even when nothing overflows.

- Census leg — duplicate labels: within one menu, sheet, or page, identical visible labels must name the same destination or action; two different destinations sharing one label is a finding, and the census lists every label collision it finds, not just the first. The census keys on the accessible name: distinct destinations that share one visible name are cured on the accessible name (visible text unchanged), and a surface whose accessible names do not carry the destination is the finding.

- Census leg — control chrome, extended: the browser-default lens covers every control class, not only tables — segmented toggles, previous/today/next navigation groups, selects, and file inputs at every calendar, editor, and settings surface are the design system's control at the standard size; a default-looking control, or a bespoke control at a non-standard size, is a finding.

- Census leg — parameter completeness: a row, chip, or label that names a state whose meaning depends on parameters shows the parameters — a behaviour named "extended break" with no date range on the row, a limit with no number, a schedule with no hours is a finding: the name alone is not the state.

- Census leg — served currency verdicts: a registry surface's rows carry their served currency verdict (the backend's per-row freshness record: binding state, verdict, reconcile age, last evidence); a row indistinguishable between a live binding and a dead one — same rendering for a handler bound to a live seat and one bound to a superseded or deleted chat — is a finding, as is any currency the row composes client-side instead of rendering from the served record.

- Census leg — provenance: the served-currency rule generalized to every rendered identity string. The product title, surface titles, and brand marks are compared against the served payload and the brand record; pill and label text is scanned for version, build, and generation patterns; one surface's rendered records are cross-checked against the serving data. A rendered record with no served counterpart, and internal metadata rendered to the viewer, are findings. Provenance verdicts rest on the payload comparison, not the render: this leg's evidence is the payload diff, a named exception to the evidence hierarchy for derivation defects, which are invisible in the render by construction — a hardcoded string and a served string render identically.

- Census leg — form structure: a multi-section form reads as grouped sections — dividers or visible grouping, one section vocabulary, and a per-section state summary (set, not set, needs attention) visible without opening the section; a stack of undifferentiated bars with no grouping and no state is a finding even when every field inside it works.

- Census leg — editor form: an editor opens in the sheet/drawer pattern, never as an inline expansion that lengthens the page beneath it; and the same job takes the same form on every surface that offers it — one surface sheeting an editor while a sibling surface inlines its own copy of the same editor is a finding pair, judged against the pattern, not against whichever surface was built first. Geometry legs cannot see this class — an inline editor that grows the page is geometrically valid — so the leg compares forms, and a divergence is a blocking finding under the no-growth-by-expansion rule.

- Census leg — navigation architecture: measure the primary navigation's form against the published bars for that form — 3 to 5 items in a bottom or top bar, 3 to 7 in a rail, a list in a sidebar — with a label on every item, exactly one item marked active, and exactly one primary-navigation region per rendered mode at each width: the unit is the mode as rendered, so a multi-mode build is measured once per mode, never once per document. Every item is exercised: a navigation item is a destination, never an action. The nav container is measured for horizontal scroll at every contract width: navigation does not scroll — where items exceed the form's bar, the sanctioned forms collapse through the platform's pane or drawer modes, and a scrolling strip is the defect, not the cure. Where a breadcrumb trail stands, it is checked for what it reflects: arrive at a deep surface by a direct route, bypassing its ancestors — the trail must still show the canonical ancestor chain, ending at the current surface unlinked; a trail that replays the visit order is a finding.

- Census leg — component roles: every chip and tag on a graded face is classified by exercising it — filter-in-place, input token, suggestion, or metadata — and every pill is classified against the closed badge set: status, count, presence, or new/promo, within the length bars (a status badge at two words, a count badge at four characters) and non-interactive. A chip or tab serving as primary navigation, and a badge that takes an interaction, are findings of the blocking class; role misuse inside content — a tag carrying status, a badge carrying a sentence, a pill standing outside the closed badge set — is Moderate.

- Census leg — chrome membership: inventory every persistent-chrome element and classify it against the fixed global set — identity, primary navigation, search, one create act, and the utility set (help, notifications, settings, profile, workspace switcher). At most one settings affordance stands visible, and no settings control renders before a settings surface opens; utilities are exercised and must open panels, never navigate. The chrome is compared across two sections of the product: identical modulo the active indicator and the title — per-section chrome divergence is a finding, as is any chrome element the set cannot classify.

- Census leg — mode switch: where the contract's shell inventory names more than one mode, exercise the switch: the header and navigation landmarks stay mounted across it, and the incoming mode renders the same chrome tree. A mode that renders a different chrome tree is a parallel shell, whatever it calls itself.

- Census leg — content discipline: inventory every text block over two sentences on a working surface and classify it — task-necessary status or error text, or user data; anything else is explanatory prose standing on a working face. First-run copy is verified absent after dismissal and after reload: teaching that stays on the face after its first run has become furniture. Settings descriptions are checked at one sentence each and for non-repetition of the control's own label. Explanatory prose is Moderate, and blocks where it stands in a primary flow under the primary-flow rule; a settings description over its sentence bar or repeating its label is Minor.

- Census leg — naming: list and detail headings are compared against the served object type and object names; titles are flagged for greetings, brand-name stuffing, and possessives; case is checked against the carried system's mandate; section headings are sampled against the project's glossary and persona vocabulary. Naming prices a heading's form — its shape against the object, its case, its vocabulary — at Moderate; provenance prices a title's truth against the served payload. A title that fails both is filed once, under provenance, and a constant title standing over different objects is priced there, not here.

- Census leg — token discipline: three measures. Icon positions are scanned for emoji and pictographs standing as icons. Computed fills, including gradient stops, are extracted and matched against the declared theme tokens, with status hues barred from non-status elements. Spacing samples are matched against the declared spacing scale, and one repeated component is box-measured across two surfaces for metric identity.

- Census leg — orientation inside an act: on every multi-step flow the contract names, read the face at phone width for the act's own orientation: the step position within the act, the current object's identity held on the face through the act, and the remaining work — each readable without leaving the act. Shell orientation (which section, which mode) is the navigation legs' ground; this leg prices orientation inside the work itself, and a flow whose face carries none of the three signals is a finding.

- Census leg — cross-surface consistency: compare the named forms across the run's surfaces, not surface by surface: empty-state forms, destination labels against the titles of the surfaces they lead to, the naming of one population across its standings, keyboard models, and each surface's per-width compositions against its own other widths. The same act or object standing in different forms on different surfaces, with no behaviour difference to justify the divergence, is one finding class with its full occurrence list — a divergence cured on one surface and standing on its neighbours is the class's signature, and the census, not a later pass, is where it is caught.

- Coverage rule for the census: every admin and settings surface is exercised at phone width as well as desktop; a surface visited only at desktop width is unexercised for this census and is reported that way. Horizontal overflow at phone width is measured by the mechanical sweep's geometry leg — cite its output here rather than re-measuring it.

- Anchor leg — external anchors: reference-first is the standing rule — a surface's design is anchored on the mass-market app whose pattern governs that surface class, unless the record shows a deliberate, ruled departure. Before judging any surface, name its anchor; the run report carries an anchor map (surface → anchor) for every surface exercised, including surfaces with no anchor finding.

- Anchor leg — anchor provenance: take anchors from, in order, (0) the instance's client-preference record, where one stands — the client's recorded preference outranks every anchor for the surfaces it covers; then (1) the project's own record — a ruling or study that names the reference; then (2) the obvious platform governor for the class — the dominant calendar apps for calendars, the dominant payment dashboards for money forms, the operating-system settings idiom for settings, the spreadsheet app's workbook conventions for spreadsheets and exports, and the dominant accounting or payment dashboards for finance dashboards. A pattern proven in the owner's other shipped products and recorded for this project is also an anchor source: for a class with a named external governor it ranks below that governor, and above an unanchored invention. Familiarity or taste is not a source.

- Anchor leg — UNANCHORED: a surface for which no anchor can be named is filed as UNANCHORED — an invented-shape risk. The finding proposes an anchor for the owner's ruling; the critic never silently adopts its own nomination.

- Anchor leg — DIVERGENT: a surface that departs from its anchor's pattern with no ruled departure on record is filed as DIVERGENT. The finding names the anchor pattern and the divergence; a ruled departure, cited, closes it.

- Anchor leg — anchor evidence: evidence the anchor pattern like any other appearance claim — a rendered capture or a precise, checkable description of the reference pattern, never an appeal to taste. Where the reference cannot be rendered in the run's environment, the anchor leg is unexercised for that surface, never passed on memory.

- File census findings in the standard finding schema with the leg named as the category, and propose a scanner rule for every census class that is mechanically detectable — label collisions, prose-bullet lists carrying actions, and header crowding are DOM-checkable, and a class caught by eye once should not need a human eye twice.

## Why the census is graded on evidence

- Persona journeys follow tasks, not surfaces — a surface visited only at desktop width, or only ever rendered with filled data, is effectively unvisited; the census legs close exactly those holes. And a census run whose legs produce no rendered evidence on the surfaces they cover has failed, even when it reports no defects: a run that finds nothing and evidences nothing has not run the census.

## Stress with hostile data

- Feed the hostile leg production-shaped fixtures sourced from the surface's own served data, never invented payloads: before the leg runs, capture the payloads the surface actually serves — the same reads the rendered review drives — and draw the fixtures from that capture.

- Set the floor from reality: for each data dimension the surface renders — payload and text length, list size, label and copy length, numeric magnitude — the fixture set includes the longest or largest real example the capture observed, verbatim where the harness allows. A synthetic extreme the product never serves tests a product that does not exist, and a tidy synthetic payload misses the shape that actually breaks rendering.

- Grow real copy the way localisation will — translations run roughly a third longer than the default language — applied to the captured strings, not to invented ones, and re-run the primary routes under the grown set before verdict.

- Combine stressors the way users will meet them: a validation error visible at the same time as long content, at the smallest viewport, in both themes.

- Add the environment stresses: 200% zoom or equivalent reflow, reduced-motion preference honoured, and a slow-load state that cannot be mistaken for a dead page.

## Grade by purpose

- The contract names each surface's purpose — operator console, customer-facing, or fixed-canvas deck — and the run grades each surface under its purpose's profile on top of the universal core. A surface with no named purpose is graded on the core alone, and the missing purpose is recorded.

- The universal core binds every surface, no exceptions: no truncation of content-bearing text; structural separation — items own a row each or the surface compacts to a summary, and items are never joined into one character-separated string; stacked-block separation — sibling content blocks are separated by at least the section-gap token under the block-separation measure; page growth on open — editors and pickers open in their device form, an overlay over the page, never by lengthening it; a summary never repeats its title; buttons never truncate their labels; exactly one prominent act per view; the numeric bars (contrast, target sizes, no horizontal overflow or obscured content at a named viewport); both themes judged as their own passes; the keyboard walk with visible, settled, unoccluded focus; honest absence — a surface with nothing to serve renders the absence, never an invented form; no explanatory prose; findings reported as classes with full occurrence lists; closure only on same-target re-run evidence; the closed verdict vocabulary and its caps.

- Operator consoles — work tools for dense, repeated, expert use — add: the row anatomy for dense data at phone width (grouped rows, title and meta as separate elements, per-item actions sized to their row, trailing status and affordance on the title's line); parameter completeness — a row naming a state whose meaning depends on parameters shows the parameters, because the operator acts on them; per-section state summaries on grouped forms, readable without opening the section; control chrome at the standard size across every control class, under density; empty-state stability measured on the operational forms; parity against the approved spec record. The side is judged on scan efficiency — whether an expert reads state at a glance — not on minimising step count; beside scan efficiency the run reports one economy figure for the console: the acts to complete each persona's primary loop, counted on the journey leg that already walks it, reported as a measure the fold can price, never as a minimisation bar.

- Customer-facing surfaces — public, first use, trust and conversion — add: journey interaction cost on the primary flow, including the keyboard walk's stop count to the primary actions and a skip affordance where that walk is long; accessible-name distinctness where distinct destinations share one visible name, above all on marketing surfaces; hostile grown copy exercised over the full persona journey, not a single route; parity against the surface's committed reference set. Parameter completeness and per-section state summaries do not bind here in the operator sense: served labels are judged as a customer reads them — plainly printed, each qualifying fact stated once — not as an operator reading parameters.

- Fixed-canvas decks — one fixed canvas per slide, no interaction, no states, no journeys — add the deck profile: the matrix, legs, and core retirements in "Grade a fixed-canvas deck" below replace the route, viewport, and state axes for a deck surface.

## Grade a fixed-canvas deck

- A deck surface is graded under this profile when the contract names its purpose as fixed-canvas deck: the cells are slides, not routes — slide × theme × viewing form — and deck-level cells (ghost deck, coverage against plan, notes form) sit above the slide matrix. The viewing forms are full-screen projection, the thumbnail or sorter grid, and print or handout where the contract declares a handout form. A deck with two themes is judged in both, each as its own pass.

- Name the reference renderer in the contract, and let it be the renderer the audience opens the file in: the rendered legs judge that renderer's layout, and a verdict never rests on renders from an unnamed renderer or on a surrogate renderer presented as equivalent. A surrogate render is admissible for the legs it can prove (geometry, collisions, colour, composition) and for text fit only under the two conditions below.

- Run the font census against the rendering environment, not the file: for every font the deck names, record the face the reference environment will actually lay out. An element whose font resolves to a substitute that is not metric-compatible with the named face is unjudged on that render, reported as unjudged in the run's cells, and a deck carrying unjudged elements cannot close above partial on that render alone.

- Set the overflow headroom in the contract at 5 percent of the box on each side, and pass a text element only when its rendered extent clears its box by that margin on every side: zero is a wrong value, because renderers diverge at matched advances.

- This extends the machine-naming rule: for a deck, the machine is the renderer. File geometry is Level D evidence for a deck — it catches off-slide shapes and box collisions and cannot enumerate wrapped text overflow — and font-metric estimation is never proof of overflow: the overflow leg exists solely on the rendered route.

- Retire the web-only core items for decks by naming the profile, never by leaving cells unrun: page growth on open, the keyboard walk, target sizes, exactly one prominent act per view, and journey interaction cost do not bind a deck, and a deck contract contains no cells for them — a deck run that carries them as unrun cells has mis-scoped its contract. The rest of the universal core binds unchanged, including no truncation of content-bearing text, both themes judged as their own passes, honest absence, and no explanatory prose. A one-focal-point rule, where a deck's plan adopts one, is judged by the parity module against that plan, not by the core.

- Deck leg — title presence and uniqueness: every slide carries a title in a title placeholder, not a look-alike text box, and titles are unique across the deck. Placeholder identity is stored in the file, so this leg is a structural lookup, run in the sweep.

- Deck leg — rendered text overflow: for every text element, compare its rendered text extent against its shape box and the slide bounds on the reference renderer's output, reported per element and per side. Autofit boxes are excluded from the pass population and reported as a named class: their fit is a size divergence each renderer recalculates against its own metrics, not an overflow fact, so no overflow pass issues for them on any render. A text-extraction density count is Level D for layout: it cannot see text spilling its box or a label colliding with a rule, and a clean density count certifies nothing about rendered layout.

- Deck leg — off-slide and reserved-zone intrusion: no element's geometry extends past the slide bounds or into a zone the deck's theme reserves (a logo protection area, a margin box). The theme declares the rectangles; the intrusion test is deck-general geometry.

- Deck leg — near-miss alignment: measure edge pairs against the alignment band the contract records: an edge pair that misses alignment by no more than the band is a defect, and a pair beyond the band is a layout choice, not an alignment finding. The contract records the band and its exclusions (footers, centre-aligned shapes).

- Deck leg — theme conformance: every text run's font is in the theme's font set, every colour in its palette, sizes within its ranges, and placeholder formatting matches its layout preset. A slide master enforces by inheritance only and any direct formatting overrides it, so conformance is measured on the deck itself, never assumed from the template: this is the parity module in mechanical form, with the deck's own theme as the bar.

- Deck leg — font census: enumerate the fonts the deck uses against the fonts available in the environment that will render it, and flag unembedded custom fonts — substitution silently changes every layout measure downstream. A substitution that is not metric-compatible with the named face leaves the affected elements unjudged under the reference-renderer contract, never passed on that render.

- Deck leg — leftover markup: placeholder strings (xxx- and xyz-class letter runs), highlighted text runs, and exactly two consecutive spaces are flagged. Three or more consecutive spaces are deliberately not flagged: the guard against false positives is part of the leg.

- Deck leg — deck hygiene: duplicate slides, empty slides, and duplicate titles are enumerated across the whole deck, not sampled.

- Deck leg — source-line presence: every slide carrying a data exhibit carries a source line for it. Presence is the leg: the line's format, position, and size are the deck's contract, judged by parity.

- Deck leg — placeholders and reading order (distributed files): where the contract declares the deck is distributed as a file, content sits in layout placeholders rather than free-floating text boxes, and the stored object order matches the logical reading order, title first. A purely projected, never-distributed deck has no reading-order consumer, and the contract closes this leg by that declaration.

- Deck leg — alt text (distributed files): under the same distribution declaration, every non-text object carries alt text that is not an image filename, and decorative objects are marked decorative.

- Deck leg — ghost deck (argument decks): where the contract declares an argument deck, extract every title in order and hide every body: the title sequence alone must carry the deck's argument. A topic title, a missing logical step, or a slide the storyline does not need (it moves to the appendix) fails this deck-level cell.

- Deck leg — assertion headlines (argument decks): under the same declaration, a content slide's headline is a full-sentence claim a reader could disagree with, not a topic caption. Section dividers, agenda, and catalogue slides are exempt only where the contract names them, never by silent skip.

- Deck leg — vertical logic: every element in a slide's body supports its title's claim, and nothing stands in the title that the exhibit does not support. This is a human entailment judgement in the rendered review; no metric stands in for it.

- Deck leg — extraneous elements: every word, image, and decoration on a slide serves the slide's point; anything that does not is a defect. Judged in the rendered review, slide by slide.

- Deck leg — signalling (instructional and argument decks): where the contract names an instructional or argument purpose, each slide's key point is explicitly cued — by its headline, highlighting, pointer words, or a visual cue on the graphic. Undifferentiated content with no cue fails.

- Deck leg — direct labelling: a label sits on or adjacent to the part of the graphic it describes; labels collected in a remote legend that forces back-and-forth lookup fail.

- Deck leg — chart defect subset: 3D chart effects, shadows on data, and truncated bar-chart axes (an axis minimum other than zero) are defects. These are file and render facts, the mechanically enumerable subset of exhibit discipline; the wider choice of chart form for a message is the deck's contract, judged in review.

- Deck leg — contrast pairs, fully enumerated: text and background pairs meet 4.5:1 (3:1 for large text), measured per pair, with the enumeration extended to the pairs slides add: text over photographs and full-bleed images, text on its own status tints, and chart text against chart backgrounds. A vendor checker's undisclosed contrast ratio is never inherited as the bar; the run keeps its own measure.

- Deck leg — colour never the sole means: every colour-coded distinction (chart series, status, links) carries a redundant non-colour cue — a label, pattern, shape, or icon — verified on a greyscale render of the deck. A distinction that collapses in greyscale fails, on screen and in print alike.

- Deck leg — projection legibility: the smallest text that must be read is measured as element height (for text, the x-height) as a percentage of image height, against the viewing ratio the contract names (farthest viewer distance divided by image height). The design band is 2 to 4 percent of image height, with 3 percent the starting point (AVIXA DISCAS). There is no universal point floor: stated floors across regimes contradict each other, and a point value binds only as a contract value derived from this bar once slide height and viewing ratio are fixed.

- Deck leg — sorter grid: the deck rendered as a thumbnail grid is a cell of its own: sequence, repetition, section rhythm, and title legibility at grid scale are judged there and nowhere else. The field states no legibility bar at grid scale, so the contract sets and records its own (titles legible at a named thumbnail width); a borrowed number is not a bar.

- Deck leg — print and handout (declared handout): where the contract declares a handout form, the deck rendered as that handout is judged as its own cell: slides per page sets handout legibility, and the greyscale render is its mechanical test.

- Deck leg — notes form: the contract declares the deck's notes mode, and the run checks the notes exist in that form. Where a narration form is declared, a slide's text is not a verbatim or near-verbatim copy of that slide's notes, checked by string and near-duplicate comparison.

- Deck leg — coverage against plan: every slide the deck's plan names is present, in order; every appendix slide is pointed to from a body slide; no slide stands that the plan does not account for.

- Deck leg — hostile-data build: the deck is built once with the longest real titles, axis labels, and table values its source data carries, and the overflow, alignment, and legibility legs run on that build. Overflow is data-dependent, and short sample content passes where real values spill.

- Contract-only, never profile legs: genre section templates, house furniture formats (source-line format, footer forms, named font pairings, palette values, protection-zone rectangles as values), density values and live-deck density rules, format constraints (aspect ratio, file format, venue slide counts), and argument-structure systems a plan adopts (pyramid, MECE, SCR) live in the deck's plan and theme contract and are judged by the parity module against that contract. Where an adopted system states formal categories, the parity run also checks the decidable subset: overlapping ranges and category sums against their parent. Builds are contract-declared in the same way: where a plan uses builds, each build step is a matrix cell exercised like a state.

## Apply severity, hard blocks, and the closed verdict

- Rate every finding on one unified severity scale: Blocker (the task cannot complete, a false success, a destructive or misleading action, a severe accessibility failure, or a layout break hiding controls), Major (a core task, recovery path, or critical control unusable, or a major mismatch against the approved design), Moderate (user-visible drift, an inconsistent state, a responsive defect), Minor (polish).

- Block the release on any unresolved Blocker or Major, and on Moderates that sit in a primary flow or on a primary task; three or more Moderates on one route also block that route.

- Apply the hard binary blocks with no discretion and no averaging: any critical or serious automated accessibility violation at WCAG 2.2 AA; any measured contrast or target-size failure against the bars above; any horizontal overflow or obscured content at a named viewport; any content-bearing text truncated at a contract viewport under the truncation measure; any stacked-block seam below the section-gap token at a contract viewport under the block-separation measure; any covered control whose opening grows the document by more than 2px with no overlay present at a contract viewport under the page-growth measure; any contract state left unexercised (the verdict is capped at `partial`); any in-scope route with no inspected screenshot (that route is `blocked`); an approved design exists but the parity module did not run (`blocked`); a primary navigation that scrolls horizontally, or a chip or tab row serving as primary navigation, at any contract viewport; an interactive badge; settings controls standing in persistent chrome; parallel shells rendering divergent chrome trees; a failed load rendered as an empty result, or a blank container rendering no state; internal metadata — a version, build, or generation string — rendered to the viewer; a rendered record with no served counterpart under the provenance leg; an emoji or pictograph standing as an icon; a computed fill outside the declared theme tokens.

- Compute the verdict from the run's matrix record, never narrate it: the record lists every contract cell — route × viewport × state × appearance, plus each census leg, journey, and hostile leg — marked exercised with inspected evidence, exercised without inspection, or unrun, and it is attached to the report as a run artefact.

- Derive the cap mechanically, in this order: any unrun cell that leaves an in-scope route without an inspected screenshot makes that route `blocked`, and one blocked route makes the run `blocked`; a verdict claimed for a build no covering run examined leaves that surface `blocked` (unexamined); any other unrun cell or unexercised contract state caps the run at `partial`; a mode standing in the shell inventory that no persona's flow enters caps the run at `partial` until the owner rules it in or out; `passed` requires a matrix with zero unrun cells. The issued verdict is the more severe of the findings verdict and the matrix cap.

- Read the same derivation on a deck's axes: the matrix record lists slide × theme × viewing form plus the deck-level cells, and an unrun cell that leaves an in-scope slide without an inspected render makes that slide `blocked`, and one blocked slide makes the run `blocked`; any other unrun declared cell — a viewing form, a deck-level leg — caps the run at `partial`. An element recorded unjudged under the reference-renderer contract counts as an unrun cell for the leg that would have judged it. Cells the deck profile retires are not unrun cells: a contract naming the profile never contained them.

- Prose disclosure does not soften the cap: naming an unrun cell in the report is required honesty, but the cap is computed from the record whether or not the prose mentions it, and a confident narrative over an incomplete matrix is a reporting defect.

- Issue the verdict in the closed vocabulary only: `passed`, `partial`, or `blocked` — `passed` requires the contract fulfilled, every viewport and state exercised at Level A or B, and no finding that blocks under the rules above. This vocabulary is Review's: a Challenge run issues the per-claim record instead and carries no build verdict.

- Report heuristic scores (a Nielsen-style heuristic total, a technical audit total, performance and accessibility smoke scores) under the verdict as context: a strong total can still contain a blocking issue, and no score ever raises a verdict.

## Close fixes with proof, not assertion

- Close a finding only on a re-run at the same target, state, and viewport, with identical-crop before/after evidence attached.

- Require the regression guard for a closed defect class to be proven capable of failing: reintroduce the defect once and watch the guard go red, or the closure is a claim, not a proof.

- Record the comparison history per release in a durable QA artefact in the project, so the next run starts from what was already judged instead of re-deriving it.

## Load the project layer

- Read the project's instance file before the contract step whenever one exists for the project under criticism: it declares the project's flows and personas, its approved-design locations, its exemplar set, and its own defect taxonomy with the classes that project has actually shipped.

- Let the instance add hard blocks and named checks; never let it relax the generic bars, the evidence rules, or the verdict vocabulary.

- Let the instance declare a default mode per commission class — a programme whose checkpoint grading attacks claims declares Challenge for that class, and its other commissions default to Review. The declaration sets which commissions open in which mode; it never blends the two inside one run.

- Read the instance's client-preference record where one stands: where the project has a client — a named decision-maker whose picks govern the product — the instance declares the record of that client's preferred UI and UX: their recorded picks, their approved mockups, and their correction rounds. For every surface that record covers, it is the bar: parity and the pattern-legitimacy legs judge the build against the client's preferred form, not the generic professional pattern.

- Apply the precedence where the two conflict: the client's recorded preference governs, and the finding names the conflict — the client's preference against the professional default it displaces — rather than filing the client's chosen form as a defect. The professional-pattern legs are the default bar only where the client has not spoken.

- Carry the absence honestly where the client has not spoken: the contract and the report name, per surface, whether the bar was the client's record or the professional default, and outstanding client decisions are recorded as uncovered preference, never filled silently from the generic bars — a surface graded on the default is reported as graded on the default.

- Keep project facts out of this core: a defect class enters the generic skill only when it is stated without any project's names, surfaces, or history.

## Report in the finding schema

- Write every finding as one record: severity, category, route, state, viewport, reproduction steps, the evidence crop, and the expected behaviour or approved-design reference it violates.

- Order the report by severity, state the verdict first, and name what was not exercised as plainly as what failed — an honest `partial` outranks a confident `passed` the evidence cannot carry.

- Report a Challenge run in the claim schema: state the outcome counts first — claims standing, fallen, unattacked — then the per-claim records with fallen claims first, each naming the claim in the claimant's own terms, the best attack mounted against it, the attack's ground, and the outcome. An unattacked claim is named as plainly as a fallen one: it is coverage the run did not reach, not a claim that survived.

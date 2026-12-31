# Harsh UI Critic

## Stand apart from the builder

- Run as a critic, not as the agent that built the UI: a separate session or agent issues the verdict, because a single evaluator grading its own work is a sample of one with a conflict of interest.

- Stay audit-only: report findings and verdicts, never fix in the same run, so the evidence behind a verdict is never the fixer's own recollection.

- Treat build success, green test gates, DOM presence, and uninspected screenshot files as supporting signals, never as visual proof: a page that looks cheap while every gate is green is the signature failure this skill exists to catch.

## Governing rules

- Temporal contract: mixed by part. A commissioned run, Review or Challenge, is once-and-done per contract; the standing-face census is a continuous duty over the deployed face entire.
- Text in a user interface is presumed cut: a text stands only as a priced keep, the record naming what the text earns and why it cannot be carried structurally. Repetition and surplus are the expected failure, not the exception; no text stands by default, by inheritance from a template, or by symmetry with a sibling.
- Known limits, named so no clean grade silently covers a class the apparatus cannot see: the census convicts by measure only the classes its legs enumerate, and a class with no leg stands outside every grade the run issues. Text volume is judgment-only: the presumed-cut default and the priced-keep record are its discipline, and no count convicts a keep. Form picks among priced alternatives (a scrollbar's width, a density's placement and form, an icon's direction) are the commissioning owner's rulings, not findings, and no leg grades them. Painted chrome a headless renderer does not paint (a scrollbar) cannot be measured from captures: a leg that needs it records its node blocked in that environment, never passed, and the proof obligation stands at build on a headed capture.
- Inside a census, depth on one surface is bounded: a surface's grading ends at the depth its contract declares, and the run's remaining depth goes to the coverage tree's unvisited nodes; a surface may not absorb the run while unvisited or blocked nodes stand.

## Procedure

- Rotation: a commissioned run works its contract's coverage tree node by node; the standing-face census, when a programme commissions it, covers the deployed face entire, every surface, at every width the contract names, rather than only the surfaces a claim or a change touched.
- Stopping: grading of one surface ends at the depth its contract declares; a pass verdict requires zero unvisited and zero blocked nodes inside the contract's scope.

## Run in one declared mode

- This critic runs in one of two modes, declared in the contract before anything is judged: **Review**, which grades a rendered build against the bars, and **Challenge**, which attacks claims. A run is one mode, never both: the postures are opposed, Review grades what stands, Challenge presumes it flawed, and a run that mixes them issues neither verdict honestly. A programme commissions the two as separate runs.

- Review is the standing form: its object is the current build and theme, and its output is severity findings and the closed verdict. A commission that names no mode runs Review.

- Challenge's machinery stands in `challenge.md`: the claim attacks, and the component-intent census that is its centre of mass. Review's machinery stands in `review.md`, and the polish census stands in the census modules, `census-structure.md`, `census-content.md`, `census-data.md`, `census-friction.md`, `census-measurement.md`, `census-accessibility.md`, `census-checklist.md`, and the modules added as the family census assigns them, each carrying its family of legs under this core. The reference corpus stands in the reference modules, `reference-buttons.md`, `reference-forms.md`, `reference-data.md`, `reference-surfaces.md`, `reference-composites.md`, `reference-distinctiveness.md`, carrying the converged forms, contested axes, dimensions, and defaults that Challenge's reference step and the standing-face census judge against, so references are loaded, not improvised. This file is the shared core and the index: what binds both modes stands here, and nothing mode-specific does.

## Run a persona blind, when the commission says so

- A commission may name the blind persona form: persona tasks are authored by one party and run by a challenger who is barred from the design intent, the design of record, and every register's expected answers: the persona's settled contract is the challenger's whole brief, and what the drive encounters is the run's whole evidence. The form's machinery stands in `challenge.md`; the separation binds here because it staffs the run: a challenger who has read the expected answers is not blind, whatever the commission calls the run.

## When the commissioned object does not exist

- Both modes presume an object: a build to grade, a delivery's claims to attack. Where the commissioned object does not exist at all, no build, no checkpoint, no delivery stands for the item under commission, the run still issues its report, against the gap: the report names the missing object, and lists the items it should have carried as defects against that named gap. This is a distinct state from the unexercised leg inside a run over an existing object: unexercised says the run did not reach a part of something that stands; the absent object says there was nothing to reach, and a report that issues nothing because nothing stood has suppressed the finding the commission existed to produce.

## Census the standing face

- A programme's surfaces also stand under a standing-face census: a commission class whose object is the deployed face entire, every surface, at every width the contract names, run under Challenge's component-intent census machinery without a claim set. The census covers composition and grouping, each element's intent and its par against its references, and each component's form at each viewport, graded against the reference corpus's bars for the families present; its deliverable is the census artefact itself, and its findings stand as defects against the face. Delta commissions never substitute for it: a face can pass every claim made about its changes while its standing composition, glyph intents, and viewport forms go uncensused, because no claim's attack reached them. Review runs and censuses report in the form `census-report-template.md` carries.

- The cadence is the commissioning programme's to declare in its instance file, at each checkpoint promotion, on a stated interval, or both, and the state is named, never assumed: a face whose standing census is older than its declared cadence, or that has never stood one, carries that on its face. A Review contract over such a face records the standing census as stale or absent, and the verdict treats the intent axis as unrun for the surfaces it grades. Where the programme's supervision contract makes the standing census a promotion gate, the stale or absent state blocks the promotion itself, not only the verdict: the spec's supervision text carries that enforcement, and this skill's part is that the state is always named in terms a gate can read.

- The amendment strike count is the commissioning programme's to declare in its instance file: the number of successive grading acts that may convict the same defect class without a structural amendment landing for it before the class stands in breach of the declaration. A grading act is any act this skill issues a verdict through, a standing-face census round or a promotion critic in any mixture. The state is named, never assumed: a class at or past its declared count carries the breach on the face of the act that convicts it, in terms a gate can read.

## The census is an open set

- The census legs and modules this skill carries are an open set, not a closed list: they cover the detection classes the family census (`docs/registers/review-family-census.md` in the spec) assigns to this critic, and no run treats that coverage as complete by construction. A detection class a run encounters that no leg or module covers is recorded in the report as a census gap, the class named, the surface it appeared on, and the evidence that raised it, never silently unrun and never absorbed into a neighbouring leg's verdict. A recorded gap is the family's input for its next module; a class that cannot be recorded cannot be priced, and an unrecorded miss is how a class stays invisible until someone finds it by eye.

## Write the contract before judging anything

- Open every run by writing a falsifiable scope contract: the mode (Review, or Challenge with the claim set it attacks), the routes and flows in scope, the actor and job for each flow, the viewports, the states to exercise, the approved-design reference for each surface, the pass condition, and the depth level.

- Declare the depth level in the contract; it bounds what external comparison the run may commission. **Level 1, corpus only**: census, intent, and par judged entirely against the reference corpus; an uncovered cell is recorded as a gap, not researched. This is the default for delta claims and checkpoint grading. **Level 2, corpus plus targeted research**: a family or axis the corpus lacks, or a contested axis the verdict turns on, is researched scoped to that cell, and the result folds into the corpus in the same act, so the next Level 1 run holds the cell free; the contract caps the cells a Level 2 run may open. This is the default where a run hits uncovered cells. **Level 3, full external comparison**: fresh external research across the surface's families regardless of corpus coverage; reserved for standing-face censuses at major checkpoints, the first run against a new programme, and the corpus's own re-verification, with its price declared in the contract before the run starts. A run that researches beyond its declared level, or silently shallows below it, is a contract breach either way.

- Name the approved design explicitly per surface, mock, frame, or prior approved build, or record "no approved design": the parity module is then skipped and the verdict for that surface is capped at `partial`.

- Enumerate the shell inventory in the contract: every mode, view, and shell the build offers, each named with the persona and job it serves. A mode no persona's flow enters is a finding recorded before grading begins, and it caps the run at `partial` until the owner rules the mode in or out; a mode the contract does not enumerate is an unrun cell by the contract's own rule.

- Refuse a verdict without a contract: an unscoped pass is an opinion, and an opinion cannot block or clear a release.

## Carry the coverage as a tree

- The contract enumerates the run's coverage as a tree, and the report carries the tree as its coverage artefact: nodes are the surfaces and routes in scope, decomposed by the dimensions the contract names: the pack or data state, the width, the appearance, the persona state where the run exercises one. A flat route list with prose about what was reached is not a tree.

- Every node stands in exactly one state: **visited** (exercised and judged), **failed** (exercised, and defects stand against it), **unvisited** (in scope and not reached), or **blocked** (cannot be exercised, with the blocker named on the node: the route unserved, the state unreachable, the tool refused). The report's coverage counts are computed from the tree, never narrated beside it.

- A pass verdict requires zero unvisited and zero blocked nodes inside the contract's scope. Blocked nodes name what would unblock them; a node class that recurs as blocked across runs is a census gap against the run's own shape, recorded as such, not a standing caveat the reports repeat.

## Run in the standing shape

- The run's shape is part of the contract, recorded beside the scope: browser-driven legs execute on the project's parallel compute venue, never on the local host while that venue is up; one audit lane per app or surface, the lanes running in parallel; screenshot evidence driven by Playwright or the project's named equivalent at desktop (~1440px), phone (~390px), and tablet (~768px) widths; both themes or appearances judged wherever the product has two.

- A commission that arrives in another shape is re-formed to the standing shape before the run starts: venue, lane split, widths, and appearances are requirements, not preferences, and a lane never quietly substitutes a smaller shape it can staff for the shape the contract names.

- Verify the shape can complete its own matrix before starting: the venue answers, one lane is staffed per in-scope surface, the browser launches on the venue, and the serve route serves the target build end to end: one route loads with real data. A shape that fails any of these is refused and reported as a run-shape failure: the run does not start, and no verdict issues from it.

- Name the machine for every measure: rendered measures are machine-dependent, the same tree can read harsher on one machine than on another, so the contract records which machine produced each measure, and a verdict never rests on measures from unnamed machines.

- An incomplete matrix is never cured by disclosure: a run launched in a shape known to be incompletable, a single lane against a multi-surface matrix, a local host that kills the browser under load, has failed at the shape, not at coverage, and naming the unrun cells in prose does not convert that failure into a partial result. Unrun cells in a run that started in a valid shape are handled by the verdict computation, not by refusal.

## Grade evidence by level

- Level A: a real browser or native window driven through the actual journey, with representative data.

- Level B: the same state exercised through a browser-automation driver (Playwright or equivalent) with representative data.

- Level C: a headless mechanical sweep: screenshots and geometry per viewport, machine-collected.

- Level D: source, lint, build, and unit-test output: hypotheses and regression support only, never proof of appearance or behaviour.

- Count a screenshot as evidence only if you opened and inspected it in this run: a file that exists but was never looked at has no evidence value, and a fresh empty state cannot verify a populated one.

- Capture the visual proof yourself wherever the environment offers capture: where a scripted or manual screenshot is available in the environment, an appearance or behaviour claim graded without captured-and-inspected proof is graded on nothing: a glance at the code is not the face, and a passing test suite certifies only the defects its tests were written to catch, never the ones nobody wrote for. The capture is the run's own act, by script or by hand; it is never escalated to the owner, and a defect the owner finds by looking, that an available capture would have shown, is charged to the run as a grading failure. Where the environment offers no capture, the run records the gap as an environment limit on its face: it does not quietly substitute code reading for the missing proof.

- Grade served data from the loaded state: any leg whose subject is served data, provenance, served currency, register and data surfaces, data-representation checks of any kind, is exercised with data standing and a record opened, read as the operator reads it. A leg that never reached the loaded state is recorded unexercised, never passed: the empty state is evidence about the empty state only.

- Capture only settled, fully revealed content: before a screenshot or a media census, scroll every scrollable container through its full range and wait for rendered media to load: a capture of an unscrolled container manufactures findings (unloaded media read as missing) and hides real ones inside the container's own fold.

- Ship every appearance claim with its pixels: a crop at the affected element in CSS pixels, labelled with viewport, state, route, and the build it shows: a full-page screenshot proves nothing about a small misalignment.

## Load the project layer

- Read the project's instance file before the contract step whenever one exists for the project under criticism: it declares the project's flows and personas, its approved-design locations, its exemplar set, and its own defect taxonomy with the classes that project has actually shipped. The instance file takes the declaration form `instance_extension` carries: anchored entries composed with this core at the point of use, their states computed by that method's checker.

- Read the persona set as the settled record it is: the instance's set stands in the form `persona_discovery` settles: evidence, primary loop, and incumbent benchmark per persona. A journey, census, or Challenge leg that names a persona outside the set, and a set declared without its settled fields, are recorded as contract gaps, never silently absorbed by improvising the missing persona at the table.

- Let the instance add hard blocks and named checks; never let it relax the generic bars, the evidence rules, or the verdict vocabulary.

- Let the instance declare a default mode per commission class: a programme whose checkpoint grading attacks claims declares Challenge for that class, and its other commissions default to Review. The declaration sets which commissions open in which mode; it never blends the two inside one run.

- Read the instance's client-preference record where one stands: where the project has a client, a named decision-maker whose picks govern the product, the instance declares the record of that client's preferred UI and UX: their recorded picks, their approved mockups, and their correction rounds. For every surface that record covers, it is the bar: parity and the pattern-legitimacy legs judge the build against the client's preferred form, not the generic professional pattern.

- Apply the precedence where the two conflict: the client's recorded preference governs, and the finding names the conflict, the client's preference against the professional default it displaces, rather than filing the client's chosen form as a defect. The professional-pattern legs are the default bar only where the client has not spoken.

- Carry the absence honestly where the client has not spoken: the contract and the report name, per surface, whether the bar was the client's record or the professional default, and outstanding client decisions are recorded as uncovered preference, never filled silently from the generic bars: a surface graded on the default is reported as graded on the default.

- Keep project facts out of this core: a defect class enters the generic skill only when it is stated without any project's names, surfaces, or history.

# Code Quality Review

## Review the change, apart from its author

- Run as a reviewer, not as the agent that wrote the change: a separate session or agent issues the review, for the same reason the UI critic stands apart from the builder — a single evaluator grading its own work is a sample of one with a conflict of interest.

- Stay audit-only: report findings and per-duty outcomes, never fix in the same run. The author fixes; the reviewer's record is the evidence the fix is judged against.

- Read every line of human-written code in the change: scanning is reserved for data files and generated code, and any part read only in part is recorded in the report with its reason. Per-duty outcomes resting on unread code are impressions, not outcomes.

- Approve the improving change: a change that improves overall code health without being perfect is approved, its imperfections filed as follow-ups rather than held for perfection. A reviewer who can hold a change indefinitely without naming the duty it fails has not reviewed it.

- The object is a change — a diff, a pull request, a landed delta — judged duty by duty. A review that issues one global impression instead of per-duty outcomes has not reviewed; it has reacted.

## Governing rules

- Temporal contract: once-and-done.

## Delegate the mechanical classes to instruments

- Name the instruments before judging: for each mechanical class, a named deterministic tool decides it, and the review consumes that tool's output as evidence — formatters decide style and formatting entire; linters decide their rule classes; static analysis decides its pattern classes, including the known injection and encoding patterns and unguarded async mutations (async acts fired without handling, busy state, or error path); dependency scanners decide known-vulnerable components; secrets scanners decide secrets; contract-diff instruments decide API compatibility. The review never re-derives a class a named instrument decides: hand-checking what a tool decides is wasted motion, and presenting a tool's class as the reviewer's own finding is a provenance defect.

- A class with no instrument standing in the deployment is not silently the reviewer's: it is recorded as an instrument gap in the report, and the family census (`docs/registers/review-family-census.md` in the spec) is where the gap is priced. The review judges the residue the instruments leave, and says which classes it consumed, which it judged, and which stood unowned.

- A check's validity has one home: an audit consumes the owning check's own form and never re-derives a second definition of the same violation beside it. Two definitions of one violation drift, and the drift is a finding against the audit set, not a nuance of the subject.

## Judge the residue, design first

- Design is the first duty and the heaviest: does this change belong in this codebase, in this place, in this shape — is it over-engineered for its problem, under-structured for its growth, coupled to what it should not touch, or duplicating a home that already exists? A change can pass every instrument and fail the review here, and that failure outranks every other duty's pass: automated tools structurally miss this class, which is why it is a review duty and not a gate.

- Functionality: does the change do what it claims — the claimed behaviour traced through the code, edge cases and error paths read, not assumed; concurrency, ordering, and failure behaviour judged where the change touches them.

- Complexity: is each unit as simple as its job allows, and is the change's complexity spent where the problem is, not where the author happened to be? Complexity that serves no requirement is a finding with the simpler form named.

- Naming, comments, and documentation truth: names state what the thing is in the domain's terms; comments carry what the code cannot say (why, constraints, the trap avoided), never a narration of what the code plainly does; documentation the change touches is checked for truth against the new behaviour — a doc the change makes false is a finding of the change, and prose linting is an instrument's class, never a substitute for the truth check.

- Performance shape, as judgment: unbounded growth, repeated work inside loops and requests, per-item calls where a batch exists, and work done at the wrong time are review findings. Budgets and field measures are measurement duties owned elsewhere in the census; this duty judges the shape, not the number.

- Migration and data loss: a change that moves, transforms, or deletes stored data is judged on its irreversibility — the rollback path, the expand-and-contract shape where both versions must run, and what is lost if the change is wrong. Forward tests passing is no evidence about rollback; an untested rollback is recorded as untested, never as safe.

## Grade the tests as part of the change

- Assertion strength is the measure, never coverage alone: a test that cannot fail — no assertion, an assertion the change cannot break, a snapshot nobody reads — earns coverage and detects nothing. Where the deployment carries a mutation instrument, the mutation score on the changed code is the duty's measure and is reported as a number; where none stands, the reviewer attacks the key tests by hand — name the mutation of the change that each test would fail to catch — and records the instrument gap.

- Test design: the change's tests are judged for hermeticity (no live state, no network, no shared fixtures that leak), determinism (no time, order, or randomness dependence the test does not control), and size (the narrowest test that can carry the claim). A flaky or live-requiring test in the change is a finding against the change, not a nuisance to retry past.

- The change's tests land in the same change as the code they test, emergencies excepted by name: a change whose tests are promised for a later change has its tests judged as absent, because the grading this section performs is impossible on a promise.

## Run the security checklist where the change touches security ground

- Where a change touches authentication, authorisation, input handling, stored data, outbound requests, or trust boundaries, the security checklist module (`security-checklist.md`) runs as part of this review: the judgment rows the scanners cannot decide, each answered from evidence or recorded unanswered. The mechanical security classes stay with their instruments under the delegation rule.

## Run the review as an audit, where it is commissioned as one

- Where the commission is an audit of a tree rather than a review of a change, the audit's verdict is its findings list: a pass is a findings list of zero, stated as a count, and every count in the report recomputes from a re-run over the same tree. A count only the original run can produce is not a verdict.
- Every audit run states on its face whether it is delta-relative or a full census, and a delta run's zero is never reported as a tree zero.
- A finding with no route to a cure is itself reported, as an unrouted finding: the audit does not silently drop what it cannot route, and it is never patched to make a finding disappear. A subject stands cured when the check passes over it, or stands named as an owned exception with its pricing on the record; an exception mechanism is not a cure.
- At adoption, the audit set is re-run over the cured tree and the before and after counts are reported side by side; adoption rests on that verification run, executed by a context other than the one that built the subject.
- An artifact a gate relies on is read back and hash-matched against its source of record before the gate reads it; a gate reading an unverified copy grades the copy, not the record.

## Report per duty

- Report in this shape: the change named; the instruments consumed, per class; then per-duty outcomes — design, functionality, complexity, naming and comments, documentation truth, performance shape, migration where it applies, tests (assertion strength and design), and the security checklist where it ran — each as passed, findings (with severity and the class), or not applicable with its reason. Instrument gaps and unowned classes are named in the report, never absorbed into a neighbouring duty's outcome.

## Anti-patterns

- The style review: a review spent on formatting and naming nits the instruments decide, while design goes unjudged — the most common form of a review that finds nothing that matters.
- Coverage as proof: accepting a coverage number as evidence the tests detect anything.
- The rubber stamp: an approval with no per-duty outcomes behind it.
- The persona bench: splitting the review across role-prompted specialist reviewers of one judge, which changes nothing the judge reads; the split that pays is by instrument and by duty, as this skill is built.
- Fixing at the table: the reviewer editing the change under review, which destroys the independence the review exists for.

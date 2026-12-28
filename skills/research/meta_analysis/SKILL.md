# Meta Analysis

## Purpose and when to use

- Use when the work to be judged is a programme's account of itself: its claims that a line is exhausted, that nothing remains to do, that returns are diminishing, that its quality stands at some level, or that its grading can be trusted. The deliverable is a claim register over those self-claims — each enumerated, tested, and recorded as standing, convicted, or untested, with the owed act named for every convicted claim.
- The scope is any programme shape: an experiment series, a generation loop, a client delivery, a build programme. The claims differ by shape; the tests do not, and the skill's text is written to be carried by any programme as it stands.
- This is a distinct act from a retrospective. A retrospective appraises a finished series' procedure backward from its registers and belongs to `retrospective_analysis`; research that generates hypotheses forward belongs to `deep_research` and its kin. A question about what a programme now claims about its own state — and whether that claim survives — belongs here.
- The procedure family is the audit: independence standards from assurance practice, saturation and stopping-rule practice from systematic search, meta-evaluation — the evaluation of evaluations — and the measurement discipline of performance and test-effectiveness work. No established field accepts a programme's self-declaration of exhaustion, unbiasedness, or quality; this skill applies that consensus.
- This file is the core and the index. The test batteries stand in modules: `exhaustion.md` carries the exhaustion, nothing-to-do, and diminishing-returns batteries; `grading-integrity.md` carries the grading census and the auditors' leg. What binds every claim class — the governing rules, the classification, the procedure, the verdict form — stands here.

## Governing rules

- Temporal contract: once-and-done.
- A self-claim is a claim. Enumerate the programme's standing self-claims from its own record, in its own terms — its registers, verdicts, status faces, and closing accounts — before testing any of them. A claim the programme acts on but never stated is enumerated from the act.
- The enumeration is an open set, not a closed list. Claims also live outside the programme's documents — in its served faces and their labels, in statements made to the owner and other audiences, in summaries written for outsiders — and the enumeration names every surface it searched. A claim class a searched surface cannot expose, or a surface the pass could not reach, is recorded on the register's face as an enumeration gap — the class, the surface, and what would reach it — never silently absent: a register that reads complete over an unsearched surface has manufactured its own coverage.
- Independence is the precondition, not a virtue. Grading performed by the side that built the work is a declared impairment: assurance practice presumes objectivity impaired when an auditor assures their own recent work, and open verification by an interested party is not independent verification. A self-graded result is recorded as self-graded wherever it is used, and it is inadmissible as the sole evidence for a passing claim about that work.
- Every number is re-derived from the artifact, never restated from the programme's own audits, dashboards, or summaries. Where the programme's account and the artifact disagree, the disagreement is the finding and the artifact settles it.
- A threshold is a convention, stated as one. Saturation and stopping thresholds are chosen stopping rules, not guarantees about what remains; a claim that rests on one names the rule, when it was set, and what it was set against. A threshold adopted after the results it judges is no rule at all.
- Register, not narrative. Every tested claim lands as standing with its evidence, convicted with its specimen, or untested with the reason it could not be tested. Any standing claim this pass changes is named as superseded in the same record.
- The corpus stands pinned before any claim is tested. The pass records a pin block for the corpus it read: the corpus's identity, its commit, its tree hash, a per-file manifest, and its enumeration count. Material outside the enumeration is not evidence for any claim in the pass. Surfaces with no file form (served faces, labels, statements to audiences) enter the pin as dated captures, or the register names the surface classes standing outside the pin and every claim resting on them is weakened accordingly on its face. The pin is recomputed against the corpus actually read before the verdict issues; a corpus that drifted after its pin was recorded makes the affected claims untested, not standing. A claim tested against an unpinned corpus stands untested with that reason.

## Standing quality claims

- Classify every standing quality claim before testing it: mechanical, measurement, or judgment. A claim discharged by the wrong class of evidence is a finding in itself — a judgment claim closed by a scanner, a measurement claim closed by assertion, a mechanical claim closed by sampling.
- Mechanical claims are scanner-owned, and consumed as scanner output within its declared scope: the literal and pattern classes the project's scanners carry, clone detection at the syntactic types, declared-versus-live configuration drift over managed resources, document references to code that no longer exists. A scanner's clean is ruleset-bounded and is reported as bounded — the classes it cannot see are named beside the clean, never covered by it. Where no scanner owns a class the programme claims clean, the claim is untested, not passed.
- Measurement claims carry measurement discipline: test-effectiveness claims rest on mutation or fault-detection evidence, never on coverage, which is not a quality target and is reported as a count, not a grade; performance, memory, and time improvement claims rest on a stated baseline, repeated runs, a distribution rather than a point, and a controlled setup — environment and ordering effects flip naive comparisons, so a claim without them is unevidenced, whatever the headline number.
- Judgment claims are graded by named review and recorded as judgment: semantic duplication beyond the syntactic types, architecture intent and its erosion, whether documentation is true rather than merely present, whether a test's assertions mean anything, whether the organisation of the work matches its own stated form. A score does not discharge a judgment claim.

## Procedure

- Open by stating the intake back: the programme, the period, its standing self-claims as enumerated, its grading map — every grading path that produced the grades the claims rest on — and the registers that carry its open work.
- Set the stop condition before reading: every enumerated claim tested or recorded untested with its reason, the grading census complete, the auditors' leg run. The deliverable carries the intake scope and the stop condition word for word.
- Test each claim on its own battery: exhaustion, nothing-to-do, and diminishing-returns claims under the exhaustion module (`exhaustion.md`); quality claims under their class's evidence; any claim resting on grades, against the grading census first — a claim whose grades fail the census is convicted at the root, not re-litigated at the leaf.
- When a standing self-claim asserts completeness, structural readiness, or absence of missing components, invoke `component_gap_detection` as a read-only detection pass over its four tests (conservation/lifespan/boundary-extreme stress, closed-loop and failure-recovery integrity, causal reachability and counterfactual branching, and external-rubric collision). Record any `OPEN` or `UNVERIFIED` Gap Ledger row as evidence against the completeness claim, and confirm that every external catch observed since the prior cycle has been converted into a permanent generic detector row in the requirements matrix template.
- Run the grading census and the auditors' leg under the grading-integrity module (`grading-integrity.md`), over the same period.
- Re-verify this pass's own instruments in the pass, and record this pass's own grading position — who ran it, on which side, in what context — on the register's face. A meta analysis that exempts itself from its own census fails its own criterion.
- Deliver the claim register: the claims with their outcomes and evidence, the grading census, the auditors' findings, the supersession record, and for every convicted claim the owed act it names — the priced work the claim was hiding, the independent re-grade owed, the re-measurement owed. Commissioning those acts is the commissioning coordinator's work, not this skill's.

## Verification of the pass

- A completeness claim that passes item-level review without a current `component_gap_detection` Gap Ledger and updated miss-to-rule rows fails coverage verification.
- Derivation follows the governing rule above: a number carried from the programme's own account, unre-derived in this pass, fails it.
- Coverage is judged on the stop condition's terms: each enumerated claim appears as standing, convicted, or untested with its reason, each grading path in the census is named, and each enumeration gap the governing rule requires stands recorded — a pass whose register shows no gap over surfaces it did not search fails here.
- The pass convicts itself when its conclusions run as narrative instead of register entries, when an exhaustion claim stands without a priced remainder, or when its own grading position goes unrecorded.

## Anti-patterns

- Accepting a programme's own audit as the evidence for its self-claim.
- Reading a flattening curve as exhaustion without running the discriminators.
- Pricing the remainder by listing untried items and calling the list the space.
- Reporting coverage as a test-quality grade.
- Treating a scanner's clean as covering classes the scanner cannot see.
- Grading the work and never the graders — or grading the graders and exempting this pass.
- Recording a convicted claim without the owed act, so the claim's correction becomes a sentiment.
- Treating a clean item-level audit or passing test suite as proof that no whole component, recovery path, or counterfactual branch is missing.

# Component Gap Detection

## Purpose and when to use

- Use this skill to find **missing whole components** and structural omissions in a system, product, hardware, software, or simulation specification, closing the blind spot between checking whether existing items are internally valid and checking whether required components exist at all.
- Apply it during design reviews, pre-release readiness audits, regression retrospectives, or periodic structural checks when the artifact already passes local linting or item-level review.
- Do not use this skill to edit, fix, or redesign the artifact during the audit pass; remediation belongs to the implementation or authoring workflow after the gap ledger is accepted.
- Do not use this skill to verify whether a programme's own claims of exhaustion, quality, or grading independence survive scrutiny; that claim-audit work belongs to `meta_analysis`.
- Do not use this skill for syntax linting, formatting checks, or single-line bug fixes inside an existing component; those belong to standard quality-review or static-analysis checks.

## Governing rules

- Temporal contract: once-and-done.
- **Detection only, zero in-place patching.** This pass inspects artifacts and produces a structured Gap Ledger; it never edits the audited system in place, because combining authoring with auditing causes self-grading bias and masks newly introduced drift.
- **No silent assumptions of completeness.** Every required component class must be evaluated against an explicit external baseline or conservation model before it can be marked present; an item that is absent from the artifact will never flag itself during an item-by-item review.
- **Re-derive every quantity from source definitions.** Derived summaries, tables, and prose statements are checked against primary definitions, formulas, and state graphs, never trusted as self-consistent on their own.
- **Convert every external catch into a durable rule.** When a human reviewer, downstream consumer, or independent verifier finds a missing component that this pass missed, the finding becomes a permanent checklist row in the requirements baseline rather than a one-time fix.
- **Explicit evidence pointers or unverified status.** Every ledger entry and matrix grade cites the exact artifact section, identifier, or path inspected; anything that cannot be grounded directly is graded `UNVERIFIED`, never assumed met.
- **Separate structural defects from stylistic preferences.** Report omissions that break conservation, recovery, reachability, or baseline coverage; do not pad the ledger with cosmetic phrasing or optional enhancements.
- **The audit position stands on the ledger's face.** Record who ran the pass, whether the runner authored the audited artifact, and what context was loaded. A pass whose runner authored the artifact is marked `SELF_CHECK`; it cannot satisfy an independent readiness gate on its own.

## Procedure

Run the four tests in order. Each step names its input, its act, and the output that proves it happened.

### Step 1: Establish Scope and External Baseline
- **Input:** The artifact set under audit (specifications, schemas, state definitions, budgets, or prose summaries), the declared boundary of the system, and external domain standards, operational constraints, or prior postmortems.
- **Act:** Populate a working copy of `references/requirements-matrix-template.md`. Enumerate the component classes expected for a system of this type from external references before reading the artifact's own table of contents, so the baseline is not anchored to what the artifact already contains. Record any surface that cannot be accessed as an enumeration gap.
- Where the system admits components from contributors, the baseline also carries the admission classes, the mirror image of the missing-component classes: evidence of use by more than one consumer before admission; proven-usable before a stable status (tested with representative users including disabled users, and carrying an explicit experimental label until then); uniqueness against what the system already holds, unless evidence shows the candidate is better than what it replaces; and versatility evidence across named contexts (services, browsers, assistive technologies, devices). A component standing in the system with no admission evidence stands in the matrix as an ungraded row, not as a settled presence.
- **Output:** A pre-populated requirements baseline with expected component classes, sources of expectation, and explicit audit boundaries (including unreachable surfaces).

### Step 2 (Test 1): Conservation, Lifespan & Boundary-Extreme Stress
- **Input:** The artifact's stock/flow definitions, resource or reliability budgets, aging/wear-out curves, formulas, and derived prose summaries.
- **Act:**
  1. Inventory every conserved quantity (mass, energy, time, capacity, inventory, budget, or trust/credit) and verify that every inflow, transform, loss, and outflow balances.
  2. Check lifespan, degradation, wear-out, fatigue, replenishment, and replacement curves for every physical or stateful component; flag components modeled as infinitely durable or instantaneously repaired without justification.
  3. Cross-check derived prose, summary tables, and headline counts against primary source formulas and raw registries to expose silent drift.
  4. Run a boundary-extreme sweep (zero, minimum, maximum, saturation, long-horizon, cold-start, and degraded-input extremes) to locate undefined behavior, unmodeled failure modes, or unallocated reserves.
- **Output:** Balance notes, lifespan omissions, derived-drift mismatches, and extreme-state findings logged as candidate `MISSING_COMPONENT` or `DERIVED_DRIFT` entries.

### Step 3 (Test 2): Closed-Loop & Failure-Recovery Integrity
- **Input:** Dependency graphs, input/output contracts, operational workflows, error paths, and maintenance or recovery rules.
- **Act:**
  1. Trace each critical path end to end as `source -> transform -> sink -> bottleneck -> recovery`.
  2. Flag dead-end inputs (produced but never consumed), ungrounded sources (consumed with no origin), and orphan sinks (terminated with no disposal, recycle, or archival path).
  3. Identify hard-cliff non-substitutable dependencies where loss of one unbacked component immediately collapses the whole system with no fallback, buffer, rationing, or graceful degradation mode.
  4. Check for attrition death spirals (where declining capacity reduces the ability to restore capacity faster than demand shrinks) and verify whether pre-failure signifiers, warnings, or telemetry thresholds exist before the cliff is reached.
- **Output:** Traced loop status and candidate `OPEN_LOOP`, `HARD_CLIFF`, or `MISSING_COMPONENT` entries naming the broken edge and missing recovery or warning mechanism.

### Step 4 (Test 3): Causal Reachability & Counterfactual Branching
- **Input:** State machines, flags, preconditions, trigger rules, decision trees, and downstream artifact mappings.
- **Act:**
  1. Audit every state variable, flag, and precondition: verify that every written state is read downstream, every read state has at least one reachable writer, and every premise or claim is backed by an observable proof path.
  2. Check for unreachable states, dead branches, and circular preconditions with no bootstrap entry.
  3. Run explicit counterfactual flips: vary the origin, acting agent, execution order, failure mode, or input regime one factor at a time and trace whether downstream artifacts, outputs, or decisions actually diverge. Flag nominal choices or branches that reconverge identically with no causal effect.
- **Output:** Reachability anomalies and counterfactual trace results logged as candidate `UNBRANCHED_COUNTERFACTUAL`, `OPEN_LOOP`, or `MISSING_COMPONENT` entries.

### Step 5 (Test 4): External-Rubric Collision & Retrospective Miss-to-Rule Conversion
- **Input:** The populated requirements matrix from Step 1, findings from Steps 2 to 4, and any external review catches, incident records, or verifier findings from prior cycles.
- **Act:**
  1. Collide the artifact directly against every row in the requirements matrix. Grade each row strictly as `MET`, `PARTIAL`, `MISSING`, `CONFLICTING`, or `UNVERIFIED` with exact evidence pointers.
  2. For every external catch or postmortem miss not previously detected by this skill, formulate a concise, generic detector rule (condition + test question + expected evidence) and append it as a new reusable row in the requirements matrix template for future cycles.
- **Output:** Completed requirements matrix and any newly codified detector rules ready for downstream adoption.

### Step 6: Compile the Gap Ledger and Hand Off
- **Input:** All candidate findings from Steps 2 to 5.
- **Act:** Deduplicate overlapping findings into the Gap Ledger schema below. Assign a single defect class and severity grade to each row. Do not propose or apply edits inside the audited artifact. Close by recording the stop condition status and handing the ledger to the owner or remediation workflow.
- **Output:** The final Gap Ledger, completed requirements matrix, and optional new-rule additions.

### Output format: Gap Ledger

Record every finding as one structured row (table or structured list) using these fields:

| Field | Allowed values / content |
| --- | --- |
| `id` | Stable sequential identifier within the audit ledger (e.g., `GAP-001`) |
| `class` | `MISSING_COMPONENT`, `HARD_CLIFF`, `OPEN_LOOP`, `UNBRANCHED_COUNTERFACTUAL`, `DERIVED_DRIFT`, `UNCOVERED_REQUIREMENT` |
| `severity` | `CRITICAL` (blocks viability/safety/correctness; unbacked cliff or death spiral), `HIGH` (breaks closed loop, causal branching, or core requirement), `MEDIUM` (partial coverage, missing pre-failure signifier, or derived drift), `LOW` (minor boundary gap or unverified low-impact edge) |
| `test_origin` | `Test 1` (Conservation/Lifespan/Extreme), `Test 2` (Loop/Recovery), `Test 3` (Reachability/Counterfactual), `Test 4` (Rubric/Miss-to-Rule) |
| `location_or_absent_surface` | Exact section/ID where the defect appears, or the expected location where the missing component should attach |
| `finding` | Concise factual description of the omission, break, drift, or unbranched counterfactual |
| `evidence_pointer` | Exact path, section, formula, state key, or matrix row inspected |
| `required_artifact_or_proof` | What observable artifact, mechanism, or test proof would close this gap (without prescribing an unapproved patch) |
| `status` | `OPEN`, `UNVERIFIED`, or `ESCALATED` (never `FIXED` during a detection-only pass) |

### Stop conditions

End the audit pass only when all of the following hold:
1. Every expected component class in the external baseline has an explicit matrix grade (`MET`, `PARTIAL`, `MISSING`, `CONFLICTING`, or `UNVERIFIED`) with an evidence pointer.
2. Tests 1 through 4 have each produced either grounded findings or an explicit checked-empty record naming the exact surfaces swept.
3. Unreachable surfaces and missing evidence sources are listed explicitly as audit limitations rather than omitted.
4. Every newly observed external miss supplied with the intake has a corresponding generic detector rule drafted.

## Verification

- **Mechanical checks:** Every ledger row has all required schema fields, a valid `class`, a valid `severity`, a non-empty `evidence_pointer`, and a status of `OPEN`, `UNVERIFIED`, or `ESCALATED`. Every matrix row has one of the five allowed grades. No audited source files were modified by the pass. The ledger's face carries the audit position (`INDEPENDENT` or `SELF_CHECK`), and closure re-verification belongs to a subsequent pass after changes land, never to the detection pass itself.
- **Judgment checks:** A fresh reviewer confirms that the external baseline was constructed independently of the artifact's table of contents, that counterfactual flips test genuinely distinct causal paths, and that newly proposed detector rules are domain-agnostic and reusable.
- **Failure condition:** The audit fails if it returns narrative prose instead of a structured Gap Ledger, omits the external baseline, marks an uninspected surface as `MET`, patches the artifact in place, or leaves an external catch unrecorded as a reusable rule.

## Anti-patterns

- Auditing only the components already listed in the artifact's index, which guarantees zero missing-component findings.
- Assuming a component is durable, infinite, or self-healing because no wear-out or recovery equation is written.
- Accepting a summary paragraph or headline metric as true without re-deriving it from primary definitions.
- Treating a hard-cliff single point of failure as acceptable because nominal steady-state flow balances.
- Naming alternate choices or branches that converge to identical downstream outputs without changing any state or constraint.
- Leaving a human or external verifier catch as a one-off ticket without converting it into a permanent detector rule.
- Patching defects inline while auditing, blurring the boundary between detection and remediation and hiding regression risk.
- Declaring an unsearched or inaccessible surface clean instead of marking it `UNVERIFIED` or an enumeration gap.

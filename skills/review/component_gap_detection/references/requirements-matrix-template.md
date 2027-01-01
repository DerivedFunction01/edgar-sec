# Requirements Matrix Template

Reusable, domain-agnostic template for defining an external per-component requirements baseline before auditing an artifact with `component_gap_detection`.

Populate the expected rows from domain standards, operational constraints, safety baselines, or prior postmortems **before** consulting the audited artifact's own table of contents.

## Allowed Grades

- `MET`: Required mechanism, invariant, or boundary is explicitly present, reachable, and consistent across primary definitions and derived prose.
- `PARTIAL`: Mechanism exists for nominal operation, but lacks secondary elements (e.g., wear-out curve, pre-failure signifier, fallback mode, or boundary handling).
- `MISSING`: Expected component or mechanism is absent from the audited artifact.
- `CONFLICTING`: Two or more sections, formulas, states, or derived summaries disagree on the component's definition, limit, or behavior.
- `UNVERIFIED`: Required surface is inaccessible, outside the current bundle, or lacks sufficient evidence to grade.

## Matrix Schema

| Req ID | Component Class | Requirement / Detector Question | Test Link | External Basis Type | Grade | Gap ID | Evidence Pointer | Notes / Missing Proof |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-001 | Conservation & Budget | Are all conserved quantities (mass, energy, capacity, time, cost, credit) accounted for from origin to sink with explicit losses? | Test 1 | Domain standard / physics | UNVERIFIED | none | `<section/path>` | |
| REQ-002 | Lifespan & Wear-Out | Does every stateful or physical asset define aging, degradation, service life, maintenance, and replacement behavior? | Test 1 | Reliability engineering | UNVERIFIED | none | `<section/path>` | |
| REQ-003 | Derived Consistency | Do all summary tables, prose totals, and headline counts re-derive cleanly from primary definitions? | Test 1 | Internal invariant | UNVERIFIED | none | `<section/path>` | |
| REQ-004 | Boundary Extremes | Is behavior defined at zero, minimum, maximum, saturation, cold-start, and degraded-input extremes? | Test 1 | Stress-test baseline | UNVERIFIED | none | `<section/path>` | |
| REQ-005 | Closed-Loop Flow | Does every critical resource or signal trace cleanly through `source -> transform -> sink -> bottleneck -> recovery` with no dead ends? | Test 2 | Systems modeling | UNVERIFIED | none | `<section/path>` | |
| REQ-006 | Non-Substitutable Cliffs | Are single-point, non-substitutable dependencies either eliminated, buffered, or backed by explicit degradation/rationing modes? | Test 2 | Fault-tolerance standard | UNVERIFIED | none | `<section/path>` | |
| REQ-007 | Death-Spiral Prevention | Are coupled attrition/recovery loops bounded so falling capacity does not permanently outpace recovery without warning or intervention? | Test 2 | Control / feedback stability | UNVERIFIED | none | `<section/path>` | |
| REQ-008 | Pre-Failure Signifiers | Does every cliff or irreversible threshold emit an observable warning or indicator before crossing? | Test 2 | Operability / observability | UNVERIFIED | none | `<section/path>` | |
| REQ-009 | State Read/Write Hygiene | Is every written state variable/flag read downstream, and does every read state have a reachable writer and bootstrap entry? | Test 3 | Formal state-machine check | UNVERIFIED | none | `<section/path>` | |
| REQ-010 | Observable Proof Paths | Is every premise, claim, or decision precondition backed by an observable verification path? | Test 3 | Assurance / verification | UNVERIFIED | none | `<section/path>` | |
| REQ-011 | Counterfactual Divergence | When origin, agent, order, mode, or input regime flips, do downstream artifacts visibly branch rather than reconverging identically? | Test 3 | Counterfactual testing | UNVERIFIED | none | `<section/path>` | |
| REQ-012 | External-Catch Coverage | Have all prior external review catches and postmortem misses been converted into explicit rows below? | Test 4 | Postmortem feedback loop | UNVERIFIED | none | `<section/path>` | |
| REQ-013 | Entity-to-Consumer Wiring | Does every produced entity, output, or state have a named downstream consumer that reads or acts on it, and does every consumer trace back to a reachable producer, with no orphan productions and no phantom inputs? | Test 3 | Interface completeness | UNVERIFIED | none | `<section/path>` | |
| REQ-014 | Cross-Axis Interaction Coverage | Where two or more axes combine (capability by tier, actor by state, mode by input regime), is the combined cell space enumerated and graded, not only each axis marginally, with multiplicative effects inside combined cells explicitly priced? | Test 2 | Combinatorial interaction testing | UNVERIFIED | none | `<section/path>` | |
| REQ-015 | Active/Inert Surface Parity | Is every surface declared inert, passive, or decorative proven inert (carries no state, cost, coupling, or failure mode), and does every surface not so proven receive the same definitional treatment as an active surface? | Test 1 | Internal invariant | UNVERIFIED | none | `<section/path>` | |
| REQ-016 | Process-Stage Completeness | Does every process or workflow the artifact specifies carry the stages its own rules presuppose (verification, challenge, closure, escalation), each stage named with its trigger, its owner, and its artifact, so a stage that exists only in a neighbouring rule's text is graded missing here? | Test 2 | Process completeness | UNVERIFIED | none | `<section/path>` | |

## Miss-to-Rule Conversion Log

Append one generic, reusable row whenever an external reviewer, consumer, or verifier identifies a missing component class that existing rows failed to catch. Keep wording domain-agnostic so the rule applies to future systems.

| Rule ID | Trigger Condition | Detector Question | Expected Observable Proof | Target Test |
| --- | --- | --- | --- | --- |
| `<RULE-NNN>` | `<Generic condition that makes this component necessary>` | `<Yes/no or measurable question to ask during audit>` | `<Artifact, equation, state, or transition proving coverage>` | `<Test 1-4>` |

## Audit Metadata Block

- **Artifact Set Audited:** `<name / boundary>`
- **Audit Mode:** `INDEPENDENT` | `SELF_CHECK`
- **Unreachable Surfaces (Enumeration Gaps):** `<list or None>`
- **Stop Condition Met:** `YES` | `NO` (if `NO`, name open items)

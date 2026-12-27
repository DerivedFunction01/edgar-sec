# Source Verification

## Purpose and when to use

- Use when material already exists — a claim set, a draft, a research register, a source list — and the question is whether its claims hold against the sources they rest on, and at what weight each source stands. This skill verifies; it originates nothing.
- Use it also to rank submitted material: documents, images, screenshots, and second-hand copies a caller supplies, whose evidentiary weight the work must set before relying on them.
- Route neighbouring work elsewhere: originating research over an open field or corpus is `deep_research`; grading the load-bearing defaults of a settled package against precedent is `research_basis_before_landing`; hypotheses derived from and priced against a corpus alone are `scoped_open_research`. A claim that fails verification and needs re-research leaves as a named item for one of those, never as a repair made inside this pass.

## Governing rules

- Temporal contract: once-and-done.
- Rank every source by provenance, on the tier ladder in descending weight: primary (official documents, filings, the served product itself, source data), reference implementations (widely used products in the same class), peer-reviewed or standards material, expert commentary, aggregators and search snippets (leads only, never cited as support).
- Set a source's tier by lateral reading, never by its own self-description: stop before relying on it, investigate the source from independent sources, find better coverage of the same claim where one exists, and trace the claim to its original context.
- Submission confers no tier. Material a caller submits ranks by what it is, not by who submitted it; the submission itself is a lead. A submitted source of record — the governing document itself, the original data — is primary as source data. An image, screenshot, or copy of a document is a lead to that document: verify against the document itself wherever it can be reached, and record the copy as the route, not the source.
- Split every item the same way: what it observably shows is evidence at its tier; what it says about itself — its authority, its outcomes, its coverage — is expert commentary at best and never enters as support.
- A citation is four separate checks, and each is reported separately: the source exists, its bibliographic details are accurate, the source actually supports the claim attached to it, and the source is relevant to that claim. A resolving link proves existence only; a real source that does not say what the claim says fails on support, which is the failure that matters most.
- Verify in a clean context: the verifying agent holds none of the producing conversation's context, memory, files, or accounts, and receives a self-contained mission — the claims, their cited sources as given, and nothing of the reasoning that produced them. The producer's framing is the first thing a verification pass must not inherit. The pass's header records the producer's and the verifier's identities in the form the programme's records carry them; a pass whose record cannot show the separation fails entire, and no claim in it is marked supported.
- Give every load-bearing claim a counter-reading: an independent attempt to find the claim contradicted, superseded, or better covered, run before the claim is reported as supported.
- Use exactly four verdicts: supported, unsupported (the source exists but does not carry the claim), contradicted (a source of equal or higher tier carries the opposite), untraceable (no source carrying the claim could be reached). State the highest tier actually reached beside each verdict; a claim verified only against secondary coverage is reported as such, never upgraded.
- Failed claims leave as defect rows, not notes. Every unsupported, contradicted, or untraceable verdict, and every load-bearing claim found carrying no citation, is emitted as a structured defect row fit for `correction_loop` intake (a stable ID, the locator, the claim, the verdict, a severity, the required action). A failed citation carried only in prose, a footnote, or a caveat is a defect of the pass.

## Procedure

- Take the intake and state it back: enumerate the claims atomically, each with the source cited for it as given, and mark which claims are load-bearing for the caller's decision.
- Tier the cited sources by lateral reading and record each one's provenance: the source, its locator, the date retrieved, its tier.
- Trace each claim to the primary source behind the cited one. Where a better source covers the same claim, verify against the better source and record the substitution; the register shows both the source as given and the source verified against.
- Run the four checks per claim against the traced source's actual text, and the counter-reading per load-bearing claim.
- Deliver the verdict register: one row per claim holding the claim, its cited source as given, the traced source and its tier, the four check results, the counter-reading result where one ran, the verdict, and — wherever the verdict is not supported — what the source actually says, stated as the correction. Every non-supported verdict also leaves as the defect row the governing rule names.
- Close the register with the residual: the claims that could not be traced or checked, why, and what reaching them would take. Build nothing, land nothing, and correct nothing in the verified material itself; corrections are the caller's separate work, taken from the register.

## Verification of the pass

- Every verdict rests on the traced source's text, quoted or cited to the passage, or on a named failure to reach any carrying source. A verdict resting on plausibility is not a verdict; the claim is untraceable until a source is read.
- Coverage is stated as claims checked over claims in the intake, with every unchecked claim named in the residual; a register that silently covers part of its intake fails.
- The pass fails its own criterion when any supported verdict rests on a source the pass did not open, on a tier the pass set from the source's self-description, or on context inherited from the producing conversation.

## Anti-patterns

- Treating a resolving link as verification.
- Ranking a source by its own about page, masthead, or stated authority.
- Crediting submitted material with the submitter's authority, or a copy with the original's tier.
- Verifying inside the producing conversation, where the producer's framing rides along.
- Reporting one aggregate confidence for a claim set instead of a verdict per claim.
- Substituting a better source silently, so the register hides that the cited source failed.
- Repairing the material mid-pass, so the register no longer describes what was submitted.

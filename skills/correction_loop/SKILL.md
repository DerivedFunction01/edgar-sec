# Correction Loop

## When to use this skill

- Use when a programme holds a register of graded findings — from a critic run, an audit, a review family pass, or a defect report — and the work is to correct them: this skill is the flow from finding to closed-verified correction. The review skills find and grade; this skill corrects and closes. Code review findings, accessibility findings, and defect reports all enter the same loop.
- Do not use for the grading itself (the review family's skills carry it), for greenfield implementation with no register behind it (the coding skills carry that), or for a single trivial fix with no register — the loop's weight is priced for registers, not one-offs.
- The loop's two working checklists stand in `checklists.md`: the closure checklist runs per row at verification, and the round-close checklist runs before any round closes or a promotion reads the register. The governing rules below state the law; the checklists are what the fixer, the verifier, and the chair answer on the record.
- For recurring multi-round autonomous scheduling, coverage rotation, anti-no-op proof-of-work ledgers, active-dispatch anti-pause rules, closed-loop rule and checklist amendments, periodic forced-gate consolidation, and immutable wave promotion, compose this skill with `autonomous_improvement_loop`. This skill continues to own row-level register accounting and single-row closure mechanics.

## Governing rules

- Temporal contract: continuous.
- One register, stable IDs, and the closure carried on the row: every finding lives as a row with its state, and the register is the loop's only face. A finding carried in prose, chat, or a report's narrative is not in the loop.
- A finding is recordable only with three things: the evidence that convicted it, the expected result, and the reference it is judged against — a corpus entry, a criterion, a documented pattern, an approved design. A finding without a named reference is an opinion; it returns to its author for the reference before it takes a row.
- Severity is not priority. Triage rates both separately, names an owner per row, and assigns the round the row is worked in; an unowned row is unworked by definition.
- Fix at the highest shared level that owns the cause — the component, the token, the template, the shared helper — so the correction lands once and every surface carrying the cause inherits it. A surface-level patch over a shared cause is a defect of the fix, however green the surface then grades.
- Implemented is a claim, never a closure. The fixer moves a row to implemented and cites the landing; closure belongs to the verifier alone.
- The verifier is never the fixer. Closure is granted by the one who opened the finding or by a fresh independent verifier, re-checking in the same state, conditions, and viewport that convicted it, against the original finding and its reference — never against the fixer's account of the fix. A closure without a named verifier and an evidence pointer is void. The closure entry records the fixer's and the verifier's identities in the form the programme's records carry them; a verification whose independence the record cannot show is void on the same ground.
- Closures on executable classes carry executed evidence. A row whose claim is a computation, an invariant, a state machine, a schema, or a walkthrough closes only on reproducible executed output attached to the row (the invocation, its exit status, its assertion counts); a check that could not be run leaves the row open in a named blocked-unverified state, never closed on prose assurance.
- A failed verification reopens the same row, preserving its history; the reopening carries the specific gap the verification found.
- Recurrence converts the cure. When a class of finding recurs — the programme's instance declares the count, and the second recurrence is the default — instance fixing stops for that class and the cure becomes a class census with a root cause, ending in a preventive action with its own owner: a component change, a test, a guidance rule. A class cured instance by instance past its trigger is the loop failing in its known form.
- Exceptions are priced, never silent. A row deferred or ruled won't-fix carries a named approver who is not the fixer, the reason, the risk the programme accepts, and a revisit date; an exception without all four is an open row wearing a costume. A placeholder or open-ended deferral is not an exception and takes no shelter from this rule.
- The register's accounting is computed from its rows, never narrated: open, implemented-unverified, closed-verified, and reopened counts, the age of the oldest open row per severity, a severity-weighted burn-down under weights the programme declares, unmerged-landing debt (claimed landings not yet merged into the baseline the register judges against, counted with its oldest age), and per-round arrival against closure. A count quoted from prose about the register is not the register's state. The counts must satisfy the register's own arithmetic: open, implemented-unverified, closed-verified, reopened, and priced-exception rows sum to the register's total; a face whose counts do not sum is not the register's state, whatever its rows say. The programme's declarations under this skill (severity weights, the blocker age bound, the recurrence count) take the declaration form `instance_extension` carries, at the programme's instance root.
- Closures stand against contradiction, swept before they settle. Before a round closes or a promotion reads the register, cross-reference the rows closed this round and the rows proposed for closure against the open contradiction signals: citation rows graded contradicted, unsupported, or untraceable; constant-parity mismatches; seam defects; and closures standing on blocked or non-independent evidence. A closed row sharing a module, a constant, or a subject with an active signal reopens, its history preserved, and the reopening is recorded before the round's accounting is read. A round that closes over an unswept register has not closed.
- Blockers gate the round. While any blocker-severity row stands open, hygiene, wording, and formatting rows are not worked. A blocker row untouched past the programme's declared age bound, or executable-defect counts growing round over round, marks the round diverging: promotion and new intake halt until the blockers move, and the register's face says so.
- A designed loop that is not running is not a loop. A correction plan, however complete, that stands unexecuted is recorded on the register's face as exactly that, and the register's rows continue to age against it.

## Procedure

- Rotation: triage assigns every register row a round and an owner, grouped by the shared level that owns its cause; blocker rows gate all other work while they stand open, and each round's learning step reads the oldest open rows before new intake is taken.
- Stopping: a row closes only on independent verification against its original finding and reference; a class at its recurrence trigger stops instance fixing and leaves as a class census; a round closes only when no blocker or critical row stands open and the remainder is triaged into later rounds or priced as exceptions.

1. **Intake.** Each graded finding enters the register as a row: ID, the convicted surface and state, the evidence, the expected result, the named reference, the severity. Rows missing the reference return to their author at this step, not later.
2. **Triage.** Rate priority apart from severity (severity × reach × cost × blast radius), name the owner, assign the round, and group rows by the shared level that owns their cause — the grouping decides the lanes.
3. **Lane formation.** Form parallel lanes over the grouped rows, one lane per owning level or surface family, with a serial spine only where shared files or a shared component force it; a chair sequences colliding lanes and composes their landings, and colliding landings gate once as a union.
4. **Fix.** Each lane corrects at its owning level against the row's named reference — the reference is the target, the finding's prose is the symptom. The fix lands with its evidence (the landing reference, the gate or check that ran).
5. **Claim.** The fixer moves the row to implemented-unverified, citing the landing. Nothing closes at this step, whatever the fix's own checks say.
6. **Verification.** An independent verifier re-checks each implemented row in its convicted state and conditions, against the original finding and reference, on rendered or executed evidence where the finding's kind allows it. Pass: the verifier closes the row, named, with the evidence pointer on the row. Fail: the row reopens with the specific gap. A row whose deciding check cannot be executed at all stands blocked-unverified until it can; it does not close.
7. **Learning.** Per round, the loop reads its own register: recurrence by class against the trigger, the reopen rate, arrivals against closures, the oldest open rows. A class at its trigger leaves this step as a class-census commission with an owner, not as more instance rows.
8. **Round close.** The contradiction sweep runs first; then the round closes on declared conditions: no open blocker or critical row, the remainder triaged into later rounds or priced as exceptions, and a closing summary computed from the rows — including the residual risk the programme carries forward.

## Verification

- The loop's health measure is its reopen rate — reopened rows against rows the fixer claimed — read per round; a rising rate is the loop convicting its own verification or its fixes, and is reported as such, not absorbed.
- Every closed row carries its verifier and its evidence pointer; an audit of the register samples closed rows and re-checks them — a sampled closure that fails reopens its row and raises the sample.
- A register whose face counts cannot be recomputed from its rows fails verification entire, whatever its rows say individually.

## Anti-patterns

- The fixer grading their own fix, in any costume — a self-filed reopening claim is the convicted specimen.
- The treadmill: grading round after grading round over candidate fixes that close no rows, while the register stands unworked beside them.
- The designed-not-run loop: a complete correction plan standing issued and unexecuted while findings age.
- Recurrence by patience: the same class stated again and again until a human happens to change the cure's form.
- Patching surfaces over a shared cause, one green surface at a time.
- Closure by narrative: a summary announcing fixes the register's rows do not carry.
- Prose closure: an executable claim closed on assurance instead of executed output.
- Trivia over blockers: hygiene and wording rows worked while blocker rows age untouched.
- Exceptions by silence: rows that stop being mentioned instead of being priced, approved, and dated.

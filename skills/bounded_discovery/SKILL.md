# Bounded Discovery

## Purpose and when to use

- Use when a commission arrives as a concept, a wish, or a partial brief, and the decisions it leaves open would otherwise be settled silently during planning or building. The deliverable is a settled decision set — terms defined, choices ruled, defaults declared — produced before the downstream act consumes it.
- Two modes, one discipline. Spec interrogation settles the decisions a plan or a build turns on. Design intake settles the decisions a UI surface turns on and ends in an approved design reference and the persona set that reference serves. A commission needing both runs interrogation first; the design mode consumes its settled set.
- Route the neighbours: decomposing settled work into steps is `coding_plan`; building to an approved reference is the build skills' work; judging a built surface against its approved reference is `harsh_ui_critic`. This skill settles decisions — it does not plan steps, build, or judge built work.

## Governing rules

- The record speaks first. Before any question is asked, the project's record is read: its governing docs, its glossary, its prior plans and rulings, and the code or artifacts the commission touches. A question the record already answers is never asked; the answer is cited from the record instead.
- Bounded. A pass asks at most five questions. A commission whose open decisions exceed the bound is split: the highest-leverage decisions settle in this pass and the remainder are named as a later pass, never absorbed by asking more.
- One question at a time, in dependency order. A question is asked only when the answers it depends on are settled, and it names the options it chooses between with each option's trade-off; a question with no named options is not ready to ask.
- Every question carries a recommendation, stated with its reason. Silence or a bare assent then still lands a considered decision, and a disagreement is a choice against a stated position rather than a blank.
- Defaults are declared, not smuggled. Every decision the pass does not ask about is settled by a stated default, listed in the deliverable as an assumption with its basis; an unstated assumption discovered downstream is a defect of the pass.
- Settled means written. A settled term enters the project's glossary in the glossary's own form; a settled choice enters the record the downstream act consumes — the plan's rulings, the design reference. A decision that lives only in the conversation is unsettled.
- Personas are part of the settled record. Every surface the design mode touches carries a persona set: one persona per distinct user class the record shows, each stating who they are, the job they bring, the flows they run, and what each flow needs — from the surface where the surface is the flow's instrument: the information it must show, the controls it must offer, the states it must survive; and from the rest of the persona's working arrangements where the flow runs off the surface, each such need with its home named — and the constraints of that persona's situation. A set with one entry standing for everyone is not a set.
- A settled persona is developed in depth, not stated as a role summary. The development's field is the persona's whole cycle of work, on and off the surface: the surface is one instrument in that cycle, and the steps that run on the paper book, the official system of record, the phone call, or another party's desk stand in the development with their homes named — a development scoped to the surface alone cannot price the incumbent it replaces or the friction it carries. The development carries: its MMP — the periodic programme of obligations the persona must go through, the full scheduled cycle it discharges at every cadence it lives on; its specific day-to-day flows at step level, the steps as they are actually performed, not as the surface wishes them; and the friction and repetition census those flows carry — every repeated entry, re-asked datum, re-travelled path, dead scope, and wasted step named on its flow with its counted cost, per run of the loop and across the cycle. The development is drawn from the same evidence the persona cites: a step, an obligation, or a friction item no record item supports is marked unsupported where it stands, never smoothed into the narrative. The contract drives can only price what the development exposes — a persona developed as a summary leaves the friction invisible to every downstream leg, and its benchmark prices a flow nobody actually runs.
- Each persona carries three further fields, and a persona missing any of them is unsettled. Its evidence: the record items that establish the class, the job, and the constraints, cited per persona — a persona no record item establishes is an invented user, however plausible it reads. Its primary loop: the one flow this persona is priced on, named from its flows. And its incumbent baseline: what the persona uses today for the job — the paper form, the prior system, the phone call — with the design pressure stated against it as a measurable task benchmark on the primary loop. The scored measure is interaction cost first: the clicks, taps, scrolls, and repeated entries the loop takes, counted the same way on the incumbent and on the build, with time or error count added where the task prices them. The persona's drives test a contract, stated on the persona: the starting state, the primary loop, the completion condition, and the cost bound the build must meet — a journey run passes or fails that contract, it does not admire the flow. A benchmark that cannot be measured as written is a sentiment, not a baseline.
- Design intake ends in a reference, not a description. Its output is an approved design reference — a direction chosen from concrete options, its tokens locked in the project's token form — that a parity check can compare a build against. Prose about a design is not a reference.

## Procedure

Spec interrogation:

1. Read the record. Input: the commission and the project tree. Act: extract every decision the commission leaves open and every answer the record already holds. Output: the open-decision list, each item marked record-settled with its citation or genuinely open.
2. Order and bound. Input: the genuinely open list. Act: order it by dependency, price each item by what turns on it, and cut the queue at the bound. Output: the pass's question queue and the deferred list, named as a later pass.
3. Ask. Input: the queue. Act: one question per turn, with its options, their trade-offs, and the recommendation. Output: the owner's answer, or the recommendation standing as the answer.
4. Settle in writing. Input: the answers. Act: write terms to the glossary, choices to the consuming record, and defaults to the assumption list. Output: the settled decision set the downstream act consumes.

Design intake:

1. Read the record. Input: the commission and the surface's project. Act: as interrogation step 1, extended to the project's token form and its prior approved surfaces. Output: the open design decisions, record-settled or genuinely open.
2. Ask the irreducible choices. Input: the open list. Act: under the same bound, ask only the product choices no record settles — who uses the surface, the core job it does, the platform and viewport class — each with its recommendation. Output: the settled choices; everything else defaults and is declared.
3. Settle the personas. Input: the settled choices and the user classes the record shows. Act: author the persona set in the governing rule's form, one persona per distinct class, the staff and admin sides included where they exist, each developed in depth — its MMP, its day-to-day flows at step level, and the friction and repetition census on those flows — and each with its evidence, its primary loop, and its incumbent baseline and benchmark. Output: the persona set, written with the project's design record in the declaration form the critic's instance file consumes — that form is this rule's field list, stated here once — that the directions must serve and the downstream journey and parity checks will name.
4. Show directions, not vocabulary. Input: the settled choices and the persona set. Act: produce two or three concrete direction options — layout concepts in prose or wireframe form, each with its token sketch and the flows it serves best. Output: the options set, from which the owner picks a direction.
5. Lock the reference. Input: the chosen direction. Act: write the approved design reference and lock its tokens in the project's token form — the UI token template, or the UI kit's token file where the project carries the kit. Output: the approved reference the build and the parity check consume.

## Verification

- Check the deliverable against the record it feeds: every question asked is one the record could not answer, spot-checked against its citations; every settled item stands written in its home — glossary, rulings, reference — not only in the transcript; the assumption list names every default the pass consumed.
- Design intake verifies mechanically where the form allows: the locked tokens pass the project's contrast checks before the reference is called approved, and a reference a parity check cannot consume — no concrete direction, no locked tokens — is not approved, whatever its prose says.
- The persona set is checked against the record: every distinct user class the record shows has a persona, every flow a persona names is accounted for — a flow the surface offers, or a step the development places off the surface with its home named; a flow that is neither fails this leg — every persona's evidence citations resolve to record items that establish what they are cited for, every primary loop is one of the persona's named flows, every benchmark is measurable as stated against the incumbent the record shows that class actually using, and every persona's contract states its starting state, completion condition, and cost bound in countable units, the MMP covers every cadence obligation the record shows the class discharging, the step-level flows cover the primary loop end to end, and every census item carries its count and its cost — an unpriced friction item is named as unpriced, not dropped. The set stands written where the downstream checks name it — a set the critic's contract cannot name does not discharge this leg.
- A pass that asked a question the record answered, exceeded the bound, or left a settled decision unwritten fails verification and is redone in the defective part.

## Anti-patterns

- Blank-slate interrogation: asking what the record already settles.
- The unbounded queue: absorbing every open decision into one pass by asking past the bound.
- Questions without options, or without a recommendation.
- Silent defaults: assumptions consumed but never declared.
- Chat-settled decisions: rulings that live only in the conversation.
- Vocabulary-first design: asking the owner to name styles instead of showing directions.
- Prose as a design reference: a description standing where a comparable reference is required.
- Personas improvised downstream: the set authored by whoever builds or judges the surface, instead of settled in discovery.
- The universal user: one persona standing for every class the surface serves.
- The invented user: a persona whose class, job, or constraints no record item establishes, carried on plausibility.
- The strawman incumbent: a baseline priced against what nobody uses today, so the build beats a bar that was never the bar.
- The role summary: a persona stated as a role sketch — no programme, no step-level flows, no census — whose benchmark then prices a flow nobody runs.
- The imagined routine: day-to-day steps, obligations, or friction asserted from plausibility instead of drawn from the record, with the unsupported items left unmarked.

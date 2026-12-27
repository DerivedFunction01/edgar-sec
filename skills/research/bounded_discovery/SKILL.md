# Bounded Discovery

## Purpose and when to use

- Use when a commission arrives as a concept, a wish, or a partial brief, and the decisions it leaves open would otherwise be settled silently during planning or building. The deliverable is a settled decision set — terms defined, choices ruled, defaults declared — produced before the downstream act consumes it.
- Two modes, one discipline. Spec interrogation settles the decisions a plan or a build turns on. Design intake settles the decisions a UI surface turns on and ends in an approved design reference the settled persona set serves. A commission needing both runs interrogation first; the design mode consumes its settled set.
- Route the neighbours: decomposing settled work into steps is `coding_plan`; building to an approved reference is the build skills' work; judging a built surface against its approved reference is `harsh_ui_critic`; developing and maintaining the persona set itself is `persona_discovery`. This skill settles decisions — it does not plan steps, build, judge built work, or develop personas.

## Governing rules

- Temporal contract: mixed by part.
- The record speaks first. Before any question is asked, the project's record is read: its governing docs, its glossary, its prior plans and rulings, and the code or artifacts the commission touches. A question the record already answers is never asked; the answer is cited from the record instead. Where a load-bearing fact is in no record — how the work is actually done, how often an obligation actually fires — the pass names it as a research commission (observation or sampling in the workplace, executed as research) and settles around it with the gap declared; it never settles the fact from recollection or plausibility.
- Bounded. A pass asks at most five questions. A commission whose open decisions exceed the bound is split: the highest-leverage decisions settle in this pass and the remainder are named as a later pass, never absorbed by asking more.
- One question at a time, in dependency order. A question is asked only when the answers it depends on are settled, and it names the options it chooses between with each option's trade-off; a question with no named options is not ready to ask.
- Every question carries a recommendation, stated with its reason. Silence or a bare assent then still lands a considered decision, and a disagreement is a choice against a stated position rather than a blank.
- Defaults are declared, not smuggled. Every decision the pass does not ask about is settled by a stated default, listed in the deliverable as an assumption with its basis; an unstated assumption discovered downstream is a defect of the pass.
- Settled means written. A settled term enters the project's glossary in the glossary's own form; a settled choice enters the record the downstream act consumes — the plan's rulings, the design reference. A decision that lives only in the conversation is unsettled.
- Personas are consumed, not authored, here. Every surface the design mode touches is served by a persona set settled under `persona_discovery` — developed in depth, evidence-carrying, priced against its incumbents, in that skill's form. Design intake consumes the set by pointer; where no settled set stands for the classes a surface serves, intake commissions one and does not proceed on an improvised set. A decision this pass cannot settle because it turns on the set — a precedence conflict between personas, an uncovered class — is routed to that skill or named as a research commission, never settled by inventing the missing persona at this table.
- Design intake ends in a reference, not a description. Its output is an approved design reference — a direction chosen from concrete options, its tokens locked in the project's token form — that a parity check can compare a build against. Prose about a design is not a reference.

## Procedure

- Rotation: a commission's open decisions are worked in dependency order across successive passes; each pass takes the highest-leverage decisions up to the bound and names the remainder as a later pass, never absorbed by asking more.
- Stopping: a pass stops at five questions; a decision the pass cannot settle is routed to its owning skill or named as a research commission, never settled by invention at this table.

Spec interrogation:

1. Read the record. Input: the commission and the project tree. Act: extract every decision the commission leaves open and every answer the record already holds. Output: the open-decision list, each item marked record-settled with its citation or genuinely open.
2. Order and bound. Input: the genuinely open list. Act: order it by dependency, price each item by what turns on it, and cut the queue at the bound. Output: the pass's question queue and the deferred list, named as a later pass.
3. Ask. Input: the queue. Act: one question per turn, with its options, their trade-offs, and the recommendation. Output: the owner's answer, or the recommendation standing as the answer.
4. Settle in writing. Input: the answers. Act: write terms to the glossary, choices to the consuming record, and defaults to the assumption list. Output: the settled decision set the downstream act consumes.

Design intake:

1. Read the record. Input: the commission and the surface's project. Act: as interrogation step 1, extended to the project's token form and its prior approved surfaces. Output: the open design decisions, record-settled or genuinely open.
2. Ask the irreducible choices. Input: the open list. Act: under the same bound, ask only the product choices no record settles — who uses the surface, the core job it does, the platform and viewport class — each with its recommendation. Output: the settled choices; everything else defaults and is declared.
3. Settle or commission the persona set. Input: the settled choices and the classes the surface serves. Act: take the persona set settled under `persona_discovery` for those classes, by pointer, at its current maintenance state; where none stands, or the standing set does not cover a class the record shows, commission it there and hold the intake at this step. Output: the settled set the directions must serve and the downstream journey and parity checks will name.
4. Show directions, not vocabulary. Input: the settled choices and the persona set. Act: produce two or three concrete direction options — layout concepts in prose or wireframe form, each with its token sketch and the flows it serves best. Output: the options set, from which the owner picks a direction.
5. Lock the reference. Input: the chosen direction. Act: write the approved design reference and lock its tokens in the project's token form — the UI token template, or the UI kit's token file where the project carries the kit. Output: the approved reference the build and the parity check consume.

## Verification

- Check the deliverable against the record it feeds: every question asked is one the record could not answer, spot-checked against its citations; every settled item stands written in its home — glossary, rulings, reference — not only in the transcript; the assumption list names every default the pass consumed.
- Design intake verifies mechanically where the form allows: the locked tokens pass the project's contrast checks before the reference is called approved, and a reference a parity check cannot consume — no concrete direction, no locked tokens — is not approved, whatever its prose says.
- The persona set this intake consumed stands settled under `persona_discovery`'s coverage verification, named by its record and maintenance state — a set that skill has not settled, or whose coverage does not reach a class this surface serves, does not discharge this leg, and the intake that proceeded on one is redone from step 3.
- A pass that asked a question the record answered, exceeded the bound, or left a settled decision unwritten fails verification and is redone in the defective part.

## Anti-patterns

- Blank-slate interrogation: asking what the record already settles.
- The unbounded queue: absorbing every open decision into one pass by asking past the bound.
- Questions without options, or without a recommendation.
- Silent defaults: assumptions consumed but never declared.
- Chat-settled decisions: rulings that live only in the conversation.
- Vocabulary-first design: asking the owner to name styles instead of showing directions.
- Prose as a design reference: a description standing where a comparable reference is required.
- Personas improvised downstream: a set authored or patched by whoever builds, judges, or intakes the surface, instead of settled under `persona_discovery`.

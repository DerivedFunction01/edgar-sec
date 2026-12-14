# Scoped Open Research

## Route first

- Use this skill directly for a corpus-only pass with no external field in scope. When external oracle, gold, or precedent is in scope, or when a novelty gate is required on the hypotheses, run the pass under `deep_research` Pole T instead — its intake decides, and this skill remains the corpus-only special case it generalises.
- Verdicts over past experiment series belong to `retrospective_analysis`, on the routing `deep_research` also carries; a corpus pass prices hypotheses forward and judges no past work.

## Take the intake

- Accept a corpus and an open question as the whole intake, where the corpus is a body of material such as files, a register, a dataset or a codebase area, and the question asks what the material contains that no current category covers.

- Refuse an enumerated item list as the intake shape, and treat any list the caller supplies as seeds that suggest where to look, never as the set the pass must cover.

- Record the caller's named pricing buckets at intake, because every hypothesis is priced in those buckets later and a pass without named buckets has no price scale.

- State back the corpus, the question and the buckets before starting, so a misread scope is corrected before any material is read.

## Bound the pass before starting

- Set the depth bound before reading material, defaulting to depth 1, where a hypothesis arises directly from the material in front of the lane.

- Allow deeper branching only with a named justification sent to the commissioning coordinator, and record the decision in the deliverable.

- Set a budget before starting, covering specimen or population caps, the venue and the time the pass may spend, and name which cap ends the pass first.

- Write the stop condition down before starting, as a coverage state the pass can recognise, such as every cluster above a stated size priced or the residual reduced to named singletons.

- Carry the scope, depth, budget and stop condition into the deliverable unchanged, so the reader can judge what the pass never looked at.

## Census the material before naming categories

- Count and cluster the material first, reporting population size, concentrations, residuals, outliers and the unclassified mass before proposing any category.

- Derive each candidate hypothesis from what the census shows, and state the specimens or counts that suggested it beside the hypothesis itself.

- Treat an existing taxonomy as one hypothesis among others, and check the unclassified and residual mass first, because new categories hide there rather than inside the classes that already have names.

- Split a cluster only when its specimens differ on a feature the material itself carries, and merge clusters whose specimens share every feature the census measured.

- Keep a running residual count as the census proceeds, so the pass always knows how much of the population no hypothesis yet explains.

## Price each hypothesis against its population

- Price each hypothesis against the whole population it claims, sized in the caller's named buckets, with the count it captures and the count it wrongly touches stated per hypothesis.

- Price hypotheses in combination as well as singly wherever their populations overlap, because a hypothesis that fails alone may separate cleanly once another is applied first, and one that prices well alone may be redundant beside a stronger one.

- Draw the pricing population from material the hypothesis was not derived from where the corpus allows it, and say plainly when the price is in-sample only.

- Report a hypothesis that prices at zero in its own buckets as a finding, not as a near miss, and keep it in the register with its zero price.

## Grade the evidence

- Grade each hypothesis with the evidence vocabulary from `research_basis_before_landing`, adapted to material rather than precedent, as matched by specimens, plausible but not matched, contradicted, or no analogue in the material.

- Cite the evidence for each grade to named specimens or counts, and leave a hypothesis ungraded rather than grading it from plausibility alone.

- Downgrade a hypothesis whose supporting specimens all come from one source, firm or cluster, and name that concentration beside the grade.

- Correct any earlier grade the pricing contradicts, in the register itself, so the delivered grades are the final ones.

## Deliver the priced register

- Deliver one register holding every hypothesis with its grade, its price per bucket, the specimens that suggested it, and the population it was priced against.

- Name the residual explicitly at the end of the register, as the specimens and counts no surviving hypothesis explains, with the feature each residual group seems to share if one is visible.

- State what a follow-up pass at the next depth would take, in specimens, venue and time, and which residual groups it would attack first.

- Build nothing, land nothing and commission nothing under this skill, and return the register to the commissioning coordinator, who adopts or rejects each hypothesis as separate work.

## Run the pass in lanes

- Fan the census and pricing out over the material when it partitions into independent slices, using `wide_research` as the fan-out engine with one lane per slice and one shared register shape across lanes.

- Run compute-bound census or clustering work under the caller's stated venue discipline, and author and grade locally where the venue adds nothing.

- Post progress checkpoints at the caller's cadence, each carrying the census coverage so far, the hypotheses derived and the residual count, so a stalled pass is visible from its numbers.

- Stop the whole pass when the stop condition is met or any budget cap is hit, and deliver the register in whatever state it stands, with the unexamined remainder named as residual.

## External services

- External services (such as GitHub) are reached through your harness's connectors and integrations, in whatever form that harness exposes them.

## Alternatives for better results

- Re-run the pass on the residual alone when a first pass explains most of the population, because a census of only the unexplained mass surfaces finer categories than a second full pass.

- Ask the caller for one adjudicated specimen per ambiguous cluster instead of widening the budget, when a single ruling would split or merge a cluster the material cannot settle.

- Narrow the corpus to the slices with the largest unclassified mass when the budget cannot cover the whole corpus, and name the unexamined slices as residual rather than spreading the pass thinly over everything.

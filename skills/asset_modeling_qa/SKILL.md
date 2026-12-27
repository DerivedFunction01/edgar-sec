# 3D Asset Modeling QA

## When to use this skill

- Use when building, reviewing, auditing, upgrading, or promoting procedural, CAD-derived, or simulation 3D assets — meshes in OBJ, glTF/GLB, or a viewer's embedded mesh format — especially multi-part assemblies: equipment, vehicles, structures, tools. The skill is domain-agnostic and pack-agnostic; the asset contract carries the domain.
- Do not use for 2D graphics (the graphics skill carries those), for scene composition and rendering as an end in itself, or for assets with no real-world referent (stylised work is graded under its own declared contract, with the fidelity legs standing down where the contract says so).

## Governing rules

- Temporal contract: mixed by part.
- **Critic calibration is a standing duty, not a promotion step.** A critic that flags nothing across multiple complex packs is run against an unlabelled known-broken asset, and its calibration result is recorded with the wave's verdicts; a promotion graded by a critic whose calibration stands due is graded by an unproven instrument.
- **Ground before geometry.** No geometry is authored before the asset contract stands: dimensions, coordinate convention, sub-assembly inventory, and provenance locked from primary references under `references/research-protocol.md`. A build that starts from a plausible shape and researches later has inverted the skill.
- **The builder never grades.** Visual and fidelity verdicts run in an isolated context that did not author or edit the geometry and never receives the builder's rationale. The critic is audit-only: it never edits the asset in its own run.
- **Instruments own the mechanical classes.** The gate (`scripts/mesh_quality_gate.py`, and the format's own validator where one exists — boundaries in `references/format-boundaries.md`) runs before any visual review. A gate pass is never visual proof; a visual review never re-checks by eye what an instrument owns.
- **Compare against reality, not the build's own derivatives.** Parity between a build's mesh, manifest, and derived views proves consistency only. Fidelity is measured and judged against primary references: contact sheets, the contract's dimensions, and the measurement protocol in `references/measurement.md`.
- **Proof-shaped evidence.** Fidelity claims rest on the full view matrix — orthographic elevations, 3/4 views, close-ups, neutral clay, wireframe — inspected directly. A beauty render is not evidence; an unopened render is not evidence.
- **Honest absence.** Unphotographed or unverifiable zones stand in the contract as `proxy` or `unverified` with the missing evidence named. Invented detail presented as verified is the skill's central fraud.
- **Numbers carry their basis.** A limit in a contract or a gate is either cited to a source or labelled an owner determination. The class floors are sanity floors declared as owner determinations (`references/lod-and-budgets.md`); dimensional tolerance follows the grounded form there, never a blanket percentage.
- **Fix the class, not the instance.** A confirmed defect triggers a sweep of every sibling asset and view for the same class (`references/failure-modes.md`), and a class caught by eye becomes a deterministic gate rule, proven capable of failing against a broken fixture before it joins the gate.

## Procedure

- Rotation: the build works one asset's contract inventory in rounds; a confirmed defect rotates the work across every sibling asset and view for the same class before the build resumes, and the calibration duty recurs across successive packs and promotion waves.
- Stopping: a build exits when the contract's fidelity tier is met on the measurement and the critic's matrix with zero P0 and zero P1 standing, never at a round count reached; calibration work on one critic ends at its recorded verdict against the known-broken asset.

1. **Reference basis and contract.** Instantiate the contract from `assets/spec_template.json` under the research protocol: sources tiered, load-bearing claims four-checked, coordinate frame and dimensions locked, sub-assembly inventory built, unverified zones recorded. Run the repository reuse check: an equivalent high-detail asset already present is aliased or derived from, never re-stubbed.
2. **Modular build, in rounds.** Author geometry as named, separable sub-assemblies mapped 1:1 to the contract inventory — defining silhouettes, cutouts, frames, brackets, conduits, and joints modeled, never single-helper box-and-cylinder slop for detailed classes. Build in rounds of build → gate → render → measure: a round that surfaces a class error (wrong side, wrong silhouette family, broken proportion) restarts the round count, because that class hides siblings; the exit is the contract's fidelity tier met on the measurement and the critic's matrix, not a round count reached.
3. **Mechanical gate.** Run the gate over every candidate, plus the format validator where the format has one. Any P0 or P1 blocks visual review until remediated. LOD derivatives are authored under the reduction order in `references/lod-and-budgets.md` and gated as their own assets.
4. **Render capture.** Capture the view matrix from the consuming viewer where the asset will ship, not only from the authoring script: five orthographic elevations, four 3/4 views, close-ups of critical assemblies and previously defective zones, clay and wireframe, polarity variants where the viewer supports them, and the side-by-side contact sheet against primary references.
5. **Measurement.** Where references support it, measure rendered views against references under `references/measurement.md` — camera fitted on landmarks, pose frozen, then scored — and record meter-limited views with their causes and surviving measures.
6. **Blind critic.** An isolated critic grades the asset under `references/blind-critic-rubric.md`: contract first, every matrix cell inspected, findings in the rubric's record format with severities, the verdict computed mechanically from the matrix (passed / partial / blocked), never softened by prose.
7. **Promotion.** An asset promotes only when: zero P0 and zero P1 stand from gate and critic; every finding is closed on a same-target, same-angle re-run with before/after proof; and the consuming viewer is verified loading the promoted asset, not an orphaned stub. Open P2s and `proxy` zones remain visibly tracked after promotion.

## Verification

- The gate proves itself against its fixtures (`assets/fixtures/expected.md`): a gate change that lets a fixture pass has broken the check it names, and the change does not land.
- The critic proves itself by calibration: a critic that flags nothing across multiple complex packs is run against an unlabelled known-broken asset, and its calibration result is recorded with the wave's verdicts.
- A promotion is verified from the records: gate report, measurement record, critic matrix, and the consumer-wiring check — a promotion claimed without any one of them is unverified, whatever its summary says.

## Anti-patterns

- Primitive substitution: detailed classes shipped as box-and-cylinder slop past a blockout stage.
- Parity as fidelity: internal consistency cited as proof the model depicts the right object.
- The hero view: one beauty render standing for the view matrix.
- Self-certification: the building session grading, promoting, or exception-approving its own work.
- Metric gaming: subdivision or density added to pass a count, with silhouette and assemblies unchanged.
- Silent degradation: a new stub authored beside an existing canonical asset, or a consumer wired to the stub.
- Waived bars in prose: a soft summary over a matrix whose caps say blocked.

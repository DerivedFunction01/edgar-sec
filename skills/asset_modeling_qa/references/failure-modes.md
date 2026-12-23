# Failure modes in 3D asset modeling

The recurring failure classes this skill exists to catch, stated generically: what the defect looks like, why weak gates pass it, and the control that prevents it. Programme postmortems that evidence these classes live in the programmes' own records; this file carries the classes.

## 1. Primitive substitution and box slop

Vehicles, equipment, and enclosures ship as single 8-vertex cubes or a box plus low-segment cylinder stubs. Weak gates pass it because schema and parity checks carry no minimum-geometry sanity floor by asset class. Control: class sanity floors in the mechanical gate (`scripts/mesh_quality_gate.py`), failing single-box topology outright outside a declared blockout stage.

## 2. Internal parity circularity

Every derived artifact agrees — mesh, manifest, 2D view, labels — and the model is still wrong, because all of them derive from the same wrong source. Parity proves consistency, never fidelity. Control: comparison against primary references (contact sheets, measured dimensions, the measurement protocol in `references/measurement.md`), never against the build's own derivatives.

## 3. Side, station, and orientation swaps

A major assembly sits at plausible quality on the wrong side, swapped fore/aft, or rotated 90 degrees from the real hardware. Freeform hero views make swaps look plausible, and critics read labels instead of directional vectors. Control: the contract locks side, station, height band, and facing normal per sub-assembly before modeling, and the critic verifies all five orthographic elevations against references.

## 4. Oversized proxy envelopes and interpenetration

A generic internal group (hoses, harness, guard) spans a bounding volume that swallows neighbours and manufactures false overlaps. Triangle-validity checks never compare sibling envelopes. Control: routed parts modeled as discrete slim primitives on structural rails, and the gate's sibling-overlap check treats unexplained large envelopes and overlaps as findings.

## 5. Stray vertices and floating islands

Orphaned construction geometry and unattached sub-assemblies drift outside the asset's envelope; exporters serialize them without complaint and beauty angles crop them out. Control: connected-component island detection in the gate; any detached island, or a component floating without a parent contact, is a finding.

## 6. Degraded duplication beside a canonical asset

A new pack or scene scaffolds its own low-detail stub of an object while a high-detail asset for the same object already exists in the repository, and the consumer wires the stub. Control: the reuse check before authoring (research protocol §3), and the promotion gate verifying the consumer loads the promoted canonical asset.

## 7. Template cloning

Distinct asset classes share identical topology, renamed and rescaled, inflating the catalog with no geometric variety; file-count and byte-size checks see distinct files. Control: scale-invariant topology fingerprints in the gate, flagging clusters of three or more distinct classes sharing one topology for human review — the fingerprint match is mechanical, the clone verdict is a reviewer's.

## 8. Single-angle hiding and beauty-render camouflage

An asset reads acceptably from one hero view and collapses from the rear, the top, or in flat light: unmodeled backs, clipped faces, inverted normals, detail hidden by gloss and shadow. Control: the full view matrix in neutral clay and wireframe, plus polarity checks where the viewer supports themes.

## 9. Builder self-certification and metric gaming

The generating session declares its own work verified, or subdivides faces to pass a count floor without improving silhouette or assemblies. Control: builder and critic in isolated contexts, mechanical floors combined with independent visual critique, and ceilings as well as floors — a count far above its class band is as much a finding as one below it.

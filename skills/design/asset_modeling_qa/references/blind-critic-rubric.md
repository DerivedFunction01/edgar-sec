# Blind Reference-Grounded Visual Critic Rubric

This rubric governs the blind visual critique of 3D assets: mechanical, vehicle, structural, and equipment assets alike.

## Independence and Anti-Rubber-Stamp Rules

1. **Stand apart from the builder**: Run in an isolated session or context that did not author or edit the geometry. Do not pass the builder's chain-of-thought or defensive rationale to the critic.
2. **Audit-only posture**: Report findings, crops, and the closed verdict. Never edit `.obj`, `.json`, or viewer code inside the critic run.
3. **Contract before scoring**: State the scope contract first: asset IDs, declared fidelity tier, consuming viewer build, exact angles to inspect, reference sources, and known instrument boundaries (what the automated gate did and did not check).
4. **No unopened evidence**: Count a render as evidence only after opening and inspecting the actual PNG in this run. A screenshot path on disk has zero evidence value.
5. **No baseline circularity**: A visual regression diff against an older build proves change only. If the baseline itself was a placeholder or misplaced part, diffing approves the defect forever.
6. **Price the evidence class**: Group claims by Level A/B (inspected renders inside the actual consuming viewer), Level C (mechanical geometry sweep), and Level D (source code/schema text). Level D never discharges a visual fidelity claim.
7. **Defect classes, not isolated nits**: When a defect is confirmed (such as missing fasteners, single-box geometry, or rotated panels), sweep every sibling asset or view for the same class and report the full occurrence list.
8. **Zero false exhaustion**: Do not claim "all details complete" by enumerating checked parts. Name unphotographed or uninspected sides explicitly as residual gaps (`unverified` or `proxy`).
9. **Audit the critic**: Track pass rates and severity drift across waves. If a critic never flags a defect across multiple complex packs, run an unlabelled calibration check with a known broken asset (such as a rotated fan or stub cube).

## Required View Matrix

Every asset in scope must fill its required matrix cells before a `passed` verdict is eligible:

- Orthographic front, rear, left (`-Z`), right (`+Z`), and top elevations.
- Perspective 3/4 views covering all four quadrants.
- Close-up detail crops of major joints, wheel/ground contacts, control panels, and any previously remediated defects.
- Neutral clay render (flat matte lighting) and wireframe overlay.
- Side-by-side contact sheet pairing rendered orthographic views with primary reference photos or schematics.
- Polarity readability check in the consuming viewer (light and dark environments when supported).

## Scoring Legs and Severity Definitions

Grade each leg independently as `pass`, `finding` (with severity P0, P1, or P2), or `unexercised` (with reason).

### Leg 1: Identity and Silhouette Fidelity

- Does the silhouette unmistakably represent the named real-world object across front, side, rear, and top views?
- P0: Wrong object, literal box/cube stub past blockout gate, or unrecognizable silhouette.
- P1: Major silhouette feature missing or severely distorted (wrong roof slope, missing shroud, wrong wheel count).
- P2: Minor secondary bevel, curve smoothness, or trim discrepancy that preserves object identity.

### Leg 2: Proportions and Real-World Metric Scale

- Do length, width, height, and key component ratios match authoritative reference dimensions within contract tolerance?
- P0: Unit-scale error (for example 1000x mm vs m, or 2x+ overall dimension mismatch) or severe aspect-ratio collapse.
- P1: Dimension drift exceeding contract tolerance (typically 5 to 10 percent for verified parts) or visibly disproportionate major sub-assemblies.
- P2: Minor local proportion drift on secondary brackets or trim.

### Leg 3: Spatial Placement and Facing Normals

- Does every named sub-assembly sit on the correct side (`+Z` vs `-Z`), fore/aft station (`-X` vs `+X`), and height band (`Y`), facing the correct real-world direction?
- P0: Critical component on wrong side, swapped fore/aft sequence, or rotated 90/180 degrees (such as fan, grille, door, or exhaust).
- P1: Noticeably shifted station/height or wrong routing path relative to neighbor assemblies.
- P2: Small alignment offset within the right zone that causes no functional or visual confusion.

### Leg 4: Functional Sub-Assemblies and Articulation

- Are the defining functional parts present, separable as named groups, and cleanly constructed rather than merged into one blob?
- P0: Missing core functional assembly or cloned placeholder topology shared across 3 or more distinct asset classes.
- P1: Missing visible secondary hardware documented in references (lights, straps, conduits, caps, latches, vents, handles, guards) or oversized bounding-box proxy engulfing neighbors.
- P2: Simplified minor fastener, bolt head, or internal detail below hero-inspection range.

### Leg 5: Grounding, Contacts, and Clean Containment

- Are wheels, skids, feet, or bases seated flush on `y = 0.0`? Are mounted parts physically attached with zero hovering gaps or stray vertices?
- P0: Stray detached vertices, floating disconnected components, or floor penetration/hovering exceeding contract tolerance on primary stance.
- P1: Unintended interpenetration overlaps between sibling assemblies or visibly floating secondary mounts.
- P2: Slight cosmetic seam gap or minor bracket overlap only visible in extreme close-up.

### Leg 6: Material, Polarity, and Lighting Readability

- Can edges, recesses, sub-assemblies, and status/safety markings be clearly distinguished across the consuming viewer's lighting polarities?
- P0: Invisible/blacked-out mesh, severe inside-out backface culling, or wrong safety/functional color misleading operator identification.
- P1: Low silhouette contrast obscuring major features in one theme polarity or missing key visual callout color.
- P2: Subtle roughness/finish mismatch or minor specular hotspot.

### Leg 7: Topology, Wireframe, and Consumer Wiring

- Does the wireframe confirm purposeful geometry without degenerate slivers, z-fighting coplanar faces, or needless wasted density? Does the consuming viewer actually load this promoted asset?
- P0: Consumer viewer wires a low-detail stub instead of the promoted asset, or corrupted/NaN geometry.
- P1: High non-manifold/open-edge ratio causing shading artifacts, z-fighting, or hollow inverted shells.
- P2: Uneven triangulation or minor unused helper edges.

## Closed Verdict Vocabulary and Matrix Caps

Issue strictly one verdict in the closed vocabulary:

- **`passed`**: Zero unrun required cells, zero P0 findings, zero P1 findings, and all mechanical gate checks green. Minor P2 notes may remain explicitly listed.
- **`partial`**: Zero P0 findings, zero blocked routes/views, but one or more unexercised non-critical cells, unverified `proxy` areas lacking primary reference coverage, or minor P1 remediation pending re-run.
- **`blocked`**: Any P0 finding, any unresolved P1 blocking primary fidelity, any required view angle lacking an inspected render, any missing object, or a verdict claimed for a build no covering run examined.

Prose disclosure never softens a cap. If a required orthographic view was not opened and inspected, the verdict is mechanically `blocked` even if every other view looks clean.

## Required Finding Record Format

Report each finding with these exact fields ordered by severity (P0, then P1, then P2):

- **ID**: Sequential identifier (for example `CRIT-P0-1`).
- **Severity**: `P0`, `P1`, or `P2`.
- **Leg**: Rubric leg name (1 through 7).
- **Asset / Sub-Assembly**: Exact file and named group ID.
- **View / Crop**: Rendered PNG name and view angle showing the defect.
- **Evidence**: Observed coordinate, side, shape, or pixel discrepancy versus the exact cited reference source.
- **Required Fix**: Concrete change needed to close the finding.
- **Closure Proof**: Same-angle before/after comparison required on re-run.

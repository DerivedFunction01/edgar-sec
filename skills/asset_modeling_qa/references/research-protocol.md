# Reference Research Protocol (Pre-Modeling Gate)

No geometry code should be written until authoritative references are gathered, tiered, verified, and translated into an asset contract (`assets/spec_template.json`).

## 1. Provenance Tier Ladder

Rank every dimension, placement claim, and visual reference strictly in descending weight:

1. **Primary sources**: Official technical manuals, illustrated parts breakdowns (IPB/BOM tables), CAD blueprints, manufacturer specification sheets, and direct unmodified photographs of the physical asset.
2. **Reference implementations**: Verified approved 3D models of the same exact object class or sibling variant already vetted inside the repository.
3. **Standards and peer-reviewed specifications**: Industry standards (such as FAA/MIL/ISO/SAE dimensional standards) and published technical specifications.
4. **Expert commentary**: Maintenance blogs, walkaround articles, and forum measurements (leads to corroborate against primary sources).
5. **Search snippets and aggregators**: Leads only. Never cite a snippet as dimensional or placement proof without opening the underlying source.

Submitted material confers no tier automatically. Verify copies, screenshots, and second-hand summaries back to the primary document or raw photo wherever reachable.

## 2. Four-Check Verification for Load-Bearing Claims

Before locking a dimension, side, orientation, or part count into `spec.json`, run four separate checks:

1. **Existence**: Does the cited manual, photo, or drawing exist and open?
2. **Bibliographic accuracy**: Do the document ID, page/figure number, part number, and variant/model match the target asset (not a different sub-model)?
3. **Actual support**: Does the source actually show or state that exact dimension, side, orientation, or attachment? A real photo showing only the right side cannot verify the left side.
4. **Relevance and counter-reading**: Check at least one independent angle or source to confirm the claim is not contradicted by a different production block, retrofit, or mirror flip.

Assign each claim one of four statuses: `supported`, `unsupported`, `contradicted`, or `untraceable`. Carry `untraceable` or single-side assumptions into the contract explicitly as `proxy` or `unverified`.

## 3. Repository Reuse Check (Anti-Degradation Rule)

Before authoring a single vertex:

1. Search the repository for existing assets representing the same object, chassis, or base hull.
2. Compare their vertex/face/group counts and blind-critic status.
3. If an equivalent high-detail asset already exists, alias or derive from it instead of writing a new primitive builder from scratch.

## 4. Coordinate Frame and Orientation Lock

Write the spatial contract explicitly so builders and critics share unambiguous sign conventions:

- **Units**: Metric meters (`1.0` unit = `1.0` m). Never mix millimeters, inches, and meters without baked conversion.
- **Up axis**: Declare explicitly (`+Y` up default for OBJ/glTF web viewers; normalize Z-up CAD exports during import).
- **Forward / aft axis**: Declare explicitly (for example `-X` front/towbar, `+X` rear/tailgate, or `+Z` forward).
- **Left / right axis**: Declare explicitly (for example `+Z` operator/curbside, `-Z` farside/offside) and label which side each reference photo depicts so mirror flips cannot occur.
- **Ground plane**: `y = 0.0` for grounded assets; specify anchor offset for wall-mounted or hoisted assets.

## 5. Sub-Assembly Inventory (BOM Before Mesh)

Build a structured table before writing geometry code containing every visible major component:

- Canonical group ID (unique, descriptive, matching the naming convention).
- Real-world part name and reference identifier (part number or spec ID if available).
- Expected side (`+Z`, `-Z`, centerline), fore/aft station range, and height band.
- Expected outward facing normal (for directional hardware such as fans, grilles, headlights, doors, exhaust outlets, displays).
- Parent attachment or mounting surface (so no part floats in space).
- Evidence tier (`verified_photo`, `manual_table`, `proxy`, or `unverified`).
- Privacy flag if any source photo contains sensitive or redacted elements (exclude flagged photos from contact sheets and external uploads).

## 6. Load-Bearing Defaults Gate

When choosing numeric tolerances, class face floors, or material defaults not dictated by an external standard:

- Label every sourced limit with its citation.
- Label every internal choice explicitly as an `owner_determination` (never disguise a heuristic as an external standard).
- Do not land a geometry build while contradicted reference dimensions remain unresolved.

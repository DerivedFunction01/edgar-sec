# Measuring rendered views against references

The mechanical gate measures the mesh. This module governs the second measurement: the rendered view against the photographic or drawn reference. It exists because eye-only fidelity grading misses what measurement catches, and naive measurement certifies what it should not.

## The protocol

1. **Segment the reference.** Extract the reference object's mask from the photo or drawing.
2. **Fit the camera on landmarks, never on the score.** Establish the render's camera from landmark points and reprojection against the reference — named points that exist in both (corners, axle centres, apertures). A camera fitted by optimising the overlap score is a degenerate fit: an optimiser will collapse or drift the model to inflate the number, and the resulting score certifies the fit, not the model.
3. **Reject degenerate cameras.** A fitted camera outside plausible bounds for the reference's known viewpoint is rejected and the view is recorded as unmeasurable, not scored.
4. **Freeze the pose, then render and score.** With the camera frozen, compute: silhouette IoU for the matched view; boundary F1 at a stated tolerance (commonly 3px, or ~2% of the image diagonal); HD95 for contour distance (raw Hausdorff is spike-dominated and is not used). Photometric scores (SSIM, perceptual similarity) may ride as secondary evidence only — they conflate lighting with geometry.
5. **Measure size separately.** Silhouette IoU is scale-invariant: a uniformly wrong-size model passes it. Overall and key dimensions are measured on the mesh against the contract (the gate owns them), never inferred from view scores.

## Bars and their limits

- No universal IoU pass threshold exists in published practice, and this skill sets none as a universal. A programme declares its per-view bars in its instance, from its reference quality: matched technical illustrations support tighter bars than field photographs.
- Where a reference mesh exists (scan or CAD of the same object), the stronger instruments apply: Chamfer distance, F-score at a stated threshold (1% of the bounding diagonal is the common form), volumetric IoU, normal consistency. These outrank view scores wherever both are available.

## When measurement is capped — the meter-limited rule

Measurement caps by construction when: the reference angle is unmatched or its focal length unknown; lens distortion leaves residuals the fit cannot remove; the reference shows one side only, so the far side has no measurable evidence; segmentation noise on a real photo blurs the mask boundary; or the subject's tones sit within threshold of its background. When a view is capped, the run classifies it **meter-limited**, records the cause, and the gating measures become the ones that survive the cap: key dimensions, landmark-point positions, and ratios between named parts. The occluded or unphotographed remainder is carried as `unverified` or `proxy` in the contract — measured where measurable, named where not, never silently passed. A meter-limited claim without the named cause and the surviving measures recorded is a waived bar, not a classification.

## What stays judgment

Detail inside the silhouette, material and colour likeness, the fidelity of occluded sides, and whether a visible artefact is an error or a reference artefact are the blind critic's, graded under the rubric. Measurement narrows what the eye must decide; it does not replace the eye.

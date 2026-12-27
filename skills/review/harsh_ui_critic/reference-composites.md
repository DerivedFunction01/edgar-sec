# Harsh UI Critic — reference: composite components

The reference corpus carries the converged forms a run judges against, so references are loaded, not improvised. This module carries the composite, workbench-grade families: trees, inspectors, layer and object lists, timelines, outline and node editors, and canvas-adjacent controls. Convergence in this stratum is real for form and interaction contract and weak for numbers; entries say which. Sources: the composite convergence research report in the spec's research archive, with dimensions and defaults as explicit axes throughout.

## Trees and hierarchy views

- Bar: the node row runs leading rotating caret (right when closed, down when open), then an optional type icon, then the label; each level indents by one step and leaves align by the caret's width. Expand and select are separate acts with separate click areas — stated verbatim by Carbon, Primer, and Fluent — and the keyboard contract is converged entire: one tab stop for the tree, ↑↓ move, → expands then descends, ← collapses then climbs, Home/End, type-ahead.
- Variants: the disclosure glyph's vocabulary is contested (caret against chevron against Apple's triangle, which rotates opposite to Apple's own disclosure button; the legacy +/− survives in classic Windows contexts). Expand-all is not a tree convention — it belongs to document outlines. Inline rename and drag-reorder are professional-tool forms, unspecified by the design systems.
- Dimensions: not converged — Carbon's rows at 32px default and 24px compact, Fluent's indent at 24px medium and 12px small; VS Code's indent is a user setting whose cited default rests on a single secondary source.
- Defaults: expansion state persists across sessions; indent guides show on hover in the VS Code form.

## Inspectors and property panels

- Bar: collapsible category headers over label-and-editor rows, per-type editors, a search over properties, and — for a multi-selection — only the properties the selection shares. The numeric editor's contract is converged across the professional tools: type the value, step it, scrub it, and type arithmetic into the field; persistent spin-steppers are the minority form. Colour is a well opening a picker. Edits are live; there is no Apply.
- Modified and reset: the concept is converged, the glyph is not — VS Code's modified bar with a gear-menu reset, Unreal's per-property reset arrow (the default being the class default), Unity's component-level Reset with no per-field marker. A run grades the presence of both signals, not the glyph.
- Dimensions: mostly unpublished; the observed panel band is 240–320px, resting on thin evidence (Figma's 240 measured by a third party; Salesforce and Windows at 320 from single systems). Defaults live in the object, class, or script — never in the panel; one holder's play-mode edits revert on exit, recorded as its rule.

## Layer and object lists

- Bar: the eye means visibility and the padlock means lock; the top of the list is the front of the stack; drag reorders; double-click renames; a group is a new parent container. The glyphs are converged; their column position is not (Photoshop's eye stands leftmost, Figma's and Blender's trail).
- Variants and defaults: the solo gesture diverges four ways (alt-click, ctrl-click, a letter button, absent) and is graded as a variant. Thumbnails are a category split — content thumbnails in raster and media tools, type icons in vector and scene tools. Blender is the counter-example on lock: it has none, separating "can't select" from "can't edit." Defaults converge on visible and unlocked, with named exceptions (Blender ships only the eye restriction column enabled; Photoshop locks some layer kinds' transparency by default).

## Timelines and track editors

- Bar: the ruler stands on top, the playhead runs full height with its handle in the ruler, track headers stand at the left, video tracks above audio, tracks named V1/A1 in kind, clips are blocks whose width is their duration, and keyframes are diamonds. The track header's core is lock, eye or disable for video, and the M/S letter buttons for audio — a professional-media cluster, not a general form.
- Zoom converges as grammar (continuous, centred on the playhead, a fit-whole-sequence command, a zoom scrollbar at the bottom) while its keys diverge. Dimensions are essentially unpublished by the media vendors. Defaults: the playhead at the start; one holder's frame range (1–250) and another's default track count rest on single sources and are flagged as such.

## Outline and node editors

- The family splits into three sub-forms, each converged internally. Document outlines: a heading tree where a click jumps, dragging a heading moves its whole section, and this family's one real expand/collapse-all lives; Word's default — headings reopen expanded unless a heading is marked collapsed by default — is the best-documented default in the stratum. Node graphs: a titled card node, inputs at the left and outputs at the right, colour-coded sockets, bézier wires, and a disconnected input exposing its default value inline as an editor; the socket palettes themselves are incompatible between holders despite the converged principle. Org charts and mind maps: divergent, on thin evidence — a run records the family as lightly evidenced rather than grading from neighbours.

## Canvas-adjacent controls

- Bar, split by category: in 2D tools the zoom is a percentage readout that is itself the control, and the default on open is zoom-to-fit (one holder's keys: fit, selection, 100% as a chord family; its pixel grid appears only at high zoom, 400% in the cited holder). In 3D there is no percentage readout; the orientation widget is converged — top-right, translucent at rest, clicking a face or axis snaps to the standard view, X red / Y green / Z blue — with its geometry split between the cube and the sphere forms.
- Variants and defaults: the minimap is genuinely divergent (on by default in the text editor that popularised it, absent in design and 3D tools). The grid ships visible in 3D viewports and hidden in 2D canvases; snap defaults do not converge.

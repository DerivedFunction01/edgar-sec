# Harsh UI Critic — reference: surfaces, shells, and allocation

This module of the reference corpus carries the surface-level families: toolbars, dialogs and transient surfaces, progress, badges, sliders, navigation forms, the professional shell, and layout allocation. Entries follow the corpus form set out in `reference-data.md`. Sources: the primitive-families, shipped-product, and layout-allocation research reports in the spec's research archive.

## Toolbars and tool surfaces

- Bar: one uniform cell form per strip — borderless at rest, the box arriving on hover or selection — one glyph size and one glyph set per strip, groups separated by space first and hairlines second, overflow trailing into one menu, a tooltip for every icon, and every toolbar item also reachable as a menu command. A strip of individually boxed cells, mixed glyph sizes, or mixed forms (icon cells, bare text, and text buttons sharing a strip) fails the form before any glyph is judged.
- Uniformity rules, cross-family: slot semantics are identical everywhere — the leading slot means selection or check, the trailing slot means shortcut, submenu, or overflow; state text stands inside its control group or below its control, never loose on the background between controls; density is a surface-wide dial, not a per-widget choice.
- Evidence and variants: the professional tools are stricter, not looser — Unity's strip runs a 16×16 artboard with ~14px effective glyphs and no standalone labels; AutoCAD's ribbon groups into labelled panels with large icon-over-label cells. The form converges across consumer and professional surfaces; the professional category's grouping discipline is the higher bar where the commission is a professional tool.

## Dialogs, sheets, and popovers

- Bar: a modal stands centred on a scrim over an inert background (280–560dp in the source system), with at most two actions at the trailing edge — the confirming action closest to the edge, the dismissive before it — and actions never disabled. Sheets rise from the bottom with a grabber on mobile and stand as side panels on desktop. A popover is anchored with an arrow, non-modal, and light-dismisses.
- Nesting: a modal hosts no act that opens a second general modal over it. A subdecision the modal needs is taken inside the modal, or the second surface replaces the first in sequence, or it stands as a non-modal form (popover, inline expansion) that leaves the first's dismissal intact. Two stacked exceptions stand: the platform alert confirming the act or the dismissal already in progress, including a destructive act and a dismissal that would lose entered content, exactly one at a time; and a picker opened from a full-screen dialog, per Material. An exception surface returns to the modal that invoked it and opens nothing further. Whether two modal dialogs stand open together is convicted by the overlays and dialogs leg in the structure census; this clause governs the hosting act inside the modal.
- Variants: the close × is contested — absent in Material's basic dialogs, top-trailing in web practice, top-leading in full-screen headers; Apple's sheets invert the action order (Cancel leading, Done trailing). Each is graded as its holder's form.

## Toasts, snackbars, and banners

- Bar, split by intent: a banner is persistent, stands at the top below the app bar, one at a time, with at most two text actions and never dismissal by × alone. A toast or snackbar carries one sentence and at most one action — Undo is the canonical case — shows for about four seconds when it carries no action, pauses on hover and focus, and is never the sole record of critical information.
- Variants: placement is contested — bottom-centre (Material and mobile practice) against the corner stack (desktop practice in the shadcn ecosystem).

## Progress and loading

- Bar: the indicator follows the wait — under ~200ms, none; from there to ~5s, a loading indicator; beyond, a progress indicator. A linear indicator stands on its container's edge, a circular one centred in its element; a determinate indicator fills 0–100% and must be accurate, switching from indeterminate when the work becomes measurable; one indicator per group. A skeleton mirrors the final layout's shape.
- Variants: published thresholds differ between the systems and the usability literature (the 1s/10s framing against the table above); the ordering — nothing, spinner, progress — is unanimous, and the ordering is the bar.

## Badges and status indicators

- Bar: the small form is a dot (about 6dp) meaning new, without a count; the large form is a pill at least 16dp high carrying at most four characters with the cap shown as 999+ (99+ is the common web variant), anchored at the upper-trailing corner inside the host icon's bounding box, in the error/red default. A presence dot on an avatar sits at the bottom-trailing by contrast. Status is never carried by colour alone — a dot stands with text.
- Economy: badges divide by role. An attention badge (new, count, unread) marks an exception against the surface's declared normal state: it stands only while the exception stands and clears when the exception is read or resolved; an attention badge standing on the normal state, or on the majority of its population, is a finding. A status badge is a classification, not an exception signal: it is a finding when it duplicates the surface's context or another field on the same row, or when it distinguishes no decision the reader of that surface takes. The report states each badge population's coverage share as the measure. A status badge standing on the population's declared default state is a presumptive finding, rebutted on the surface's record by naming the scanning, filtering, or action need it serves.

## Sliders and steppers

- Bar: the active track runs from the minimum to the thumb, the effect is immediate, and the value shows in a bubble while dragging or in a linked typeable field beside the control; a range carries two thumbs. The spinbutton contract (typed value, step keys) governs numeric entry.
- Variants: the thumb's shape is contested — round in native and classic practice against the source system's newer vertical-pill form. Steppers split by intent: stacked ▲▼ trailing in native and enterprise forms, −/+ bookends in commerce quantity controls; the control disables at its limits.

## Navigation forms and the professional shell

- Bar: the container follows width, not product — on a phone, a bottom bar of three to five destinations with icon and label; on a tablet, a left rail; on desktop and web, a left sidebar carrying the same destinations in the same order. The destinations, order, and glyphs barely change across the factors; only the container moves.
- The professional shell is a category form: left tool or object strip, centre canvas, right properties inspector, top header or ribbon, bottom status or panel. Figma, Photoshop, Blender, Unity, AutoCAD, and VS Code hold it; a professional tool graded against consumer-app shell patterns is graded against the wrong category, and the category's form is the bar for its surfaces.

## Layout allocation

- Bar: utility panes — explorers, trees, layer lists, inspectors, navigation — take a fixed or capped absolute width, and the primary surface is the only flexible region, taking all of the remainder. No mainstream product defaults a utility pane to an equal or majority share against its primary surface; an even split between a utility pane and the primary surface fails on this bar. Equal splits are the peer form: editor groups and peer views split evenly, and that is their bar instead.
- Dimensions: expanded utility panes stand at 240–320px wherever vendors state them (WinUI's pane at 320, Carbon's shell panel fixed at 256 and not user-resizable, Material's nav region at 256), rails at 48–80; the share this makes — roughly a fifth of a typical window — is an emergent result of absolute caps, not a proportional rule. Apple's split view is the proportional holder (a third to the list, two thirds to detail, an even split permitted); Salesforce's console templates are the fixed-proportion counter-example (50% main, 25% per sidebar, non-adaptive).
- Narrowing and defaults: at narrowing widths the panes yield in order — expanded, then icon rail, then overlay or sheet, then hidden — and the primary surface is protected last, in some products by an explicit minimum. First-open defaults are the holders' stated widths; several professional tools (Unity, Photoshop, Blender, AutoCAD, JetBrains) publish no pane widths, and those cells stand unpublished rather than filled.

## Control selection and placement

- Selection price: every control stands as a named kit member and variant, and the surface's design record prices the selection where a neighbouring member or variant could have served: the member chosen, the neighbour refused, and the ground (act rank, density of the host surface, state carried). A control wearing a member named for another surface is unpriced by construction. A control's placement prices its scope: an act standing outside the standing or surface it governs carries its scope on its face or stands as a finding. Census: sample the surface's controls; each stands priced, or the surface fails on the unpriced count.
- The road not taken: where an element fits no existing variant, the record prices why no new variant was created (the law that prices variant creation: the kit's variant discipline and its divergence cost) and why inline form or one-off classes are not the workaround (what they break: the class census, stylesheet coverage, and every measure that reads classes). An element standing on inline styles or ad hoc classes without that price stated is the sharpest form of the unpriced class.

## Print form

- Bar: a surface whose acts produce paper (a print standing, a print act on any surface) is graded in its print rendering as its own surface. The print rendering carries the document and nothing of the app: no navigation, no standings bar, no controls, no status chips. One print act yields one document unless the surface declares a set. Page breaks fall at the document's own joints: a table's header repeats, a record never slices. A column or field empty across the document does not print. The produced-document standard (a document a stranger can act on without the app) governs the output entire.

## Motion

- Bar: a product declares its motion as tokens in its instance file: duration steps and easing curves, or a declared restraint (all transitions instant, stated as a decision with its ground). The seed systems declare motion as a scale (Carbon's duration steps and named easings; Material's motion system), so an undeclared value is unpriced by construction. A declared instant is a legitimate election; the defect class is the undeclared value, read by the transition census leg.

## Type scale

- Bar: a product declares its type scale as named steps in its instance file, size and leading per step. Absent a declaration, the seed systems' discipline is the bar: named steps only (Material's and Carbon's scales both run size and leading per named step), a fractional size is never a step, and leading is declared per step, so an undeclared size or a default leading convicts on that ground. The type floor leg prices the bottom of the scale; the type spread leg prices the whole of it.

## Constrained compositions

- Bar: content stands at a capped measure inside its canvas — a content column, a partition, or a card set narrower than the surface carrying it, the cap following the surface's job (a reading measure for text, a form measure for inputs and singleton controls, the shell's allocation for panes). The constraining forms are the compositor's vocabulary: partitions dividing the canvas into named regions, cards containing a singleton control or one record's form, grouped sections dividing a long stack into headed parts. A component is never widened to fill its canvas: the composition constrains, and the component keeps its own form inside the constraint.
- Variants: full-bleed is the declared form for the surface classes whose job is the full width — media, maps, canvases, data grids built to span — declared per surface class, never the default a surface falls into for want of a measure. The long axis composes the same way: a tall surface is grouped sections down its height, not one undivided column standing under a workspace.
- Defaults: absent a declared measure, the surface is uncomposed, and the census prices it as uncomposed rather than inferring a measure from its widest element.

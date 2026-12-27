# Harsh UI Critic — reference: buttons and button-like components

The reference corpus carries the converged forms a run judges against, so references are loaded, not improvised. This module carries buttons and button-like components, grouped by intent. Each entry states the bar (the converged form), the variants (departures a run accepts, with their holders), dimensions and defaults where sources state them, and the evidence. Source: the button convergence research report in the spec's research archive; forms are primary-grade from the design systems' own documentation, individual numbers secondary-grade where the report flags them.

## Primary and confirm actions

- Bar: exactly one filled, brand-colour, highest-contrast button per view, labelled with a verb or verb phrase naming the act (Save, Confirm, Done, Continue), 1–3 words, no period. A second filled primary in the same view fails. States: hover, pressed, visible focus, disabled desaturated, loading with the label retained.
- Variants: geometry splits by platform — Material's pill at 40dp, Carbon's square corners with the primary left-aligned ahead of secondary, small-radius rectangles elsewhere; casing splits (sentence case in most systems, title-style in Apple's). Icons are optional, leading everywhere except Carbon, where they trail.
- Evidence: the one-primary rule is stated by Material, Fluent, Carbon, Primer, Atlassian, Polaris, GOV.UK, and USWDS alike.

## Secondary, cancel, and dismiss

- Bar: the paired partner at lower emphasis (outlined, tonal, neutral, or subtle), never competing with the primary; the cancelling act is labelled literally "Cancel."
- Variants: the pair's order is platform-split and is never a finding — the primary comes first in the Windows convention and last in Apple's; a run grades against the commissioning platform's order where one is declared, and records the axis as variant otherwise.

## Destructive actions

- Bar: red carries the act, and the label repeats the destructive verb. Where destruction is the confirmed main act, the button is filled red; where it is incidental, red text, outlined, or ghost. A confirmation gate stands only where the act is irreversible; where Undo exists, it replaces the gate. Colour alone never carries the meaning.
- Variants: Apple is the named outlier — red text rather than fill, and no destructive styling where the user deliberately chose the act. Carbon forbids icon-only danger buttons entire: the label must carry it.
- The armed state: an in-place confirmation form stands beside the gate — the first press arms the button, the second fires. The arm is a state of the button, never a variant: a kit that maps arming silently onto its danger variant fails on that ground. The armed face changes its label to the confirm form repeating the destructive verb (colour alone never carries the arm, by the bar above). The arm lapses — on a timeout, on blur, or on any other act — and a button that stays armed is a defect. The arm replaces the gate rather than preceding it: an act that arms and then opens a confirmation dialog carries two gates and fails. Where Undo exists, it still replaces both forms.

## Navigation styled as a button

- Bar: navigation is a link, whatever it wears — a navigational control styled as a button stands on a link element with a real destination. A button element performing navigation, or a link performing an act, fails on semantics regardless of appearance.

## Icon-only actions

- Bar: the smallest button in the system — transparent or ghost at rest, one uniform cell form across any row it stands in, a 44–48 target carrying a 20–24 glyph, with a tooltip on hover or focus describing the action and an accessible name in verb-and-object form. Toggle icon buttons show state by the filled/outlined swap of the same glyph.
- The glyph rule: icon-only is admissible only for a near-universal glyph (home, search, print, cart, close ×, menu ≡ in its place) or a glyph the product's daily users have learned, in a dense toolbar or row in that glyph's home context. Any other glyph stands labelled or fails. The share glyph is contested (Apple's box-and-arrow against the connected-dots form) and is graded as a variant, never a bar.
- Icon scale: a system's glyphs render at a declared scale — a small closed set of named sizes, each size bound to a role (inline, control, display) — and no glyph renders off the set. The holders' scales are recorded, not averaged: Carbon ships 16/20/24/32, Material's grid runs 18/24/36/48. Absent an instance declaration, the corpus's scale is 16/20/24 for inline and control glyphs, with display sizes named individually past 24; an instance that declares its own scale replaces it entire. The measurement leg grades against the declared scale, the instance's first, the corpus's otherwise — a census never stands without a scale to grade against.

## Toggles and switches

- Bar: a pill track with a sliding knob that takes effect immediately. A control whose effect waits for a Save is a checkbox, never a switch — this is a bar, not a variant. Toggle buttons show their state by pressed fill.

## Menu, dropdown, and split-button triggers

- Bar: the label carries a trailing chevron-down that flips or rotates when open. A split button is one joined shape — the leading action segment and a narrow trailing chevron segment — and the main action is never repeated inside its own menu.

## Floating action buttons

- Platform-bound: the FAB is Material's form — one per screen, bottom-trailing, carrying + or the create/edit glyph, or a 1–2-word label in its extended form. Apple, Fluent, and GOV.UK ship no equivalent; its presence or absence is graded against the commissioning platform, never as a universal bar or a universal defect.

## Chips and filter tags

- Bar: small pills in a horizontal set, noun labels (the family's legitimate exception to verb-first), selected shown by fill or tint with a leading check, and a removable input chip carrying a trailing ×. Labels are at most 20 characters — the bound the source system states as its rule, not a holder's approximation. A set carries at most 8 chips; past that count the options take a list, a select, or a grouped control, and a set that scrolls to fit is over the bar by construction.
- Variants: the family splits by act, and the split is the bar's substance — a filter chip narrows the set in place, an input chip is a removable token of an entered or applied value, a tag is a static label that categorises and never acts, a badge is a status or count and never acts. Chips never navigate: destinations take the navigation components (bar, rail, list, tabs), and a single offered action takes a button, never a suggestion or assist chip.

## Steppers and quantity controls

- Bar: [ − ] value [ + ] in that order, the signs as glyphs or ▲▼ in the vertical form, used only for small deviations from a common value. A stepper offered for large or open-ended quantities fails the intent.

## Text and low-emphasis buttons

- Bar: no fill and no border at rest, a coloured label, emphasis arriving on hover. The family's names are a long tail across systems (text, ghost, plain, subtle, transparent) and the name is never the finding; the rest state is.

## Buttons in cards, lists, and rows

- Bar: the row's actions demote one tier from the surface's own — small, ghost, or icon form — with the primary row actions inline and the remainder in one overflow (⋮ or ⋯ by platform). Density shrinks in rows; the hierarchy does not change.

## Segmented controls

- Bar: a joined strip of equal segments, noun labels, exactly one selected and visibly so, five to seven segments at most. A segmented control selects a view or a filter; it is not a tab bar and not a switchboard for unrelated acts.

## Close ×

- Bar: the × glyph, icon-only, at the top-trailing corner of the dialog, sheet, banner, or chip it closes, with the accessible name for its act (Close, Dismiss, Remove). Close is distinct from Cancel and from Delete: × on a chip removes the token, it does not destroy the thing.

## Back and forward

- Bar: back stands at the leading edge — a chevron, often with the previous view's title or "Back" (Apple's form), or the ← arrow icon-only in the top bar (Android's form); the trailing-edge › on a row is a drill-in indicator, not a button.

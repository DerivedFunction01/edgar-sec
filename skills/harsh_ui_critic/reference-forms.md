# Harsh UI Critic — reference: form controls

The reference corpus carries the converged forms a run judges against, so references are loaded, not improvised. This module carries the form controls: text inputs, selects and menus, selection controls, and tabs. Each entry states the bar, the variants with their holders, dimensions and defaults where sources state them, and the evidence. Source: the primitive-families convergence research report in the spec's research archive; forms are primary-grade, individual Material numbers secondary-grade where the report flags them.

## Text inputs and fields

- Bar: a persistent visible label — never the placeholder standing as the label — with helper text below the field, and an error replacing the helper, marked by border and icon as well as text. A field whose label vanishes when it fills fails.
- Variants: the label's position splits — above the field (GOV.UK, Carbon, Fluent, shadcn) against floating inside it (Material only). GOV.UK places hint and error between the label and the input; that arrangement is its holder's form, not an error.
- Search fields are their own intent: leading magnifier, and a trailing clear × when the field holds text. Password fields mask, with a trailing reveal control.

## Selects and menus

- Bar: the select trigger wears the text field's form with a trailing chevron. Inside a menu, selection is marked by a leading check with every item indented to make room for it; the trailing slot carries only a shortcut or a submenu ›; groups are divided and headed; a menu contains no form controls.
- Variants: native and custom selects both ship — component libraries ship both and neither has won; a run grades the behaviour (keyboard, type-ahead, dismissal), not the implementation choice.

## Selection controls

- Bar: the checkbox is a square carrying a check, and its partly-checked parent state is a dash — the indeterminate form is converged across Material, Fluent, and the Radix primitives. The radio is a circle carrying a dot. Labels trail the control. A switch is a pill (52×32dp in the source system, its thumb growing 16→24dp when on) with immediate effect; a setting that waits for Save is a checkbox.
- Defaults: a switch's label is set by row layout, the family's one arrangement exception; group defaults are the dataset's, not the control's.

## Tabs

- Bar: an in-page row on top of its content with exactly one active tab, the active marked by an underline indicator (3dp for primary tabs in the source system, container 48dp, icon 24dp where icons stand).
- Variants: the pill-track form (shadcn's default list, Apple's segmented form) is a holder variant. Apple's bottom tab bar is navigation, not tabs — a different intent with its own bar (few destinations, no overflow into More). Overflow of a tab row is by scrolling the row.

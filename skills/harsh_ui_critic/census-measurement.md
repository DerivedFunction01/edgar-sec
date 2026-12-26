# Harsh UI Critic — census: measurement

Census modules carry the polish census legs by family, under the shared core in `SKILL.md`. This module carries the measured legs: the defect classes a run convicts by counting, not by an eye happening to land on them. Each leg states what is counted, from what, and the bar the count is judged against. Counts are taken from the rendered face at the contract's widths, from computed styles and the accessibility tree; source counts stand in only where rendering is unavailable, and the report names which basis each count stands on and the machine that produced it.

- Zero-skip: every leg in this module runs on every Review run and every standing-face census over a face in scope. A leg that cannot run is recorded unexercised with its blocker named, never skipped silently and never absorbed into a neighbouring leg's verdict; an unexercised measured leg caps the verdict the same way an unrun cell does.

- Census leg — component-class divergence: for each component role the face uses (button, chip, pagination control, tab, filter control, navigation item, badge), count the distinct visual classes in use across the face, per state family. Bar: one class per role per state family, plus the variants the reference corpus declares for that role. Every class past the bar is a counted divergence, filed as one finding per role with its full occurrence list.

- Census leg — icon-size spread: count the distinct rendered icon sizes across the face. Bar: the declared icon scale only (the corpus's scale, or the instance's where it declares one). Every off-scale size is a counted defect with its locations; a face rendering icons at a dozen ad hoc sizes fails by the count, not by impression.

- Census leg — type floor: count text elements rendered below the floor size. The floor is the size the corpus or the instance declares; absent a declaration it is 11px. Bar: zero elements below the floor outside exceptions the instance declares by name (a declared legal or identifier microcopy class). The count names each offender's size, surface, and role.

- Census leg — control-height parity: within each form, toolbar, and filter family, measure the rendered heights of the family's inputs, selects, and buttons. Bar: one height per family per density. Every deviating control is a counted defect; a select standing taller than its sibling inputs fails by measurement.

- Census leg — accessible naming: count interactive elements whose only accessible name is a placeholder, and icon-only controls carrying no accessible name at all. Bar: zero of each. A placeholder is a hint, never a name; the count is taken from the accessibility tree the run already inspects.

- Census leg — repeated-control patterns: for each repeated-control role (pagination, subnavigation, tabs, filters), count the distinct interaction patterns in use across the face. Bar: one pattern per role. A second pagination pattern on a sibling surface is a divergence defect by count, however polished each instance looks alone; this is the measured form of the cross-surface consistency leg, and the two legs' findings merge into one class entry.

- Census leg — separation: count rendered values that concatenate two or more data items into one text node with no structural separation (an identifier fused to a name, a title fused to its summary, a status fused to its label), including items that break mid-word under width pressure because the node cannot wrap at a boundary. Bar: zero. Separation is structural, never a character: the count is of fused nodes, and each is filed with its surface and the items it fuses.

- Census leg — edge-spread rows: count rows that spread two items to opposite edges of the full content width. Bar: every such row traces to a layout pattern the corpus declares for that surface class; the undeclared count is the finding. A row whose spread exists only to fill dead space is undeclared by definition.

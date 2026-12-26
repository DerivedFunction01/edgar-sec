# Build workflows

Step detail for the ppt_design skill. `SKILL.md` holds the rules that bind every build; this file holds the PPTX and HTML build procedures.

## Build workflow for PPTX

- Build new decks as structured decks, by one of two routes. Both routes define the theme first and hold the written package to the same compatibility constraints and QA gates; they differ in machinery, not in what a finished deck must satisfy.

- Route A — PptxGenJS (npm). Define one layout per slide frame, fill slides by placeholder name, and apply the theme after writing the file, so the deck restyles in one place and edits cleanly in PowerPoint. Name title shapes with the library's objectName option so the written file carries resolvable titles: the library's documented name option is ignored, and a deck whose titles do not resolve leaves the validator's title legs unrun. This route fits decks that need native editable charts today, and decks whose build already lives in JavaScript.

- Route B — the bundled stdlib builder, the `pptx_stdlib/` package beside this file. Its core authors the OPC package and PresentationML parts directly on the Python standard library alone — no npm or pip install, nothing vendored — so it fits offline or gated environments, JSON-native build pipelines, and decks built by appending slides over time. The input is a JSON spec (deck fields, a token theme, slides with exhibit types); a deck authored in YAML reaches it through the package's conversion adapter, which is the one place PyYAML appears. Every other external dependency is likewise a separate, optional adapter with its dependency and degradation rule declared in one place: `svg_raster` (ffmpeg/librsvg for SVG raster fallbacks; without it, a pre-rasterized PNG beside the SVG is used, or the diagram builds picture-less and its fallback leg is not run), `render_qa` (soffice + pdftocairo for rendered QA; without it, the visual gate reports unverified), and `yaml_convert` (without it, existing JSON specs still build). Drive it through the thin wrapper, `pptx_stdlib/wrapper/pptxstdlib.py`, whose verbs hold no building logic: `build`, `add-slide` (appended through the core package editor — new slide and notes parts, rels, content-type overrides, and a slide-id entry in schema order), `convert`, `render`, `validate` and `repair-check` (both delegate to this skill's scripts), and `coverage`. The route's coverage is a stated surface, not an implication: `COVERAGE.md` beside this file classes every use case the skill describes as core-supported, adapter-supported, deferred-complex, or out-of-scope. Deferred-complex items — native editable charts, connector/ISO 5807 diagram authoring, small multiples, multiple masters/layouts, slide delete/reorder, template filling and restyle of an existing deck, MOV, audio — report loudly at build time (a spec requesting one raises a deferred error naming its extension seam); they are never silently approximated. A deck that needs a deferred form takes Route A or another route until the form lands through its seam.

- Hold the written package, whichever route writes it, to the PowerPoint compatibility constraints. Lenient parsers accept forms PowerPoint's loader repairs, and a repair prompt on the delivery surface is a build defect, not a viewer quirk. The constraints: one theme part per master, so a slide master and a notes master never resolve to the same theme part. Content types declare only parts the package contains. In presentation.xml the master id lists precede the slide id list, in the schema's sequence. A text paragraph carries its properties element once, as its first child. Enumeration values are the schema's own, preset geometry names included. The package takes the corpus form: the content types part first, no directory entries, media parts stored and the rest deflated, no content-type default whose extension no part uses, and a thumbnail part present. Cure every violation in the generator as a post-write pass, never by hand-editing the packed output. Where a deck arrives from a generator that cannot cure at source, run the repair script bundled with this skill at repair_pptx.py, which cures the same class in Python and reports each cure it makes. The validator's file gate carries these checks as blockers.

- Build the deck in fonts that travel. A face with a metric-compatible substitute (Arial by Liberation Sans, Calibri by Carlito, Cambria by Caladea, Times New Roman by Liberation Serif) keeps its line breaks in a renderer that lacks the true face, and a face with no metric-compatible substitute (Arial Black is the standing example) keeps its layout only where the true face is installed.

- Set the layout before adding slides. Use 13.33 by 7.5 in wide (LAYOUT_WIDE on Route A; the `deck.slide_size_in` spec field on Route B) unless the user asks for 4 by 3, and remember that coordinates past the canvas edge are written silently and simply fall off the slide.

- Write colors as six-digit hex with no hash and no alpha baked in. Use the transparency and opacity options for translucency, each on the element type it supports.

- On the PptxGenJS route: build a fresh options object for every add call. PptxGenJS mutates option objects in place, so a shared shadow or style object corrupts later shapes.

- On the PptxGenJS route: keep shadow offsets at zero or above, use charSpacing rather than letterSpacing, and create one PptxGenJS instance per output file.

- On the PptxGenJS route: set bullet to true on list items with breakLine on every item except the last, and never type a literal bullet character. Set margin to zero on any text box that must align with a shape or a rule.

- Set line spacing and text insets explicitly on every text frame. Automatic line spacing is computed from font metric tables that renderers read differently, and a default inset is each renderer's own, so a setting left unset is a setting each surface chooses for itself.

- Never let autofit carry a fit. Autofit stores a shrink ratio that each renderer recalculates against its own metrics, so a box that fits by autofit in one renderer sits at a different size in another, and no renderer reports the difference as overflow. Fit is proven by measure at the set size, with autofit off.

- Put footer text, page numbers, and logos on the layout, never repeated on individual slides. Put speaker notes in the route's notes mechanism (addNotes on Route A; the spec's notes text under the deck's `notes_mode` on Route B), never in a text box on the slide.

- Keep charts native so they stay editable (addChart on Route A), and style them from the deck palette with titles, data labels, and quiet axes. Render a chart as an image only when PowerPoint has no native form for it, such as a Sankey or a network diagram. Native charts are deferred-complex on Route B (see the coverage rule above): a deck that needs one takes Route A.

- Build custom diagrams as SVG, rasterize them at 256 px or larger on the long edge, and insert them as images with the full data URI prefix on Route A, or as a media part carrying the SVG with its PNG fallback on Route B. Keep the SVG source beside the build script so the diagram stays editable.

- Validate the written file before visual QA with the validator bundled with this skill at validate_pptx.py beside this file. It runs on the Python standard library alone, opens the deck as the zip of XML parts it is, and checks the rules the file itself decides, driven by a JSON contract that carries the deck's theme fonts, palette, size range, density profile, notes mode, and plan titles where the build has them. Fix every fault it reports in the generator rather than by hand-editing the packed XML. Its verdict covers the file legs only and never stands in for a fit judgement, which belongs to the rendered gates.

- Fill a supplied template by a different route. Render thumbnails of the template first, map each content section to a suitable layout, vary the layouts instead of forcing every section onto one title-and-bullets slide, and delete any unused template group whole, image and text together. Template filling is deferred-complex on Route B; a template deck takes this route until it lands.

- Edit template XML with a namespace-safe parser such as defusedxml. Do all structural work, adding, deleting, and reordering slides, before editing any slide content.

- Repair a built package with the bundled repair_pptx.py when the generator cannot cure the PowerPoint strictness class at source; decks built under this skill cure these in the generator instead. The script's XML edits are text-level and confined to the convicted constructs, so untouched parts stay byte-identical. It cures: theme sharing (two masters resolving to the same theme part; PowerPoint binds one theme per master and clones the theme on save, flagging the file for repair, so the later master gets a cloned theme part); a dangling override (a [Content_Types].xml Override naming a part the package does not contain; generators that emit one slideMaster override per slide are the standing source); master list order (in ppt/presentation.xml the notes and handout master id lists written after the slide id list, against the schema sequence); a repeated pPr (a text paragraph carrying a second <a:pPr>, which the schema allows only as the first child); duplicate ids (a cNvPr id repeated inside one part); unused defaults (a content-type Default whose extension no part in the package uses); and package form (directory entries dropped, [Content_Types].xml written first and _rels/.rels second, media parts stored and every other part deflated). Its argument surface parses through the unified argv contract (pipeline/platform/argv.py), loaded by location from the script's repo root, its one repo dependency: --check is a boolean (a value form such as --check=x refuses), -o/--output takes its value in the space or equals form, and an unknown or malformed token is a usage refusal (exit 2), never a silent drop or a traceback.

## Build workflow for HTML decks

- Build the deck as one self-contained HTML file with inline CSS and JavaScript. Use no build step and no framework, so the file opens anywhere and archives cleanly.

- Author every slide on a fixed 1920 by 1080 stage and scale the stage uniformly to the viewport. Require every slide to fit the viewport exactly, with no internal scrolling on any slide.

- Define the chosen style once as CSS custom properties for its palette, typefaces, scale, and rule weights. Let every slide consume those properties and nothing else.

- Load web fonts with a system fallback chain that ends in the style's PPTX-safe fallback, so the deck degrades gracefully offline and prints predictably.

- Add keyboard navigation, a slide counter, and a print stylesheet that emits one slide per page. Keep animation minimal and purposeful, and disable it in print.

- Build charts as inline SVG styled from the custom properties, with direct labels. Never drop in a chart library with its own default palette.

- Convert an existing PPTX by extracting its text and images first, showing the user the extracted content for confirmation, then rebuilding it in the chosen style rather than copying its old styling.

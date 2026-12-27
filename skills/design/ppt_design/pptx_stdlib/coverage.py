"""Coverage registry: what this package supports, defers, or excludes.
The wrapper's `coverage` verb prints this registry; COVERAGE.md is its rendered form.
Deferred-complex is a spec class, not a residual bucket: each entry names its criterion and extension seam. Stdlib only.
"""

CLASSES = ("core-supported", "adapter-supported", "deferred-complex",
           "out-of-scope")

ENTRIES = [
    # SS2 platform, theme, structure
    ("2.1", "OPC package authoring (parts, rels, masters, themes, corpus form)", "core-supported", "core/package.py part inventory"),
    ("2.2", "PowerPoint repair class cured at source", "core-supported", "generator emits the cured form; repair_pptx.py --check is its check"),
    ("2.3", "Slide size as a spec field (wide default, 4:3 on request)", "core-supported", "deck.slide_size_in"),
    ("2.4", "Any roster style as a token theme", "core-supported", "theme spec: colors/fonts/sizes/layout switches; no style name in code"),
    ("2.5", "New roster style = new theme spec, no code change", "core-supported", "theme spec input"),
    ("2.6", "Brand-intake tokens and placed mark assets", "core-supported", "theme spec + picture assets; intake itself is agent work (4.13)"),
    ("2.7", "Standard / dense density profiles", "core-supported", "profile carried as spec data; enforcement is the density gate (4.9)"),
    ("2.8", "Notes modes none / cue / talk / script", "core-supported", "deck.notes_mode governs notes-part emission"),
    ("2.9", "Appendix slides, labelled and pointed to", "core-supported", "slide part field + pointers_text carried whole in the spec"),
    ("2.10", "Frame slides: title / section / quote / closing", "core-supported", "frame renderer over spec fields (kicker, title, support)"),
    ("2.11", "Content slides: title, subheader, bullets, support, source line, furniture", "core-supported", "content renderer; furniture strings are spec fields"),
    ("2.12", "Split pairs sharing a form", "core-supported", "two slides sharing layout/exhibit fields"),
    ("2.13", "Glossary / acronym table in the appendix", "core-supported", "native table exhibit on an appendix slide"),
    ("2.14", "References slide", "core-supported", "text/frame slide"),
    ("2.15", "Multiple masters / multiple slide layouts", "deferred-complex", "C1; seam: layout registry (layout name -> renderer + layout part set)"),
    ("2.16", "Reading/extracting a deck without changing it", "out-of-scope", "the documents skill's route"),
    # SS3 exhibits and diagrams
    ("3.1", "Typographic slide (no exhibit)", "core-supported", "absence of an exhibit field"),
    ("3.2", "Bare numbers / hero stat", "core-supported", "stat renderer"),
    ("3.3", "Native tables, incl. split-panel tables", "core-supported", "a:tbl renderer, theme-driven header"),
    ("3.4", "Labelled-box exhibits: flow, grid, cells, scale, formula, ladder, pyramid, statement, stack (basic form)", "core-supported", "generic box renderers; connector forms are 3.9"),
    ("3.5", "Contents / index exhibit with resolved references", "core-supported", "entries carry resolved labels"),
    ("3.6", "SVG diagram with PNG fallback + native labels", "core-supported", "pic() SVG route; rasterization is adapter-supported (svg_raster)"),
    ("3.7", "Standardised symbols reproduced exactly", "core-supported", "symbol_grid exhibit: registered artwork as picture assets"),
    ("3.8", "Photograph / single picture exhibit", "core-supported", "picture exhibit over the media registry"),
    ("3.9", "Connector diagrams: ISO 5807 shapes, decision exits, trees/matrices, containers", "deferred-complex", "C2; seam: renderer registry (drawn-SVG route covers these as artwork)"),
    ("3.10", "Small multiples", "deferred-complex", "via native charts (3.11); seam: chart renderer registry"),
    ("3.11", "Native editable charts (chart-types.md catalogue)", "deferred-complex", "C1+C5; seam: renderer registry, exhibit type 'chart' + form field; requesting one reports deferred"),
    ("3.12", "Dual-axis and 3D charts", "out-of-scope", "barred by the skill's own rules"),
    ("3.13", "Catalogue-excluded forms (ridgeline, horizon, circle packing, animated race)", "out-of-scope", "excluded by chart-types.md"),
    ("3.14", "Heatmap cell colour scales over a table", "deferred-complex", "C2; seam: table renderer per-cell fill field"),
    ("3.15", "Generated cartography", "deferred-complex", "C2 + external data; seam: adapter (authored SVG maps are core via 3.6)"),
    # SS3M media
    ("3M.1", "Still images: PNG / JPEG / GIF / BMP / TIFF", "core-supported", "media registry: part + image rel + content-type default"),
    ("3M.2", "SVG with PNG fallback", "core-supported", "asvg:svgBlip pairing in pic()"),
    ("3M.3", "EMF / WMF carriage", "core-supported", "media registry (image/x-emf, image/x-wmf); fidelity on non-PowerPoint renderers not claimed"),
    ("3M.4", "Embedded MP4 video with poster frame", "core-supported", "media + video rels, p14:media extension; poster required in the spec"),
    ("3M.5", "MOV and other video containers", "deferred-complex", "C4; seam: media registry admission per container"),
    ("3M.6", "Audio", "deferred-complex", "C1 (timing); seam: media registry + timing renderer"),
    # SS4 workflows and gates
    ("4.1", "Build a new deck from a spec", "core-supported", "wrapper build verb"),
    ("4.2", "Append a slide (add-slide)", "core-supported", "wrapper add-slide over the core package editor"),
    ("4.3", "Delete / reorder slides", "deferred-complex", "seam: package-editor operations over the same machinery"),
    ("4.4", "Fill a supplied template", "deferred-complex", "C3; seam: package editor + template adapter"),
    ("4.5", "Restyle an existing deck", "deferred-complex", "C3; seam as 4.4"),
    ("4.6", "PPTX -> HTML conversion", "out-of-scope", "the skill's HTML route is a separate build form"),
    ("4.7", "HTML decks", "out-of-scope", "this package is the PPTX route only"),
    ("4.8", "Content gate", "adapter-supported", "wrapper delegation to the skill's scripts; mapping is agent work"),
    ("4.9", "Density gate", "adapter-supported", "validator contract via wrapper validate"),
    ("4.10", "File gate (validate / repair-check)", "adapter-supported", "wrapper delegates to validate_pptx.py / repair_pptx.py; skill dir is a parameter"),
    ("4.11", "Visual gate (render + inspect)", "adapter-supported", "render_qa adapter (soffice + pdftocairo); inspection is agent work"),
    ("4.12", "Image pass (hunting, licences)", "out-of-scope", "agent work before the build; outputs enter as spec inputs"),
    ("4.13", "Brand intake research", "out-of-scope", "agent work; output is the theme spec"),
    ("4.14", "Planning discipline (titles, ghost deck, length, environment record)", "out-of-scope", "authoring method; the spec records its outputs"),
    ("4.15", "Slides-service delivery / hosting", "out-of-scope", "connectors, per the skill"),
    ("4.16", "YAML deck sources -> JSON spec", "adapter-supported", "yaml_convert adapter; theme and layout are inputs"),
    ("4.17", "Coverage reporting (this registry via the wrapper)", "core-supported", "wrapper coverage verb"),
]


def counts():
    out = {c: 0 for c in CLASSES}
    for _id, _name, cls, _seam in ENTRIES:
        out[cls] += 1
    return out


def render_markdown():
    lines = ["| ID | Use case | Class | Evidence / seam |",
             "|---|---|---|---|"]
    for eid, name, cls, seam in ENTRIES:
        lines.append("| %s | %s | %s | %s |" % (eid, name, cls, seam))
    return "\n".join(lines)

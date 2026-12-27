"""Adapters: every external dependency of the package, isolated.
The core imports nothing from this package and runs with no adapter
present; each adapter declares its dependency in a DEPENDENCY dict
(name, provides, degrades) and fails loudly when it is absent.
"""

ADAPTERS = {
    "yaml_convert": {
        "module": "pptx_stdlib.adapters.yaml_convert",
        "dependency": "PyYAML (pip: pyyaml) + ffmpeg via svg_raster for diagram PNGs",
        "provides": "One-time conversion of a deck repo's YAML content/theme "
                    "to the JSON spec the core consumes; copies media assets; "
                    "extracts the thumbnail from an existing build.",
        "degrades": "No conversion: hand-authored or previously converted JSON "
                    "specs still build with the core alone.",
    },
    "svg_raster": {
        "module": "pptx_stdlib.adapters.svg_raster",
        "dependency": "ffmpeg binary with librsvg decoder (environment tool)",
        "provides": "Rasterizes SVG diagrams to PNG fallbacks at build-input "
                    "time, so the core can pair each SVG picture with a PNG.",
        "degrades": "No rasterizer: the converter keeps any pre-rasterized PNG "
                    "supplied beside the SVG; a diagram with neither is built "
                    "without its picture (labels still render) and the "
                    "SVG-fallback validator leg reports not-run for it.",
    },
    "render_qa": {
        "module": "pptx_stdlib.adapters.render_qa",
        "dependency": "soffice (LibreOffice) + pdftocairo (poppler) binaries",
        "provides": "Rendered visual QA: PPTX -> PDF -> per-slide PNGs.",
        "degrades": "No renderer: the visual gate is unverified and must be "
                    "reported as such; file-gate validation still runs.",
    },
}

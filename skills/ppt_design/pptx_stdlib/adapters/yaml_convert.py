"""YAML -> JSON conversion adapter. Dependency: PyYAML.
Converts a YAML deck source into the JSON spec the core consumes; layout and theme are inputs, never assumptions (conversion-config keys: the convert verb's --help).
Source-vocabulary field names are normalised here ("signal" -> "level_panel"; exhibit "pictograms" -> "symbol_grid"; theme "signal_levels" -> "level_panels") so the core sees only the general schema.
Without PyYAML the adapter raises AdapterUnavailable; previously converted JSON still builds.
"""

import json
import re
import shutil
import zipfile
from pathlib import Path

DEPENDENCY = {
    "name": "PyYAML (pip: pyyaml)",
    "provides": "one-time YAML deck/theme -> JSON spec conversion",
    "degrades": "no conversion; existing JSON specs still build",
}


class AdapterUnavailable(RuntimeError):
    pass


def _load_yaml():
    try:
        import yaml
    except ImportError as exc:
        raise AdapterUnavailable(
            "yaml_convert: PyYAML not installed; cannot convert YAML deck "
            "sources. Install pyyaml or supply the deck spec as JSON.") from exc
    return yaml


def _resolve_refs(obj, labels):
    if isinstance(obj, str):
        return re.sub(r"\{(\w+)\}", lambda m: labels.get(m.group(1), m.group(0)), obj)
    if isinstance(obj, list):
        return [_resolve_refs(v, labels) for v in obj]
    if isinstance(obj, dict):
        return {k: _resolve_refs(v, labels) for k, v in obj.items()}
    return obj


def _viewbox(svg_path):
    m = re.search(rb'viewBox="([\d.\s-]+)"', Path(svg_path).read_bytes())
    if not m:
        return None
    parts = [float(x) for x in m.group(1).split()]
    return [parts[2], parts[3]]


def convert(deck_repo, out_dir, existing_pptx=None, config=None):
    yaml = _load_yaml()
    cfg = dict(config or {})
    if not cfg.get("theme_file"):
        raise AdapterUnavailable(
            "yaml_convert: no theme_file in the conversion config; the "
            "theme a deck builds in is a build input, not a default. "
            "Pass --theme <path-in-repo> or set theme_file in --config.")
    repo = Path(deck_repo)
    out = Path(out_dir)
    (out / "assets" / "diagrams").mkdir(parents=True, exist_ok=True)
    deck_doc = yaml.safe_load(
        (repo / cfg.get("deck_file", "content/deck.yaml")).read_text(encoding="utf-8"))
    theme = yaml.safe_load(
        (repo / cfg["theme_file"]).read_text(encoding="utf-8"))
    # Source-schema normalisation (see module docstring).
    if "signal_levels" in theme:
        theme["level_panels"] = theme.pop("signal_levels")
    deck_meta = dict(deck_doc[cfg.get("deck_key", "deck")])
    deck_meta.update(cfg.get("deck_extra", {}))
    main = deck_doc[cfg.get("slides_key", "slides")]
    appendix = deck_doc.get(cfg.get("appendix_key", "appendix"), [])
    slides = []
    for part_name, group in (("main", main), ("appendix", appendix)):
        for slide in group:
            slide = dict(slide)
            slide.setdefault("part", part_name)
            slides.append(slide)
    labels = {s["id"]: s["label"] for s in slides}
    slides = _resolve_refs(slides, labels)
    pointer_template = cfg.get("pointer_template")
    for slide in slides:
        if "signal" in slide:
            slide["level_panel"] = slide.pop("signal")
        if slide.get("pointers"):
            resolved = [labels.get(p, p) for p in slide["pointers"]]
            slide["pointers"] = resolved
            if pointer_template:
                slide["pointers_text"] = pointer_template.format(
                    labels=" · ".join(resolved))
        ex = slide.get("exhibit") or {}
        if ex.get("type") == "pictograms":
            ex["type"] = "symbol_grid"
    raster_report = {}
    try:
        from . import svg_raster
        raster_ok = svg_raster.available()
    except Exception:
        raster_ok = False
    diagrams_dir = cfg.get("diagrams_dir", "content/diagrams")
    for slide in slides:
        ex = slide.get("exhibit") or {}
        if ex.get("type") == "contents":
            for entry in ex.get("entries", []):
                entry["ref_label"] = labels.get(entry.get("ref_slide", ""), "")
        if ex.get("type") == "diagram":
            name = ex["diagram"]
            src = repo / diagrams_dir / ("%s.svg" % name)
            dst = out / "assets" / "diagrams" / ("%s.svg" % name)
            # Diagram SVGs are templates: {{token}} placeholders take the theme
            # colours (every declared colour role), and the root gets explicit
            # pixel dimensions at 2x viewBox so rasterizers honour the aspect.
            raw = src.read_text(encoding="utf-8")
            for tok, val in theme.get("colors", {}).items():
                if val:
                    raw = raw.replace("{{%s}}" % tok, "#" + val)
            vb = _viewbox(src)
            if vb:
                ex["viewbox"] = vb
                raw = re.sub(r"<svg\b([^>]*)>",
                             lambda m: '<svg%s width="%d" height="%d">' % (
                                 re.sub(r'\s(?:width|height)="[^"]*"', "", m.group(1)),
                                 int(vb[0] * 2), int(vb[1] * 2)),
                             raw, count=1)
            dst.write_text(raw, encoding="utf-8")
            png = out / "assets" / "diagrams" / ("%s.png" % name)
            if raster_ok:
                from . import svg_raster
                try:
                    svg_raster.rasterize(dst, png)
                    raster_report[name] = "ffmpeg"
                    continue
                except Exception as exc:  # adapter failed loudly; degrade per rule
                    raster_report[name] = "failed: %s" % exc
            raster_report[name] = "no rasterizer; picture omitted" if not png.exists() \
                else "pre-rasterized PNG"
        if ex.get("type") == "symbol_grid":
            for item in ex.get("items", []):
                src = repo / item["image"]
                if src.exists():
                    shutil.copyfile(src, out / "assets" / src.name)
    spec = {"deck": deck_meta, "theme": theme, "slides": slides}
    spec_path = out / "deck.json"
    spec_path.write_text(json.dumps(spec, indent=1, ensure_ascii=False), encoding="utf-8")
    thumb = None
    if existing_pptx and Path(existing_pptx).exists():
        with zipfile.ZipFile(existing_pptx) as zf:
            if "docProps/thumbnail.jpeg" in zf.namelist():
                thumb = out / "thumbnail.jpeg"
                thumb.write_bytes(zf.read("docProps/thumbnail.jpeg"))
    return {"spec": str(spec_path), "slides": len(slides),
            "theme": cfg["theme_file"],
            "raster": raster_report, "thumbnail": str(thumb) if thumb else None}

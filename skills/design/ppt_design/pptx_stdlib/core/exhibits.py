"""Exhibit renderers for pptx_stdlib: one spec exhibit to shapes.

Deferred exhibit types raise DeferredFeatureError naming the
extension seam (COVERAGE.md).
"""

from pathlib import Path

from .slide import STILL_MEDIA, VIDEO_MEDIA, _para, _run

# Exhibit types deferred by ruling (COVERAGE.md): each maps
# to its extension seam. Requesting one is a loud deferred report.
DEFERRED_EXHIBITS = {
    "chart": "renderer registry: one native-chart renderer per form family",
    "smartart": "renderer registry: SmartArt (dgm) part renderer",
    "animation": "renderer registry: timing/animation renderer",
    "heatmap": "table renderer: per-cell fill field + scale derivation",
    "map": "adapter: generated cartography (authored SVG maps use type 'diagram')",
    "audio": "media registry + timing renderer (narration semantics)",
    "video_file": "media registry: non-MP4 containers are admitted per container",
}


class DeferredFeatureError(RuntimeError):
    """A spec requested a feature classed deferred-complex."""

    def __init__(self, feature, seam):
        super().__init__(
            "deferred-complex: %s is not implemented in this package; "
            "extension seam: %s" % (feature, seam))
        self.feature = feature
        self.seam = seam


def _items_from(ex):
    """Flatten an exhibit's text-bearing items to (head, body) pairs."""
    t = ex.get("type")
    items = []
    if t == "flow":
        for group in ex.get("groups", []):
            items.append((group.get("label", ""), ""))
            for n in group.get("nodes", []):
                items.append((n.get("label", ""), n.get("sub", "")))
        for n in ex.get("nodes", []):
            items.append((n.get("label", ""), n.get("sub", "")))
        if ex.get("exit_node"):
            items.append((ex["exit_node"].get("label", ""), ex["exit_node"].get("sub", "")))
    elif t in ("grid", "cells"):
        for c in ex.get("cells", []):
            body = " ".join(c.get("lines", []) or ([c["band"]] if c.get("band") else []))
            items.append((c.get("title", ""), body))
    elif t == "statement":
        for p in ex.get("parts", []):
            items.append((p.get("label", ""), p.get("text", "")))
        if ex.get("lines_label"):
            items.append((ex["lines_label"], ""))
        for line in ex.get("lines", []):
            items.append(("", line))
    elif t == "scale":
        for m in ex.get("markers", []):
            items.append((m.get("label", ""), m.get("sub", "")))
    elif t == "formula":
        items.append((ex.get("lhs", ""), ex.get("lhs_name", "")))
        for term in ex.get("terms", []):
            items.append((term.get("sym", ""),
                          " ".join(x for x in [term.get("name", ""), term.get("note", "")] if x)))
    elif t == "ladder":
        for r in ex.get("rungs", []):
            items.append((r.get("label", ""), r.get("text", "")))
    elif t == "pyramid":
        for b in ex.get("bands", []):
            items.append((b.get("label", ""), b.get("text", "")))
    elif t == "stat":
        for key in ("hero", "secondary"):
            if ex.get(key):
                items.append((ex[key].get("value", ""), ex[key].get("label", "")))
    return items


def _boxes(s, items, x, y, w, h, cols, theme, head_size=13, body_size=11.5):
    if not items:
        return
    rows = (len(items) + cols - 1) // cols
    gap = 0.18
    bw = (w - gap * (cols - 1)) / cols
    bh = (h - gap * (rows - 1)) / rows
    C = theme["colors"]
    for i, (head, body) in enumerate(items):
        bx = x + (i % cols) * (bw + gap)
        by = y + (i // cols) * (bh + gap)
        paras = []
        if head:
            paras.append(_para([_run(head, head_size, C["ink"], bold=True)], space_after=3))
        if body:
            paras.append(_para([_run(body, body_size, C["muted"])], space_after=0))
        s.rect("Box %d" % i, bx, by, bw, bh, C["surface"], line=C["muted"], paras=paras)


KNOWN_EXHIBITS = {
    "diagram", "table", "contents", "symbol_grid", "picture", "video",
    "flow", "grid", "cells", "statement", "scale", "formula", "ladder",
    "pyramid", "stat", "stack",
}


def _render_exhibit(s, slide, assets, x, y, w, h):
    ex = slide.get("exhibit")
    if not ex:
        return
    t = ex.get("type")
    if t in DEFERRED_EXHIBITS:
        raise DeferredFeatureError("exhibit type %r" % t,
                                   DEFERRED_EXHIBITS[t])
    if t not in KNOWN_EXHIBITS:
        raise DeferredFeatureError(
            "unregistered exhibit type %r" % t,
            "renderer registry: register the type and its renderer")
    theme = s.theme
    C = theme["colors"]
    if t == "picture":
        f = assets / ex["file"]
        if not f.exists():
            raise ValueError("picture exhibit: asset not found: %s" % f)
        aw, ah = ex.get("aspect", [16, 9])
        pw = w
        ph = pw * ah / aw
        if ph > h:
            ph, pw = h, h * aw / ah
        s.pic("Picture", x + (w - pw) / 2, y, pw, ph, f.read_bytes(),
              f.name, descr=ex.get("caption", ""))
        if ex.get("caption"):
            s.textbox("Caption", x, y + ph + 0.06, w, 0.3,
                      [_para([_run(ex["caption"], 11, C["muted"])],
                             space_after=0)])
        return
    if t == "video":
        vf = assets / ex["file"]
        ext = vf.suffix.lower().lstrip(".")
        if ext not in VIDEO_MEDIA:
            raise DeferredFeatureError(
                "video container %r" % ext,
                DEFERRED_EXHIBITS["video_file"])
        if not ex.get("poster"):
            raise ValueError(
                "video exhibit requires a poster image in the spec; "
                "a video without a poster is a spec error, not a still")
        pf = assets / ex["poster"]
        if not vf.exists() or not pf.exists():
            raise ValueError("video exhibit: asset not found: %s / %s"
                             % (vf, pf))
        aw, ah = ex.get("aspect", [16, 9])
        pw = w
        ph = pw * ah / aw
        if ph > h:
            ph, pw = h, h * aw / ah
        s.video("Video", x + (w - pw) / 2, y, pw, ph, vf.read_bytes(),
                vf.name, pf.read_bytes(), pf.name,
                descr=ex.get("caption", ""))
        return
    if t == "diagram":
        name = ex["diagram"]
        subdir = ex.get("assets_subdir", "diagrams")
        svg_path = assets / subdir / ("%s.svg" % name)
        png_path = assets / subdir / ("%s.png" % name)
        vb_w, vb_h = ex.get("viewbox", [1196, 640])
        ph = min(h, w * vb_h / vb_w)
        pw = ph * vb_w / vb_h
        if png_path.exists():
            # Degradation rule lives in the converter: a pre-rasterized PNG
            # beside the SVG is the fallback; without one the picture is
            # omitted and only the native labels render.
            s.pic("Diagram %s" % name, x + (w - pw) / 2, y, pw, ph,
                  png_path.read_bytes(), "%s.png" % name,
                  svg_bytes=svg_path.read_bytes() if svg_path.exists() else None,
                  svg_name="%s.svg" % name, descr="Diagram %s" % name)
        sx, sy = pw / vb_w, ph / vb_h
        ox = x + (w - pw) / 2
        for lab in ex.get("labels", []):
            size = max(11, lab.get("size", 12))
            color = C["muted"] if lab.get("color") == "muted" else C["ink"]
            align = {"left": "l", "right": "r", "center": "ctr"}.get(lab.get("align", "left"), "l")
            s.textbox("Label", ox + lab.get("x", 0) * sx, y + lab.get("y", 0) * sy,
                      max(0.3, lab.get("w", 200) * sx), 0.32,
                      [_para([_run(lab.get("text", ""), size, color,
                                   bold=bool(lab.get("bold")))], align=align, space_after=0)])
        return
    if t == "table":
        cols = ex.get("columns", [])
        rows = [list(cols)] + [list(r) for r in ex.get("rows", [])] if cols else \
            [list(r) for r in ex.get("rows", [])]
        widths = ex.get("col_widths") or [1.0] * len(cols)
        if ex.get("split_columns"):
            body = [list(r) for r in ex.get("rows", [])]
            half = (len(body) + 1) // 2
            sw = (w - 0.3) / 2
            s.table("Table A", x, y, sw, ex["split_col_widths"],
                    [[cols] + body[:half]], s.theme)
            s.table("Table B", x + sw + 0.3, y, sw, ex["split_col_widths"],
                    [[cols] + body[half:]], s.theme)
        else:
            s.table("Table", x, y, w, widths, rows, s.theme)
        if ex.get("band", {}).get("tick_labels"):
            s.textbox("Band ticks", x, y + h - 0.3, w, 0.3,
                      [_para([_run("  ·  ".join(ex["band"]["tick_labels"]), 11, C["muted"])],
                             space_after=0)])
        return
    if t == "contents":
        entries = ex.get("entries", [])
        cols = ex.get("cols", 2)
        per = (len(entries) + cols - 1) // cols
        cw = (w - 0.3 * (cols - 1)) / cols
        for ci in range(cols):
            chunk = entries[ci * per:(ci + 1) * per]
            paras = [_para([_run(ex.get("ref_header", ""), 11, C["muted"], bold=True)],
                           space_after=4)]
            for e in chunk:
                ref = e.get("ref_label", "")
                paras.append(_para([
                    _run(e.get("text", ""), 12, C["ink"]),
                    _run("  %s" % ref, 12, C["muted"], bold=True)], space_after=3))
            s.textbox("Contents %d" % ci, x + ci * (cw + 0.3), y, cw, h, paras)
        return
    if t == "symbol_grid":
        items = ex.get("items", [])
        cols = ex.get("cols", 3)
        rows = (len(items) + cols - 1) // cols
        gap = 0.18
        bw = (w - gap * (cols - 1)) / cols
        bh = (h - gap * (rows - 1)) / rows
        for i, item in enumerate(items):
            bx, by = x + (i % cols) * (bw + gap), y + (i // cols) * (bh + gap)
            img = assets / Path(item.get("image", "")).name
            if img.exists() and img.suffix.lower().lstrip(".") in STILL_MEDIA:
                s.pic("Symbol %d" % i, bx + bw / 2 - 0.45, by, 0.9, 0.9,
                      img.read_bytes(), img.name, descr=item.get("name", ""))
            s.textbox("Symbol label %d" % i, bx, by + 0.95, bw, bh - 0.95, [
                _para([_run(item.get("name", "").upper(), 12, C["ink"], bold=True)],
                      align="ctr", space_after=2),
                _para([_run(item.get("gloss", ""), 11, C["muted"])], align="ctr",
                      space_after=0)])
        return
    # Generic box exhibits: flow / grid / cells / statement / scale /
    # formula / ladder / pyramid / stat.
    if ex.get("header"):
        s.textbox("Exhibit header", x, y, w, 0.35,
                  [_para([_run(ex["header"].upper(), 13, C["muted"], bold=True)],
                         space_after=0)])
        y, h = y + 0.45, h - 0.45
    items = _items_from(ex)
    cols = ex.get("cols") or (3 if len(items) > 6 else max(1, len(items)))
    if t == "flow" and ex.get("flow_style") == "stepped":
        cols = 1
    if t in ("ladder", "pyramid", "statement"):
        cols = 1
    if t == "stat":
        cols = 2
    _boxes(s, items, x, y, w, h - 0.35, cols, theme,
           head_size=54 if t == "stat" else 13)
    notes = [ex.get(k) for k in ("annotation", "bracket_label", "cap_note") if ex.get(k)]
    if notes:
        s.textbox("Exhibit note", x, y + h - 0.32, w, 0.32,
                  [_para([_run("  ·  ".join(notes), 11, C["muted"])], space_after=0)])



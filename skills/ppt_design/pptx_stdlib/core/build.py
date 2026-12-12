"""Slide rendering for pptx_stdlib: deck JSON -> PresentationML parts.
Standard library only; no subprocess, no third-party imports. Input is a JSON deck spec {deck, theme, slides}; every deck-specific value (theme tokens, furniture, slide size, notes mode, content) arrives as a spec field.
Rendered: frame and content slides, statement, contents, native tables, labelled-box exhibits, SVG diagrams with PNG fallback, picture and symbol-grid exhibits, embedded MP4 with poster, speaker notes.
Exhibit types classed deferred-complex in COVERAGE.md raise DeferredFeatureError.
"""

import json
from pathlib import Path
from xml.sax.saxutils import escape

from . import package as pkg

EMU = pkg.EMU_IN
# Deck geometry: generic defaults (16:9 wide); build_deck replaces
# these from the spec's deck.slide_size_in / deck.margin_in fields.
W_IN, H_IN = 13.333, 7.5
MARGIN = 0.6
CONTENT_W = W_IN - 2 * MARGIN

# Theme fonts for the deck currently being rendered, set by
# render_slide from the theme spec: roles headline / body / label.
_FONTS = {}

# Media registry: extension -> (content type, kind). Still carriage is
# registry admission only (part + image rel + content-type default);
# video admits MP4 only, other containers deferred (COVERAGE.md).
STILL_MEDIA = {
    "png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg",
    "gif": "image/gif", "bmp": "image/bmp", "tif": "image/tiff",
    "tiff": "image/tiff", "svg": "image/svg+xml",
    "emf": "image/x-emf", "wmf": "image/x-wmf",
}
VIDEO_MEDIA = {"mp4": "video/mp4"}
MEDIA_CONTENT_TYPES = dict(STILL_MEDIA, **VIDEO_MEDIA)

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

CONTENT_TYPES = {
    "presentation": "application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml",
    "slide": "application/vnd.openxmlformats-officedocument.presentationml.slide+xml",
    "notesSlide": "application/vnd.openxmlformats-officedocument.presentationml.notesSlide+xml",
    "slideMaster": "application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml",
    "notesMaster": "application/vnd.openxmlformats-officedocument.presentationml.notesMaster+xml",
    "slideLayout": "application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml",
    "theme": "application/vnd.openxmlformats-officedocument.theme+xml",
    "presProps": "application/vnd.openxmlformats-officedocument.presentationml.presProps+xml",
    "viewProps": "application/vnd.openxmlformats-officedocument.presentationml.viewProps+xml",
    "tableStyles": "application/vnd.openxmlformats-officedocument.presentationml.tableStyles+xml",
}


def _t(text):
    text = "" if text is None else str(text)
    space = ' xml:space="preserve"' if text != text.strip() else ""
    return "<a:t%s>%s</a:t>" % (space, escape(text))


def _run(text, size, color, bold=False, italic=False, role="body"):
    face = _FONTS.get(role) or _FONTS.get("body", "")
    return ('<a:r><a:rPr lang="en-US" sz="%d"%s><a:solidFill><a:srgbClr val="%s"/>'
            '</a:solidFill><a:latin typeface="%s"/></a:rPr>%s</a:r>'
            % (int(round(size * 100)), ' b="1"' if bold else "", color,
               face, _t(text)))


def _para(runs, align="l", space_after=6, lvl=0):
    ppr = ""
    if align != "l" or space_after or lvl:
        ppr = '<a:pPr lvl="%d" algn="%s"%s/>' % (
            lvl, align, ' spcAft="%d"' % int(space_after * 100) if space_after else "")
    return "<a:p>%s%s</a:p>" % (ppr, "".join(runs))


class Slide:
    def __init__(self, theme):
        self.theme = theme
        self.shapes = []
        self.rels = [("rId1", "slideLayout", "../slideLayouts/slideLayout1.xml")]
        self.media = []          # (part_name, bytes)
        self._id = 1
        self._rid = 1

    def nid(self):
        self._id += 1
        return self._id

    def add_rel(self, type_suffix, target):
        self._rid += 1
        rid = "rId%d" % self._rid
        self.rels.append((rid, type_suffix, target))
        return rid

    # -- primitives -------------------------------------------------
    def textbox(self, name, x, y, w, h, paras, ph=None, wrap="square"):
        nvpr = "<p:nvPr/>"
        if ph:
            nvpr = '<p:nvPr><p:ph type="%s"/></p:nvPr>' % ph
        xml = (
            '<p:sp><p:nvSpPr><p:cNvPr id="%d" name="%s"/><p:cNvSpPr txBox="1"/>%s'
            '</p:nvSpPr><p:spPr><a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/>'
            '</a:xfrm></p:spPr><p:txBody><a:bodyPr wrap="%s"><a:normAutofit/></a:bodyPr>'
            '<a:lstStyle/>%s</p:txBody></p:sp>'
            % (self.nid(), escape(name), nvpr, int(x * EMU), int(y * EMU),
               int(w * EMU), int(h * EMU), wrap, "".join(paras)))
        self.shapes.append(xml)
        return xml

    def rect(self, name, x, y, w, h, fill, line=None, geom="rect", paras=None):
        fill_xml = ('<a:solidFill><a:srgbClr val="%s"/></a:solidFill>' % fill) if fill \
            else "<a:noFill/>"
        ln = ('<a:ln w="9525"><a:solidFill><a:srgbClr val="%s"/></a:solidFill></a:ln>'
              % line) if line else "<a:ln><a:noFill/></a:ln>"
        tx = ""
        if paras is not None:
            tx = ('<p:txBody><a:bodyPr wrap="square" anchor="ctr"><a:normAutofit/></a:bodyPr>'
                  '<a:lstStyle/>%s</p:txBody>' % "".join(paras))
        xml = (
            '<p:sp><p:nvSpPr><p:cNvPr id="%d" name="%s"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
            '<p:spPr><a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/></a:xfrm>'
            '<a:prstGeom prst="%s"><a:avLst/></a:prstGeom>%s%s</p:spPr>%s</p:sp>'
            % (self.nid(), escape(name), int(x * EMU), int(y * EMU), int(w * EMU),
               int(h * EMU), geom, fill_xml, ln, tx))
        self.shapes.append(xml)
        return xml

    def pic(self, name, x, y, w, h, img_bytes, img_name, svg_bytes=None,
            svg_name=None, descr=""):
        """A still picture in any STILL_MEDIA format; optionally paired
        with an SVG via the asvg:svgBlip extension (img is then the
        raster fallback)."""
        part_png = "ppt/media/%s" % img_name
        self.media.append((part_png, img_bytes))
        rid_png = self.add_rel("image", "../media/%s" % img_name)
        ext = ""
        if svg_bytes is not None:
            part_svg = "ppt/media/%s" % svg_name
            self.media.append((part_svg, svg_bytes))
            rid_svg = self.add_rel("image", "../media/%s" % svg_name)
            ext = ('<a:extLst><a:ext uri="{96DAC541-7B7A-43D3-8B79-37D633B846F1}">'
                   '<asvg:svgBlip xmlns:asvg="http://schemas.microsoft.com/office/'
                   'drawing/2016/SVG/main" r:embed="%s"/></a:ext></a:extLst>' % rid_svg)
        xml = (
            '<p:pic><p:nvPicPr><p:cNvPr id="%d" name="%s" descr="%s"/>'
            '<p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr>'
            '<p:blipFill><a:blip r:embed="%s">%s</a:blip><a:stretch><a:fillRect/></a:stretch>'
            '</p:blipFill><p:spPr><a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/>'
            '</a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>'
            % (self.nid(), escape(name), escape(descr or name), rid_png, ext,
               int(x * EMU), int(y * EMU), int(w * EMU), int(h * EMU)))
        self.shapes.append(xml)
        return xml

    def video(self, name, x, y, w, h, video_bytes, video_name,
              poster_bytes, poster_name, descr=""):
        """Embedded MP4: media part + media and video relationships to
        it, poster-frame picture carrying the p14:media extension.
        Carriage and structure only; playback is the renderer's."""
        self.media.append(("ppt/media/%s" % video_name, video_bytes))
        self.media.append(("ppt/media/%s" % poster_name, poster_bytes))
        rid_poster = self.add_rel("image", "../media/%s" % poster_name)
        rid_media = self.add_rel("media", "../media/%s" % video_name)
        rid_video = self.add_rel("video", "../media/%s" % video_name)
        xml = (
            '<p:pic><p:nvPicPr><p:cNvPr id="%d" name="%s" descr="%s">'
            '<a:hlinkClick r:id="" action="ppaction://media"/></p:cNvPr>'
            '<p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr>'
            '<p:nvPr><p:extLst>'
            '<p:ext uri="{E76CE94A-603C-4142-B9EB-6D13700156E4}">'
            '<p14:media xmlns:p14="http://schemas.microsoft.com/office/'
            'powerpoint/2010/main" r:embed="%s"/></p:ext></p:extLst></p:nvPr>'
            '</p:nvPicPr>'
            '<p:blipFill><a:blip r:embed="%s"/>'
            '<a:stretch><a:fillRect/></a:stretch></p:blipFill>'
            '<p:spPr><a:xfrm><a:off x="%d" y="%d"/><a:ext cx="%d" cy="%d"/>'
            '</a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>'
            % (self.nid(), escape(name), escape(descr or name), rid_media,
               rid_poster, int(x * EMU), int(y * EMU), int(w * EMU),
               int(h * EMU)))
        self.shapes.append(xml)
        return xml

    def table(self, name, x, y, w, col_widths, rows, theme, head_fill=None):
        """rows: list of rows; each cell is a list of paragraph strings.
        Header fill/text and cell sizes come from the theme spec, with generic renderer defaults."""
        C = theme["colors"]
        S = theme.get("sizes", {})
        head_fill = head_fill or C.get("panel", C.get("ink", "111111"))
        head_text = C.get("panel_text", "FFFFFF")
        total = sum(col_widths)
        scale = w / total
        cols = "".join('<a:gridCol w="%d"/>' % int(cw * scale * EMU) for cw in col_widths)
        trs = []
        for ri, row in enumerate(rows):
            cells = []
            for cell in row:
                paras = "".join(
                    _para([_run(line, S.get("table_cell", 12) if ri
                                else S.get("table_head", 12.5),
                                head_text if ri == 0 else C["ink"],
                                bold=(ri == 0))])
                    for line in (cell if isinstance(cell, list) else [cell]))
                fill = head_fill if ri == 0 else (
                    C["surface"] if ri % 2 else "FFFFFF")
                cells.append(
                    '<a:tc><a:txBody><a:bodyPr/><a:lstStyle/>%s</a:txBody>'
                    '<a:tcPr marL="91440" marR="91440" marT="45720" marB="45720">'
                    '<a:solidFill><a:srgbClr val="%s"/></a:solidFill></a:tcPr></a:tc>'
                    % (paras, fill))
            trs.append('<a:tr h="0">%s</a:tr>' % "".join(cells))
        xml = (
            '<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="%d" name="%s"/>'
            '<p:cNvGraphicFramePr><a:graphicFrameLocks noGrp="1"/></p:cNvGraphicFramePr>'
            '<p:nvPr/></p:nvGraphicFramePr><p:xfrm><a:off x="%d" y="%d"/>'
            '<a:ext cx="%d" cy="%d"/></p:xfrm><a:graphic><a:graphicData uri='
            '"http://schemas.openxmlformats.org/drawingml/2006/table"><a:tbl>'
            '<a:tblPr firstRow="1"><a:tableStyleId>{5940675A-B579-460E-94D1-54222C63F5DA}'
            '</a:tableStyleId></a:tblPr><a:tblGrid>%s</a:tblGrid>%s</a:tbl>'
            '</a:graphicData></a:graphic></p:graphicFrame>'
            % (self.nid(), escape(name), int(x * EMU), int(y * EMU), int(w * EMU),
               int(0.35 * len(rows) * EMU), cols, "".join(trs)))
        self.shapes.append(xml)
        return xml

    def xml(self):
        return pkg.XML_DECL + (
            '<p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
            'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
            '<p:cSld><p:spTree>'
            '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
            '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/>'
            '<a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
            '%s</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>'
            % "".join(self.shapes))


def notes_xml(text, ink="111111"):
    paras = "".join(_para([_run(text, 12, ink)], space_after=0))
    return pkg.XML_DECL + (
        '<p:notes xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
        '<p:cSld><p:spTree>'
        '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
        '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/>'
        '<a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
        '<p:sp><p:nvSpPr><p:cNvPr id="2" name="Slide Image Placeholder 1"/>'
        '<p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr>'
        '<p:nvPr><p:ph type="sldImg"/></p:nvPr></p:nvSpPr><p:spPr/></p:sp>'
        '<p:sp><p:nvSpPr><p:cNvPr id="3" name="Notes Placeholder 2"/>'
        '<p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr>'
        '<p:nvPr><p:ph type="body" idx="1"/></p:nvPr></p:nvSpPr><p:spPr/>'
        '<p:txBody><a:bodyPr/><a:lstStyle/>%s</p:txBody></p:sp>'
        '</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:notes>'
        % paras)


# ------------------------------------------------------------- exhibits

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


# ------------------------------------------------------------- slides

FRAME_LAYOUTS = {"title", "section", "quote", "closing"}


def render_slide(spec_slide, theme, assets, index, total, deck=None):
    global _FONTS
    deck = deck or {}
    furniture = deck.get("furniture", {})
    fonts = theme.get("fonts", {})
    _FONTS = {"headline": fonts.get("headline", ""),
              "body": fonts.get("body", ""),
              "label": fonts.get("label", "") or fonts.get("body", "")}
    s = Slide(theme)
    C = theme["colors"]
    S = theme.get("sizes", {})
    layout = spec_slide.get("layout", "text")
    title = spec_slide.get("title", "")
    page_y = H_IN - 0.42
    if layout in FRAME_LAYOUTS:
        # Frame slides are typographic (skill SS8): kicker, title,
        # support line. Every string is a spec field.
        kicker = furniture.get("title_kicker") if layout == "title" else None
        if kicker is None:
            kicker = spec_slide.get("kicker") or spec_slide.get("section", "")
        if kicker:
            s.textbox("Header", MARGIN, 2.0, CONTENT_W, 0.4,
                      [_para([_run(kicker, 13, C["muted"], bold=True,
                                   role="label")], space_after=0)])
        s.textbox("Title 1", MARGIN, 2.45, CONTENT_W, 1.9,
                  [_para([_run(title, S.get("title_slide_title", 44),
                               C["ink"], bold=True, role="headline")],
                         space_after=0)], ph="title")
        support = spec_slide.get("subtitle") or spec_slide.get("support")
        if support:
            s.textbox("Subtitle", MARGIN, 4.5, CONTENT_W, 0.8,
                      [_para([_run(support, 16, C["muted"])], space_after=0)])
        s.textbox("Page", W_IN - MARGIN - 1.0, page_y, 1.0, 0.3,
                  [_para([_run("%d / %d" % (index, total), 11, C["muted"])],
                         align="r", space_after=0)])
        return s
    # Header band: section at left; the right-hand furniture line is a
    # spec template ("{label}" / "{section}" / "{title}" placeholders),
    # defaulting to the slide label alone.
    s.textbox("Header", MARGIN, 0.3, 6.0, 0.35,
              [_para([_run(spec_slide.get("section", "").upper(), 11, C["muted"],
                           bold=True, role="label")], space_after=0)])
    template = furniture.get("header_right_template", "{label}")
    header_right = template.format(
        label=spec_slide.get("label", ""), section=spec_slide.get("section", ""),
        title=title)
    if header_right:
        s.textbox("Header deck", MARGIN + 6.2, 0.3, CONTENT_W - 6.2, 0.35,
                  [_para([_run(header_right, 11, C["muted"], bold=True,
                               role="label")], align="r", space_after=0)])
    s.textbox("Title 1", MARGIN, 0.62, CONTENT_W, 0.95,
              [_para([_run(title, S.get("slide_title", 26), C["ink"],
                           bold=True, role="headline")], space_after=0)],
              ph="title")
    y = 1.62
    panel = spec_slide.get("level_panel")
    if panel:
        lvl = theme.get("level_panels", {}).get(panel.get("level", ""), {})
        bg = lvl.get("bg", C.get("panel", C["ink"]))
        fg = lvl.get("text", C.get("panel_text", "FFFFFF"))
        s.rect("Level panel", MARGIN, y, 2.2, 0.42, bg,
               paras=[_para([_run(panel.get("word", ""), 13, fg, bold=True)],
                            align="ctr", space_after=0)])
        y += 0.55
    if spec_slide.get("header2"):
        s.textbox("Header2", MARGIN + (2.35 if panel else 0), y - (0.55 if panel else 0) + (0.05 if panel else 0),
                  CONTENT_W - (2.35 if panel else 0), 0.4,
                  [_para([_run(spec_slide["header2"], 14, C["muted"], bold=True)],
                         space_after=0)])
        if not panel:
            y += 0.45
    zone_y, zone_h = y + 0.1, (H_IN - 0.55) - (y + 0.1)
    has_exhibit = bool(spec_slide.get("exhibit"))
    bullets = spec_slide.get("bullets") or []
    if has_exhibit:
        eh = zone_h - (0.75 if bullets else 0) - (0.4 if spec_slide.get("support") else 0)
        _render_exhibit(s, spec_slide, assets, MARGIN, zone_y, CONTENT_W, eh)
        by = zone_y + eh + 0.08
    else:
        by = zone_y
    if bullets:
        paras = [_para([_run("•  " + b, 14, C["ink"])], space_after=4) for b in bullets]
        s.textbox("Bullets", MARGIN, by, CONTENT_W, 0.35 * len(bullets) + 0.2, paras, ph="body")
        by += 0.35 * len(bullets) + 0.15
    if spec_slide.get("support"):
        s.textbox("Support", MARGIN, by, CONTENT_W, 0.4,
                  [_para([_run(spec_slide["support"], 12.5, C["muted"], italic=True)],
                         space_after=0)])
    pointers_text = spec_slide.get("pointers_text") or (
        " · ".join(spec_slide["pointers"]) if spec_slide.get("pointers")
        else "")
    if pointers_text:
        s.textbox("Pointers", MARGIN, H_IN - 0.88, CONTENT_W, 0.3,
                  [_para([_run(pointers_text, 11, C["muted"])], space_after=0)])
    if spec_slide.get("citation"):
        s.textbox("Citation", MARGIN, H_IN - 0.42, CONTENT_W - 1.2, 0.3,
                  [_para([_run(spec_slide["citation"], 11, C["muted"])],
                         space_after=0)])
    s.textbox("Page", W_IN - MARGIN - 1.0, H_IN - 0.42, 1.0, 0.3,
              [_para([_run("%d / %d" % (index, total), 11, C["muted"])],
                     align="r", space_after=0)])
    return s


NOTES_MODES = {"none", "cue", "talk", "script"}


def build_deck(spec, assets_dir, out_path, thumbnail=None):
    """spec: parsed JSON dict {deck, theme, slides}; assets_dir holds the media assets; thumbnail: optional docProps/thumbnail.jpeg bytes.
    Deck determinations are spec fields: slide_size_in, margin_in, notes_mode ("none" suppresses notes parts). The theme must declare fonts.headline and fonts.body; a missing face is a spec error, never a substitute."""
    global W_IN, H_IN, MARGIN, CONTENT_W
    theme = spec["theme"]
    deck_cfg = spec.get("deck", {})
    fonts = theme.get("fonts", {})
    if not fonts.get("headline") or not fonts.get("body"):
        raise ValueError(
            "theme.fonts.headline and theme.fonts.body are required in "
            "the spec; the package does not substitute a face")
    notes_mode = deck_cfg.get("notes_mode", "talk")
    if notes_mode not in NOTES_MODES:
        raise ValueError("deck.notes_mode must be one of %s, got %r"
                         % (sorted(NOTES_MODES), notes_mode))
    size = deck_cfg.get("slide_size_in", [13.333, 7.5])
    W_IN, H_IN = float(size[0]), float(size[1])
    MARGIN = float(deck_cfg.get("margin_in", 0.6))
    CONTENT_W = W_IN - 2 * MARGIN
    slides = spec["slides"]
    assets = Path(assets_dir)
    total = len(slides)
    parts = {}
    overrides = []
    defaults = [("rels", "application/vnd.openxmlformats-package.relationships+xml"),
                ("xml", "application/xml")] + [
        (ext, ct) for ext, ct in sorted(MEDIA_CONTENT_TYPES.items())]
    pres_rels = [("rId1", "slideMaster", "slideMasters/slideMaster1.xml"),
                 ("rId2", "notesMaster", "notesMasters/notesMaster1.xml"),
                 ("rId3", "presProps", "presProps.xml"),
                 ("rId4", "viewProps", "viewProps.xml"),
                 ("rId5", "tableStyles", "tableStyles.xml")]
    slide_rids = []
    media_parts = {}
    for i, sspec in enumerate(slides, start=1):
        s = render_slide(sspec, theme, assets, i, total, deck=deck_cfg)
        slide_part = "ppt/slides/slide%d.xml" % i
        parts[slide_part] = s.xml().encode()
        overrides.append((slide_part, CONTENT_TYPES["slide"]))
        rels = list(s.rels)
        if sspec.get("notes") and notes_mode != "none":
            notes_part = "ppt/notesSlides/notesSlide%d.xml" % i
            parts[notes_part] = notes_xml(
                sspec["notes"], ink=theme["colors"].get("ink", "111111")).encode()
            overrides.append((notes_part, CONTENT_TYPES["notesSlide"]))
            parts["ppt/notesSlides/_rels/notesSlide%d.xml.rels" % i] = pkg.rels_xml([
                ("rId1", "notesMaster", "../notesMasters/notesMaster1.xml"),
                ("rId2", "slide", "../slides/slide%d.xml" % i)]).encode()
            rels.append(("rId%d" % (len(rels) + 1), "notesSlide",
                         "../notesSlides/notesSlide%d.xml" % i))
        parts["ppt/slides/_rels/slide%d.xml.rels" % i] = pkg.rels_xml(rels).encode()
        for name, data in s.media:
            media_parts[name] = data
        rid = "rId%d" % (len(pres_rels) + 1)
        pres_rels.append((rid, "slide", "slides/slide%d.xml" % i))
        slide_rids.append(rid)
    parts.update(media_parts)
    # Masters / layout / themes (slide master and notes master each get
    # their OWN theme part: theme1 / theme2, identical tokens).
    theme_bytes = pkg.theme_xml(theme["colors"], theme["fonts"]["headline"],
                                 theme["fonts"]["body"]).encode()
    parts["ppt/theme/theme1.xml"] = theme_bytes
    parts["ppt/theme/theme2.xml"] = theme_bytes
    parts["ppt/slideMasters/slideMaster1.xml"] = pkg.slide_master_xml(
        theme["colors"]["bg"], fonts["headline"], fonts["body"]).encode()
    parts["ppt/slideMasters/_rels/slideMaster1.xml.rels"] = pkg.rels_xml([
        ("rId1", "slideLayout", "../slideLayouts/slideLayout1.xml"),
        ("rId2", "theme", "../theme/theme1.xml")]).encode()
    parts["ppt/notesMasters/notesMaster1.xml"] = pkg.notes_master_xml(
        theme["colors"]["bg"], fonts["headline"], fonts["body"]).encode()
    parts["ppt/notesMasters/_rels/notesMaster1.xml.rels"] = pkg.rels_xml([
        ("rId1", "theme", "../theme/theme2.xml")]).encode()
    parts["ppt/slideLayouts/slideLayout1.xml"] = pkg.slide_layout_xml().encode()
    parts["ppt/slideLayouts/_rels/slideLayout1.xml.rels"] = pkg.rels_xml([
        ("rId1", "slideMaster", "../slideMasters/slideMaster1.xml")]).encode()
    parts["ppt/presentation.xml"] = pkg.presentation_xml(
        slide_rids, slide_w=int(W_IN * EMU), slide_h=int(H_IN * EMU)).encode()
    parts["ppt/_rels/presentation.xml.rels"] = pkg.rels_xml(pres_rels).encode()
    parts["ppt/presProps.xml"] = pkg.PRES_PROPS.encode()
    parts["ppt/viewProps.xml"] = pkg.VIEW_PROPS.encode()
    parts["ppt/tableStyles.xml"] = pkg.TABLE_STYLES.encode()
    parts["docProps/app.xml"] = pkg.app_xml(spec["deck"].get("title", ""), total).encode()
    parts["docProps/core.xml"] = pkg.core_xml(spec["deck"].get("title", "")).encode()
    if thumbnail:
        parts["docProps/thumbnail.jpeg"] = thumbnail
    for part, key in [("ppt/presentation.xml", "presentation"),
                      ("ppt/slideMasters/slideMaster1.xml", "slideMaster"),
                      ("ppt/notesMasters/notesMaster1.xml", "notesMaster"),
                      ("ppt/slideLayouts/slideLayout1.xml", "slideLayout"),
                      ("ppt/theme/theme1.xml", "theme"), ("ppt/theme/theme2.xml", "theme"),
                      ("ppt/presProps.xml", "presProps"), ("ppt/viewProps.xml", "viewProps"),
                      ("ppt/tableStyles.xml", "tableStyles")]:
        overrides.append((part, CONTENT_TYPES[key]))
    used_exts = {n.rsplit(".", 1)[-1].lower() for n in parts if "." in n}
    defaults = [d for d in defaults if d[0] in used_exts]
    ct = pkg.content_types_xml(defaults, overrides)
    ordered = {"[Content_Types].xml": ct.encode(),
               "_rels/.rels": pkg.rels_xml(pkg.ROOT_RELS if thumbnail else
                                           pkg.ROOT_RELS[:3]).encode()}
    ordered.update(parts)
    pkg.write_package(out_path, ordered)
    return total


def load_spec(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def render_new_slide(spec_slide, theme, assets_dir, index, total, deck=None):
    """Render one slide (+ notes) for the package editor (add-slide)."""
    s = render_slide(spec_slide, theme, Path(assets_dir), index, total,
                     deck=deck)
    media = list(s.media)
    slide_rels = list(s.rels)
    notes = None
    notes_rels = None
    if spec_slide.get("notes"):
        notes = notes_xml(spec_slide["notes"]).encode()
    return s, media, slide_rels, notes, notes_rels

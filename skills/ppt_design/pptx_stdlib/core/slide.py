"""Slide shape primitives for pptx_stdlib: the Slide canvas.

One slide's shapes, media, and relationships, plus the text
runs and media registry every renderer in the package shares.
"""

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


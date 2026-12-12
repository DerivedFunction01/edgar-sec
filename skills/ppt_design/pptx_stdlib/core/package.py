"""OPC package machinery for pptx_stdlib: part templates and the writer.
Standard library only; no subprocess, no third-party imports. Generates the fixed PPTX parts and writes the package in corpus form ([Content_Types].xml first, _rels/.rels second, no directory entries, media stored, the rest deflated).
Also carries the package editor used by add-slide, which appends slide/notes parts through the same rels / content-types / presentation-list machinery and rewrites in the same corpus form.
"""

import re
import zipfile
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape

NS = {
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "rel": "http://schemas.openxmlformats.org/package/2006/relationships",
    "ct": "http://schemas.openxmlformats.org/package/2006/content-types",
}
for _prefix, _uri in NS.items():
    ET.register_namespace(_prefix, _uri)
ET.register_namespace("asvg", "http://schemas.microsoft.com/office/drawing/2016/SVG/main")

REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/"
CT = "http://schemas.openxmlformats.org/package/2006/content-types"
XML_DECL = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'

EMU_IN = 914400
SLIDE_W = 12192000  # 13.333 in
SLIDE_H = 6858000   # 7.5 in


def rels_xml(rels):
    """rels: list of (id, type_suffix, target)."""
    body = "".join(
        '<Relationship Id="%s" Type="%s%s" Target="%s"/>' % (rid, REL, typ, escape(tgt))
        for rid, typ, tgt in rels)
    return (XML_DECL + '<Relationships xmlns="%s">%s</Relationships>'
            % (NS["rel"], body))


def content_types_xml(defaults, overrides):
    d = "".join('<Default Extension="%s" ContentType="%s"/>' % kv for kv in defaults)
    o = "".join('<Override PartName="/%s" ContentType="%s"/>' % kv for kv in overrides)
    return XML_DECL + '<Types xmlns="%s">%s%s</Types>' % (CT, d, o)


def theme_xml(colors, headline, body):
    """Theme part from a theme spec. Colour roles are spec fields: a
    theme declares the roles it has; roles it omits fall back to
    another declared role, never to a package-owned palette."""
    c = colors
    ink = c.get("ink", "111111")
    surface = c.get("surface", "FFFFFF")
    accent = c.get("accent", ink)
    return XML_DECL + (
        '<a:theme xmlns:a="%s" name="pptx-stdlib">'
        '<a:themeElements><a:clrScheme name="stdlib">'
        '<a:dk1><a:srgbClr val="111111"/></a:dk1><a:lt1><a:srgbClr val="FFFFFF"/></a:lt1>'
        '<a:dk2><a:srgbClr val="%s"/></a:dk2><a:lt2><a:srgbClr val="%s"/></a:lt2>'
        '<a:accent1><a:srgbClr val="%s"/></a:accent1><a:accent2><a:srgbClr val="%s"/></a:accent2>'
        '<a:accent3><a:srgbClr val="%s"/></a:accent3><a:accent4><a:srgbClr val="%s"/></a:accent4>'
        '<a:accent5><a:srgbClr val="%s"/></a:accent5><a:accent6><a:srgbClr val="%s"/></a:accent6>'
        '<a:hlink><a:srgbClr val="0563C1"/></a:hlink><a:folHlink><a:srgbClr val="954F72"/></a:folHlink>'
        '</a:clrScheme>'
        '<a:fontScheme name="stdlib"><a:majorFont><a:latin typeface="%s"/></a:majorFont>'
        '<a:minorFont><a:latin typeface="%s"/></a:minorFont></a:fontScheme>'
        '<a:fmtScheme name="stdlib">'
        '<a:fillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
        '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
        '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:fillStyleLst>'
        '<a:lnStyleLst>'
        '<a:ln w="6350"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln>'
        '<a:ln w="12700"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln>'
        '<a:ln w="19050"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln></a:lnStyleLst>'
        '<a:effectStyleLst><a:effectStyle><a:effectLst/></a:effectStyle>'
        '<a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle>'
        '</a:effectStyleLst>'
        '<a:bgFillStyleLst><a:solidFill><a:schemeClr val="bg1"/></a:solidFill>'
        '<a:solidFill><a:schemeClr val="bg1"/></a:solidFill>'
        '<a:solidFill><a:schemeClr val="bg1"/></a:solidFill></a:bgFillStyleLst>'
        '</a:fmtScheme></a:themeElements></a:theme>'
    ) % (NS["a"], ink, surface, accent, c.get("warn", accent),
         c.get("muted", ink), c.get("panel", surface), ink, surface,
         headline, body)


def _txstyles(headline, body):
    return (
        '<p:txStyles><p:titleStyle><a:lvl1pPr><a:defRPr sz="3000" b="1">'
        '<a:latin typeface="%s"/></a:defRPr></a:lvl1pPr></p:titleStyle>'
        '<p:bodyStyle><a:lvl1pPr><a:defRPr sz="1600"><a:latin typeface="%s"/>'
        '</a:defRPr></a:lvl1pPr></p:bodyStyle><p:otherStyle><a:lvl1pPr>'
        '<a:defRPr sz="1400"><a:latin typeface="%s"/></a:defRPr></a:lvl1pPr>'
        '</p:otherStyle></p:txStyles>') % (headline, body, body)

_CLRMAP = ('<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" '
           'accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" '
           'accent6="accent6" hlink="hlink" folHlink="folHlink"/>')


def slide_master_xml(bg, headline="Arial", body="Arial"):
    return XML_DECL + (
        '<p:sldMaster xmlns:a="%s" xmlns:r="%s" xmlns:p="%s">'
        '<p:cSld><p:bg><p:bgPr><a:solidFill><a:srgbClr val="%s"/></a:solidFill>'
        '<a:effectLst/></p:bgPr></p:bg><p:spTree>'
        '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
        '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/>'
        '<a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
        '</p:spTree></p:cSld>%s'
        '<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst>'
        '%s</p:sldMaster>'
    ) % (NS["a"], NS["r"], NS["p"], bg, _CLRMAP, _txstyles(headline, body))


def notes_master_xml(bg, headline="Arial", body="Arial"):
    return XML_DECL + (
        '<p:notesMaster xmlns:a="%s" xmlns:r="%s" xmlns:p="%s">'
        '<p:cSld><p:bg><p:bgPr><a:solidFill><a:srgbClr val="%s"/></a:solidFill>'
        '<a:effectLst/></p:bgPr></p:bg><p:spTree>'
        '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
        '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/>'
        '<a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
        '</p:spTree></p:cSld>%s%s</p:notesMaster>'
    ) % (NS["a"], NS["r"], NS["p"], bg, _CLRMAP, _txstyles(headline, body))


def slide_layout_xml():
    return XML_DECL + (
        '<p:sldLayout xmlns:a="%s" xmlns:r="%s" xmlns:p="%s" type="blank">'
        '<p:cSld name="Blank"><p:spTree>'
        '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
        '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/>'
        '<a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
        '</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>'
        '</p:sldLayout>'
    ) % (NS["a"], NS["r"], NS["p"])


def presentation_xml(slide_rids, with_notes_master=True,
                     slide_w=SLIDE_W, slide_h=SLIDE_H):
    """Master id lists precede the slide id list (schema sequence)."""
    parts = ['<p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>']
    if with_notes_master:
        parts.append('<p:notesMasterIdLst><p:notesMasterId r:id="rId2"/></p:notesMasterIdLst>')
    ids = "".join('<p:sldId id="%d" r:id="%s"/>' % (256 + i, rid)
                  for i, rid in enumerate(slide_rids))
    parts.append('<p:sldIdLst>%s</p:sldIdLst>' % ids)
    parts.append('<p:sldSz cx="%d" cy="%d"/>' % (slide_w, slide_h))
    parts.append('<p:notesSz cx="6858000" cy="9144000"/>')
    return XML_DECL + (
        '<p:presentation xmlns:a="%s" xmlns:r="%s" xmlns:p="%s">%s</p:presentation>'
    ) % (NS["a"], NS["r"], NS["p"], "".join(parts))


def app_xml(title, slide_count):
    return XML_DECL + (
        '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/'
        'extended-properties"><Application>pptx-stdlib</Application>'
        '<TitlesOfParts><vt:vector xmlns:vt="http://schemas.openxmlformats.org/'
        'officeDocument/2006/docPropsVTypes" size="1" baseType="lpstr">'
        '<vt:lpstr>%s</vt:lpstr></vt:vector></TitlesOfParts>'
        '<Slides>%d</Slides></Properties>' % (escape(title), slide_count))


def core_xml(title):
    return XML_DECL + (
        '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/'
        'metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/">'
        '<dc:title>%s</dc:title><dc:creator>pptx-stdlib</dc:creator></cp:coreProperties>'
        % escape(title))


ROOT_RELS = [
    ("rId1", "officeDocument", "ppt/presentation.xml"),
    ("rId2", "metadata/core-properties", "docProps/core.xml"),
    ("rId3", "extended-properties", "docProps/app.xml"),
    ("rId4", "thumbnail", "docProps/thumbnail.jpeg"),
]

PRES_PROPS = XML_DECL + '<p:presentationPr xmlns:a="%s" xmlns:r="%s" xmlns:p="%s"/>' % (
    NS["a"], NS["r"], NS["p"])
VIEW_PROPS = XML_DECL + (
    '<p:viewPr xmlns:a="%s" xmlns:r="%s" xmlns:p="%s"><p:normalViewPr/></p:viewPr>'
    % (NS["a"], NS["r"], NS["p"]))
TABLE_STYLES = XML_DECL + (
    '<a:tblStyleLst xmlns:a="%s" def="{5940675A-B579-460E-94D1-54222C63F5DA}"/>' % NS["a"])


def write_package(path, parts):
    """parts: ordered dict name -> bytes. Corpus form enforced here:
    [Content_Types].xml first, _rels/.rels second, no directory entries,
    ppt/media/* and the thumbnail stored, everything else deflated."""
    names = list(parts)
    assert names[0] == "[Content_Types].xml" and names[1] == "_rels/.rels", names[:2]
    with zipfile.ZipFile(path, "w") as zf:
        for name in names:
            stored = name.startswith("ppt/media/") or name == "docProps/thumbnail.jpeg"
            info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_STORED if stored else zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zf.writestr(info, parts[name])


# ---------------------------------------------------------------- editor

def read_package(path):
    with zipfile.ZipFile(path) as zf:
        return {i.filename: zf.read(i.filename) for i in zf.infolist()
                if not i.filename.endswith("/")}


def _rels_part_for(part):
    head, _, tail = part.rpartition("/")
    return "%s/_rels/%s.rels" % (head, tail) if head else "_rels/%s.rels" % tail


def append_parts(path, new_slides, out_path):
    """Append pre-rendered slides through the package machinery.
    new_slides: dicts with slide_xml, notes_xml (or None), media ((part_name, bytes) list), slide_rels and notes_rels as (id, type_suffix, target) lists relative to the new part. Returns the new slide count.
    """
    parts = read_package(path)
    pres_name = "ppt/presentation.xml"
    pres = ET.fromstring(parts[pres_name])
    rels_root = ET.fromstring(parts[_rels_part_for(pres_name)])
    ct_root = ET.fromstring(parts["[Content_Types].xml"])

    existing = [n for n in parts if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)]
    next_num = max([int(re.search(r"(\d+)\.xml$", n).group(1)) for n in existing] + [0]) + 1
    used_rids = {r.get("Id") for r in rels_root}
    counter = [0]

    def fresh_rid():
        while True:
            counter[0] += 1
            rid = "rId%d" % (1000 + counter[0])
            if rid not in used_rids:
                used_rids.add(rid)
                return rid

    sld_lst = pres.find("{%s}sldIdLst" % NS["p"])
    used_ids = {int(s.get("id")) for s in sld_lst}
    next_id = max(used_ids) + 1 if used_ids else 256

    for spec in new_slides:
        num = next_num
        next_num += 1
        slide_part = "ppt/slides/slide%d.xml" % num
        parts[slide_part] = spec["slide_xml"]
        parts[_rels_part_for(slide_part)] = rels_xml(spec["slide_rels"]).encode()
        rid = fresh_rid()
        rel = ET.SubElement(rels_root, "{%s}Relationship" % NS["rel"])
        rel.set("Id", rid)
        rel.set("Type", REL + "slide")
        rel.set("Target", "slides/slide%d.xml" % num)
        sld = ET.SubElement(sld_lst, "{%s}sldId" % NS["p"])
        sld.set("id", str(next_id))
        next_id += 1
        sld.set("{%s}id" % NS["r"], rid)
        ov = ET.SubElement(ct_root, "{%s}Override" % NS["ct"])
        ov.set("PartName", "/" + slide_part)
        ov.set("ContentType",
               "application/vnd.openxmlformats-officedocument.presentationml.slide+xml")
        if spec.get("notes_xml") is not None:
            notes_part = "ppt/notesSlides/notesSlide%d.xml" % num
            parts[notes_part] = spec["notes_xml"]
            parts[_rels_part_for(notes_part)] = rels_xml(spec["notes_rels"]).encode()
            ov = ET.SubElement(ct_root, "{%s}Override" % NS["ct"])
            ov.set("PartName", "/" + notes_part)
            ov.set("ContentType",
                   "application/vnd.openxmlformats-officedocument.presentationml.notesSlide+xml")
        for name, data in spec.get("media", []):
            parts[name] = data

    parts[pres_name] = XML_DECL.encode() + ET.tostring(pres, encoding="unicode").encode()
    parts[_rels_part_for(pres_name)] = (
        XML_DECL.encode() + ET.tostring(rels_root, encoding="unicode").encode())
    parts["[Content_Types].xml"] = (
        XML_DECL.encode() + ET.tostring(ct_root, encoding="unicode").encode())

    ordered = {"[Content_Types].xml": parts.pop("[Content_Types].xml"),
               "_rels/.rels": parts.pop("_rels/.rels")}
    ordered.update(parts)
    write_package(out_path, ordered)
    return len(existing) + len(new_slides)

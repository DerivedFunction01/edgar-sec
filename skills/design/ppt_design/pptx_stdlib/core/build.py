"""Slide rendering for pptx_stdlib: deck JSON -> PresentationML parts.
Standard library only; no subprocess, no third-party imports. Input is a JSON deck spec {deck, theme, slides}; every deck-specific value (theme tokens, furniture, slide size, notes mode, content) arrives as a spec field.
Rendered: frame and content slides, statement, contents, native tables, labelled-box exhibits, SVG diagrams with PNG fallback, picture and symbol-grid exhibits, embedded MP4 with poster, speaker notes.
Exhibit types classed deferred-complex in COVERAGE.md raise DeferredFeatureError.
"""

import json
from pathlib import Path
from xml.sax.saxutils import escape

from . import package as pkg
from . import slide
from . import specform
from .exhibits import DeferredFeatureError, _render_exhibit
from .slide import MEDIA_CONTENT_TYPES, Slide, _para, _run

EMU = pkg.EMU_IN
# Deck geometry: generic defaults (16:9 wide); build_deck replaces
# these from the spec's deck.slide_size_in / deck.margin_in fields.
W_IN, H_IN = 13.333, 7.5
MARGIN = 0.6
CONTENT_W = W_IN - 2 * MARGIN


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



# ------------------------------------------------------------- slides

FRAME_LAYOUTS = {"title", "section", "quote", "closing"}


def render_slide(spec_slide, theme, assets, index, total, deck=None):
    deck = deck or {}
    furniture = deck.get("furniture", {})
    fonts = theme.get("fonts", {})
    slide._FONTS = {"headline": fonts.get("headline", ""),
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
        return specform.normalize(json.load(fh))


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

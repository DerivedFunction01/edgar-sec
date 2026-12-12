#!/usr/bin/env python3
"""Dependency-free structural validator for PPTX decks.

Checks the deck rules the file itself decides, from the XML
parts alone, and never judges fit or render. The full contract
reference lives in the USAGE text (validate_pptx.py --help).
"""

USAGE = """Dependency-free structural validator for PPTX decks.

Reads a .pptx as what it is, a zip of XML parts, using only the Python
standard library, and checks the deck rules that the file itself decides:
package integrity, shape-id uniqueness, title presence and uniqueness,
theme fonts and colours as recorded on the slides, geometry against the
slide bounds, deck hygiene, leftover markup, notes form, alt text and
reading order for distributed decks, the native-chart defect subset,
SVG raster fallbacks, density counts, and coverage against a plan's
title list.

Boundary: this script carries the file legs only. It never judges text
fit, overflow, contrast on a render, or legibility, because those are
decided by the delivery renderer's font metrics, which the file does not
contain. A clean run here is Level D evidence, a precondition for the
rendered gates, never a substitute for them.

Usage:
    python3 validate_pptx.py DECK.pptx [--contract CONTRACT.json]
                               [--json] [--strict]

Exit codes: 0 no failing findings, 1 failing findings present,
2 the package could not be read at all.

The contract is a JSON object, every key optional. A check whose inputs
the contract does not supply is reported as not run, never as passed:
    fonts_allowed      list of permitted latin typefaces
    palette            list of permitted colours, six-digit hex
    size_range_pt      [min, max] permitted run sizes in points
    sizes_allowed_pt   list of permitted run sizes in points (exact set)
    density            {"max_title_words": int, "max_total_words": int,
                        "max_bullets": int, "max_bullet_words": int,
                        "per_slide": {"<slide number>": {...same keys}}}
    expected_titles    ordered list of the plan's slide titles
    title_name_pattern regex matched against shape names to resolve the
                       title on decks built without title placeholders
    data_slides        slide numbers (1-based) that must carry a source line
    source_pattern     regex a source line's text must match
    notes_mode         "cue", "talk", "script", or "none" ("full" in a
                       contract reads as "talk" and "minimal" as "cue")
    distributed        true enables the alt-text and reading-order legs
    available_fonts    typefaces installed in the rendering environment,
                       for the font census (misses are unjudged, not failed)
    slide_size_in      [width, height] in inches the deck must declare
"""

import json
import re
import sys
import zipfile
from xml.etree import ElementTree as ET

from svg_fallback import check_svg_fallbacks

NS = {
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "rel": "http://schemas.openxmlformats.org/package/2006/relationships",
    "c": "http://schemas.openxmlformats.org/drawingml/2006/chart",
    "ct": "http://schemas.openxmlformats.org/package/2006/content-types",
}

EMU_PER_INCH = 914400
EPS = 9144  # 0.01 inch of slack on geometry edges

SEV_ORDER = {"Blocker": 0, "Major": 1, "Moderate": 2, "Minor": 3}


class Report:
    def __init__(self):
        self.findings = []  # (severity, category, where, detail)
        self.unjudged = []  # (where, detail) font-census misses
        self.not_run = []  # check names lacking contract inputs

    def add(self, severity, category, where, detail):
        self.findings.append((severity, category, where, detail))


def q(tag):
    prefix, local = tag.split(":")
    return "{%s}%s" % (NS[prefix], local)


def texts_of(root):
    return [t.text or "" for t in root.iter(q("a:t"))]


def slide_title_el(root, name_pattern=None):
    """The slide's title element: a title placeholder where the deck
    carries one, else a shape named by the contract's title_name_pattern.
    None when the file does not say which box is the title."""
    for sp in root.iter(q("p:sp")):
        ph = sp.find(".//" + q("p:ph"))
        if ph is not None and ph.get("type") in ("title", "ctrTitle"):
            return sp
    if name_pattern:
        for el in shapes(root):
            cnv = el.find(".//" + q("p:cNvPr"))
            if cnv is not None and re.search(name_pattern, cnv.get("name") or ""):
                return el
    return None


def slide_title(root, name_pattern=None):
    el = slide_title_el(root, name_pattern)
    return "".join(texts_of(el)).strip() if el is not None else None


def word_count(text):
    return sum(1 for tok in text.split() if re.search(r"[0-9A-Za-z]", tok))


def shapes(root):
    """Top-level shapes of a slide tree, in stored (reading) order."""
    tree = root.find(".//" + q("p:spTree"))
    if tree is None:
        return []
    return list(tree)


def shape_name(el):
    cnv = el.find(".//" + q("p:cNvPr"))
    return cnv.get("name") if cnv is not None else "?"


def resolve_target(base_part, target):
    if target.startswith("/"):
        return target.lstrip("/")
    folder = base_part.rsplit("/", 1)[0] if "/" in base_part else ""
    parts = []
    for seg in (folder + "/" + target).split("/"):
        if seg in ("", "."):
            continue
        if seg == "..":
            if parts:
                parts.pop()
        else:
            parts.append(seg)
    return "/".join(parts)


def load_package(path, rep):
    try:
        zf = zipfile.ZipFile(path)
    except Exception as exc:  # unreadable zip: nothing else can run
        rep.add("Blocker", "package", path, "not a readable zip: %s" % exc)
        return None, {}
    names = set(zf.namelist())
    if "[Content_Types].xml" not in names:
        rep.add("Blocker", "package", path, "no [Content_Types].xml part")
    roots = {}
    for name in sorted(names):
        if name.endswith(".xml") or name.endswith(".rels"):
            try:
                roots[name] = ET.fromstring(zf.read(name))
            except Exception as exc:
                rep.add("Blocker", "package", name, "malformed XML: %s" % exc)
    return (zf, names, roots)


def check_content_types(names, roots, rep, zf=None):
    ct = roots.get("[Content_Types].xml")
    if ct is None:
        return
    defaults = {(d.get("Extension") or "").lower()
                for d in ct.iter(q("ct:Default"))}
    overrides = {o.get("PartName").lstrip("/") for o in ct.iter(q("ct:Override"))}
    for part in sorted(overrides):
        if part not in names:
            rep.add("Blocker", "package", "[Content_Types].xml",
                    "override declares part %s, which the package does not "
                    "contain" % part)
    for name in names:
        if name.endswith("/") or name == "[Content_Types].xml" \
                or name.endswith(".rels"):
            continue
        ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
        if name not in overrides and ext not in defaults:
            rep.add("Major", "package", name,
                    "part has no content-type declaration")
    used_exts = {n.rsplit(".", 1)[-1].lower() for n in names
                 if "." in n and not n.endswith("/")}
    unused = sorted(defaults - used_exts)
    if unused:
        rep.add("Minor", "package", "[Content_Types].xml",
                "default content types no part uses: %s" % ", ".join(unused))
    if zf is not None:
        empty_dirs = [i.filename for i in zf.infolist()
                      if i.filename.endswith("/") and i.file_size == 0]
        if empty_dirs:
            rep.add("Minor", "package", "package",
                    "%d zero-byte directory entries" % len(empty_dirs))


def check_rels(names, roots, rep):
    for name, root in roots.items():
        if not name.endswith(".rels"):
            continue
        if name == "_rels/.rels":
            base = ""  # the package itself is the source part
        else:
            base = name.replace("/_rels/", "/")[:-len(".rels")]
        for rel in root.iter(q("rel:Relationship")):
            if rel.get("TargetMode") == "External":
                continue
            target = resolve_target(base, rel.get("Target"))
            if target not in names:
                rep.add("Blocker", "package", name,
                        "relationship %s targets missing part %s"
                        % (rel.get("Id"), target))


def check_repair_class(names, roots, rep):
    seen_themes = {}
    for name in sorted(names):
        if "Master" not in name or not name.endswith(".xml"):
            continue
        if name not in roots:
            continue
        head, _, tail = name.rpartition("/")
        rels = roots.get("%s/_rels/%s.rels" % (head, tail))
        if rels is None:
            continue
        for rel in rels.iter(q("rel:Relationship")):
            if "/theme" not in (rel.get("Type") or ""):
                continue
            target = resolve_target(name, rel.get("Target"))
            if target in seen_themes:
                rep.add("Blocker", "repair-class", name,
                        "shares theme part %s with %s; PowerPoint binds "
                        "one theme per master and repairs the file"
                        % (target, seen_themes[target]))
            else:
                seen_themes[target] = name
    pres = roots.get("ppt/presentation.xml")
    if pres is not None:
        kids = [el.tag.rsplit("}", 1)[-1] for el in pres]
        if "sldIdLst" in kids:
            at = kids.index("sldIdLst")
            for tag in ("notesMasterIdLst", "handoutMasterIdLst"):
                if tag in kids and kids.index(tag) > at:
                    rep.add("Blocker", "repair-class",
                            "ppt/presentation.xml",
                            "%s follows sldIdLst, against the schema "
                            "sequence" % tag)
    for name, root in roots.items():
        if not name.endswith(".xml"):
            continue
        for para in root.iter(q("a:p")):
            props = [c for c in para if c.tag == q("a:pPr")]
            if len(props) > 1:
                rep.add("Blocker", "repair-class", name,
                        "a paragraph carries %d pPr elements; the "
                        "schema allows one, as first child" % len(props))
                break


def slide_order(names, roots, rep):
    pres = roots.get("ppt/presentation.xml")
    rels = roots.get("ppt/_rels/presentation.xml.rels")
    if pres is None or rels is None:
        rep.add("Blocker", "package", "ppt/presentation.xml",
                "presentation part or its relationships missing")
        return [], None
    targets = {r.get("Id"): resolve_target("ppt/presentation.xml",
                                            r.get("Target"))
               for r in rels.iter(q("rel:Relationship"))}
    ordered = []
    sld_ids = []
    for sld in pres.iter(q("p:sldId")):
        sld_ids.append(sld.get("id"))
        part = targets.get(sld.get(q("r:id")))
        if part in roots:
            ordered.append(part)
    if len(sld_ids) != len(set(sld_ids)):
        rep.add("Blocker", "shape-ids", "ppt/presentation.xml",
                "duplicate slide ids in the presentation list")
    sld_sz = pres.find(".//" + q("p:sldSz"))
    size = None
    if sld_sz is not None:
        size = (int(sld_sz.get("cx")), int(sld_sz.get("cy")))
    return ordered, size


def check_shape_ids(part, root, rep):
    seen = {}
    for cnv in root.iter(q("p:cNvPr")):
        sid = cnv.get("id")
        if sid in seen:
            rep.add("Major", "shape-ids", part,
                    "shape id %s used by both \"%s\" and \"%s\""
                    % (sid, seen[sid], cnv.get("name")))
        else:
            seen[sid] = cnv.get("name")


def check_geometry(part, root, size, rep):
    if size is None:
        return
    width, height = size
    for el in shapes(root):
        xfrm = el.find(".//" + q("a:xfrm"))
        if xfrm is None:
            continue
        off, ext = xfrm.find(q("a:off")), xfrm.find(q("a:ext"))
        if off is None or ext is None:
            continue
        x, y = int(off.get("x")), int(off.get("y"))
        cx, cy = int(ext.get("cx")), int(ext.get("cy"))
        if cx < 0 or cy < 0:
            rep.add("Major", "geometry", part,
                    "\"%s\" has a negative extent" % shape_name(el))
        if x < -EPS or y < -EPS or x + cx > width + EPS or y + cy > height + EPS:
            rep.add("Moderate", "geometry", part,
                    "\"%s\" extends past the slide bounds" % shape_name(el))


def check_markup(part, root, rep, where):
    for t in texts_of(root):
        if re.search(r"(?i)lorem|TODO", t) or re.search(r"\b[xX]{3,}\b|\bxyz\b", t) \
                or re.search(r"(?i)\[\s*(insert|placeholder|todo)\b", t):
            rep.add("Moderate", "leftover-markup", where,
                    "placeholder text: \"%s\"" % t.strip()[:60])
        if re.search(r"(?<![ ])  (?![ ])", t):
            rep.add("Minor", "leftover-markup", where,
                    "exactly two consecutive spaces in \"%s\"" % t.strip()[:60])
    for rpr in root.iter(q("a:rPr")):
        if rpr.find(q("a:highlight")) is not None:
            rep.add("Minor", "leftover-markup", where, "a highlighted text run")


def run_sizes(root):
    sizes = []
    for rpr in root.iter(q("a:rPr")):
        if rpr.get("sz"):
            sizes.append(int(rpr.get("sz")) / 100.0)
    return sizes


def latin_faces(root):
    return {la.get("typeface") for la in root.iter(q("a:latin"))
            if la.get("typeface")}


def slide_colours(root):
    return {sc.get("val") for sc in root.iter(q("a:srgbClr")) if sc.get("val")}


def notes_part_for(part, roots):
    rels_name = part.replace("slides/", "slides/_rels/") + ".rels"
    rels = roots.get(rels_name)
    if rels is None:
        return None
    for rel in rels.iter(q("rel:Relationship")):
        if rel.get("Type", "").endswith("/notesSlide"):
            return resolve_target(part, rel.get("Target"))
    return None


def check_charts(names, roots, rep):
    for name in sorted(names):
        if not (name.startswith("ppt/charts/") or name.startswith("ppt/embeddings/")
                or "/charts/" in name) or not name.endswith(".xml"):
            continue
        root = roots.get(name)
        if root is None:
            continue
        if root.find(".//" + q("c:view3D")) is not None:
            rep.add("Major", "chart", name, "3D chart form")
        for val_ax in root.iter(q("c:valAx")):
            minimum = val_ax.find(".//" + q("c:scaling") + "/" + q("c:min"))
            if minimum is not None and float(minimum.get("val")) != 0.0:
                rep.add("Major", "chart", name,
                        "value axis starts at %s, not zero" % minimum.get("val"))
        for el in root.iter(q("a:outerShdw")):
            rep.add("Moderate", "chart", name, "a shadow on chart data")
            break


def main(argv):
    args, opts = [], {}
    tokens = list(argv[1:])
    while tokens:
        tok = tokens.pop(0)
        if tok == "--contract" and tokens:
            opts["--contract"] = tokens.pop(0)
        elif tok.startswith("--contract="):
            opts["--contract"] = tok.split("=", 1)[1]
        elif tok.startswith("--"):
            opts[tok] = True
        else:
            args.append(tok)
    if len(args) != 1:
        sys.stderr.write(USAGE + "\n")
        return 2
    path = args[0]
    contract = {}
    if opts.get("--contract"):
        with open(opts["--contract"]) as fh:
            contract = json.load(fh)

    rep = Report()
    pkg = load_package(path, rep)
    if pkg is None:
        return emit(rep, opts)
    zf, names, roots = pkg
    check_content_types(names, roots, rep, zf)
    check_rels(names, roots, rep)
    check_repair_class(names, roots, rep)
    ordered, size = slide_order(names, roots, rep)

    if contract.get("slide_size_in"):
        want = tuple(int(v * EMU_PER_INCH) for v in contract["slide_size_in"])
        if size is not None and size != want:
            rep.add("Major", "geometry", "ppt/presentation.xml",
                    "slide size %s differs from contract %s" % (size, want))

    for part in sorted(roots):
        if re.search(r"ppt/(slides|notesSlides|slideLayouts|slideMasters)/", part):
            check_shape_ids(part, roots[part], rep)
    check_charts(names, roots, rep)
    check_svg_fallbacks(names, roots, rep, zf, q, resolve_target)

    titles = []
    text_hashes = {}
    all_faces = set()
    title_pattern = contract.get("title_name_pattern")
    for idx, part in enumerate(ordered, start=1):
        root = roots[part]
        where = "slide %d" % idx
        title = slide_title(root, title_pattern)
        titles.append(title)
        if title == "":
            rep.add("Moderate", "titles", where, "the title element is empty")
        check_geometry(part, root, size, rep)
        check_markup(part, root, rep, where)

        body = "".join(texts_of(root)).strip()
        if not body and not list(root.iter(q("p:pic"))):
            rep.add("Moderate", "hygiene", where, "empty slide")
        digest = hash((body, tuple(sorted(shape_name(e) for e in shapes(root)))))
        if digest in text_hashes:
            rep.add("Moderate", "hygiene", where,
                    "duplicate of slide %d" % text_hashes[digest])
        else:
            text_hashes[digest] = idx

        faces = latin_faces(root)
        all_faces |= faces
        if contract.get("fonts_allowed") is not None:
            for face in sorted(faces - set(contract["fonts_allowed"])):
                rep.add("Major", "theme", where,
                        "font \"%s\" is outside the theme font set" % face)
        if contract.get("palette") is not None:
            palette = {c.upper() for c in contract["palette"]}
            for val in sorted(slide_colours(root)):
                if not re.fullmatch(r"[0-9A-Fa-f]{6}", val):
                    rep.add("Blocker", "theme", where,
                            "malformed colour value \"%s\"" % val)
                elif val.upper() not in palette:
                    rep.add("Major", "theme", where,
                            "colour %s is outside the palette" % val.upper())
        sizes = run_sizes(root)
        if contract.get("sizes_allowed_pt") is not None:
            for sz in sorted(set(sizes) - set(contract["sizes_allowed_pt"])):
                rep.add("Moderate", "theme", where,
                        "run size %s pt is outside the theme size set" % sz)
        if contract.get("size_range_pt") is not None:
            lo, hi = contract["size_range_pt"]
            for sz in sorted(set(sizes)):
                if sz < lo or sz > hi:
                    rep.add("Moderate", "theme", where,
                            "run size %s pt is outside %s-%s pt" % (sz, lo, hi))

        density = contract.get("density")
        if density:
            caps = dict(density)
            caps.update((density.get("per_slide") or {}).get(str(idx), {}))
            words = word_count(body)
            if caps.get("max_total_words") and words > caps["max_total_words"]:
                rep.add("Major", "density", where,
                        "%d words over the %d cap" % (words, caps["max_total_words"]))
            if title and caps.get("max_title_words") \
                    and word_count(title) > caps["max_title_words"]:
                rep.add("Major", "density", where,
                        "title of %d words over the %d cap"
                        % (word_count(title), caps["max_title_words"]))
            bullets = []
            for sp in root.iter(q("p:sp")):
                ph = sp.find(".//" + q("p:ph"))
                if ph is not None and ph.get("type") == "body":
                    bullets += [" ".join(texts_of(p)).strip()
                                for p in sp.iter(q("a:p"))]
            bullets = [b for b in bullets if b]
            if caps.get("max_bullets") and len(bullets) > caps["max_bullets"]:
                rep.add("Major", "density", where,
                        "%d bullets over the %d cap" % (len(bullets), caps["max_bullets"]))
            if caps.get("max_bullet_words"):
                for b in bullets:
                    if word_count(b) > caps["max_bullet_words"]:
                        rep.add("Major", "density", where,
                                "bullet of %d words over the %d cap: \"%s\""
                                % (word_count(b), caps["max_bullet_words"], b[:50]))

        if contract.get("data_slides") and idx in contract["data_slides"]:
            pattern = contract.get("source_pattern")
            if pattern:
                if not any(re.search(pattern, t) for t in texts_of(root)):
                    rep.add("Moderate", "source-line", where,
                            "data slide carries no line matching the source pattern")
            else:
                rep.not_run.append("source-line (no source_pattern in contract)")

        if contract.get("distributed"):
            for pic in root.iter(q("p:pic")):
                cnv = pic.find(".//" + q("p:cNvPr"))
                if cnv is None:
                    continue
                descr = cnv.get("descr")
                raw = ET.tostring(cnv)
                if (descr is None or descr.strip() == "") and b"decorative" not in raw:
                    rep.add("Moderate", "alt-text", where,
                            "\"%s\" carries no alt text and is not marked decorative"
                            % cnv.get("name"))
            title_el = slide_title_el(root, title_pattern)
            if title_el is not None:
                first_text = next((e for e in shapes(root) if texts_of(e)), None)
                if first_text is not None and first_text is not title_el:
                    rep.add("Minor", "reading-order", where,
                            "first text-bearing object is not the title")

        notes_mode = contract.get("notes_mode")
        if notes_mode in ("cue", "talk", "script", "full", "minimal"):
            npart = notes_part_for(part, roots)
            ntext = "".join(texts_of(roots[npart])).strip() if npart in roots else ""
            if not ntext:
                rep.add("Moderate", "notes", where,
                        "notes mode is %s but the slide carries no notes"
                        % notes_mode)
        elif notes_mode == "none":
            if notes_part_for(part, roots) is not None:
                rep.add("Moderate", "notes", where,
                        "notes mode is none but a notes part exists")

    if titles and all(t is None for t in titles):
        rep.add("Moderate", "titles", "deck",
                "no slide title resolves from the file (no title placeholders "
                "and no title_name_pattern match), so the title legs run only "
                "where a title resolves")
        rep.not_run.append("title uniqueness and title word caps (titles unresolved)")
    else:
        for idx, title in enumerate(titles, start=1):
            if title is None:
                rep.add("Moderate", "titles", "slide %d" % idx,
                        "the slide's title does not resolve from the file")

    seen_titles = {}
    for idx, title in enumerate(titles, start=1):
        if title:
            if title in seen_titles:
                rep.add("Moderate", "titles", "slide %d" % idx,
                        "title duplicates slide %d: \"%s\""
                        % (seen_titles[title], title[:60]))
            else:
                seen_titles[title] = idx

    if contract.get("expected_titles") is not None \
            and not any(t is not None for t in titles):
        rep.not_run.append("coverage (titles unresolved)")
    elif contract.get("expected_titles") is not None:
        expected = contract["expected_titles"]
        if len(expected) != len(titles):
            rep.add("Major", "coverage", "deck",
                    "plan names %d slides, the deck carries %d"
                    % (len(expected), len(titles)))
        for i, (want, got) in enumerate(zip(expected, titles), start=1):
            if want != got:
                rep.add("Major", "coverage", "slide %d" % i,
                        "title \"%s\" differs from the plan's \"%s\""
                        % (got, want))
    else:
        rep.not_run.append("coverage (no expected_titles in contract)")
    if contract.get("fonts_allowed") is None:
        rep.not_run.append("theme fonts (no fonts_allowed in contract)")
    if contract.get("palette") is None:
        rep.not_run.append("theme colours (no palette in contract)")
    if contract.get("sizes_allowed_pt") is None and contract.get("size_range_pt") is None:
        rep.not_run.append("theme sizes (no size contract)")
    if not contract.get("density"):
        rep.not_run.append("density (no density contract)")
    if not contract.get("distributed"):
        rep.not_run.append("alt-text and reading-order (deck not declared distributed)")
    if not contract.get("notes_mode"):
        rep.not_run.append("notes form (no notes_mode in contract)")

    if contract.get("available_fonts") is not None:
        for face in sorted(all_faces - set(contract["available_fonts"])):
            rep.unjudged.append(("deck",
                                 "font \"%s\" is not in the rendering environment, "
                                 "so elements set in it are unjudged on that render" % face))

    return emit(rep, opts)


def emit(rep, opts):
    failing = [f for f in rep.findings
               if SEV_ORDER[f[0]] <= (1 if not opts.get("--strict") else 2)]
    if opts.get("--json"):
        out = {
            "findings": [dict(zip(("severity", "category", "where", "detail"), f))
                         for f in rep.findings],
            "unjudged": [dict(zip(("where", "detail"), u)) for u in rep.unjudged],
            "not_run": rep.not_run,
            "failing": len(failing),
        }
        print(json.dumps(out, indent=2))
    else:
        grouped = {}
        for sev, cat, where, detail in rep.findings:
            grouped.setdefault((sev, cat, detail), []).append(where)
        for (sev, cat, detail), wheres in sorted(
                grouped.items(),
                key=lambda kv: (SEV_ORDER[kv[0][0]], kv[0][1], kv[0][2])):
            wheres = sorted(set(wheres),
                            key=lambda w: (len(w), w))
            shown = ", ".join(wheres[:6])
            if len(wheres) > 6:
                shown += " +%d more" % (len(wheres) - 6)
            print("%-8s %-15s %-10s %s" % (sev, cat, shown, detail))
        for where, detail in rep.unjudged:
            print("%-8s %-15s %-10s %s" % ("Unjudged", "font-census", where, detail))
        for name in rep.not_run:
            print("%-8s %s" % ("Not run", name))
        counts = {}
        for sev, _c, _w, _d in rep.findings:
            counts[sev] = counts.get(sev, 0) + 1
        print("Findings: %s. Unjudged: %d. Not run: %d."
              % (", ".join("%s %d" % (k, counts[k]) for k in
                           sorted(counts, key=lambda s: SEV_ORDER[s])) or "none",
                 len(rep.unjudged), len(rep.not_run)))
    return 1 if failing else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

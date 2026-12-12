#!/usr/bin/env python3
"""SVG raster-fallback leg for validate_pptx.py.

Ships beside the validator and is imported by it; standard
library only, like the validator itself.
"""

import hashlib
import re
import struct

ASVG = "http://schemas.microsoft.com/office/drawing/2016/SVG/main"


SVG_PLACEHOLDER_MD5 = "3876045bf382b266dea3ffa0061c6935"
SVG_ASPECT_TOL = 0.02


def png_dims(data):
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def svg_viewbox(data):
    match = re.search(rb'viewBox="([\d.\s-]+)"', data)
    if not match:
        return None
    parts = [float(x) for x in match.group(1).split()]
    return parts[2], parts[3]


def check_svg_fallbacks(names, roots, rep, zf, q, resolve_target):
    """SVG pictures pair a PNG fallback (the primary blip) with the
    vector in the asvg:svgBlip extension. A stock, shared,
    aspect-wrong, or missing fallback breaks non-PowerPoint renders."""
    fallback_hashes = {}  # md5 -> (png part, svg part)
    for part in sorted(roots):
        if not re.match(r"ppt/(slides|notesSlides)/\w+\.xml$", part):
            continue
        head, _, tail = part.rpartition("/")
        rels_root = roots.get("%s/_rels/%s.rels" % (head, tail))
        if rels_root is None:
            continue
        rels = {rel.get("Id"): resolve_target(part, rel.get("Target"))
                for rel in rels_root.iter(q("rel:Relationship"))}
        for pic in roots[part].iter(q("p:pic")):
            svg_blip = pic.find(".//" + "{%s}svgBlip" % ASVG)
            if svg_blip is None:
                continue
            svg_part = rels.get(svg_blip.get(q("r:embed")))
            blip = pic.find(".//" + q("a:blip"))
            png_part = rels.get(blip.get(q("r:embed"))) \
                if blip is not None else None
            label = "svg %s / fallback %s" % (svg_part, png_part)
            if png_part is None or png_part not in names:
                rep.add("Major", "svg-fallback", part,
                        "%s: SVG picture carries no fallback PNG" % label)
                continue
            png_data = zf.read(png_part)
            digest = hashlib.md5(png_data).hexdigest()
            if digest == SVG_PLACEHOLDER_MD5:
                rep.add("Major", "svg-fallback", part,
                        "%s: fallback PNG is the stock placeholder" % label)
            if digest in fallback_hashes \
                    and fallback_hashes[digest][1] != svg_part:
                rep.add("Major", "svg-fallback", part,
                        "%s: fallback PNG is byte-identical to %s, the "
                        "fallback for a different SVG"
                        % (label, fallback_hashes[digest][0]))
            fallback_hashes.setdefault(digest, (png_part, svg_part))
            dims = png_dims(png_data)
            if dims is None:
                rep.add("Major", "svg-fallback", part,
                        "%s: fallback part is not a PNG" % label)
                continue
            viewbox = svg_viewbox(zf.read(svg_part)) \
                if svg_part in names else None
            if viewbox:
                png_aspect = dims[0] / dims[1]
                svg_aspect = viewbox[0] / viewbox[1]
                if abs(png_aspect - svg_aspect) / svg_aspect \
                        > SVG_ASPECT_TOL:
                    rep.add("Major", "svg-fallback", part,
                            "%s: fallback aspect %.3f differs from the "
                            "SVG viewBox aspect %.3f"
                            % (label, png_aspect, svg_aspect))



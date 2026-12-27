"""Thin wrapper CLI over pptx_stdlib core + adapters: no building logic.
Verbs parse arguments and call the core, an adapter, or the skill's validator / repair scripts; the verb surface is the --help output.
The skill directory is a parameter: --skill-dir, PPTX_STDLIB_SKILL_DIR, then this package's location. No deck, theme, or repo layout is assumed.
"""

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path


def _skill_dir(args):
    cands = []
    if getattr(args, "skill_dir", None):
        cands.append(Path(args.skill_dir))
    if os.environ.get("PPTX_STDLIB_SKILL_DIR"):
        cands.append(Path(os.environ["PPTX_STDLIB_SKILL_DIR"]))
    here = Path(__file__).resolve()
    cands.append(
        next((p for p in here.parents if (p / "validate_pptx.py").exists()),
             here.parent))
    for cand in cands:
        if (cand / "validate_pptx.py").exists():
            return cand
    raise SystemExit(
        "cannot locate validate_pptx.py; pass --skill-dir or set "
        "PPTX_STDLIB_SKILL_DIR (tried: %s)" % ", ".join(map(str, cands)))


def _build(args):
    from ..core import build as core_build
    spec = core_build.load_spec(args.spec)
    thumb = Path(args.thumbnail).read_bytes() if args.thumbnail else None
    n = core_build.build_deck(spec, args.assets, args.out, thumbnail=thumb)
    print("built %s: %d slides" % (args.out, n))
    return 0


def _add_slide(args):
    from ..core import build as core_build
    from ..core import package as pkg
    from ..core import specform
    spec = core_build.load_spec(args.spec)
    with open(args.slide, encoding="utf-8") as fh:
        slide_spec = specform.normalize(json.load(fh), context="slides")
    parts = pkg.read_package(args.deck)
    nums = [int(m.group(1)) for n in parts
            for m in [re.fullmatch(r"ppt/slides/slide(\d+)\.xml", n)] if m]
    num = max(nums) + 1
    total = len(nums) + 1
    s, media, slide_rels, notes, _ = core_build.render_new_slide(
        slide_spec, spec["theme"], args.assets, total, total,
        deck=spec.get("deck"))
    if spec.get("deck", {}).get("notes_mode", "talk") == "none":
        notes = None
    if notes is not None:
        slide_rels = slide_rels + [("rId%d" % (len(slide_rels) + 1), "notesSlide",
                                    "../notesSlides/notesSlide%d.xml" % num)]
        notes_rels = [("rId1", "notesMaster", "../notesMasters/notesMaster1.xml"),
                      ("rId2", "slide", "../slides/slide%d.xml" % num)]
    else:
        notes_rels = None
    count = pkg.append_parts(args.deck, [{
        "slide_xml": s.xml().encode(), "notes_xml": notes,
        "media": media, "slide_rels": slide_rels, "notes_rels": notes_rels}],
        args.out)
    print("appended slide to %s: %d slides" % (args.out, count))
    return 0


def _convert(args):
    from ..adapters import yaml_convert
    config = {}
    if args.config:
        with open(args.config, encoding="utf-8") as fh:
            config = json.load(fh)
    if args.theme:
        config["theme_file"] = args.theme
    print(json.dumps(yaml_convert.convert(args.repo, args.out,
                                          existing_pptx=args.existing,
                                          config=config), indent=1))
    return 0


def _coverage(args):
    from .. import coverage
    rows = coverage.ENTRIES
    if args.cls:
        rows = [r for r in rows if r[2] == args.cls]
    for eid, name, cls, seam in rows:
        print("%-6s %-18s %s — %s" % (eid, cls, name, seam))
    print("counts:", coverage.counts())
    return 0


def _render(args):
    from ..adapters import render_qa
    pngs = render_qa.render(args.deck, args.out)
    print("rendered %d slide PNGs to %s" % (len(pngs), args.out))
    return 0


def _delegate(args, script, extra):
    proc = subprocess.run(
        [sys.executable, str(_skill_dir(args) / script)] + extra)
    return proc.returncode


def main(argv=None):
    ap = argparse.ArgumentParser(prog="pptxstdlib")
    sub = ap.add_subparsers(dest="verb", required=True)
    p = sub.add_parser("build")
    p.add_argument("spec"); p.add_argument("assets"); p.add_argument("out")
    p.add_argument("--thumbnail")
    p.set_defaults(fn=_build)
    p = sub.add_parser("add-slide")
    p.add_argument("deck"); p.add_argument("spec"); p.add_argument("slide")
    p.add_argument("assets"); p.add_argument("out")
    p.set_defaults(fn=_add_slide)
    p = sub.add_parser("convert", epilog=(
        "conversion-config keys (all optional except theme_file): "
        "deck_file (default content/deck.yaml), theme_file (REQUIRED, "
        "relative to the repo), diagrams_dir (default content/diagrams), "
        "deck_key / slides_key / appendix_key (top-level source keys), "
        "deck_extra (dict merged into the spec's deck object), "
        "pointer_template (appendix pointer format; {labels} is the "
        "resolved label list)"))
    p.add_argument("repo"); p.add_argument("out")
    p.add_argument("--existing")
    p.add_argument("--theme", help="theme YAML path, relative to the repo")
    p.add_argument("--config", help="conversion-config JSON (layout, "
                                    "deck_extra, pointer_template)")
    p.set_defaults(fn=_convert)
    p = sub.add_parser("coverage")
    from ..coverage import CLASSES
    p.add_argument("--class", dest="cls", choices=list(CLASSES))
    p.set_defaults(fn=_coverage)
    p = sub.add_parser("render")
    p.add_argument("deck"); p.add_argument("out")
    p.set_defaults(fn=_render)
    p = sub.add_parser("validate")
    p.add_argument("deck"); p.add_argument("--contract")
    p.add_argument("--skill-dir")
    p.set_defaults(fn=lambda a: _delegate(
        a, "validate_pptx.py",
        [a.deck] + (["--contract", a.contract] if a.contract else [])))
    p = sub.add_parser("repair-check")
    p.add_argument("deck")
    p.add_argument("--skill-dir")
    p.set_defaults(fn=lambda a: _delegate(a, "repair_pptx.py",
                                           [a.deck, "--check"]))
    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
